# ruff: noqa: E501
"""events_flow-r13: what follows a large day, learning half, and the lock in front of it.

A look is taken once, by its number, behind the commit that holds this program, the programs it stands on, the settings and the round page:

    python r13_looks.py <look> <commit>      1 to 4; refuses an uncommitted or changed file, a second run, and look k before the
                                             result of look k - 1 is committed
    python r13_looks.py trial                the same sums on invented returns: nothing planted, and a planted share

`back` is the move after the fill turned against the day: above zero the price came back, below zero it went on. In usual days of the
market (cut at five) for the looks on direction, in bp of the traded sum for money. One date is one observation: cases of one date are averaged.
ONE FIGURE A LOOK IS SHOWN. Groups, sides and single traces are kept back and come with look 4, in a file of their own.

Look 1  all large days together: do they come back or go on? Headline: fill to the next evening
Look 2  the same at the two other exits: the next morning 3:00, the third evening
Look 3  the six traces as a set: for each trace the mean of `back` where it says COMES BACK less where it says GOES ON (or nothing),
        over its error; the mean of the six, beside 1,000 worlds in which the signs of whole weeks are dealt by lot
Look 4  the joint rule: against the day from a sum of +1 on, with it from -3 down; after cost, hard line, ratio

THE LOCK. The commit must be given by its full name and lie in the history of this branch. All files must stand as in that commit, and programs
and settings as in the commit of look 1: only the page may move on. The result of the look before must be committed and name its look.
A mark is written before the sum, so that a run that is broken off or thrown away counts. What no lock here can close: somebody who
deletes mark, result and log by hand, or calls `after` from a program of his own.
"""
from __future__ import annotations

import csv
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import r13_days as D  # noqa: E402

ROOT = HERE.parents[4]
NOTES = ROOT / "docs/research/center/departments/events_flow/notes"
PAGE = ROOT / "docs/research/center/departments/events_flow/rounds/events_flow-r13.md"
FILES = [HERE, HERE.with_name("r13_days.py"), ROOT / "config/research/ef_large_day_kind.yaml", PAGE,
         HERE.parents[1] / "momentum/r12_bars.py", HERE.parents[1] / "momentum/r12_lab.py", ROOT / "config/research/mo_minutes_ground.yaml", ROOT / "config/research/mo_minutes_costs.csv"]
SET, TRACES = D.SET, D.TRACES
TRIALS = HERE.with_name("trials.csv")
CUT = 5.0


def git(*a: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, check=True).stdout


def result(k: int) -> Path:
    return NOTES / f"events_flow-r13_look{k}.txt"


def mark(k: int) -> Path:
    return NOTES / f"events_flow-r13_look{k}.opened"


def known(f: Path) -> list[str]:
    """Commits on any branch that ever held this file."""
    return git("log", "--all", "--format=%H", "--", f.relative_to(ROOT).as_posix()).decode().split()


def same(commit: str, f: Path) -> bool:
    try:
        return git("show", f"{commit}:{f.relative_to(ROOT).as_posix()}") == f.read_bytes()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def unlocked(k: int, commit: str) -> None:
    if not re.fullmatch(r"[0-9a-f]{40}", commit) or subprocess.run(["git", "-C", str(ROOT), "merge-base", "--is-ancestor", commit, "HEAD"], capture_output=True).returncode:
        raise SystemExit("the full name of a commit in the history of this branch is asked for")
    for f in FILES:
        if not same(commit, f):
            raise SystemExit(f"{f.name} is not what commit {commit} holds")
    if any(f.exists() or known(f) for f in (mark(k), result(k))) or any("events_flow-r13" in x and f"look {k}," in x for x in TRIALS.read_text().splitlines()):
        raise SystemExit(f"look {k} has been opened; it is opened once")
    if k == 1:
        return
    for j in range(1, k):
        f = result(j)
        if len(known(f)) != 1 or not same("HEAD", f) or not f.read_text().startswith(f"events_flow-r13, look {j}, "):
            raise SystemExit(f"the result of look {j} is not committed, once and as it was written")
    first = re.search(r"programs of commit ([0-9a-f]{40})", result(1).read_text())
    for f in FILES:
        if f != PAGE and not (first and same(first[1], f)):
            raise SystemExit(f"{f.name} was changed after look 1")


def open_mark(k: int, commit: str) -> None:
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    mark(k).write_text(f"look {k} opened {now}, programs of commit {commit}\n")
    with TRIALS.open("a", newline="") as out:
        csv.writer(out, lineterminator="\n").writerow([now, "events_flow-r13", "lead", "ef_large_day_kind", f"look {k}, settings of commit {commit[:10]}", "ext/mo_minutes_ground, ext/ef_fx_minutes",
                                                       "learning years 2004 to 2021", "workshop", f"see notes/events_flow-r13_look{k}.txt", "written before the sum"])


def after(t: pd.DataFrame, market: dict[str, pd.Series]) -> pd.DataFrame:
    """Move from the fill to each exit, log, up for the foreign side. None if the exit is in another year or has no price."""
    d = pd.DatetimeIndex(t.day)
    out = {}
    for label, (clock, plus) in SET["exits"].items():
        x = np.full(len(t), np.nan)
        later = d + pd.offsets.BDay(plus)
        a, b = D.utc(d, SET["day"]["fill"], D.NY), D.utc(later, clock, D.NY)
        for n in t.name.unique():
            k = (t.name == n).to_numpy() & np.asarray(d.year == later.year)
            x[k] = market[n].reindex(b[k]).to_numpy() - market[n].reindex(a[k]).to_numpy()
        out[label] = x
    return pd.DataFrame(out, index=t.index)


def back(t: pd.DataFrame, x: pd.Series) -> pd.Series:
    """Against the day, in usual days, cut at five."""
    return (-t.sign * x / t.usual).clip(-CUT, CUT)


def by_date(v: pd.Series, day: pd.Series) -> tuple[float, float, int]:
    """Mean over dates, its error, dates."""
    m = v.dropna().groupby(day).mean()
    return float(m.mean()), float(m.std() / np.sqrt(len(m))), len(m)


def ratios(t: pd.DataFrame, v: np.ndarray) -> np.ndarray:
    """For each trace: slope of `back` on the word, both freed of their group's mean, over an error that counts dates. v: cases by worlds."""
    v = v - pd.DataFrame(v).groupby(t.group.to_numpy()).transform("mean").to_numpy()
    date = pd.factorize(t.day)[0]
    out = []
    for k in TRACES:
        x = t[k].to_numpy(float)
        x = x - t[k].groupby(t.group).transform("mean").to_numpy()
        slope = x @ v / (x @ x)
        e = x[:, None] * (v - x[:, None] * slope)
        s = np.zeros((date.max() + 1, v.shape[1]))
        np.add.at(s, date, e)
        out.append(slope / (np.sqrt((s**2).sum(0)) / (x @ x)))
    return np.array(out)


def traces(t: pd.DataFrame, v: pd.Series, worlds: int, seed: int = 13) -> dict:
    ok = v.notna()
    t, y = t[ok].reset_index(drop=True), v[ok].to_numpy()
    y = y - pd.Series(y).groupby(t.group).transform("mean").to_numpy()
    real = ratios(t, y[:, None])[:, 0]
    week = pd.factorize(t.day.dt.to_period("W"))[0]
    lot = np.random.default_rng(seed).choice([-1., 1.], (week.max() + 1, worlds))
    null = ratios(t, y[:, None] * lot[week])
    return {"each": dict(zip(TRACES, real.round(2), strict=True)), "mean": real.mean(), "worthless": null.mean(0), "right way": int((real > 0).sum()),
            "place": float((null.mean(0) < real.mean()).mean()), "spread": real.std(ddof=1), "spread worthless": null.std(0, ddof=1).mean()}


def side(t: pd.DataFrame) -> pd.Series:
    """+1 against the day, -1 with it, 0 no trade."""
    s = t[TRACES].sum(axis=1)
    return pd.Series(np.where(s >= SET["joint"]["against"], 1, np.where(s <= SET["joint"]["along"], -1, 0)), index=t.index)


def costs(t: pd.DataFrame, times: float) -> pd.Series:
    """Bp of the traded sum at TODAY'S cost, whatever the year: the round trip after a wild day, in indices at night, and one trading day's interest."""
    c = pd.read_csv(ROOT / "config/research/mo_minutes_costs.csv").set_index("name")
    night = 100 * c.overnight_markup_pct_year / 365 * SET["cost"]["nights_a_trade"]
    thin = c.thin_hours_factor.where(c.index.isin([n for g in SET["cost"]["evening_factor"] for n in SET["names"][g]]), 1.)
    return t.name.map(times * c.round_trip_bp * thin + night)


def money(t: pd.DataFrame, x: pd.Series, pos: pd.Series, times: float = 0.) -> tuple[float, float, int, float]:
    """Bp a date on a whole account split evenly over that date's trades; error; dates; per cent a year."""
    k = (pos != 0) & x.notna()
    g = (-t.sign * x * 1e4 * pos)[k] - (costs(t, times)[k] if times else 0.)
    m, e, n = by_date(g, t.day[k])
    years = (t.groupby(t.day.dt.year).size() >= 20).sum()
    return m, e, n, m * n / years / 100


def groups(t: pd.DataFrame, v: pd.Series) -> str:
    return "; ".join(f"{g} {m:+.3f} ({e:.3f}, {n})" for g, (m, e, n) in ((g, by_date(v[i.index], i.day)) for g, i in t.groupby("group")))


def ratio(m: tuple, t: pd.DataFrame) -> float:
    return m[0] / m[1] / np.sqrt((t.groupby(t.day.dt.year).size() >= 20).sum())


def look(k: int, t: pd.DataFrame, a: pd.DataFrame, worlds: int) -> tuple[list[str], list[str]]:
    """What is shown at the look, and what is kept back until look 4."""
    head, line = SET["headline"], SET["lines"]
    if k in (1, 2):
        out, aside = [], []
        for h in [head] if k == 1 else [h for h in SET["exits"] if h != head]:
            v = back(t, a[h])
            m, e, n = by_date(v, t.day)
            word = "COMES BACK" if m > 2 * e else "GOES ON" if m < -2 * e else "NOTHING SHOWN"
            out.append(f"ALL LARGE DAYS, fill to {h}: {m:+.3f} usual days (error {e:.3f}, {m / e:+.1f} errors, {n} dates): {word}")
            aside.append(f"  fill to {h}: {groups(t, v)}")
        return out, aside
    if k == 3:
        r = traces(t, back(t, a[head]), worlds)
        word = "THE TRACES SAY SOMETHING" if r["place"] >= line["set"] else "A HINT" if r["place"] >= line["hint"] else "ENDS THE ROUND"
        return ([f"THE SIX TRACES, mean of their ratios {r['mean']:+.2f}; above {100 * r['place']:.1f} of 100 worthless sets (their 95th: {np.quantile(r['worthless'], .95):+.2f}): {word}"],
                [f"  the right way: {r['right way']} of 6; each: {r['each']}; spread {r['spread']:.2f}, of worthless ones {r['spread worthless']:.2f}"])
    p = side(t)
    usual, hard = (money(t, a[head], p, SET["cost"][c]) for c in ("after_wild_day", "hard"))
    q = ratio(usual, t)
    good = usual[3] >= line["a_year"] and hard[3] > 0 and q >= line["ratio"]
    out = [f"THE JOINT RULE after today's cost: {usual[3]:+.1f}% a year on the whole account (error {usual[3] * usual[1] / abs(usual[0]):.1f}), ratio {q:+.2f}, {usual[2]} dates; hard line {hard[3]:+.1f}%: {'A CHECK MAY BE PLANNED' if good else 'NO CHECK'}"]
    m, e, _, y = money(t, a[head], p)
    aside = [f"  joint rule before cost {m:+.2f} bp a date ({e:.2f}), {y:+.1f}% a year"]
    for w, pick in [("against the day", p == 1), ("with the day", p == -1), *((g, t.group == g) for g in SET["names"])]:
        m, e, n, _ = money(t, a[head], p.where(pick, 0))
        aside.append(f"  {w}: {m:+.2f} bp a date before cost ({e:.2f}, {n})")
    return out, aside


def trial() -> None:
    """Invented market: after the large day the price gives back 40 per cent by the next evening. `after`, signs and sums must say so."""
    m, at, scare, d = D.invented("walk")
    b = D.utc(pd.DatetimeIndex([d]), "15:50", D.NY)[0]
    c = m["EURUSD"].copy()
    c[c.index > b] -= .008 * np.clip((c.index[c.index > b] - b) / pd.Timedelta("1D"), 0, 1)
    c[(c.index > b - pd.Timedelta("10min")) & (c.index <= b)] += .05        # a jump between decision and fill must not be earned
    c[c.index > b] += .05
    t = D.table({**m, "EURUSD": c}, {"EURUSD": "currencies"}, at, scare)
    t = t[t.day == d].reset_index(drop=True)
    base, moved = after(t, m).evening[0], after(t, {"EURUSD": c}).evening[0]
    assert abs(moved - base + .008) < 1e-9, (base, moved)
    assert back(t, pd.Series([-.008]))[0] > 0 > back(t, pd.Series([.008]))[0]
    print("a planted fall of 0.8 after a rise of 2 per cent is read as 0.8 come back; a jump between decision and fill is not earned")


def main() -> None:
    if sys.argv[1] == "trial":
        trial()
        return
    k, commit = int(sys.argv[1]), sys.argv[2]
    if k not in (1, 2, 3, 4):
        raise SystemExit("looks 1 to 4 live here")
    unlocked(k, commit)
    D.check()
    trial()
    market = D.learning()
    t = D.table(market)
    open_mark(k, commit)
    a = after(t, market)
    shown, _ = look(k, t, a, SET["worlds"])
    lines = [f"events_flow-r13, look {k}, learning half, programs of commit {commit}", f"{len(t)} large days on {t.day.nunique()} dates", *shown]
    result(k).write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    if k == 4:
        aside = [x for j in (1, 2, 3, 4) for x in (f"look {j}", *look(j, t, a, SET["worlds"])[1])]
        (NOTES / "events_flow-r13_aside.txt").write_text("Kept back until look 4; described, used for no choice. A sign by market would repeat Caporale and Plastun and is no find of this round.\n" + "\n".join(aside) + "\n")
        print("kept back until now: events_flow-r13_aside.txt")


if __name__ == "__main__":
    main()
