"""Made-up data in the shape of ``loser_data.fetch``; the hedge is called SYN_SPY."""

from pathlib import Path

import numpy as np
import nyse_calendar
import pandas as pd

HEDGE = "SYN_SPY"


def sessions(first: str, last: str) -> pd.DatetimeIndex:
    return nyse_calendar.planned_sessions(first, last).rename("date")


def toy_data(days: pd.DatetimeIndex, returns: np.ndarray | None = None, n_stocks: int = 20,
             rf: float = 0.0001) -> dict:
    """``n_stocks`` members, liquid and dear enough, flat unless ``returns`` (day x stock) is
    given; the hedge is flat."""
    if returns is None:
        returns = np.zeros((len(days), n_stocks))
    n_stocks = returns.shape[1]
    names = [f"SYN{k:02d}" for k in range(n_stocks)]
    close = pd.DataFrame(100 * np.cumprod(1 + returns, axis=0), index=days, columns=names)
    prices = close.copy()
    prices[HEDGE] = 100.0
    bills = pd.Series(rf, index=days, name="rf")
    return {
        "prices": prices, "rf": bills,
        "extra": {
            "member": pd.DataFrame(True, index=days, columns=names),
            "close_raw": close.copy(),
            "dollar_volume": pd.DataFrame(5e7, index=days, columns=names),
            "dollar_volume_traded": pd.DataFrame(5e7, index=days, columns=names),
            "spy_close": prices[HEDGE].rename("spy_close"),
        },
    }


def toy_panel(data: dict, eval_start=None):
    from bench.panel import synthetic_panel

    return synthetic_panel(data["prices"], data["rf"], extra=data["extra"],
                           eval_start=eval_start)


ROOT = Path(__file__).resolve().parents[4]
