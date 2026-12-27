import io

import pytest
from PIL import Image
from support import codes, photo

EXACT = [
    ("0012", "qr", "QRCode"),
    ("https://example.com/Ä?x=1", "qr", "QRCode"),
    ("4006381333931", "ean13", "EAN13"),
    ("0012345678905", "ean13", "EAN13"),
    ("96385074", "ean8", "EAN8"),
    ("00123ABC", "code128", "Code128"),
    ("AB-12", "code39", "Code39"),
    ("001234", "itf", "ITF"),
    ("Hello", "aztec", "Aztec"),
    ("00055", "datamatrix", "DataMatrix"),
    ("Card 0099", "pdf417", "PDF417"),
]


@pytest.mark.parametrize(("text", "code_type", "fmt"), EXACT)
def test_photo_to_picture_keeps_the_code(text, code_type, fmt):
    found = codes.scan(photo((text, fmt)))
    assert found == [codes.Code(text, code_type)]
    assert codes.scan(codes.png(text, code_type)) == found
    assert 'viewBox="0 0 ' in codes.svg(text, code_type)


@pytest.mark.parametrize("rotate", [15, 90, 180])
def test_rotated_photo(rotate):
    assert codes.scan(photo(("4006381333931", "EAN13"), rotate=rotate)) == [codes.Code("4006381333931", "ean13")]


@pytest.mark.parametrize(("code", "code_type"), [
    ("4006381333932", "ean13"),  # wrong check digit
    ("400638133393", "ean13"),  # zxing would add the check digit
    ("00123", "itf"),  # zxing would add a leading zero
    ("lower", "code39"),
    ("", "qr"),
])
def test_code_that_would_change_is_refused(code, code_type):
    with pytest.raises(codes.CodeError):
        codes.svg(code, code_type)


def test_upc_a_is_stored_as_ean13():
    assert codes.scan(photo(("012345678905", "UPCA"))) == [codes.Code("0012345678905", "ean13")]


def test_gs1_and_rare_formats_are_not_redrawn():
    """A plain redraw of a GS1 code scans as the same digits but lacks the marker shops look for."""
    [gs1] = codes.scan(photo(("(01)04012345678901(17)271231", "Code128"), gs1=True))
    assert gs1.code_type == "other"
    assert codes.scan(photo(("ABC12", "Code93"))) == [codes.Code("ABC12", "other")]


def test_several_codes_and_none():
    found = codes.scan(photo(("4006381333931", "EAN13"), ("0012", "QRCode")))
    assert {code.text for code in found} == {"4006381333931", "0012"}
    assert codes.scan(photo()) == []


def test_exif_rotation_and_small_photos():
    image = Image.open(io.BytesIO(photo(("0012", "QRCode"))))
    exif = Image.Exif()
    exif[0x0112] = 6
    out = io.BytesIO()
    image.save(out, "JPEG", exif=exif)
    assert codes.scan(out.getvalue()) == [codes.Code("0012", "qr")]
    assert codes.load_image(out.getvalue()).size == (image.height, image.width)


@pytest.mark.parametrize("data", [b"", b"not an image", b"\xff\xd8\xff broken"])
def test_unreadable_image(data):
    with pytest.raises(codes.CodeError):
        codes.scan(data)
