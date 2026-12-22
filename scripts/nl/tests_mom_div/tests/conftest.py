"""Toy data and a throw-away project root for the ``mom_div`` tests.

The autouse fixture points the registry, the read log and the pre-registrations
(``QUANTDESK_NL_ROOT``) and the result folder (``QUANTDESK_STORE``) at a temporary folder, so no
test can touch the real files.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
for _p in (str(HERE.parent), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root


def toy_data(days: pd.DatetimeIndex, n_stocks: int = 24, seed: int = 0,
             prefix: str = "SYN") -> dict:
    """What ``stockpanel.fetch`` returns, made up: a market, three style series and ``n_stocks``
    stocks that are all members, liquid and dear enough."""
    rng = np.random.default_rng(seed)
    names = [f"{prefix}{k:02d}" for k in range(n_stocks)]
    size = len(days)
    market = rng.normal(0.0003, 0.01, size)
    style = rng.normal(0.0, 0.004, (size, 3))
    factors = pd.DataFrame(
        {name: 100 * np.cumprod(1 + market + shift) for name, shift in
         zip(("SPY", "IWM", "IWD", "IWF"),
             (0 * market, style[:, 0], style[:, 1], style[:, 2]), strict=True)},
        index=days)
    drift = rng.normal(0.0002, 0.0006, n_stocks)
    returns = market[:, None] + drift + rng.normal(0, 0.015, (size, n_stocks))
    close = pd.DataFrame(40 * np.cumprod(1 + returns, axis=0), index=days, columns=names)
    rf = pd.Series(0.00005, index=days, name="rf")
    prices = close.copy()
    prices[f"{prefix}_SPY" if prefix else "SPY"] = factors["SPY"]
    return {
        "prices": prices, "rf": rf,
        "extra": {
            "member": pd.DataFrame(True, index=days, columns=names),
            "close_raw": close.copy(),
            "dollar_volume": pd.DataFrame(5e7, index=days, columns=names),
            "dollar_volume_traded": pd.DataFrame(5e7, index=days, columns=names),
            "factors": factors,
            "tbill": rf.rename("tbill"),
        },
    }


def toy_panel(data: dict, eval_start=None):
    from bench.panel import synthetic_panel

    return synthetic_panel(data["prices"], data["rf"], extra=data["extra"],
                           eval_start=eval_start)
