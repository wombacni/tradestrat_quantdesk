"""The verdict of the read (plan, section 5), word by word and in its order."""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import v2_settings  # noqa: F401  (paths)
from bench import stats
from scipy.stats import t as student

WORST_FIRST = ("AGAINST", "NOT SHOWN", "WORTH WATCHING", "CONFIRMED")


def one_sided(net: pd.Series, lags: int) -> float:
    """p of a mean of zero or below, from the Newey-West t of ``bench.stats.mean_t``."""
    x = stats.mean_t(net, lags, 365)
    return float(student.sf(x["t"], x["n_obs"] - 1))


def without_best(coin: pd.Series, total: float, n: int) -> float:
    """Sum of the net daily returns without the ``n`` coins that added most."""
    return float(total - coin.sort_values(ascending=False).iloc[:n].sum())


def figures(net: pd.Series, harsh: pd.Series, coin: pd.Series, cfg: dict) -> dict:
    """What the verdict asks. ``net``: daily net returns of the form of this test, ``harsh``: at 10
    bp; ``coin``: net contribution of each coin, summed over the days."""
    r = cfg["read"]
    days = net.drop(pd.DatetimeIndex(r["left_out"]), errors="ignore")
    if len(net) - len(days) != len(r["left_out"]):
        raise ValueError("the days to be left out are not among the days")
    if not math.isclose(coin.sum(), net.sum(), abs_tol=1e-9):
        raise ValueError("the coins do not add up to the book")
    sharpe = float(net.mean() / net.std() * math.sqrt(365))
    n = r["watch"]["without_best_coins"]
    return {"return": float(net.mean() * 365), "p": one_sided(net, r["newey_west_days"]),
            "without_the_two_days": float(days.mean() * 365),
            "return_at_10_bp": float(harsh.mean() * 365), "sharpe": sharpe,
            "without_three_best_coins": without_best(coin, net.sum(), n) * 365 / len(net)}


def verdict(f: dict, check_sharpe: float, cfg: dict) -> str:
    """One word. A figure that is missing speaks against the better word."""
    r = cfg["read"]
    if any(not np.isfinite(v) for v in (*f.values(), check_sharpe)):
        raise ValueError("a figure of the verdict is missing: nothing is said")
    if f["return"] <= 0:
        return "AGAINST"
    if f["p"] <= r["p"] and f["without_the_two_days"] > 0:
        return "CONFIRMED"
    if (f["return_at_10_bp"] > 0 and f["without_three_best_coins"] > 0
            and f["sharpe"] >= r["watch"]["sharpe_share_of_check"] * check_sharpe):
        return "WORTH WATCHING"
    return "NOT SHOWN"


def said(word: str, f: dict) -> str:
    """The word with the figures that stand beside it."""
    more = ""
    if word in ("CONFIRMED", "WORTH WATCHING"):
        more = (f"; without 10 and 11 October 2025 {f['without_the_two_days']:.1%} a year, without "
                f"the three best coins {f['without_three_best_coins']:.1%}")
    if word == "WORTH WATCHING":
        more += "; this is no proof"
    return f"{word}: {f['return']:.1%} a year after costs, p {f['p']:.3f}{more}"


def worse(*words: str) -> str:
    return min(words, key=WORST_FIRST.index)


def known_signals(form: float, rest: float, cfg: dict) -> str | None:
    """The first line of the page if the rest book makes less than half of the return."""
    if form > 0 and rest < cfg["read"]["rest_named_below_share"] * form:
        return (f"The gain is the known signals and not the learning: without them {rest:.1%} of "
                f"{form:.1%} a year are left.")
    return None
