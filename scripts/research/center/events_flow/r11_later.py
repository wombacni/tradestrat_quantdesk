"""ef_gotobi_fix_later: the unchanged rule of events_flow-r11 on 2015 to 2021.

    python r11_later.py checks    the files of 2015 to 2021, no split by kind of day
    python r11_later.py chances   made-up moves on the real calendar, no price of a window
    python r11_later.py proof     2000 to 2014 again: must give the look
    python r11_later.py read      once; needs the frozen plan and the row of the read

Plan: docs/research/next-level/prereg/ef_gotobi_fix_later.md. Sizes in hundredths of a per cent.
"""

from __future__ import annotations

import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import FOLDER, bars, price_at
from r11_calendar import calendar
from r11_cases import reading
from r11_look import extra

ROOT = Path(__file__).resolve().parents[4]
ID = "ef_gotobi_fix_later"
SET_FILE = f"config/research/{ID}.yaml"
PLAN = f"docs/research/next-level/prereg/{ID}.md"
CODE = "scripts/research/center/events_flow"
FROZEN = [PLAN, SET_FILE] + [
    f"{CODE}/{x}.py"
    for x in ("r11_later", "r11_later_test", "r11_look", "r11_cases", "r11_bars", "r11_calendar")
]
SET = yaml.safe_load((ROOT / SET_FILE).read_text())
MENDABLE = [f"{CODE}/r11_later.py", f"{CODE}/r11_later_test.py"]
REPAIR = f"docs/research/next-level/results/{ID}/repair.yaml"
OUT = FOLDER.parents[1] / "nl_results" / "center" / "events_flow" / "r11_later"
WORDS = {
    "held": "HELD ON THE LATER YEARS (the sources had read 2015 to 2020, so not proven)",
    "small": "THE PATTERN LIVES ON, TOO SMALL TO EARN FROM (closed as a strategy)",
    "gone": "GONE OR NOT SHOWN (closed)",
}


class Refused(SystemExit):
    """No return of 2015 or later was computed."""


def prices() -> dict[str, str]:
    """Fingerprints of the files the figures hang on."""
    out = {}
    for year in range(2015, 2022):
        data = (FOLDER / "raw" / f"{SET['pair']}_M1_{year}.zip").read_bytes()
        out[str(year)] = hashlib.sha256(data).hexdigest()[:16]
    rates = (FOLDER.parent / "fx_rates" / "clean" / "fred.parquet").read_bytes()
    return out | {"rates": hashlib.sha256(rates).hexdigest()[:16]}


def same(commit: str, names: list[str]) -> None:
    """The files here are byte for byte those of the commit."""
    for name in names:
        kept = subprocess.run(
            ["git", "show", f"{commit}:{name}"], cwd=ROOT, capture_output=True, check=False
        )
        if kept.returncode or kept.stdout != (ROOT / name).read_bytes():
            raise Refused(f"{name} differs from commit {commit[:8]}")


def repair() -> dict | None:
    """The head's note on a fault that stopped the program before any figure was shown."""
    if not (ROOT / REPAIR).exists():
        return None
    same("HEAD", [REPAIR])
    note = yaml.safe_load((ROOT / REPAIR).read_text())
    if any(not str(note.get(k) or "").strip() for k in ("fault", "change", "commit")):
        raise Refused("repair.yaml must name fault, change and commit")
    return {k: str(note[k]) for k in ("fault", "change", "commit")}


def gate() -> str:
    """Frozen plan, equal files and prices, row of the read, no earlier start without a repair."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from nl.bench import prereg

    if os.environ.get("QUANTDESK_NL_ROOT"):
        raise Refused("QUANTDESK_NL_ROOT is set: the freeze must be that of this folder")
    if (OUT / "read.txt").exists():
        raise Refused("the read has been done")
    try:
        plan, row = prereg.require_frozen(ID)
    except prereg.PreregError as error:
        raise Refused(f"not frozen: {error}") from error
    note = repair()
    same(row["commit"], [x for x in FROZEN if not note or x not in MENDABLE])
    if note:
        same(note["commit"], MENDABLE)
    if prices() != SET["prices"]:
        raise Refused("the price files are not those of the plan")
    want = ":".join(SET["periods"]["read"])
    rows = [
        x
        for x in prereg.locked_reads(ID)
        if x["hash"] == plan.sha256 and x["period"] == want and x["kind"] == "locked"
    ]
    if not rows:
        raise Refused(f"no row of this read ({want}) in locked_reads.csv")
    by = note["commit"] if note else row["commit"]
    mark = OUT / "started.txt"
    if mark.exists() and by in mark.read_text():
        raise Refused("the read was started before: only a repair note of the head opens it again")
    OUT.mkdir(parents=True, exist_ok=True)
    with mark.open("a") as out:
        out.write(f"{pd.Timestamp.now('UTC').isoformat()} {by}\n")
    return f"plan {plan.sha256[:12]}, commit {by[:8]}, ordered {rows[-1]['timestamp']}, {note}"


# ------------------------------------------------------------------ the rule and its figures
def period(name: str) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Calendar, closes and lows of a period."""
    start, end = (pd.Timestamp(x) for x in SET["periods"][name])
    cal = calendar(start.year, end.year)
    cal = cal[(cal.index >= start) & (cal.index <= end)]
    closes, lows = (bars(SET["pair"], start.year, end.year, column=c) for c in ("c", "l"))
    return cal, closes, lows


def moves(cal: pd.DataFrame, closes: pd.Series) -> pd.Series:
    """Window A: bought 3:00, sold 9:55 Tokyo time, Tuesday to Friday; 10,000 x the logarithm."""
    days = cal.index[cal.index.day_of_week > 0]
    return pd.Series(reading(closes, days, "A"), index=days).dropna()


def inside(days: pd.DatetimeIndex, closes: pd.Series, lows: pd.Series) -> pd.Series:
    """Deepest point of each trade: lowest bid of the bars that begin from 3:00 and end by 9:55."""
    bought = price_at(closes, days + pd.Timedelta("3h"))
    out = []
    for day, price in zip(days, bought, strict=True):
        part = lows[day + pd.Timedelta("3h1min") : day + pd.Timedelta("9h55min")]
        out.append(1e4 * np.log(part.min() / price))
    return pd.Series(out, index=days)


def money(move: pd.Series, deepest: pd.Series, cost: float) -> dict:
    """Running sum of fixed, fully paid stakes, in per cent of the account; no compounding."""
    net = (move - cost) / 100
    path = net.cumsum()
    before = path - net
    top = np.maximum(before.cummax(), 0)
    low = before + (deepest - cost) / 100
    years = net.groupby(net.index.year).sum()
    full = years.drop(2000, errors="ignore")
    return {
        "a year": float(full.mean()),
        "largest loss, finished trades": float((np.maximum(path.cummax(), 0) - path).max()),
        "largest loss, inside the night": float((top - low).max()),
        "by year": {int(k): round(float(v), 2) for k, v in years.items()},
    }


def bills(years: list[int]) -> dict[int, float]:
    """Three-month Treasury bills, mean rate of each year (the Federal Reserve's DTB3)."""
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")
    rate = fred[fred.series == "DTB3"].value
    rate.index = pd.DatetimeIndex(rate.index)
    return {y: round(float(rate[rate.index.year == y].mean()), 2) for y in years}


def judge(move: pd.Series, pay: pd.Series) -> dict:
    """The three lines and the word."""
    whole = extra(move, pay)
    fresh = extra(move[~move.index.year.isin(SET["years_of_the_source"])], pay)
    a = whole["t"] >= SET["lines"]["errors"]
    b = whole["payment mean"] >= SET["lines"]["payment_mean"]
    c = fresh["extra"] > 0
    word = "held" if a and b and c else "small" if a and c else "gone"
    return {"all": whole, "without 2018 to 2020": fresh, "a": a, "b": b, "c": c, "word": word}


def series(cal: pd.DataFrame, paid: pd.Series) -> pd.DataFrame:
    """Every weekday: net of one and of two round trips, share of the day invested."""
    days = pd.bdate_range(cal.index[0], cal.index[-1])
    out = pd.DataFrame(0.0, index=days, columns=["net", "net_double", "exposure"])
    for column, cost in zip(("net", "net_double"), SET["costs"], strict=True):
        out.loc[paid.index, column] = (paid - cost) / 1e4
    out.loc[paid.index, "exposure"] = 1.0
    out["bills"] = out.index.year.map(bills(sorted(set(out.index.year)))).to_numpy() / 1e2 / 252
    return out


def ratio(x: pd.Series) -> float:
    return float(x.mean() / x.std() * 252**0.5)


def shown(x: dict) -> dict:
    return {k: round(v, 2) if isinstance(v, float) else v for k, v in x.items()}


def report(name: str) -> list[str]:
    head = []
    if name == "read":
        head = [gate()]
        state = checks()
        if state[-1] != "THE READ MAY GO ON":
            raise Refused("\n".join(state))
        head += [f"price files {prices()}", *state]
    cal, closes, lows = period(name)
    move = moves(cal, closes)
    pay = cal.pay
    got = judge(move, pay)
    out = head
    if name == "read":
        out.append(f"WORD: {WORDS[got['word']]}")
        if got["word"] == "small" and got["all"]["payment mean"] <= 0:
            out.append("The dollar did not rise on payment days; the other days fell.")
        out.append(f"lines: a {got['a']}, b {got['b']}, c {got['c']}")
    out.append(f"all days: {shown(got['all'])}")
    if name == "read":
        out.append(f"without 2018 to 2020 (line c): {shown(got['without 2018 to 2020'])}")
        cut = judge(
            move.drop([pd.Timestamp(x) for x in SET["shown_without"]], errors="ignore"), pay
        )
        lines = {k: cut[k] for k in "abc"}
        out.append(f"shown: without 24 June 2016 {shown(cut['all'])}, {lines}, {cut['word']}")
        out.append(
            f"shown: 24 June 2016 alone {move.get(pd.Timestamp('2016-06-24'), 'no reading')}"
        )
    years = {int(y): round(extra(m, pay)["extra"], 2) for y, m in move.groupby(move.index.year)}
    out.append(f"extra by year: {years}")
    deepest = inside(move.index, closes, lows)
    paid = pay.reindex(move.index)
    for who, pick in (("payment days", paid), ("every Tuesday to Friday", paid | True)):
        out.append(f"{who}: {int(pick.sum())} trades, mean {move[pick].mean():.2f}")
        for cost in SET["costs"]:
            x = money(move[pick], deepest[pick], cost)
            out.append(f"   after {cost}, per cent of a fully paid account: {shown(x)}")
    table = series(cal, move[paid])
    table.to_parquet(OUT / f"{name}.parquet")
    rate = bills(sorted(set(move.index.year)))
    out.append(f"three-month bills by year: {rate}")
    every = series(cal, move)
    for column in ("net", "net_double"):
        for who, x in (("payment days", table), ("every Tuesday to Friday", every)):
            idle, kept = ratio(x[column] - x.bills), ratio(x[column])
            out.append(f"{column}, {who}: Sharpe ratio above bills {idle:.2f}, idle money earning")
            out.append(f"   nothing; {kept:.2f} if it earns the bill rate all day")
        mine, yard = (x[column] - x.bills for x in (table, every))
        slope = mine.cov(yard) / yard.var()
        beyond = 252 * 100 * (mine.mean() - slope * yard.mean())
        out.append(f"{column}: gain beyond every Tuesday to Friday {beyond:.2f}% a year")
    return out


# ------------------------------------------------------------------ checks and chances
def noon_gaps(closes: pd.Series, first: int, last: int) -> pd.DataFrame:
    """Middle gap to the noon rate by year and season, at the right hour and one hour beside."""
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")
    rate = fred[fred.series == "DEXJPUS"].value
    rate.index = pd.DatetimeIndex(rate.index)
    rate = rate[(rate.index.year >= first) & (rate.index.year <= last)].dropna()
    noon = (rate.index + pd.Timedelta("12h")).tz_localize("America/New_York")
    tokyo = noon.tz_convert("Asia/Tokyo").tz_localize(None)
    berlin = (rate.index + pd.Timedelta("12h")).tz_localize("Europe/Berlin")
    apart = (noon.tz_convert("UTC") - berlin.tz_convert("UTC")) != pd.Timedelta("6h")
    summer = np.array([t.dst() != pd.Timedelta(0) for t in noon])
    season = np.where(apart, "between the changes", np.where(summer, "summer", "winter"))
    out = {}
    for shift in SET["checks"]["best_of_shifts"]:
        price = price_at(closes, tokyo + pd.Timedelta(hours=shift))
        gap = pd.Series(np.abs(1e4 * np.log(price / rate.to_numpy())), index=rate.index)
        out[shift] = gap.groupby([rate.index.year, season]).median()
    return pd.DataFrame(out).round(2)


def checks(first: int = 2015, last: int = 2021) -> list[str]:
    limit = SET["checks"]
    closes = bars(SET["pair"], first, last)
    days = calendar(first, last).index
    out = [f"bars {len(closes)}, from {closes.index[0]} to {closes.index[-1]} Tokyo time"]
    gaps = noon_gaps(closes, first, last)
    clock = bool((gaps.idxmin(axis=1) == 0).all() and (gaps[0] <= limit["noon_gap"]).all())
    out += ["middle gap to the noon rate; columns: hours beside the right one", gaps.to_string()]
    use = days[days.day_of_week > 0]
    none = np.isnan(reading(closes, use, "A"))
    share = pd.Series(none).groupby(use.year).agg(["sum", "size"])
    step = 1e4 * np.log(closes).diff()
    back = (step.abs() > limit["spike"]) & ((step + step.shift(-1)).abs() < 0.3 * step.abs())
    jump = closes.index[back]
    hour = jump.hour * 60 + jump.minute
    at = int(np.isin(hour, [180, 595]).sum())
    rows = {}
    for year in range(first, last + 1):
        mine = closes[closes.index.year == year]
        count = mine[(mine.index.hour == 9)].groupby(mine.index[mine.index.hour == 9].date).size()
        hole = []
        for day in use[use.year == year]:
            part = mine[day + pd.Timedelta("3h") : day + pd.Timedelta("9h55min")].index
            if len(part) > 1:
                hole.append(part.to_series().diff().max().total_seconds() / 60)
        rows[year] = {
            "days asked": int(share.loc[year, "size"]),
            "no reading": int(share.loc[year, "sum"]),
            "bars of 60, 9:00 to 9:59": round(float(count[count > 5].mean()), 1),
            "longest hole in the window, middle day": float(np.median(hole)),
            "worst day": float(np.max(hole)),
            "jumps that turn back": int((jump.year == year).sum()),
        }
    out.append(pd.DataFrame(rows).T.to_string())
    sums = {}
    for shift in (-60, -30, 0, 30, 60):
        t = [
            price_at(closes, days + pd.Timedelta(minutes=595 + shift + k), "2min")
            for k in (-5, 0, 5)
        ]
        x = pd.Series(1e4 * (np.log(t[1] / t[0]) - np.log(t[2] / t[1]))).dropna()
        x = x[(x >= x.quantile(0.01)) & (x <= x.quantile(0.99))]
        sums[shift] = (round(float(x.mean()), 2), round(float(x.std() / len(x) ** 0.5), 2))
    out.append(f"five minutes up to 9:55 less five after, all days (mean, error), by shift: {sums}")
    empty = bool((share["sum"] / share["size"] <= limit["without_reading"]).all())
    out.append(f"clock holds: {clock}; enough readings: {empty}; jumps at 2:59 or 9:54: {at}")
    out.append("THE READ MAY GO ON" if clock and empty and not at else "STOP: no read")
    return out


CASES = {
    "the size of 2000 to 2014": (7.05, 1.55),
    "half of it": (3.53, 0.78),
    "a third of it": (2.35, 0.52),
    "no effect, all days as other days were": (0.83, 0.83),
    "the source's 2.5 a trade, other days 0": (2.5, 0.0),
    "the source's 2.5 a trade, other days -4.4": (2.5, -4.4),
}


def swings() -> dict[int, float]:
    """Swing of window A by year: the noon rate's daily swing times its share to 2014."""
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")
    rate = fred[fred.series == "DEXJPUS"].value
    rate.index = pd.DatetimeIndex(rate.index)
    day = (1e4 * np.log(rate["2002":"2021"].dropna())).diff()
    day = day.groupby(day.index.year).std()
    old = moves(calendar(2003, 2014), bars(SET["pair"], 2003, 2014))
    share = (old.groupby(old.index.year).std() / day).median()
    return {y: float(day[y] * share) for y in range(2015, 2022)}


def chances(scale: float, swing: dict[int, float], vote: float | None = None) -> pd.DataFrame:
    """Chance in 100 of each line and word; ``vote`` sets the move of 24 June 2016."""
    cal = calendar(2015, 2021)
    cal = cal[cal.index.day_of_week > 0]
    rng = np.random.default_rng(SET["chances"]["seed"])
    draws = SET["chances"]["draws"]
    year, week = cal.index.year.to_numpy(), cal.index.day_of_week.to_numpy()
    pay = cal.pay.to_numpy()
    noise = rng.standard_t(4, (draws, len(cal))) / 2**0.5
    noise *= np.array([swing[y] for y in year]) * scale
    rows = {}
    for name, (on, other) in CASES.items():
        x = noise + np.where(pay, on, other)
        if vote is not None:
            x[:, cal.index == pd.Timestamp("2016-06-24")] = vote
        weight, gain, spread, source = [], [], [], []
        for y in np.unique(year):
            for w in np.unique(week):
                p, o = (x[:, (year == y) & (week == w) & k] for k in (pay, ~pay))
                weight.append(p.shape[1])
                gain.append(p.mean(1) - o.mean(1))
                spread.append(p.var(1, ddof=1) / p.shape[1] + o.var(1, ddof=1) / o.shape[1])
                source.append(y in SET["years_of_the_source"])
        weight, gain, spread = np.array(weight, float), np.array(gain), np.array(spread)
        part = weight / weight.sum()
        whole = part @ gain
        error = np.sqrt(part**2 @ spread)
        fresh = ~np.array(source)
        late = weight[fresh] @ gain[fresh] / weight[fresh].sum()
        a = whole / error >= SET["lines"]["errors"]
        b = x[:, pay].mean(1) >= SET["lines"]["payment_mean"]
        c = late > 0
        rows[name] = {
            "a": a.mean(),
            "b": b.mean(),
            "c": c.mean(),
            "held": (a & b & c).mean(),
            "lives on, too small": (a & c & ~b).mean(),
            "gone": (~(a & c)).mean(),
        }
    return (100 * pd.DataFrame(rows).T).round(0).astype(int)


def main() -> None:
    what = sys.argv[1]
    OUT.mkdir(parents=True, exist_ok=True)
    if what == "checks":
        lines = checks()
    elif what == "chances":
        swing = swings()
        lines = [f"swing of the window by year: { {k: round(v) for k, v in swing.items()} }"]
        for scale, vote in ((1.0, None), (1.25, None), (1.0, -250.0)):
            lines += [f"\nswing times {scale}, 24 June 2016 set to {vote}"]
            lines += [chances(scale, swing, vote).to_string()]
    elif what == "proof":
        lines = report("proof")
    elif what == "read":
        lines = report("read")
    else:
        raise SystemExit(__doc__)
    text = "\n".join(lines) + "\n"
    (OUT / f"{what}.txt").write_text(text)
    print(text + "sha256 " + hashlib.sha256(text.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
