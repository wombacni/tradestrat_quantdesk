# ruff: noqa: E501, E731
"""momentum-r10: the mends, the choice of prices, the word and the lock, on made-up data only."""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts/research/center/momentum"))
pytest.importorskip("pyarrow")
import os

os.environ.setdefault("QUANTDESK_STORE", "/nowhere")
B, lock, R = (pytest.importorskip(n) for n in ("r10_build", "r10_lock", "r10_read"))
T = pd.Timestamp


def calendar(rows):
    return pd.DataFrame(rows, columns=["cik", "ticker", "ticker_confidence", "form", "session", "first_tradeable_session", "announced_at"])


ROWS = [("9", "NEW", "as_of", "8-K", "pre_market", "2023-05-03", "2023-05-03T11:00:00Z"),        # the company under its later letters
        ("7", "OLD", "as_of", "8-K", "pre_market", "2023-05-04", "2023-05-04T11:00:00Z"),        # another firm took the old letters
        ("9", "OLD", "as_of", "8-K", "pre_market", "2021-05-05", "2021-05-05T11:00:00Z"),
        ("9", "NEW", "as_of", "8-K/A", "pre_market", "2023-05-09", "2023-05-09T11:00:00Z"),       # amended
        ("9", "NEW", "as_of", "8-K", "pre_market", "2023-05-10", "2023-05-10T13:28:00Z")]        # 9:28 in New York: too late


def test_a_renamed_company_keeps_its_results_and_a_reused_ticker_brings_none():
    symbols = pd.DataFrame([("NEW", "OLD", T("2016-01-01"), T("2022-06-01")), ("NEW", "NEW", T("2022-06-01"), pd.Timestamp.max)], columns=["label", "symbol", "a", "b"])
    member = pd.DataFrame({"date": [T("2021-05-05"), T("2023-05-03"), T("2023-05-04")], "label": "NEW"})
    lists = pd.DataFrame({"date": [T("2020-01-01")], "label": ["NEW"], "cik": ["1"]})              # a dead predecessor
    n = B.numbers(member, lists, pd.DataFrame({"cik": ["3"], "primary_ticker": ["NEW"]}), calendar(ROWS), symbols)
    assert n.cik.tolist() == ["0000000009"] * 3


def test_results_known_in_time_and_amended_filings_out():
    days = pd.bdate_range("2023-05-01", "2023-05-12").astype("datetime64[ns]")
    k = pd.DataFrame({"cik": ["5", "5", "5", "5"], "item_code": ["2.02", "2.02", "2.02", "8.01"], "is_amendment": [False, True, False, False],
                      "accepted_at": ["2023-05-08T20:05:00Z", "2023-05-10T20:05:00Z", "2023-05-11T13:25:00Z", "2023-05-01T20:05:00Z"]})      # 16:05; amended; 9:25, after 9:20
    r = B.results(days, calendar(ROWS), k)
    assert set(zip(r.cik.str.lstrip("0"), r.date.dt.strftime("%m-%d"), strict=True)) & {("9", "05-03"), ("9", "05-09"), ("9", "05-10"), ("5", "05-09"), ("5", "05-11"), ("5", "05-02")} == {("9", "05-03"), ("5", "05-09")}


def test_another_source_counts_only_with_our_close_of_the_day_before():
    z = pd.DataFrame({"date": T("2023-05-03"), "label": ["AAA", "BBB", "CCC"], "cik": ["1", "2", None], "yc": [100.0, 50.0, 20.0]})
    lines = pd.DataFrame({"date": T("2023-05-03"), "ticker": ["XXX", "AAA", "BBB", "CCC"], "cik": ["1", "8", "2", "4"], "before": [100.5, 40.0, 52.0, 20.0], "bought": [1.0, 2.0, 3.0, 4.0]})
    s = B.same_company(z, lines, .02)
    assert s.bought.tolist()[0] == 1.0 and np.isnan(s.bought[1]) and s.bought[2] == 4.0             # by number, not by letters; 4% off: none; letters when no number


def test_price_order_and_deduction():
    z = pd.DataFrame({"exch": ["NYSE", "Nasdaq", "Nasdaq", None], "exchange_px": [np.nan, 10.0, np.nan, np.nan], "bought_px": [5.0, 11.0, np.nan, 7.0], "first_bar_px": [6.0, 12.0, 8.0, 7.5],
                      "exchange_close": [np.nan, 9.0, np.nan, np.nan], "daily_close": [4.0, 9.5, 7.0, 6.0]})
    c = B.choose(z)
    assert c.source.tolist() == ["bought", "exchange", "first_bar", "bought"] and c.opening.tolist() == [5.0, 10.0, 8.0, 7.0] and c.closing.tolist() == [4.0, 9.0, 7.0, 6.0]
    assert B.deduction(c).tolist() == [20.0, 0.0, 13.0, 20.0]                                         # unknown exchange pays the dearest


def world(fall, seed=2, days=300, shares=60):
    g = np.random.default_rng(seed)
    d = pd.bdate_range("2017-02-01", periods=days)
    z = pd.DataFrame({"date": np.repeat(d, shares), "label": np.tile([f"MU.{i}" for i in range(shares)], days), "grp": 1, "sig": .02, "usual": 1e9, "yc": 50.0, "third": 1, "r201": False, "late_exit": False})
    hit = g.random(len(z)) < 1 / 30
    z["g"], z["share"], z["res"] = np.where(hit, -2.0, .1), np.where(hit, .05, .001), hit
    z["gap"], z["opening"], z["source"], z["exchange"] = z.g * z.sig, 50.0, "bought", "NYSE"
    z["closing"] = 50 * (1 + g.normal(0, .02, len(z)) - np.where(hit, fall, 0))
    return z, d


def test_deduction_and_cost_come_off_and_the_account_pays_them():
    z, d = world(.01)
    x = R.table(z)
    assert np.allclose(x.lead - x.net, 27) and np.allclose(x.lead - x.net2, 34)
    n = x.groupby("date").raw.transform("size").clip(lower=10)
    assert R.daily(x, d)[0].sum() == pytest.approx(((x.raw - 27) / 1e4 / n).sum()) and R.daily(x, d)[1].max() <= 1 + 1e-12


def test_the_words():
    r = lambda c, d: {"cases": (c, 10.0), "days": (d, 10.0)}
    up, down = {"end": 1.2}, {"end": .99}
    assert R.word(r(20, 17), up) == "CONFIRMED" and R.word(r(20, 16), up) == "NOT SHOWN" and R.word(r(-1, 5), up) == "NOT SHOWN"
    assert R.word(r(0, -1), up) == "AGAINST" and R.word(r(20, 17), down) == "AGAINST"


def test_ratio_is_strict_when_nothing_is_earned_on_cash():
    d = pd.bdate_range("2023-01-02", periods=252)
    v, rf, spy = pd.Series(np.tile([.002, -.001], 126), d), pd.Series(.0002, d), pd.Series(np.tile([.01, -.009, .003], 84), d)
    m = R.money(v, rf, spy)
    assert m["ratio"] < m["ratio_zero"] and m["over_bills"] == pytest.approx(252 * (.0005 - .0002))


class Git:
    def __init__(self, text="", code=0):
        self.stdout, self.returncode = text, code


def answers(book, reads, changed="", ancestor=0, missing=0, untracked=""):
    def git(*a):
        if a[0] == "rev-parse":
            return Git(a[-1].split("^")[0].ljust(40, "0"))
        if a[0] == "merge-base":
            return Git(code=ancestor)
        if a[0] == "cat-file":
            return Git(code=missing)
        if a[0] == "show":
            return Git(book if lock.BOOK in a[1] else reads)
        return Git(untracked if a[0] == "status" else changed)
    return git


def test_the_lock_opens_only_when_everything_holds(monkeypatch):
    c = "abcdef1"
    book = f"id,commit,time,by\n{lock.ID},{c},t,head\n"
    head = "timestamp,id,kind,dataset,period,hash,commit,reader,earlier_reads_by_others\n"
    reads = head + f"t,{lock.ID},locked,d,p,HASH,{c},checker,0\n"
    monkeypatch.setattr(lock, "frozen", lambda: "HASH")
    monkeypatch.setattr(lock, "git", answers(book, reads))
    assert lock.allowed(c)
    lock.require(c)
    for b, r, ch, an in ((book.replace("head", ""), reads, "", 0), (book.replace(c, "1234567"), reads, "", 0), ("id,commit,time,by\n", reads, "", 0), (book, head, "", 0), (book, reads.replace("HASH", "OTHER"), "", 0), (book, reads, "r10_read.py", 0), (book, reads, "", 1)):
        monkeypatch.setattr(lock, "git", answers(b, r, ch, an))
        assert not lock.allowed(c)
        with pytest.raises(SystemExit, match="REFUSED"):
            lock.require(c)
    for kw in (dict(missing=1), dict(untracked="?? r10_read.py")):
        monkeypatch.setattr(lock, "git", answers(book, reads, **kw))
        assert not lock.allowed(c)
    monkeypatch.setattr(lock, "git", answers(book, reads))
    assert not lock.allowed(None) and not lock.allowed("")
    monkeypatch.setattr(lock, "frozen", lambda: (_ for _ in ()).throw(ValueError("not frozen")))
    assert not lock.allowed(c)


def test_without_the_word_no_price_of_the_later_day_is_loaded(monkeypatch, tmp_path):
    for p, d in (("ext/sharadar/clean/stocks.parquet", {"ticker": "AAA", "date": pd.bdate_range("2022-01-03", periods=3), "open": 1.0, "close": 1.0, "closeunadj": 1.0}),
                 ("ext/sharadar/clean/tickers.parquet", {"table": ["stocks"], "ticker": "AAA", "exchange": "NYSE", "secfilings": "x?CIK=1"}),
                 ("ext/databento/crosses.parquet", {"date": pd.bdate_range("2022-01-03", periods=3), "ticker": "AAA", "open_cross": 1.0, "close_cross": 1.0, "official": True})):
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(d).to_parquet(tmp_path / p, index=False)
    monkeypatch.setattr(B, "S", tmp_path)
    monkeypatch.setattr(lock, "why_not", lambda w: "" if w == "yes" else "closed")
    assert not {"bought", "open", "close"} & set(B.bought("later")) and not {"open_cross", "close_cross"} & set(B.crosses("later"))
    assert "bought" in B.bought("later", "yes") and "open_cross" in B.crosses("later", "yes")
    z = pd.DataFrame({"date": [T("2022-01-04")]})
    with pytest.raises(SystemExit, match="REFUSED"):
        B.prices("later", z)
    monkeypatch.setattr(B, "SPAN", {"old": (T("2017-02-01"), T("2022-01-05"))})                    # the name of the window is no key
    assert "bought" not in B.bought("old") and "open_cross" not in B.crosses("old")
    for do in (lambda: B.prices("old", z), lambda: B._first_bar(("AAA", T("2017-02-01"), T("2022-01-05"), None))):
        with pytest.raises(SystemExit, match="REFUSED"):
            do()


def test_the_lock_in_a_real_repository(monkeypatch, tmp_path):
    run = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True).stdout.strip()
    run("init", "-q")
    monkeypatch.setattr(lock, "ROOT", tmp_path)
    monkeypatch.setattr(lock, "frozen", lambda: "HASH")
    monkeypatch.setattr(lock, "CODE", ["a.py", "deep"])

    def put(name, text):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text(text)

    def enter(commit):
        put(lock.BOOK, f"id,commit,time,by\n{lock.ID},{commit},t,head\n")
        put(lock.READS, f"timestamp,id,kind,dataset,period,hash,commit,reader,earlier_reads_by_others\nt,{lock.ID},locked,d,p,HASH,{commit},checker,0\n")
        run("add", lock.BOOK, lock.READS)
        run("commit", "-qm", "entered")

    put("plan.md", "plan")
    run("add", "plan.md")
    run("commit", "-qm", "plan only")
    empty = run("rev-parse", "HEAD")
    put("a.py", "1")
    put("deep/b.py", "1")
    enter(empty)
    assert "does not hold" in lock.why_not(empty)                                                 # programs lie there, untracked: the hole the skeptic found
    run("add", "a.py", "deep")
    run("commit", "-qm", "code")
    whole = run("rev-parse", "HEAD")
    assert lock.why_not(whole)
    enter(whole)
    assert lock.why_not(whole) == ""
    put("a.py", "2")
    assert "not the released" in lock.why_not(whole)
    put("a.py", "1")
    put("deep/c.py", "new")
    assert "not the released" in lock.why_not(whole)
    (tmp_path / "deep/c.py").unlink()
    assert lock.why_not(whole) == ""


def test_the_read_stops_on_another_list_saves_before_it_prints_and_runs_once(monkeypatch, tmp_path, capsys):
    z, d = world(.01)
    for k in ("bought_px", "exchange_px"):
        z[k] = z.opening
    monkeypatch.setattr(lock, "require", lambda w: None)
    monkeypatch.setattr(B, "OUT", tmp_path)
    monkeypatch.setattr(R, "NOTES", tmp_path)
    monkeypatch.setattr(B, "frame", lambda w: z)
    monkeypatch.setattr(B, "prices", lambda *a, **k: z)
    monkeypatch.setattr(R, "market", lambda days: (pd.Series(1e-5, days), pd.Series(np.random.default_rng(0).normal(0, .01, len(days)), days)))
    before = R.money(R.daily(R.table(z), d)[0], *R.market(d))
    (tmp_path / "earlier.json").write_text(json.dumps(before))
    monkeypatch.setitem(B.CFG, "earlier_ratio", before["ratio"])
    monkeypatch.setitem(B.CFG, "cases_later", [1, 1, "x"])
    with pytest.raises(SystemExit, match="STOPPED before any price"):
        R.read("c")
    assert not (tmp_path / "later_result.json").exists()
    monkeypatch.setitem(B.CFG, "cases_later", list(B.fingerprint(z[R.groups(z)["case"]])))
    good = pd.DataFrame.to_parquet
    monkeypatch.setattr(pd.DataFrame, "to_parquet", lambda *a, **k: (_ for _ in ()).throw(OSError("full")))
    with pytest.raises(OSError):
        R.read("c")
    assert "HEADLINE" not in capsys.readouterr().out and "word" in json.loads((tmp_path / "later_result.json").read_text())      # figures are in the file, none on the screen
    monkeypatch.setattr(pd.DataFrame, "to_parquet", good)
    with pytest.raises(SystemExit, match="once"):
        R.read("c")
    (tmp_path / "later_result.json").unlink()
    R.read("c")
    out = capsys.readouterr().out
    assert "WORD: CONFIRMED" in out and "cases without a price, not in the figures: 0" in out
