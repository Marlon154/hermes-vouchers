"""Static checks. The pages have no build step, so nothing else would notice a missing text or file."""

import re

import pytest
from support import ROOT, codes, store_module

PLUGIN = (ROOT / "desktop" / "plugin.js").read_text()
OFFLINE = ROOT / "dashboard" / "offline"


def texts(language: str) -> set[str]:
    block = re.search(rf"^const {language} = \{{\n(.*?)^\}}", PLUGIN, re.DOTALL | re.MULTILINE)[1]
    return set(re.findall(r"^  (\w+):", block, re.MULTILINE))


def test_both_languages_have_every_text():
    assert texts("en") == texts("de")
    used = set(re.findall(r"\bt\('(\w+)'", PLUGIN))
    assert used - texts("en") == set()


@pytest.mark.parametrize(("prefix", "values"), [
    ("kind", store_module.KINDS), ("status", store_module.STATUSES), ("code", ("none", "other")),
])
def test_every_value_of_the_store_has_a_text(prefix, values):
    assert {f"{prefix}_{value}" for value in values} <= texts("en")


def test_every_transaction_and_barcode_type_is_known():
    assert {"opening", *store_module.TRANSACTION_KINDS} <= texts("en")
    block = re.search(r"const BARCODES = \{(.*?)\}", PLUGIN, re.DOTALL)[1]
    assert set(re.findall(r"(\w+): '", block)) == set(codes.RENDERABLE)


def test_offline_page_is_cached_completely():
    cached = set(re.findall(r"'([\w.]+)'", re.search(r"FILES = \[(.*?)\]", (OFFLINE / "sw.js").read_text())[1]))
    assert cached == {path.name for path in OFFLINE.iterdir()} - {"sw.js"}
