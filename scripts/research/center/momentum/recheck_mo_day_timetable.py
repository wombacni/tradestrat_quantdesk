"""Independent recomputation of the frozen plan mo_day_timetable (checker, no part in momentum-r12).

Written from sections 2, 3 and 5 of the plan and from config/research/mo_day_timetable.yaml alone.

    python recheck_mo_day_timetable.py learn               learning years only
    python recheck_mo_day_timetable.py rehearse            closed-year path on invented prices
    python recheck_mo_day_timetable.py read --years-closed-by-order    the one read

Choices where the plan leaves something open:
 1. A bar's price is known at its end (start + 1 minute); "at most ten minutes old" is the age of
    that end at the mark.
 2. Monday to Friday and "the working day" are weekdays by the leg's own calendar; no holiday list.
 3. Brent's middle size is the median of the sizes of all earlier days of the years of the run that
    have a size (both prices of the signal), not of closed years that are not tested.
 4. Only the files of the years of the run are loaded.
 5. A year is the sum of the daily results divided by the number of years; the swing is the daily
    standard deviation times the root of the weekdays per year.
 6. Bills: FRED DTB3, plain mean over the weekdays of the run.
 7. Made-up timetables: one start per leg, drawn on its own, the same on all days; compared by the
    return a year after the middle cost. Brent's direction and middle size are taken again for each
    start, seen five minutes before it. A made-up position that would be held between 16:45 and
    19:00 New York is not entered on that day; the real legs are as the plan writes them.
 8. Checks: "within 3 bp" is the median gap at noon New York, and noon must be nearer than 11:00 and
    13:00; "by day" is the correlation of daily changes at the cash close; "apart" is the gap in
    level on one day.
"""

import argparse
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
CFG = yaml.safe_load((ROOT / "config/research/mo_day_timetable.yaml").read_text())
LEGS = CFG["legs"]
LEARN = [2011, 2013, 2014, 2016, 2018, 2021]
CLOSED = [2012, 2015, 2017, 2019, 2020]
EARLIER = CFG["beside"]["currencies_earlier"]
WITHHELD = CFG["beside"]["withheld"]
FX_SET = {"EURUSD", "GBPUSD", "USDJPY"}
NO_FILES = {("ETXEUR", 2019), ("ETXEUR", 2020), ("ETXEUR", 2021)}
NOON = {"EURUSD": "DEXUSEU", "USDCHF": "DEXSZUS"}
CASH = {
    "JPXJPY": ("^N225", "Asia/Tokyo", "15:00"),
    "AUXAUD": ("^AXJO", "Australia/Sydney", "16:00"),
    "ETXEUR": ("^STOXX50E", "Europe/Berlin", "17:30"),
}


class Source:
    """The only door to prices. It gives the years it was opened for and no other."""

    def __init__(self, years, invented=False):
        self.years = set(years)
        self.invented = invented
        self.cache = {}

    def year(self, name, year):
        if year not in self.years:
            raise PermissionError(f"{name} {year}: this year is closed in this mode")
        if year > 2021:
            raise PermissionError("2022 and later are not loaded")
        if (name, year) not in self.cache:
            self.cache[name, year] = (
                self.make(name, year) if self.invented else self.read(name, year)
            )
        return self.cache[name, year]

    def read(self, name, year):
        empty = (np.empty(0, dtype=np.int64), np.empty(0))
        if (name, year) in NO_FILES:
            return empty
        folder = "ef_fx_minutes" if name in FX_SET else "mo_minutes_ground"
        path = STORE / "ext" / folder / "raw" / f"{name}_M1_{year}.zip"
        if not path.exists():
            return empty
        with zipfile.ZipFile(path) as z:
            member = [m for m in z.namelist() if m.lower().endswith(".csv")]
            assert len(member) == 1, path
            with z.open(member[0]) as fh:
                raw = pd.read_csv(fh, sep=";", header=None, usecols=[0, 4], names=["t", "c"])
        start = pd.DatetimeIndex(pd.to_datetime(raw["t"], format="%Y%m%d %H%M%S"))
        if year >= 2019:
            start = (start + pd.Timedelta(hours=5)).tz_localize(
                "Europe/London", ambiguous="NaT", nonexistent="NaT"
            )
        else:
            start = start.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
        keep = ~start.isna()
        end = minutes(start[keep]) + 1
        close = raw["c"].to_numpy(float)[keep]
        if name == "ETXEUR" and year == 2018:
            # from 17 December 2018 the file holds another index (data sheet)
            ok = end < minutes(pd.DatetimeIndex(["2018-12-15"]).tz_localize("UTC"))[0]
            end, close = end[ok], close[ok]
        order = np.argsort(end, kind="stable")
        return end[order], close[order]

    def make(self, name, year):
        """Invented bars for the rehearsal."""
        if (name, year) in NO_FILES:
            return np.empty(0, dtype=np.int64), np.empty(0)
        days = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:59", freq="1min", tz="UTC")
        end = minutes(days)
        end = end[(days.dayofweek < 5)]
        rng = np.random.default_rng([year, sum(map(ord, name))])
        close = 100 * np.exp(np.cumsum(rng.normal(0, 2e-4, len(end))))
        return end, close

    def bars(self, name, years):
        parts = [self.year(name, y) for y in sorted(years)]
        return np.concatenate([p[0] for p in parts]), np.concatenate([p[1] for p in parts])


def minutes(index):
    return (
        index.tz_convert("UTC")
        .tz_localize(None)
        .to_numpy()
        .astype("datetime64[m]")
        .astype(np.int64)
    )


def weekdays(years):
    return pd.DatetimeIndex(
        np.concatenate([pd.bdate_range(f"{y}-01-01", f"{y}-12-31").values for y in sorted(years)])
    )


def clock(hhmm):
    h, m = hhmm.split(":")
    return pd.Timedelta(hours=int(h), minutes=int(m))


def marks(days, hhmm, zone):
    local = (days + clock(hhmm)).tz_localize(
        zone, ambiguous=np.zeros(len(days), bool), nonexistent="shift_forward"
    )
    return minutes(local)


def price(bars, at):
    end, close = bars
    out = np.full(len(at), np.nan)
    if len(end) == 0:
        return out
    i = np.searchsorted(end, at, side="right") - 1
    ok = (i >= 0) & (at - end[np.clip(i, 0, None)] <= 10)
    out[ok] = close[i[ok]]
    return out


def leg_days(bars, days, leg, t_in, length, brent):
    """One leg: signed move before cost (nan = no trade) and whether both prices exist."""
    at_in = marks(days, t_in, leg["zone"])
    p_in, p_out = price(bars, at_in), price(bars, at_in + length)
    move = 1e4 * (np.log(p_out) - np.log(p_in))
    have = ~np.isnan(move)
    if leg["side"] != 0:
        return leg["side"] * move, have
    before = days - pd.tseries.offsets.BDay(1)
    first = price(bars, marks(before, brent["from_close"], leg["zone"]))
    lead = clock(LEGS["BCOUSD"]["in"]) - clock(brent["seen"])
    seen = price(bars, at_in - int(lead.total_seconds() // 60))
    sig = np.log(seen) - np.log(first)
    size = pd.Series(np.abs(sig))
    known = size.dropna()
    middle = known.expanding().median().shift(1)
    middle.iloc[: brent["middle_after_days"]] = np.nan
    large = (size > middle.reindex(size.index)).to_numpy()
    side = np.where(large, np.sign(sig), 0.0)
    gross = np.where(side != 0, side * move, np.nan)
    return gross, have


def real_legs(src, years):
    days = weekdays(years)
    gross, have = {}, {}
    for name, leg in LEGS.items():
        length = int((clock(leg["out"]) - clock(leg["in"])).total_seconds() // 60)
        g, h = leg_days(src.bars(name, years), days, leg, leg["in"], length, CFG["brent"])
        gross[name], have[name] = g, h
    return days, pd.DataFrame(gross, index=days), pd.DataFrame(have, index=days)


def account(gross, costs):
    """Daily result of the account as a fraction; costs is a dict of round trips in bp."""
    total = pd.Series(0.0, index=gross.index)
    for name, leg in LEGS.items():
        total += (leg["part"] * (gross[name] - costs[name]) / 1e4).fillna(0.0)
    return total


def bills(days, invented):
    if invented:
        return 0.005
    f = pd.read_parquet(STORE / "ext/fx_rates/clean/fred.parquet")
    s = f[f["series"] == "DTB3"]["value"].astype(float).dropna().sort_index()
    return float(s.reindex(s.index.union(days)).ffill().reindex(days).mean()) / 100


def largest_loss(daily):
    path = np.concatenate([[0.0], np.cumsum(daily.to_numpy())])
    return float(np.max(np.maximum.accumulate(path) - path))


def stats(daily, nyears, bill):
    ann = float(daily.sum()) / nyears
    swing = float(daily.std(ddof=1)) * np.sqrt(len(daily) / nyears)
    return ann, swing, (ann - bill) / swing, largest_loss(daily)


def checks(src, years, invented):
    """Section 5. Returns the lines and whether all were met."""
    lines, good = [], True
    days = weekdays(years)
    fred = cash = None
    if not invented:
        fred = pd.read_parquet(STORE / "ext/fx_rates/clean/fred.parquet")
        cash = pd.read_parquet(STORE / "ext/index_daily/clean/daily.parquet")
    lim = CFG["checks"]
    for y in years:
        yd = weekdays([y])
        for name, code in NOON.items():
            bars = src.bars(name, [y])
            if invented:
                ref = pd.Series(
                    price(bars, marks(yd, "12:00", "America/New_York")), index=yd
                ).dropna()
            else:
                ref = fred[fred["series"] == code]["value"].astype(float).dropna()
                ref = ref[ref.index.year == y]
            gap = {}
            for hhmm in ("11:00", "12:00", "13:00"):
                p = price(bars, marks(pd.DatetimeIndex(ref.index), hhmm, "America/New_York"))
                gap[hhmm] = float(np.nanmedian(np.abs(1e4 * np.log(p / ref.to_numpy()))))
            ok = gap["12:00"] <= lim["fed_gap"] and gap["12:00"] < min(gap["11:00"], gap["13:00"])
            good &= ok
            lines.append(
                f"noon rate {name} {y}: gap {gap['12:00']:.2f} bp "
                f"(11:00 {gap['11:00']:.1f}, 13:00 {gap['13:00']:.1f}) "
                f"{'met' if ok else 'MISSED'}"
            )
        for name, (symbol, zone, hhmm) in CASH.items():
            if (name, y) in NO_FILES:
                continue
            bars = src.bars(name, [y])
            mine = pd.Series(price(bars, marks(yd, hhmm, zone)), index=yd)
            if invented:
                other = mine.dropna()
            else:
                other = cash[cash["symbol"] == symbol]["close"].astype(float).dropna()
                other = other[other.index.year == y]
            both = pd.concat([mine, other], axis=1, keys=["a", "b"]).dropna()
            ret = np.log(both).diff().dropna()
            corr = float(ret["a"].corr(ret["b"]))
            apart = float(np.abs(both["a"] / both["b"] - 1).max())
            ok = corr >= lim["index_correlation"] and apart <= 0.08
            good &= ok
            lines.append(
                f"cash index {name} {y}: correlation {corr:.3f}, "
                f"widest gap {apart:.2%}, days {len(both)} "
                f"{'met' if ok else 'MISSED'}"
            )
    _, _, have = real_legs(src, years)
    for name in LEGS:
        for y in years:
            if (name, y) in NO_FILES:
                continue
            share = 1 - float(have.loc[have.index.year == y, name].mean())
            ok = share <= lim["missing"]
            good &= ok
            lines.append(f"missing {name} {y}: {share:.1%} {'met' if ok else 'MISSED'}")
    assert len(days) == len(have)
    return lines, good


def slots(name):
    first, last = CFG["chance_hours"][name]
    step = CFG["chance"]["step_minutes"]
    a, b = (int(clock(x).total_seconds() // 60) for x in (first, last))
    return [f"{m // 60:02d}:{m % 60:02d}" for m in range(a, b + 1, step)]


def held_in_the_break(days, leg, t_in, length):
    """True where the position would be held at any time between 16:45 and 19:00 New York."""
    at = pd.to_datetime(marks(days, t_in, leg["zone"]) * 60, unit="s", utc=True).tz_convert(
        "America/New_York"
    )
    start = (at.hour * 60 + at.minute).to_numpy()
    lo, hi = 16 * 60 + 45, 19 * 60
    stop = start + length
    return ((start < hi) & (stop > lo)) | (stop > lo + 24 * 60)


def made_up(src, years, real):
    """Share of made-up timetables that did worse than the real one."""
    days = weekdays(years)
    nyears = len(years)
    rng = np.random.default_rng(CFG["chance"]["seed"])
    draws = CFG["chance"]["draws"]
    total = np.zeros(draws)
    means = {}
    for name, leg in LEGS.items():
        bars = src.bars(name, years)
        length = int((clock(leg["out"]) - clock(leg["in"])).total_seconds() // 60)
        values = []
        for t_in in slots(name):
            gross, _ = leg_days(bars, days, leg, t_in, length, CFG["brent"])
            gross = np.where(held_in_the_break(days, leg, t_in, length), np.nan, gross)
            values.append(np.nansum(leg["part"] * (gross - leg["cost"]) / 1e4) / nyears)
        values = np.array(values)
        means[name] = (len(values), float(values.mean()))
        total += values[rng.integers(0, len(values), draws)]
    return float(np.mean(total < real)), total, means


def one_leg(gross, name, cost):
    g = gross[name].dropna()
    n = len(g)
    if n < 2:
        return f"{name}: {n} trades"
    err = g.std(ddof=1) / np.sqrt(n)
    return (
        f"{name:7s} trades {n:5d}  before cost {g.mean():6.2f} bp  "
        f"error {err:5.2f}  t {g.mean() / err:5.2f}  "
        f"cost {cost:.1f}  after {g.mean() - cost:6.2f}"
    )


def main_figures(src, years, invented):
    n = len(years)
    days, gross, _ = real_legs(src, years)
    bill = bills(days, invented)
    cost = {k: v["cost"] for k, v in LEGS.items()}
    dear = {k: v["dear"] for k, v in LEGS.items()}
    twice = {k: 2 * v["cost"] for k, v in LEGS.items()}
    mid = account(gross, cost)
    ann, swing, ratio, loss = stats(mid, n, bill)
    ann_dear = stats(account(gross, dear), n, bill)[0]
    ann_twice, _, ratio_twice, _ = stats(account(gross, twice), n, bill)
    share, total, means = made_up(src, years, ann)
    trades = int(gross.notna().sum().sum())
    lim = CFG["lines"]
    a = ann - bill >= lim["above_bills"] / 100
    b = ratio >= lim["ratio"]
    c = ann_dear > 0
    d = share >= lim["better_than_chance"]
    word = "AGAINST" if ann <= 0 else ("CONFIRMED" if a and b and c and d else "NOT SHOWN")
    print(
        f"years {years}; weekdays {len(days)}; "
        f"trades {trades} ({trades / n:.0f} a year); bills {bill:.3%}"
    )
    print(f"WORD: {word}")
    print(
        f"a  above bills a year      {ann - bill:8.2%}  "
        f"(needs {lim['above_bills']:.1f}%)  {'met' if a else 'MISSED'}"
    )
    print(
        f"b  ratio above bills       {ratio:8.3f}  "
        f"(needs {lim['ratio']})  {'met' if b else 'MISSED'}"
    )
    print(f"c  a year at dearer cost   {ann_dear:8.2%}  (needs > 0)  {'met' if c else 'MISSED'}")
    print(
        f"d  better than made-up     {share:8.2%}  "
        f"(needs {lim['better_than_chance']:.0%})  {'met' if d else 'MISSED'}"
    )
    print(f"a year after middle cost {ann:.3%}; swing {swing:.3%}; largest loss {loss:.3%}")
    t = mid.mean() / (mid.std(ddof=1) / np.sqrt(len(mid)))
    print(f"t of the whole after cost {t:.2f}; ppy-252 reading: a year {mid.mean() * 252:.3%}")
    q = np.quantile(total, [0.5, 0.95])
    print(f"made-up timetables: middle {q[0]:.2%}, 95th {q[1]:.2%}; starts and mean by leg:")
    print("   " + "; ".join(f"{k} {v[0]} {v[1]:.2%}" for k, v in means.items()))
    print(f"a year at double cost {ann_twice:.3%} (ratio above bills {ratio_twice:.3f})")
    best = mid.sort_values(ascending=False).head(10)
    rest = mid.drop(best.index)
    print(
        f"without the ten best days {rest.sum() / n:.3%} a year; "
        f"best day {best.index[0].date()} {best.iloc[0]:.3%}"
    )
    more = sum(LEGS[k]["part"] * gross[k].notna().sum() for k in LEGS) / n / 1e4
    print(f"one bp more a round trip takes {more:.3%} a year")
    print("legs (bp):")
    for name in LEGS:
        share_of = (LEGS[name]["part"] * (gross[name] - cost[name]) / 1e4).sum() / n
        print("  " + one_leg(gross, name, cost[name]) + f"  adds {share_of:6.2%} a year")
    print("by year (account, after middle cost):")
    for y in years:
        pick = mid.index.year == y
        parts = []
        for name in LEGS:
            g = gross.loc[pick, name].dropna()
            parts.append(f"{name} {g.mean():.2f}/{len(g)}" if len(g) else f"{name} -/0")
        print(
            f"  {y}  {mid[pick].sum():7.2%}  loss {largest_loss(mid[pick]):6.2%} | "
            + "; ".join(parts)
        )
    return mid


def beside(src_years, invented):
    """Shown without weight."""
    src = Source(src_years, invented)
    days = weekdays(EARLIER)
    print(f"currency leg in the earlier closed years {EARLIER}:")
    total = pd.Series(0.0, index=days)
    for name in ("EURUSD", "USDCHF"):
        leg = LEGS[name]
        length = int((clock(leg["out"]) - clock(leg["in"])).total_seconds() // 60)
        g, _ = leg_days(src.bars(name, EARLIER), days, leg, leg["in"], length, CFG["brent"])
        g = pd.DataFrame({name: g}, index=days)
        print("  " + one_leg(g, name, leg["cost"]))
        print(
            "     by year bp/trades: "
            + "; ".join(
                f"{y} {g.loc[days.year == y, name].mean():.2f}/"
                f"{int(g.loc[days.year == y, name].count())}"
                for y in EARLIER
            )
        )
        total += (leg["part"] * (g[name] - leg["cost"]) / 1e4).fillna(0.0)
    print(
        f"  the two together add {total.sum() / len(EARLIER):.2%} a year "
        "to the account after middle cost"
    )
    years = sorted(set(EARLIER) | set(CLOSED))
    days = weekdays(years)
    print(
        "withheld currencies, move of the currency against the dollar "
        "11:00 to 14:15 Frankfurt, bp, no cost:"
    )
    for name in WITHHELD:
        bars = src.bars(name, years)
        g, _ = leg_days(
            bars, days, {"zone": "Europe/Berlin", "side": 1}, "11:00", 195, CFG["brent"]
        )
        s = pd.Series(g if name.endswith("USD") else -g, index=days).dropna()
        for label, part in (
            ("all", s),
            ("earlier", s[s.index.year.isin(EARLIER)]),
            ("tested", s[s.index.year.isin(CLOSED)]),
        ):
            if len(part) > 1:
                err = part.std(ddof=1) / np.sqrt(len(part))
                print(
                    f"  {name} {label:7s} days {len(part):5d}  "
                    f"move {part.mean():6.2f}  error {err:5.2f}  "
                    f"t {part.mean() / err:5.2f}  "
                    f"years {part.index.year.min()}-{part.index.year.max()}"
                )


def run(years, invented, stop_on_miss, with_beside, beside_years=None):
    src = Source(years, invented)
    lines, good = checks(src, years, invented)
    print("checks of section 5:")
    print("\n".join("  " + x for x in lines))
    print(f"all checks met: {good}", flush=True)
    if not good and stop_on_miss:
        print("A check is missed. No return is computed.")
        return None
    mid = main_figures(src, years, invented)
    sys.stdout.flush()
    if with_beside:
        beside(beside_years, invented)
    return mid


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["learn", "rehearse", "read"])
    ap.add_argument("--years-closed-by-order", action="store_true")
    ap.add_argument("--save", help="folder for the daily results (outside the repository)")
    args = ap.parse_args()
    every = sorted(set(EARLIER) | set(CLOSED))
    if args.mode == "learn":
        mid = run(LEARN, False, False, False)
    elif args.mode == "rehearse":
        mid = run(CLOSED, True, False, True, every)
    else:
        if not args.years_closed_by_order:
            sys.exit("the closed years need --years-closed-by-order")
        mid = run(CLOSED, False, True, True, every)
    if args.save and mid is not None:
        out = Path(args.save).resolve()
        assert ROOT not in out.parents
        mid.to_frame("ret").to_csv(out / f"daily_{args.mode}.csv")


if __name__ == "__main__":
    main()
