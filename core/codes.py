"""Read and draw barcodes with zxing-cpp.

One rule holds everywhere: a barcode is only drawn if scanning it gives back exactly the stored code.
"""

from __future__ import annotations

import io
import re
from dataclasses import dataclass

import zxingcpp
from PIL import Image, ImageOps, UnidentifiedImageError

_FORMATS = {
    "qr": zxingcpp.BarcodeFormat.QRCode,
    "ean13": zxingcpp.BarcodeFormat.EAN13,
    "ean8": zxingcpp.BarcodeFormat.EAN8,
    "code128": zxingcpp.BarcodeFormat.Code128,
    "code39": zxingcpp.BarcodeFormat.Code39,
    "itf": zxingcpp.BarcodeFormat.ITF,
    "aztec": zxingcpp.BarcodeFormat.Aztec,
    "datamatrix": zxingcpp.BarcodeFormat.DataMatrix,
    "pdf417": zxingcpp.BarcodeFormat.PDF417,
}
_NAMES = {fmt: name for name, fmt in _FORMATS.items()}
_SQUARE = {"qr", "aztec", "datamatrix"}

RENDERABLE = tuple(_FORMATS)
#: ``other``: a barcode this plugin cannot redraw faithfully, so the photo is shown instead.
#: ``none``: no barcode, only text.
CODE_TYPES = (*RENDERABLE, "other", "none")

MAX_PIXELS = 50_000_000
_HINTS = {
    "ean13": "An EAN-13 code has 13 digits and the last one is a check digit. Put a 0 in front of a 12-digit UPC code.",
    "ean8": "An EAN-8 code has 8 digits and the last one is a check digit.",
    "itf": "An ITF code has an even number of digits.",
}


class CodeError(ValueError):
    pass


@dataclass(frozen=True)
class Code:
    text: str
    code_type: str


def _read(image: Image.Image, **options) -> list[zxingcpp.Barcode]:
    # Plain text: the default inserts brackets into GS1 codes that are not in the barcode.
    return zxingcpp.read_barcodes(image, text_mode=zxingcpp.TextMode.Plain, **options)


def _to_image(barcode: zxingcpp.Barcode, **options) -> Image.Image:
    pixels = memoryview(barcode.to_image(**options))
    height, width = pixels.shape[:2]
    return Image.frombytes("L", (width, height), pixels.tobytes())


def _draw(code: str, code_type: str) -> zxingcpp.Barcode:
    """Draw the barcode, scan the drawing and return it only if the result is the same code."""
    try:
        drawn = zxingcpp.create_barcode(code, _FORMATS[code_type])
        scanned = _read(_to_image(drawn, scale=4))
    except (ValueError, RuntimeError):
        scanned = []
    if len(scanned) != 1 or scanned[0].text != code:
        hint = _HINTS.get(code_type, "Check the code, or choose another barcode type.")
        raise CodeError(f"This code cannot be shown as {code_type}. {hint}")
    return drawn


def check(code: str, code_type: str) -> None:
    _draw(code, code_type)


def svg(code: str, code_type: str) -> str:
    """The barcode as an SVG that scales with its container, quiet zone included."""
    markup = _draw(code, code_type).to_svg()
    # zxing-cpp only sets width and height. Without a viewBox, browsers crop the drawing instead of scaling it.
    width, height = (re.search(rf'\b{side}="(\d+)"', markup)[1] for side in ("width", "height"))
    content = markup[markup.index(">", markup.index("<svg ")) + 1:]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" shape-rendering="crispEdges">{content}')


def png(code: str, code_type: str) -> bytes:
    """The barcode as a large PNG for chats, with a white border that survives a dark background."""
    drawn = _draw(code, code_type)
    base = _to_image(drawn, scale=1).width
    image = _to_image(drawn, scale=max(1, 900 // base), add_hrt=code_type not in _SQUARE)
    out = io.BytesIO()
    ImageOps.expand(image, border=40, fill=255).save(out, "PNG")
    return out.getvalue()


def load_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(io.BytesIO(data), formats=("JPEG", "PNG", "WEBP"))
        if image.width * image.height > MAX_PIXELS:
            raise CodeError("The image is too large to scan.")
        return ImageOps.exif_transpose(image).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        if isinstance(exc, CodeError):
            raise
        raise CodeError("The image could not be read. Send it as JPEG, PNG or WebP.") from None


def scan(data: bytes, *, thorough: bool = True) -> list[Code]:
    """Every distinct barcode in a photo.

    A code gets a renderable type only if redrawing it yields the same bytes and the same symbology
    marker. GS1 codes, binary codes and rare formats fail that test and come back as ``other``.
    """
    image = load_image(data).convert("L")
    found = _read(image)
    if not found and thorough:
        found = _read(image, try_denoise=True)
        if not found and max(image.size) < 1000:
            found = _read(image.resize((image.width * 2, image.height * 2), Image.Resampling.LANCZOS))
    return list(dict.fromkeys(Code(b.text, _faithful_type(b)) for b in found if b.text))


def _faithful_type(barcode: zxingcpp.Barcode) -> str:
    name = _NAMES.get(barcode.format)
    if name is None:
        return "other"
    try:
        redrawn = _read(_to_image(_draw(barcode.text, name), scale=4))[0]
    except CodeError:
        return "other"
    same = (redrawn.bytes, redrawn.symbology_identifier) == (barcode.bytes, barcode.symbology_identifier)
    return name if same else "other"

