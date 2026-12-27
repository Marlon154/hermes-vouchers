"""Everything this plugin needs from Hermes at run time. All other modules stay independent of it."""

from __future__ import annotations

from datetime import date, datetime
from zoneinfo import ZoneInfo

from .core.store import Store

PLUGIN = "vouchers"


def _config() -> dict:
    from hermes_cli.config import load_config

    return load_config() or {}


def today() -> date:
    """Today in the time zone set in Hermes, which matters on servers that run in UTC."""
    zone = _config().get("timezone")
    try:
        return datetime.now(ZoneInfo(zone) if zone else None).date()
    except (KeyError, ValueError):  # unknown zone name: Hermes itself falls back to the server's time too
        return datetime.now().date()


def open_store() -> Store:
    """The store of the active profile. Resolved per call, because a gateway can serve several profiles."""
    from plugins.plugin_storage import plugin_data_dir

    return Store(plugin_data_dir(PLUGIN), today)


def language(setting: str | None) -> str:
    """The plugin's language setting, or Hermes' display language when it is not set."""
    return setting or (_config().get("display") or {}).get("language") or "en"
