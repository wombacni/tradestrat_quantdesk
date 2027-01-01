# ruff: noqa: E501, B007, B905, UP017
"""The reader's own program for ef_gotobi_fix_now2, from the plan alone (sections 2, 3, 6, 7).

    recheck_ef_gotobi_fix_now2.py trial       2015 to 2021 only; never opens the later files
    recheck_ef_gotobi_fix_now2.py read        2022 to October 2026
    recheck_ef_gotobi_fix_now2.py read --new D --ticks D    another folder (invented files)

Prints statistics only. Choices where the plan is open are marked CHOICE.
"""

from __future__ import annotations

import argparse
import calendar
import datetime as dt
import hashlib
import io
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
SETTINGS = ROOT / "config/research/ef_gotobi_fix_now2.yaml"
STORE = Path(os.environ["QUANTDESK_STORE"])

FIRST, LAST = dt.date(2022, 1, 1), dt.date(2026, 10, 31)
SINCE = dt.date(2023, 2, 1)
OUT_FROM, OUT_TO = dt.date(2023, 3, 1), dt.date(2023, 7, 31)
ALONE = dt.date(2023, 7, 28)
FILL = ["202302", "202303", "202304", "202305", "202306", "202307", "202410"]
CLOCKS = ["london", "new_york", "est"]
COSTS = [1.3, 2.6]
OFFICIAL = [
    "2022-09-22",
    "2022-10-21",
    "2022-10-24",
    "2024-04-29",
    "2024-05-01",
    "2024-07-11",
    "2024-07-12",
    "2026-04-30",
    "2026-05-04",
    "2026-05-06",
    "2026-07-30",
    "2026-07-31",
    "2026-08-03",
]
ONE = pd.Timedelta(minutes=1)
D1 = dt.timedelta(days=1)


# ---------------------------------------------------------------- calendar
def nth_monday(y, m, n):
    d = dt.date(y, m, 1)
    d += dt.timedelta(days=(0 - d.weekday()) % 7)
    return d + dt.timedelta(weeks=n - 1)


def national_holidays(y):
    d = dt.date
    base = (
        d(y, 1, 1),
        nth_monday(y, 1, 2),
        d(y, 2, 11),
        d(y, 4, 29),
        d(y, 5, 3),
        d(y, 5, 5),
        d(y, 11, 3),
        d(y, 11, 23),
    )
    h = set(base)
    q = (y - 1980) // 4
    h.add(d(y, 3, int(20.8431 + 0.242194 * (y - 1980)) - q))
    h.add(d(y, 9, int(23.2488 + 0.242194 * (y - 1980)) - q))
    if y >= 2007:
        h.add(d(y, 5, 4))
    if y <= 2018:
        h.add(d(y, 12, 23))
    if y >= 2020:
        h.add(d(y, 2, 23))
    if y == 2020:
        h |= {d(y, 7, 23), d(y, 7, 24), d(y, 8, 10)}
    elif y == 2021:
        h |= {d(y, 7, 22), d(y, 7, 23), d(y, 8, 8)}
    else:
        h.add(d(y, 7, 20) if y <= 2002 else nth_monday(y, 7, 3))
        h.add(nth_monday(y, 10, 2))
        if y >= 2016:
            h.add(d(y, 8, 11))
    h.add(d(y, 9, 15) if y <= 2002 else nth_monday(y, 9, 3))
    if y == 2019:
        h |= {d(y, 5, 1), d(y, 10, 22)}
    extra = set()
    # a holiday on a Sunday moves to the next day that is no holiday (before 2007: the Monday)
    for x in h:
        if x.weekday() == 6:
            z = x + D1
            if y >= 2007:
                while z in h:
                    z += D1
                extra.add(z)
            elif z not in h:
                extra.add(z)
    # a day between two holidays is a holiday
    for x in h:
        z = x + D1
        if z + D1 in h and z not in h and z.weekday() != 6:
            extra.add(z)
    return h | extra


class Japan:
    def __init__(self):
        self.h = set()
        for y in range(1999, 2029):
            self.h |= national_holidays(y)
            self.h |= {dt.date(y, 1, 2), dt.date(y, 1, 3), dt.date(y, 12, 31)}

    def working(self, d):
        return d.weekday() < 5 and d not in self.h

    def payment_days(self, y0, y1):
        out = set()
        for y in range(y0, y1 + 1):
            for m in range(1, 13):
                for n in (5, 10, 15, 20, 25, 30):
                    if n > calendar.monthrange(y, m)[1]:
                        continue
                    d = dt.date(y, m, n)
                    while not self.working(d):
                        d -= D1
                    out.add(d)
        return out

    def asked(self, first, last):
        """(date, payment?) for every Japanese working Tuesday to Friday."""
        pay = self.payment_days(first.year, last.year + 1)
        d, out = first, []
        while d <= last:
            if d.weekday() in (1, 2, 3, 4) and self.working(d):
                out.append((d, d in pay))
            d += D1
        return out


# ---------------------------------------------------------------- files
def read_zip(path, sep, names):
    with zipfile.ZipFile(path) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith(".csv")]
        assert len(csvs) == 1, (path.name, csvs)
        raw = z.read(csvs[0])
    return pd.read_csv(io.BytesIO(raw), sep=sep, header=None, names=names, dtype={"t": str})


def read_bars(folder, names):
    parts = []
    for n in names:
        x = read_zip(folder / n, ";", ["t", "o", "h", "l", "c", "v"])
        x.index = pd.to_datetime(x["t"], format="%Y%m%d %H%M%S")
        parts.append(x[["c", "l"]])
    b = pd.concat(parts).sort_index(kind="stable")
    dup = int(b.index.duplicated().sum())
    if dup:
        print(f"note: {dup} doubled minutes, the last kept")
        b = b[~b.index.duplicated(keep="last")]
    return b


def read_tick_bars(folder, month):
    found = sorted(
        p for p in folder.glob("*.zip") if month in p.name or f"{month[:4]}-{month[4:]}" in p.name
    )
    if not found:
        return None
    assert len(found) == 1, [p.name for p in found]
    x = read_zip(found[0], ",", ["t", "bid", "ask", "v"])
    x = x.sort_values("t", kind="stable")
    g = x.groupby(x["t"].str.slice(0, 13), sort=True)["bid"]
    out = pd.DataFrame({"c": g.last(), "l": g.min()})
    out.index = pd.to_datetime(out.index, format="%Y%m%d %H%M")
    return out


def fill_and_compare(bars, tick_folder):
    """Build missing minutes of the seven months; compare common minutes. Bars are never changed."""
    rows, add = [], []
    for m in FILL:
        t = read_tick_bars(tick_folder, m)
        if t is None:
            rows.append((m, 0, np.nan, np.nan, np.nan, 0))
            continue
        t = t[t.index.strftime("%Y%m") == m]
        both = t.index.intersection(bars.index)
        if len(both):
            gc = np.abs(1e4 * np.log(t.loc[both, "c"] / bars.loc[both, "c"])).to_numpy()
            gl = np.abs(1e4 * np.log(t.loc[both, "l"] / bars.loc[both, "l"])).to_numpy()
            # CHOICE: a minute agrees only if close and low are both within 0.1
            sc, sl = (gc <= 0.1 + 1e-9).mean(), (gl <= 0.1 + 1e-9).mean()
            s = ((gc <= 0.1 + 1e-9) & (gl <= 0.1 + 1e-9)).mean()
        else:
            sc = sl = s = np.nan
        new = t.loc[t.index.difference(bars.index)]
        add.append(new)
        rows.append((m, len(both), sc, sl, s, len(new)))
    if add:
        bars = pd.concat([bars, *add]).sort_index(kind="stable")
    return bars, rows


# ---------------------------------------------------------------- clocks and readings
def to_file(utc_naive, clock):
    u = pd.DatetimeIndex(utc_naive).tz_localize("UTC")
    if clock == "london":
        return u.tz_convert("Europe/London").tz_localize(None) - pd.Timedelta(hours=5)
    if clock == "new_york":
        return u.tz_convert("America/New_York").tz_localize(None)
    return u.tz_localize(None) - pd.Timedelta(hours=5)


def last_close(bars, times):
    """Close of the last bar that ended by each time, at most five minutes old counted to its end."""
    idx = bars.index.values
    t = pd.DatetimeIndex(times).values
    i = np.searchsorted(idx, t - np.timedelta64(1, "m"), side="right") - 1
    ok = i >= 0
    age = t - (idx[np.clip(i, 0, None)] + np.timedelta64(1, "m"))
    ok &= age <= np.timedelta64(5, "m")
    return np.where(ok, bars["c"].values[np.clip(i, 0, None)], np.nan)


def season(day):
    noon = dt.datetime(day.year, day.month, day.day, 17)
    from zoneinfo import ZoneInfo

    u = noon.replace(tzinfo=dt.timezone.utc)
    us = bool(u.astimezone(ZoneInfo("America/New_York")).dst())
    uk = bool(u.astimezone(ZoneInfo("Europe/London")).dst())
    return "summer" if us and uk else "winter" if not us and not uk else "between"


def clock_check(bars, noon, years, first, last):
    from zoneinfo import ZoneInfo

    ny = ZoneInfo("America/New_York")
    chosen, table = {}, {}
    for y in years:
        s = noon[
            (noon.index.year == y)
            & (noon.index >= pd.Timestamp(first))
            & (noon.index <= pd.Timestamp(last))
        ]
        utc = [
            dt.datetime(d.year, d.month, d.day, 12, tzinfo=ny)
            .astimezone(dt.timezone.utc)
            .replace(tzinfo=None)
            for d in s.index
        ]
        seas = np.array([season(d) for d in s.index])
        mon = s.index.month.to_numpy()
        res = {}
        for c in CLOCKS:
            p = last_close(bars, to_file(utc, c))
            g = np.abs(1e4 * np.log(p / s.to_numpy()))
            ok = ~np.isnan(g)
            by_s = {k: float(np.median(g[ok & (seas == k)])) for k in sorted(set(seas[ok]))}
            by_m = {int(k): float(np.median(g[ok & (mon == k)])) for k in sorted(set(mon[ok]))}
            res[c] = (sum(by_s.values()), by_s, by_m, int(ok.sum()), len(s))
        # CHOICE: "sum of its middle gaps" = sum over the seasons; first clock wins a tie
        best = min(CLOCKS, key=lambda c: (round(res[c][0], 9), CLOCKS.index(c)))
        chosen[y] = best
        table[y] = res[best]
    return chosen, table


def readings(bars, days, clocks):
    """buy, sell and lowest bid for each Tokyo day (day, payment)."""
    buy_u = [
        dt.datetime(d.year, d.month, d.day) - dt.timedelta(hours=6) for d, _ in days
    ]  # 3:00 JST
    sell_u = [
        dt.datetime(d.year, d.month, d.day) + dt.timedelta(minutes=55) for d, _ in days
    ]  # 9:55 JST
    b = np.empty(len(days), dtype="datetime64[ns]")
    s = b.copy()
    for c in set(clocks[d.year] for d, _ in days):
        k = [i for i, (d, _) in enumerate(days) if clocks[d.year] == c]
        b[k] = to_file([buy_u[i] for i in k], c).values
        s[k] = to_file([sell_u[i] for i in k], c).values
    pb, ps = last_close(bars, b), last_close(bars, s)
    idx, low = bars.index.values, bars["l"].values
    i0 = np.searchsorted(idx, b, side="left")
    i1 = np.searchsorted(idx, s - np.timedelta64(1, "m"), side="right")
    lo = np.array([low[a:z].min() if z > a else np.nan for a, z in zip(i0, i1)])
    out = pd.DataFrame(days, columns=["day", "pay"])
    out["move"] = 1e4 * np.log(ps / pb)
    inside = 1e4 * np.log(lo / pb)
    # the sell price is a further point inside the night
    out["worst"] = np.fmin(inside, out["move"])
    out.loc[out["move"].isna(), "worst"] = np.nan
    out["year"] = [d.year for d, _ in days]
    out["wd"] = [d.weekday() for d, _ in days]
    return out


def jumps(bars, clocks):
    c = np.log(bars["c"].values) * 1e4
    r = np.diff(c)
    big = np.where(np.abs(r[:-1]) > 40)[0]
    back = [k for k in big if abs(r[k] + r[k + 1]) < 0.3 * abs(r[k])]
    at_any, at_min = 0, 0
    idx = bars.index
    for k in back:
        t = idx[k + 1]  # the bar the jump stands on
        clock = clocks.get(t.year, "london")
        if clock == "london":
            u = (t + pd.Timedelta(hours=5)).tz_localize(
                "Europe/London", ambiguous=True, nonexistent="shift_forward"
            )
        elif clock == "new_york":
            u = t.tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
        else:
            u = (t + pd.Timedelta(hours=5)).tz_localize("UTC")
        j = u.tz_convert("Asia/Tokyo")
        if (j.hour, j.minute) in ((2, 59), (9, 54)):
            # CHOICE: the next bar of the file, whatever its distance (the stricter reading)
            at_any += 1
            at_min += int(idx[k + 2] - t == ONE)
    return len(back), at_any, at_min


def count_checks(x):
    """days without a price: 5 in 100 a year; both kinds alike."""
    miss = x["move"].isna()
    rows, failed = [], []
    for y, g in x.groupby("year"):
        m = g["move"].isna()
        p, o = g["pay"], ~g["pay"]
        share = m.mean()
        sp = m[p].mean() if p.any() else 0.0
        so = m[o].mean() if o.any() else 0.0
        rows.append(
            (int(y), int(m[p].sum()), int(p.sum()), int(m[o].sum()), int(o.sum()), share, sp - so)
        )
        if share > 0.05:
            failed.append(("without", int(y)))
        if abs(sp - so) > 0.05:
            failed.append(("alike", int(y)))
    d = miss[x["pay"]].mean() - miss[~x["pay"]].mean()
    if abs(d) > 0.02:
        failed.append(("alike", "all"))
    return rows, d, failed


def show_counts(x):
    rows, d, failed = count_checks(x)
    for y, mp, np_, mo, no, share, diff in rows:
        print(
            f"  {y}: without a price {mp}/{np_} payment, {mo}/{no} other;"
            f" all {100 * share:.2f}%; apart {100 * diff:+.2f} points"
        )
    print(f"  whole period apart {100 * d:+.2f} points")
    return failed


# ---------------------------------------------------------------- figures
def extra_of(x):
    num = den = var = 0.0
    parts = []
    for _, g in x.dropna(subset=["move"]).groupby(["year", "wd"]):
        a, b = g.loc[g["pay"], "move"], g.loc[~g["pay"], "move"]
        if len(a) < 2 or len(b) < 2:
            continue
        w = len(a)
        num += w * (a.mean() - b.mean())
        den += w
        parts.append((w, a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)))
    if den == 0:
        return np.nan, np.nan
    var = sum(w * w * v for w, v in parts) / den**2
    return num / den, float(np.sqrt(var))


def lines_of(x, since=SINCE):
    v = x.dropna(subset=["move"])
    e, se = extra_of(v)
    pm = v.loc[v["pay"], "move"].mean()
    late = v[[d >= since for d in v["day"]]]
    e2, se2 = extra_of(late)
    pm2 = late.loc[late["pay"], "move"].mean()
    a, b, c = bool(e >= 1.65 * se), bool(pm >= 3.0), bool(e2 > 0 and pm2 > 1.3)
    word = "GONE" if (e <= 0 or pm <= 1.3) else "STILL ALIVE" if (a and b and c) else "WEAKER"
    return {
        "n_pay": int(v["pay"].sum()),
        "n_other": int((~v["pay"]).sum()),
        "extra": e,
        "se": se,
        "pay": pm,
        "other": v.loc[~v["pay"], "move"].mean(),
        "c_n_pay": int(late["pay"].sum()),
        "c_n_other": int((~late["pay"]).sum()),
        "c_extra": e2,
        "c_se": se2,
        "c_pay": pm2,
        "a": a,
        "b": b,
        "c": c,
        "word": word,
    }


def show_lines(t, s):
    print(
        f"{t}: payment {s['n_pay']} days, others {s['n_other']}\n"
        f"  a extra {s['extra']:.4f} (error {s['se']:.4f}, {s['extra'] / s['se']:.3f} errors) -> {'holds' if s['a'] else 'missed'}\n"
        f"  b payment days {s['pay']:.4f} a trade (others {s['other']:.4f}) -> {'holds' if s['b'] else 'missed'}\n"
        f"  c from Feb 2023: {s['c_n_pay']} payment, {s['c_n_other']} other; extra {s['c_extra']:.4f} (error {s['c_se']:.4f}),"
        f" payment {s['c_pay']:.4f} -> {'holds' if s['c'] else 'missed'}\n"
        f"  word: {s['word']}"
    )


def weekdays(japan, first, last):
    a, b = first, last
    while not japan.working(a):
        a += D1
    while not japan.working(b):
        b -= D1
    return [d.date() for d in pd.bdate_range(a, b)]


def daily(x, days, rf, cost, every, hard):
    """excess over bills of each weekday, in hundredths of a per cent."""
    v = x.dropna(subset=["move"])
    if not every:
        v = v[v["pay"]]
    net = {d: m - cost for d, m in zip(v["day"], v["move"])}
    r = np.array([net.get(d, 0.0) for d in days])
    bill = np.array([rf[d.year] for d in days])
    held = np.array([d in net for d in days])
    # CHOICE (desk count): a day with a trade earns no bill; a day without one earns it (excess 0)
    return r - bill if hard else np.where(held, r - bill, 0.0)


def sharpe(e):
    return float(e.mean() / e.std(ddof=1) * np.sqrt(252))


def gain(s, y):
    slope = np.cov(s, y, ddof=1)[0, 1] / y.var(ddof=1)
    return float((s.mean() - slope * y.mean()) * 252 / 100)


def money(x, days, cost, every):
    v = x.dropna(subset=["move"]).sort_values("day")
    if not every:
        v = v[v["pay"]]
    years = len(days) / 261
    net = (v["move"] - cost).to_numpy()
    cum = peak = dd = inside = 0.0
    for m, w in zip(net, (v["worst"] - cost).to_numpy()):
        inside = max(inside, peak - (cum + w))
        cum += m
        peak = max(peak, cum)
        dd = max(dd, peak - cum)
        inside = max(inside, peak - cum)
    n_day = pd.Series([d.year for d in days]).value_counts().sort_index()
    by = {}
    for yr, n in n_day.items():
        k = v["year"].to_numpy() == yr
        by[int(yr)] = (
            float(net[k].sum() / 100),
            float(net[k].sum() / 100 / (n / 261)),
            int(k.sum()),
        )
    return {
        "a_year": float(net.sum() / 100 / years),
        "dd": dd / 100,
        "dd_in": inside / 100,
        "by": by,
        "n": len(net),
    }


def ratios(x, days, rf, label):
    out = {}
    for hard in (False, True):
        for cost in COSTS:
            s = daily(x, days, rf, cost, False, hard)
            y = daily(x, days, rf, cost, True, hard)
            out[(hard, cost)] = (sharpe(s), sharpe(y), gain(s, y))
    for hard in (False, True):
        name = "idle earns nothing" if hard else "desk count (idle earns bills)"
        for cost in COSTS:
            s, y, g = out[(hard, cost)]
            print(
                f"  {label}, {name}, cost {cost}: ratio {s:.4f}; every Tue-Fri {y:.4f}; gain beyond {g:.4f}% a year"
            )
    return out


def passed(word, early, both, late):
    for hard in (False, True):
        print(
            "P lines, " + ("idle money earns nothing" if hard else "desk count (this one decides)")
        )
        e, b, later = early[(hard, 1.3)], both[(hard, 1.3)], late[(hard, 1.3)]
        p2 = e[0] > 0 and b[0] > 0 and b[0] >= 0.5 * e[0]
        p3 = b[0] >= 0.75 and both[(hard, 2.6)][0] >= 0.5
        p4 = all(z[2] > 0 and z[0] >= z[1] for z in (e, b))
        p5 = later[0] > 0 and later[2] > 0 and later[0] >= later[1]
        yn = lambda q: "yes" if q else "no"  # noqa: E731
        print(f"  word STILL ALIVE: {yn(word == 'STILL ALIVE')}")
        print(
            f"  P2 {yn(p2)}: {e[0]:.4f} in 2000-2014, {b[0]:.4f} in 2015-Oct 2026 ({b[0] / e[0]:.3f} of it)"
        )
        print(f"  P3 {yn(p3)}: {b[0]:.4f} at 1.3, {both[(hard, 2.6)][0]:.4f} at 2.6")
        print(
            f"  P4 {yn(p4)}: 2000-2014 gain {e[2]:.4f}, ratio {e[0]:.4f} against {e[1]:.4f};"
            f" 2015-2026 gain {b[2]:.4f}, ratio {b[0]:.4f} against {b[1]:.4f}"
        )
        print(f"  P5 {yn(p5)}: ratio {later[0]:.4f} against {later[1]:.4f}, gain {later[2]:.4f}")


def rates(path):
    d = pd.read_parquet(path)
    s = lambda n: d.loc[d["series"] == n, "value"].dropna().sort_index()  # noqa: E731
    noon, bill = s("DEXJPUS"), s("DTB3")
    noon.index, bill.index = pd.to_datetime(noon.index), pd.to_datetime(bill.index)
    return noon, bill


def bill_by_year(bill, first, last):
    # CHOICE: "the year's mean" is that of the calendar year, also where the span ends inside it
    b = bill[(bill.index.year >= first.year) & (bill.index.year <= last.year)]
    # the day's rate in hundredths of a per cent: the year's mean over 252
    return {int(y): float(v) * 100 / 252 for y, v in b.groupby(b.index.year).mean().items()}


# ---------------------------------------------------------------- spans
def span_old(japan, noon, first, last, old, checks):
    names = [f"USDJPY_M1_{y}.zip" for y in range(first.year, last.year + 1)]
    bars = read_bars(old, names)
    if checks:
        clocks, table = clock_check(bars, noon, range(first.year, last.year + 1), first, last)
        for y, (tot, by_s, by_m, n, nn) in table.items():
            print(
                f"  clock {y}: {clocks[y]}; middle gap by season {fmt(by_s)}; worst month {max(by_m.values()):.2f};"
                f" {n}/{nn} noons"
            )
    else:
        # section 2: New York time, changed on Europe's dates from 2019 on (the trial's noon check gives the same)
        clocks = {y: "new_york" if y < 2019 else "london" for y in range(first.year, last.year + 1)}
    return readings(bars, japan.asked(first, last), clocks), bars, clocks


def fmt(d):
    return "{" + ", ".join(f"{k} {v:.2f}" for k, v in d.items()) + "}"


def trial(a):
    japan = Japan()
    noon, bill = rates(a.fred)
    first, last = dt.date(2015, 1, 1), dt.date(2021, 12, 31)
    x, bars, clocks = span_old(japan, noon, first, last, a.old, True)
    print(f"asked: payment {int(x['pay'].sum())}, other {int((~x['pay']).sum())}")
    print("jumps (turned back, at 2:59/9:54, of these within one minute):", jumps(bars, clocks))
    print("failed count checks:", show_counts(x))
    s = lines_of(x)
    print(
        f"payment {s['n_pay']}, others {s['n_other']}, extra {s['extra']:.4f} (error {s['se']:.4f}), payment {s['pay']:.4f}"
    )
    days = weekdays(japan, first, last)
    ratios(x, days, bill_by_year(bill, first, last), "2015-2021")
    for c in COSTS:
        m = money(x, days, c, False)
        print(
            f"  cost {c}: {m['a_year']:.3f}% a year, loss {m['dd']:.3f}% finished, {m['dd_in']:.3f}% inside"
        )


def check_and_way(japan, noon, new, ticks, pins):
    names = [f"USDJPY_M1_{y}.zip" for y in (2022, 2023, 2024, 2025)] + [
        f"USDJPY_M1_2026{m:02d}.zip" for m in range(1, 11)
    ]
    if pins:
        bad = [n for n in names if hashlib.sha256((new / n).read_bytes()).hexdigest() != pins[n]]
        print(f"minute files equal to the pinned ones: {len(names) - len(bad)} of {len(names)}")
        if bad:
            raise SystemExit(f"STOP: files differ: {bad}")
        for p in sorted(ticks.glob("*.zip")):
            print(f"  tick file {p.name} {hashlib.sha256(p.read_bytes()).hexdigest()}")
    bars = read_bars(new, names)
    bars, rows = fill_and_compare(bars, ticks)
    stop = []
    print(
        "ticks against bars (month, common minutes, share close, share low, share both, minutes built):"
    )
    for m, n, sc, sl, s, k in rows:
        print(f"  {m}: {n} common, {sc:.5f}, {sl:.5f}, {s:.5f}; {k} built")
        if not s >= 0.99:
            stop.append(f"ticks against bars {m}")
    years = range(FIRST.year, LAST.year + 1)
    clocks, table = clock_check(bars, noon, years, FIRST, LAST)
    for y, (tot, by_s, by_m, n, nn) in table.items():
        print(
            f"  clock {y}: {clocks[y]}; middle gap by season {fmt(by_s)}; by month {fmt(by_m)}; {n}/{nn} noons"
        )
        if max(by_s.values()) > 2.0 or max(by_m.values()) > 2.0:
            stop.append(f"clock {y}")
    nj = jumps(bars, clocks)
    print(
        "false jumps: turned back",
        nj[0],
        "; at 2:59 or 9:54",
        nj[1],
        "; of these within one minute",
        nj[2],
    )
    if nj[1]:
        stop.append("false jumps")
    return bars, clocks, stop


def read(a):
    cfg = yaml.safe_load(SETTINGS.read_text())
    japan = Japan()
    noon, bill = rates(a.fred)
    default_new = a.new == STORE / "ext/ef_fx_minutes_now/raw"
    bars, clocks, stop = check_and_way(
        japan, noon, a.new, a.ticks, cfg["minute_files"] if default_new else None
    )
    every = readings(bars, japan.asked(FIRST, LAST), clocks)
    print(f"asked: payment {int(every['pay'].sum())}, other {int((~every['pay']).sum())}")
    failed = show_counts(every)
    print("count checks missed (whole):", failed)
    if stop:
        raise SystemExit(f"STOP before any return: {stop}; counts: {failed}")
    branch = False
    x = every
    if failed:
        if not all(w in (2023, "all") for _, w in failed):
            raise SystemExit(f"STOP before any return, another year: {failed}")
        branch = True
        out = (every["day"] >= OUT_FROM) & (every["day"] <= OUT_TO)
        x = every[~out].copy()
        print(f"left out {OUT_FROM} to {OUT_TO}; all checks once more on the days left")
        again = show_counts(x)
        if again:
            raise SystemExit(f"STOP for good before any return, after the branch: {again}")
    v = x.dropna(subset=["move"])
    print(
        f"WAY: {'THE BRANCH' if branch else 'WHOLE'}; days with a price: payment {int(v['pay'].sum())}, other {int((~v['pay']).sum())}"
    )

    marked = set()
    for s in OFFICIAL:
        d = dt.date.fromisoformat(s)
        marked |= {d, d + D1}
    mk = x[x["day"].isin(marked)]
    print(f"marked windows among asked days: {len(mk)}, payment days {int(mk['pay'].sum())}")

    main = lines_of(x)
    print("\n== figures ==")
    if branch:
        have = every.dropna(subset=["move"])
        span = have[(have["day"] >= OUT_FROM) & (have["day"] <= OUT_TO)]
        missing = int(
            x.loc[(x["day"] >= SINCE) & x["pay"], "day"].size
            - v.loc[v["day"] >= SINCE, "pay"].sum()
        )
        asked_since = int(every.loc[every["day"] >= SINCE, "pay"].sum())
        print(
            "Without March to July 2023, for which the source has no complete prices; payment days missing since February 2023:"
            f" {asked_since - main['c_n_pay']} of {asked_since} (of them without a price outside the span: {missing})"
        )
    show_lines("DECIDING", main)
    show_lines("without the marked windows (beside)", lines_of(x[~x["day"].isin(marked)]))
    if branch:
        show_lines(
            f"with the days of the span that have a price ({int(span['pay'].sum())} payment, {int((~span['pay']).sum())} other), beside",
            lines_of(every),
        )
        one = every[every["day"] == ALONE]
        for r in one.itertuples():
            print(f"28 July 2023 alone: payment={r.pay}, move {r.move:.3f}, lowest {r.worst:.3f}")
    print("payment days in the marked windows (move, lowest inside):")
    for r in mk[mk["pay"]].itertuples():
        print(f"  {r.day}: {r.move:.3f}, {r.worst:.3f}")
    print("extra by year (payment n, other n, extra, error, payment mean, other mean):")
    for y, g in v.groupby("year"):
        e, se = extra_of(g)
        p, o = g.loc[g["pay"], "move"], g.loc[~g["pay"], "move"]
        print(f"  {y}: {len(p)}, {len(o)}, {e:.3f}, {se:.3f}, {p.mean():.3f}, {o.mean():.3f}")

    days = weekdays(japan, FIRST, LAST)
    rf = bill_by_year(bill, FIRST, LAST)
    print(f"weekdays {len(days)} ({days[0]} to {days[-1]}), years of 261: {len(days) / 261:.4f}")
    print("bills by year, % :", {y: round(r * 252 / 100, 3) for y, r in rf.items()})
    for ev, name in ((False, "payment days"), (True, "every Tuesday to Friday")):
        for c in COSTS:
            m = money(x, days, c, ev)
            print(
                f"{name}, cost {c}: {m['a_year']:.4f}% a year, {m['n']} trades, largest loss {m['dd']:.4f}% finished,"
                f" {m['dd_in']:.4f}% inside the night"
            )
            print(
                "   by year (sum %, a year %, trades):",
                {y: (round(s, 3), round(r, 3), n) for y, (s, r, n) in m["by"].items()},
            )
    late = ratios(x, days, rf, "2022-Oct 2026")

    print("\nearlier spans for P2 to P4")
    mid, _, _ = span_old(japan, noon, dt.date(2015, 1, 1), dt.date(2021, 12, 31), a.old, False)
    both = pd.concat([mid, x], ignore_index=True)
    bdays = weekdays(japan, dt.date(2015, 1, 1), LAST)
    rfb = bill_by_year(bill, dt.date(2015, 1, 1), LAST)
    rb = ratios(both, bdays, rfb, "2015-Oct 2026")
    e0, e1 = dt.date(2000, 6, 1), dt.date(2014, 12, 31)
    early, _, _ = span_old(japan, noon, e0, e1, a.old, False)
    ev = early.dropna(subset=["move"])
    e, se = extra_of(ev)
    print(
        f"  2000-2014 check: payment {int(ev['pay'].sum())}, others {int((~ev['pay']).sum())}, extra {e:.3f} ({se:.3f}),"
        f" payment {ev.loc[ev['pay'], 'move'].mean():.3f}"
    )
    re = ratios(early, weekdays(japan, e0, e1), bill_by_year(bill, e0, e1), "2000-2014")
    passed(main["word"], re, rb, late)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["trial", "read"])
    ap.add_argument("--old", type=Path, default=STORE / "ext/ef_fx_minutes/raw")
    ap.add_argument("--new", type=Path, default=STORE / "ext/ef_fx_minutes_now/raw")
    ap.add_argument("--ticks", type=Path, default=STORE / "ext/ef_fx_ticks_2023/raw")
    ap.add_argument("--fred", type=Path, default=STORE / "ext/fx_rates/clean/fred.parquet")
    args = ap.parse_args()
    (trial if args.mode == "trial" else read)(args)
