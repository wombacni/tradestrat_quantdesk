# ruff: noqa: E501
"""The panel from the bought prices, on made-up data (no store needed)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research/sharadar"))
import panel  # noqa: E402

CAL = pd.bdate_range("1998-01-01", "1998-06-30")
END = CAL[79]                      # the day the ended lines stop


def line(name, last=None, price=10.0, volume=1000.0, close=None):
    days = CAL if last is None else CAL[CAL <= last]
    c = np.full(len(days), price) if close is None else np.asarray(close, float)[: len(days)]
    return pd.DataFrame({"ticker": name, "date": days, "close": c, "closeadj": c, "closeunadj": c, "volume": volume})


def action(name, kind, value=np.nan, other=None, date=END, contraname=None):
    return {"date": date, "action": kind, "ticker": name, "value": value, "contraticker": other, "contraname": contraname}


def world(frames, actions=(), sp=(), meta=None):
    x = pd.concat(frames, ignore_index=True)
    meta = meta or {}
    names = list(x.ticker.unique())
    rows = []
    for i, n in enumerate(names):
        days = x.date[x.ticker == n]
        rows.append({"table": "stocks", "ticker": n, "permaticker": i + 1, "category": "Domestic Common Stock", "exchange": "NYSE",
                     "siccode": "3000", "secfilings": f"x?CIK={1000 + i}", "lastpricedate": days.max(), **meta.get(n, {})})
    cols = ["date", "action", "ticker", "value", "contraticker", "contraname"]
    a = pd.DataFrame(list(actions), columns=cols)
    s = pd.DataFrame([dict(zip(["date", "action", "ticker"], r, strict=True)) for r in sp] or
                     [{"date": CAL[60], "action": "historical", "ticker": "ZZZ"}])
    return panel.compact(x), a, s, pd.DataFrame(rows), panel.config()


def reasons(ends, lines):
    return ends.merge(lines[["sec", "symbol"]], on="sec").set_index("symbol")


def test_endings_by_every_reason_and_payments():
    n = len(CAL)
    wander = 10 + np.tile([0.0, 1.0], n)[:n]           # moving prices: no pattern of a deal
    fall = np.linspace(20, 3, 80)
    weak = np.r_[np.full(40, 10.0), np.tile([4.0, 4.8], 20)]
    frames = [line("BUY"), line("BK", END), line("REG", END), line("CASH", END), line("MIX", END), line("PICK", END),
              line("NOTERM", END), line("FAR", END), line("GONE", END), line("DARK", END), line("STILL", END),
              line("FINE", END, close=wander), line("BAD", END, close=fall), line("MEH", END, close=weak), line("ALIVE")]
    acts = [action("BK", "bankruptcyliquidation", 5), action("BK", "acquisitioncash", 10), action("REG", "regulatorydelisting"),
            action("REG", "voluntarydelisting"), action("CASH", "acquisitioncash", 10.5),
            action("MIX", "acquisitioncash", 4.0), action("MIX", "acquisitionstock", 0.7, "BUY"),
            action("PICK", "acquisitionelectcash", 11.0), action("PICK", "acquisitionelectstock", 0.9, "BUY"),
            action("NOTERM", "acquisitionby", 900), action("FAR", "acquisitioncash", 30.0),
            action("GONE", "acquisitionstock", 1.0, "NOWHERE"), action("DARK", "voluntarydelisting")]
    _, lines, ends, _ = panel.compute(*world(frames, acts))
    e = reasons(ends, lines)
    assert e.reason.to_dict() == {"BK": "bankruptcy", "REG": "regulatory", "CASH": "paid", "MIX": "paid", "PICK": "paid",
                                  "NOTERM": "deal_terms_unknown", "FAR": "paid", "GONE": "paid", "DARK": "voluntary",
                                  "STILL": "deal_pattern", "FINE": "good_standing", "BAD": "distress", "MEH": "unknown"}
    v = e.sharadar_reason_v1
    assert v["CASH"] == pytest.approx(0.05)
    assert v["MIX"] == pytest.approx(0.10)                  # 4 in cash and 0.7 shares of 10
    assert v["PICK"] == pytest.approx(-0.10)                # the lower of the two choices
    assert e.payment["FAR"] == "not_believed" and e.payment["GONE"] == "missing" and v["FAR"] == v["GONE"] == 0
    assert v["BK"] == v["REG"] == -0.55 and v["DARK"] == -0.30
    assert (e.sharadar_strict_v1["BK"], e.last_price["CASH"]) == (-1.0, 0)
    assert (e.book == CAL[80]).all()
    assert not lines.set_index("symbol").ended["ALIVE"]


def test_spike_is_known_a_day_late_and_marks():
    c = np.full(len(CAL), 10.0)
    c[20] = 25.0
    days, *_ = panel.compute(*world([line("S", close=c)]))
    spike = panel.config()["marks"]["spike"]["bit"]
    d = days[days.mark & spike > 0]
    assert list(d.date) == [CAL[20]] and list(d.known_on) == [CAL[21]]
    assert days.set_index("date").mark[CAL[20]] & 1
    cut = panel.compute(*world([line("S", close=c[:21], last=CAL[20])]))[0]
    assert not (cut.mark & spike).any()                     # on the day itself nobody knows


def test_primary_class_without_look_ahead():
    feb = (CAL >= "1998-02-01")
    a = line("A", volume=1000.0)
    b = line("B", volume=np.where(feb, 100000.0, 1.0))
    same = {"secfilings": "x?CIK=7"}
    days, lines, *_ = panel.compute(*world([a, b], meta={"A": same, "B": same}))
    sec = lines.set_index("symbol").sec
    p = days[days.primary].set_index("date").sec
    assert p.index.is_unique
    jan_end, turn = CAL[CAL <= "1998-01-31"][-1], CAL[CAL <= "1998-03-31"][-1]   # at February's end most of 63 sessions are still quiet
    assert (p[(p.index >= jan_end) & (p.index < turn)] == sec["A"]).all()
    assert (p[p.index >= turn] == sec["B"]).all()        # from the close at which it was decided
    cut = [line("A", CAL[70]), b[b.date <= CAL[70]]]
    early = panel.compute(*world(cut, meta={"A": same, "B": same}))[0]
    pd.testing.assert_series_equal(early.set_index(["sec", "date"]).primary,
                                   days[days.date <= CAL[70]].set_index(["sec", "date"]).primary)


def test_exchange_walked_back():
    acts = [action("X", "exchangefrom", date=CAL[30], contraname="NASDAQ"), action("X", "exchangeto", date=CAL[30], contraname="NYSE"),
            action("X", "exchangefrom", date=CAL[70], contraname="NYSE"), action("X", "exchangeto", date=CAL[70], contraname="OTC")]
    days, *_ = panel.compute(*world([line("X")], acts))
    x = days.set_index("date")
    assert [x.exch[CAL[k]] for k in (0, 29, 30, 69, 70)] == ["NASDAQ", "NASDAQ", "NYSE", "NYSE", "OTC"]
    otc = panel.config()["marks"]["otc"]["bit"]
    assert not x.mark[CAL[69]] & otc and x.mark[CAL[70]] & otc


def test_member_on_the_day_of_removal():
    sp = [(CAL[60], "historical", "IN"), (CAL[60], "historical", "OUT"), (CAL[80], "removed", "OUT"),
          (CAL[80], "added", "NEW"), (CAL[90], "historical", "IN"), (CAL[90], "historical", "NEW")]
    days, lines, _, counts = panel.compute(*world([line("IN"), line("OUT"), line("NEW")], sp=sp))
    sec = lines.set_index("symbol").sec
    m = days.set_index(["sec", "date"]).member
    assert m[sec["OUT"], CAL[79]] and not m[sec["OUT"], CAL[80]]
    assert not m[sec["NEW"], CAL[79]] and m[sec["NEW"], CAL[80]]
    assert m[sec["IN"]].all()
    assert all(q["only_ours"] == q["only_list"] == 0 for q in counts["quarter_lists"].values())


def test_reader_refuses_the_closed_years(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    with pytest.raises(ValueError):
        panel.load(["ret"], end="2022-01-03")


def test_units_are_flagged_and_never_primary():
    second = {"secfilings": "x?CIK=7", "category": "Domestic Common Stock Secondary Class"}
    frames = [line("SHR", volume=10.0), line("ABCU", volume=1e6), line("BIDU"), line("LONEU")]
    days, lines, *_ = panel.compute(*world(frames, meta={"SHR": {"secfilings": "x?CIK=7"}, "ABCU": second, "LONEU": {"category": second["category"]}}))
    lines = lines.set_index("symbol")
    assert lines.unit.to_dict() == {"SHR": False, "ABCU": True, "BIDU": False, "LONEU": True}
    p = days[days.primary].sec
    assert set(p) == {lines.sec["SHR"], lines.sec["BIDU"]}     # the little-traded share takes the unit's place
    acts = [action("XYZ", "spacunitseparation", other="XYZ.A")]
    _, more, *_ = panel.compute(*world([line("XYZ.A")], acts, meta={"XYZ.A": {"category": second["category"]}}))
    assert more.unit.all()                                     # found by the action, whatever the symbol


def test_a_quiet_deal_pattern_comes_before_distress():
    still = np.r_[np.full(60, 10.0), np.full(20, 0.5)]
    _, lines, ends, _ = panel.compute(*world([line("Q", END, close=still), line("ALIVE")]))
    assert reasons(ends, lines).reason["Q"] == "deal_pattern"


def test_last_data_day_is_a_month_end_only_by_the_calendar():
    def month_ends(last):
        cal = pd.bdate_range("1998-01-02", last).to_numpy().astype("datetime64[s]")
        return [str(cal[i].astype("datetime64[D]")) for i in panel.month_end_sessions(cal)]

    assert month_ends("1998-03-18") == ["1998-01-30", "1998-02-27"]
    assert month_ends("1998-03-31")[-1] == "1998-03-31"
    assert month_ends("1998-05-29")[-1] == "1998-05-29"       # the 30th and 31st are a weekend
    assert month_ends("2004-12-31")[-1] == "2004-12-31"
