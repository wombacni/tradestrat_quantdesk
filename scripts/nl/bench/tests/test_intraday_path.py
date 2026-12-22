"""The lead's check of the 15:40 form: the rule of ``index_reversal_live`` as its text states it,
from made-up minute bars through guard, probe, engine and tier check, next to leaky versions."""

import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, intraday, prereg, tier, validate
from conftest import git

NAME = "index_reversal_live"
REAL = Path(__file__).resolve().parents[4] / "docs/research/next-level/prereg" / f"{NAME}.md"
DAYS = pd.bdate_range("2014-06-02", "2017-12-29")
EARLY = DAYS[(DAYS.month == 11) & (DAYS.day == 24) | (DAYS.month == 12) & (DAYS.day == 24)]
CLOSES = pd.Series([d + pd.Timedelta(hours=13 if d in EARLY else 16) for d in DAYS], DAYS)


def data(edge=0.0, step=10):
    """Bars of ``step`` minutes. ``edge``: next day's return per unit of (0.5 - IBS at 15:40)."""
    rng = np.random.default_rng(3)
    parts, daily = [], {}
    for symbol in ("SPY", "QQQ"):
        level, last_ibs, closes = 100.0, 0.5, []
        for day in DAYS:
            n = int((CLOSES[day] - day - pd.Timedelta(hours=9.5)) / pd.Timedelta(minutes=step))
            moves = rng.normal(0, 0.01 / np.sqrt(n), n)
            moves[0] += edge * (0.5 - last_ibs)
            path = level * np.exp(np.cumsum(moves))
            opens = np.concatenate([[level], path[:-1]])
            times = day + pd.Timedelta(hours=9.5) + pd.to_timedelta(np.arange(n) * step, "min")
            parts.append(pd.DataFrame(
                {"open": opens, "high": np.maximum(opens, path) * 1.0002,
                 "low": np.minimum(opens, path) * 0.9998, "close": path},
                index=pd.MultiIndex.from_arrays([[symbol] * n, times], names=["symbol", "time"])))
            seen = parts[-1].iloc[: n - 20 // step]
            low, high = seen["low"].min(), seen["high"].max()
            last_ibs = (seen["close"].iloc[-1] - low) / (high - low)
            level = path[-1]
            closes.append(level)
        daily[symbol] = closes
    return pd.concat(parts), pd.DataFrame(daily, DAYS)


def fetcher(edge=0.0):
    bars, prices = data(edge)
    vix = pd.Series(15 + np.random.default_rng(1).normal(0, 1, len(DAYS)).cumsum() * 0.1, DAYS)
    return lambda start, end: {"prices": prices, "rf": pd.Series(1e-5, DAYS),
                               "extra": {"bars": bars, "vix": vix}}


def ibs_of(frame):
    span = (frame["high"] - frame["low"]).unstack("symbol")
    ibs = (frame["last"] - frame["low"]).unstack("symbol") / span
    return ibs.where(span > 0, 0.5)


def rule(ibs, vix, entry, exit, vix_rule):
    """Positions after the close of each day, from that day's 15:40 IBS and the VIX of t-1."""
    calm = pd.Series(True, ibs.index)
    if vix_rule == "above_median":
        known = vix.shift(1)
        calm = (known > known.rolling(252).median()).reindex(ibs.index)
    out = {}
    for symbol in ibs:
        held, state = [], 0
        for value, ok in zip(ibs[symbol], calm, strict=True):
            wanted = value < entry and ok
            state = int(wanted) if exit == "one_day" else int(wanted or (state and value <= 0.5))
            held.append(state / 2)
        out[symbol] = held
    return pd.DataFrame(out, ibs.index, dtype=float)[["SPY", "QQQ"]]


def honest(panel, entry, exit, vix):
    bars = panel.extra["bars"]
    seen = intraday.day_so_far(bars, CLOSES, 10, stamp="start")
    return rule(ibs_of(seen), panel.extra["vix"], entry, exit, vix)


def full_day(panel, entry, exit, vix):
    bars = panel.extra["bars"]
    by = [bars.index.get_level_values("symbol"), bars.index.get_level_values("time").normalize()]
    seen = bars.groupby(by).agg({"high": "max", "low": "min", "close": "last"})
    seen.index.names = ["symbol", "date"]
    return rule(ibs_of(seen.rename(columns={"close": "last"})), panel.extra["vix"], entry, exit,
                vix)


def one_bar_late(panel, entry, exit, vix):
    bars = panel.extra["bars"]
    seen = intraday.day_so_far(bars, CLOSES, 10, stamp="end")  # reads start stamps as end stamps
    return rule(ibs_of(seen), panel.extra["vix"], entry, exit, vix)


def ignores_early_closes(panel, entry, exit, vix):
    always_16 = pd.Series(DAYS + pd.Timedelta(hours=16), DAYS)
    seen = intraday.day_so_far(panel.extra["bars"], always_16, 10, stamp="start")
    return rule(ibs_of(seen), panel.extra["vix"], entry, exit, vix)


def vix_of_today(panel, entry, exit, vix):
    seen = intraday.day_so_far(panel.extra["bars"], CLOSES, 10, stamp="start")
    return rule(ibs_of(seen), panel.extra["vix"].shift(-1), entry, exit, vix)


@pytest.fixture
def frozen(git_root):
    shutil.copy(REAL, prereg.path_of(NAME))
    git(git_root, "add", "-A")
    git(git_root, "commit", "-q", "-m", "file")
    return prereg.freeze(NAME, "HEAD")["sha256"]


PARAMS = {"entry": 0.2, "exit": "ibs_above_half", "vix": "above_median"}


def test_the_probe_tells_the_rule_from_its_leaky_versions(frozen):
    panel = guard.dev_panel(NAME, fetcher())
    assert len(EARLY) >= 3

    def probe(signal):
        return intraday.probe(signal, panel, PARAMS, closes=CLOSES, stamp="start", bar_minutes=10,
                              cuts=24)

    assert probe(honest).ok, probe(honest).message()
    for leak in (full_day, one_bar_late, ignores_early_closes, vix_of_today):
        assert not probe(leak).passed, leak.__name__


def test_a_planted_edge_arrives_through_guard_engine_and_tier(frozen):
    panel = guard.dev_panel(NAME, fetcher(edge=0.02))
    pre = prereg.load(NAME)
    info = engine.RunInfo("3X", NAME, "h1", "dev", {})
    result = intraday.probe(honest, panel, PARAMS, closes=CLOSES, stamp="start", bar_minutes=10)

    def run(**more):
        return engine.run_grid(panel, honest, pre.grid, engine.Costs(**pre.costs), cash=pre.cash,
                               info=info, **more)

    same_day = run(lag=0, execution="intraday_1540")
    late = run(lag=1)
    # the edge lives in the first bar of the next day: a fill at today's close earns it
    assert same_day.average.daily["excess"].mean() > 5 * abs(late.average.daily["excess"].mean())
    head = validate.headline(pre, same_day)
    spy = panel.prices["SPY"].pct_change().reindex(head.daily.index)
    judge = dict(benchmark=spy, prior_confirmed=True, tradable_declared=True)
    seen = tier.from_results(pre, head, same_day, intraday_probe=result, **judge)
    assert tier.check(seen)["criteria"][2]["passed"] is True
    blind = tier.from_results(pre, head, same_day, **judge)  # no probe, no pass
    assert tier.check(blind)["criteria"][2]["passed"] is None
    unlabelled = run(lag=0)
    with pytest.raises(ValueError, match="lag or execution"):
        tier.from_results(pre, validate.headline(pre, unlabelled), unlabelled,
                          intraday_probe=result, **judge)
