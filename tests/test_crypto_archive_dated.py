"""scripts/data/crypto_dated.py: which contracts and files it takes; nothing from 2025 on."""

from __future__ import annotations

import importlib.util
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "data" / "crypto_dated.py"
SPEC = importlib.util.spec_from_file_location("crypto_dated", SCRIPT)
cd = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(cd)


def test_only_btc_and_eth_dated_contracts():
    assert cd.expiry("BTCUSDT_210326", "um") == "2021-03-26"
    assert cd.expiry("ETHUSD_241227", "cm") == "2024-12-27"
    for symbol, market in [("BTCUSDT", "um"), ("BTCUSD_PERP", "cm"), ("BNBUSD_210326", "cm")]:
        assert cd.expiry(symbol, market) is None


def test_no_file_after_2024_and_daily_only_where_no_month():
    def keys(*dates):
        return [(f"x/S-1d-{d}.zip", 1) for d in dates]

    files = keys("2024-11", "2024-11-05", "2024-12-02", "2025-01", "2025-01-01")
    assert [cd.ca.file_date(k) for k, _ in cd.wanted(files)] == ["2024-11", "2024-12-02"]
