import pickle
from datetime import date

import numpy as np
import pandas as pd
import pytest
from bench import guard, prereg
from bench.panel import Panel, PanelError, synthetic_panel
from conftest import git

DAYS = pd.bdate_range("2000-01-03", "2021-12-31")


def _prices(cols=("SPY", "TLT"), index=DAYS, seed=0):
    rng = np.random.default_rng(seed)
    steps = rng.normal(0.0002, 0.01, size=(len(index), len(cols)))
    return pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), index=index, columns=list(cols))


class Loader:
    """A careless loader: it always returns everything, whatever end was asked for."""

    def __init__(self, extra=None, fail=False):
        self.calls, self.extra, self.fail = [], extra, fail

    def __call__(self, start, end):
        self.calls.append((start, end))
        if self.fail:
            raise OSError("disk gone")
        prices = _prices()
        out = {"prices": prices, "rf": pd.Series(0.0001, index=DAYS)}
        if self.extra is not None:
            out["extra"] = self.extra
        return out


def _with_value(prices, value):
    out = prices.copy()
    out.iloc[3, 0] = value
    return out


# ----------------------------------------------------------------------------- panel
def test_synthetic_panel_defaults_and_probe_copy():
    p = synthetic_panel(_prices(("SYN1", "SYN2")))
    assert (p.kind, p.dataset, p.candidate) == ("synthetic", "synthetic", None)
    assert (p.eval_start, p.eval_end) == (DAYS[0], DAYS[-1])
    assert (p.rf == 0).all()
    probe = p.with_prices(p.prices * 2)
    assert probe.kind == "probe" and probe.prices.iloc[0, 0] == 2 * p.prices.iloc[0, 0]
    assert pickle.loads(pickle.dumps(p)).prices.equals(p.prices)


def test_panel_copies_its_inputs():
    prices = _prices(("SYN1",))
    frame = pd.DataFrame({"v": 1.0}, index=DAYS)
    p = synthetic_panel(prices, extra={"f": frame})
    prices.iloc[0, 0] = 1e9
    frame.iloc[0, 0] = 1e9
    assert p.prices.iloc[0, 0] != 1e9 and p.extra["f"].iloc[0, 0] == 1.0


@pytest.mark.parametrize("break_it, message", [
    (lambda p: p.rename(columns={"SYN1": "SPY"}), "must start with 'SYN'"),
    (lambda p: p.iloc[::-1], "sorted and unique"),
    (lambda p: pd.concat([p, p.iloc[-1:]]), "sorted and unique"),
    (lambda p: _with_value(p, 0.0), "positive or NaN"),
    (lambda p: _with_value(p, np.inf), "positive or NaN"),
    (lambda p: p.reset_index(drop=True), "DatetimeIndex"),
])
def test_bad_prices_are_refused(break_it, message):
    with pytest.raises(PanelError, match=message):
        synthetic_panel(break_it(_prices(("SYN1",))))


def test_nan_prices_are_allowed():
    prices = _prices(("SYN1",))
    prices.iloc[:5] = np.nan
    synthetic_panel(prices)


def test_rf_must_be_complete_and_daily():
    prices = _prices(("SYN1",))
    with pytest.raises(PanelError, match="exactly the price dates"):
        synthetic_panel(prices, rf=pd.Series(0.0, index=DAYS[1:]))
    with pytest.raises(PanelError, match="complete"):
        synthetic_panel(prices, rf=pd.Series(np.nan, index=DAYS))
    with pytest.raises(PanelError, match="annualised"):
        synthetic_panel(prices, rf=pd.Series(0.05, index=DAYS))


@pytest.mark.parametrize("extra", [
    pd.DataFrame({"v": 1.0}, index=pd.bdate_range("2021-12-30", "2022-01-05")),
    pd.DataFrame({"available": [pd.Timestamp("2022-02-01")], "v": [1]},
                 index=[pd.Timestamp("2021-12-30")]),
    pd.DataFrame({"filed": [pd.Timestamp("2022-02-01")]}),
    pd.DataFrame({"date": ["2022-02-01"], "v": [1]}),
    pd.Series(1.0, index=pd.PeriodIndex(["2022-01"], freq="M")),
    pd.DataFrame({pd.Timestamp("2022-03-01"): [1.0]}, index=["SYN1"]),
])
def test_extras_must_not_reach_beyond_the_prices(extra):
    with pytest.raises(PanelError, match="after 2021-12-31"):
        synthetic_panel(_prices(("SYN1",)), extra={"x": extra})


def test_nullable_columns_with_missing_values():
    table = pd.DataFrame({"n": pd.array([pd.NA, 1], dtype="Int64"),
                          "when": [None, pd.Timestamp("2021-01-04").date()]}, index=DAYS[:2])
    synthetic_panel(_prices(("SYN1",)), extra={"t": table})
    table["when"] = [None, pd.Timestamp("2022-01-04").date()]
    with pytest.raises(PanelError, match="after 2021-12-31"):
        synthetic_panel(_prices(("SYN1",)), extra={"t": table})


def test_eval_window_and_kind_rules():
    prices = _prices(("SYN1",))
    with pytest.raises(PanelError, match="eval_start"):
        synthetic_panel(prices, eval_start="1999-01-01")
    for kind in ("dev", "locked", "replication", "probe"):
        with pytest.raises(PanelError, match="cannot be built by hand"):
            Panel(prices=prices, rf=pd.Series(0.0, index=DAYS), dataset="d", kind=kind,
                  candidate="c", eval_start=DAYS[0], eval_end=DAYS[-1])


def test_with_prices_needs_the_same_shape():
    p = synthetic_panel(_prices(("SYN1",)))
    with pytest.raises(PanelError, match="same dates"):
        p.with_prices(p.prices.iloc[1:])


# ----------------------------------------------------------------------------- dev panel
def test_dev_panel_cuts_everything_after_dev_end(make_prereg):
    make_prereg()
    daily = pd.DataFrame({"v": 1.0}, index=DAYS)
    filings = pd.DataFrame(
        {"available": pd.to_datetime(["2017-02-01", "2018-03-01"]), "eps": [1.0, 2.0]},
        index=pd.to_datetime(["2016-12-31", "2017-12-29"]),
    )
    long_form = pd.DataFrame({"date": ["2017-06-30", "2019-06-28"], "v": [1.0, 2.0]})
    panel = guard.dev_panel("demo", Loader({"daily": daily, "filings": filings, "l": long_form}))
    assert (panel.kind, panel.dataset, panel.candidate) == ("dev", "demo_ds", "demo")
    assert panel.prices.index[-1] == pd.Timestamp("2017-12-29") == panel.eval_end
    assert panel.prices.index[0] == DAYS[0]  # warm-up stays
    assert panel.eval_start == pd.Timestamp("2012-01-02")
    assert panel.rf.index.equals(panel.prices.index)
    assert panel.extra["daily"].index[-1] == panel.eval_end
    assert panel.extra["filings"]["eps"].tolist() == [1.0]  # published after dev_end: cut
    assert panel.extra["l"]["v"].tolist() == [1.0]


def test_dev_panel_asks_the_loader_for_dev_end(make_prereg):
    make_prereg()
    loader = Loader()
    guard.dev_panel("demo", loader)
    assert loader.calls == [(None, pd.Timestamp("2017-12-31"))]


def test_dev_panel_refuses_other_late_dates(make_prereg):
    make_prereg()
    table = pd.DataFrame({"next_report": [pd.Timestamp("2018-02-01")]},
                         index=[pd.Timestamp("2017-12-01")])
    with pytest.raises(guard.GuardError, match="next_report"):
        guard.dev_panel("demo", Loader({"cal": table}))


def test_dev_panel_needs_a_frozen_prereg(make_prereg):
    with pytest.raises(prereg.PreregError, match="no pre-registration"):
        guard.dev_panel("demo", Loader())
    make_prereg(frozen=False)
    with pytest.raises(prereg.PreregError, match="not frozen"):
        guard.dev_panel("demo", Loader())
    assert not prereg.locked_reads_path().exists()


def test_loader_must_cover_rf_and_return_the_right_keys(make_prereg):
    make_prereg()
    with pytest.raises(guard.GuardError, match="fetch must return"):
        guard.dev_panel("demo", lambda s, e: {"prices": _prices()})
    with pytest.raises(guard.GuardError, match="rf misses"):
        guard.dev_panel("demo", lambda s, e: {"prices": _prices(),
                                              "rf": pd.Series(0.0, index=DAYS[5:])})


# ----------------------------------------------------------------------------- locked reads
def test_locked_read_happens_once_and_is_logged_first(make_prereg):
    digest = make_prereg()
    loader = Loader()

    def checking(start, end):
        assert prereg.locked_reads("demo")[0]["reader"] == "main"  # logged before the data
        return loader(start, end)

    panel = guard.locked_panel("demo", digest, checking, "main")
    assert (panel.kind, panel.dataset) == ("locked", "demo_ds")
    assert panel.eval_start == pd.Timestamp("2018-01-01")
    assert panel.eval_end == pd.Timestamp("2019-12-31") == panel.prices.index[-1]
    assert panel.prices.index[0] == DAYS[0]
    row = prereg.locked_reads("demo")[0]
    assert row["kind"] == "locked" and row["hash"] == digest and len(row["commit"]) == 40
    assert row["period"] == "2018-01-01:2019-12-31" and row["earlier_reads_by_others"] == "0"
    with pytest.raises(guard.GuardError, match="read once"):
        guard.locked_panel("demo", digest, loader, "someone else")
    assert len(loader.calls) == 1


def test_locked_read_counts_even_when_the_load_fails(make_prereg):
    digest = make_prereg()
    with pytest.raises(guard.GuardError, match="counts; only a dated amendment"):
        guard.locked_panel("demo", digest, Loader(fail=True), "main")
    assert len(prereg.locked_reads("demo")) == 1
    with pytest.raises(guard.GuardError, match="already read"):
        guard.locked_panel("demo", digest, Loader(), "main")


def test_replication_read_and_count_of_earlier_readers(make_prereg):
    digest = make_prereg()
    other = make_prereg("other", universe="another one")
    guard.locked_panel("demo", digest, Loader(), "main")
    panel = guard.replication_panel("demo", digest, "early", Loader(), "main")
    assert (panel.kind, panel.dataset) == ("replication", "old_ds")
    assert panel.eval_start == pd.Timestamp("2001-01-01")
    assert panel.eval_end == pd.Timestamp("2005-12-30") == panel.prices.index[-1]
    with pytest.raises(guard.GuardError, match="already read"):
        guard.replication_panel("demo", digest, "early", Loader(), "main")
    guard.locked_panel("other", other, Loader(), "main")
    assert prereg.locked_reads("other")[0]["earlier_reads_by_others"] == "1"


@pytest.mark.parametrize("reader", ["3B", " 3b ", "team 3B", "3 b", ""])
def test_the_developer_cannot_read(make_prereg, reader):
    digest = make_prereg()
    with pytest.raises(guard.GuardError, match="did not develop"):
        guard.locked_panel("demo", digest, Loader(), reader)
    assert prereg.locked_reads() == []


def test_locked_read_refusals_leave_no_row(make_prereg):
    digest = make_prereg()
    with pytest.raises(guard.GuardError, match="not the frozen"):
        guard.locked_panel("demo", "0" * 64, Loader(), "main")
    with pytest.raises(guard.GuardError, match="no replication set"):
        guard.replication_panel("demo", digest, "late", Loader(), "main")
    path = prereg.path_of("demo")
    path.write_text(path.read_text() + "changed after freezing\n")
    with pytest.raises(prereg.PreregError, match="changed after it was frozen"):
        guard.locked_panel("demo", digest, Loader(), "main")
    assert prereg.locked_reads() == []


# ----------------------------------------------------------------------------- prereg
def test_prereg_lists_every_problem(make_prereg, git_root):
    with pytest.raises(prereg.PreregError) as err:
        make_prereg(sizing=..., benchmrak="SPY", role="hedge", locked_start="2017-01-01",
                    grid={"a": 1}, frozen=False)
    text = str(err.value)
    for part in ("missing key(s): sizing", "did you mean 'benchmark'", "role: one of",
                 "dev_end must be before locked_start", "grid.a"):
        assert part in text


def test_prereg_mix_and_replication_rules(make_prereg):
    with pytest.raises(prereg.PreregError, match="diversifier needs"):
        make_prereg(role="diversifier", frozen=False)
    make_prereg(role="diversifier", mix={"rule": "inverse_vol"}, frozen=False)
    make_prereg(role="diversifier", mix={"rule": "fixed", "weight": 0.3}, frozen=False)
    with pytest.raises(prereg.PreregError, match="only then"):
        make_prereg(role="diversifier", mix={"rule": "equal", "weight": 0.3}, frozen=False)
    with pytest.raises(prereg.PreregError, match="not unused data"):
        make_prereg(replication=[{"name": "x", "dataset": "demo_ds", "start": "2011-01-01",
                                  "end": "2012-06-30", "reason": "r"}], frozen=False)


def test_prereg_duplicate_key_and_wrong_file_name(git_root):
    path = prereg.path_of("demo")
    path.write_text("---\nid: demo\nid: demo\n---\n")
    with pytest.raises(prereg.PreregError, match="appears twice"):
        prereg.load("demo")
    path.write_text("no front matter\n")
    with pytest.raises(prereg.PreregError, match="front matter"):
        prereg.load("demo")


def test_freeze_needs_a_committed_file_and_commit(make_prereg, git_root):
    make_prereg(commit=False, frozen=False)
    with pytest.raises(prereg.PreregError, match="not committed"):
        prereg.freeze("demo", "HEAD")
    make_prereg(frozen=False)
    with pytest.raises(prereg.PreregError, match="does not exist"):
        prereg.freeze("demo", "deadbeef")
    make_prereg(commit=False, frozen=False, title="edited")
    with pytest.raises(prereg.PreregError, match="differs from the committed"):
        prereg.freeze("demo", "HEAD")
    assert prereg.status("demo")["frozen"] is False


def test_refreeze_needs_an_amendment_and_stops_after_a_read(make_prereg, git_root):
    first = make_prereg()
    assert prereg.status("demo")["frozen"]
    prereg.freeze("demo", "HEAD")  # a later code commit, same text
    assert [r["sha256"] for r in prereg.status("demo")["frozen_rows"]][-1] == first
    make_prereg(frozen=False, title="edited")
    with pytest.raises(prereg.PreregError, match="amendment"):
        prereg.freeze("demo", "HEAD")
    row = prereg.freeze("demo", "HEAD", amendment="typo in the title")
    assert row["amendment"] == "typo in the title"
    guard.locked_panel("demo", row["sha256"], Loader(), "main")
    make_prereg(frozen=False, title="edited again")
    with pytest.raises(prereg.PreregError, match="has been read"):
        prereg.freeze("demo", "HEAD", amendment="now that I have seen it")
    assert git(git_root, "status", "--porcelain", "--", "code.py") == ""


def test_earlier_replication_years_of_the_same_dataset_are_withheld(make_prereg):
    """Years pre-registered as replication data must not reach the developer as warm-up."""
    early = {"name": "early", "dataset": "demo_ds", "start": date(2001, 1, 1),
             "end": date(2010, 6, 30), "reason": "nobody loaded these years"}
    digest = make_prereg(replication=[early])
    days = pd.bdate_range("2001-01-01", "2021-12-31")

    def fetch(start, end):
        macro = pd.DataFrame({"available": days, "x": 1.0})
        return {"prices": _prices(index=days), "rf": pd.Series(0.0001, days),
                "extra": {"macro": macro}}

    dev = guard.dev_panel("demo", fetch)
    assert dev.prices.index[0] == pd.Timestamp("2010-07-01")
    assert dev.extra["macro"]["available"].min() == pd.Timestamp("2010-07-01")
    assert dev.eval_start == pd.Timestamp("2012-01-02")
    old = guard.replication_panel("demo", digest, "early", fetch, "main")
    assert old.prices.index[-1] == pd.Timestamp("2010-06-30")


def test_crypto_uses_365_days(make_prereg):
    make_prereg(ppy=365)
    days = pd.date_range("2010-01-01", "2019-12-31")
    panel = guard.dev_panel("demo", lambda start, end: {
        "prices": _prices(index=days), "rf": pd.Series(0.0001, days)})
    assert panel.ppy == 365
