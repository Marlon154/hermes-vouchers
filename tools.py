"""The agent tools. Every handler returns a JSON string, for errors too."""

from __future__ import annotations

import json
import logging
import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from . import schemas
from .core import codes
from .core.store import MAX_FILE_BYTES, Store, VoucherError, check_file, format_amount
from .host import open_store

log = logging.getLogger(__name__)


def _amounts(item: dict[str, Any]) -> dict[str, Any]:
    """Money as decimal strings, so the model never has to convert cents."""
    out = {key: value for key, value in item.items() if value not in (None, "")}
    for cents, plain in (("value_cents", "value"), ("balance_cents", "balance"), ("amount_cents", "amount")):
        if cents in out:
            out[plain] = format_amount(out.pop(cents))
    return out


def _read_photo(path: str) -> tuple[bytes, str]:
    file = Path(path).expanduser()
    try:
        if file.stat().st_size > MAX_FILE_BYTES:
            raise VoucherError(f"The file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
        return file.read_bytes(), file.name
    except OSError:
        raise VoucherError(f"There is no readable file at {path}.") from None


def _list(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    status = args.get("status") or "active"
    items = store.list(query=args.get("query") or "", kind=args.get("kind"),
                       status=None if status == "all" else status, within_days=args.get("expiring_within_days"))
    return {"count": len(items), "items": [_amounts(item) for item in items]}


def _get(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    item = _amounts(store.get(args["id"]))
    item["transactions"] = [_amounts(entry) for entry in item["transactions"]]
    if args.get("reveal_pin") is True:
        item["pin"] = store.pin(args["id"])
    return {"item": item}


def _add(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    fields = {key: value for key, value in args.items() if key not in ("photo_path", "confirmed")}
    photo = _read_photo(args["photo_path"]) if args.get("photo_path") else None
    store.validate_new(fields)
    if photo:
        check_file(photo[0])
    if fields.get("code_type") == "other" and not photo:
        raise VoucherError("This barcode cannot be redrawn, so its photo is needed. Pass photo_path.")
    if args.get("confirmed") is not True:
        return {"needs_confirmation": True, "saved": False, "preview": fields, "keeps_photo": bool(photo),
                "next": "Show this to the user. After they agree, call voucher_add again with confirmed=true."}
    item_id = store.add(fields)
    if photo:
        store.add_file(item_id, *photo)
    return {"saved": True, "item": _amounts(store.get(item_id))}


def _update(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    changes = {key: value for key, value in args.items() if key not in ("id", "photo_path")}
    photo = _read_photo(args["photo_path"]) if args.get("photo_path") else None
    if photo:
        check_file(photo[0])
    if changes or not photo:
        store.update(args["id"], changes)
    if photo:
        store.add_file(args["id"], *photo)
    return {"saved": True, "item": _amounts(store.get(args["id"]))}


def _transaction(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    balance = store.transact(args["id"], args["type"], args["amount"], args.get("note") or "")
    return {"saved": True, "balance": format_amount(balance), "currency": store.get(args["id"])["currency"]}


def _scan(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    data, _ = _read_photo(args["photo_path"])
    found = codes.scan(data)
    if not found:
        advice = "No barcode found. Ask the user for a sharper, closer photo or to type the code."
    elif len(found) > 1:
        advice = "Several barcodes found. Ask the user which one belongs to the item."
    elif found[0].code_type == "other":
        advice = "This barcode cannot be redrawn. Save it with code_type 'other' and photo_path, so the photo is shown."
    else:
        advice = "Show the code to the user, then use voucher_add with this code and code_type, and photo_path."
    return {"codes": [{"code": code.text, "code_type": code.code_type} for code in found], "next": advice}


def _show(store: Store, args: dict[str, Any]) -> dict[str, Any]:
    item = store.get(args["id"])
    if item["code_type"] in codes.RENDERABLE:
        data, suffix = codes.png(item["code"], item["code_type"]), ".png"
    else:
        image = next((file for file in item["files"] if file["mime"].startswith("image/")), None)
        if image is None:
            return {"error": "This item has no barcode picture.", "code": item["code"]}
        data, suffix = store.read_file(image["id"])[1], Path(image["name"]).suffix or ".jpg"
    # Written fresh each time: with strict media delivery, Hermes only sends recently created files.
    shown = store.data_dir / "shown"
    shown.mkdir(mode=0o700, exist_ok=True)
    for old in shown.iterdir():
        if time.time() - old.stat().st_mtime > 3600:
            old.unlink(missing_ok=True)
    path = shown / f"voucher-{item['id']}-{time.time_ns()}{suffix}"
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
        handle.write(data)
    return {"name": item["name"], "media": f"MEDIA:{path}"}


def _handler(run: Callable[[Store, dict[str, Any]], dict[str, Any]], required: list[str]) -> Callable[..., str]:
    def handle(args: dict[str, Any], **_: Any) -> str:
        try:
            missing = [name for name in required if args.get(name) in (None, "")]
            if missing:
                raise VoucherError(f"Missing: {', '.join(missing)}.")
            result = run(open_store(), args)
        except (VoucherError, codes.CodeError) as exc:
            result = {"error": str(exc)}
        except Exception as exc:
            log.exception("voucher tool failed")
            result = {"error": f"The voucher store failed: {type(exc).__name__}: {exc}"}
        return json.dumps(result, ensure_ascii=False)

    return handle


TOOLS = tuple(
    (schema, _handler(run, schema["parameters"]["required"]))
    for schema, run in (
        (schemas.LIST, _list), (schemas.GET, _get), (schemas.ADD, _add), (schemas.UPDATE, _update),
        (schemas.TRANSACTION, _transaction), (schemas.SCAN, _scan), (schemas.SHOW, _show))
)
