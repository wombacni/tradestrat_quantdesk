# ruff: noqa: E501
"""events_flow-r06, looks C and D: Bitcoin's perpetual on Fridays after the option expiry of 08:00 UTC, in at 08:05, out at 09:30.

    QUANTDESK_STORE=... python r06_friday.py                 2021 to 2023 -> notes/events_flow-r06_friday.txt
    QUANTDESK_STORE=... python r06_friday.py --year2024 C    refuses until the round's page names look C as passed

Look C buys, look D trades against the sign of the move from 07:00 to 08:00. Both are compared with the same rule on Mondays
to Thursdays. Settings: config/research/ef_expiry_friday.yaml. Tests on made-up bars: r06_friday_test.py.
"""
import argparse
import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/ef_expiry_friday.yaml").read_text())
DEPT = ROOT / "docs/research/center/departments/events_flow"
PAGE = DEPT / "rounds/events_flow-r06.md"
OUT = DEPT / "notes/events_flow-r06_friday.txt"
OUT24 = DEPT / "notes/events_flow-r06_friday_2024.txt"
YEARS = (2021, 2022, 2023)
FRIDAY, OTHERS = [4], [0, 1, 2, 3]
NEEDS = {"C": ["entry", "exit"], "D": ["before", "expiry", "entry", "exit"]}


# ---------- reading

def passed(page_text, look):
    """True only if a line that begins with "VERDICT 2021 to 2023" has a part of its own that reads "look <look> passed"."""
    for line in page_text.splitlines():
        line = line.strip().lstrip("*").strip()
        if line.startswith("VERDICT 2021 to 2023") and "neither" not in line.lower():
            parts = re.split(r"[:,;.*]", line)
            if any(re.fullmatch(rf"(and )?look {look} passed", x.strip()) for x in parts):
                return True
    return False


def months(year, look=None, page=PAGE):
    """File months of one year. 2024 only for a look the page names as passed, no other year at all."""
    if year in YEARS or (year == 2024 and look in NEEDS and passed(Path(page).read_text(), look)):
        return [f"{year}-{m:02d}" for m in range(1, 13)]
    raise PermissionError(f"{year} is closed (look {look}): no verdict on the page that names the look as passed")


def parse(raw):
    """One monthly file -> stamp, open, volume; older files have no header row."""
    t = pd.read_csv(io.BytesIO(raw), header=0 if raw[:4] == b"open" else None, usecols=[0, 1, 5])
    t.columns = ["t", "open", "volume"]
    t["t"] = pd.to_datetime(t["t"], unit="ms")
    return t


def read(coin, years, look=None):
    d = Path(os.environ["QUANTDESK_STORE"]) / f"ext/crypto_archive/raw/data/futures/um/monthly/klines/{coin}/5m"
    out = []
    for m in [m for y in years for m in months(y, look)]:
        with zipfile.ZipFile(d / f"{coin}-5m-{m}.zip") as z:
            t = parse(z.read(z.namelist()[0]))
        if not (t["t"].dt.strftime("%Y-%m") == m).all():
            raise ValueError(f"{coin} {m}: bars of another month")
        out.append(t)
    return pd.concat(out, ignore_index=True)


# ---------- pure functions

def traded(bars):
    """The first of two bars with one stamp, in order of time, then only bars with a trade."""
    b = bars.drop_duplicates("t", keep="first").sort_values("t")
    return b[b["volume"] > 0]


def price_at(b, days, clock, wait=CFG["wait_minutes"]):
    """Open of the first bar with a trade from `clock` on; none if it starts more than `wait` minutes later. Returns price and delay in minutes."""
    want = pd.DatetimeIndex(days) + pd.Timedelta(clock + ":00")
    t, o = pd.DatetimeIndex(b["t"]), b["open"].to_numpy(float)
    i = t.searchsorted(want)
    ok = i < len(t)
    j = np.where(ok, i, 0)
    late = np.where(ok, (t[j] - want) / pd.Timedelta("1min"), np.inf)
    ok = late <= wait
    return pd.Series(np.where(ok, o[j], np.nan), days), pd.Series(np.where(ok, late, np.nan), days)


def day_table(bars, days):
    """One row a UTC day: the four prices, `move` 07:00 to 08:00, `C` and `D` in basis points (missing: day left out)."""
    b = traded(bars)
    p, late = {}, {}
    for name, clock in CFG["clocks"].items():
        p[name], late[name] = price_at(b, days, clock)
    t = pd.DataFrame(p, index=days)
    t["weekday"] = pd.DatetimeIndex(days).day_of_week
    t["late"] = pd.DataFrame(late, index=days).max(axis=1)
    t["move"] = 1e4 * (t["expiry"] / t["before"] - 1)
    t["C"] = 1e4 * (t["exit"] / t["entry"] - 1)
    sign = np.sign(t["expiry"] - t["before"])
    t["D"] = (-sign * t["C"]).where(sign != 0)
    return t


def pick(t, col, weekdays):
    return t.loc[t["weekday"].isin(weekdays), col].dropna()


def compare(a, b):
    """Means and swings of two groups, the difference, its error (variances with n - 1) and the ratio."""
    err = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    diff = a.mean() - b.mean()
    return {"n": len(a), "n_other": len(b), "mean": a.mean(), "sd": a.std(ddof=1), "mean_other": b.mean(), "sd_other": b.std(ddof=1), "diff": diff, "err": err, "ratio": diff / err}


def conditions(r):
    """The two conditions on 2021 to 2023, unrounded, reached at the figure itself."""
    return bool(r["mean"] >= CFG["bar"]["mean_bp"]), bool(r["ratio"] >= CFG["bar"]["errors"])


def money(ret, cost, years):
    """Per cent of a fixed stake: gain a year after cost, and the deepest fall of the running sum from its height (start counts as height)."""
    s = np.concatenate([[0.0], np.cumsum(ret.to_numpy() - cost)]) / 100
    return s[-1] / years, float((np.maximum.accumulate(s) - s).max())


def last_of_month(days):
    days = pd.DatetimeIndex(days)
    return (days + pd.Timedelta("7D")).month != days.month


# ---------- report

def text(r):
    return (f"{r['n']} days, mean {r['mean']:.2f}, swing {r['sd']:.2f} | others {r['n_other']} days, mean {r['mean_other']:.2f}, swing {r['sd_other']:.2f}"
            f" | difference {r['diff']:.2f}, error {r['err']:.2f}, ratio {r['ratio']:.2f}")


def report(tables, say):
    t = tables["main"]
    say("events_flow-r06, looks C and D. BTCUSDT perpetual, Binance, 5-minute bars, 1 January 2021 to 31 December 2023. Basis points before costs unless said.")
    for look, what in (("C", "buy every Friday 08:05, sell 09:30"), ("D", "every Friday against the sign of the move 07:00 to 08:00, same times")):
        f, o = pick(t, look, FRIDAY), pick(t, look, OTHERS)
        r = compare(f, o)
        a, b = conditions(r)
        say(f"\nLOOK {look}, decides: {what}")
        say("Fridays: " + text(r).replace("others", "Mondays to Thursdays"))
        for name, wd in (("Fridays", FRIDAY), ("Mondays to Thursdays", OTHERS)):
            x = t[t["weekday"].isin(wd)]
            gone = x[NEEDS[look]].isna().any(axis=1)
            flat = (~gone & x["D"].isna()).sum() if look == "D" else 0
            say(f"  {name}: {len(x)} in the calendar, {gone.sum()} left out without a price within 30 minutes, {flat} without a move")
        say(f"  condition 1, mean at least {CFG['bar']['mean_bp']:g} bp: {'met' if a else 'NOT met'} ({r['mean']:.4f})")
        say(f"  condition 2, at least {CFG['bar']['errors']:g} errors above the other days: {'met' if b else 'NOT met'} ({r['ratio']:.4f})")
        say(f"  both met: {'yes' if a and b else 'no'}")

    say("\nSHOWN, DECIDES NOTHING")
    say("Move 07:00 to 08:00. Fridays: " + text(compare(pick(t, "move", FRIDAY), pick(t, "move", OTHERS))))
    for look in "CD":
        f, o = pick(t, look, FRIDAY), pick(t, look, OTHERS)
        say(f"\nLook {look}")
        last = last_of_month(f.index)
        say("  last Friday of the month: " + text(compare(f[last], f[~last])).replace("others", "other Fridays"))
        for y in YEARS:
            say(f"  {y}: " + text(compare(f[f.index.year == y], o[o.index.year == y])))
        for name, wd in (("Saturdays", [5]), ("Sundays", [6])):
            x = pick(t, look, wd)
            say(f"  {name}: {len(x)} days, mean {x.mean():.2f}, swing {x.std(ddof=1):.2f}")
        best = f.nlargest(CFG["best_out"])
        rest = f.drop(best.index)
        say(f"  best three Fridays taken out ({', '.join(f'{d:%Y-%m-%d}' for d in sorted(best.index))}): {len(rest)} days, mean {rest.mean():.2f}")
        say("  Ether, same rule: " + text(compare(pick(tables["shown"], look, FRIDAY), pick(tables["shown"], look, OTHERS))))
        for c in CFG["cost_bp"]:
            m, dd = money(f, c, len(YEARS))
            say(f"  money at {c} bp: {f.mean() - c:.2f} bp a trade, {m:.2f}% of the stake a year, largest loss {dd:.2f}% of the stake")

    say("\nDATA")
    for name, coin in CFG["coins"].items():
        x = tables[name]
        moved = x["late"] > 0
        say(f"  {coin}: {tables[name].attrs['note']}; days that took a later bar at one of the four times: {int(moved.sum())}" + (f" ({', '.join(f'{d:%Y-%m-%d}' for d in x.index[moved][:20])})" if moved.any() else ""))
        gone = x[list(CFG["clocks"])].isna().any(axis=1)
        say(f"    days without one of the four prices: {int(gone.sum())}" + (f" ({', '.join(f'{d:%Y-%m-%d}' for d in x.index[gone])})" if gone.any() else ""))


def build(coin, years, look=None):
    raw = read(coin, years, look)
    days = pd.date_range(f"{years[0]}-01-01", f"{years[-1]}-12-31", freq="D")
    t = day_table(raw, days)
    n = raw["t"].nunique()
    t.attrs["note"] = f"{len(raw)} bars, {len(raw) - n} double stamps, {len(days) * 288 - n} missing, {int((raw['volume'] <= 0).sum())} without a trade"
    return t


def run2024(look, say):
    t = build(CFG["coins"]["main"], (2024,), look)
    x = pick(t, look, FRIDAY)
    ok = x.mean() > CFG["bar_2024"]["above_bp"] and x.mean() >= CFG["bar_2024"]["mean_bp"]
    say(f"Look {look}, Fridays of 2024: {len(x)} days, mean {x.mean():.4f} bp, swing {x.std(ddof=1):.2f}; above zero and at least {CFG['bar_2024']['mean_bp']:g} bp: {'met' if ok else 'NOT met'}")


def main(argv=None):
    a = argparse.ArgumentParser()
    a.add_argument("--year2024", choices=sorted(NEEDS))
    a = a.parse_args(argv)
    lines = []

    def say(x=""):
        print(x)
        lines.append(str(x))

    if a.year2024:
        try:
            months(2024, a.year2024)
        except PermissionError as e:
            sys.exit(f"refused: {e}")
        run2024(a.year2024, say)
        OUT24.write_text("\n".join(lines) + "\n")
        return
    report({k: build(c, YEARS) for k, c in CFG["coins"].items()}, say)
    OUT.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
