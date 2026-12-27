import sqlite3
from contextlib import closing

import pytest
from support import codes, photo, store_module

VoucherError, NotFound, Store = store_module.VoucherError, store_module.NotFound, store_module.Store
PDF = b"%PDF-1.4 test"


def test_code_keeps_leading_zeros(store):
    item = store.get(store.add({"kind": "voucher", "name": "A", "code": "0012", "code_type": "qr"}))
    assert item["code"] == "0012"
    with pytest.raises(VoucherError, match="leading zeros"):
        store.add({"kind": "voucher", "name": "A", "code": 12})


def test_lists_are_masked(store):
    store.add({"kind": "gift_card", "name": "Long", "code": "123456789012", "pin": "9876"})
    store.add({"kind": "voucher", "name": "Short", "code": "SAVE10"})
    by_name = {item["name"]: item for item in store.list()}
    assert by_name["Long"]["code_masked"] == "····9012"
    assert by_name["Short"]["code_masked"] == "····"
    for item in by_name.values():
        assert "code" not in item and "pin" not in item
    detail = store.get(by_name["Long"]["id"])
    assert detail["has_pin"] is True and "9876" not in str(detail)
    assert store.pin(detail["id"]) == "9876"


@pytest.mark.parametrize(("text", "cents"), [
    ("12.50", 1250), ("12,5", 1250), ("7", 700), (12.5, 1250), (0.29, 29), ("0,00", 0)])
def test_amounts(text, cents):
    assert store_module.parse_amount(text) == cents


@pytest.mark.parametrize("text", ["1.234", "1.234,56", "-5", "", "abc", "1e3", None, True, float("nan"), "٣"])
def test_ambiguous_amounts_are_refused(text):
    with pytest.raises(VoucherError):
        store_module.parse_amount(text)


def test_balance_is_the_sum_of_transactions(store):
    card = store.add({"kind": "gift_card", "name": "Card", "value": "50"})
    assert store.get(card)["balance_cents"] == 5000
    assert store.transact(card, "payment", "12,50", "Coffee") == 3750
    assert store.transact(card, "top_up", "10") == 4750
    assert store.transact(card, "correction", "-0.50") == 4700
    assert [entry["amount_cents"] for entry in store.get(card)["transactions"]] == [-50, 1000, -1250, 5000]
    with pytest.raises(VoucherError, match=r"only 47\.00 EUR"):
        store.transact(card, "payment", "47.01")
    with pytest.raises(VoucherError, match="zero"):
        store.transact(card, "payment", "0")
    with pytest.raises(VoucherError):
        store.transact(card, "payment", "-5")
    assert store.get(card)["balance_cents"] == 4700


def test_only_gift_cards_have_a_balance(store):
    voucher = store.add({"kind": "voucher", "name": "V", "value": "10"})
    assert store.get(voucher)["value_cents"] == 1000 and store.get(voucher)["balance_cents"] is None
    with pytest.raises(VoucherError):
        store.transact(voucher, "payment", "5")
    card = store.add({"kind": "gift_card", "name": "C"})
    assert store.get(card)["balance_cents"] == 0
    for item, change in ((card, {"value": "5"}), (card, {"kind": "voucher"}), (voucher, {"kind": "gift_card"})):
        with pytest.raises(VoucherError):
            store.update(item, change)


@pytest.mark.parametrize("fields", [
    {"kind": "voucher"}, {"name": "x"}, {"kind": "ticket", "name": "x"}, {"kind": "voucher", "name": "  "},
    {"kind": "voucher", "name": "x", "expires_on": "31.12.2026"},
    {"kind": "voucher", "name": "x", "expires_on": "2026-02-30"},
    {"kind": "voucher", "name": "x", "currency": "Euro"},
    {"kind": "voucher", "name": "x", "balance": "5"},
    {"kind": "voucher", "name": "x", "code": "4006381333932", "code_type": "ean13"},
    {"kind": "voucher", "name": "x", "code": "", "code_type": "qr"},
])
def test_bad_input_saves_nothing(store, fields):
    with pytest.raises(VoucherError):
        store.add(fields)
    assert store.list(status=None) == []


def test_update(store):
    fields = {"kind": "voucher", "name": "A", "code": "96385074", "code_type": "ean8", "expires_on": "2026-07-01"}
    item = store.add(fields)
    store.update(item, {"expires_on": "", "notes": "x"})
    assert store.get(item)["expires_on"] is None and store.get(item)["code"] == "96385074"
    with pytest.raises(VoucherError):  # the new code must fit the stored type
        store.update(item, {"code": "123"})
    with pytest.raises(VoucherError):
        store.update(item, {})
    with pytest.raises(NotFound):
        store.update(99, {"name": "B"})


def test_list_order_and_filters(store):
    for name, expires in (("none", None), ("late", "2026-12-01"), ("soon", "2026-06-05"), ("gone", "2026-05-31")):
        store.add({"kind": "coupon", "name": name, "merchant": "Müller", "expires_on": expires})
    used = store.add({"kind": "voucher", "name": "used"})
    store.update(used, {"status": "used"})
    assert [item["name"] for item in store.list()] == ["gone", "soon", "late", "none"]
    assert [item["name"] for item in store.list(within_days=30)] == ["soon"]
    assert len(store.list(query="MÜLLER")) == 4
    assert [item["name"] for item in store.list(query="müller late")] == ["late"]
    assert len(store.list(status=None)) == 5
    assert [item["name"] for item in store.list(kind="voucher", status="used")] == ["used"]


def test_files(store):
    item = store.add({"kind": "voucher", "name": "A"})
    data = photo(("0012", "QRCode"))
    first = store.add_file(item, data, "../../etc/passwd.jpg")
    assert store.add_file(item, data, "again.jpg") == first
    store.add_file(item, PDF, "terms.pdf")
    assert [f["name"] for f in store.get(item)["files"]] == ["passwd.jpg", "terms.pdf"]
    assert store.read_file(first)[1] == data
    on_disk = list(store.files_dir.iterdir())
    assert len(on_disk) == 2 and all(path.stat().st_mode & 0o777 == 0o600 for path in on_disk)
    store.delete_file(first)
    store.delete(item)
    assert list(store.files_dir.iterdir()) == []
    with pytest.raises(NotFound):
        store.read_file(first)


@pytest.mark.parametrize("data", [b"<script>", b"GIF89a", b"%PDF-" + b"0" * store_module.MAX_FILE_BYTES])
def test_bad_files_are_refused(store, data):
    item = store.add({"kind": "voucher", "name": "A"})
    with pytest.raises(VoucherError):
        store.add_file(item, data, "photo.jpg")
    with pytest.raises(NotFound):
        store.add_file(99, PDF, "a.pdf")
    assert list(store.files_dir.iterdir()) == []


def test_ids_are_not_reused(store):
    first = store.add({"kind": "voucher", "name": "A"})
    store.delete(first)
    assert store.add({"kind": "voucher", "name": "B"}) > first


def test_data_is_private_and_newer_schemas_are_refused(store):
    assert store.data_dir.stat().st_mode & 0o777 == 0o700
    assert store.db_path.stat().st_mode & 0o777 == 0o600
    with closing(sqlite3.connect(store.db_path)) as conn:
        conn.execute("PRAGMA user_version = 99")
    with pytest.raises(RuntimeError, match="newer"):
        Store(store.data_dir)


def test_every_code_type_is_known():
    assert set(codes.RENDERABLE) < set(codes.CODE_TYPES)
