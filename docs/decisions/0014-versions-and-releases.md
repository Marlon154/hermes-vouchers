# 0014: Versions and releases

Date: 2026-12-27 · Status: Accepted

## Situation

The version is in four files, each read by something else. Hermes shows the version from `plugin.yaml`, but it does not
use it to find updates: it compares the installed commit with the newest commit on the repository's default branch.

## Decision

**Numbers** follow [Semantic Versioning](https://semver.org), seen from the user:

| Raise | When |
|---|---|
| Major, 3.0.0 | An update needs action: Hermes must be newer, a tool or command is gone, or data is not carried over |
| Minor, 2.1.0 | Something new, or a database change that happens by itself |
| Patch, 2.0.1 | Only fixes |

**Branches.** `main` is the default and only permanent branch, and always usable. Changes are made on short-lived branches
named after the change.

**Releases.** `scripts/release.py` sets the version everywhere. A tag `vX.Y.Z` on `main` starts a GitHub workflow that runs
all checks, compares tag, files and changelog, and publishes the release.

**Changelog.** `CHANGELOG.md` is written by hand, for users.

## Consequences

- The version cannot differ between files, because a test and the release workflow compare them.
- Users can get commits between two releases. That is why `main` has to work at all times.
- The first version is 2.0.0, because 1.0.0 existed before this repository (see
  [0001](0001-new-plugin-for-the-webapp.md)).

## Rejected

- **Version from the Git tag only.** Hermes reads `plugin.yaml` from the installed files.
- **Version and changelog generated from commit messages.** Commit messages are written for developers, not for users.
- **Hermes' `update_url`, which offers only releases.** It needs a feed file that must be kept up to date, and is hardly
  documented. Possible later.
- **A `develop` branch.** Too much for a small project.
