"""The plugin's HTTP API, mounted by Hermes at ``/api/plugins/vouchers/`` behind its login."""

from __future__ import annotations

import base64
import importlib
import importlib.util
import io
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Body, File, HTTPException, UploadFile
from PIL import Image

_PACKAGE = "hermes_vouchers_api"
OFFLINE_DAYS = 7
OFFLINE_PHOTO_SIZE = 1600


def _load_package():
    """Import the plugin directory as a package. Hermes loads this file on its own, without a parent."""
    for name in [name for name in sys.modules if name.partition(".")[0] == _PACKAGE]:
        del sys.modules[name]  # left over from the version before an update
    root = Path(__file__).resolve().parent.parent
    spec = importlib.util.spec_from_file_location(
        _PACKAGE, root / "__init__.py", submodule_search_locations=[str(root)])
    package = importlib.util.module_from_spec(spec)
    sys.modules[_PACKAGE] = package
    spec.loader.exec_module(package)
    return (importlib.import_module(f"{_PACKAGE}.{name}") for name in ("core.codes", "core.store", "host"))


codes, stores, host = _load_package()
router = APIRouter()


@contextmanager
def _store() -> Iterator[Any]:
    """The store, with input errors turned into responses whose text the page can show."""
    try:
        yield host.open_store()
    except stores.NotFound as exc:
        raise HTTPException(404, str(exc)) from None
    except (stores.VoucherError, codes.CodeError) as exc:
        raise HTTPException(400, str(exc)) from None


def _read(upload: UploadFile) -> bytes:
    return upload.file.read(stores.MAX_FILE_BYTES + 1)


def _with_barcode(item: dict[str, Any]) -> dict[str, Any]:
    drawable = item["code_type"] in codes.RENDERABLE
    item["barcode_svg"] = codes.svg(item["code"], item["code_type"]) if drawable else None
    return item


def _data_url(mime: str, data: bytes) -> str:
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


# Plain functions, not coroutines: FastAPI runs them in threads, so SQLite and decoding never block Hermes.


@router.get("/items")
def list_items(q: str = "", kind: str = "", status: str = "active") -> dict[str, Any]:
    with _store() as store:
        return {"items": store.list(query=q, kind=kind or None, status=None if status == "all" else status)}


@router.post("/items")
def add_item(fields: dict[str, Any] = Body(...)) -> dict[str, Any]:
    with _store() as store:
        return _with_barcode(store.get(store.add(fields)))


@router.get("/items/{item_id}")
def get_item(item_id: int) -> dict[str, Any]:
    with _store() as store:
        return _with_barcode(store.get(item_id))


@router.patch("/items/{item_id}")
def update_item(item_id: int, changes: dict[str, Any] = Body(...)) -> dict[str, Any]:
    with _store() as store:
        store.update(item_id, changes)
        return _with_barcode(store.get(item_id))


@router.delete("/items/{item_id}")
def delete_item(item_id: int) -> dict[str, Any]:
    with _store() as store:
        store.delete(item_id)
        return {"deleted": item_id}


@router.get("/items/{item_id}/pin")
def get_pin(item_id: int) -> dict[str, str]:
    with _store() as store:
        return {"pin": store.pin(item_id)}


@router.post("/items/{item_id}/transactions")
def add_transaction(item_id: int, entry: dict[str, Any] = Body(...)) -> dict[str, Any]:
    with _store() as store:
        store.transact(item_id, entry.get("type"), entry.get("amount"), entry.get("note") or "")
        return _with_barcode(store.get(item_id))


@router.post("/items/{item_id}/files")
def add_file(item_id: int, file: UploadFile = File(...)) -> dict[str, int]:
    with _store() as store:
        return {"id": store.add_file(item_id, _read(file), file.filename or "")}


@router.get("/files/{file_id}")
def get_file(file_id: int) -> dict[str, str]:
    """The file inside JSON: an <img> tag cannot send the login header the desktop app uses."""
    with _store() as store:
        info, data = store.read_file(file_id)
        return {"name": info["name"], "mime": info["mime"], "data_url": _data_url(info["mime"], data)}


@router.delete("/files/{file_id}")
def delete_file(file_id: int) -> dict[str, int]:
    with _store() as store:
        store.delete_file(file_id)
        return {"deleted": file_id}


@router.post("/scan")
def scan(file: UploadFile = File(...), live: bool = False) -> dict[str, Any]:
    """Decode the barcodes in a photo, or in one camera frame with ``live``. Stores nothing."""
    with _store():
        data = _read(file)
        stores.check_file(data)
        return {"codes": [{"code": code.text, "code_type": code.code_type}
                          for code in codes.scan(data, thorough=not live)]}


@router.get("/offline")
def offline(include_pins: bool = False) -> dict[str, Any]:
    """Everything the offline page shows: usable items with their codes, until ``expires_at``."""
    with _store() as store:
        items = []
        for listed in store.list():
            if listed["days_left"] is not None and listed["days_left"] < 0:
                continue
            item = _with_barcode(store.get(listed["id"]))
            entry = {key: item[key] for key in (
                "id", "kind", "name", "merchant", "code", "barcode_svg", "value_cents", "balance_cents",
                "currency", "discount", "expires_on", "notes")}
            entry["has_pin"] = item["has_pin"]
            entry["pin"] = store.pin(item["id"]) if include_pins and item["has_pin"] else None
            entry["photo"] = _offline_photo(store, item) if item["code_type"] == "other" else None
            items.append(entry)
        now = datetime.now(UTC)
        return {"items": items, "created_at": now.isoformat(timespec="seconds"),
                "expires_at": (now + timedelta(days=OFFLINE_DAYS)).isoformat(timespec="seconds")}


def _offline_photo(store: Any, item: dict[str, Any]) -> str | None:
    """The first photo, scaled down but still large enough to scan the barcode from the screen."""
    for file in item["files"]:
        if not file["mime"].startswith("image/"):
            continue
        try:
            image = codes.load_image(store.read_file(file["id"])[1])
        except (codes.CodeError, stores.NotFound):
            continue  # one damaged photo must not cost the user the whole offline copy
        image.thumbnail((OFFLINE_PHOTO_SIZE, OFFLINE_PHOTO_SIZE), Image.Resampling.LANCZOS)
        out = io.BytesIO()
        image.save(out, "JPEG", quality=80)
        return _data_url("image/jpeg", out.getvalue())
    return None
