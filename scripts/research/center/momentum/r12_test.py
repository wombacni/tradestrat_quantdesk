"""mo_day_timetable: the one test of momentum-r12 on the years that were closed by lot.

    r12_test.py proof       the same program on the learning years (the workshop's figures again)
    r12_test.py invented    made-up prices: nothing there, bid flicker alone, the workshop's size
    r12_test.py read        the one read; needs the frozen plan, refuses a second time

Plan: docs/research/next-level/prereg/mo_day_timetable.md. One account, never lent, positions fully
paid, a fixed stake each. Sizes in hundredths of a per cent (bp) unless said.
"""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

sys.path.insert(0, str(Path(__file__).parent))
import r12_bars
from r12_bars import ROOT, STORE
from r12_lab import five_minutes

ID = "mo_day_timetable"
PLAN = ROOT / f"docs/research/next-level/prereg/{ID}.md"
FROZEN = ROOT / "docs/research/next-level/prereg/frozen.csv"
LOCKED = ROOT / "docs/research/next-level/locked_reads.csv"
CONFIG = ROOT / f"config/research/{ID}.yaml"
SET = yaml.safe_load(CONFIG.read_text())
LEGS = SET["legs"]
OUT = STORE / "mo_minutes_ground" / "test"
HERE = Path(__file__).resolve().parent
OWN = [HERE / f for f in ("r12_test.py", "r12_bars.py", "r12_lab.py", "r12_halves.py")]
OWN += [CONFIG, ROOT / "config/research/mo_minutes_ground.yaml"]


class Market:
    """Log prices on five-minute marks for a set of years, from any source."""

    def __init__(self, prices: dict[str, pd.Series], years: list[int]):
        self.prices, self.years = prices, years
        self.days = pd.DatetimeIndex(
            np.concatenate([pd.bdate_range(f"{y}-01-01", f"{y}-12-31").to_numpy() for y in years])
        )

    def at(self, name: str, clock: str, zone: str, back: np.ndarray | int = 0) -> np.ndarray:
        local = self.days - pd.to_timedelta(back, unit="D") + pd.Timedelta(clock + ":00")
        when = local.tz_localize(zone, ambiguous="NaT", nonexistent="NaT").tz_convert("UTC")
        # a price of a year that is not in the set is never looked for
        return self.prices[name].reindex(when.tz_localize(None)).to_numpy()

    def move(self, name: str, a: str, b: str, zone: str) -> np.ndarray:
        return 1e4 * (self.at(name, b, zone) - self.at(name, a, zone))


def so_far(m: Market, name: str, seen: str) -> np.ndarray:
    """Oil since the settlement of the working day before, as seen at ``seen`` New York time."""
    back = np.where(m.days.day_of_week == 0, 3, 1)
    zone = LEGS[name]["zone"]
    return 1e4 * (m.at(name, seen, zone) - m.at(name, SET["brent"]["from_close"], zone, back))


def large(x: np.ndarray) -> np.ndarray:
    """Larger than the middle size of all days before (of the same set of years)."""
    size = pd.Series(np.abs(x))
    middle = size.expanding(SET["brent"]["middle_after_days"]).median().shift(1)
    return (size > middle).to_numpy()


def minus(clock: str, minutes: int) -> str:
    return str(pd.Timedelta(clock + ":00") + pd.Timedelta(minutes=minutes))[7:12]


def leg(m: Market, name: str, start: str | None = None) -> np.ndarray:
    """Move of the position before cost; NaN on a day without a trade."""
    x = LEGS[name]
    length = int((pd.Timedelta(x["out"] + ":00") - pd.Timedelta(x["in"] + ":00")).seconds / 60)
    a = start or x["in"]
    b = minus(a, length)
    move = m.move(name, a, b, x["zone"])
    if int(b[:2]) < int(a[:2]):  # a made-up position over midnight
        nxt = Market(m.prices, m.years)
        nxt.days = m.days + pd.Timedelta(days=1)
        same = nxt.days.year == m.days.year
        move = np.where(same, 1e4 * (nxt.at(name, b, x["zone"]) - m.at(name, a, x["zone"])), np.nan)
    if x["side"]:
        return x["side"] * move
    before = so_far(m, name, minus(a, -5))
    return np.where(large(before), np.sign(before) * move, np.nan)


def table(m: Market) -> pd.DataFrame:
    return pd.DataFrame({n: leg(m, n) for n in LEGS if n in m.prices}, index=m.days)


def account(t: pd.DataFrame, cost: str = "cost", times: float = 1.0) -> pd.Series:
    """Per cent of the account a day, every working day of the years; a day without a trade is 0."""
    net = {n: (t[n] - times * LEGS[n][cost]) * LEGS[n]["part"] for n in t}
    return pd.DataFrame(net).sum(axis=1) / 100


def bills(days: pd.DatetimeIndex) -> pd.Series:
    f = pd.read_parquet(STORE / "fx_rates/clean/fred.parquet")
    r = f[f.series == "DTB3"].value.dropna()
    r.index = pd.DatetimeIndex(r.index)
    per_year = pd.Series(days.year, index=days).map(pd.Series(days.year).value_counts())
    return r.reindex(r.index.union(days)).ffill().shift(1).reindex(days) / per_year


def figures(x: pd.Series) -> dict[str, float]:
    """``x``: per cent a day. A year is a calendar year of working days."""
    years = len(set(x.index.year))
    a_year = len(x) / years
    curve = np.r_[0, x.cumsum()]
    over = x - bills(x.index)
    return {
        "a year": x.sum() / years,
        "above bills": over.sum() / years,
        "ratio above bills": over.mean() / over.std() * np.sqrt(a_year),
        "ratio": x.mean() / x.std() * np.sqrt(a_year),
        "swing": x.std() * np.sqrt(a_year),
        "largest loss": float((curve - np.maximum.accumulate(curve)).min()),
    }


def chance(m: Market, draws: int) -> np.ndarray:
    """Per cent a year after cost of made-up timetables: same markets, lengths, parts and cost,
    sides of the rule, hours drawn by lot (euro and franc share theirs, as they do in the rule)."""
    rng = np.random.default_rng(SET["chance"]["seed"])
    years, total = len(m.years), np.zeros(draws)
    groups = [["JPXJPY"], ["AUXAUD"], ["ETXEUR"], ["EURUSD", "USDCHF"], ["BCOUSD"]]
    for names in groups:
        names = [n for n in names if n in m.prices]
        if not names:
            continue
        first, last = SET["chance_hours"][names[0]]
        starts, clock = [], first
        while clock <= last:
            starts.append(clock)
            clock = minus(clock, SET["chance"]["step_minutes"])
            if clock < first:
                break
        gross, paid = np.zeros(len(starts)), np.zeros(len(starts))
        for i, s in enumerate(starts):
            for n in names:
                x = leg(m, n, s)
                seen = np.isfinite(x)
                part = LEGS[n]["part"] / 100 / years
                gross[i] += np.nansum(x) * part
                paid[i] += seen.sum() * LEGS[n]["cost"] * part
        # hours at which a market hardly trades would be made-up timetables without trades
        keep = paid >= 0.5 * np.median(paid[paid > 0])
        pick = rng.choice(np.flatnonzero(keep), draws)
        total += gross[pick] - paid[pick]
    return total


def judge(m: Market, draws: int) -> dict:
    t = table(m)
    net, dear = account(t), account(t, "dear")
    made_up = chance(m, draws)
    f = figures(net)
    line = SET["lines"]
    beaten = float((made_up < f["a year"]).mean())
    holds = {
        "a above bills": f["above bills"] >= line["above_bills"],
        "b ratio": f["ratio above bills"] >= line["ratio"],
        "c dearer cost": figures(dear)["a year"] > 0,
        "d chance": beaten >= line["better_than_chance"],
    }
    word = "CONFIRMED" if all(holds.values()) else "AGAINST" if f["a year"] <= 0 else "NOT SHOWN"
    return {
        "word": word,
        "lines": holds,
        "middle cost": f,
        "dearer cost": figures(dear),
        "double cost": figures(account(t, times=2.0)),
        "before cost": figures(account(t, times=0.0)),
        "share of made-up timetables beaten": beaten,
        "made-up, middle and 95th": np.quantile(made_up, [0.5, 0.95]).round(2).tolist(),
        "table": t,
        "net": net,
    }


def words(r: dict) -> str:
    out = [f"WORD: {r['word']}   " + ", ".join(f"{k} {v}" for k, v in r["lines"].items())]
    for k in ("middle cost", "dearer cost", "double cost", "before cost"):
        out.append(f"{k:<12} " + ", ".join(f"{a} {b:.2f}" for a, b in r[k].items()))
    out.append(f"made-up timetables beaten: {r['share of made-up timetables beaten']:.3f}; "
               f"their middle and 95th: {r['made-up, middle and 95th']}")  # fmt: skip
    t, net = r["table"], r["net"]
    rows, years = {}, len(set(t.index.year))
    for n in t:
        x = t[n].dropna()
        part = LEGS[n]["part"]
        rows[n] = {
            "trades": len(x), "bp before cost": x.mean(), "t": x.mean() / x.std() * len(x) ** 0.5,
            "cost": LEGS[n]["cost"],
            "% a year after cost": (x - LEGS[n]["cost"]).sum() * part / 100 / years,
        }  # fmt: skip
    out.append(pd.DataFrame(rows).T.round(2).to_string())
    out.append(
        "by year: "
        + " ".join(f"{y} {v:+.1f}" for y, v in net.groupby(net.index.year).sum().items())
    )
    best = net.sort_values(ascending=False).index[:10]
    rest = net.drop(best)
    whole_t = net.mean() / net.std() * len(net) ** 0.5
    one = sum(t[n].notna().sum() * LEGS[n]["part"] for n in t) / 100 / years
    out.append(
        f"t of the whole after cost {whole_t:.1f}; without its ten best days "
        f"{rest.sum() / years:.1f}% a year; one bp more for each round trip costs {one:.1f}% a year"
    )
    return "\n".join(out)


def load(names: list[str], years: list[int], reader) -> dict[str, pd.Series]:
    """Five-minute marks from the files. ``reader`` is the locked door ``r12_bars.bars`` in the
    proof, which raises for a closed cell, and ``r12_bars._bars`` only in ``read``."""
    have = set(r12_bars.files())
    out = {}
    for n in names:
        parts = [five_minutes(reader(n, y)).c for y in years if (n, y) in have]
        parts = [p for p in parts if len(p)]
        if parts:
            out[n] = pd.concat(parts)
    return out


def learning() -> Market:
    return Market(load(list(LEGS), SET["proof_years"], r12_bars.bars), SET["proof_years"])


def checks(m: Market) -> list[str]:
    """Level against a second source, and missing days. Any line returned stops the read."""
    c, faults = SET["checks"], []
    fed = pd.read_parquet(STORE / "fx_rates/clean/fred.parquet")
    for n, code in (("EURUSD", "DEXUSEU"), ("USDCHF", "DEXSZUS")):
        ref = np.log(fed[fed.series == code].value).reindex(m.days).to_numpy()
        for y in m.years:
            k = m.days.year == y
            gap = {
                s: np.nanmedian(
                    np.abs(1e4 * (m.at(n, minus("12:00", s), "America/New_York") - ref))[k]
                )
                for s in (-60, 0, 60)
            }
            print(
                f"{n} {y}: gap to the noon rate {gap[0]:.1f}; "
                f"an hour off {gap[-60]:.1f}, {gap[60]:.1f}"
            )
            if gap[0] > c["fed_gap"] or gap[0] > min(gap[-60], gap[60]):
                faults.append(f"{n} {y} level or clock")
    cash = pd.read_parquet(STORE / "index_daily/clean/daily.parquet")
    for n, symbol in (("JPXJPY", "^N225"), ("AUXAUD", "^AXJO"), ("ETXEUR", "^STOXX50E")):
        ref = np.log(cash[cash.symbol == symbol].close)
        ref.index = pd.DatetimeIndex(ref.index).normalize()
        own = pd.Series(m.at(n, LEGS[n]["out"], LEGS[n]["zone"]), index=m.days)
        both = pd.concat([own, ref.reindex(m.days)], axis=1).dropna()
        for y, g in both.groupby(both.index.year):
            r = g.diff().dropna()
            rho, off = r.corr().iloc[0, 1], (r.iloc[:, 0] - r.iloc[:, 1]).abs().max()
            print(
                f"{n} {y}: day's change against the cash index, "
                f"correlation {rho:.3f}, furthest {off:.3f}"
            )
            if rho < c["index_correlation"] or off > 0.08:
                faults.append(f"{n} {y} another index or broken level")
    t = m.days
    for n in LEGS:
        seen = np.isfinite(
            m.at(n, LEGS[n]["in"], LEGS[n]["zone"]) + m.at(n, LEGS[n]["out"], LEGS[n]["zone"])
        )
        for y in m.years:
            share = 1 - seen[t.year == y].mean()
            if n == "ETXEUR" and y >= 2019:
                continue
            print(f"{n} {y}: working days without a price at entry or exit {100 * share:.1f}%")
            if share > c["missing"]:
                faults.append(f"{n} {y} days missing")
    return faults


def beside(groups: list[tuple[list[str], list[int]]], reader) -> str:
    """No weight in the word: the currency leg in other years and in withheld currencies."""
    out = []
    for names, years in groups:
        k = Market(load(names, years, reader), sorted(years))
        for n in k.prices:
            x = k.move(n, "11:00", "14:15", "Europe/Berlin") * (1 if n.startswith("USD") else -1)
            for label, pick in (
                ("to 2010", k.days.year <= 2010),
                ("from 2011", k.days.year > 2010),
            ):
                y = x[pick & np.isfinite(x)]
                if len(y) > 50:
                    t = y.mean() / y.std() * np.sqrt(len(y))
                    out.append(
                        f"{n} sold 11:00 to 14:15, {label}: {y.mean():.2f} bp "
                        f"(t {t:.1f}, {len(y)} days)"
                    )
    return "\n".join(out)


def frozen() -> str:
    """Stop unless the plan is the frozen one, the programs are those of the frozen commit, the read
    is entered in ``locked_reads.csv`` and was never made."""
    rows = [r for r in csv.DictReader(FROZEN.open()) if r["id"] == ID]
    if not rows:
        sys.exit("the plan is not frozen")
    row = rows[-1]
    if hashlib.sha256(PLAN.read_bytes()).hexdigest() != row["sha256"]:
        sys.exit("the plan is not the frozen one")
    changed = subprocess.run(
        ["git", "diff", "--name-only", row["commit"], "--", *map(str, OWN)],
        cwd=ROOT, capture_output=True, text=True, check=True,
    ).stdout  # fmt: skip
    if changed.strip():
        sys.exit(f"changed since the frozen commit {row['commit'][:8]}:\n{changed}")
    if not any(ID in line for line in LOCKED.read_text().splitlines()):
        sys.exit("the read is not entered in locked_reads.csv")
    if (OUT / "started.json").exists():
        sys.exit("read before; there is no second read")
    return row["commit"]


def whole(m: Market, reader, groups: list, folder: Path, stop: bool, plan: str) -> None:
    """Checks, word, then what stands beside it; every step is on disk before the next begins."""
    folder.mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).isoformat(timespec="seconds")
    faults = checks(m)
    (folder / "checks.json").write_text(json.dumps({"at": now, "plan": plan, "faults": faults}))
    if faults:
        print("checks missed:", "; ".join(faults))
        if stop:
            sys.exit("STOPPED before any return was computed")
    (folder / "started.json").write_text(json.dumps({"at": now, "plan": plan}))
    r = judge(m, SET["chance"]["draws"])
    text = words(r)
    (folder / "result.txt").write_text(text + "\n")
    r["table"].assign(net=r["net"], bills=bills(m.days)).to_parquet(folder / "days.parquet")
    print(text)
    more = "beside, without weight\n" + beside(groups, reader)
    (folder / "beside.txt").write_text(more + "\n")
    print("\n" + more)


def read() -> None:
    plan = frozen()
    years, early = SET["years"], SET["beside"]["currencies_earlier"]
    groups = [(["EURUSD", "USDCHF"], early), (SET["beside"]["withheld"], [*early, *years])]
    door = r12_bars._bars
    whole(Market(load(list(LEGS), years, door), years), door, groups, OUT, True, plan)


def proof() -> None:
    """The same path from the files to the word, on the learning years, through the locked door."""
    groups = [(["EURUSD", "USDCHF"], [2000, 2002, 2004, 2007, 2009])]
    whole(learning(), r12_bars.bars, groups, OUT.with_name("proof"), False, "proof")


def invented(kind: str, seed: int) -> Market:
    """Made-up prices on the real calendar: nothing there; the bid flickers; the workshop's size."""
    rng = np.random.default_rng(seed)
    swing = {"JPXJPY": 7, "AUXAUD": 5, "ETXEUR": 7, "EURUSD": 3, "USDCHF": 3, "BCOUSD": 11}
    size = {
        "JPXJPY": 3.6,
        "AUXAUD": 3.6,
        "ETXEUR": 3.3,
        "EURUSD": 2.1,
        "USDCHF": 1.6,
        "BCOUSD": 6.6,
    }
    years = SET["years"]
    prices = {}
    for n, x in LEGS.items():
        out = []
        for y in years if n != "ETXEUR" else [2012, 2015, 2017]:
            i = pd.date_range(f"{y}-01-01", f"{y}-12-31 23:55", freq="5min")
            step = rng.standard_t(4, len(i)) / 2**0.5 * swing[n]
            there = i.tz_localize("UTC").tz_convert(x["zone"])
            hm = np.asarray(there.strftime("%H:%M"))
            inside = (hm > x["in"]) & (hm <= x["out"])
            if kind == "size" and x["side"]:
                step += x["side"] * inside * size[n] / (inside.sum() / len(i) * 288)
            c = pd.Series(np.cumsum(step), index=i)
            if kind == "size" and not x["side"]:
                day = pd.Series(np.asarray(there.date), index=i)
                seen = c[hm == "13:55"]
                move = np.sign(
                    seen
                    - c[hm == "14:30"].reindex(seen.index - pd.Timedelta("23h25min")).to_numpy()
                )
                sign = day.map(pd.Series(move.to_numpy(), index=day[seen.index])).fillna(0)
                c += np.cumsum(sign.to_numpy() * inside * size[n] / 6)
            if kind == "flicker":
                c += rng.choice([-1, 0], len(i)) * 2 * x["cost"]
            c[np.asarray(there.day_of_week) > 4] = np.nan
            out.append(c / 1e4)
        prices[n] = pd.concat(out)
    return Market(prices, years)


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "proof":
        proof()
    elif what == "invented":
        for kind in ("nothing", "flicker", "size"):
            got = [judge(invented(kind, s), 4000) for s in range(int(sys.argv[2]))]
            count = pd.Series([g["word"] for g in got]).value_counts().to_dict()
            gross = np.mean([g["before cost"]["a year"] for g in got])
            lines = {k: int(sum(g["lines"][k] for g in got)) for k in got[0]["lines"]}
            print(
                f"{kind:<8} {count}, before cost {gross:.2f}% a year, "
                f"lines met {lines} of {len(got)}"
            )
    elif what == "read":
        read()
