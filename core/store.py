"""The one SQLite store behind the agent tools, the API, the CLI and the reminders."""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import sqlite3
from collections.abc import Callable, Iterator
from contextlib import closing, contextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from . import codes

KINDS = ("voucher", "coupon", "gift_card", "loyalty_card")
STATUSES = ("active", "used", "archived")
TRANSACTION_KINDS = ("payment", "top_up", "correction")
MAX_FILE_BYTES = 10 * 1024 * 1024
MASK = "····"

TEXT_LIMITS = {"name": 200, "merchant": 200, "code": 2000, "pin": 100, "discount": 200, "notes": 4000}
FIELDS = ("kind", "status", *TEXT_LIMITS, "code_type", "value", "currency", "expires_on")

MIGRATIONS: tuple[tuple[str, ...], ...] = (
    (
        """CREATE TABLE items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            kind TEXT NOT NULL CHECK (kind IN ('voucher', 'coupon', 'gift_card', 'loyalty_card')),
            status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'used', 'archived')),
            name TEXT NOT NULL CHECK (length(name) > 0),
            merchant TEXT NOT NULL DEFAULT '',
            code TEXT NOT NULL DEFAULT '',
            code_type TEXT NOT NULL DEFAULT 'none',
            pin TEXT NOT NULL DEFAULT '',
            value_cents INTEGER CHECK (value_cents >= 0),
            currency TEXT NOT NULL DEFAULT 'EUR' CHECK (length(currency) = 3),
            discount TEXT NOT NULL DEFAULT '',
            expires_on TEXT,
            notes TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            CHECK (kind <> 'gift_card' OR value_cents IS NULL)
        )""",
        """CREATE TABLE transactions (
            id INTEGER PRIMARY KEY,
            item_id INTEGER NOT NULL REFERENCES items (id) ON DELETE CASCADE,
            kind TEXT NOT NULL CHECK (kind IN ('opening', 'payment', 'top_up', 'correction')),
            amount_cents INTEGER NOT NULL CHECK (amount_cents <> 0),
            note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        )""",
        "CREATE INDEX transactions_item ON transactions (item_id)",
        """CREATE TABLE files (
            id INTEGER PRIMARY KEY,
            item_id INTEGER NOT NULL REFERENCES items (id) ON DELETE CASCADE,
            stored_name TEXT NOT NULL UNIQUE,
            name TEXT NOT NULL,
            mime TEXT NOT NULL,
            size INTEGER NOT NULL,
            sha256 TEXT NOT NULL,
            created_at TEXT NOT NULL,
            UNIQUE (item_id, sha256)
        )""",
        """CREATE TABLE reminders (
            item_id INTEGER NOT NULL REFERENCES items (id) ON DELETE CASCADE,
            expires_on TEXT NOT NULL,
            days INTEGER NOT NULL,
            sent_at TEXT NOT NULL,
            PRIMARY KEY (item_id, expires_on, days)
        )""",
    ),
)


class VoucherError(ValueError):
    """Input the user can fix. The message is shown to them as written."""


class NotFound(VoucherError):
    pass


def parse_amount(value: Any, *, signed: bool = False) -> int:
    """Cents from ``"12.50"``, ``"12,50"`` or a number. Ambiguous input such as ``1.234`` is refused."""
    match = re.fullmatch(r"(-?)([0-9]{1,9})(?:[.,]([0-9]{1,2}))?", str(value).strip())
    if match is None or isinstance(value, bool) or (match[1] and not signed):
        raise VoucherError(f"{value!r} is not a valid amount. Use a form like 12.50, without thousands separators.")
    cents = int(match[2]) * 100 + int((match[3] or "").ljust(2, "0"))
    return -cents if match[1] else cents


def format_amount(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    return f"{sign}{abs(cents) // 100}.{abs(cents) % 100:02d}"


def mask_code(code: str) -> str:
    """Only long codes show an ending: four of six characters would give most of a short code away."""
    if not code:
        return ""
    return MASK + code[-4:] if len(code) >= 8 else MASK


def sniff_mime(data: bytes) -> str | None:
    """File type from the content. The name and the client's content type are never trusted."""
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    return None


_EXTENSIONS = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "application/pdf": ".pdf"}


def timestamp() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def _choice(field: str, value: Any, allowed: tuple[str, ...]) -> str:
    if value not in allowed:
        raise VoucherError(f"{field} must be one of: {', '.join(allowed)}.")
    return value


def clean(changes: dict[str, Any]) -> dict[str, Any]:
    """Validated column values for the given input fields. Unknown fields are an error, not ignored."""
    unknown = set(changes) - set(FIELDS)
    if unknown:
        raise VoucherError(f"Unknown field: {', '.join(sorted(unknown))}.")
    row: dict[str, Any] = {}
    for field, value in changes.items():
        if field in TEXT_LIMITS:
            value = "" if value is None else value
            if not isinstance(value, str):
                # A code that arrives as a number has already lost its leading zeros.
                raise VoucherError(f"{field} must be text in quotes, so that leading zeros are kept.")
            if field != "code":  # a code may start or end with a space, and trimming it would change the barcode
                value = value.strip()
            if len(value) > TEXT_LIMITS[field]:
                raise VoucherError(f"{field} is longer than {TEXT_LIMITS[field]} characters.")
            if field == "name" and not value:
                raise VoucherError("name is required.")
            row[field] = value
        elif field == "kind":
            row[field] = _choice(field, value, KINDS)
        elif field == "status":
            row[field] = _choice(field, value, STATUSES)
        elif field == "code_type":
            row[field] = _choice(field, value or "none", codes.CODE_TYPES)
        elif field == "currency":
            if not re.fullmatch(r"[A-Za-z]{3}", str(value)):
                raise VoucherError("currency must be a three-letter code such as EUR.")
            row[field] = value.upper()
        elif field == "value":
            row["value_cents"] = None if value in (None, "") else parse_amount(value)
        elif field == "expires_on":
            if value in (None, ""):
                row[field] = None
                continue
            try:
                row[field] = date.fromisoformat(value).isoformat()
            except (TypeError, ValueError):
                raise VoucherError(f"{value!r} is not a valid date. Use YYYY-MM-DD.") from None
    return row


def _check_code(code: str, code_type: str) -> None:
    if code_type in codes.RENDERABLE:
        if not code:
            raise VoucherError(f"A {code_type} barcode needs a code.")
        try:
            codes.check(code, code_type)
        except codes.CodeError as exc:
            raise VoucherError(str(exc)) from None


class Store:
    """Opens a connection per operation, so it is safe to share between threads and processes."""

    def __init__(self, data_dir: Path, today: Callable[[], date] = date.today) -> None:
        self.data_dir = Path(data_dir)
        self.today = today
        self.db_path = self.data_dir / "vouchers.db"
        self.files_dir = self.data_dir / "files"
        self.backups_dir = self.data_dir / "backups"
        self.files_dir.mkdir(parents=True, exist_ok=True)
        for directory in (self.data_dir, self.files_dir):
            os.chmod(directory, 0o700)
        self._migrate()

    def connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    @contextmanager
    def write(self) -> Iterator[sqlite3.Connection]:
        with closing(self.connect()) as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                yield conn
            except BaseException:
                conn.execute("ROLLBACK")
                raise
            conn.execute("COMMIT")

    def _migrate(self) -> None:
        with closing(self.connect()) as conn:
            if conn.execute("PRAGMA user_version").fetchone()[0] == len(MIGRATIONS):
                return
        os.chmod(self.db_path, 0o600)
        with self.write() as conn:
            # Read again under the write lock: another process may have migrated in between.
            version = conn.execute("PRAGMA user_version").fetchone()[0]
            if version > len(MIGRATIONS):
                raise RuntimeError(
                    f"{self.db_path} has schema version {version}, newer than this plugin supports. Update the plugin.")
            for statements in MIGRATIONS[version:]:
                for statement in statements:
                    conn.execute(statement)
            conn.execute(f"PRAGMA user_version = {len(MIGRATIONS)}")

    # --- Reading ---------------------------------------------------------------------------------

    _SELECT = """SELECT items.*, (SELECT COALESCE(SUM(amount_cents), 0) FROM transactions
                 WHERE item_id = items.id) AS balance_cents FROM items"""

    def _public(self, row: sqlite3.Row) -> dict[str, Any]:
        """What lists show: enough to recognise an item, never its full code or PIN."""
        item = dict(row)
        del item["code"], item["pin"]
        if item["kind"] != "gift_card":
            item["balance_cents"] = None
        item["code_masked"] = mask_code(row["code"])
        item["has_pin"] = bool(row["pin"])
        item["days_left"] = (
            (date.fromisoformat(item["expires_on"]) - self.today()).days if item["expires_on"] else None)
        return item

    def list(self, *, query: str = "", kind: str | None = None, status: str | None = "active",
             within_days: int | None = None) -> list[dict[str, Any]]:
        """Masked items, soonest expiry first. ``status=None`` returns every status."""
        if kind:
            _choice("kind", kind, KINDS)
        if status:
            _choice("status", status, STATUSES)
        with closing(self.connect()) as conn:
            rows = conn.execute(
                f"{self._SELECT} WHERE (? IS NULL OR kind = ?) AND (? IS NULL OR status = ?)"
                " ORDER BY expires_on IS NULL, expires_on, name COLLATE NOCASE, id",
                (kind or None, kind or None, status or None, status or None)).fetchall()
        words = query.casefold().split()  # SQLite's LIKE only folds ASCII, so "MÜLLER" would miss "Müller"
        items = []
        for row in rows:
            haystack = " ".join((row["name"], row["merchant"], row["discount"], row["notes"])).casefold()
            item = self._public(row)
            if all(word in haystack for word in words) and (
                    within_days is None or (item["days_left"] is not None and 0 <= item["days_left"] <= within_days)):
                items.append(item)
        return items

    def get(self, item_id: int) -> dict[str, Any]:
        """One item with its full code, files and transactions. The PIN needs :meth:`pin`."""
        with closing(self.connect()) as conn:
            row = conn.execute(f"{self._SELECT} WHERE id = ?", (item_id,)).fetchone()
            if row is None:
                raise NotFound(f"There is no item {item_id}.")
            item = self._public(row)
            item["code"] = row["code"]
            item["transactions"] = [dict(r) for r in conn.execute(
                "SELECT id, kind, amount_cents, note, created_at FROM transactions WHERE item_id = ? ORDER BY id DESC",
                (item_id,))]
            item["files"] = [dict(r) for r in conn.execute(
                "SELECT id, name, mime, size, created_at FROM files WHERE item_id = ? ORDER BY id", (item_id,))]
        return item

    def pin(self, item_id: int) -> str:
        with closing(self.connect()) as conn:
            row = conn.execute("SELECT pin FROM items WHERE id = ?", (item_id,)).fetchone()
        if row is None:
            raise NotFound(f"There is no item {item_id}.")
        return row["pin"]

    # --- Writing ---------------------------------------------------------------------------------

    @staticmethod
    def validate_new(fields: dict[str, Any]) -> dict[str, Any]:
        """The row :meth:`add` would insert, or a :class:`VoucherError`. Writes nothing."""
        for required in ("kind", "name"):
            if not fields.get(required):
                raise VoucherError(f"{required} is required.")
        row = clean(fields)
        _check_code(row.get("code", ""), row.get("code_type", "none"))
        return row

    def add(self, fields: dict[str, Any]) -> int:
        """Insert an item. A gift card's ``value`` becomes its opening transaction."""
        row = self.validate_new(fields)
        opening = row.pop("value_cents", None) if row["kind"] == "gift_card" else None
        now = timestamp()
        row.update(created_at=now, updated_at=now)
        with self.write() as conn:
            item_id = conn.execute(
                f"INSERT INTO items ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",
                tuple(row.values())).lastrowid
            if opening:
                conn.execute(
                    "INSERT INTO transactions (item_id, kind, amount_cents, created_at) VALUES (?, 'opening', ?, ?)",
                    (item_id, opening, now))
        return item_id

    def update(self, item_id: int, changes: dict[str, Any]) -> None:
        row = clean(changes)
        if not row:
            raise VoucherError("Nothing to change.")
        with self.write() as conn:
            current = conn.execute("SELECT * FROM items WHERE id = ?", (item_id,)).fetchone()
            if current is None:
                raise NotFound(f"There is no item {item_id}.")
            kind = row.get("kind", current["kind"])
            if kind != current["kind"] and "gift_card" in (kind, current["kind"]):
                raise VoucherError("An item cannot be changed to or from a gift card. Add it again instead.")
            if kind == "gift_card" and row.get("value_cents") is not None:
                raise VoucherError("A gift card's balance comes from its transactions. Record a top-up or correction.")
            if "code" in row or "code_type" in row:
                _check_code(row.get("code", current["code"]), row.get("code_type", current["code_type"]))
            row["updated_at"] = timestamp()
            conn.execute(f"UPDATE items SET {', '.join(f'{key} = ?' for key in row)} WHERE id = ?",
                         (*row.values(), item_id))

    def transact(self, item_id: int, kind: str, amount: Any, note: str = "") -> int:
        """Record a payment, top-up or signed correction and return the new balance in cents."""
        _choice("type", kind, TRANSACTION_KINDS)
        cents = parse_amount(amount, signed=kind == "correction")
        if cents == 0:
            raise VoucherError("The amount must not be zero.")
        if kind == "payment":
            cents = -cents
        with self.write() as conn:
            row = conn.execute(f"{self._SELECT} WHERE id = ?", (item_id,)).fetchone()
            if row is None:
                raise NotFound(f"There is no item {item_id}.")
            if row["kind"] != "gift_card":
                raise VoucherError("Only gift cards have a balance.")
            balance = row["balance_cents"] + cents
            if balance < 0:
                raise VoucherError(
                    f"The balance is only {format_amount(row['balance_cents'])} {row['currency']}.")
            conn.execute(
                "INSERT INTO transactions (item_id, kind, amount_cents, note, created_at) VALUES (?, ?, ?, ?, ?)",
                (item_id, kind, cents, str(note or "").strip()[:500], timestamp()))
        return balance

    def delete(self, item_id: int) -> None:
        with self.write() as conn:
            names = [r["stored_name"] for r in conn.execute(
                "SELECT stored_name FROM files WHERE item_id = ?", (item_id,))]
            if not conn.execute("DELETE FROM items WHERE id = ?", (item_id,)).rowcount:
                raise NotFound(f"There is no item {item_id}.")
        for name in names:
            (self.files_dir / name).unlink(missing_ok=True)

    # --- Files -----------------------------------------------------------------------------------

    def add_file(self, item_id: int, data: bytes, name: str) -> int:
        """Store a photo or PDF. Uploading the same file twice returns the first copy."""
        mime = check_file(data)
        digest = hashlib.sha256(data).hexdigest()
        stored_name = secrets.token_hex(16) + _EXTENSIONS[mime]
        shown_name = Path(name or "").name[:200] or stored_name
        path = self.files_dir / stored_name
        try:
            with self.write() as conn:
                if conn.execute("SELECT 1 FROM items WHERE id = ?", (item_id,)).fetchone() is None:
                    raise NotFound(f"There is no item {item_id}.")
                known = conn.execute("SELECT id FROM files WHERE item_id = ? AND sha256 = ?",
                                     (item_id, digest)).fetchone()
                if known:
                    return known["id"]
                with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as handle:
                    handle.write(data)
                return conn.execute(
                    "INSERT INTO files (item_id, stored_name, name, mime, size, sha256, created_at)"
                    " VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (item_id, stored_name, shown_name, mime, len(data), digest, timestamp()),
                ).lastrowid
        except BaseException:
            path.unlink(missing_ok=True)
            raise

    def read_file(self, file_id: int) -> tuple[dict[str, Any], bytes]:
        with closing(self.connect()) as conn:
            row = conn.execute("SELECT * FROM files WHERE id = ?", (file_id,)).fetchone()
        if row is None:
            raise NotFound(f"There is no file {file_id}.")
        try:
            data = (self.files_dir / row["stored_name"]).read_bytes()
        except FileNotFoundError:
            raise NotFound(f"File {file_id} is missing on disk. Restore it from a backup.") from None
        return {"id": row["id"], "name": row["name"], "mime": row["mime"]}, data

    def delete_file(self, file_id: int) -> None:
        with self.write() as conn:
            row = conn.execute("DELETE FROM files WHERE id = ? RETURNING stored_name", (file_id,)).fetchone()
        if row is None:
            raise NotFound(f"There is no file {file_id}.")
        (self.files_dir / row["stored_name"]).unlink(missing_ok=True)


def check_file(data: bytes) -> str:
    """The file's type, or a :class:`VoucherError` when it is too large or not a photo or PDF."""
    if len(data) > MAX_FILE_BYTES:
        raise VoucherError(f"The file is larger than {MAX_FILE_BYTES // (1024 * 1024)} MB.")
    mime = sniff_mime(data)
    if mime is None:
        raise VoucherError("Only JPEG, PNG and WebP images and PDF files are supported.")
    return mime
