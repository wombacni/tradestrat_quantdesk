"""Made-up data and hand-built cohorts for the ``pairs_vecm`` tests."""

import numpy as np
import pandas as pd
from bench import engine
from bench.panel import synthetic_panel
from tests_mom_div import nyse_calendar
from tests_pairs_vecm import simulate

COSTS = engine.Costs(bps=5.0, borrow_bps=50.0, financing_spread=0.025)
BPS, BORROW_DAY = 0.0005, 0.005 / 252


def sessions(n: int, start: str = "2005-01-03") -> pd.DatetimeIndex:
    end = pd.Timestamp(start) + pd.Timedelta(days=int(n * 1.6) + 20)
    return nyse_calendar.planned_sessions(start, end)[:n]


def panel_of(levels: dict, rf: float = 0.0, days: pd.DatetimeIndex | None = None):
    n = len(next(iter(levels.values())))
    days = sessions(n) if days is None else days
    prices = pd.DataFrame(levels, index=days, dtype=float)
    return synthetic_panel(prices, pd.Series(rf, index=days, name="rf"))


def pair(x: int, y: int, z, beta: float = 1.0) -> simulate.Pair:
    """A pair whose signal of row t is ``z[t]``."""
    return simulate.Pair(x, y, 0, np.asarray(z, float), (1 / (1 + beta), beta / (1 + beta)),
                         {"x": f"SYN{x}", "y": f"SYN{y}", "sector": "s", "rank": 1})


def signal(n: int, **at) -> np.ndarray:
    """Zeros with ``d7=2.0`` meaning z(7) = 2."""
    z = np.zeros(n)
    for key, value in at.items():
        z[int(key[1:])] = value
    return z


def run(panel, cohorts, params=None, costs=COSTS, intent=False, **cell):
    """``(bench result, ledger)`` of one cell; the two are compared to 1e-9."""
    params = params or {"entry": 1.5, "exit": "zero", "stop": "none", **cell}
    ledger = simulate.book(panel, cohorts, simulate.cell_of(params), costs, intent=intent)
    result = simulate.through_bench(panel, ledger, costs, cash="tbill", info=None)
    assert result.diagnostics["pairs"]["rejected_by_the_bench"] == 0
    return result, ledger


def nav(result) -> float:
    return float(np.prod(1.0 + result.daily["net"].to_numpy()))


# ------------------------------------------------------------------ a made-up market
def market(days: pd.DatetimeIndex, sectors: dict, seed: int = 5, bench: str = "SPY") -> dict:
    """What ``data.fetch_stocks`` returns, made up: per sector a factor, per name a stationary
    or wandering own part, so that some pairs are cointegrated. ``sectors``: name -> label."""
    rng = np.random.default_rng(seed)
    n = len(days)
    factor = {label: np.cumsum(rng.normal(0.0002, 0.011, n)) for label in set(sectors.values())}
    speeds = (0.9, 0.93, 0.95, 0.97, 1.0, 0.92, 0.96, 0.91)
    close = {}
    for k, (name, label) in enumerate(sorted(sectors.items())):
        own, shock, phi = np.zeros(n), rng.normal(0, 0.008, n), speeds[k % len(speeds)]
        for t in range(1, n):
            own[t] = phi * own[t - 1] + shock[t]
        loading = 1.0 if k % 3 else rng.uniform(0.7, 1.3)
        close[name] = np.exp(np.log(30.0 + k % 40) + loading * factor[label] + own)
    close = pd.DataFrame(close, index=days)
    rf = pd.Series(0.00005, index=days, name="rf")
    prices = close.copy()
    prices[bench] = 100 * np.exp(np.cumsum(rng.normal(0.0003, 0.01, n)))
    return {
        "prices": prices, "rf": rf,
        "extra": {
            "member": pd.DataFrame(True, index=days, columns=close.columns),
            "close_raw": close.copy(),
            "dollar_volume_traded": pd.DataFrame(5e7, index=days, columns=close.columns),
            "sector": pd.Series(sectors, name="sector").rename_axis("ticker"),
            "tbill": rf.rename("tbill"),
        },
        "static": ("sector",),
    }
