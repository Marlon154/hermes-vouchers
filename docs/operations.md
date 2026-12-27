# Running it

`~/.hermes` below means your Hermes home directory. If you set `HERMES_HOME`, for example in a container, use that path.
A named profile has its own home, and with it its own vouchers.

## Where the data is

Everything is in `~/.hermes/plugin-data/vouchers/`, outside the plugin itself, so updates and reinstalls do not touch it.

| Path | Content |
|---|---|
| `vouchers.db` | SQLite database |
| `files/` | Photos and PDFs under random names |
| `backups/YYYY-MM-DD/` | Daily snapshots |
| `shown/` | Barcode pictures sent by chat. Pictures older than an hour are deleted when the next one is sent |

The directory can only be read by the user that runs Hermes.

## Reminders

`hermes vouchers setup` creates one Hermes cron job. It runs without a language model, so it costs nothing.

```bash
hermes vouchers setup --deliver whatsapp --time 09:00 --timezone Europe/Berlin
```

- You get a message when an item has 30 days left, and again when it has 7. Everything due on a day is in one message.
- On days when nothing is due, there is no message.
- If Hermes was off on the day, the reminder comes on the next run.
- If you change the expiry date, the item reminds again.
- Used, archived and expired items and empty gift cards do not remind.
- Codes are masked, because the message is stored in your chat history.

The language is Hermes' display language. To choose another one, run `hermes plugins config vouchers`, or use the
plugin's settings in the Webapp.

To see what would be sent now, run the job by hand. This counts as the reminder: the same items are not sent again.

```bash
hermes vouchers daily
```

To change the time or the target, find the job's id and edit it.

```bash
hermes cron list
```

```bash
hermes cron edit <id> --deliver telegram
```

## Backups

The daily job also writes a complete snapshot, database and files, to `backups/YYYY-MM-DD/`. The newest 14 are kept. If a
backup fails, the job sends you a message.

Files are hard links, so 14 backups of the same photos need the space of one. It also means that the snapshots are on the
same disk. **They protect against mistakes, not against a broken disk.** Include `plugin-data/vouchers/` in your normal
server backup.

### Restore

1. Stop Hermes.

   ```bash
   hermes gateway stop
   ```

2. Keep the current state, just in case.

   ```bash
   mv ~/.hermes/plugin-data/vouchers ~/.hermes/plugin-data/vouchers.old
   ```

3. Copy the snapshot into place. Replace the date.

   ```bash
   cp -a ~/.hermes/plugin-data/vouchers.old/backups/2026-06-01 ~/.hermes/plugin-data/vouchers
   ```

4. Start Hermes and check the Vouchers page. Then you can delete `vouchers.old`, which also holds the other backups.

   ```bash
   hermes gateway start
   ```

## Update

```bash
hermes plugins update vouchers
```

```bash
hermes gateway restart
```

`hermes plugins list` shows the installed version, and the [changelog](../CHANGELOG.md) what changed. Hermes installs the
newest commit on `main`. To stay on a certain release, install its full commit id, which is on the
[releases page](https://github.com/Marlon154/hermes-vouchers/releases):

```bash
hermes plugins install Marlon154/hermes-vouchers --ref <commit id> --enable
```

The database is upgraded on first use. An older plugin version refuses a newer database instead of damaging it.

## Replacing version 1.0.0

Version 1.0.0 was a tab in the old Hermes dashboard and is not in this repository. Both versions are called `vouchers`, so
only one can be installed.

1. Remove the cron job of 1.0.0, or you get every reminder twice.

   ```bash
   hermes cron list --all
   ```

   ```bash
   hermes cron remove <id>
   ```

2. Move the old plugin out of the way. Its database is not read by this version, so keep the directory if it contains
   items.

   ```bash
   mv ~/.hermes/plugins/vouchers ~/vouchers-1.0.0
   ```

3. Follow the [installation](../README.md#install).

## Remove

```bash
hermes plugins remove vouchers
```

Your vouchers stay in `plugin-data/vouchers/`. Also remove the cron job with `hermes cron remove <id>`, and turn off the
offline copy on each device first, because it lives in the browser.

## Privacy and security

- The API needs a Hermes login. Everyone who can log in to this Hermes sees the same vouchers; there are no separate
  users.
- Lists and reminders show at most the last four characters of a code, and none of a code shorter than eight. PINs are
  only sent when someone asks for one.
- Codes, PINs and photos are **not encrypted** on the server or in the backups. Use disk encryption if you need it.
- What you add or ask by chat goes to the language model you configured, including the code, and the PIN if you ask for it.
  Items that you only handle on the page never reach a model.
- The empty offline page is reachable without a login, like all static plugin files in Hermes. It contains no data: the
  vouchers are only in the browser that stored them.
- The plugin makes no network requests of its own.

## Troubleshooting

**Vouchers is not in the sidebar.** The page has its own switch: Webapp → Hermes Market → Plugins → Installed → Vouchers.
`hermes plugins enable` only switches on the tools and the API.

**The address opens the home page or the Market.** The Webapp's addresses have the `#` first: `/#/vouchers`. An address
like `/vouchers` or `/vouchers#/` is not known to the Webapp, which then shows its home page. The same happens with
`/#/vouchers` while the page is switched off.

**A tab from version 1.0.0 is missing.** Hermes has two web interfaces. The old dashboard (port 9119) is being removed
from Hermes. This plugin's page is in the Webapp, which the gateway serves on port 9120 by default. If a reverse proxy
stands in front, it must point to the Webapp.

**"The vouchers could not be loaded" with 404.** The API is not loaded yet. Run `hermes gateway restart`, and check that
`hermes plugins list` shows `vouchers` as enabled.

**There is no camera button.** The page is not opened over HTTPS, or the browser has no camera support. Use **From photo**.

**The camera is not available.** The browser or the system denies access. Allow the camera for the site. A reverse proxy
that sends a `Permissions-Policy` header must include `camera=(self)`.

**The offline section says it needs HTTPS.** Browsers only allow offline pages in secure contexts. Hermes Desktop has no
offline page either; use the Webapp on the phone.

**No reminders arrive.** Run `hermes cron list` and check the last run and the target. Then run `hermes vouchers daily`:
if it prints the reminder, the plugin works and the delivery target is the problem.

**Error messages are in English although the page is German.** Messages that come from the server, such as "The balance is
only 37.50 EUR", are not translated.
