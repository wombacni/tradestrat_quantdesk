"""ef_gotobi_fix_now: the unchanged rule of events_flow-r11 on 2022 to October 2026.

    python r11_now.py chances   made-up moves on the real calendar
    python r11_now.py proof     2015 to 2021 again, with the figures of this program
    python r11_now.py load      the reader, after the freeze: the price files, nothing is read
    python r11_now.py read      the reader, once: file checks first, then the figures

Plan: docs/research/next-level/prereg/ef_gotobi_fix_now.md. Sizes in hundredths of a per cent.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yaml

sys.path.insert(0, str(Path(__file__).parent))
import r11_later as later
from r11_bars import FOLDER, bars, price_at
from r11_calendar import calendar
from r11_cases import reading
from r11_load import BASE, PAGE, form_fields
from r11_look import extra

ROOT = later.ROOT
ID = "ef_gotobi_fix_now"
SET_FILE = f"config/research/{ID}.yaml"
PLAN = f"docs/research/next-level/prereg/{ID}.md"
CODE = later.CODE
NAMES = ("r11_now", "r11_now_test", "r11_later", "r11_look", "r11_cases", "r11_bars")
FROZEN = [PLAN, SET_FILE, later.SET_FILE] + [
    f"{CODE}/{x}.py" for x in (*NAMES, "r11_calendar", "r11_load")
]
MENDABLE = [f"{CODE}/r11_now.py", f"{CODE}/r11_now_test.py"]
REPAIR = f"docs/research/next-level/results/{ID}/repair.yaml"
SET = yaml.safe_load((ROOT / SET_FILE).read_text())
NEW = FOLDER.parent / "ef_fx_minutes_now"
OUT = FOLDER.parents[1] / "nl_results" / "center" / "events_flow" / "r11_now"
WORDS = {
    "alive": "STILL ALIVE",
    "weaker": "WEAKER (not enough to go on)",
    "gone": "GONE (closed)",
}
Refused = later.Refused


# ------------------------------------------------------------------ the door
def repair() -> dict | None:
    """The head's note on a fault that stopped the program before any figure was shown."""
    if not (ROOT / REPAIR).exists():
        return None
    later.same("HEAD", [REPAIR])
    note = yaml.safe_load((ROOT / REPAIR).read_text())
    if any(not str(note.get(k) or "").strip() for k in ("fault", "change", "commit")):
        raise Refused("repair.yaml must name fault, change and commit")
    return {k: str(note[k]) for k in ("fault", "change", "commit")}


def gate() -> tuple[str, str]:
    """Frozen plan, equal files, row of the read, no figures yet. Gives a line and the commit."""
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
    later.same(row["commit"], [x for x in FROZEN if not note or x not in MENDABLE])
    if note:
        later.same(note["commit"], MENDABLE)
    want = ":".join(SET["period"])
    rows = [
        x
        for x in prereg.locked_reads(ID)
        if x["hash"] == plan.sha256 and x["period"] == want and x["kind"] == "locked"
    ]
    if not rows:
        raise Refused(f"no row of this read ({want}) in locked_reads.csv")
    commit = note["commit"] if note else row["commit"]
    return f"plan {plan.sha256[:12]}, commit {commit[:8]}, {rows[-1]['timestamp']}, {note}", commit


def mark(commit: str) -> None:
    """Written before the first price is opened; a second start needs the head's repair note."""
    OUT.mkdir(parents=True, exist_ok=True)
    place = OUT / "started.txt"
    if place.exists() and commit in place.read_text():
        raise Refused("the read was started before: only a repair note of the head opens it again")
    with place.open("a") as out:
        out.write(f"{pd.Timestamp.now('UTC').isoformat()} {commit}\n")


# ------------------------------------------------------------------ the files
def every_name() -> list[str]:
    """The files this plan may hold: whole years, the months of the last year, or that year."""
    last = SET["load"]["last_year"]
    months = [f"{last}{m:02d}" for m in range(1, SET["load"]["months"] + 1)]
    return [str(y) for y in SET["load"]["years"]] + months


def offered(listing: str) -> tuple[list[str], str]:
    """What is to be fetched, from the pair's list page: names, and how the list ends."""
    last = str(SET["load"]["last_year"])
    pair = SET["pair"].lower()
    links = set(re.findall(rf"1-minute-bar-quotes/{pair}/(\d{{4}}(?:/\d{{1,2}})?)\b", listing))
    years = [str(y) for y in SET["load"]["years"]]
    if not set(years) <= links:
        raise Refused("END: the list page does not show the years asked for")
    months = []
    for month in range(1, SET["load"]["months"] + 1):
        if f"{last}/{month}" not in links:
            break
        months.append(f"{last}{month:02d}")
    if len(months) == SET["load"]["months"]:
        return years + months, "complete"
    if months:
        return years + months, f"{last}{len(months) + 1:02d} is not on the list page"
    if last in links:
        return [*years, last], f"{last} only as a whole year, cut after the last day"
    raise Refused(f"END: the list page shows nothing of {last}")


def load() -> None:
    """Same manners as r11_load.py. Whatever is on the list page and cannot be had ends it."""
    gate()
    if (OUT / "started.txt").exists():
        raise Refused("the read has begun: nothing is loaded any more")
    raw = NEW / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    pair = SET["pair"]

    def ask(method: str, url: str, **kw) -> requests.Response:
        time.sleep(SET["load"]["pause"])
        answer = session.request(method, url, timeout=600, **kw)
        if answer.status_code >= 400:
            raise Refused(f"END: {answer.status_code} at {url}")
        return answer

    names, ending = offered(ask("GET", f"{BASE}{PAGE}/{pair.lower()}").text)
    for name in names:
        target = raw / f"{pair}_M1_{name}.zip"
        if target.exists():
            continue
        page = name if len(name) == 4 else f"{name[:4]}/{int(name[4:])}"
        must = {"date": name} if len(name) == 4 else {"datemonth": name}
        url = f"{BASE}{PAGE}/{pair.lower()}/{page}"
        fields = form_fields(ask("GET", url).text)
        if fields.get("fxpair") != pair or any(fields.get(k) != v for k, v in must.items()):
            raise Refused(f"END: {name} is on the list page but has no form")
        got = ask("POST", f"{BASE}/get.php", data=fields, headers={"Referer": url})
        if got.content[:2] != b"PK":
            raise Refused(f"END: no zip for {name}")
        size = sum(f.stat().st_size for f in raw.glob("*.zip")) + len(got.content)
        if size > SET["load"]["most_bytes"]:
            raise Refused("END: more bytes than allowed")
        target.write_bytes(got.content)
        row = {
            "file": target.name,
            "url": url,
            "bytes": len(got.content),
            "sha256": hashlib.sha256(got.content).hexdigest(),
            "fetched": pd.Timestamp.now("UTC").isoformat(),
        }
        with (NEW / "provenance.jsonl").open("a") as out:
            out.write(json.dumps(row) + "\n")
        print(target.name, "loaded", flush=True)
    note = {"names": names, "ending": ending, "closed": pd.Timestamp.now("UTC").isoformat()}
    (NEW / "closed.json").write_text(json.dumps(note, indent=1) + "\n")
    print("the load is closed:", ending)


def to_tokyo(stamp: pd.DatetimeIndex, clock: str) -> pd.DatetimeIndex:
    """The file's clock in Tokyo time under one of the three named clocks; NaT in lost hours."""
    gap = {"ambiguous": "NaT", "nonexistent": "NaT"}
    if clock == "est":
        return stamp + pd.Timedelta("14h")
    if clock == "new_york":
        there = stamp.tz_localize("America/New_York", **gap)
    else:
        there = (stamp + pd.Timedelta("5h")).tz_localize("Europe/London", **gap)
    return there.tz_convert("Asia/Tokyo").tz_localize(None)


def parse(data: bytes) -> pd.DataFrame:
    """Close and low by the file's stamp (start of the bar)."""
    names = ["t", "o", "h", "l", "c", "v"]
    table = pd.read_csv(io.BytesIO(data), sep=";", header=None, names=names)
    table.index = pd.to_datetime(table.t, format="%Y%m%d %H%M%S")
    return table[["c", "l"]].astype(float)


def files() -> tuple[pd.DataFrame, pd.Timestamp, dict]:
    """All files of a closed load joined, the last day of the period, the fingerprints."""
    if not (NEW / "closed.json").exists():
        raise Refused("STOP: the load was not finished")
    note = json.loads((NEW / "closed.json").read_text())
    rows = [json.loads(x) for x in (NEW / "provenance.jsonl").read_text().splitlines()]
    known = {x["file"]: x["sha256"] for x in rows}
    if later.prices() != later.SET["prices"]:
        raise Refused("STOP: the files of 2015 to 2021 or the official rates have changed")
    parts, prints = [], {"ending": note["ending"]}
    for name in note["names"]:
        place = NEW / "raw" / f"{SET['pair']}_M1_{name}.zip"
        data = place.read_bytes()
        print_ = hashlib.sha256(data).hexdigest()
        if known.get(place.name) != print_:
            raise Refused(f"STOP: {place.name} is not the file that was loaded")
        prints[name] = print_[:16]
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            inner = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            parts.append(parse(z.read(inner)))
    name = note["names"][-1]
    last = pd.Timestamp(SET["period"][1])
    end = last if len(name) == 4 else pd.Period(f"{name[:4]}-{name[4:]}").end_time.normalize()
    whole = pd.concat(parts)
    whole = whole[~whole.index.duplicated()].sort_index()
    whole = whole[whole.index < last + pd.Timedelta("1D")]
    middle = whole.c.groupby(whole.index.year).transform("median")
    for column in ("c", "l"):
        whole = whole[(whole[column] > middle / 2) & (whole[column] < middle * 2)]
    return whole, end, prints


def noon(first: int, last: int) -> tuple[pd.Series, pd.DatetimeIndex, np.ndarray]:
    """The Federal Reserve's noon rate, its moment in Tokyo time, the season."""
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")
    rate = fred[fred.series == "DEXJPUS"].value
    rate.index = pd.DatetimeIndex(rate.index)
    rate = rate[(rate.index.year >= first) & (rate.index.year <= last)].dropna()
    there = (rate.index + pd.Timedelta("12h")).tz_localize("America/New_York")
    europe = (rate.index + pd.Timedelta("12h")).tz_localize("Europe/Berlin")
    apart = (there.tz_convert("UTC") - europe.tz_convert("UTC")) != pd.Timedelta("6h")
    summer = np.array([t.dst() != pd.Timedelta(0) for t in there])
    season = np.where(apart, "between the changes", np.where(summer, "summer", "winter"))
    return rate, there.tz_convert("Asia/Tokyo").tz_localize(None), season


def set_clock(whole: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict, pd.Series]:
    """One clock a year, chosen by the noon rate alone; bars by their end in Tokyo time.

    Also the gaps of the chosen clock by calendar month, which would show a single shifted month.
    """
    last = whole.index[-1]
    rate, moment, season = noon(whole.index[0].year, last.year)
    keep = rate.index <= last - pd.Timedelta("1D")
    rate, moment, season = rate[keep], moment[keep], season[keep]
    gaps, moved, single = {}, {}, {}
    for clock in SET["checks"]["clocks"]:
        part = whole.copy()
        part.index = to_tokyo(whole.index, clock) + pd.Timedelta("1min")
        part = part[part.index.notna()].sort_index()
        part = part[~part.index.duplicated()]
        moved[clock] = part
        size = np.abs(1e4 * np.log(price_at(part.c, moment) / rate.to_numpy()))
        single[clock] = pd.Series(size, rate.index)
        gaps[clock] = single[clock].groupby([rate.index.year, season]).median()
    table = pd.DataFrame(gaps)
    sums = table.groupby(level=0).sum(min_count=1)
    choice = {int(y): str(sums.loc[y].idxmin()) for y in sums.index}
    joined = pd.concat([moved[c][moved[c].index.year == y] for y, c in choice.items()])
    chosen = pd.concat([single[c][single[c].index.year == y] for y, c in choice.items()])
    months = chosen.groupby(chosen.index.to_period("M")).median()
    return joined.sort_index(), table.round(2), choice, months


def checks(
    table: pd.DataFrame, gaps: pd.DataFrame, choice: dict, months: pd.Series, end: pd.Timestamp
) -> list[str]:
    """Clock, readings, false jumps. No return, no split by kind of day."""
    limit = SET["checks"]
    worst = max(float(gaps.loc[y, c].max()) for y, c in choice.items())
    clock = worst <= limit["noon_gap"] and bool((months <= limit["noon_gap"]).all())
    days = asked(end)
    none = pd.Series(np.isnan(reading(table.c, days, "A")), days)
    share = none.groupby(days.year).agg(["sum", "size"])
    empty = bool((share["sum"] / share["size"] <= limit["without_reading"]).all())
    step = 1e4 * np.log(table.c).diff()
    back = (step.abs() > limit["spike"]) & ((step + step.shift(-1)).abs() < 0.3 * step.abs())
    hour = table.index[back].hour * 60 + table.index[back].minute
    at = int(np.isin(hour, [180, 595]).sum())
    out = [
        "middle gap to the noon rate under each named clock",
        gaps.to_string(),
        f"clock used: {choice}, largest gap of a season {worst}, of a month {months.max():.2f}",
        f"days asked and without a reading: {share.T.to_dict()}",
        f"jumps that turn back {int(back.sum())}, at 2:59 or 9:54: {at}",
    ]
    return [*out, "THE READ MAY GO ON" if clock and empty and not at else "STOP: no read"]


# ------------------------------------------------------------------ the figures
def asked(end: pd.Timestamp) -> pd.DatetimeIndex:
    cal = calendar(pd.Timestamp(SET["period"][0]).year, end.year)
    return cal.index[(cal.index <= end) & (cal.index.day_of_week > 0)]


def near_intervention(days: pd.DatetimeIndex) -> np.ndarray:
    """Windows of the Tokyo date of an official day and of the calendar day after it."""
    official = pd.DatetimeIndex(SET["interventions"])
    return np.asarray(days.isin(official) | days.isin(official + pd.Timedelta("1D")))


def judge(move: pd.Series, pay: pd.Series, late: str | None = None) -> dict:
    """Three lines and one word; `late` is the day from which line c counts."""
    cost = SET["costs"][0]
    whole = extra(move, pay)
    since = extra(move[move.index >= (late or SET["since_publication"])], pay)
    a = whole["t"] >= SET["lines"]["errors"]
    b = whole["payment mean"] >= SET["lines"]["payment_mean"]
    c = since["extra"] > 0 and since["payment mean"] > cost
    if whole["extra"] <= 0 or whole["payment mean"] <= cost:
        word = "gone"
    else:
        word = "alive" if a and b and c else "weaker"
    return {"all": whole, "for line c": since, "a": a, "b": b, "c": c, "word": word}


def book(cal: pd.DataFrame, move: pd.Series) -> pd.DataFrame:
    """Every weekday: net once and twice, bills, interest on idle money by the desk's rule."""
    days = pd.bdate_range(cal.index[0], cal.index[-1])
    out = pd.DataFrame(0.0, index=days, columns=["once", "twice", "invested"])
    for column, cost in zip(("once", "twice"), SET["costs"], strict=True):
        out.loc[move.index, column] = (move - cost) / 1e4
    out.loc[move.index, "invested"] = 1.0
    rate = later.bills(sorted(set(days.year)))
    out["bills"] = days.year.map(rate).to_numpy() / 1e2 / 252
    return out


def ratios(x: pd.DataFrame, column: str) -> tuple[float, float]:
    """Sharpe ratio above bills: idle days earn the bill rate (the desk's rule); nothing does."""
    desk = x[column] - x.bills * x.invested
    return later.ratio(desk), later.ratio(x[column] - x.bills)


def beyond(x: pd.DataFrame, yard: pd.DataFrame, column: str) -> float:
    """Gain a year beyond the yardstick, per cent, both above bills by the desk's rule."""
    mine, his = (t[column] - t.bills * t.invested for t in (x, yard))
    slope = mine.cov(his) / his.var()
    return float(252 * 100 * (mine.mean() - slope * his.mean()))


def describe(name: str, x: dict) -> str:
    return f"{name}: {later.shown(x)}"


def figures(
    cal: pd.DataFrame,
    closes: pd.Series,
    lows: pd.Series,
    earlier: list,
    late: str | None = None,
) -> tuple[list[str], pd.DataFrame, pd.DataFrame]:
    """All that is printed, and the two books."""
    move = later.moves(cal, closes)
    pay = cal.pay
    paid = pay.reindex(move.index)
    got = judge(move, pay, late)
    out = [f"WORD: {WORDS[got['word']]}", f"lines: a {got['a']}, b {got['b']}, c {got['c']}"]
    out += [describe(k, got[k]) for k in ("all", "for line c")]
    close = near_intervention(move.index)
    if close.any():
        rest = judge(move[~close], pay, late)
        lines = {k: rest[k] for k in "abc"}
        out.append(describe("shown: without the windows at interventions", rest["all"]))
        out.append(f"   {lines}, {WORDS[rest['word']]}")
        out.append(f"   windows left out {int(close.sum())}, payment days {int(paid[close].sum())}")
        sizes = move[close & paid.to_numpy()].round(0).astype(int)
        out.append(f"   payment days among them { ({str(k.date()): v for k, v in sizes.items()}) }")
    years = {int(y): round(extra(m, pay)["extra"], 2) for y, m in move.groupby(move.index.year)}
    out.append(f"extra by year: {years}")
    deepest = later.inside(move.index, closes, lows)
    span = len(pd.bdate_range(cal.index[0], cal.index[-1])) / 261
    for who, pick in (("payment days", paid), ("every Tuesday to Friday", paid | True)):
        out.append(f"{who}: {int(pick.sum())} trades, mean {move[pick].mean():.2f}")
        for cost in SET["costs"]:
            x = later.money(move[pick], deepest[pick], cost)
            x["a year"] = float((move[pick] - cost).sum() / 100 / span)
            out.append(f"   after {cost}, per cent of a fully paid account: {later.shown(x)}")
    mine, yard = book(cal, move[paid]), book(cal, move)
    out.append(f"three-month bills by year: {later.bills(sorted(set(move.index.year)))}")
    for label, parts, others in (
        ("these years", [mine], [yard]),
        ("2015 to the end", [*(e[0] for e in earlier), mine], [*(e[1] for e in earlier), yard]),
    ):
        both, his = pd.concat(parts), pd.concat(others)
        for column in ("once", "twice"):
            a, b = ratios(both, column)
            c, _ = ratios(his, column)
            out.append(
                f"{label}, cost {column}: ratio above bills {a:.2f} by the desk's rule, "
                f"{b:.2f} if idle money earns nothing; yardstick {c:.2f}; "
                f"gain beyond it {beyond(both, his, column):.2f}% a year"
            )
    OUT.mkdir(parents=True, exist_ok=True)
    return out, mine, yard


def passed(first: tuple, between: tuple, now: tuple, word: str) -> list[str]:
    """P2 to P5 of amendment A17, yes or no, by the desk's rule for idle money."""
    want = SET["passed"]
    joined = tuple(pd.concat([a, b]) for a, b in zip(between, now, strict=True))
    early, late, alone = (ratios(x[0], "once")[0] for x in (first, joined, now))
    twice = ratios(joined[0], "twice")[0]

    def ahead(x: tuple) -> bool:
        return beyond(*x, "once") > 0 and ratios(x[0], "once")[0] >= ratios(x[1], "once")[0]

    answers = {
        "word": word == f"WORD: {WORDS['alive']}",
        "P2": early > 0 and late > 0 and late >= want["share_of_earlier"] * early,
        "P3": late >= want["sharpe"] and twice >= want["sharpe_twice"],
        "P4": ahead(first) and ahead(joined),
        "P5": alone > 0 and ahead(now),
    }
    out = [f"A17: {answers}; all of these hold: {all(answers.values())}"]
    if ratios(now[0], "once")[1] < 0:
        out.append("An account whose idle money earns nothing would have done better in bills.")
    return out


def old(name: str) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Books of a period that has been read, at the cost of this plan."""
    cal, closes, _ = later.period(name)
    move = later.moves(cal, closes)
    return book(cal, move[cal.pay.reindex(move.index)]), book(cal, move)


def read() -> list[str]:
    head, commit = gate()
    mark(commit)
    whole, end, prints = files()
    table, gaps, choice, months = set_clock(whole)
    state = checks(table, gaps, choice, months, end)
    if state[-1] != "THE READ MAY GO ON":
        raise Refused("\n".join(state))
    cal = calendar(2022, end.year)
    cal = cal[cal.index <= end]
    between = old("read")
    lines, mine, yard = figures(cal, table.c, table.l, [between])
    lines += passed(old("proof"), between, (mine, yard), lines[0])
    mine.to_parquet(OUT / "read.parquet")
    return [head, f"price files {prints}, last day {end.date()}", *state, *lines]


def proof() -> list[str]:
    cal, closes, lows = later.period("read")
    lines, _, _ = figures(cal, closes, lows, [], late="2015-01-01")
    lines.insert(0, "2015 to 2021 again; the lines of this plan do not apply to them")
    built, every = old("proof")
    for column in ("once", "twice"):
        a, b = ratios(built, column)
        c, _ = ratios(every, column)
        lines.append(
            f"2000 to 2014, cost {column}: ratio above bills {a:.2f} by the desk's rule, "
            f"{b:.2f} if idle money earns nothing; yardstick {c:.2f}; "
            f"gain beyond it {beyond(built, every, column):.2f}% a year"
        )
    return lines


# ------------------------------------------------------------------ chances
CASES = {  # payment days and other days to January 2023, then the same since
    "the size of 2015 to 2021": (5.73, 0.06, 5.73, 0.06),
    "half of it": (2.87, 0.03, 2.87, 0.03),
    "a third of it": (1.91, 0.02, 1.91, 0.02),
    "nothing": (0.0, 0.0, 0.0, 0.0),
    "whole to January 2023, half since": (5.73, 0.06, 2.87, 0.03),
    "whole to January 2023, nothing since": (5.73, 0.06, 0.0, 0.0),
}


def swings() -> dict[int, float]:
    """The noon rate's daily swing by year times the window's share of it to 2014."""
    rate, _, _ = noon(2002, 2026)
    day = (1e4 * np.log(rate)).diff()
    day = day.groupby(day.index.year).std()
    built = later.moves(calendar(2003, 2014), bars(SET["pair"], 2003, 2014))
    share = (built.groupby(built.index.year).std() / day).median()
    return {y: float(day[y] * share) for y in range(2022, 2027)}


def chances(swing: dict[int, float], scale: float, hit: bool) -> pd.DataFrame:
    """Chance in 100 of the lines and words; `hit`: two payment mornings at the named loss."""
    rng = np.random.default_rng(SET["chances"]["seed"])
    draws = SET["chances"]["draws"]
    cost, twice = SET["costs"]
    cal = calendar(2022, 2026)
    days = asked(pd.Timestamp(SET["period"][1]))
    pay = cal.pay[days].to_numpy()
    year, week = days.year.to_numpy(), days.day_of_week.to_numpy()
    noise = rng.standard_t(4, (draws, len(days))) / 2**0.5
    noise *= np.array([swing[y] for y in year]) * scale
    late = np.asarray(days >= SET["since_publication"])
    struck = np.asarray(days.isin(pd.DatetimeIndex(SET["chances"]["hit_days"])))
    bill = days.year.map(later.bills(sorted(set(year)))).to_numpy() * 100 / 252
    before = old("read")[0]
    n_all = len(before) + len(pd.bdate_range(SET["period"][0], SET["period"][1]))
    rows = {}
    for name, (on, other, on_since, other_since) in CASES.items():
        size = np.where(pay, np.where(late, on_since, on), np.where(late, other_since, other))
        x = noise + size
        if hit:
            x[:, struck] = SET["chances"]["hit"]

        def part(use: np.ndarray, x: np.ndarray = x) -> tuple[np.ndarray, np.ndarray]:
            weight, gain, spread = [], [], []
            for y in np.unique(year):
                for w in np.unique(week):
                    cell = (year == y) & (week == w) & use
                    p, o = x[:, cell & pay], x[:, cell & ~pay]
                    if min(p.shape[1], o.shape[1]) < 2:
                        continue
                    weight.append(p.shape[1])
                    gain.append(p.mean(1) - o.mean(1))
                    spread.append(p.var(1, ddof=1) / p.shape[1] + o.var(1, ddof=1) / o.shape[1])
            share = np.array(weight, float) / sum(weight)
            return share @ np.array(gain), np.sqrt(share**2 @ np.array(spread))

        whole, error = part(np.full(len(days), True))
        since, _ = part(late)
        mean = x[:, pay].mean(1)
        a = whole / error >= SET["lines"]["errors"]
        b = mean >= SET["lines"]["payment_mean"]
        c = (since > 0) & (x[:, pay & late].mean(1) > cost)
        gone = (whole <= 0) | (mean <= cost)
        alive = a & b & c & ~gone
        strong = np.full(draws, True)
        for column, k, least in (("once", cost, 0.75), ("twice", twice, 0.5)):
            first = 1e4 * (before[column] - before.bills * before.invested)
            new = x[:, pay] - k - bill[pay]
            total = first.sum() + new.sum(1)
            squares = (first**2).sum() + (new**2).sum(1)
            middle = total / n_all
            strong &= middle / np.sqrt(squares / n_all - middle**2) * 252**0.5 >= least
        rows[name] = {
            "a": a.mean(),
            "b": b.mean(),
            "c": c.mean(),
            "alive": alive.mean(),
            "weaker": (~alive & ~gone).mean(),
            "gone": gone.mean(),
            "alive and P3": (alive & strong).mean(),
        }
    return (100 * pd.DataFrame(rows).T).round(0).astype(int)


def main() -> None:
    what = sys.argv[1]
    if what == "load":
        load()
        return
    if what == "chances":
        swing = swings()
        lines = [f"swing of the window by year: { {k: round(v) for k, v in swing.items()} }"]
        for scale, hit in ((1.0, False), (1.25, False), (1.0, True)):
            lines += [f"\nswing times {scale}, two mornings at -250: {hit}"]
            lines += [chances(swing, scale, hit).to_string()]
    elif what == "proof":
        lines = proof()
    elif what == "read":
        lines = read()
    else:
        raise SystemExit(__doc__)
    text = "\n".join(lines) + "\n"
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / f"{what}.txt").write_text(text)
    print(text + "sha256 " + hashlib.sha256(text.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
