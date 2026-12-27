#!/usr/bin/env python3
"""Keeps the version the same everywhere.

    release.py set 2.1.0      write the version into all files and close the changelog's "Unreleased" section
    release.py check [TAG]    fail if the files disagree with each other, the changelog or the tag
    release.py notes          print the changelog section of the current version
"""

from __future__ import annotations

import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VERSION = r"(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)"
UNRELEASED = "## Unreleased\n"
REPOSITORY = "https://github.com/Marlon154/hermes-vouchers"

# Hermes reads plugin.yaml. The others belong to formats that have a version field of their own.
FILES = {
    "plugin.yaml": rf"^version: ({VERSION})$",
    "pyproject.toml": rf'^version = "({VERSION})"$',
    "dashboard/manifest.json": rf'^  "version": "({VERSION})",$',
    "skills/vouchers/SKILL.md": rf"^version: ({VERSION})$",
}


def _read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


def _find(name: str) -> re.Match[str]:
    match = re.search(FILES[name], _read(name), re.MULTILINE)
    if match is None:
        sys.exit(f"{name}: no version found")
    return match


def current() -> str:
    return _find("plugin.yaml")[1]


def notes() -> str:
    """The changelog text of the current version, without its heading and with links that work outside the repository."""
    section = re.search(
        rf"^## {re.escape(current())} - \d{{4}}-\d\d-\d\d\n(.*?)(?=^## |\Z)", _read("CHANGELOG.md"),
        re.MULTILINE | re.DOTALL)
    text = section[1].strip() if section else ""
    return re.sub(r"\]\((?!https?:)", f"]({REPOSITORY}/blob/v{current()}/", text)


def problems(tag: str | None = None) -> list[str]:
    version = current()
    found = [f"{name} has version {_find(name)[1]}, but plugin.yaml has {version}"
             for name in FILES if _find(name)[1] != version]
    if not notes():
        found.append(f"CHANGELOG.md has no section for {version}")
    if tag is not None and tag != f"v{version}":
        found.append(f"the tag is {tag}, but the version is {version}")
    return found


def set_version(version: str, today: date) -> None:
    if not re.fullmatch(VERSION, version):
        sys.exit(f"{version!r} is not a version like 2.1.0")
    if tuple(map(int, version.split("."))) <= tuple(map(int, current().split("."))):
        sys.exit(f"{version} is not newer than {current()}")
    changelog = _read("CHANGELOG.md")
    _, found, rest = changelog.partition(UNRELEASED)
    if not found or not rest.split("\n## ")[0].strip():
        sys.exit('CHANGELOG.md has nothing under "## Unreleased". Describe the changes there first.')
    matches = {name: _find(name) for name in FILES}  # find all before writing any
    for name, match in matches.items():
        text = _read(name)
        (ROOT / name).write_text(text[:match.start(1)] + version + text[match.end(1):], encoding="utf-8")
    (ROOT / "CHANGELOG.md").write_text(
        changelog.replace(UNRELEASED, f"{UNRELEASED}\n## {version} - {today.isoformat()}\n", 1), encoding="utf-8")


def main(arguments: list[str]) -> None:
    match arguments:
        case ["set", version]:
            set_version(version, date.today())
            print(f"Version {version} is set. Next: commit, merge to main, then tag v{version}.")
        case ["check", *tag] if len(tag) <= 1:
            if found := problems(*tag):
                sys.exit("\n".join(found))
            print(f"Version {current()} is consistent.")
        case ["notes"]:
            print(notes())
        case _:
            sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
