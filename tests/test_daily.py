import shutil
from argparse import Namespace
from datetime import timedelta

import pytest
from support import TODAY, cli, daily, photo, store_module


def remind(store) -> list[str]:
    items = daily.due(store)
    daily.mark_sent(store, items)
    return [item["name"] for item in items]


def add(store, name="A", days=30, **fields):
    expires_on = (TODAY + timedelta(days=days)).isoformat()
    return store.add({"kind": "voucher", "name": name, "expires_on": expires_on, **fields})


def test_each_threshold_reminds_once(store, clock):
    add(store, days=31)
    sent = []
    for offset in range(40):
        clock.day = TODAY + timedelta(days=offset)
        if remind(store):
            sent.append(31 - offset)
    assert sent == [30, 7]


def test_missed_days_are_caught_up_with_one_reminder(store, clock):
    add(store, days=31)
    clock.day += timedelta(days=26)  # five days left, and neither reminder went out
    assert remind(store) == ["A"]
    assert remind(store) == []


def test_new_date_reminds_again(store):
    item = add(store, days=5)
    assert remind(store) == ["A"]
    store.update(item, {"expires_on": (TODAY + timedelta(days=6)).isoformat()})
    assert remind(store) == ["A"]


def test_items_that_need_no_reminder(store):
    add(store, "expired", days=-1)
    add(store, "empty", kind="gift_card")
    store.update(add(store, "used"), {"status": "used"})
    store.add({"kind": "loyalty_card", "name": "never expires"})
    add(store, "last day", days=0)
    assert remind(store) == ["last day"]


def test_german_message_is_masked(store):
    add(store, "Schuhe", days=7, merchant="Müller", code="123456789012", pin="4711", value="1234,50")
    add(store, "Kaffee", days=1, code="SAVE10", discount="20 %")
    assert daily.message(daily.due(store), "de") == (
        "🎟️ Läuft bald ab:\n"
        "• Kaffee · morgen, 02.06.2026 · 20 % · ····\n"
        "• Schuhe (Müller) · in 7 Tagen, 08.06.2026 · 1234,50 EUR · ····9012")
    assert daily.message(daily.due(store), "fr").startswith("🎟️ Expiring soon:")
    assert daily.message([], "de") == ""


def test_backup_restores_and_keeps_fourteen(store, clock):
    item = add(store)
    data = photo(("0012", "QRCode"))
    file = store.add_file(item, data, "a.jpg")
    for offset in range(20):
        clock.day = TODAY + timedelta(days=offset)
        target = daily.backup(store)
    names = sorted(path.name for path in store.backups_dir.iterdir())
    assert len(names) == 14 and names[-1] == "2026-06-20"
    store.delete(item)  # the backup must not depend on the live files
    restored = store_module.Store(shutil.copytree(target, store.data_dir.parent / "restored"))
    assert restored.get(item)["name"] == "A" and restored.read_file(file)[1] == data


def test_second_backup_on_a_day_replaces_the_first(store):
    daily.backup(store)
    (store.backups_dir / "2026-05-31.partial" / "files").mkdir(parents=True)  # from an interrupted run
    add(store)
    target = daily.backup(store)
    assert len(store_module.Store(target).list()) == 1
    assert [path.name for path in store.backups_dir.iterdir()] == ["2026-06-01"]


@pytest.fixture
def command(store, monkeypatch):
    monkeypatch.setattr(cli, "open_store", lambda: store)
    return lambda: cli.handler(lambda: "de")(Namespace(vouchers_command="daily"))


def test_command_is_silent_without_reminders(command, store, capsys):
    assert command() == 0
    assert capsys.readouterr().out == ""
    assert (store.backups_dir / TODAY.isoformat() / "vouchers.db").is_file()


def test_failed_backup_is_reported_next_to_the_reminder(command, store, capsys, monkeypatch):
    add(store)

    def fail(_):
        raise OSError("disk full")

    monkeypatch.setattr(daily, "backup", fail)
    assert command() == 0
    out = capsys.readouterr().out
    assert "• A · in 30 Tagen" in out and "Backup ist fehlgeschlagen: disk full" in out


def test_unsent_reminder_is_tried_again(command, store, monkeypatch):
    add(store)

    def fail(*_, **__):
        raise BrokenPipeError

    with monkeypatch.context() as patch:
        patch.setattr("builtins.print", fail)
        with pytest.raises(BrokenPipeError):
            command()
    assert remind(store) == ["A"]


