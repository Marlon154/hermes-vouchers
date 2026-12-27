# 0003: One barcode library

Date: 2026-12-27 · Status: Accepted

## Situation

The plugin has to read barcodes from photos and draw them again. Reading and drawing with different libraries means that
each has its own idea of formats, check digits and text encoding.

Hermes' plugin catalog does not accept compiled files in a plugin's repository. Hermes can install Python packages that a
plugin declares.

## Decision

Use [zxing-cpp](https://pypi.org/project/zxing-cpp/) for both, declared in `pyproject.toml` as `zxing-cpp>=3.2,<4`.
Version 3.2 brought noise reduction, which helps with phone photos.

## Consequences

- One dependency of about 1 MB, with ready-made packages for Linux, macOS and Windows on Intel and ARM.
- The drawing can be checked with the same reader (see [0004](0004-draw-only-exact-barcodes.md)).
- Hermes asks the user to confirm the dependency during installation.

## Rejected

- **segno and python-barcode for drawing, zxing-cpp for reading.** Three libraries for the same result.
- **pyzbar.** It needs a system library, which would mean changing the Hermes container.
- **Letting the language model read codes.** Models make digit errors that look right. A wrong digit makes a voucher
  worthless.
