# ruff: noqa: E501
"""events_flow-r13: large days and the traces of how they were made. NOTHING AFTER THE EVENING OF THE DAY IS READ HERE.

THE DAY runs from 15:40 to 15:40 New York time, the last moment at which all eight markets trade (Euro Stoxx, Australia and oil fall
silent between 16:00 and 17:00 until the next morning). A Monday holds the weekend. The decision falls at 15:40, the order is filled
at 15:50. A day is LARGE if its move is more than twice the market's own mean move of a day over the last 60 days (40 at least),
counted from the past only. Learning years that do not touch are kept apart: no day reaches over the turn of a year into a closed one.

THE SIX TRACES, +1 = the kind that should COME BACK (forced or hurried trades), -1 = the kind that should GO ON (news), 0 = not to be told.
S is the sign of the day's move, M its size. The bounds were set on counts alone, so that most words split the cases evenly.

  burst      the best half hour made 0.4 of M or more: +1, else -1. A hole in trading is no half hour.
  news       a quarter of M or more was made in the hour after a scheduled American release or the word or the press conference (45
             minutes later) of the European Central Bank (oil: also the stock report, Wednesday 10:30): -1, else 0. No release on this
             list is no proof of a forced trade
  late       0.15 of M or more was made after 12:30 New York, when London has gone (its share of the clock is 0.13): +1, else -1
  alone      moved otherwise than its group: two or more relatives moved on average less than half as far in the direction S, each in
             its own usual days: +1, else -1; fewer relatives with a price, or oil: 0. The yen is no relative: it rises in a fright
  with       a STRONG trend of the 20 days before, 1.4 spreads of a random walk or more: the day went with it: +1, against it: -1; else 0
  fear       the fear index (VIX, close of the day before) stood above its own mean of a year: +1, else -1

Counted and left out: `extreme`, an evening beyond all evenings of the last 20 days (linked 0.66 with `with`, and the weaker source).

    python r13_days.py check            invented days that must and must not carry each trace; nothing after t changes a trace
    python r13_days.py table <folder>   the table of large days of the learning half, to scratch; prints counts only
"""
from __future__ import annotations

import importlib.util
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve()


def by_path(name: str, file: Path):
    """A program of another folder, under a name of its own: both folders hold an r12_lab.py."""
    if name in sys.modules:
        return sys.modules[name]
    spec = importlib.util.spec_from_file_location(name, file)
    sys.modules[name] = module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BARS = by_path("r12_bars", HERE.parents[1] / "momentum" / "r12_bars.py")
LAB = by_path("mo_r12_lab", HERE.parents[1] / "momentum" / "r12_lab.py")
STORE, marks, utc = BARS.STORE, LAB.marks, LAB.utc

NY = "America/New_York"
SET = yaml.safe_load((HERE.parents[4] / "config/research/ef_large_day_kind.yaml").read_text())
EVENING = SET["day"]["evening"]
GROUP = {n: g for g, names in SET["names"].items() for n in names}
# relatives: read for the trace `alone` only, never traded
RELATIVES = {"currencies": ["EURUSD", "USDCHF", "AUDUSD", "USDCAD"], "indices": ["JPXJPY", "AUXAUD", "ETXEUR", "NSXUSD"], "oil": []}
LARGE, USUAL, LEAST = SET["day"]["large"], SET["day"]["usual_days"], SET["day"]["usual_least"]
TRACES = ["burst", "news", "late", "alone", "with", "fear"]
LEFT_OUT = ["extreme"]
RELEASES = ["CPI", "EMPLOYMENT", "PPI", "RETAIL_SALES", "PCE", "GDP_ADVANCE", "GDP_SECOND", "GDP_THIRD", "FOMC_SCHEDULED", "FOMC_MINUTES", "FOMC_PRESSCONF", "ECB_DECISION"]
BURST, NEWS, LATE, ALONE, WITH = (SET["traces"][k] for k in ("burst", "news", "late", "alone", "with"))


def dollar(name: str) -> int:
    """+1 if the price rises with the foreign side; USDxxx is turned so that all currencies stand against the dollar."""
    return -1 if name.startswith("USD") else 1


def evenings(c: pd.Series) -> pd.Series:
    """Level (log) at 15:40 New York on each weekday that has one. `c` holds the five-minute marks in UTC."""
    d = pd.bdate_range(c.index[0].normalize(), c.index[-1].normalize())
    return pd.Series(c.reindex(utc(d, EVENING, NY)).to_numpy(), index=d).dropna()


def moves(c: pd.Series) -> pd.DataFrame:
    """Move of each day, the evening before, and the usual day of the past. A gap of more than four calendar days begins anew."""
    e = evenings(c)
    t = pd.DataFrame({"level": e, "before": e.index.to_series().shift(1), "move": e.diff()})
    run = ((t.index.to_series() - t.before).dt.days > 4).cumsum()
    t.loc[run.diff().fillna(1) != 0, "move"] = np.nan
    size = t.move.abs()
    t["usual"] = size.groupby(run).transform(lambda s: s.rolling(USUAL, min_periods=LEAST).mean().shift(1))
    t["run"] = run
    t["trend"] = t.level.shift(1) - t.level.shift(21)
    last = t.level.shift(1).rolling(20)
    t["high"], t["low"] = last.max(), last.min()
    for k in ("trend", "high", "low"):
        t.loc[t.groupby("run").cumcount() < 21, k] = np.nan
    return t


@cache
def releases() -> pd.Series:
    e = pd.read_parquet(STORE / "calendars/clean/events.parquet", columns=["event", "release_ts", "date"])
    e = e[e.event.isin(RELEASES) & (e.date.astype(str) < "2022")]
    at = pd.DatetimeIndex(pd.to_datetime(e.release_ts, utc=True)).tz_localize(None)
    talk = at[(e.event == "ECB_DECISION").to_numpy()] + pd.Timedelta("45min")
    day = pd.DatetimeIndex(pd.to_datetime(e.date))
    return pd.Series(at.append(talk), index=day.append(day[(e.event == "ECB_DECISION").to_numpy()])).sort_values()


@cache
def fear() -> pd.Series:
    """+1 above its own mean of the 250 closes that end the day before."""
    v = pd.read_parquet(STORE / "cboe_indices/clean/indices.parquet", columns=["symbol", "close"])
    v = v[(v.symbol == "VIX") & (v.index < "2022")].close.dropna().sort_index()
    return pd.Series(np.where(v > v.rolling(250).mean(), 1, -1), index=v.index)


def path(c: pd.Series, a: pd.Timestamp, b: pd.Timestamp) -> tuple[pd.Series, np.ndarray]:
    """Marks from evening to evening, the last known level in a hole, and where a mark is real."""
    p = c.reindex(pd.date_range(a, b, freq="5min"))
    return p.ffill(), p.notna().to_numpy()


def of_day(c: pd.Series, day: pd.Timestamp, before: pd.Timestamp, move: float, at: pd.DatetimeIndex) -> dict:
    """The traces that are made within the day."""
    a, b = (utc(pd.DatetimeIndex([x]), EVENING, NY)[0] for x in (before, day))
    p, real = path(c, a, b)
    s, m, v = np.sign(move), abs(move), p.to_numpy()
    whole = np.convolve(~real, np.ones(7, int), "valid") == 0
    best = np.max(np.where(whole, s * (v[6:] - v[:-6]), -np.inf)) / m
    hours = np.zeros(len(p) - 1, bool)
    for x in at[(at > a) & (at < b)]:
        hours |= (p.index[1:] > x) & (p.index[1:] <= x + pd.Timedelta("1h"))
    told = s * np.diff(v)[hours].sum() / m
    noon = p.get(utc(pd.DatetimeIndex([day]), "12:30", NY)[0])
    return {"best": best, "told": told, "late_share": s * (v[-1] - noon) / m}


def table(market: dict[str, pd.Series], group: dict[str, str] = GROUP, at: pd.Series | None = None, scare: pd.Series | None = None) -> pd.DataFrame:
    """Large days with their seven traces. `market` holds marks by name, all quoted so that up is up for the foreign side."""
    at = releases() if at is None else at
    scare = fear() if scare is None else scare
    day = {n: moves(c) for n, c in market.items()}
    z = pd.DataFrame({n: t.move / t.usual for n, t in day.items()})
    rows = []
    for n, g in group.items():
        t = day[n]
        big = t[t.move.abs() > LARGE * t.usual]
        kin = [k for k in RELATIVES[g] if k != n and k in z]
        for d, r in big.iterrows():
            s = np.sign(r.move)
            report = utc(pd.DatetimeIndex([d]), "10:30", NY) if g == "oil" and d.day_of_week == 2 else []
            x = of_day(market[n], d, r.before, r.move, pd.DatetimeIndex(at.to_numpy()).append(pd.DatetimeIndex(report)))
            near = s * z.loc[d, kin].mean() / abs(z.loc[d, n]) if z.loc[d, kin].notna().sum() >= 2 else np.nan
            past = s * r.trend / (1.25 * r.usual * np.sqrt(20))      # a normal swing is 1.25 times the mean move
            f = scare[scare.index < d]
            rows.append({"name": n, "group": g, "day": d, "sign": s, "move": r.move, "usual": r.usual, "size": abs(r.move) / r.usual, **x, "near": near, "past": past,
                         "burst": 1 if x["best"] >= BURST else -1, "news": -1 if x["told"] >= NEWS else 0, "late": 1 if x["late_share"] >= LATE else -1,
                         "extreme": 0 if np.isnan(r.high) else 1 if (r.level > r.high if s > 0 else r.level < r.low) else -1,
                         "alone": 0 if np.isnan(near) else 1 if near < ALONE else -1,
                         "with": 0 if np.isnan(past) or abs(past) < WITH else int(np.sign(past)), "fear": int(f.iloc[-1]) if len(f) else 0})
    return pd.DataFrame(rows).sort_values(["day", "name"]).reset_index(drop=True)


def learning() -> dict[str, pd.Series]:
    """Marks of the learning half, through the one door."""
    return {n: dollar(n) * marks(n).c for n in {*GROUP, *RELATIVES["currencies"], *RELATIVES["indices"]}}


# ---------------------------------------------------------------- invented days

def invented(kind: str, seed: int = 1) -> tuple[dict, pd.Series, pd.Series, pd.Timestamp]:
    """Ninety quiet days of two relatives and one made-up large day, 2 per cent up in EURUSD, made as `kind` says."""
    rng = np.random.default_rng(seed)
    grid = pd.date_range("2013-02-04 20:40", "2013-06-28 20:40", freq="5min")
    d = pd.Timestamp("2013-06-05")
    b = utc(pd.DatetimeIndex([d]), EVENING, NY)[0]
    a = b - pd.Timedelta("1D")
    drift = {"with": .0016, "against": -.0016}.get(kind, 0.)
    out = {}
    for n in ("EURUSD", "USDCHF", "AUDUSD"):
        # evenings: small alternating moves, so that no trend and no other large day arises by chance
        days = pd.date_range(grid[0], grid[-1], freq="1D")
        lev = np.cumsum(.002 * (-1.) ** np.arange(len(days)) + drift) + rng.normal(0, .0001, len(days))
        x = np.interp(grid.asi8, days.asi8, lev)
        jump = np.zeros(len(grid))
        if n == "EURUSD" or kind == "together":
            start, end = {"burst": (a + pd.Timedelta("12h"), a + pd.Timedelta("12h20min")), "news": (b.normalize() + pd.Timedelta("12h30min"), b.normalize() + pd.Timedelta("13h20min")),
                          "late": (b - pd.Timedelta("3h"), b), "behind": (b + pd.Timedelta("10min"), b + pd.Timedelta("1h"))}.get(kind, (a, b))
            jump = .02 * np.clip((grid - start) / (end - start), 0, 1)
        out[n] = pd.Series(x + jump, index=grid)
    at = pd.Series([b.normalize() + pd.Timedelta("12h30min")] if kind in ("news", "burst") else [], index=[d] if kind in ("news", "burst") else [], dtype="datetime64[ns]")
    days = pd.bdate_range("2012-01-02", "2013-07-30")
    return out, at, pd.Series(1 if kind == "fear" else -1, index=days), d


def check() -> None:
    want = {"walk": {"burst": -1, "news": 0, "late": -1, "extreme": 1, "alone": 1, "with": 0, "fear": -1}, "burst": {"burst": 1, "news": 0}, "news": {"news": -1, "burst": 1}, "late": {"late": 1, "burst": -1},
            "together": {"alone": -1}, "with": {"with": 1}, "against": {"with": -1}, "fear": {"fear": 1}}
    group = {"EURUSD": "currencies"}
    for kind, w in want.items():
        m, at, scare, d = invented(kind)
        t = table(m, group, at, scare).set_index("day")
        got = t.loc[d, TRACES + LEFT_OUT].to_dict()
        assert all(got[k] == v for k, v in w.items()), (kind, got, w)
        b = utc(pd.DatetimeIndex([d]), EVENING, NY)[0]
        cut = table({k: c[c.index <= b] for k, c in m.items()}, group, at, scare[scare.index < d]).set_index("day")
        pd.testing.assert_frame_equal(t.loc[[d]], cut.loc[[d]])
    m, at, scare, d = invented("behind")
    assert d not in set(table(m, group, at, scare).get("day", [])), "a move after the evening made the day large"
    print("invented days carry the traces they must, none that they must not, and nothing after the evening of t changes one")


def main() -> None:
    if sys.argv[1] == "check":
        check()
        return
    t = table(learning())
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    t.to_parquet(out / "large_days.parquet")
    print(len(t), "large days on", t.day.nunique(), "dates")


if __name__ == "__main__":
    main()
