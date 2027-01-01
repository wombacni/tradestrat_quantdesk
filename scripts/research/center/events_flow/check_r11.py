"""Second, independent computation of round events_flow-r11 (payment days, Tokyo fixing).

Reads the raw one-minute zips, the Ministry of Finance dates and nothing else. Years 2000-2014.
Clock of the files: New York local time with US daylight saving (found from the data, see the note).
"""

import io
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
YEARS = range(2000, 2015)
FIRST, LAST = pd.Timestamp("2000-06-01"), pd.Timestamp("2014-12-31")
PAIRS = ("USDJPY", "EURUSD", "GBPUSD")
# window: (start, minutes old allowed, end, minutes old allowed, weekdays)
WINDOWS = {
    "A": ("03:00", 5, "09:55", 5, (1, 2, 3, 4)),
    "B": ("07:30", 15, "09:55", 5, (0, 1, 2, 3, 4)),
    "C": ("09:55", 5, "12:00", 5, (0, 1, 2, 3, 4)),
}


def bars(pair: str) -> pd.Series:
    """Close by the start stamp of the bar, in the file's own clock."""
    parts = []
    for year in YEARS:
        with zipfile.ZipFile(EXT / "ef_fx_minutes" / "raw" / f"{pair}_M1_{year}.zip") as z:
            (name,) = [n for n in z.namelist() if n.endswith(".csv")]
            d = pd.read_csv(io.BytesIO(z.read(name)), sep=";", header=None, usecols=[0, 4])
        close = d[4]
        keep = (close >= 0.5 * close.median()) & (close <= 2 * close.median())
        stamp = pd.to_datetime(d[0][keep], format="%Y%m%d %H%M%S")
        parts.append(pd.Series(close[keep].to_numpy(), index=pd.DatetimeIndex(stamp)))
    out = pd.concat(parts)
    assert out.index.is_monotonic_increasing and out.index.is_unique
    return out


def working_days() -> pd.DatetimeIndex:
    d = pd.read_parquet(EXT / "jgb_mof" / "clean" / "curve.parquet", columns=["date"])
    days = pd.DatetimeIndex(sorted(d.date.unique()))
    return days[(days >= "2000-01-01") & (days <= LAST)]


def payment_days(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    open_days = set(days)
    out = set()
    for year in YEARS:
        for month in range(1, 13):
            for dom in (5, 10, 15, 20, 25, 30):
                if month == 2 and dom == 30:
                    continue
                day = pd.Timestamp(year, month, dom)
                while day not in open_days and day >= days[0]:
                    day -= pd.Timedelta(days=1)
                if day in open_days:
                    out.add(day)
    return pd.DatetimeIndex(sorted(out))


def file_moments(days: pd.DatetimeIndex, clock: str) -> np.ndarray:
    """A Tokyo time of day on each Tokyo day, written in the file's clock."""
    tokyo = (days + pd.Timedelta(clock + ":00")).tz_localize("Asia/Tokyo")
    return tokyo.tz_convert("America/New_York").tz_localize(None).to_numpy("datetime64[s]")


def price(series: pd.Series, moments: np.ndarray, age: int) -> np.ndarray:
    """Close of the last bar that ended at or before the moment, ended at most `age` min before."""
    ends = series.index.to_numpy("datetime64[s]") + np.timedelta64(60, "s")
    i = np.searchsorted(ends, moments, side="right") - 1
    ok = (i >= 0) & (moments - ends[i] <= np.timedelta64(age * 60, "s"))
    return np.where(ok, series.to_numpy()[i], np.nan)


def moves(series: pd.Series, days: pd.DatetimeIndex, window: str) -> pd.Series:
    start, age0, end, age1, _ = WINDOWS[window]
    p0 = price(series, file_moments(days, start), age0)
    p1 = price(series, file_moments(days, end), age1)
    return pd.Series(1e4 * np.log(p1 / p0), index=days)


def extra(move: pd.Series, pay: pd.DatetimeIndex) -> dict:
    move = move.dropna()
    d = pd.DataFrame(
        {"m": move, "p": move.index.isin(pay), "y": move.index.year, "w": move.index.day_of_week}
    )
    n, diff, var = [], [], []
    for _, g in d.groupby(["y", "w"]):
        a, b = g.m[g.p], g.m[~g.p]
        if len(a) < 2 or len(b) < 2:
            continue
        n.append(len(a))
        diff.append(a.mean() - b.mean())
        var.append(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    weight = np.array(n) / np.sum(n)
    value = float(np.sum(weight * np.array(diff)))
    error = float(np.sqrt(np.sum(weight**2 * np.array(var))))
    return {
        "extra": value,
        "error": error,
        "t": value / error,
        "pay_mean": float(d.m[d.p].mean()),
        "other_mean": float(d.m[~d.p].mean()),
        "groups": len(n),
        "pay_in_groups": int(np.sum(n)),
    }


def four_lines(move: pd.Series, pay: pd.DatetimeIndex) -> tuple[dict, dict]:
    full = extra(move, pay)
    early = extra(move[move.index.year <= 2007], pay)["extra"]
    late = extra(move[move.index.year >= 2008], pay)["extra"]
    full |= {"extra_2000_07": early, "extra_2008_14": late}
    lines = {
        "1": full["t"] >= 2.0,
        "2": full["extra"] >= 3.0,  # 3.0 hundredths of a per cent, not errors
        "3": full["pay_mean"] > 2.0,
        "4": early > 0 and late > 0,
    }
    return full, lines


def largest_fall(x: pd.Series) -> float:
    run = np.concatenate([[0.0], x.cumsum().to_numpy()])
    return float(np.max(np.maximum.accumulate(run) - run))


def show(title: str, values: dict) -> None:
    text = ", ".join(
        f"{k} {v:.4f}" if isinstance(v, float) else f"{k} {v}" for k, v in values.items()
    )
    print(f"{title}: {text}")


def by_hand(series: pd.Series, day: pd.Timestamp) -> None:
    print(f"by hand, Tokyo day {day.date()}")
    got = []
    for clock in ("03:00", "09:55"):
        moment = pd.Timestamp(file_moments(pd.DatetimeIndex([day]), clock)[0])
        around = series[moment - pd.Timedelta("4min") : moment + pd.Timedelta("2min")]
        print(f"  {clock} Tokyo = file stamp {moment}")
        for stamp, close in around.items():
            print(f"    bar {stamp}  close {close:.3f}")
        got.append(price(series, np.array([moment], dtype="datetime64[s]"), 5)[0])
    print(f"  move 10000*ln({got[1]:.3f}/{got[0]:.3f}) = {1e4 * np.log(got[1] / got[0]):.4f}")


def main() -> None:
    work = working_days()
    pay = payment_days(work)
    work = work[(work >= FIRST) & (work <= LAST)]
    pay = pay[(pay >= FIRST) & (pay <= LAST)]
    series = {p: bars(p) for p in PAIRS}
    print("working days", len(work), "payment days", len(pay))

    move = {}
    for w, spec in WINDOWS.items():
        days = work[work.day_of_week.isin(spec[4])]
        move[w] = moves(series["USDJPY"], days, w)
        is_pay = days.isin(pay)
        have = move[w].notna().to_numpy()
        print(
            f"{w}: payment with {int((is_pay & have).sum())} without {int((is_pay & ~have).sum())};"
            f" other with {int((~is_pay & have).sum())} without {int((~is_pay & ~have).sum())}"
        )

    a, lines = four_lines(move["A"], pay)
    show("A", a)
    show("lines 1-4", lines)
    without, lines_without = four_lines(move["A"].drop(pd.Timestamp("2011-03-18")), pay)
    show("A without 2011-03-18", without)
    show("lines 1-4 without", lines_without)
    lines["5"] = all(lines[k] and lines_without[k] for k in "1234")

    days = move["A"].index
    three = {p: moves(series[p], days, "A") for p in PAIRS}
    common = pd.DataFrame(three).dropna().index
    e = {p: extra(three[p].loc[common] * (1 if p == "USDJPY" else -1), pay) for p in PAIRS}
    for p in PAIRS:
        show(f"common days {p}{'' if p == 'USDJPY' else ' (sign turned)'}", e[p])
    other = (e["EURUSD"]["extra"] + e["GBPUSD"]["extra"]) / 2
    lines["6"] = e["USDJPY"]["extra"] > other
    print(f"line 6: {e['USDJPY']['extra']:.4f} vs {other:.4f}; common days {len(common)}")
    show("ALL LINES", lines)

    paid = move["A"][move["A"].index.isin(pay)].dropna() - 1.0
    year = paid.groupby(paid.index.year).sum() / 100
    for y, v in year.items():
        print(f"money {y}: {v:+.4f} % ({int((paid.index.year == y).sum())} days)")
    print(f"mean 2001-2014: {year.loc[2001:2014].mean():.4f} %")
    print(f"largest fall from June 2000: {largest_fall(paid) / 100:.4f} %")
    print(f"largest fall from 2001: {largest_fall(paid[paid.index.year >= 2001]) / 100:.4f} %")

    for w in ("B", "C"):
        show(w, extra(move[w], pay))
    by_hand(series["USDJPY"], pd.Timestamp("2012-05-02"))


if __name__ == "__main__":
    main()
