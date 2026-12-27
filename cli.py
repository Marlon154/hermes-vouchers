"""``hermes vouchers``: the daily job and its set-up."""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

from .core import daily
from .host import language, open_store

SCRIPT = "vouchers_daily.py"
# Runs through the hermes command, so an updated plugin needs no new script.
_SCRIPT_TEXT = '''"""Created by `hermes vouchers setup`. Prints due voucher reminders, or nothing."""
import subprocess
import sys

sys.exit(subprocess.run([sys.executable, "-m", "hermes_cli.main", "vouchers", "daily"]).returncode)
'''


def _hermes(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run([sys.executable, "-m", "hermes_cli.main", *args], capture_output=True, text=True)


def run_daily(setting: str | None) -> int:
    """Print due reminders and back up. The output is the message; no output means no message."""
    store = open_store()
    chosen = language(setting)
    items = daily.due(store)
    lines = [daily.message(items, chosen)]
    try:
        daily.backup(store)
    except Exception as exc:  # A broken backup must not swallow the reminders, and must not stay silent either.
        lines.append(daily.texts(chosen)["backup"].format(error=exc))
    text = "\n\n".join(line for line in lines if line)
    if text:
        print(text, flush=True)
    # Only now: if printing fails, tomorrow's run tries again.
    daily.mark_sent(store, items)
    return 0


def run_setup(deliver: str, at: str, timezone: str | None) -> int:
    match = re.fullmatch(r"([01]?\d|2[0-3]):([0-5]\d)", at)
    if not match:
        print(f"{at!r} is not a time. Use HH:MM.", file=sys.stderr)
        return 2
    from hermes_constants import get_hermes_home

    scripts = Path(get_hermes_home()) / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    (scripts / SCRIPT).write_text(_SCRIPT_TEXT, encoding="utf-8")
    listed = _hermes("cron", "list", "--all")
    if listed.returncode:
        print(listed.stderr or listed.stdout, file=sys.stderr)
        return listed.returncode
    if SCRIPT in listed.stdout:
        print("The daily job already exists. Change it with `hermes cron edit`; see `hermes cron list --all`.")
        return 0
    created = _hermes(
        "cron", "create", f"{int(match[2])} {int(match[1])} * * *", "--name", "Voucher reminders",
        "--no-agent", "--script", SCRIPT, "--deliver", deliver, "--no-wrap-response",
        *(("--timezone", timezone) if timezone else ()))
    print(created.stdout, end="")
    print(created.stderr, end="", file=sys.stderr)
    return created.returncode


def build_parser(parser: argparse.ArgumentParser) -> None:
    commands = parser.add_subparsers(dest="vouchers_command", required=True)
    commands.add_parser("daily", help="Print due reminders and write today's backup")
    setup = commands.add_parser("setup", help="Create the daily reminder and backup job")
    setup.add_argument("--deliver", required=True, help="Where reminders go, as in `hermes cron create`, e.g. whatsapp")
    setup.add_argument("--time", default="09:00", help="HH:MM (default: 09:00)")
    setup.add_argument("--timezone", help="Time zone such as Europe/Berlin (default: the one set in Hermes)")


def handler(get_language: Callable[[], str | None]) -> Callable[[argparse.Namespace], int]:
    def handle(args: argparse.Namespace) -> int:
        if args.vouchers_command == "setup":
            return run_setup(args.deliver, args.time, args.timezone)
        return run_daily(get_language())

    return handle
