"""Tests of ef_gotobi_fix_now2 on invented files. No price of 2022 or later is read."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r11_now as first
import r11_now2 as second
import r11_now_test as helper

now = second.now
SPAN = ["202303", "202304", "202305", "202306", "202307"]


@pytest.fixture(autouse=True)
def days_as_first():
    """The branch changes which days are asked; every test starts from all of them."""
    now.asked = second._first_asked
    yield
    now.asked = second._first_asked


def test_the_first_program_is_untouched():
    assert first.ID == "ef_gotobi_fix_now" and now.ID == "ef_gotobi_fix_now2"
    assert first.OUT != now.OUT and first.files is not now.files
    for key in ("period", "costs", "lines", "since_publication", "interventions", "passed"):
        assert first.SET[key] == now.SET[key]


def test_minutes_from_ticks():
    data = (
        b"20230315 140001123,130.10,130.11,0\n20230315 140059900,130.05,130.06,0\n"
        b"20230315 140030000,130.00,130.01,0\n20230315 140200000,130.20,130.21,0\n"
    )
    got = second.minutes(data)
    assert list(got.index) == [pd.Timestamp("2023-03-15 14:00"), pd.Timestamp("2023-03-15 14:02")]
    assert got.l.iloc[0] == 130.00 and got.c.iloc[1] == 130.20


def test_a_bar_that_exists_is_never_changed():
    at = pd.to_datetime(["2023-03-15 14:00", "2023-03-15 14:01", "2023-04-03 10:00"])
    bars = pd.DataFrame({"c": [1.0, 2.0, 3.0], "l": [1.0, 2.0, 3.0]}, index=at)
    more = pd.to_datetime(["2023-03-15 14:01", "2023-03-15 15:00", "2023-04-03 11:00"])
    built = pd.DataFrame({"c": [9.0, 5.0, 6.0], "l": [9.0, 5.0, 6.0]}, index=more)
    got, report = second.fill(bars, {"202303": built})
    assert got.c.tolist() == [1.0, 2.0, 5.0, 3.0]  # the other month is not filled
    assert report["202303"]["only in ticks"] == 1 and report["202303"]["close"] == 0.0


def prepare(
    monkeypatch, tmp_path, leave: bool = False, shift: float = 0.0, holes: list | None = None
) -> None:
    """Invented minute files without half of the hours of the named months, and their ticks.

    `leave`: the ticks lack the same hours. `shift`: the ticks are other quotes.
    """
    monkeypatch.setattr(now, "NEW", tmp_path / "new")
    monkeypatch.setattr(now, "OUT", tmp_path / "out")
    monkeypatch.setattr(second, "TICK_RAW", tmp_path / "ticks")
    helper.invented_files(tmp_path / "new", "london")
    places = [tmp_path / "new" / "raw" / f"USDJPY_M1_{y}.zip" for y in (2023, 2024)]
    whole = pd.concat([now.parse(second.unzip(x.read_bytes())) for x in places])
    gone = whole.index.difference(second.like_2023(whole).index)
    holed = whole.drop(gone[gone.strftime("%Y%m").isin(holes or second.SET["fill"])])

    def write(path: Path, text: str) -> str:
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr("DAT.csv", text)
        path.write_bytes(data.getvalue())
        return hashlib.sha256(data.getvalue()).hexdigest()

    for place, year in zip(places, (2023, 2024), strict=True):
        part = holed[holed.index.year == year]
        rows = [
            f"{t:%Y%m%d %H%M%S};{c};{c};{low};{c};0"
            for t, c, low in zip(part.index, part.c, part.l, strict=True)
        ]
        write(place, "\n".join(rows))
    raw = tmp_path / "new" / "raw"
    pins = {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(raw.glob("*.zip"))}
    lines = [json.dumps({"file": k, "sha256": v}) for k, v in pins.items()]
    (tmp_path / "new" / "provenance.jsonl").write_text("\n".join(lines))
    monkeypatch.setitem(second.SET, "minute_files", pins)
    (tmp_path / "ticks" / "raw").mkdir(parents=True)
    lines = []
    for name in second.SET["fill"]:
        part = (holed if leave else whole).loc[f"{name[:4]}-{name[4:]}"]
        text = "\n".join(
            f"{t:%Y%m%d %H%M}01000,{low * (1 + shift)},0,0\n"
            f"{t:%Y%m%d %H%M}59000,{c * (1 + shift)},0,0"
            for t, c, low in zip(part.index, part.c, part.l, strict=True)
        )
        file = f"USDJPY_T_{name}.zip"
        print_ = write(tmp_path / "ticks" / "raw" / file, text)
        lines.append(json.dumps({"file": file, "sha256": print_}))
    (tmp_path / "ticks" / "provenance.jsonl").write_text("\n".join(lines))
    (tmp_path / "ticks" / "closed.json").write_text("{}")
    true = whole_prices(tmp_path)
    rate, moment, season = now.noon(2022, 2026)
    fake = pd.Series(now.price_at(true, moment), rate.index)
    keep = fake.notna().to_numpy()
    monkeypatch.setattr(now, "noon", lambda a, b: (fake[keep], moment[keep], season[keep]))
    monkeypatch.setattr(second, "_first_gate", lambda: ("open", "c" * 40))
    monkeypatch.setattr(now, "old", lambda name: helper.two_books())
    monkeypatch.setattr(sys, "argv", ["r11_now2.py", "read"])


def whole_prices(tmp_path: Path) -> pd.Series:
    """Closes of the invented files in Tokyo time; holes carry the last price on."""
    parts = [
        now.parse(second.unzip(f.read_bytes()))
        for f in sorted((tmp_path / "new" / "raw").glob("*.zip"))
    ]
    table = pd.concat(parts).sort_index()
    table.index = now.to_tokyo(table.index, "london") + pd.Timedelta("1min")
    return table.c[table.index.notna()].sort_index()


def test_holes_that_the_ticks_fill(monkeypatch, tmp_path, capsys):
    prepare(monkeypatch, tmp_path)
    second.main()
    text = capsys.readouterr().out
    assert text.index("WAY: whole") < text.index("WORD: ") and "A17: " in text
    assert "No span left out: 0 of 230 payment days" in text
    assert "WAY: whole" in (now.OUT / "way.txt").read_text()
    with pytest.raises(now.Refused, match="started before"):
        second.read()
    with pytest.raises(now.Refused, match="has begun"):
        second.load()


def test_holes_that_the_ticks_do_not_fill(monkeypatch, tmp_path, capsys):
    """The branch: the span goes whole, also its days with a price, and the way comes first."""
    prepare(monkeypatch, tmp_path, leave=True, holes=SPAN)
    seen = {}
    figures = now.figures

    def watch(cal, *args, **kw):
        seen["cal"] = cal
        assert "WAY: branch" in (now.OUT / "way.txt").read_text()
        return figures(cal, *args, **kw)

    monkeypatch.setattr(now, "figures", watch)
    second.main()
    text = capsys.readouterr().out
    assert text.index("WAY: branch") < text.index("WORD: ")
    words = "Without March to July 2023, for which the source has no complete prices: 25 of 230"
    assert text.index(words) < text.index("WORD: ")
    days = seen["cal"].index
    assert not ((days >= "2023-03-01") & (days <= "2023-07-31")).any()
    assert pd.Timestamp("2023-02-28") in days and pd.Timestamp("2023-08-01") in days
    got = int(text.split("all: {'payment days': ")[1].split(",")[0])
    assert got == 298 - 25
    assert "shown, changes nothing: with the days left out that have a price" in text
    assert not (now.OUT / "stopped.txt").exists()


STOPS = {
    "holes in another year": (
        {"leave": True, "holes": ["202408", "202409", "202410", "202411"]},
        "STOP by the check: days without a price by year$",
    ),
    "holes in 2023 and in another year": (
        {"leave": True, "holes": [*SPAN, "202409", "202410", "202411"]},
        "STOP by the check: days without a price by year",
    ),
    "holes in 2023 beside the span": (
        {"leave": True, "holes": [*SPAN, "202309", "202310", "202311"]},
        r"by year \(in the branch\)",
    ),
    "other quotes": ({"shift": 0.001}, "STOP by the check: ticks against bars$"),
    "other quotes and holes": (
        {"shift": 0.001, "leave": True, "holes": SPAN},
        "STOP by the check: ticks against bars; days",
    ),
}


@pytest.mark.parametrize("case", list(STOPS))
def test_what_must_stop(monkeypatch, tmp_path, case):
    change, named = STOPS[case]
    prepare(monkeypatch, tmp_path, **change)
    with pytest.raises(now.Refused, match=named):
        second.read()
    assert not (now.OUT / "way.txt").exists()
    for door in (second.read, second.load):  # for good, also with a repair note and a new commit
        monkeypatch.setattr(second, "_first_gate", lambda: ("open", "d" * 40))
        with pytest.raises(now.Refused, match="ended for good"):
            door()


def test_other_files_are_refused(monkeypatch, tmp_path):
    prepare(monkeypatch, tmp_path)
    (tmp_path / "new" / "raw" / "USDJPY_M1_2024.zip").write_bytes(b"PK other")
    right = (tmp_path / "ticks" / "closed.json").read_text()
    with pytest.raises(now.Refused, match="not the pinned one"):
        second.read()
    assert not (now.OUT / "started.txt").exists()  # the right files may be put back
    assert not (now.OUT / "stopped.txt").exists() and right == "{}"


def test_kinds_must_miss_alike(monkeypatch, tmp_path):
    """Payment days without a price, others with one: stopped, though the year keeps its limit."""
    monkeypatch.setattr(now, "OUT", tmp_path)
    end = pd.Timestamp("2026-10-31")
    days = now.asked(end)
    lost = np.zeros(len(days))
    pay = helper.PAY[days].to_numpy()
    lost[np.flatnonzero(pay & (days.year == 2023))[:8]] = np.nan
    monkeypatch.setattr(second, "reading", lambda closes, d, window: lost)
    gaps = pd.DataFrame({"london": [0.3]}, index=pd.MultiIndex.from_tuples([(2023, "summer")]))
    flat = pd.DataFrame({"c": [1.0, 1.0]}, index=pd.to_datetime(["2023-03-01", "2023-03-02"]))
    good = {"close": 1.0, "low": 1.0, "common": 9}
    monkeypatch.setattr(second, "_report", {m: good for m in second.SET["fill"]})
    _, missed, years = second.checks(flat, gaps, {2023: "london"}, pd.Series([0.3]), end)
    assert missed == list(second.COUNTS[1:]) and years == {2023}


def test_load_is_refused_before_the_freeze(monkeypatch):
    sys.path.insert(0, str(now.ROOT / "scripts"))
    from nl.bench import prereg

    def refuse(name):
        raise prereg.PreregError("not frozen")

    monkeypatch.delenv("QUANTDESK_NL_ROOT", raising=False)
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    for door in (second.load, second.read):
        with pytest.raises(now.Refused, match="not frozen"):
            door()


def test_the_first_of_march_comes_back(monkeypatch, tmp_path):
    """Its missing hour lies in the file of February."""
    prepare(monkeypatch, tmp_path)
    table = now.set_clock(now.files()[0])[0]
    days = pd.DatetimeIndex(["2023-02-28", "2023-03-01", "2024-10-23", "2024-11-01"])
    assert np.isfinite(second.reading(table.c, days, "A")).all()


def test_another_list_of_files_is_refused(monkeypatch, tmp_path):
    prepare(monkeypatch, tmp_path)
    place = tmp_path / "new" / "closed.json"
    note = json.loads(place.read_text())
    place.write_text(json.dumps(note | {"names": note["names"][:-1]}))
    with pytest.raises(now.Refused, match="list of minute files"):
        now.files()
