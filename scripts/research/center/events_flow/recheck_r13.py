# ruff: noqa: E501
"""Blind recount of events_flow-r13, written from events_flow-r13_words.md alone.

Prints counts and the five figures of that page, nothing else. Prices only through
``bars`` of momentum/r12_bars.py.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
NY = "America/New_York"
FIVE = pd.Timedelta("5min")

# market -> (group, list of (file name, sign) whose log marks are added)
SERIES = {
    "EURUSD": ("cur", [("EURUSD", 1)]),
    "CHF": ("cur", [("USDCHF", -1)]),
    "AUD": ("cur", [("AUDJPY", 1), ("USDJPY", -1)]),
    "CAD": ("cur", [("CADJPY", 1), ("USDJPY", -1)]),
    "JPXJPY": ("ind", [("JPXJPY", 1)]),
    "AUXAUD": ("ind", [("AUXAUD", 1)]),
    "ETXEUR": ("ind", [("ETXEUR", 1)]),
    "BCOUSD": ("oil", [("BCOUSD", 1)]),
    "NSXUSD": ("rel", [("NSXUSD", 1)]),
}
MARKETS = [m for m, (g, _) in SERIES.items() if g != "rel"]
WORDS = ["burst", "news", "late", "alone", "with", "fear"]
KINDS = [
    "CPI", "EMPLOYMENT", "PPI", "RETAIL_SALES", "PCE", "GDP_ADVANCE", "GDP_SECOND", "GDP_THIRD",
    "FOMC_SCHEDULED", "FOMC_MINUTES", "FOMC_PRESSCONF", "ECB_DECISION",
]


def relatives(m: str) -> list[str]:
    group = SERIES[m][0]
    if group == "cur":
        return [x for x in MARKETS if SERIES[x][0] == "cur" and x != m]
    if group == "ind":
        return [x for x in MARKETS if SERIES[x][0] == "ind" and x != m] + ["NSXUSD"]
    return []


def file_marks(frame: pd.DataFrame) -> pd.Series:
    """Marks of one year file on the five-minute grid from its first to its last bar."""
    stamp = frame.index.values.astype("datetime64[ns]")
    grid = pd.date_range(frame.index[0].ceil("5min"), frame.index[-1].floor("5min"), freq="5min")
    g = grid.values.astype("datetime64[ns]")
    pos = np.searchsorted(stamp, g, side="right") - 1
    ok = (pos >= 0) & (g - stamp[np.maximum(pos, 0)] <= np.timedelta64(10, "m"))
    out = np.full(len(g), np.nan)
    out[ok] = np.log(frame.c.to_numpy()[pos[ok]])
    return pd.Series(out, index=grid)


def market_marks(market: str, load, years: dict) -> pd.Series:
    legs = []
    for name, sign in SERIES[market][1]:
        legs.append(sign * pd.concat([file_marks(load(name, y)) for y in years[name]]).sort_index())
    total = legs[0]
    for leg in legs[1:]:
        total = total.add(leg)  # union of the grids, NaN where either leg lacks
    return total.dropna()


def ny_to_utc(day: pd.Timestamp, clock: str) -> pd.Timestamp:
    local = pd.Timestamp(f"{day.date()} {clock}").tz_localize(NY)
    return local.tz_convert("UTC").tz_localize(None)


def evening_list(marks: pd.Series) -> pd.DataFrame:
    """Evenings with move, run position and usual day."""
    days = pd.bdate_range(marks.index[0].normalize(), marks.index[-1].normalize())
    local = (days + pd.Timedelta("15h40min")).tz_localize(NY)
    at = local.tz_convert("UTC").tz_localize(None)
    value = marks.reindex(at).to_numpy()
    keep = ~np.isnan(value)
    table = pd.DataFrame({"at": at[keep], "evening": value[keep]}, index=days[keep])
    move = np.full(len(table), np.nan)
    usual = np.full(len(table), np.nan)
    start = np.zeros(len(table), dtype=int)
    past: list[float] = []
    first = 0
    for i in range(len(table)):
        if i == 0 or (table.index[i] - table.index[i - 1]).days > 4:
            past, first = [], i
        else:
            move[i] = table.evening.iloc[i] - table.evening.iloc[i - 1]
            if len(past) >= 40:
                usual[i] = np.mean(past[-60:])
            past.append(abs(move[i]))
        start[i] = first
    table["move"], table["usual"], table["start"] = move, usual, start
    return table


def release_times(events: pd.DataFrame) -> np.ndarray:
    e = events[events.event.isin(KINDS) & events.cancelled_on.isna()]
    utc = e.release_ts.dt.tz_convert("UTC").dt.tz_localize(None)
    extra = utc[e.event == "ECB_DECISION"] + pd.Timedelta("45min")
    return np.unique(pd.concat([utc, extra]).values.astype("datetime64[ns]"))


def burst_word(raw: np.ndarray, s: float, m: float) -> int:
    best = -np.inf
    have = ~np.isnan(raw)
    for k in range(6, len(raw)):
        if have[k - 6 : k + 1].all():
            best = max(best, s * (raw[k] - raw[k - 6]))
    return 1 if best >= 0.4 * m else -1


def news_word(grid, level, releases, s: float, m: float) -> int:
    g = grid.values.astype("datetime64[ns]")
    inside = releases[(releases > g[0]) & (releases < g[-1])]
    used = np.zeros(len(g), dtype=bool)
    for r in inside:
        used |= (g > r) & (g <= r + np.timedelta64(60, "m"))
    used[0] = False
    step = np.diff(level, prepend=level[0])
    return -1 if len(inside) and s * step[used].sum() >= 0.25 * m else 0


def cases(load, years: dict, events: pd.DataFrame, vix: pd.Series) -> pd.DataFrame:
    marks = {m: market_marks(m, load, years) for m in SERIES}
    lists = {m: evening_list(marks[m]) for m in SERIES}
    releases = release_times(events)
    vix_mean = vix.rolling(250).mean()
    rows = []
    for m in MARKETS:
        table, series, group = lists[m], marks[m], SERIES[m][0]
        large = np.flatnonzero((table.move.abs() > 2 * table.usual).to_numpy())
        for i in large:
            day = table.index[i]
            move, usual = table.move.iloc[i], table.usual.iloc[i]
            s, size = float(np.sign(move)), abs(move)
            grid = pd.date_range(table["at"].iloc[i - 1], table["at"].iloc[i], freq=FIVE)
            raw = series.reindex(grid)
            level = raw.ffill().to_numpy()
            if group == "oil" and day.weekday() == 2:
                rel_times = np.unique(np.append(releases, np.datetime64(ny_to_utc(day, "10:30"), "ns")))
            else:
                rel_times = releases
            row = {"market": m, "group": group, "date": day}
            row["burst"] = burst_word(raw.to_numpy(), s, size)
            row["news"] = news_word(grid, level, rel_times, s, size)
            noon = level[grid.searchsorted(ny_to_utc(day, "12:30"), side="right") - 1]
            row["late"] = 1 if s * (level[-1] - noon) >= 0.15 * size else -1
            others = []
            for r in relatives(m):
                t = lists[r]
                if day in t.index:
                    ratio = t.move.loc[day] / t.usual.loc[day]
                    if np.isfinite(ratio):
                        others.append(ratio)
            if len(others) < 2:
                row["alone"] = 0
            else:
                row["alone"] = 1 if np.mean(others) * s / (size / usual) < 0.5 else -1
            row["with"] = 0
            if i - table.start.iloc[i] >= 21:
                drift = table.evening.iloc[i - 1] - table.evening.iloc[i - 21]
                x = s * drift / (1.25 * usual * np.sqrt(20))
                row["with"] = 1 if x >= 1.4 else (-1 if x <= -1.4 else 0)
            j = vix.index.searchsorted(day) - 1
            row["fear"] = 1 if vix.iloc[j] > vix_mean.iloc[j] else -1
            assert np.isfinite(vix_mean.iloc[j])
            fill = series.get(ny_to_utc(day, "15:50"), np.nan)
            nxt = day + pd.offsets.BDay(1)
            third = day + pd.offsets.BDay(3)
            for label, exit_day, clock in (
                ("morning", nxt, "03:00"), ("evening", nxt, "15:50"), ("third", third, "15:50")
            ):
                leave = series.get(ny_to_utc(exit_day, clock), np.nan)
                back = np.nan
                if exit_day.year == day.year and np.isfinite(leave - fill):
                    back = float(np.clip(-s * (leave - fill) / usual, -5, 5))
                row[label] = back
            rows.append(row)
    return pd.DataFrame(rows)


def by_date(table: pd.DataFrame, column: str) -> float:
    t = table.dropna(subset=[column])
    return float(t.groupby("date")[column].mean().mean())


def the_set(table: pd.DataFrame, worlds: int = 1000, seed: int = 13, regroup: bool = False):
    """Figure 4 and its place. ``regroup`` takes the group means out again in every world."""
    t = table.dropna(subset=["evening"]).reset_index(drop=True)
    g = t.groupby("group")
    y = (t.evening - g.evening.transform("mean")).to_numpy()
    x = (t[WORDS] - g[WORDS].transform("mean")).to_numpy(dtype=float)
    dates = pd.factorize(t.date)[0]
    onehot = np.zeros((len(t), dates.max() + 1))
    onehot[np.arange(len(t)), dates] = 1
    xx = (x * x).sum(axis=0)

    def figure(ys: np.ndarray) -> np.ndarray:
        """ys: cases x worlds."""
        slope = (x.T @ ys) / xx[:, None]
        total = 0
        for k in range(x.shape[1]):
            score = x[:, [k]] * (ys - x[:, [k]] * slope[k])
            error = np.sqrt(((onehot.T @ score) ** 2).sum(axis=0)) / xx[k]
            total = total + slope[k] / error
        return total / x.shape[1]

    true = float(figure(y[:, None])[0])
    iso = t.date.dt.isocalendar()
    week = pd.factorize(iso.year.astype(str) + "-" + iso.week.astype(str))[0]
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(week.max() + 1, worlds))
    flipped = y[:, None] * signs[week]
    if regroup:
        for name in t.group.unique():
            rows = (t.group == name).to_numpy()
            flipped[rows] -= flipped[rows].mean(axis=0)
    made = np.concatenate([figure(flipped[:, a : a + 100]) for a in range(0, worlds, 100)])
    return true, float(100 * np.mean(made < true))


def five(table: pd.DataFrame, regroup: bool = False) -> dict:
    out = {name: by_date(table, name) for name in ("evening", "morning", "third")}
    out["set"], out["place"] = the_set(table, regroup=regroup)
    return out


def door():
    path = HERE.parents[1] / "momentum" / "r12_bars.py"
    spec = importlib.util.spec_from_file_location("r12_bars", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def real_inputs():
    b = door()
    have = set(b.files())
    years = {}
    for _, legs in SERIES.values():
        for name, _sign in legs:
            years[name] = [y for y in b.HALVES["years_learning"] if (name, y) in have and b.is_open(name, y)]
    before = pd.Timestamp("2022-01-01")
    events = pd.read_parquet(b.STORE / "calendars/clean/events.parquet")
    events = events[events.release_ts < before.tz_localize(NY)]
    ind = pd.read_parquet(b.STORE / "cboe_indices/clean/indices.parquet", filters=[("date", "<", before)])
    ind = ind[ind.symbol == "VIX"]
    vix = ind.close if ind.index.name == "date" else ind.set_index("date").close
    vix = vix.sort_index()
    assert vix.index.max() < before
    return b.bars, years, events, vix


def main() -> None:
    table = cases(*real_inputs())
    print("large days", len(table), "dates", table.date.nunique())
    print("cases by market", table.market.value_counts().to_dict())
    for name in ("morning", "evening", "third"):
        t = table.dropna(subset=[name])
        print(name, "cases", len(t), "dates", t.date.nunique())
    for word in WORDS:
        count = table[word].value_counts()
        print(word, {v: int(count.get(v, 0)) for v in (1, 0, -1)})
    for name, value in five(table).items():
        print("figure", name, f"{value:.5f}")


if __name__ == "__main__":
    main()
