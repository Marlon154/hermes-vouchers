# 0005: Decode camera frames on the server

Date: 2026-12-27 · Status: Accepted

## Situation

The page should scan with the live camera. A plugin page in Hermes is one JavaScript file that can only import three
modules. It cannot load a decoder from a CDN, and the catalog does not accept WebAssembly in the repository. The browser's
own `BarcodeDetector` is missing in Safari and Firefox.

## Decision

The page sends camera frames to `POST /scan`: JPEG, at most 1280 pixels wide, one request at a time with a pause of
250 ms. The server decodes them with the same code as photos. A result counts only when two frames in a row agree.

## Consequences

- Works in every browser with a camera, including iPhones.
- Camera, photo and chat give the same results, including the check from [0004](0004-draw-only-exact-barcodes.md).
- Scanning needs a connection. That is acceptable, because saving needs one too.
- A frame is roughly 100 to 400 kB and takes the server about 0.15 seconds. On a slow connection, scanning is slower, but frames do not pile up.
- Frames are decoded in memory and not stored. The only exception is the photo for a code of type `other`.

## Rejected

- **`BarcodeDetector`, with the server as fallback.** Two decoders with different results, and no gain on iPhones.
- **Decoder in JavaScript, copied into `plugin.js`.** Hundreds of kilobytes of foreign code in the page's source, and a
  second decoder to maintain.
