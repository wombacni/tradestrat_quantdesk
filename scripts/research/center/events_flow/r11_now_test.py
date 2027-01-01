"""Tests of ef_gotobi_fix_now on invented prices.

Of 2022 and later only the dates of the official daily rates are used.
"""

from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r11_now as now
from r11_calendar import calendar

END = pd.Timestamp("2026-10-31")
DAYS = now.asked(END)
PAY = calendar(2022, 2026).pay


def made(on: float, other: float, swing: float = 5.0, late: float = 0.0) -> pd.Series:
    noise = np.random.default_rng(2).normal(0, swing, len(DAYS))
    shift = np.where(DAYS >= "2023-02-01", late, 0.0) * PAY[DAYS].to_numpy()
    return pd.Series(np.where(PAY[DAYS], on, other) + noise + shift, index=DAYS)


def test_words():
    assert now.judge(made(6, 0), PAY)["word"] == "alive"
    assert now.judge(made(2, 0), PAY)["word"] == "weaker"  # b missed
    old_only = now.judge(made(20, 0, late=-20), PAY)
    assert old_only["a"] and old_only["b"] and not old_only["c"] and old_only["word"] == "weaker"
    assert now.judge(made(0.5, -6), PAY)["word"] == "gone"  # does not pay its cost
    assert now.judge(made(4, 9), PAY)["word"] == "gone"  # less than other days


def test_named_intervention_windows():
    near = DAYS[now.near_intervention(DAYS) & PAY[DAYS].to_numpy()]
    assert [str(d.date()) for d in near] == [
        "2022-09-22",
        "2022-10-25",
        "2024-04-30",
        "2024-05-02",
        "2024-07-12",
        "2026-04-30",
        "2026-05-01",
        "2026-07-30",
    ]


def invented_files(
    folder: Path, clock: str, months: int = 10, wrong: str | None = None, year: bool = False
) -> None:
    """Minute files in the site's form whose stamps keep one of the named clocks."""
    (folder / "raw").mkdir(parents=True)
    rng = np.random.default_rng(3)
    tokyo = pd.date_range("2022-01-03 08:00", "2026-10-31 06:00", freq="5min")
    tokyo = tokyo[tokyo.day_of_week < 5]
    lift = np.zeros(len(tokyo))
    day = tokyo.normalize()
    inside = (tokyo.hour * 60 + tokyo.minute >= 180) & (tokyo.hour * 60 + tokyo.minute < 595)
    lift[inside & day.isin(PAY.index[PAY]).astype(bool)] = 10 / 83
    price = 120 * np.exp(np.cumsum(lift + rng.normal(0, 1.5, len(tokyo))) / 1e4)
    utc = (tokyo - pd.Timedelta("9h")).tz_localize("UTC")
    zone = {"new_york": "America/New_York", "london": "Europe/London", "est": "Etc/GMT+5"}[clock]
    back = pd.Timedelta("5h") if clock == "london" else pd.Timedelta(0)
    stamp = utc.tz_convert(zone).tz_localize(None) - back
    table = pd.DataFrame({"s": stamp.strftime("%Y%m%d %H%M%S"), "p": price}, index=stamp)
    if wrong:  # one month an hour off
        odd = table.index.to_period("M") == pd.Period(wrong)
        moved = table.index[odd] + pd.Timedelta("1h")
        table.loc[odd, "s"] = moved.strftime("%Y%m%d %H%M%S")
    names = now.every_name()[:4] + (["2026"] if year else now.every_name()[4 : 4 + months])
    rows = []
    for name in names:
        part = table.loc[name] if len(name) == 4 else table.loc[f"{name[:4]}-{name[4:]}"]
        text = "\n".join(f"{s};{p:.4f};{p:.4f};{p - 0.01:.4f};{p:.4f};0" for s, p in part.values)
        data = io.BytesIO()
        with zipfile.ZipFile(data, "w") as z:
            z.writestr(f"DAT_{name}.csv", text)
        (folder / "raw" / f"USDJPY_M1_{name}.zip").write_bytes(data.getvalue())
        print_ = hashlib.sha256(data.getvalue()).hexdigest()
        rows.append(json.dumps({"file": f"USDJPY_M1_{name}.zip", "sha256": print_}))
    (folder / "provenance.jsonl").write_text("\n".join(rows) + "\n")
    (folder / "closed.json").write_text(json.dumps({"names": names, "ending": "invented"}))


def set_up(monkeypatch, tmp_path, clock: str, **kw) -> None:
    """Invented files, and the noon rate that belongs to them."""
    monkeypatch.setattr(now, "NEW", tmp_path / "new")
    monkeypatch.setattr(now, "OUT", tmp_path / "out")
    invented_files(tmp_path / "new", clock, **{**kw, "wrong": None})
    whole, _, _ = now.files()
    true = whole.copy()
    true.index = now.to_tokyo(whole.index, clock) + pd.Timedelta("1min")
    true = true[true.index.notna()].sort_index()
    rate, moment, season = now.noon(2022, 2026)
    fake = pd.Series(now.price_at(true.c, moment), rate.index)
    keep = fake.notna().to_numpy()
    monkeypatch.setattr(now, "noon", lambda a, b: (fake[keep], moment[keep], season[keep]))
    monkeypatch.setattr(now, "gate", lambda: ("open", "c" * 40))
    monkeypatch.setattr(now, "old", lambda name: two_books())
    monkeypatch.setattr(sys, "argv", ["r11_now.py", "read"])
    if kw.get("wrong"):
        shutil.rmtree(tmp_path / "new")
        invented_files(tmp_path / "new", clock, **kw)


@pytest.mark.parametrize("clock", ["london", "new_york", "est"])
def test_read_from_files_to_word(monkeypatch, tmp_path, capsys, clock):
    set_up(monkeypatch, tmp_path, clock)
    now.main()
    text = capsys.readouterr().out
    assert "WORD: STILL ALIVE" in text and "A17: {'word': True, 'P2': True" in text
    assert f"2026: '{clock}'" in text and "windows left out 14, payment days 8" in text
    with pytest.raises(now.Refused, match="started before"):
        now.read()
    with pytest.raises(now.Refused, match="has begun"):
        now.load()


def test_one_month_an_hour_off_stops_the_read(monkeypatch, tmp_path):
    set_up(monkeypatch, tmp_path, "london", wrong="2026-06")
    with pytest.raises(now.Refused, match="STOP: no read"):
        now.read()


def two_books() -> tuple[pd.DataFrame, pd.DataFrame]:
    """An earlier span in which payment days earned 6 a trade and the others nothing."""
    cal = calendar(2020, 2021)
    days = cal.index[cal.index.day_of_week > 0]
    noise = np.random.default_rng(5).normal(0, 15, len(days))
    move = pd.Series(np.where(cal.pay[days], 6.0, 0.0) + noise, index=days)
    return now.book(cal, move[cal.pay[days]]), now.book(cal, move)


def test_the_end_of_the_period(monkeypatch, tmp_path):
    monkeypatch.setattr(now, "NEW", tmp_path / "new")
    invented_files(tmp_path / "new", "london", months=8)
    assert now.files()[1] == pd.Timestamp("2026-08-31")
    (tmp_path / "new" / "raw" / "USDJPY_M1_2023.zip").write_bytes(b"PK other")
    with pytest.raises(now.Refused, match="not the file that was loaded"):
        now.files()
    (tmp_path / "new" / "closed.json").unlink()
    with pytest.raises(now.Refused, match="not finished"):
        now.files()
    monkeypatch.setattr(now, "NEW", tmp_path / "year")
    invented_files(tmp_path / "year", "london", year=True)
    whole, end, _ = now.files()
    assert end == pd.Timestamp("2026-10-31") and whole.index[-1] < pd.Timestamp("2026-11-01")


def test_what_the_list_page_offers():
    def page(*names):
        return " ".join(f'href="/?/ascii/1-minute-bar-quotes/usdjpy/{n}"' for n in names)

    years = ["2021", "2022", "2023", "2024", "2025"]
    names, ending = now.offered(page(*years, *(f"2026/{m}" for m in range(1, 12))))
    assert names == now.every_name() and ending == "complete"
    names, ending = now.offered(page(*years, *(f"2026/{m}" for m in range(1, 9))))
    assert names[-1] == "202608" and ending.startswith("202609")
    assert now.offered(page(*years, "2026"))[0][-1] == "2026"
    for bad in ("<html>please log in</html>", page("2022", "2023"), page(*years)):
        with pytest.raises(now.Refused, match="END"):
            now.offered(bad)


def test_load_and_read_are_refused_before_the_freeze(monkeypatch):
    sys.path.insert(0, str(now.ROOT / "scripts"))
    from nl.bench import prereg

    def refuse(name):
        raise prereg.PreregError("not frozen")

    def no_net(*args, **kw):
        raise AssertionError("the net was asked")

    monkeypatch.delenv("QUANTDESK_NL_ROOT", raising=False)
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    monkeypatch.setattr(now.requests, "Session", lambda: SimpleNamespace(request=no_net))
    for door in (now.load, now.read):
        with pytest.raises(now.Refused, match="not frozen"):
            door()
