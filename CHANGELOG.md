# Changelog

Versions follow [Semantic Versioning](https://semver.org); [decision 0014](docs/decisions/0014-versions-and-releases.md)
says what that means here. Write every notable change under "Unreleased".

## Unreleased

## 2.0.0 - 2026-12-27

A new implementation for the Hermes Webapp. It shares its plugin name with the earlier 1.0.0, which had a tab in the old
Hermes dashboard and was never published here, and replaces it. It does not read the database of 1.0.0; see
[Replacing version 1.0.0](docs/operations.md#replacing-version-100).

- Page in the Webapp and in Hermes Desktop, in English and German
- Live camera scanning, photo scanning, and scanning by chat
- Barcodes are only redrawn if the result is identical to the original; otherwise the photo is kept
- Offline copy per device, valid for 7 days
- Gift cards with payments, top-ups and corrections
- Reminders 30 and 7 days before expiry, and daily backups with files
- Seven agent tools and a skill
