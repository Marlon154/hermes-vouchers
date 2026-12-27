---
name: vouchers
description: "Manage vouchers, coupons, gift cards, loyalty cards."
version: 2.0.0
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [Vouchers, Coupons, Gift-Cards, Loyalty-Cards, Barcodes]
---

# Vouchers

Use the `voucher_*` tools for everything the user keeps to pay less or collect points. They share one store with the
Vouchers page in the Webapp.

## When to use

- "Add this voucher" or "Speichere den Gutschein", often with a photo
- "Which coupons do I have for …?" or "What expires soon?"
- "Show me the code, I'm at the checkout"
- "I paid 12.50 with the gift card"

## Add an item from a photo

1. Call `voucher_scan_photo` with the photo's local path.
2. Take the code only from that result. Never read digits from the image yourself: one wrong digit makes the voucher
   worthless, and nobody notices before the checkout.
   - Nothing found: ask for a closer, sharper photo, or let the user type the code.
   - Several codes: ask which one it is.
   - `code_type` is `other`: save it with `photo_path`, because only the photo can be scanned later.
3. Read name, shop, expiry date, value and conditions from the photo. Leave out what you cannot see. Do not guess dates.
4. Call `voucher_add` without `confirmed`. Show the user the preview, with the full code.
5. After the user agrees, call it again with the same fields, `photo_path` and `confirmed: true`.

## Show a code

Call `voucher_show_code` and put the returned `MEDIA:` line in the reply on its own line, unchanged. If there is no
picture, send the code as text.

## Rules

- Pass codes, PINs and amounts as strings. `"0012"` and `12` are different codes.
- Reveal a PIN only when the user asks for it (`reveal_pin: true`), and do not repeat it later.
- In summaries, use the masked code from `voucher_list`.
- Record gift card payments with `voucher_transaction`. The balance is always the sum of its transactions, so correct it
  with a `correction`, never by editing.
- When a voucher is used up, set `status` to `used`. You cannot delete items; the user can, on the Vouchers page.
- Expiry reminders come from a scheduled job that runs without you. Do not create your own.
