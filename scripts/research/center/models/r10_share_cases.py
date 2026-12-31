"""models-r10, cards 7 (ma_offering_short) and 10 (ma_sold_breakouts). Run through r10_shares.py.

A case is a share sold short at the close of t+1 with the same money long in IWM, in an account of
50 places of 1% each. Every function but the readers works on arrays; no store needed.

Readings (the plainest, where the sheets leave it open; 1 to 4 of r10_shares.py hold here too):
 8. Places: given by the day of the signal, lot among the cases of one day. The loan fee and the
    T-bill are charged on the value at the close before.
 9. offering: a notice counts from the first session whose 15:50 comes after its acceptance
    (`session_of` of r03_count.py, copied: that file needs the store when imported). "Like trading":
    the mean return, clipped to -90% and +200%, of the class as of t-1 in the same tier of dollars
    (under 1, 5, 20 million of 2021, more; the floor of 0.5 million too). "Fell 5%" = own return
    less that mean, -5% or lower.
    One case a company: the next one more than 252 sessions after the last, also after one that was
    not sold (no fill, before 2005). Notices from August 2004 on silence; sales from 2005.
    A sale still open on 31 December 2021 is closed that day. Comparisons: companies with a CIK,
    no 8-K or 8-K/A of theirs counted from t-3 to t, same fall rule, five nearest by size of fall.
10. breakouts: the 10 sessions of silence count signals of the class only (`cooled` after the
    class).
    "Did not cross a level": the close did not go from inside a zone of t-1 to above its upper edge
    or below its lower edge (volume does not matter). A comparison is used once a day; it comes from
    the same class. A case or comparison whose tenth session lies after 2016 is left out.
11. Comparisons are drawn for the cases that got a place. `hurts` = mean gain of those cases less
    mean gain of all comparisons, both with the IWM leg, after all costs, as a share of the sale.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "scripts/nl"), str(ROOT / "scripts/nl/data")]
import r10_common as c  # noqa: E402
import r10_shares as s  # noqa: E402
from tests_chart_patterns import levels, patterns  # noqa: E402
from tests_chart_patterns.data import Bars, tidy  # noqa: E402

ROOM, STAKE = 50, 0.01
HOLD_OFFERING, HOLD_BREAKOUT, DOUBLE = 120, 10, 2.0
LOAN_DEAR, LOAN_EASY = 0.057, 0.0029
FALL = -0.05


# ---------------------------------------------------------------- the sale and its account
def exit_of(D, col: int, f: int, hold: int, stop: float | None = None) -> tuple[int, str]:
    """Where a sale filled at the close of f ends: planned, paid (ending), otc, stop or open (end of
    the data). Each is seen or booked no earlier than it happens."""
    n = len(D.P.days)
    x, kind = (f + hold, "plan") if f + hold <= n - 1 else (n - 1, "open")
    booked = int(D.booked([col])[0])
    if 0 <= booked and D.last[col] < x:
        x, kind = booked, "paid"
    off = np.flatnonzero(D.P.row[f + 1 : x + 1, col] & (D.P.exch[f + 1 : x + 1, col] == 3))
    if len(off) and (kind != "paid" or f + 1 + off[0] < x):
        x, kind = int(f + 1 + off[0]), "otc"
    if stop is not None:
        level = np.cumprod(1 + np.nan_to_num(D.P.ret[f + 1 : x, col].astype(float)))
        hit = np.flatnonzero(level >= stop)
        if len(hit) and f + 2 + hit[0] < x:  # seen at the close of f+1+hit, out at the next
            x, kind = int(f + 2 + hit[0]), "stop"
    return x, kind


def leg(D, col: int, f: int, x: int, kind: str, iwm, bill, loan: float) -> dict:
    """One sale of one unit with one unit long IWM, from the close of f to the close of x: daily
    `gross` (gains less bill and loan fee) and `cost`, both on the days f..x."""
    r = np.nan_to_num(D.P.ret[f + 1 : x + 1, col].astype(float))
    if kind == "paid":
        r[-1] = np.nan_to_num(D.paid[col])
    short = np.concatenate([[1.0], np.cumprod(1 + r)])
    fund = np.asarray(iwm, float)[f + 1 : x + 1]
    assert np.isfinite(fund).all(), "a gap in IWM"
    long = np.concatenate([[1.0], np.cumprod(1 + fund)])
    gap = np.diff(D.P.days[f : x + 1].to_numpy()) / np.timedelta64(1, "D")
    gross = np.zeros(x - f + 1)
    gross[1:] = (
        np.diff(long)
        - np.diff(short)
        - long[:-1] * np.asarray(bill, float)[f + 1 : x + 1]
        - short[:-1] * loan * gap / 365
    )
    cost = np.zeros(x - f + 1)
    sides = [float(D.side(f, [col])[0])]
    cost[0] = sides[0] + s.HEDGE
    if kind != "paid":  # a paid ending is no trade
        sides.append(float(D.side(x, [col])[0]))
        cost[-1] += sides[1] * short[-1]
    cost[-1] += s.HEDGE * long[-1]
    return {"gross": gross, "cost": cost, "sides": sides}


def account(D, cases, bill, iwm, hold: int, loan: float, stop: float | None = None) -> dict:
    """`cases`: (t, col, f). Fifty places, each a sale of 1% with 1% IWM."""
    n = len(D.P.days)
    ends = [exit_of(D, j, f, hold, stop) for _, j, f in cases]
    taken = c.places(
        [f for _, _, f in cases], [x for x, _ in ends], ROOM, at_once=[t for t, _, _ in cases]
    )
    gross, cost, held = np.zeros(n), np.zeros(n), np.zeros(n, int)
    gains, placed = [], []
    for case, (x, kind), ok in zip(cases, ends, taken, strict=True):
        if not ok:
            continue
        _, j, f = case
        one = leg(D, j, f, x, kind, iwm, bill, loan)
        gross[f : x + 1] += STAKE * one["gross"]
        cost[f : x + 1] += STAKE * one["cost"]
        held[f : x + 1] += 1
        gains.append(float(one["gross"].sum() - one["cost"].sum()))
        placed.append(case)
    return {"gross": gross, "cost": cost, "held": held, "gains": gains, "placed": placed}


def gains_of(D, cases, bill, iwm, hold: int, loan: float, stop: float | None = None) -> list:
    """Gain a case after cost, without places."""
    out = []
    for _, j, f in cases:
        x, kind = exit_of(D, j, f, hold, stop)
        one = leg(D, j, f, x, kind, iwm, bill, loan)
        out.append(float(one["gross"].sum() - one["cost"].sum()))
    return out


def result(D, acc: dict, others: list, bill, span, *, marked: bool, lags: int, extra: dict) -> dict:
    mean = float(np.mean(acc["gains"])) if acc["gains"] else np.nan
    other = float(np.mean(others)) if others else np.nan
    more = {
        "cases_placed": len(acc["placed"]),
        "comparison_cases": len(others),
        "mean_case": mean,
        "mean_comparison_case": other,
    }
    return s.summary(
        D.P.days,
        bill,
        acc["gross"],
        acc["cost"],
        acc["held"] > 0,
        span,
        kind="N",
        marked=marked,
        hurts=mean - other,
        lags=lags,
        extra=more | extra,
    )


def count_cases(D, cases, hold: int, stop: float | None, span) -> dict:
    """Counts of the account without any gain."""
    ends = [exit_of(D, j, f, hold, stop) for _, j, f in cases]
    taken = c.places(
        [f for _, _, f in cases], [x for x, _ in ends], ROOM, at_once=[t for t, _, _ in cases]
    )
    held = np.zeros(len(D.P.days))
    sides, years = [], {True: [], False: []}
    for (_, j, f), (x, kind), ok in zip(cases, ends, taken, strict=True):
        years[bool(ok)].append(D.P.days[f].year)
        if ok:
            held[f : x + 1] = 1
            sides.append(D.side(f, [j])[0])
            if kind != "paid":
                sides.append(D.side(x, [j])[0])

    def tally(v):
        return {
            int(k): int(n) for k, n in pd.Series(v, dtype=int).value_counts().sort_index().items()
        }

    fills = [f for _, _, f in cases]
    return {
        "cases_by_year": tally(years[True] + years[False]),
        "placed_by_year": tally(years[True]),
        "refused_for_places_by_year": tally(years[False]),
        "months_with_position": int((c.monthly(pd.Series(held, D.P.days), *span) > 0).sum()),
        "mean_cost_a_side_bp": round(1e4 * float(np.mean(sides)), 2) if sides else None,
        "first_day": str(D.P.days[min(fills)].date()) if fills else None,
        "last_day": str(D.P.days[max(x for x, _ in ends)].date()) if ends else None,
    }


# ---------------------------------------------------------------- 7. offering
def read_notices(before: str = "2022-01-01") -> pd.DataFrame:
    """8-K items accepted before `before`."""
    assert pd.Timestamp(before) <= c.US_END + pd.Timedelta(days=1)
    base = c.store() / "ext/sec_fundamentals/raw/ZipLime__sec-8k-events/data/items"
    files = [str(f) for f in sorted(base.glob("*.parquet"))]
    assert files, "no notices on file"
    cols = ["cik", "accession_no", "item_code", "accepted_at", "is_amendment"]
    cut = [("accepted_at", "<", pd.Timestamp(before, tz="UTC"))]
    return pd.read_parquet(files, columns=cols, filters=cut)


def session_of(days: pd.DatetimeIndex, accepted: pd.Series) -> np.ndarray:
    """First session whose close comes after the filing was public (New York time, 15:50)."""
    ny = accepted.dt.tz_convert("America/New_York")
    d = ny.dt.tz_localize(None).dt.normalize()
    late = (ny.dt.hour * 60 + ny.dt.minute) >= 950
    d = d + pd.to_timedelta(late.astype(int), unit="D")
    return days.searchsorted(d.to_numpy())


def notice_sets(days: pd.DatetimeIndex, items: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """(the notices of the rule as cik and t, every notice's sessions by company)."""
    x = items.assign(cik=pd.to_numeric(items.cik, errors="coerce"))
    x = x[x.cik.notna() & (s.accepted_new_york(x.accepted_at) >= days[0])]
    x = x.assign(cik=x.cik.astype(np.int64), t=session_of(days, x.accepted_at))
    x = x[x.t < len(days)]
    every = {k: np.unique(g.to_numpy()) for k, g in x.groupby("cik").t}
    code = x.item_code.astype(str)
    flags = x.assign(
        a=code.eq("1.01"), b=code.eq("8.01"), no=code.isin(["2.01", "2.02"]), am=x.is_amendment
    )
    one = flags.groupby("accession_no").agg(
        {"cik": "first", "t": "first", "a": "any", "b": "any", "no": "any", "am": "any"}
    )
    mine = one[one.a & one.b & ~one.no & ~one.am]
    mine = mine[["cik", "t"]].drop_duplicates().sort_values(["t", "cik"])
    return mine.reset_index(drop=True), every


def offering_class(D, t: int) -> tuple[np.ndarray, np.ndarray]:
    """(in the class, tier of dollars) for every line at the close of t."""
    cache = D.__dict__.setdefault("_offer", {})
    if t not in cache:
        usd21 = D.usd63(t) / D.deflator(t)
        mask = D.listed(t) & (np.nan_to_num(D.P.price[t]) >= 2) & ~D.P.member[t]
        mask &= (D.rank(t, slice(None)) > 1000) & (usd21 >= 5e5)
        cache[t] = mask, np.searchsorted([1e6, 5e6, 2e7], usd21, side="right").astype(np.int8)
    return cache[t]


def bench(D, t: int) -> np.ndarray:
    """Mean return of day t of like shares, chosen by what was known at t-1."""
    mask, tier = offering_class(D, t - 1)
    use = mask & D.P.row[t] & D.P.row[t - 1]
    r = np.clip(np.nan_to_num(D.P.ret[t].astype(float)), -0.9, 2.0)
    return np.array([r[use & (tier == k)].mean() if (use & (tier == k)).any() else 0.0
                     for k in range(4)])  # fmt: skip


def excess(D, t: int) -> np.ndarray:
    """Return of day t less that of shares of like trading."""
    return np.nan_to_num(D.P.ret[t].astype(float)) - bench(D, t)[offering_class(D, t)[1]]


def offering_cases(D, notices: pd.DataFrame, first_fill: str) -> tuple[list, dict]:
    lines = {int(k): np.flatnonzero(D.cik == k) for k in np.unique(D.cik[D.cik >= 0])}
    names = [
        "company_not_in_panel",
        "no_listed_line_that_day",
        "not_in_class",
        "no_fall",
        "marked_or_no_price_before",
        "silenced",
        "no_fill",
        "before_the_look",
    ]
    why = dict.fromkeys(names, 0)
    why["notices"] = len(notices)
    out, last = [], {}
    for t, group in notices.groupby("t"):
        t = int(t)
        if t < 63:
            continue
        listed, ex = D.listed(t), None
        for cik in group.cik:
            cik = int(cik)
            if cik not in lines:
                why["company_not_in_panel"] += 1
                continue
            own = lines[cik][listed[lines[cik]]]
            if not len(own):
                why["no_listed_line_that_day"] += 1
                continue
            j = int(own[0])
            if not offering_class(D, t)[0][j]:
                why["not_in_class"] += 1
                continue
            ex = excess(D, t) if ex is None else ex
            if not (D.P.row[t - 1, j] and ex[j] <= FALL):
                why["no_fall" if D.P.row[t - 1, j] else "marked_or_no_price_before"] += 1
                continue
            if not D.clean(t)[j]:
                why["marked_or_no_price_before"] += 1
                continue
            if t - last.get(cik, -(10**6)) <= 252:
                why["silenced"] += 1
                continue
            last[cik] = t
            f = D.fill_day(j, t + 1)
            if f < 0:
                why["no_fill"] += 1
            elif D.P.days[f] < pd.Timestamp(first_fill):
                why["before_the_look"] += 1
            else:
                out.append((t, j, f))
    return out, why


def offering_comparisons(D, cases, every: dict) -> tuple[list, dict]:
    """For each case up to five shares of the class with a like fall and no notice t-3 to t."""

    def quiet(j, t):
        v = every.get(int(D.cik[j]))
        return v is None or not ((v >= t - 3) & (v <= t)).any()

    out, stats = [], {"cases_without_comparison": 0, "comparisons_without_fill": 0}
    for t, j, _ in cases:
        ex = excess(D, t)
        mask = offering_class(D, t)[0] & D.clean(t) & D.P.row[t - 1] & (D.cik >= 0) & (ex <= FALL)
        mask[j] = False
        u = np.flatnonzero(mask)
        u = u[np.argsort(np.abs(ex[u] - ex[j]), kind="stable")]
        near = [int(k) for k in u if quiet(k, t)][:5]
        fills = [(t, k, D.fill_day(k, t + 1)) for k in near]
        stats["comparisons_without_fill"] += sum(f < 0 for _, _, f in fills)
        fills = [x for x in fills if x[2] >= 0]
        stats["cases_without_comparison"] += not fills
        out.extend(fills)
    return out, stats


def offering_look(
    D, items, bill, iwm, first_fill="2005-01-01", span=("2005-01-01", "2021-12-31")
) -> dict:
    notices, every = notice_sets(D.P.days, items)
    cases, why = offering_cases(D, notices, first_fill)
    acc = account(D, cases, bill, iwm, HOLD_OFFERING, LOAN_DEAR, DOUBLE)
    comps, _ = offering_comparisons(D, acc["placed"], every)
    others = gains_of(D, comps, bill, iwm, HOLD_OFFERING, LOAN_DEAR, DOUBLE)
    extra = {"cases": len(cases), "dropped": why}
    return result(D, acc, others, bill, span, marked=True, lags=5, extra=extra)


def offering_count(D, items, first_fill="2005-01-01", span=("2005-01-01", "2021-12-31")) -> dict:
    notices, every = notice_sets(D.P.days, items)
    cases, why = offering_cases(D, notices, first_fill)
    ends = [exit_of(D, j, f, HOLD_OFFERING, DOUBLE)[0] for _, j, f in cases]
    taken = c.places([f for _, _, f in cases], ends, ROOM, at_once=[t for t, _, _ in cases])
    placed = [case for case, ok in zip(cases, taken, strict=True) if ok]
    comps, stats = offering_comparisons(D, placed, every)
    share = why["company_not_in_panel"] / max(why["notices"], 1)
    return count_cases(D, cases, HOLD_OFFERING, DOUBLE, span) | {
        "dropped": why,
        "missing_share_notices_company_not_in_panel": round(share, 4),
        "comparison_cases": len(comps),
    } | stats  # fmt: skip


# ---------------------------------------------------------------- 10. breakouts
def class_matrix(D) -> np.ndarray:
    """Day x line: outside the S&P 500, rank 501 to 1,500 by dollars, from 5 dollars, no mark."""
    out = np.zeros(D.P.row.shape, bool)
    for t in range(62, len(D.P.days)):
        u = D.listed(t) & D.clean(t) & (np.nan_to_num(D.P.price[t]) >= 5) & ~D.P.member[t]
        u = np.flatnonzero(u)
        rank = D.rank(t, u)
        out[t, u[(rank >= 501) & (rank <= 1500)]] = True
    return out


def level_flags(days, o, h, lo, close, volume, cls) -> tuple[np.ndarray, np.ndarray]:
    """(counted signals `break`, crossed any level) of one block of lines, from levels.py."""
    o, h, lo = tidy(o, h, lo, close)
    b = Bars(days, o, h, lo, close, volume, close)
    use = cls.copy()
    use[:-1] |= cls[1:]  # the zones of t-1 are read on day t
    z = levels.zones(b, use)
    brk = levels.level_signals(b, z)["break"]
    signal = patterns.cooled(brk & cls)
    low, high = (
        np.concatenate([np.full((1, *v.shape[1:]), np.nan), v[:-1]]) for v in (z.low, z.high)
    )
    with np.errstate(invalid="ignore", divide="ignore"):
        now = np.log(close)[:, :, None]
        was = np.concatenate([np.full((1, close.shape[1], 1), np.nan), now[:-1]])
        crossed = (((now > high) & (was <= high)) | ((now < low) & (was >= low))).any(axis=2)
    return signal, crossed


def breakout_flags(D, cls: np.ndarray, bars, block: int = 150):
    """`bars(cols)` -> open, high, low, close, volume (days x cols, split-adjusted)."""
    signal, crossed = np.zeros(cls.shape, bool), np.zeros(cls.shape, bool)
    cols = np.flatnonzero(cls.any(axis=0))
    for a in range(0, len(cols), block):
        k = cols[a : a + block]
        x = [np.asarray(v, float) for v in bars(k)]
        signal[:, k], crossed[:, k] = level_flags(D.P.days, *x, cls[:, k])
    return signal, crossed


def read_bars(D, cols):
    """Reads the bars of these lines once; returns bars(some of them)."""
    names = ["open", "high", "low", "close", "volume"]
    data = [np.full((len(D.P.days), len(cols)), np.nan, np.float32) for _ in names]
    at = {sym: j for j, sym in enumerate(D.symbol[cols])}
    for x in s.stock_rows(names, at, D.P.days[0], D.P.days[-1]):
        i = D.P.days.get_indexer(x.date)
        j = x.ticker.astype(str).map(at).to_numpy(int)
        for name, out in zip(names, data, strict=True):
            out[i[i >= 0], j[i >= 0]] = x[name].to_numpy()[i >= 0]
    place = np.full(D.P.row.shape[1], -1)
    place[cols] = np.arange(len(cols))

    def bars(k):
        return [v[:, place[k]] for v in data]

    pa.default_memory_pool().release_unused()
    bars.close = data[3]
    return bars


def breakout_cases(D, signal, first="2000-06-01", last="2016-12-31") -> tuple[list, dict]:
    why = {"no_fill": 0, "exit_after_the_last_day": 0}
    out = []
    days, n = D.P.days, len(D.P.days)
    for t, j in zip(*np.nonzero(signal), strict=True):
        if not pd.Timestamp(first) <= days[t] <= pd.Timestamp(last):
            continue
        f = D.fill_day(int(j), int(t) + 1)
        if f < 0 and t + 4 < n:
            why["no_fill"] += 1
        elif f < 0 or f + HOLD_BREAKOUT > n - 1:
            why["exit_after_the_last_day"] += 1
        else:
            out.append((int(t), int(j), f))
    return out, why


def breakout_comparisons(D, cases, cls, signal, crossed) -> tuple[list, dict]:
    """For each case the share of the class with the nearest return of day t that crossed no level,
    gave no signal that day and is not silent."""
    out, stats = [], {"cases_without_comparison": 0, "comparisons_left_out": 0}
    n = len(D.P.days)
    used: dict = {}
    for t, j, _ in cases:
        silent = signal[max(t - patterns.P["cool_down"], 0) : t].any(axis=0)
        mask = cls[t] & ~crossed[t] & ~signal[t] & ~silent & D.P.row[t - 1]
        mask[list(used.setdefault(t, set()))] = False
        u = np.flatnonzero(mask)
        if not len(u):
            stats["cases_without_comparison"] += 1
            continue
        r = np.nan_to_num(D.P.ret[t].astype(float))
        k = int(u[np.argmin(np.abs(r[u] - r[j]))])
        used[t].add(k)
        f = D.fill_day(k, t + 1)
        if f < 0 or f + HOLD_BREAKOUT > n - 1:
            stats["comparisons_left_out"] += 1
        else:
            out.append((t, k, f))
    return out, stats


def breakouts_look(
    D, cls, signal, crossed, bill, iwm, first="2000-06-01", span=("2000-06-01", "2016-12-31")
) -> dict:
    cases, why = breakout_cases(D, signal, first, span[1])
    acc = account(D, cases, bill, iwm, HOLD_BREAKOUT, LOAN_EASY)
    comps, _ = breakout_comparisons(D, acc["placed"], cls, signal, crossed)
    others = gains_of(D, comps, bill, iwm, HOLD_BREAKOUT, LOAN_EASY)
    extra = {"cases": len(cases), "dropped": why}
    return result(D, acc, others, bill, span, marked=False, lags=0, extra=extra)


def breakouts_count(
    D, cls, signal, crossed, first="2000-06-01", span=("2000-06-01", "2016-12-31")
) -> dict:
    cases, why = breakout_cases(D, signal, first, span[1])
    ends = [exit_of(D, j, f, HOLD_BREAKOUT)[0] for _, j, f in cases]
    taken = c.places([f for _, _, f in cases], ends, ROOM, at_once=[t for t, _, _ in cases])
    placed = [case for case, ok in zip(cases, taken, strict=True) if ok]
    comps, stats = breakout_comparisons(D, placed, cls, signal, crossed)
    in_look = (D.P.days >= pd.Timestamp(first)) & (D.P.days <= pd.Timestamp(span[1]))
    return count_cases(D, cases, HOLD_BREAKOUT, None, span) | {
        "dropped": why,
        "class_size_mean": round(float(cls[in_look].sum(axis=1).mean()), 1),
        "comparison_cases": len(comps),
    } | stats  # fmt: skip


# ---------------------------------------------------------------- the loaders' side
def work(card: str, run: bool) -> tuple[dict, str, str]:
    if card == "ma_offering_short":
        D = s.load("2004-01-01", member=True)
        items = read_notices()
        data = "sec_fundamentals 8-K items, sharadar/panel, funds IWM"
        if run:
            return offering_look(D, items, *s.us_inputs(D, "IWM")), "2005-2021", data
        return offering_count(D, items), "2005-2021", data
    D = s.load("1999-01-01", "2016-12-31", member=True)
    cls = class_matrix(D)
    D._usd.clear()  # ranks are worked out again on the days of the trades
    cols = np.flatnonzero(cls.any(axis=0))
    bars = read_bars(D, cols)
    gap = ~np.isfinite(bars.close)[cls[:, cols]]  # class days without a bar
    assert gap.size and not gap.all(), "no bars read"
    signal, crossed = breakout_flags(D, cls, bars)
    data = "sharadar/clean/stocks, sharadar/panel, funds IWM"
    if run:
        out = breakouts_look(D, cls, signal, crossed, *s.us_inputs(D, "IWM"))
    else:
        out = breakouts_count(D, cls, signal, crossed)
        out["missing_share_bars_of_class_days"] = round(float(gap.mean()), 5)
    return out, "2000-2016", data
