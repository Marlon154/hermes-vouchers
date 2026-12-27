# 0004: Redraw a barcode only if the result is identical

Date: 2026-12-27 · Status: Accepted

## Situation

A barcode is more than its text. Tests with zxing-cpp showed:

- GS1 barcodes, which many coupons use, carry a marker that is not part of the text. Redrawn from the text, they scan as
  the same digits but without the marker, and a till may refuse them.
- Drawing can change a code silently: 12 digits as EAN-13 get a check digit, and ITF with an odd number of digits gets a
  leading zero.

Such an error would only show at the till.

## Decision

- After a scan, draw the code again, read the drawing, and compare bytes and symbology marker with the original. Only if
  both are equal does the code get a drawable type. Otherwise its type is `other`.
- Before a typed code is saved or drawn, draw and read it once. If the text differs, refuse it and explain why.
- An item of type `other` needs a photo and shows it instead of a drawing.

## Consequences

- What the page draws is what the shop would have scanned from the original.
- GS1, Code 93, UPC-E, DataBar and binary codes keep their photo. It scans less easily than a drawing.
- UPC-A codes are stored as EAN-13 with a leading zero. Both are the same barcode.
- Each check takes a few milliseconds.

## Rejected

- **Drawing everything the library can draw.** It fails silently in the cases above.
- **Drawing GS1 codes with their marker.** Possible later. It needs the raw bytes in the database and tests with real
  tills.
