# Development

You need [uv](https://docs.astral.sh/uv/). The tests do not need Hermes.

```bash
uv run pytest
```

```bash
uv run ruff check .
```

GitHub runs both on every push to `main` and every pull request, with Python 3.11 and 3.14.

With Hermes installed, also run its own checks. GitHub does not run them, because the Hermes package on PyPI is too old:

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
| `tests/test_release.py` | The version script, and that all files have the same version |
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

## Branches

`main` is the only permanent branch and must always work: Hermes offers every new commit on it as an update. Make changes
on a short-lived branch named after the change, such as `fix/offline-expiry` or `feature/gs1-barcodes`, and merge it when
the checks on GitHub pass. Add a line under "Unreleased" in `CHANGELOG.md` for everything a user would notice.

## Release

[Decision 0014](decisions/0014-versions-and-releases.md) says which number to raise.

1. Run all checks above and try the plugin in the Webapp.
2. Set the version. This changes every file that contains it, and gives the "Unreleased" section its number and date.

   ```bash
   uv run scripts/release.py set 2.1.0
   ```

3. Commit this as `Release 2.1.0` and merge it to `main`.
4. Tag that commit and push the tag.

   ```bash
   git tag -a v2.1.0 -m "Release 2.1.0"
   ```

   ```bash
   git push origin v2.1.0
   ```

GitHub then runs the checks again, compares the tag with the version, and publishes a release with the text from the
changelog. If a check fails, nothing is published. Never move or reuse a published tag; release the next patch version
instead.
