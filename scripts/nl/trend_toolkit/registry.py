# ruff: noqa: E501
"""Names, settings and the one way to call a tool."""

from __future__ import annotations

from functools import partial
from pathlib import Path

import pandas as pd
import yaml

from . import (
    averages,
    breakout,
    changepoint,
    ensembles,
    execution,
    filters,
    learned,
    momentum,
    regimes,
    reversal,
    volatility,
)

REPO = Path(__file__).resolve().parents[3]
SETTINGS = yaml.safe_load((REPO / "config/research/trend_toolkit.yaml").read_text())
ODDS = SETTINGS["odds"]

FUNCTIONS = {
    "ten_month": averages.ten_month, "sma_200": averages.sma_200, "sma_50_200": averages.sma_cross,
    "ema_10_50": averages.ema_cross, "ema_20_100": averages.ema_cross, "ema_50_200": averages.ema_cross,
    "macd": averages.macd, "kama": averages.kama, "vidya": averages.vidya, "frama": averages.frama,
    "hma": averages.hma, "zlema": averages.zlema,
    "tsmom_12": momentum.tsmom, "tsmom_multi": momentum.tsmom_multi, "present": momentum.turn_out,
    "turn_blend": momentum.turn_blend, "turn_dyn": momentum.turn_dyn,
    "turn_126_21": momentum.turn_out, "turn_daily": momentum.turn_daily,
    "donchian": breakout.donchian, "donchian_ens": breakout.donchian_ens, "keltner": breakout.keltner,
    "bollinger": breakout.bollinger, "supertrend": breakout.supertrend, "slope_t": breakout.slope_t,
    "efficiency": breakout.efficiency, "adx": breakout.adx,
    "vol_target": volatility.vol_target, "vol_inverse": volatility.vol_inverse,
    "semi_vol": volatility.semi_vol, "range_vol": volatility.range_vol, "vol_shock": volatility.vol_shock,
    "hmm2": regimes.hmm2, "jump_model": regimes.jump_model,
    "cusum": changepoint.cusum, "page_hinkley": changepoint.page_hinkley,
    "bocpd": partial(changepoint.bocpd, **ODDS), "kalman": partial(filters.kalman, **ODDS),
    "hp_filter": partial(filters.hp_filter, **ODDS), "l1_filter": filters.l1_filter,
    "filter_rule": reversal.filter_rule, "high52": reversal.high52,
    "grossman_zhou": reversal.grossman_zhou, "divergence": reversal.divergence,
    "parabolic": reversal.parabolic, "range_bands": reversal.range_bands, "climax": reversal.climax,
    "logit": learned.logit, "speeds": ensembles.speeds, "speeds_crash": ensembles.speeds_crash,
    "present_crash": ensembles.present_crash, "two_key": ensembles.two_key,
}  # fmt: skip


def names(family=None) -> list[str]:
    t = SETTINGS["tools"]
    return [n for n in t if family is None or t[n]["family"] == family]


def needs(name) -> str:
    return SETTINGS["tools"][name].get("needs", "close")


def state(name, d, cache=None, **change) -> pd.DataFrame:
    """Wanted share and confidence for every day. `cache`: states of other tools already computed."""
    p = {**SETTINGS["tools"][name]["params"], **change}
    if name == "vote":
        members = p.pop("members")
        have = cache or {}
        return ensembles.vote(
            [have[m] if m in have else state(m, d)["state"] for m in members], **p
        )
    if name in ("speeds_crash", "present_crash", "two_key"):
        p["crash"] = SETTINGS["tools"]["vol_shock"]["params"]
    return FUNCTIONS[name](d, **p)


def exposure(name, d, s=None, **change) -> pd.Series:
    """Share held on each day. The return of day t belongs to the share of day t."""
    s = state(name, d, **change)["state"] if s is None else s
    e = SETTINGS["execution"]
    if SETTINGS["tools"][name].get("execution") == "quarters":
        return execution.quarters(s, tuple(e["anchors"]))
    return execution.daily(s, e["band"])


def neighbours(name) -> list[dict]:
    """The two neighbouring settings: every scaled setting times 0.8 and times 1.25."""
    t = SETTINGS["tools"][name]

    def times(v, k):
        if isinstance(v, list):
            return [times(x, k) for x in v]
        return max(2, round(v * k)) if isinstance(v, int) else v * k

    if "scale" not in t:
        return []
    return [{p: times(t["params"][p], k) for p in t["scale"]} for k in (0.8, 1.25)]
