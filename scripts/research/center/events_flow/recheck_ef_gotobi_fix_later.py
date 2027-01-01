"""Independent recomputation of ef_gotobi_fix_later, from sections 2, 3 and 6 of the plan alone.

Written by the reader before the programs of the round were opened. Default years are 2000 to 2014
(June 2000 on). Years above 2014 need --open-locked-years; nothing above 2021 is ever loaded.

Choices where the plan leaves room (all fixed before the read):
- "at most five minutes old": the bar's END (start plus one minute) lies at most 5 minutes before
  the named time.
- other days are Japanese working days, Tuesday to Friday (benchmark line of the plan's head).
- yardstick "every Tuesday to Friday": Japanese working days with a reading. The proof settles it:
  this gives the round's 3.5% a year, 16.3% and 0.41; counting Japanese holidays too it was 3.2%,
  16.9% and 0.34.
- money: sum of log moves less cost; a year = mean of the calendar-year sums.
- loss inside the night: finished sum before the trade, plus lowest low from entry to exit against
  the entry price, less the cost, from the last high of the finished sum (which starts at 0).
- bills: yearly mean of FRED DTB3 (three-month Treasury bill); gives the round's 0.80 and 1.62.
The variants used to settle these choices (stricter age rule, extra by year) are printed only for
periods ending by 2014: no variant is computed on the later years.
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import os
import sys
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
RAW = STORE / "ext" / "ef_fx_minutes" / "raw"
UTC = ZoneInfo("UTC")
NEW_YORK = ZoneInfo("America/New_York")
LONDON = ZoneInfo("Europe/London")


# ---------------------------------------------------------------- Japanese calendar, from the law
def nth_monday(year: int, month: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(0 - first.weekday()) % 7 + 7 * (n - 1))


def national_holidays(year: int) -> set[date]:
    d = lambda m, day: date(year, m, day)  # noqa: E731
    vernal = int(20.8431 + 0.242194 * (year - 1980) - (year - 1980) // 4)
    autumnal = int(23.2488 + 0.242194 * (year - 1980) - (year - 1980) // 4)
    named = {d(1, 1), nth_monday(year, 1, 2), d(2, 11), d(3, vernal), d(4, 29), d(5, 3), d(5, 5),
             d(9, autumnal), d(11, 3), d(11, 23)}
    if year >= 2007:
        named.add(d(5, 4))
    if year <= 2018:
        named.add(d(12, 23))
    if year >= 2020:
        named.add(d(2, 23))
    if year == 2020:
        named |= {d(7, 23), d(7, 24), d(8, 10)}          # marine, sports, mountain (moved)
    elif year == 2021:
        named |= {d(7, 22), d(7, 23), d(8, 8)}
    else:
        named.add(d(7, 20) if year <= 2002 else nth_monday(year, 7, 3))
        named.add(nth_monday(year, 10, 2))
        if year >= 2016:
            named.add(d(8, 11))
    named.add(d(9, 15) if year <= 2002 else nth_monday(year, 9, 3))
    if year == 2019:
        named |= {d(5, 1), d(10, 22)}                    # accession and enthronement
    out = set(named)
    # a day between two national holidays
    for h in named:
        mid = h + timedelta(days=1)
        if mid + timedelta(days=1) in named and mid not in named and mid.weekday() != 6:
            out.add(mid)
    # substitute for a holiday on a Sunday
    for h in sorted(named):
        if h.weekday() == 6:
            sub = h + timedelta(days=1)
            if year >= 2007:
                while sub in named:
                    sub += timedelta(days=1)
            out.add(sub)
    return out


def closed_days(year: int) -> set[date]:
    return national_holidays(year) | {date(year, 1, 2), date(year, 1, 3), date(year, 12, 31)}


class Calendar:
    def __init__(self, first: int, last: int):
        self.closed: set[date] = set()
        for y in range(first - 1, last + 1):
            self.closed |= closed_days(y)

    def working(self, d: date) -> bool:
        return d.weekday() < 5 and d not in self.closed

    def payment_days(self, first: int, last: int) -> set[date]:
        out = set()
        for y in range(first, last + 1):
            for m in range(1, 13):
                for day in (5, 10, 15, 20, 25, 30):
                    if day > calendar.monthrange(y, m)[1]:
                        continue
                    d = date(y, m, day)
                    while not self.working(d):
                        d -= timedelta(days=1)
                    out.add(d)
        return out


# ---------------------------------------------------------------- bars
def load_bars(years: range) -> tuple[np.ndarray, np.ndarray, np.ndarray, list[str]]:
    parts, notes = [], []
    for y in years:
        path = RAW / f"USDJPY_M1_{y}.zip"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        with zipfile.ZipFile(path) as z:
            name = [n for n in z.namelist() if n.lower().endswith(".csv")]
            assert len(name) == 1, name
            with z.open(name[0]) as f:
                df = pd.read_csv(f, sep=";", header=None, usecols=[0, 3, 4],
                                 names=["t", "o", "h", "low", "close", "v"], dtype={"t": str})
        t = pd.to_datetime(df["t"], format="%Y%m%d %H%M%S")
        part = pd.DataFrame({"t": t, "low": df["low"], "close": df["close"]})
        parts.append(part)
        med = part["close"].median()
        odd = int(((part["low"] < 0.5 * med) | (part["close"] > 2 * med)
                   | (part["close"] < 0.5 * med)).sum())
        notes.append(f"file {y}: sha256 {digest} bars {len(part)} first {t.min()} last {t.max()} "
                     f"absurd bars {odd}")
    bars = pd.concat(parts, ignore_index=True).sort_values("t", kind="stable")
    dup = int(bars["t"].duplicated().sum())
    notes.append(f"duplicate bar times: {dup}")
    bars = bars.drop_duplicates("t", keep="last")
    minutes = bars["t"].to_numpy().astype("datetime64[m]").astype(np.int64)
    return minutes, bars["close"].to_numpy(float), bars["low"].to_numpy(float), notes


def file_minute(tokyo_day: date, hh: int, mm: int) -> int:
    """The named Tokyo time as a minute number in the clock of the files."""
    utc = (datetime(tokyo_day.year, tokyo_day.month, tokyo_day.day, hh, mm) - timedelta(hours=9)
           ).replace(tzinfo=UTC)
    if utc.year >= 2019:
        local = utc.astimezone(LONDON).replace(tzinfo=None) - timedelta(hours=5)
    else:
        local = utc.astimezone(NEW_YORK).replace(tzinfo=None)
    return int(np.datetime64(local, "m").astype(np.int64))


def last_bar(minutes: np.ndarray, at: int, max_start_age: int) -> int | None:
    """Index of the last bar that has ended by `at` and started at most max_start_age before it."""
    i = int(np.searchsorted(minutes, at - 1, side="right")) - 1
    if i < 0 or at - minutes[i] > max_start_age:
        return None
    return i


def trades(cal: Calendar, minutes, close, low, start: date, end: date,
           max_start_age: int) -> pd.DataFrame:
    pay = cal.payment_days(start.year, end.year)
    rows = []
    d = start
    while d <= end:
        if d.weekday() in (1, 2, 3, 4):
            a, b = file_minute(d, 3, 0), file_minute(d, 9, 55)
            i, j = last_bar(minutes, a, max_start_age), last_bar(minutes, b, max_start_age)
            row = {"date": d, "year": d.year, "weekday": d.weekday(), "working": cal.working(d),
                   "payment": d in pay, "move": np.nan, "worst": np.nan}
            if i is not None and j is not None and j > i:
                entry, exit_ = close[i], close[j]
                k0 = int(np.searchsorted(minutes, a, side="left"))
                lows = low[k0:j + 1]
                worst = min(lows.min() if len(lows) else exit_, exit_, entry)
                row["move"] = 1e4 * np.log(exit_ / entry)
                row["worst"] = 1e4 * np.log(worst / entry)
            rows.append(row)
        d += timedelta(days=1)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- figures
def extra(table: pd.DataFrame) -> dict:
    """Working Tuesdays to Fridays with a reading, grouped by year and weekday."""
    t = table[table["working"] & table["move"].notna()]
    n = var = tot = pay_sum = oth_n = 0.0
    sizes, dropped = [], 0
    for _, g in t.groupby(["year", "weekday"]):
        p, o = g.loc[g["payment"], "move"], g.loc[~g["payment"], "move"]
        if len(p) < 2 or len(o) < 2:
            dropped += len(p)
            continue
        w = len(p)
        n += w
        oth_n += len(o)
        tot += w * (p.mean() - o.mean())
        var += w * w * (p.var(ddof=1) / len(p) + o.var(ddof=1) / len(o))
        pay_sum += p.sum()
        sizes.append((len(p), len(o)))
    e, se = tot / n, np.sqrt(var) / n
    return {"extra": e, "error": se, "t": e / se, "payment_mean": pay_sum / n,
            "payment_n": int(n), "other_n": int(oth_n), "dropped_payment": dropped,
            "smallest_group": (min(s[0] for s in sizes), min(s[1] for s in sizes))}


def lines(table: pd.DataFrame) -> tuple[dict, dict, dict, str]:
    full = extra(table)
    ex = extra(table[~table["year"].isin([2018, 2019, 2020])])
    ok = {"a": full["extra"] >= 1.65 * full["error"], "b": full["payment_mean"] >= 3.0,
          "c": ex["extra"] > 0}
    if all(ok.values()):
        word = "held on the later years"
    elif ok["a"] and ok["c"]:
        word = "the pattern lives on, too small to earn from"
        if not full["payment_mean"] > 0:
            word += "; the dollar did not rise on payment days; the other days fell"
    else:
        word = "gone or not shown"
    return full, ex, ok, word


def money(sel: pd.DataFrame, cost: float, years: list[int]) -> dict:
    sel = sel.sort_values("date")
    r = sel["move"].to_numpy() - cost
    eq = np.concatenate([[0.0], np.cumsum(r)])
    peak = np.maximum.accumulate(eq)
    finished = float(np.max(peak - eq))
    inside = eq[:-1] + sel["worst"].to_numpy() - cost
    night = float(max(np.max(peak[:-1] - inside), finished))
    by_year = {y: float((sel.loc[sel["year"] == y, "move"] - cost).sum()) / 100 for y in years}
    return {"a_year": float(np.mean(list(by_year.values()))), "loss_finished": finished / 100,
            "loss_night": night / 100, "total": float(r.sum()) / 100, "trades": len(r),
            "by_year": by_year}


def bill_rates(series: str) -> dict[int, float]:
    f = pd.read_parquet(STORE / "ext" / "fx_rates" / "clean" / "fred.parquet")
    s = f.loc[f["series"] == series, "value"].dropna()
    s = s[s.index.year <= 2021]
    return s.groupby(s.index.year).mean().to_dict()


def ratios(sel: pd.DataFrame, cost: float, start: date, end: date,
           rates: dict) -> tuple[float, float]:
    """(idle money earns nothing, idle money earns bills), on all weekdays."""
    days = pd.bdate_range(start, end)
    ret = pd.Series(0.0, index=days)
    ret.loc[pd.to_datetime(sel["date"])] = sel["move"].to_numpy() - cost
    rf = np.array([rates[d.year] * 100 / 252 for d in days])   # hundredths of a per cent a day
    hard = ret.to_numpy() - rf
    easy = ret.to_numpy()
    ratio = lambda x: float(x.mean() / x.std(ddof=1) * np.sqrt(252))  # noqa: E731
    return ratio(hard), ratio(easy)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--first", type=int, default=2000)
    ap.add_argument("--last", type=int, default=2014)
    ap.add_argument("--open-locked-years", action="store_true")
    ap.add_argument("--dump", required=True, help="per-day moves, outside the repository")
    args = ap.parse_args()
    if args.last > 2021 or args.first < 2000 or args.first > args.last:
        sys.exit("refused: only 2000 to 2021")
    if args.last > 2014 and not args.open_locked_years:
        sys.exit("refused: years above 2014 are closed")

    start = date(2000, 6, 1) if args.first == 2000 else date(args.first, 1, 1)
    end = date(args.last, 12, 31)
    years = list(range(args.first, args.last + 1))
    cal = Calendar(args.first, args.last)
    # the year before is needed for the night of 1 January only
    minutes, close, low, notes = load_bars(range(max(2000, args.first - 1), args.last + 1))
    print("\n".join(notes))
    table = trades(cal, minutes, close, low, start, end, 6)
    table.to_csv(args.dump, index=False)
    proof = args.last <= 2014

    print(f"\nperiod {start} to {end}")
    asked = table[table["working"]]
    pay_asked = asked[asked["payment"]]
    no_pay = int(pay_asked["move"].isna().sum())
    no_other = int(asked.loc[~asked["payment"], "move"].isna().sum())
    print(f"payment days asked {len(pay_asked)}, without a reading {no_pay}; "
          f"other days asked {len(asked) - len(pay_asked)}, without {no_other}")

    full, ex, ok, word = lines(table)
    shown = lambda k, f: print(  # noqa: E731
        f"{k}: extra {f['extra']:.4f} error {f['error']:.4f} t {f['t']:.4f} payment mean "
        f"{f['payment_mean']:.4f} payment n {f['payment_n']} other n {f['other_n']} "
        f"dropped {f['dropped_payment']} smallest group {f['smallest_group']}")
    shown("all", full)
    shown("without 2018-2020", ex)
    print(f"line a {ok['a']} (extra - 1.65 errors = {full['extra'] - 1.65 * full['error']:.4f}); "
          f"line b {ok['b']}; line c {ok['c']}")
    print(f"WORD: {word}")
    if proof:
        shown("stricter age rule (bar start within 5 min), proof only",
              extra(trades(cal, minutes, close, low, start, end, 5)))

    bv = date(2016, 6, 24)
    if start <= bv <= end:
        day = table[table["date"] == bv]
        rec = day.iloc[0]
        print(f"\n24 June 2016: payment day {bool(rec['payment'])}, move {rec['move']:.4f}, "
              f"lowest against entry {rec['worst']:.4f}")
        f2, e2, ok2, w2 = lines(table[table["date"] != bv])
        shown("without 24 June 2016", f2)
        shown("without 24 June 2016 and 2018-2020", e2)
        print(f"lines without it: a {ok2['a']} b {ok2['b']} c {ok2['c']}; WORD without it: {w2}")

    got = table[table["move"].notna()]
    sets = {"payment days": got[got["payment"] & got["working"]],
            "every working Tue-Fri": got[got["working"]]}
    rates = bill_rates("DTB3")
    print("\nbills by year (DTB3, per cent): " + ", ".join(f"{y} {rates[y]:.3f}" for y in years))
    money_years = years[1:] if args.first == 2000 else years
    for name, sel in sets.items():
        for cost in (1.0, 2.0):
            m = money(sel, cost, money_years)
            m_all = money(sel, cost, years)
            hard, easy = ratios(sel, cost, start, end, rates)
            print(f"\n{name}, cost {cost}: trades {m_all['trades']} a year {m['a_year']:.4f}% "
                  f"(years {money_years[0]}-{money_years[-1]}), "
                  f"sum of all trades {m_all['total']:.4f}%, "
                  f"largest loss finished {m_all['loss_finished']:.4f}% inside the night "
                  f"{m_all['loss_night']:.4f}%")
            print(f"  ratio above bills: idle earns nothing {hard:.4f}, "
                  f"idle earns bills {easy:.4f}")
            print("  by year: " + ", ".join(f"{y} {v:.4f}" for y, v in m_all["by_year"].items()))

    if not proof:
        return
    by = []
    for y in years:
        s = got[(got["year"] == y) & got["working"]]
        p, o = s.loc[s["payment"], "move"], s.loc[~s["payment"], "move"]
        by.append(f"{y}: payment {p.mean():.3f} (n {len(p)}) other {o.mean():.3f} (n {len(o)}) "
                  f"extra {extra(table[table['year'] == y])['extra']:.3f}")
    print("\nby year, move before cost in hundredths of a per cent:\n" + "\n".join(by))


if __name__ == "__main__":
    main()
