# Development

You need [uv](https://docs.astral.sh/uv/). The tests do not need Hermes.

```bash
uv run pytest
```

```bash
uv run ruff check .
```

With Hermes installed, also run its own checks:

```bash
hermes plugins validate .
```

```bash
hermes plugins doctor . --ci
```

## What the tests cover

| File | Covers |
|---|---|
| `tests/test_codes.py` | Every barcode type from photo to redrawn picture, GS1, rotation, codes that must be refused |
| `tests/test_store.py` | Validation, amounts, balances, masking, files, permissions, schema version |
| `tests/test_daily.py` | When reminders are due, their text, backups, failures |
| `tests/test_tools.py` | Agent tools, and that the manifest matches the code |
| `tests/test_api.py` | HTTP API, including the content of the offline copy |
| `tests/test_frontend.py` | Both languages complete, all types known to the page, offline page cached completely |

The tests do not run the pages. **Try changes to `desktop/` or `dashboard/offline/` in a real Webapp.**

## Try it in Hermes

Use a separate Hermes home, so your own vouchers stay out of it. Hermes installs from a Git repository, so commit first.

```bash
export HERMES_HOME=/tmp/hermes-test
```

```bash
hermes plugins install "file://$PWD" --enable --yes-deps
```

```bash
hermes webapp
```

Switch on Vouchers under Hermes Market → Plugins. After a new commit, run `hermes plugins update vouchers` and reload the
page. After changes to Python files, also run `hermes gateway restart`.

Browsers treat `localhost` as secure, so camera and offline copy work there without HTTPS.

Check at least:

1. Scan with the camera, save, and scan the barcode shown on the page with another phone.
2. Add an item from a photo with two barcodes, and one from a photo with a GS1 barcode.
3. Turn on the offline copy, disconnect the network, and open the offline page.
4. Dark mode, and a narrow window.

To test the camera without one, start Chromium with `--use-fake-device-for-media-stream` and
`--use-file-for-fake-video-capture=<file>.mjpeg`.

## Rules for `desktop/plugin.js`

- One plain JavaScript module without a build step. Only `@hermes/plugin-sdk`, `react` and `react/jsx-runtime` can be
  imported.
- Use colours from Hermes' CSS variables. Check dark mode: some variables, such as `--ui-bg-input`, do not change with the
  theme.
- Use own CSS classes with the prefix `vv-`. Hermes' stylesheet only contains the utility classes that Hermes itself uses.
- Add every text to both `en` and `de`.

## Decisions

If a change overturns or adds a decision, add a file to [`docs/decisions/`](decisions/README.md) in the same commit.

## Release

1. Set the version in `plugin.yaml`, `pyproject.toml`, `dashboard/manifest.json` and `skills/vouchers/SKILL.md`. A test
   compares the first three.
2. Update `CHANGELOG.md`.
3. Run all checks above and try the plugin in the Webapp.
4. Tag the commit, for example `v2.0.0`.
