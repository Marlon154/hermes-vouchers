import shutil
from datetime import date

import pytest
from support import ROOT, load

release = load("vouchers_release", ROOT / "scripts" / "release.py")


@pytest.fixture
def copy(tmp_path, monkeypatch):
    """The versioned files in a directory that the test may change, all at version 2.0.0."""
    for name in (*release.FILES, "CHANGELOG.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / name, tmp_path / name)
    monkeypatch.setattr(release, "ROOT", tmp_path)
    for name in release.FILES:
        match = release._find(name)
        text = (tmp_path / name).read_text()
        (tmp_path / name).write_text(text[:match.start(1)] + "2.0.0" + text[match.end(1):])
    (tmp_path / "CHANGELOG.md").write_text(
        "# Changelog\n\n## Unreleased\n\n- [New](docs/a.md)\n\n## 2.0.0 - 2026-01-01\n\n- First\n")
    return tmp_path


def test_this_repository_is_consistent():
    assert release.problems() == []


def test_set_changes_every_file_and_the_changelog(copy):
    release.set_version("2.1.0", date(2026, 6, 1))
    assert release.current() == "2.1.0" and release.problems("v2.1.0") == []
    assert release.notes() == f"- [New]({release.REPOSITORY}/blob/v2.1.0/docs/a.md)"
    changelog = (copy / "CHANGELOG.md").read_text()
    assert "## Unreleased\n\n## 2.1.0 - 2026-06-01\n\n- [New](docs/a.md)\n\n## 2.0.0" in changelog
    with pytest.raises(SystemExit, match="nothing under"):
        release.set_version("2.2.0", date(2026, 6, 2))


@pytest.mark.parametrize("version", ["2.0.0", "1.9.9", "2.1", "v2.1.0", "2.01.0"])
def test_bad_versions_change_nothing(copy, version):
    before = {name: (copy / name).read_text() for name in release.FILES}
    with pytest.raises(SystemExit):
        release.set_version(version, date(2026, 6, 1))
    assert before == {name: (copy / name).read_text() for name in release.FILES}


def test_check_finds_differences(copy):
    assert release.problems("v2.0.1") == ["the tag is v2.0.1, but the version is 2.0.0"]
    manifest = copy / "dashboard" / "manifest.json"
    manifest.write_text(manifest.read_text().replace("2.0.0", "1.0.0"))
    assert release.problems() == ["dashboard/manifest.json has version 1.0.0, but plugin.yaml has 2.0.0"]
    (copy / "CHANGELOG.md").write_text("# Changelog\n")
    assert "CHANGELOG.md has no section for 2.0.0" in release.problems()
