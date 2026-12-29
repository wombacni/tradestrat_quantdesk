# ruff: noqa: E501
"""The rerun best_stock_d1 on made-up data. The store is an empty folder here, so a slip in the lock could not open real prices."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RELEASED = "docs/research/next-level/prereg/released.csv"
WORD = "June 2001 to 2014"


@pytest.fixture(scope="module")
def d1(tmp_path_factory):
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("QUANTDESK_STORE", str(tmp_path_factory.mktemp("no_store")))    # before the import: run.py reads it then
        for n in ("best_stock_run", "best_stock_rerun_d1"):
            mp.delitem(sys.modules, n, raising=False)
        spec = importlib.util.spec_from_file_location("best_stock_rerun_d1", ROOT / "scripts/research/best_stock/rerun_d1.py")
        sys.modules[spec.name] = m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        yield m
        for n in ("best_stock_run", "best_stock_rerun_d1"):
            sys.modules.pop(n, None)


def load(d1, u, ends=None):
    return d1.tables(u["rows"], u["ends"] if ends is None else ends, "sharadar_reason_v1", u["spy"], u["cash"])


def book(d1, mk, first="1998-08-01"):
    return d1.q.mean_book(mk, 6, 6, 3, pd.Timestamp(first), d1.END)[0]


# ---------------------------------------------------------------- the lock before path C
@pytest.fixture
def desk(d1, tmp_path, monkeypatch):
    """A repository of its own with the files of the run; every reader of data ends the test if it is reached."""
    root = tmp_path / "desk"

    def git(*a):
        return subprocess.run(["git", "-C", str(root), "-c", "user.name=x", "-c", "user.email=x@example.org", "-c", "commit.gpgsign=false", *a],
                              check=True, capture_output=True, text=True).stdout.strip()

    def commit(text="x"):
        git("add", "-A")
        git("commit", "-q", "--allow-empty", "-m", text)
        return git("rev-parse", "HEAD")

    def mark(c, by="head", name="best_stock_d1", save=True):
        f = root / RELEASED
        new = not f.exists()
        f.parent.mkdir(parents=True, exist_ok=True)
        with f.open("a") as h:
            h.write(("id,commit,time,by\n" if new else "") + f"{name},{c},2026-12-29T20:00:00Z,{by}\n")
        if save:
            commit("released")

    for f in d1.CFG["code"]:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / f, root / f)
    git("init", "-q")
    monkeypatch.setattr(d1, "ROOT", root)

    def reached(*a, **k):
        raise AssertionError("the lock let a reader of data through")

    for n in ("versions", "load_old", "load_new", "labels"):
        monkeypatch.setattr(d1, n, reached)
    return type("Desk", (), {"root": root, "git": staticmethod(git), "commit": staticmethod(commit), "mark": staticmethod(mark), "work": tmp_path / "work"})


def refused(d1, desk, *argv):
    with pytest.raises(SystemExit) as e:
        d1.main(["--work", str(desk.work), "new", *argv])
    assert str(e.value).startswith("REFUSED"), e.value
    return str(e.value)


def test_new_refuses_without_a_commit_or_with_an_unknown_one(d1, desk):
    desk.mark(desk.commit())
    assert "--released" in refused(d1, desk)
    for c in ("0123456789", "nonsense", "HEAD"):
        assert "no commit" in refused(d1, desk, "--released", c)


def test_a_save_is_no_release(d1, desk):
    c = desk.commit("a save")
    assert "has not released" in refused(d1, desk, "--released", c)              # no table at all
    desk.mark(c, save=False)
    assert "has not released" in refused(d1, desk, "--released", c)              # a line nobody committed
    (desk.root / RELEASED).unlink()
    desk.mark(c, name="another_test")
    assert "has not released" in refused(d1, desk, "--released", c)
    desk.mark(c, by="")
    assert "has not released" in refused(d1, desk, "--released", c)
    desk.mark(c)
    with pytest.raises(AssertionError, match="let a reader"):                     # only now it goes on
        d1.main(["--work", str(desk.work), "new", "--released", c])
    d = desk.commit("later")
    assert "has not released" in refused(d1, desk, "--released", d)              # the mark is for one commit
    desk.mark(d)
    assert "has not released" in refused(d1, desk, "--released", c)              # the latest line counts


def test_new_refuses_other_code_or_settings(d1, desk):
    c = desk.commit()
    desk.mark(c)
    for f in d1.CFG["code"]:
        old = (desk.root / f).read_text()
        (desk.root / f).write_text(old + "\n")
        assert "differs" in refused(d1, desk, "--released", c)
        desk.commit("changed")                                                    # committed or not is the same
        assert "differs" in refused(d1, desk, "--released", c)
        (desk.root / f).write_text(old)
        desk.commit("back")
    assert d1.released(c) == c
    desk.git("checkout", "-q", "--orphan", "other")
    desk.commit("another line")
    assert "not part of the branch" in refused(d1, desk, "--released", c)


def test_new_refuses_another_plan(d1, desk, monkeypatch):
    c = desk.commit()
    desk.mark(c)
    assert d1.released(c) == c
    with monkeypatch.context() as mp:
        mp.setitem(d1.CFG, "plan_sha256", "0" * 64)
        assert "frozen plan" in refused(d1, desk, "--released", c)
    folder = desk.root / "docs/research/next-level/prereg"                        # the text was touched after the freeze
    shutil.copytree(ROOT / "docs/research/next-level/prereg", folder, dirs_exist_ok=True)
    (folder / "released.csv").write_text(f"id,commit,time,by\nbest_stock_d1,{c},2026-12-29T20:00:00Z,head\n")
    desk.commit("plans")
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(desk.root))
    assert d1.released(c) == c
    plan = folder / "best_stock_d1.md"
    plan.write_text(plan.read_text() + "\nOne more word.\n")
    assert "changed after it was frozen" in refused(d1, desk, "--released", c)


def test_path_c_is_opened_once(d1, desk, monkeypatch, tmp_path):
    c = desk.commit()
    desk.mark(c)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    out = tmp_path / "store" / d1.CFG["folders"]["new"]
    out.mkdir(parents=True)
    assert "did not finish" in refused(d1, desk, "--released", c)
    (out / "finished.json").write_text("{}")
    assert "opened once" in refused(d1, desk, "--released", c)


def test_a_closed_place_gives_no_return(d1):
    u = d1.made_up(10, 9)
    s = u["spy"].pct_change()
    p = d1.Place("C", d1.q.Market(d1.direct(u)), "1998-08-01", s, s * 0, "x", open=False, tables=d1.direct(u))
    for f in (p.record, p.parts, p.starts, lambda: p.record_at(lambda d: 0.0), lambda: p.depot(pd.Timestamp("2001-06-04"), d1.END)):
        with pytest.raises(PermissionError):
            f()
    b = d1.Place("B", p.mk, "2001-01-01", s, s * 0, "x")
    with pytest.raises(PermissionError):                                          # what is made of a closed place is closed
        d1.cut_to(p, b).record()


def test_new_runs_to_the_end_on_made_up_prices(d1, desk, monkeypatch, tmp_path, capsys):
    """The whole command with only its readers replaced: the stop, tables, word, conditions, rows, files, and the refusal of a second run."""
    c = desk.commit()
    desk.mark(c)
    w = d1.dress(60, 45, 13)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setattr(d1, "versions", lambda: None)
    monkeypatch.setattr(d1, "load_old", lambda: (w["b"], w["bm"]))
    monkeypatch.setattr(d1, "load_new", lambda released=False: w["c"])
    monkeypatch.setattr(d1, "labels", lambda: (lambda n: f"line {n}", w["u"]["ends"]))
    monkeypatch.setattr(d1, "recorded", lambda: {"later": {"sharpe": 0.84, "alpha": 0.28, "beats SPY": True}})
    out, argv = tmp_path / "store" / d1.CFG["folders"]["new"], ["--work", str(desk.work), "new", "--released", c]
    n = sum(map(len, d1.picks(w["c"].mk).values()))
    monkeypatch.setitem(d1.CFG["checks"]["endings"], "picks", n)

    def never(*a, **k):
        raise AssertionError("a return was computed before the stop")

    with monkeypatch.context() as mp:                                             # a doubtful day in either path, or other picks, stops before any return
        mp.setattr(d1.Place, "record", never)
        mp.setattr(d1.Place, "parts", never)
        for name in ("C", "C cut"):
            mp.setattr(d1, "doubtful", lambda p, name=name: int(p.name == name))
            with pytest.raises(SystemExit, match="STOPPED"):
                d1.main(argv)
        mp.setattr(d1, "doubtful", lambda p: 0)
        mp.setitem(d1.CFG["checks"]["endings"], "picks", n + 1)
        with pytest.raises(SystemExit, match="STOPPED"):
            d1.main(argv)
    assert not out.exists()
    monkeypatch.setattr(d1, "doubtful", lambda p: 0)
    assert d1.main(argv) == 0
    text, res = capsys.readouterr().out, json.loads((desk.work / "new.json").read_text())
    e = res["d"]
    assert res["word"] == d1.word(e["d"], e["lo"], e["hi"]) and res["word"] in text and res["code"] == c
    assert e["d"] == pytest.approx(d1.difference(d1.span(w["c"].record(), WORD), d1.span(w["bm"].record(), WORD))["d"], abs=1e-15)
    assert "in 41 of 100 cases, -1.0 or lower in 59" in text and "in return a year:" in text and "in Sharpe ratio, on which P4 and P5 rest:" in text
    rows = pd.read_csv(desk.work / "rows.csv")
    assert len(rows) == res["rows"] and len(rows) + 24 <= d1.CFG["rows_at_most"] and not rows.duplicated(["params", "period"]).any()
    assert set(rows.purpose) == {"robustness"} and set(rows.candidate) == {"best_stock_d1"} and {json.loads(x)["path"] for x in rows.params} == {"C", "C cut"}
    assert {p.name for p in out.iterdir()} == {"new_daily.parquet", "finished.json"}
    assert "opened once" in refused(d1, desk, "--released", c)


def test_the_doubtful_days_of_a_place_are_found(d1, monkeypatch):
    """`doubtful` reads the marks of the place it is given: a mark in the half year of a pick, on its fill day, no volume or no row at the fill."""
    import r03_wide

    u = d1.made_up(12, 15, ends=0.0)
    s = u["spy"].pct_change()
    p = d1.Place("C cut", d1.q.Market(load(d1, u)), "2001-01-01", s, s * 0, "x", open=False)
    m, ks = next(iter(d1.picks(p.mk).items()))
    t = p.mk.ends[m]

    touch = []

    class Marks:
        def __init__(self, secs, need):
            self.days, self.mark, self.row = p.mk.days, np.zeros(p.mk.px.shape, np.uint8), np.ones(p.mk.px.shape, bool)
            touch[-1](self)

    monkeypatch.setattr(r03_wide, "Wide", Marks)
    other = next(k for k in range(12) if k not in ks)
    for want, change in ((0, lambda x: None), (1, lambda x: x.mark.__setitem__((t - 3, ks[0]), r03_wide.JUMP)), (1, lambda x: x.mark.__setitem__((t + 1, ks[1]), r03_wide.NOVOL)),
                         (1, lambda x: x.row.__setitem__((t + 1, ks[2]), False)), (0, lambda x: x.mark.__setitem__((p.mk.ends[m - 6], ks[0]), r03_wide.JUMP)),
                         (0, lambda x: x.mark.__setitem__((t + 1, other), r03_wide.NOVOL)), (0, lambda x: x.mark.__setitem__((t - 3, ks[0]), r03_wide.NOVOL))):
        touch.append(change)
        got = d1.doubtful(p)
        assert got == want if want == 0 else got >= want


# ---------------------------------------------------------------- path C's own loader
def test_the_loader_gives_what_the_old_code_makes_of_the_true_levels(d1):
    u = d1.made_up(50, 3, members=30, holes=0.002)
    assert np.isnan(u["level"][:, ~u["gone"]]).any()                              # there are holes
    a, b = d1.q.Market(load(d1, u)), d1.q.Market(d1.direct(u))
    assert np.array_equal(a.real, b.real) and np.array_equal(a.member, b.member) and d1.picks(a) == d1.picks(b)
    assert (book(d1, a) - book(d1, b)).abs().max() < 1e-9


def test_a_return_is_taken_over_the_hole_and_the_last_price_stands_in_it(d1):
    days = pd.DatetimeIndex(["2001-01-02", "2001-01-03", "2001-01-04", "2001-01-05"])
    rows = pd.DataFrame({"date": days[[0, 1, 3, 0, 1, 2, 3]], "sec": [7, 7, 7, 8, 8, 8, 8], "ret": [np.nan, 0.1, 0.2, np.nan, 0, 0, 0], "member": True})
    one = pd.Series(1.0, days)
    d = d1.tables(rows, pd.DataFrame({"sec": [], "t": []}), "t", one, one)
    assert d["close"]["7"].to_numpy() == pytest.approx([1, 1.1, np.nan, 1.32], nan_ok=True)
    assert d1.q.Market(d).px[:, 0] == pytest.approx([1, 1.1, 1.1, 1.32]) and not d["member"]["7"].iloc[2]


def test_a_planted_ending_is_booked_in_full_and_keys_are_text(d1):
    u = d1.made_up(30, 4, ends=0.8, planted=-0.55)
    d = load(d1, u)
    assert all(type(k) is str for k in d["paid"]) and all(isinstance(n, str) for n in d["close"].columns)
    mk = d1.q.Market(d)
    for k in np.flatnonzero(u["gone"]):
        assert mk.px[u["last"][k] + 1, k] / mk.px[u["last"][k], k] == pytest.approx(0.45, abs=1e-12)
    with pytest.raises(KeyError):                                                 # an ending without an entry stops, it is no 0%
        load(d1, u, u["ends"].iloc[1:])
    silent = d1.q.Market({**d, "paid": {int(k): v for k, v in d["paid"].items()}})   # what the text keys protect from
    k = int(np.flatnonzero(u["gone"])[0])
    assert silent.px[u["last"][k] + 1, k] == silent.px[u["last"][k], k]


def test_no_day_after_2021_and_no_spy_without_a_price(d1):
    u = d1.made_up(5, 5)
    late = pd.DataFrame({"date": [pd.Timestamp("2022-01-03")], "sec": [u["rows"].sec.iloc[0]], "ret": [0.0], "member": [True]})
    with pytest.raises(ValueError, match="after 2021"):
        d1.tables(pd.concat([u["rows"], late]), u["ends"], "sharadar_reason_v1", u["spy"], u["cash"])
    with pytest.raises(ValueError, match="SPY"):
        d1.tables(u["rows"], u["ends"], "sharadar_reason_v1", u["spy"].iloc[1:], u["cash"])


def test_no_choice_looks_ahead(d1):
    u = d1.made_up(30, 8, members=20)
    assert d1.moved(load(d1, u), 1)[0] == 0


# ---------------------------------------------------------------- words, conditions, figures
@pytest.mark.parametrize("d, lo, hi, says", [
    (-0.01, -0.02, -1e-12, "flattered"), (-0.01, -0.02, 0.0, "lower, not separable from chance"), (-0.05, -0.1, 0.01, "lower, not separable from chance"),
    (-0.00999999, -0.02, -0.001, "no sign of flattery"), (0.0, -0.1, 0.1, "no sign of flattery"), (0.00999999, 0.001, 0.02, "no sign of flattery"),
    (0.01, 0.0, 0.1, "higher, not separable from chance"), (0.01, 1e-12, 0.1, "understated")])
def test_the_words_at_their_edges(d1, d, lo, hi, says):
    assert d1.word(d, lo, hi) == says


def test_the_conditions_at_their_edges(d1):
    later = {"sharpe": 0.84, "alpha": 0.28, "beats SPY": True}

    def f(sharpe, spy, alpha=0.01):
        return {"sharpe": sharpe, "SPY sharpe": spy, "alpha": alpha}

    assert d1.conditions(f(0.5, 0.5), f(0.1, 0.1), later) == {"P2": True, "P4": True, "P5": True}
    assert d1.conditions(f(0.5, 0.500001), f(0.1, 0.100001), later) == {"P2": True, "P4": False, "P5": False}
    assert d1.conditions(f(0.5, 0.4, 0.0), f(0.0, -0.1), later) == {"P2": True, "P4": False, "P5": False}
    assert d1.conditions(f(0.0, -0.1), f(0.1, 0.0), later)["P2"] is False
    assert d1.conditions(f(1.68, 0.1), f(0.1, 0.0), later)["P2"] is True
    assert d1.conditions(f(1.69, 0.1), f(0.1, 0.0), later)["P2"] is False
    assert d1.conditions(f(0.5, 0.4), f(0.1, 0.0), later | {"beats SPY": False})["P4"] is False


def test_a_dearer_cost_turns_the_lead_in_return_and_in_sharpe_ratio_apart(d1):
    def f(ret, sharpe):
        return {"return": ret, "SPY return": 0.10, "sharpe": sharpe, "SPY sharpe": 0.40}

    names = list(d1.CFG["spans"])
    got = {("C", n, "record", c): f(0.12, 0.50) for n in names for c in (d1.RATE, "period")}
    assert d1.turned(got, "return") == d1.turned(got, "sharpe") == []
    got["C", names[1], "record", "period"] = f(0.11, 0.39)                        # still ahead in return, behind in Sharpe ratio
    got["C", names[2], "record", "period"] = f(0.09, 0.45)
    assert d1.turned(got, "sharpe") == [names[1]] and d1.turned(got, "return") == [names[2]]


def test_the_later_years_are_the_records(d1):
    r = d1.recorded()
    assert (r["sharpe"], r["alpha"], r["beta"]) == pytest.approx((0.5603786598, 0.0634548250, 1.2239133274), abs=1e-9)
    assert r["later"]["sharpe"] == pytest.approx(0.8368587, abs=1e-6) and r["later"]["alpha"] > 0 and r["later"]["beats SPY"] is True


def test_every_span_begins_and_ends_on_the_day_of_the_plan(d1):
    mk = d1.q.Market(d1.direct(d1.made_up(30, 6)))
    for path, first in d1.CFG["first"].items():
        r = book(d1, mk, first)
        assert r.index[0] == d1.first_day(mk, first) == pd.Timestamp("1999-01-05" if path == "new" else "2001-06-04")
        for name in d1.CFG["spans"] if path == "new" else d1.CFG["old_spans"]:
            assert [str(d.date()) for d in d1.span(r, name).index[[0, -1]]] == d1.CFG["spans"][name]
    with pytest.raises(ValueError):
        d1.span(r.iloc[1:], WORD)
    with pytest.raises(ValueError):
        d1.span(r.where(r.index != "2005-03-01"), WORD)


def test_a_cut_of_the_long_run_is_the_short_run(d1):
    mk = d1.q.Market(d1.direct(d1.made_up(40, 7)))
    short, long = book(d1, mk, "2001-01-01"), book(d1, mk)
    assert (short - long.loc[short.index[0] :]).abs().max() < 1e-12


def test_the_cost_goes_by_the_day_of_the_fill(d1):
    r = d1.period_rate
    assert [r(x) for x in ("1999-01-04", "2001-03-30", "2001-04-02", "2005-12-30", "2006-01-03", "2015-12-31", "2016-01-04", "2021-12-01")] == [0.004, 0.004, 0.0018, 0.0018, 0.0008, 0.0008, 0.0007, 0.0007]
    u = d1.made_up(40, 7)
    s = u["spy"].pct_change()
    p = d1.Place("x", d1.q.Market(d1.direct(u)), "1998-08-01", s, s * 0, "made-up")
    assert (p.record_at(lambda day: 1e-3) - p.record(1e-3)).abs().max() < 1e-12    # one cost all the time: run.py's own figure
    free, dear = p.record_at(lambda day: 0.0), p.record_at(lambda day: 0.01 if day >= pd.Timestamp("2010-01-01") else 0.0)
    gap = (free - dear).abs()
    fills = {x[0] for _, log, _ in p.parts() for x in log if x[0] >= pd.Timestamp("2010-01-01")}
    assert gap.loc[:"2009-12-31"].max() < 1e-12 and set(gap[gap > 1e-6].index) == fills


def test_the_depot_form_sells_and_buys_the_whole_part(d1):
    u = d1.made_up(3, 14, ends=0.0)                                               # three names: the same three for ever, a full sale and purchase all the same
    s = u["spy"].pct_change()
    p = d1.Place("x", d1.q.Market(d1.direct(u)), "1998-08-01", s, s * 0, "made-up")
    a, b = pd.Timestamp("2010-01-05"), pd.Timestamp("2010-01-29")
    assert (p.depot(a, b, 0.0) - p.depot(a, b, 0.001)).abs().max() < 1e-12       # no renewal in these days
    a = pd.Timestamp("2010-01-04")
    gap = p.depot(a, b, 0.0) - p.depot(a, b, 0.001)
    assert (gap.abs() > 1e-5).sum() == 1 and gap.iloc[0] == pytest.approx(0.002 / 6, rel=0.2)    # one part of six, twice the cost


def test_the_difference_and_its_interval(d1):
    days = d1.sessions("2001-06-04", "2014-12-31")
    x = pd.Series(np.random.default_rng(1).normal(0, 0.01, len(days)), days)
    e = d1.difference(x, x)
    assert e["d"] == e["lo"] == e["hi"] == 0
    a, b = pd.Series(1.10 ** (1 / 252) - 1, days), pd.Series(1.07 ** (1 / 252) - 1, days)
    assert d1.difference(a, b)["d"] == pytest.approx(0.03, abs=1e-12)            # 10% less 7% a year, compounded
    y = np.expm1(np.log1p(x) + 0.02 / 252)
    e = d1.difference(y, x)
    assert 0 < e["lo"] < e["d"] < e["hi"] and e == d1.difference(y, x)
    assert e["d"] == pytest.approx((1 + d1.figures(x, x, x * 0)["return"]) * np.expm1(0.02), rel=1e-9)
    with pytest.raises(ValueError):
        d1.difference(x, x.iloc[1:])
