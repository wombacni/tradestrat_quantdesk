"""ef_gotobi_fix_now2: second attempt at the read of 2022 to October 2026.

The first was stopped by its file check before any return: whole hours are missing in the file of
2023. Here the missing minutes of seven months are built from the same source's tick files. All
else is the program of the first attempt, r11_now.py, which is used unchanged.

    python r11_now2.py trial     open months: do minutes built from ticks equal the minute bars?
    python r11_now2.py chances   made-up moves on the days that will have a price
    python r11_now2.py proof     2015 to 2021 again
    python r11_now2.py load      the reader, after the freeze: seven tick files
    python r11_now2.py read      the reader, once: file checks first, then the figures

Plan: docs/research/next-level/prereg/ef_gotobi_fix_now2.md. Sizes in hundredths of a per cent.
"""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import re
import sys
import time
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import requests
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from r11_bars import FOLDER, read_year
from r11_calendar import calendar
from r11_cases import reading
from r11_load import BASE, form_fields

HERE = Path(__file__).resolve().parent
# a copy of the first program under its own name, so that nothing set here touches the original
_spec = importlib.util.spec_from_file_location("r11_now_for_now2", HERE / "r11_now.py")
now = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(now)

ID = "ef_gotobi_fix_now2"
TICKS = "/download-free-forex-historical-data/?/ascii/tick-data-quotes"
TICK_RAW = FOLDER.parent / "ef_fx_ticks_2023"
OPEN_TICKS = FOLDER.parent / "ef_fx_ticks_spread" / "raw"
Refused = now.Refused

now.ID = ID
now.SET_FILE = f"config/research/{ID}.yaml"
now.PLAN = f"docs/research/next-level/prereg/{ID}.md"
now.SET = SET = yaml.safe_load((now.ROOT / now.SET_FILE).read_text())
now.REPAIR = f"docs/research/next-level/results/{ID}/repair.yaml"
now.MENDABLE = [f"{now.CODE}/r11_now2.py", f"{now.CODE}/r11_now2_test.py"]
now.FROZEN = [now.PLAN, now.SET_FILE, *now.MENDABLE] + [
    f"{now.CODE}/{x}.py"
    for x in (
        "r11_now",
        "r11_later",
        "r11_look",
        "r11_cases",
        "r11_bars",
        "r11_calendar",
        "r11_load",
    )
]
now.FROZEN.append(now.later.SET_FILE)
now.OUT = now.OUT.parent / "r11_now2"


# ------------------------------------------------------------------ the door
_first_gate = now.gate


def gate() -> tuple[str, str]:
    """As before; and once a check has stopped the read, never again, whatever note is written."""
    place = now.OUT / "stopped.txt"
    if place.exists():
        raise Refused(f"ended for good: {place.read_text().strip()}")
    return _first_gate()


now.gate = gate


# ------------------------------------------------------------------ the load
def load() -> None:
    """The seven tick files. Any refusal, or a month that cannot be had, ends the load."""
    now.gate()
    if (now.OUT / "started.txt").exists():
        raise Refused("the read has begun: nothing is loaded any more")
    raw = TICK_RAW / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    pair = SET["pair"]

    def ask(method: str, url: str, **kw) -> requests.Response:
        time.sleep(SET["load"]["pause"])
        answer = session.request(method, url, timeout=600, **kw)
        if answer.status_code >= 400:
            raise Refused(f"END: {answer.status_code} at {url}")
        return answer

    for name in SET["fill"]:
        target = raw / f"{pair}_T_{name}.zip"
        if target.exists():
            continue
        url = f"{BASE}{TICKS}/{pair.lower()}/{name[:4]}/{int(name[4:])}"
        fields = form_fields(ask("GET", url).text)
        if fields.get("fxpair") != pair or fields.get("datemonth") != name:
            raise Refused(f"END: no form for {name}")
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
        with (TICK_RAW / "provenance.jsonl").open("a") as out:
            out.write(json.dumps(row) + "\n")
        print(target.name, "loaded", flush=True)
    note = {"names": SET["fill"], "closed": pd.Timestamp.now("UTC").isoformat()}
    (TICK_RAW / "closed.json").write_text(json.dumps(note, indent=1) + "\n")
    print("the load is closed: complete")


# ------------------------------------------------------------------ minutes from ticks
def unzip(data: bytes) -> bytes:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        return z.read(next(n for n in z.namelist() if n.lower().endswith(".csv")))


def minutes(data: bytes) -> pd.DataFrame:
    """One bar a minute with a quote: last bid and lowest bid, by the minute's start, file clock."""
    names = ["t", "b"]
    table = pd.read_csv(io.BytesIO(data), header=None, usecols=[0, 1], names=names, dtype={0: str})
    stamp = pd.to_datetime(table.t.str[:13], format="%Y%m%d %H%M")
    group = table.b.astype(float).groupby(stamp.to_numpy())
    return pd.DataFrame({"c": group.last(), "l": group.min()})


def agree(bars: pd.DataFrame, built: pd.DataFrame) -> dict:
    """Common minutes, and the share whose closes and lows lie within the tenth."""
    both = bars.index.intersection(built.index)
    gap = 1e4 * np.log(built.loc[both] / bars.loc[both]).abs()
    near = (gap <= SET["checks"]["tick_gap"]).mean()
    return {
        "common": len(both),
        "close": round(float(near["c"]), 4),
        "low": round(float(near["l"]), 4),
        "only in ticks": len(built.index.difference(bars.index)),
        "only in bars": len(bars.index.difference(built.index)),
    }


def fill(bars: pd.DataFrame, months: dict[str, pd.DataFrame]) -> tuple[pd.DataFrame, dict]:
    """A minute without a bar gets the one built from ticks; a bar that exists stays as it is."""
    report, extra_bars = {}, []
    for name, built in months.items():
        inside = bars[bars.index.strftime("%Y%m") == name]
        built = built[built.index.strftime("%Y%m") == name]
        report[name] = agree(inside, built)
        extra_bars.append(built.loc[built.index.difference(bars.index)])
    return pd.concat([bars, *extra_bars]).sort_index(), report


# ------------------------------------------------------------------ the files
_first_files = now.files
_report: dict = {}
COUNTS = (
    "days without a price by year",
    "payment days and others alike by year",
    "payment days and others alike in all",
)


def files() -> tuple[pd.DataFrame, pd.Timestamp, dict]:
    """The minute files of the first attempt, pinned, with the seven months filled."""
    for name, print_ in SET["minute_files"].items():
        data = (now.NEW / "raw" / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != print_:
            raise Refused(f"STOP by the check of files: {name} is not the pinned one")
    if not (TICK_RAW / "closed.json").exists():
        raise Refused("STOP by the check of files: the load of ticks was not finished")
    names = json.loads((now.NEW / "closed.json").read_text())["names"]
    if [f"{SET['pair']}_M1_{x}.zip" for x in names] != list(SET["minute_files"]):
        raise Refused("STOP by the check of files: the list of minute files is not the pinned one")
    rows = [json.loads(x) for x in (TICK_RAW / "provenance.jsonl").read_text().splitlines()]
    known = {x["file"]: x["sha256"] for x in rows}
    whole, end, prints = _first_files()
    months = {}
    for name in SET["fill"]:
        place = TICK_RAW / "raw" / f"{SET['pair']}_T_{name}.zip"
        data = place.read_bytes()
        print_ = hashlib.sha256(data).hexdigest()
        if known.get(place.name) != print_:
            raise Refused(f"STOP by the check of files: {place.name} is not the one loaded")
        prints[f"ticks {name}"] = print_[:16]
        months[name] = minutes(unzip(data))
    filled, report = fill(whole, months)
    middle = filled.c.groupby(filled.index.year).transform("median")
    for column in ("c", "l"):
        filled = filled[(filled[column] > middle / 2) & (filled[column] < middle * 2)]
    _report.clear()
    _report.update(report)
    return filled, end, prints


def checks(
    table: pd.DataFrame, gaps: pd.DataFrame, choice: dict, months: pd.Series, end: pd.Timestamp
) -> tuple[list[str], list[str], set[int]]:
    """Each check by name: what is printed, what is missed, and the years in which days miss.

    Days without a price are counted by kind of day; no return is seen.
    """
    limit = SET["checks"]
    worst = max(float(gaps.loc[y, c].max()) for y, c in choice.items())
    days = now.asked(end)
    pay = calendar(days[0].year, end.year).pay[days].to_numpy()
    none = np.isnan(reading(table.c, days, "A"))
    count = pd.DataFrame({"year": days.year, "pay": pay, "none": none})
    share = count.groupby("year").none.mean()
    kinds = count.groupby(["year", "pay"]).none.agg(["sum", "size", "mean"])
    apart = (kinds["mean"].xs(True, level="pay") - kinds["mean"].xs(False, level="pay")).abs()
    whole = count.groupby("pay").none.mean()
    step = 1e4 * np.log(table.c).diff()
    back = (step.abs() > limit["spike"]) & ((step + step.shift(-1)).abs() < 0.3 * step.abs())
    hour = table.index[back].hour * 60 + table.index[back].minute
    at = int(np.isin(hour, [180, 595]).sum())
    answers = {
        "ticks against bars": all(
            min(x["close"], x["low"]) >= limit["tick_share"] and x["common"] > 0
            for x in _report.values()
        )
        and list(_report) == SET["fill"],
        "clock by season": worst <= limit["noon_gap"],
        "clock by month": bool((months <= limit["noon_gap"]).all()),
        COUNTS[0]: bool((share <= limit["without_reading"]).all()),
        COUNTS[1]: bool((apart <= limit["apart_in_a_year"]).all()),
        COUNTS[2]: bool(abs(whole[True] - whole[False]) <= limit["apart_in_all"]),
        "false jumps at 2:59 or 9:54": at == 0,
    }
    missed = [k for k, v in answers.items() if not v]
    out = [
        "minutes from ticks against minute bars, and the minutes filled",
        pd.DataFrame(_report).T.to_string(),
        "middle gap to the noon rate under each named clock",
        gaps.to_string(),
        f"clock used: {choice}, largest gap of a season {worst}, of a month {months.max():.2f}",
        "days without a price, asked, share; True = payment days",
        kinds.round(3).to_string(),
        f"jumps that turn back {int(back.sum())}, at 2:59 or 9:54: {at}",
        f"checks: {answers}",
    ]
    bad = {int(y) for y in share.index[share > limit["without_reading"]]}
    bad |= {int(y) for y in apart.index[~(apart <= limit["apart_in_a_year"])]}
    return out, missed, bad


def left_out(days: pd.DatetimeIndex) -> np.ndarray:
    """The Tokyo dates of the branch, fixed in the settings."""
    first, last = (pd.Timestamp(x) for x in SET["leave_out"])
    return np.asarray((days >= first) & (days <= last))


_first_asked = now.asked


def asked_without(end: pd.Timestamp) -> pd.DatetimeIndex:
    days = _first_asked(end)
    return days[~left_out(days)]


def which_way(
    table: pd.DataFrame, gaps: pd.DataFrame, choice: dict, months: pd.Series, end: pd.Timestamp
) -> tuple[list[str], bool]:
    """All checks; the branch if only counts are missed and no other year than 2023; else a stop.

    In the branch all checks run again on what is left. A second miss is a stop for good.
    """
    out, missed, bad = checks(table, gaps, choice, months, end)
    if not missed:
        return [*out, "THE READ MAY GO ON", "WAY: whole, no day left out"], False
    only_counts = set(missed) <= set(COUNTS) and bad <= {SET["leave_out_year"]}
    if only_counts:
        now.asked = asked_without
        again, second, _ = checks(table, gaps, choice, months, end)
        out += [f"missed: {'; '.join(missed)}", "all checks again without the days of the branch"]
        out += again
        if not second:
            first, last = SET["leave_out"]
            way = f"WAY: branch, {first} to {last} left out whole, both kinds of day"
            return [*out, "THE READ MAY GO ON", way], True
        missed = [f"{x} (in the branch)" for x in second]
    last = f"STOP by the check: {'; '.join(missed)}"
    now.OUT.mkdir(parents=True, exist_ok=True)
    (now.OUT / "stopped.txt").write_text(last + "\n")
    raise Refused("\n".join([*out, last]))


def first_words(cal: pd.DataFrame, closes: pd.Series, end: pd.Timestamp, branch: bool) -> str:
    """The first sentence of the result: how many payment days since publication are missing."""
    days = _first_asked(end)
    days = days[days >= SET["since_publication"]]
    days = days[calendar(days[0].year, end.year).pay[days].to_numpy()]
    there = np.isfinite(reading(closes, days, "A")) & days.isin(cal.index)
    lost = f"{int((~there).sum())} of {len(days)} payment days since February 2023 are missing."
    if branch:
        start = "Without March to July 2023, for which the source has no complete prices: "
        return start + lost
    return "No span left out: " + lost


def with_them(closes: pd.Series, end: pd.Timestamp) -> list[str]:
    """Shown beside the branch: everything once more with the days of the span that have a price."""
    days = _first_asked(end)
    pay = calendar(days[0].year, end.year).pay
    move = pd.Series(reading(closes, days, "A"), index=days).dropna()
    got = now.judge(move, pay)
    inside = left_out(move.index)
    paid = pay[move.index].to_numpy()
    day = pd.Timestamp("2023-07-28")
    alone = f"{move[day]:.1f}" if day in move.index else "no price"
    return [
        f"shown, changes nothing: with the days left out that have a price "
        f"({int((inside & paid).sum())} payment days, {int((inside & ~paid).sum())} others)",
        f"   {now.later.shown(got['all'])}",
        f"   lines { ({k: got[k] for k in 'abc'}) }, {now.WORDS[got['word']]}",
        f"   28 July 2023, a payment day left out: {alone}",
    ]


def read() -> list[str]:
    """As the first program's, with the branch. The way is written down before any figure."""
    now.asked = _first_asked
    head, commit = now.gate()
    place = now.OUT / "started.txt"
    if place.exists() and commit in place.read_text():
        now.mark(commit)  # refuses
    whole, end, prints = now.files()  # wrong or missing files are refused before the mark
    now.mark(commit)
    table, gaps, choice, months = now.set_clock(whole)
    state, branch = which_way(table, gaps, choice, months, end)
    print("\n".join(state), flush=True)
    (now.OUT / "way.txt").write_text("\n".join(state) + "\n")
    cal = calendar(2022, end.year)
    cal = cal[cal.index <= end]
    if branch:
        cal = cal[~left_out(cal.index)]
    words = first_words(cal, table.c, end, branch)
    between = now.old("read")
    lines, mine, yard = now.figures(cal, table.c, table.l, [between])
    lines += now.passed(now.old("proof"), between, (mine, yard), lines[0])
    if branch:
        lines += with_them(table.c, end)
    mine.to_parquet(now.OUT / "read.parquet")
    return [head, f"price files {prints}, last day {end.date()}", *state, words, *lines]


now.files = files
now.read = read


# ------------------------------------------------------------------ before the freeze
def like_2023(bars: pd.DataFrame) -> pd.DataFrame:
    """Every second hour from 4:00 to 19:00 of the file's clock taken out, as 2023 has it."""
    hour = bars.index.hour
    odd = (hour + bars.index.day_of_year) % 2 == 0
    return bars[~((hour >= 4) & (hour < 19) & odd)]


def trial() -> list[str]:
    """Twelve open months: minutes from ticks against bars, then holes made and filled again."""
    rows, moves = {}, []
    for place in sorted(OPEN_TICKS.glob("USDJPY_T_*.zip")):
        name = re.search(r"(\d{4})-(\d{2})", place.name)
        year, month = int(name[1]), int(name[2])
        bars = pd.DataFrame({k: read_year(SET["pair"], year, k) for k in ("c", "l")}).dropna()
        bars = bars[~bars.index.duplicated()].sort_index()
        mine = bars[bars.index.month == month]
        built = minutes(unzip(place.read_bytes()))
        tag = f"{year}{month:02d}"
        rows[tag] = agree(mine, built)
        holed = like_2023(mine)
        again, _ = fill(holed, {tag: built})
        days = calendar(year, year).index
        days = days[(days.month == month) & (days.day_of_week > 0)]
        clock = "london" if year >= 2019 else "new_york"
        got = []
        for table in (mine, holed, again):
            tokyo = table.c.copy()
            tokyo.index = now.to_tokyo(table.index, clock) + pd.Timedelta("1min")
            got.append(reading(tokyo[tokyo.index.notna()].sort_index(), days, "A"))
        moves.append(pd.DataFrame(np.column_stack(got), days, ["whole", "holed", "filled"]))
    joined = pd.concat(moves)
    gap = (joined.filled - joined.whole).abs()
    late = gap[gap.index.year >= 2015]
    return [
        "minutes built from ticks against minute bars; shares within 0.1 hundredths of a per cent",
        pd.DataFrame(rows).T.to_string(),
        f"days {len(joined)}, without a price: whole {int(joined.whole.isna().sum())}, "
        f"with holes {int(joined.holed.isna().sum())}, filled {int(joined.filled.isna().sum())}",
        f"largest difference of a day's move, filled against whole: {gap.max():.3f}; "
        f"2015 to 2021 {late.max():.3f}",
    ]


def chances() -> list[str]:
    """As before, on the days that will have a price: filled, and in the branch."""
    swing = now.swings()
    out = []
    ways = {
        "whole, the ticks fill the holes": (_first_asked, SET["stay_without"]),
        "branch, March to July 2023 left out": (
            asked_without,
            SET["stay_without"] + SET["stay_without_unfilled"],
        ),
    }
    try:
        for name, (days_of, gone) in ways.items():
            none = pd.DatetimeIndex(gone)
            now.asked = lambda end, f=days_of, none=none: f(end)[~f(end).isin(none)]
            days = now.asked(pd.Timestamp(SET["period"][1]))
            pay = calendar(2022, 2026).pay[days]
            late = int(pay[days >= SET["since_publication"]].sum())
            out.append(f"\n== {name}")
            out.append(f"payment days {int(pay.sum())}, others {int((~pay).sum())}; ")
            out[-1] += f"payment days since February 2023: {late}"
            for scale, hit in ((1.0, False), (1.25, False), (1.0, True)):
                out.append(f"swing times {scale}, two mornings at -250: {hit}")
                out.append(now.chances(swing, scale, hit).to_string())
    finally:
        now.asked = _first_asked
    return out


def main() -> None:
    what = sys.argv[1]
    if what == "load":
        load()
        return
    jobs = {"trial": trial, "chances": chances, "proof": now.proof, "read": read}
    if what not in jobs:
        raise SystemExit(__doc__)
    text = "\n".join(jobs[what]()) + "\n"
    now.OUT.mkdir(parents=True, exist_ok=True)
    (now.OUT / f"{what}.txt").write_text(text)
    print(text + "sha256 " + hashlib.sha256(text.encode()).hexdigest()[:16])


if __name__ == "__main__":
    main()
