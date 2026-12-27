# Vouchers for Hermes Agent

[![Checks](https://github.com/Marlon154/hermes-vouchers/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/Marlon154/hermes-vouchers/actions/workflows/checks.yml)

A [Hermes Agent](https://github.com/NousResearch/hermes-agent) plugin for vouchers, coupons, gift cards and loyalty
cards. Inspired by [VoucherVault](https://github.com/l4rm4nd/VoucherVault), but inside Hermes: you can use it by chat or
on its own page in the Hermes Webapp.

![The list, a coupon with its barcode, and a gift card with its balance](docs/images/webapp.jpg)

- **Scan instead of typing.** Point the phone's camera at a barcode, pick a photo, or send the photo to your agent.
  A barcode reader decodes it; the language model never guesses digits.
- **Show it at the checkout.** Codes are drawn as clean barcodes: QR, EAN-13, EAN-8, Code 128, Code 39, ITF, Aztec,
  Data Matrix and PDF417. Codes that cannot be redrawn exactly keep their photo.
- **Works without a connection.** Each device can keep an offline copy for 7 days.
- **Gift card balances** follow from payments and top-ups.
- **Reminders** arrive 30 and 7 days before something expires, on WhatsApp or any other channel Hermes supports.
- **Daily backups**, 14 of them, including photos.
- The page and the reminders are in English and German.

## Requirements

- Hermes Agent 1.0.0 or newer
- HTTPS for the live camera and the offline copy, because browsers block both on plain HTTP (except on `localhost`).
  Scanning photos works without it.

## Install

1. Install the plugin. Say yes when Hermes asks about the Python dependency (`zxing-cpp`, the barcode reader).

   ```bash
   hermes plugins install Marlon154/hermes-vouchers --enable
   ```

2. Restart Hermes, so that it loads the plugin's API.

   ```bash
   hermes gateway restart
   ```

3. **Switch on the page.** It has its own switch, which is off after every new installation: open the Webapp, go to
   **Hermes Market → Plugins → Installed** and switch on **Vouchers**. It then appears in the sidebar.

   The page's address is `https://<your Webapp>/#/vouchers`. The `#` comes before the path.

4. Create the daily job for reminders and backups. Choose any target that `hermes cron create --deliver` accepts.

   ```bash
   hermes vouchers setup --deliver whatsapp --time 09:00 --timezone Europe/Berlin
   ```

Nothing works as expected? See [Troubleshooting](docs/operations.md#troubleshooting).

## Documentation

| | |
|---|---|
| [Using it](docs/usage.md) | Scanning, gift cards, offline copy, chat |
| [Running it](docs/operations.md) | Reminders, backups, restore, updates, privacy, troubleshooting |
| [Architecture](docs/architecture.md) | How the parts fit together, data model, API and tools |
| [Development](docs/development.md) | Tests, checks, releases |
| [Decisions](docs/decisions/README.md) | What was decided, why, and what was rejected |
| [Changelog](CHANGELOG.md) | What changed |
