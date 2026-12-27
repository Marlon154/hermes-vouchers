"""The daily job: expiry reminders, then a backup."""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
from contextlib import closing
from datetime import date
from pathlib import Path
from typing import Any

from .store import Store, format_amount, timestamp

THRESHOLDS = (30, 7)
KEEP_BACKUPS = 14

_TEXTS = {
    "en": {
        "title": "🎟️ Expiring soon:", "today": "today", "tomorrow": "tomorrow", "days": "in {n} days",
        "backup": "⚠️ The voucher backup failed: {error}",
    },
    "de": {
        "title": "🎟️ Läuft bald ab:", "today": "heute", "tomorrow": "morgen", "days": "in {n} Tagen",
        "backup": "⚠️ Das Gutschein-Backup ist fehlgeschlagen: {error}",
    },
}


def texts(language: str) -> dict[str, str]:
    return _TEXTS.get(str(language or "").lower()[:2], _TEXTS["en"])


def due(store: Store) -> list[dict[str, Any]]:
    """Active items that crossed a threshold nobody was reminded about yet.

    An item that enters the list late (the server was off on the day, or it was added with five
    days left) is still reminded, once, for the closest threshold.
    """
    with closing(store.connect()) as conn:
        sent = {tuple(row) for row in conn.execute("SELECT item_id, expires_on, days FROM reminders")}
    items = []
    for item in store.list(within_days=max(THRESHOLDS)):
        if item["kind"] == "gift_card" and item["balance_cents"] == 0:
            continue
        closest = min(days for days in THRESHOLDS if item["days_left"] <= days)
        if (item["id"], item["expires_on"], closest) not in sent:
            items.append(item)
    return items


def mark_sent(store: Store, items: list[dict[str, Any]]) -> None:
    now = timestamp()
    with store.write() as conn:
        conn.executemany(
            "INSERT OR IGNORE INTO reminders (item_id, expires_on, days, sent_at) VALUES (?, ?, ?, ?)",
            [(item["id"], item["expires_on"], days, now)
             for item in items for days in THRESHOLDS if item["days_left"] <= days])


def message(items: list[dict[str, Any]], language: str) -> str:
    """The reminder text, or an empty string when nothing is due. Codes stay masked."""
    if not items:
        return ""
    t = texts(language)
    german = t is _TEXTS["de"]
    lines = [t["title"]]
    for item in items:
        left = item["days_left"]
        when = t["today"] if left == 0 else t["tomorrow"] if left == 1 else t["days"].format(n=left)
        day = date.fromisoformat(item["expires_on"])
        cents = item["balance_cents"] if item["kind"] == "gift_card" else item["value_cents"]
        amount = "" if cents is None else format_amount(cents)
        if german:
            amount = amount.replace(".", ",")
        parts = [
            item["name"] + (f" ({item['merchant']})" if item["merchant"] else ""),
            f"{when}, {day:%d.%m.%Y}" if german else f"{when}, {day.isoformat()}",
            f"{amount} {item['currency']}" if amount else item["discount"],
            item["code_masked"],
        ]
        lines.append("• " + " · ".join(part for part in parts if part))
    return "\n".join(lines)


def backup(store: Store) -> Path:
    """A complete snapshot in ``backups/<date>/``: the database and every file.

    Files never change once stored, so they are hard links and cost no extra space.
    """
    target = store.backups_dir / store.today().isoformat()
    partial = target.with_name(target.name + ".partial")
    for interrupted in store.backups_dir.glob("*.partial"):
        shutil.rmtree(interrupted)
    (partial / "files").mkdir(parents=True, mode=0o700)
    os.chmod(store.backups_dir, 0o700)
    with closing(store.connect()) as source, closing(sqlite3.connect(partial / "vouchers.db")) as copy:
        source.backup(copy)
        if copy.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
            raise RuntimeError("the copied database is damaged")
        names = [row[0] for row in copy.execute("SELECT stored_name FROM files")]
    os.chmod(partial / "vouchers.db", 0o600)
    for name in names:
        try:
            os.link(store.files_dir / name, partial / "files" / name)
        except FileNotFoundError:
            continue  # deleted since the snapshot, or already missing: the rest is still worth keeping
        except OSError:
            shutil.copy2(store.files_dir / name, partial / "files" / name)
    shutil.rmtree(target, ignore_errors=True)
    partial.rename(target)
    # By count, not age: if the job pauses for a month, the old backups must survive it.
    snapshots = sorted(p for p in store.backups_dir.iterdir() if re.fullmatch(r"\d{4}-\d\d-\d\d", p.name))
    for old in snapshots[:-KEEP_BACKUPS]:
        shutil.rmtree(old)
    return target
