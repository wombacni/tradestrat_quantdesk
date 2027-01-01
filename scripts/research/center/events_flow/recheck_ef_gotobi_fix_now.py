"""Independent second program for the one read of ``ef_gotobi_fix_now``.

Written from sections 2, 3, 5, 6 and 7 of the plan (and section 2 of ef_gotobi_fix_later) alone,
without opening any program of the round. Prints statistics only.

    proof            the frozen rule on 2015 to 2021 (raw files of the store)
    files DIR        the whole program on the zip files of DIR (invented files)
    read             2022 to October 2026 (ext/ef_fx_minutes_now/raw)

Choices where the plan leaves room: see CHOICES below.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import zipfile
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

CHOICES = [
    "bar ends one minute after its stamp; a price is used if that end is at most 5 minutes before the hour asked",
    "every Tuesday to Friday = Japanese working days; holidays rebuilt here from the law",
    "gaps: 10,000 |ln(price at 12:00 New York / DEXJPUS)|, middle value; season 'between' = only one of US and EU on summer time",
    "clock per calendar year of the file stamp; smallest sum of the three season gaps",
    "jump that turns back: the bar at 2:59 or 9:54 moves over 40 against the bar before and the next bar (within a minute) over 40 back",
    "a year = calendar months of the span / 12; 2026 has ten months",
    "bill rate = the year's mean of DTB3 (to the end of the span), divided by 252 on each Monday to Friday",
    "ratio = mean / standard deviation (n-1) of all Monday to Friday, times root 252",
    "gain beyond the yardstick = intercept of daily excess returns on the yardstick's daily excess returns, times 252",
    "line c: groups of year and weekday built from days from 1 February 2023 on only",
]

STORE = Path(os.environ.get("QUANTDESK_STORE", "/Users/wombacni/Documents/tradestrat_quantdesk/data/store"))
SINCE = date(2023, 2, 1)
INTERVENTIONS = [date.fromisoformat(x) for x in (
    "2022-09-22", "2022-10-21", "2022-10-24", "2024-04-29", "2024-05-01", "2024-07-11", "2024-07-12",
    "2026-04-30", "2026-05-04", "2026-05-06", "2026-07-30", "2026-07-31", "2026-08-03")]


# ---------------------------------------------------------------- Japanese calendar

def nth_monday(y, m, n):
    d = date(y, m, 1)
    return d + timedelta((-d.weekday()) % 7 + 7 * (n - 1))


VERNAL = {2015: 21, 2016: 20, 2017: 20, 2018: 21, 2019: 21, 2020: 20, 2021: 20, 2022: 21, 2023: 21,
          2024: 20, 2025: 20, 2026: 20, 2027: 21}
AUTUMN = {2015: 23, 2016: 22, 2017: 23, 2018: 23, 2019: 23, 2020: 22, 2021: 23, 2022: 23, 2023: 23,
          2024: 22, 2025: 23, 2026: 23, 2027: 23}


def national_holidays(y):
    h = {date(y, 1, 1), nth_monday(y, 1, 2), date(y, 2, 11), date(y, 3, VERNAL[y]), date(y, 4, 29),
         date(y, 5, 3), date(y, 5, 4), date(y, 5, 5), nth_monday(y, 9, 3), date(y, 9, AUTUMN[y]),
         date(y, 11, 3), date(y, 11, 23)}
    if y >= 2020:
        h.add(date(y, 2, 23))
    if y <= 2018:
        h.add(date(y, 12, 23))
    if y == 2020:
        h |= {date(y, 7, 23), date(y, 7, 24), date(y, 8, 10)}
    elif y == 2021:
        h |= {date(y, 7, 22), date(y, 7, 23), date(y, 8, 8)}
    else:
        h |= {nth_monday(y, 7, 3), nth_monday(y, 10, 2)}
        if y >= 2016:
            h.add(date(y, 8, 11))
    if y == 2019:
        h |= {date(y, 5, 1), date(y, 10, 22)}
    # a day between two holidays
    between = set()
    for d in h:
        m = d + timedelta(1)
        if m not in h and m + timedelta(1) in h and m.weekday() != 6:
            between.add(m)
    # a holiday on a Sunday moves to the next day that is none
    substitutes = set()
    for d in h:
        if d.weekday() == 6:
            s = d + timedelta(1)
            while s in h:
                s += timedelta(1)
            substitutes.add(s)
    return h | between | substitutes


HOL = {y: national_holidays(y) for y in range(2015, 2028)}


def banks_open(d):
    if d.weekday() >= 5:
        return False
    if (d.month, d.day) in ((1, 2), (1, 3), (12, 31), (1, 1)):
        return False
    return d not in HOL[d.year]


def payment_days(first, last):
    out = set()
    y, m = first.year, first.month
    while date(y, m, 1) <= last + timedelta(40) and y <= 2027:
        for n in (5, 10, 15, 20, 25, 30):
            try:
                d = date(y, m, n)
            except ValueError:
                continue
            while not banks_open(d):
                d -= timedelta(1)
            out.add(d)
        m += 1
        if m == 13:
            y, m = y + 1, 1
    return {d for d in out if first <= d <= last}


def asked_days(first, last):
    d, out = first, []
    while d <= last:
        if d.weekday() in (1, 2, 3, 4) and banks_open(d):
            out.append(d)
        d += timedelta(1)
    return out


# ---------------------------------------------------------------- files and clocks

def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_zip(path):
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist() if n.lower().endswith(".csv")]
        assert len(names) == 1, (path, names)
        raw = z.read(names[0])
    df = pd.read_csv(io.BytesIO(raw), sep=";", header=None,
                     names=["t", "open", "high", "low", "close", "volume"], dtype={"t": str})
    df["t"] = pd.to_datetime(df["t"], format="%Y%m%d %H%M%S")
    return df[["t", "open", "high", "low", "close"]]


def load_files(files, last):
    frames = [read_zip(f) for f in files]
    bars = pd.concat(frames, ignore_index=True)
    n = len(bars)
    bars = bars[bars.t < pd.Timestamp(last) + pd.Timedelta(days=1)]
    cut = n - len(bars)
    dup = int(bars.t.duplicated().sum())
    bars = bars.drop_duplicates("t").sort_values("t").reset_index(drop=True)
    assert (bars[["open", "high", "low", "close"]] > 0).all().all(), "price not above zero"
    return bars, cut, dup


CLOCKS = ["london", "new_york", "est"]


def to_utc(t: pd.Series, clock: str) -> pd.Series:
    if clock == "est":
        return (t + pd.Timedelta(hours=5)).dt.tz_localize("UTC")
    if clock == "london":
        local, zone = t + pd.Timedelta(hours=5), "Europe/London"
    else:
        local, zone = t, "America/New_York"
    return local.dt.tz_localize(zone, ambiguous="NaT", nonexistent="NaT").dt.tz_convert("UTC")


def utc_index(bars, clock):
    """bars of one clock, with start in UTC as int64 minutes since 1970."""
    u = to_utc(bars.t, clock)
    ok = u.notna()
    b = bars[ok].copy()
    b["u"] = (u[ok].dt.tz_localize(None).to_numpy().astype("datetime64[m]")).astype(np.int64)
    return b.sort_values("u").drop_duplicates("u").reset_index(drop=True)


def minute(local: pd.Timestamp, zone: str) -> int:
    u = local.tz_localize(zone).tz_convert("UTC").tz_localize(None)
    return int(np.datetime64(u, "m").astype(np.int64))


def last_index(u, T):
    """index of the last bar that ended by T and ended at most five minutes before it, else -1."""
    i = int(np.searchsorted(u, T - 1, side="right")) - 1
    if i < 0 or T - (u[i] + 1) > 5:
        return -1
    return i


def season(d: date):
    t = pd.Timestamp(d) + pd.Timedelta(hours=12)
    us = t.tz_localize("America/New_York").dst() != pd.Timedelta(0)
    eu = t.tz_localize("America/New_York").tz_convert("Europe/London").dst() != pd.Timedelta(0)
    return "summer" if us and eu else "winter" if not us and not eu else "between"


def rates():
    f = pd.read_parquet(STORE / "ext/fx_rates/clean/fred.parquet")
    noon = f[f.series == "DEXJPUS"].value.dropna()
    bill = f[f.series == "DTB3"].value.dropna()
    return noon, bill


def noon_gaps(bars_by_clock, noon, years):
    rows = []
    for clock, b in bars_by_clock.items():
        u, c = b.u.to_numpy(), b.close.to_numpy()
        for d, v in noon.items():
            if d.year not in years:
                continue
            i = last_index(u, minute(d + pd.Timedelta(hours=12), "America/New_York"))
            if i >= 0:
                rows.append((clock, d.year, d.month, season(d.date()), 1e4 * abs(np.log(c[i] / v))))
    return pd.DataFrame(rows, columns=["clock", "year", "month", "season", "gap"])


def choose_clocks(bars, noon, first, last):
    years = sorted(set(bars.t.dt.year))
    span = noon[(noon.index >= pd.Timestamp(first)) & (noon.index <= pd.Timestamp(last))]
    by = {k: utc_index(bars, k) for k in CLOCKS}
    g = noon_gaps(by, span, years)
    seas = g.groupby(["year", "clock", "season"]).gap.median()
    chosen, info = {}, {}
    for y in sorted(set(g.year)):
        sums = {k: float(seas.loc[y, k].sum()) for k in CLOCKS}
        best = min(CLOCKS, key=lambda k: (sums[k], CLOCKS.index(k)))
        chosen[y] = best
        gy = g[(g.year == y) & (g.clock == best)]
        info[y] = {"clock": best, "sums": {k: round(v, 2) for k, v in sums.items()},
                   "seasons": {k: round(float(v), 2) for k, v in seas.loc[y, best].items()},
                   "largest_month": round(float(gy.groupby("month").gap.median().max()), 2),
                   "worst_season": float(seas.loc[y, best].max()),
                   "worst_month": float(gy.groupby("month").gap.median().max()),
                   "months": int(gy.month.nunique()), "noon_days": int(len(gy))}
    return chosen, info, by


def joined(bars_by_clock, chosen):
    parts = []
    for y, clock in chosen.items():
        b = bars_by_clock[clock]
        parts.append(b[b.t.dt.year == y])
    return pd.concat(parts).sort_values("u").drop_duplicates("u").reset_index(drop=True)


def period_and_files(folder):
    """The loaded files, checked against the load's own note, and the end of the period they allow."""
    folder = Path(folder)
    if not (folder / "closed.json").exists():
        raise SystemExit("the load was not closed")
    noted = {}
    for line in (folder / "provenance.jsonl").read_text().splitlines():
        row = json.loads(line)
        if "file" in row and "sha256" in row:
            noted[Path(row["file"]).name] = row["sha256"]
    files = sorted((folder / "raw").glob("*.zip"))
    for f in files:
        if noted.get(f.name) != sha(f):
            raise SystemExit(f"not the file that was loaded: {f.name}")
    names = {f.stem.split("_")[-1] for f in files}
    for y in ("2022", "2023", "2024", "2025"):
        if y not in names:
            raise SystemExit(f"year {y} missing")
    if "2026" in names:
        return files, date(2026, 10, 31)
    m = 0
    while m < 10 and f"2026{m + 1:02d}" in names:
        m += 1
    last = date(2025, 12, 31) if m == 0 else date(2026 + (m + 1) // 13, m % 12 + 1, 1) - timedelta(1)
    return files, last


# ---------------------------------------------------------------- the trade

def trades(b, first, last):
    u = b.u.to_numpy()
    o = {k: b[k].to_numpy() for k in ("close", "low")}
    pay = payment_days(first, last)
    rows, spikes = [], []
    for d in asked_days(first, last):
        t3 = minute(pd.Timestamp(d) + pd.Timedelta(hours=3), "Asia/Tokyo")
        t955 = minute(pd.Timestamp(d) + pd.Timedelta(hours=9, minutes=55), "Asia/Tokyo")
        i, j = last_index(u, t3), last_index(u, t955)
        for start in (t3 - 1, t955 - 1):
            k = int(np.searchsorted(u, start))
            if 0 < k < len(u) - 1 and u[k] == start and u[k + 1] - u[k] <= 1:
                a = 1e4 * np.log(o["close"][k] / o["close"][k - 1])
                z = 1e4 * np.log(o["close"][k + 1] / o["close"][k])
                if abs(a) > 40 and abs(z) > 40 and a * z < 0:
                    spikes.append(d.isoformat())
        if i < 0 or j < 0:
            rows.append((d, d in pay, np.nan, np.nan))
            continue
        buy = o["close"][i]
        lo_i = int(np.searchsorted(u, t3))
        lo_j = int(np.searchsorted(u, t955 - 1, side="right"))
        low = min(float(o["low"][lo_i:lo_j].min()) if lo_j > lo_i else buy, buy, o["close"][j])
        rows.append((d, d in pay, 1e4 * np.log(o["close"][j] / buy), 1e4 * np.log(low / buy)))
    t = pd.DataFrame(rows, columns=["day", "pay", "move", "low"])
    t["year"] = [x.year for x in t.day]
    t["wd"] = [x.weekday() for x in t.day]
    return t, spikes


def extra(t):
    t = t.dropna(subset=["move"])
    used, left = [], 0
    for _, g in t.groupby(["year", "wd"]):
        p, q = g[g.pay].move.to_numpy(), g[~g.pay].move.to_numpy()
        if len(p) < 2 or len(q) < 2:
            left += len(p)
            continue
        used.append((len(p), p.mean() - q.mean(), p.var(ddof=1) / len(p) + q.var(ddof=1) / len(q)))
    n = np.array([x[0] for x in used], float)
    w = n / n.sum()
    e = float((w * [x[1] for x in used]).sum())
    se = float(np.sqrt((w ** 2 * [x[2] for x in used]).sum()))
    pm = t[t.pay].move.to_numpy()
    om = t[~t.pay].move.to_numpy()
    return {"pay_days": int(len(pm)), "other_days": int(len(om)), "left_out": int(left), "extra": e,
            "error": se, "t": e / se, "pay_mean": float(pm.mean()),
            "pay_error": float(pm.std(ddof=1) / np.sqrt(len(pm))), "other_mean": float(om.mean())}


def lines(t):
    whole = extra(t)
    late = extra(t[t.day >= SINCE]) if (t.day >= SINCE).any() else None
    a = whole["extra"] >= 1.65 * whole["error"]
    b = whole["pay_mean"] >= 3.0
    c = late is not None and late["extra"] > 0 and late["pay_mean"] > 1.3
    if whole["extra"] <= 0 or whole["pay_mean"] <= 1.3:
        word = "GONE"
    elif a and b and c:
        word = "STILL ALIVE"
    else:
        word = "WEAKER"
    return {"whole": whole, "since_2023_02": late, "a": bool(a), "b": bool(b), "c": bool(c), "word": word}


# ---------------------------------------------------------------- money

def money(t, cost, which, months):
    x = t.dropna(subset=["move"])
    if which == "pay":
        x = x[x.pay]
    net = (x.move.to_numpy() - cost) / 100.0
    cum = np.cumsum(net)
    peak = np.maximum.accumulate(np.concatenate([[0.0], cum]))
    finished = float((peak[1:] - cum).max())
    before = np.concatenate([[0.0], cum[:-1]])
    trough = before + (x.low.to_numpy() - cost) / 100.0
    inside = float(max(finished, (peak[:-1] - trough).max()))
    return {"trades": int(len(x)), "mean_move": float(x.move.mean()), "a_year": float(net.sum() / (months / 12)),
            "loss_finished": finished, "loss_inside": inside,
            "by_year": {int(y): round(float(v), 2) for y, v in pd.Series(net).groupby(x.year.to_numpy()).sum().items()}}


def bills_by_year(bill, first, last):
    s = bill[(bill.index >= pd.Timestamp(first)) & (bill.index <= pd.Timestamp(last))]
    return {int(y): float(v) for y, v in s.groupby(s.index.year).mean().items()}


def daily(t, cost, which, bills, first, last):
    """excess returns by Monday to Friday, per cent; soft = idle earns bills except on days held, hard = never."""
    days = pd.bdate_range(first, last)
    rf = pd.Series([bills[d.year] / 252 for d in days], index=days)
    x = t.dropna(subset=["move"])
    if which == "pay":
        x = x[x.pay]
    held = pd.Series((x.move.to_numpy() - cost) / 100.0, index=pd.to_datetime(x.day.tolist()))
    net = held.reindex(days)
    soft = (net - rf).fillna(0.0)
    hard = net.fillna(0.0) - rf
    return {"soft": soft, "hard": hard}


def sharpe(x):
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def beyond(x, y):
    beta = float(np.cov(x, y, ddof=1)[0, 1] / y.var(ddof=1))
    return float((x.mean() - beta * y.mean()) * 252)


def ratios(t, bill, first, last):
    bills = bills_by_year(bill, first, last)
    out = {}
    for cost in (1.3, 2.6):
        p, e = daily(t, cost, "pay", bills, first, last), daily(t, cost, "all", bills, first, last)
        out[cost] = {k: {"pay": sharpe(p[k]), "every": sharpe(e[k]), "gain_beyond": beyond(p[k], e[k])}
                     for k in ("soft", "hard")}
    return out


# ---------------------------------------------------------------- runs

def months_of(first, last):
    return (last.year - first.year) * 12 + last.month - first.month + 1


def run(files, first, last, costs, noon, bill, label):
    bars, cut, dup = load_files(files, last)
    chosen, info, by = choose_clocks(bars, noon, first, last)
    b = joined(by, chosen)
    print(f"== {label}: {first} to {last}")
    print("files", {Path(f).name: sha(f)[:16] for f in files})
    print(f"bars {len(bars)}, cut after the end {cut}, repeated stamps dropped {dup}")
    for y, v in info.items():
        print(f"clock {y}: " + json.dumps({k: w for k, w in v.items() if not k.startswith('worst')}))
    t, spikes = trades(b, first, last)
    share = t.move.isna().groupby(t.year).mean()
    stops = []
    for y, v in info.items():
        if v["worst_season"] > 2.0:
            stops.append(f"season gap over 2.0 in {y}")
        if v["worst_month"] > 2.0:
            stops.append(f"month gap over 2.0 in {y}")
    for y, v in share.items():
        if y not in info:
            stops.append(f"no clock for {y}")
        if v > 0.05:
            stops.append(f"over 5% without reading in {y}")
    if spikes:
        stops.append(f"jump at 2:59 or 9:54: {spikes}")
    print("days asked", t.groupby("year").size().to_dict(), "without reading",
          t.move.isna().groupby(t.year).sum().to_dict())
    print(f"calendar: payment days {int(t.pay.sum())}, other days {int((~t.pay).sum())}")
    print("largest month gap", max(v["largest_month"] for v in info.values()), "jumps", spikes)
    if stops:
        print("STOP:", stops)
        return None
    print("checks: none stops")
    months = months_of(first, last)
    res = {"lines": lines(t), "months": months, "chosen": chosen}

    def show(name, v):
        print(name, json.dumps({k: (round(x, 4) if isinstance(x, float) else x) for k, x in v.items()}))

    L = res["lines"]
    print(f"WORD: {L['word']}   lines a {L['a']}, b {L['b']}, c {L['c']}")
    show("whole period   ", L["whole"])
    if L["since_2023_02"]:
        show("from 2023-02-01", L["since_2023_02"])

    marked = {d + timedelta(k) for d in INTERVENTIONS for k in (0, 1)}
    m = t[t.day.isin(marked)]
    res["marked"] = m
    if len(m):
        W = lines(t[~t.day.isin(marked)])
        res["without_marked"] = W
        print(f"marked windows {len(m)}, of them payment days {int(m.pay.sum())}")
        print(f"without them (shown, changes nothing): WORD {W['word']}, a {W['a']}, b {W['b']}, c {W['c']}")
        show("  whole period   ", W["whole"])
        show("  from 2023-02-01", W["since_2023_02"])
        for r in m[m.pay].itertuples():
            print(f"  marked payment day {r.day}: move {r.move:.2f}")
        mp = m[m.pay].move.dropna()
        print(f"  sum of the marked payment days {mp.sum():.2f}, mean {mp.mean():.2f}")

    yrs = {}
    for y, g in t.dropna(subset=["move"]).groupby("year"):
        e = extra(g)
        yrs[int(y)] = (round(e["extra"], 2), round(e["error"], 2), round(e["pay_mean"], 2), e["pay_days"])
    print("by year (extra, error, payment mean, payment days)", yrs)
    if first <= SINCE <= last:
        g = t[(t.day >= SINCE)].dropna(subset=["move"])
        yy = {}
        for y, h in g.groupby("year"):
            e = extra(h)
            yy[int(y)] = (round(e["extra"], 2), round(e["error"], 2), round(e["pay_mean"], 2), e["pay_days"])
        print("from February 2023 by year", yy)

    res["money"] = {}
    for cost in costs:
        for which, name in (("pay", "payment days"), ("all", "every Tue to Fri")):
            v = money(t, cost, which, months)
            res["money"][(cost, which)] = v
            print(f"money {name}, cost {cost}: trades {v['trades']} mean move {v['mean_move']:.2f} "
                  f"a year {v['a_year']:.2f}% loss finished {v['loss_finished']:.2f}% inside the night "
                  f"{v['loss_inside']:.2f}% by year {v['by_year']}")
    res["bills"] = bills_by_year(bill, first, last)
    print("bills by year", {k: round(v, 2) for k, v in res["bills"].items()})
    res["t"] = t
    return res


def show_ratios(name, r):
    for cost, v in r.items():
        for k in ("soft", "hard"):
            w = v[k]
            print(f"ratio {name} cost {cost} [{k}]: payment days {w['pay']:.2f}, every Tue to Fri {w['every']:.2f}, "
                  f"gain beyond {w['gain_beyond']:.2f}% a year")


def old_files(first_year=2015, last_year=2021):
    return [STORE / f"ext/ef_fx_minutes/raw/USDJPY_M1_{y}.zip" for y in range(first_year, last_year + 1)]


def main():
    mode = sys.argv[1]
    noon, bill = rates()
    print("rates file", sha(STORE / "ext/fx_rates/clean/fred.parquet")[:16], "program", sha(__file__))
    if mode == "proof":
        r = run(old_files(), date(2015, 1, 1), date(2021, 12, 31), (1.0, 2.0), noon, bill, "proof")
        L = r["lines"]
        x = extra(r["t"][~r["t"].year.isin([2018, 2019, 2020])])
        print("without 2018 to 2020", {k: round(v, 2) for k, v in x.items()})
        t = r["t"]
        print("without 24 June 2016", {k: round(v, 2) for k, v in extra(t[t.day != date(2016, 6, 24)]).items()})
        print("L", round(L["whole"]["extra"], 2), round(L["whole"]["error"], 2), round(L["whole"]["pay_mean"], 2))
        show_ratios("2015 to 2021, cost 1.0/2.0 basis", {})
        bills = bills_by_year(bill, date(2015, 1, 1), date(2021, 12, 31))
        for cost in (1.0, 2.0, 1.3, 2.6):
            p = daily(t, cost, "pay", bills, date(2015, 1, 1), date(2021, 12, 31))
            e = daily(t, cost, "all", bills, date(2015, 1, 1), date(2021, 12, 31))
            held = t.dropna(subset=["move"])
            days = pd.bdate_range(date(2015, 1, 1), date(2021, 12, 31))

            def allday(which):
                h = held[held.pay] if which == "pay" else held
                s = pd.Series((h.move.to_numpy() - cost) / 100.0, index=pd.to_datetime(h.day.tolist()))
                return s.reindex(days).fillna(0.0)

            print(f"cost {cost}: nothing {sharpe(p['hard']):.2f}/{sharpe(e['hard']):.2f}  soft "
                  f"{sharpe(p['soft']):.2f}/{sharpe(e['soft']):.2f}  bills all day {sharpe(allday('pay')):.2f}/"
                  f"{sharpe(allday('all')):.2f}  beyond hard {beyond(p['hard'], e['hard']):.2f} soft "
                  f"{beyond(p['soft'], e['soft']):.2f}")
        return
    if mode == "files":
        folder = Path(sys.argv[2])
        first = date.fromisoformat(sys.argv[3]) if len(sys.argv) > 3 else date(2022, 1, 1)
        last = date.fromisoformat(sys.argv[4]) if len(sys.argv) > 4 else date(2026, 10, 31)
        r = run(sorted(folder.glob("*.zip")), first, last, (1.3, 2.6), noon, bill, "files of " + str(folder))
        if r:
            show_ratios("this span", ratios(r["t"], bill, first, last))
        return
    assert mode == "read"
    first = date(2022, 1, 1)
    files, last = period_and_files(STORE / "ext/ef_fx_minutes_now")
    now = run(files, first, last, (1.3, 2.6), noon, bill, "THE READ")
    if not now:
        return
    print("-- section 5, cost 1.3 unless said; soft = idle earns bills except on payment days, hard = idle earns nothing")
    show_ratios("2022 to Oct 2026", ratios(now["t"], bill, first, last))
    old = run(old_files(), date(2015, 1, 1), date(2021, 12, 31), (1.3, 2.6), noon, bill, "2015 to 2021 again")
    show_ratios("2015 to 2021", ratios(old["t"], bill, date(2015, 1, 1), date(2021, 12, 31)))
    both = pd.concat([old["t"], now["t"]], ignore_index=True)
    rb = ratios(both, bill, date(2015, 1, 1), last)
    show_ratios("2015 to Oct 2026", rb)
    rn = ratios(now["t"], bill, first, last)
    word = now["lines"]["word"]
    for k in ("soft", "hard"):
        # 2000 to 2014 is not recomputed here: P2 and P4 take its figures from the plan
        p2 = rb[1.3][k]["pay"] > 0 and rb[1.3][k]["pay"] >= 0.5 * 1.36
        p3 = rb[1.3][k]["pay"] >= 0.75 and rb[2.6][k]["pay"] >= 0.5
        p4 = rb[1.3][k]["gain_beyond"] > 0 and rb[1.3][k]["pay"] >= rb[1.3][k]["every"]
        p5 = rn[1.3][k]["pay"] > 0 and rn[1.3][k]["gain_beyond"] > 0 and rn[1.3][k]["pay"] >= rn[1.3][k]["every"]
        print(f"[{k}] word {word}: P2 {p2} P3 {p3} P4 (2015 to Oct 2026 part) {p4} P5 {p5}")


if __name__ == "__main__":
    main()
