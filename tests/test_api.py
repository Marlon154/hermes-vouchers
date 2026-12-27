import base64
from datetime import datetime

from support import codes, photo


def add(api, **fields):
    response = api.post("/items", json={"kind": "voucher", "name": "A", **fields})
    assert response.status_code == 200, response.text
    return response.json()


def test_item_life_cycle(api):
    item = add(api, code="4006381333931", code_type="ean13", pin="4711")
    assert item["barcode_svg"].startswith("<svg ") and "4711" not in str(item)
    [listed] = api.get("/items").json()["items"]
    assert listed["code_masked"] == "····3931" and "4006381333931" not in str(listed)
    assert api.get(f"/items/{item['id']}/pin").json() == {"pin": "4711"}
    assert api.patch(f"/items/{item['id']}", json={"status": "used"}).json()["status"] == "used"
    assert api.get("/items").json()["items"] == []
    assert len(api.get("/items", params={"status": "all"}).json()["items"]) == 1
    assert api.delete(f"/items/{item['id']}").status_code == 200
    assert api.get(f"/items/{item['id']}").status_code == 404


def test_errors_carry_a_readable_text(api):
    response = api.post("/items", json={"kind": "voucher", "name": "A", "code": "1", "code_type": "ean13"})
    assert response.status_code == 400 and "13 digits" in response.json()["detail"]
    assert api.post("/items", json={"kind": "voucher", "name": "A", "code": 12}).status_code == 400
    assert api.post("/items/9/transactions", json={}).status_code == 400
    assert api.get("/files/9").status_code == 404


def test_transactions(api):
    card = add(api, kind="gift_card", value="20")
    after = api.post(f"/items/{card['id']}/transactions", json={"type": "payment", "amount": "5,50"}).json()
    assert after["balance_cents"] == 1450


def test_scan_and_files(api):
    data = photo(("0012", "QRCode"))
    for params in ({}, {"live": "true"}):
        result = api.post("/scan", files={"file": ("a.jpg", data)}, params=params).json()
        assert result == {"codes": [{"code": "0012", "code_type": "qr"}]}
    assert api.get("/items", params={"status": "all"}).json()["items"] == []
    assert api.post("/scan", files={"file": ("a.jpg", b"text")}).status_code == 400
    item = add(api)
    file_id = api.post(f"/items/{item['id']}/files", files={"file": ("a.jpg", data)}).json()["id"]
    file = api.get(f"/files/{file_id}").json()
    assert file["mime"] == "image/jpeg"
    assert base64.b64decode(file["data_url"].partition(",")[2]) == data
    api.delete(f"/files/{file_id}")
    assert api.get(f"/items/{item['id']}").json()["files"] == []


def test_offline_copy(api):
    add(api, name="valid", code="0012", code_type="qr", pin="4711")
    add(api, name="expired", expires_on="2026-05-31")
    other = add(api, name="photo", code="x", code_type="other")
    api.post(f"/items/{other['id']}/files", files={"file": ("a.jpg", photo(("x", "Code93"), rotate=90))})
    copy = api.get("/offline").json()
    items = {item["name"]: item for item in copy["items"]}
    assert set(items) == {"valid", "photo"}
    assert "4711" not in str(copy) and items["valid"]["has_pin"]
    assert items["valid"]["barcode_svg"] and items["valid"]["photo"] is None
    picture = base64.b64decode(items["photo"]["photo"].partition(",")[2])
    assert codes.scan(picture)[0].text == "x"
    assert (datetime.fromisoformat(copy["expires_at"]) - datetime.fromisoformat(copy["created_at"])).days == 7
    assert "4711" in str(api.get("/offline", params={"include_pins": "true"}).json())
