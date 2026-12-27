from __future__ import annotations

from datetime import date

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from support import ROOT, TODAY, load, store_module


class Clock:
    """A date the test can move."""

    def __init__(self) -> None:
        self.day = TODAY

    def __call__(self) -> date:
        return self.day


@pytest.fixture
def clock() -> Clock:
    return Clock()


@pytest.fixture
def store(tmp_path, clock):
    return store_module.Store(tmp_path / "data", clock)


@pytest.fixture
def api(store, monkeypatch):
    """The API as Hermes mounts it: loaded from its file, without the plugin package around it."""
    module = load("vouchers_dashboard_api", ROOT / "dashboard" / "plugin_api.py")
    monkeypatch.setattr(module.host, "open_store", lambda: module.stores.Store(store.data_dir, store.today))
    app = FastAPI()
    app.include_router(module.router)
    return TestClient(app)
