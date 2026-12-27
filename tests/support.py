"""Loads the plugin the way Hermes does, as a package, and draws test photos."""

from __future__ import annotations

import importlib
import importlib.util
import io
import sys
import types
from datetime import date
from pathlib import Path

import zxingcpp
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
TODAY = date(2026, 6, 1)


def load(name: str, path: Path, **options) -> types.ModuleType:
    spec = importlib.util.spec_from_file_location(name, path, **options)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


plugin = load("vouchers_plugin", ROOT / "__init__.py", submodule_search_locations=[str(ROOT)])
codes, store_module, daily, tools, cli = (
    importlib.import_module(f"vouchers_plugin.{name}")
    for name in ("core.codes", "core.store", "core.daily", "tools", "cli"))


def photo(*barcodes: tuple[str, str], gs1: bool = False, rotate: int = 0, fmt: str = "JPEG") -> bytes:
    """A photo-like picture with the given ``(text, zxing format name)`` barcodes on a grey table."""
    drawn = []
    for text, name in barcodes:
        options = {"gs1": True} if gs1 else {}
        barcode = zxingcpp.create_barcode(text, getattr(zxingcpp.BarcodeFormat, name), **options)
        pixels = memoryview(barcode.to_image(scale=4))
        drawn.append(Image.frombytes("L", (pixels.shape[1], pixels.shape[0]), pixels.tobytes()))
    canvas = Image.new("RGB", (max([i.width for i in drawn] or [300]) + 200,
                               sum(i.height + 100 for i in drawn) + 200), (150, 140, 130))
    y = 100
    for image in drawn:
        canvas.paste(image, (100, y))
        y += image.height + 100
    out = io.BytesIO()
    canvas.rotate(rotate, expand=True, fillcolor=(150, 140, 130)).save(out, fmt)
    return out.getvalue()
