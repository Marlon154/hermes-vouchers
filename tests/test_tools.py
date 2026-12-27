import json
import re
from pathlib import Path

import pytest
from support import ROOT, codes, photo, plugin, tools


@pytest.fixture
def call(store, monkeypatch):
    monkeypatch.setattr(tools, "open_store", lambda: store)
    handlers = {schema["name"]: handler for schema, handler in tools.TOOLS}
    return lambda tool, /, **args: json.loads(handlers[f"voucher_{tool}"](args, task_id="t"))


def test_add_needs_confirmation(call, store):
    fields = {"kind": "voucher", "name": "A", "code": "0012", "code_type": "qr"}
    preview = call("add", **fields)
    assert preview["needs_confirmation"] and preview["preview"]["code"] == "0012"
    assert store.list() == []
    for not_yes in ("true", 1, "yes"):
        assert call("add", **fields, confirmed=not_yes)["saved"] is False
    assert call("add", **fields, confirmed=True)["item"]["code"] == "0012"
    assert "error" in call("add", kind="voucher", name="A", code="123", code_type="ean13")


def test_photo_to_item_to_picture(call, store, tmp_path):
    path = tmp_path / "photo.jpg"
    path.write_bytes(photo(("4006381333931", "EAN13")))
    [found] = call("scan_photo", photo_path=str(path))["codes"]
    item = call("add", kind="coupon", name="A", **found, photo_path=str(path), confirmed=True)["item"]
    assert store.read_file(item["files"][0]["id"])[1] == path.read_bytes()
    shown = Path(call("show_code", id=item["id"])["media"].removeprefix("MEDIA:"))
    assert codes.scan(shown.read_bytes()) == [codes.Code("4006381333931", "ean13")]


def test_code_that_cannot_be_redrawn_needs_and_shows_the_photo(call, tmp_path):
    path = tmp_path / "gs1.jpg"
    path.write_bytes(photo(("(01)04012345678901", "Code128"), gs1=True))
    [found] = call("scan_photo", photo_path=str(path))["codes"]
    assert found["code_type"] == "other"
    assert "photo" in call("add", kind="voucher", name="A", **found)["error"]
    item = call("add", kind="voucher", name="A", **found, photo_path=str(path), confirmed=True)["item"]
    shown = Path(call("show_code", id=item["id"])["media"].removeprefix("MEDIA:"))
    assert shown.read_bytes() == path.read_bytes()


def test_scan_never_guesses(call, tmp_path):
    path = tmp_path / "x.jpg"
    path.write_bytes(photo())
    assert call("scan_photo", photo_path=str(path))["codes"] == []
    path.write_bytes(photo(("4006381333931", "EAN13"), ("0012", "QRCode")))
    result = call("scan_photo", photo_path=str(path))
    assert len(result["codes"]) == 2 and "Ask the user" in result["next"]


def test_pin_only_on_request(call):
    item = call("add", kind="gift_card", name="A", pin="4711", value="20", confirmed=True)
    assert "4711" not in json.dumps(item) + json.dumps(call("list"))
    item_id = item["item"]["id"]
    assert "pin" not in call("get", id=item_id)["item"]
    assert call("get", id=item_id, reveal_pin=True)["item"]["pin"] == "4711"


def test_money_is_in_plain_amounts(call):
    item_id = call("add", kind="gift_card", name="A", value="20", confirmed=True)["item"]["id"]
    assert call("transaction", id=item_id, type="payment", amount="7,50")["balance"] == "12.50"
    item = call("get", id=item_id)["item"]
    assert item["balance"] == "12.50" and item["transactions"][0]["amount"] == "-7.50"
    assert "cents" not in json.dumps(item)
    assert call("list")["items"][0]["balance"] == "12.50"


def test_errors_are_json(call, monkeypatch):
    assert call("get")["error"] == "Missing: id."
    assert "no item 5" in call("get", id=5)["error"]
    assert "no readable file" in call("scan_photo", photo_path="/nope.jpg")["error"]

    def broken():
        raise RuntimeError("boom")

    monkeypatch.setattr(tools, "open_store", broken)
    assert "boom" in call("list")["error"]


def test_manifest_matches_the_registered_tools():
    class Context:
        def __init__(self):
            self.tools, self.skills, self.commands = [], [], []

        def register_tool(self, name, **_):
            self.tools.append(name)

        def register_cli_command(self, name, *_):
            self.commands.append(name)

        def register_skill(self, name, path):
            assert path.is_file()
            self.skills.append(name)

    context = Context()
    plugin.register(context)
    manifest = (ROOT / "plugin.yaml").read_text()
    assert context.tools == re.findall(r"^  - (voucher_\w+)$", manifest, re.M)
    version = re.search(r"^version: (.+)$", manifest, re.M)[1]
    assert context.skills == context.commands == ["vouchers"]
    dashboard = json.loads((ROOT / "dashboard" / "manifest.json").read_text())
    assert dashboard["version"] == version
    assert f'version = "{version}"' in (ROOT / "pyproject.toml").read_text()
