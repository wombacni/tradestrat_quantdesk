"""Tests of pairs_range on made-up data only: look-ahead of formation, hedge ratio, states and
trades; an ending leg on either side; the engine against the own account; the tie of every family;
the locked years; the statistics on known numbers; planted pairs found, unrelated prices not."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_pairs_range import data as real  # noqa: E402
from tests_pairs_range import evaluate, fake, formation, reversal, rule, run_pairs, states  # noqa: E402
from tests_pairs_range.settings import CELLS, CONFIG  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")
CUT = "2018-08-14"                                          # in the middle of a month


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    """No test may reach the bench's registry."""
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    for owner, name in ((engine, "record_run"), (registry, "record_run"),
                        (registry, "record_many")):
        monkeypatch.setattr(owner, name, never)


def cut(made: dict, day: str) -> dict:
    """The same world as it stood at the close of ``day``: nothing later exists."""
    out = copy.deepcopy(made)
    out["prices"], out["rf"] = made["prices"].loc[:day], made["rf"].loc[:day]
    out["extra"] = {k: v.loc[:day] if k != "ends" else v[v["available"] < pd.Timestamp(day)]
                    for k, v in made["extra"].items()}
    if made["minutes"]:
        n = len(out["prices"])
        out["minutes"] = {k: v if k == "names" else v[:n] for k, v in made["minutes"].items()}
    return out


@pytest.fixture(scope="module")
def made():
    return fake.make(5, stocks=160, end="2019-06-28", gap=0.03)


@pytest.fixture(scope="module")
def panel(made):
    return fake.panel(made)


@pytest.fixture(scope="module")
def early(made):
    return fake.panel(cut(made, CUT))


# ---------------------------------------------------------------------------------- look-ahead
@pytest.mark.parametrize("family", formation.FAMILIES)
@pytest.mark.parametrize("window", CONFIG["grid"]["window"])
def test_formation_and_hedge_ratio_see_only_the_past(panel, early, family, window):
    rows = formation.formation_rows(early.days, 1)
    assert list(rows) == [r for r in formation.formation_rows(panel.days, 1) if r <= rows[-1]]
    some = 0
    for f in (rows[0], rows[-1]):
        a, b = (formation.form(p, int(f), window, family) for p in (panel, early))
        for k in ("x", "y", "beta", "mean", "sd", "gross", "group", "half_life", "stat"):
            np.testing.assert_allclose(getattr(a, k), getattr(b, k), rtol=1e-9, err_msg=k)
        if a.b is not None:
            n = len(early.days) - a.row0
            np.testing.assert_allclose(a.b[:n], b.b, rtol=1e-9, atol=1e-12)
        some += len(a.x)
    assert some


def test_states_see_only_the_past(panel, early):
    n = len(early.days)
    whole = states.market(panel.market, panel.days)
    pd.testing.assert_frame_equal(whole.iloc[:n], states.market(early.market, early.days),
                                  check_freq=False)
    a, b = states.industry(panel), states.industry(early)
    assert set(b) <= set(a) and any(v.any() for v in b.values())
    for code in b:
        np.testing.assert_array_equal(a[code][:n], b[code])


def test_a_range_must_last():
    raw = pd.Series([False] * 30 + [True] * 14 + [False] + [True] * 10 + [False] * 30)
    on = states.lasting(raw)
    assert not on[:45].any() and on[45]                     # 15 of the last 21, today included
    counts = [raw[max(0, i - 20): i + 1].sum() >= 15 for i in range(len(raw))]
    assert on.tolist() == counts


def test_smoothed_states_come_from_the_raw_ones(panel):
    m = states.market(panel.market, panel.days)
    for k in ("quiet", "trendless"):
        assert (m[k][20:] == states.lasting(m[k + "_raw"])[20:]).all()
        assert states.share(m[k], slice(260, None))["spells"] \
            < states.share(m[k + "_raw"], slice(260, None))["spells"]


def test_routes_need_every_condition(monkeypatch):
    def book(low, t):
        monkeypatch.setattr(evaluate, "sharpe", lambda *a: {"low": low})
        monkeypatch.setattr(evaluate, "beside_reversal", lambda *a, **k: {"t": t})
        days = pd.DataFrame({"excess": [0.0]})
        return type("B", (), {"daily": days})()

    def ask(quiet, a_low=0.1, t2=True, t6=True, t=2.5):
        tests = {"T1": {"low": a_low}, "T2": {"passes": t2}, "T6": {"passes": t6, "t": t}}
        got = evaluate.routes(tests, quiet, {}, None, False, 10, 1)
        return got["A"], got["B"]
    assert ask(book(0.1, 2.0)) == (True, True)
    assert ask(book(0.1, 1.9)) == (True, False) and ask(book(-0.1, 3)) == (True, False)
    assert ask(book(0.1, 3), t2=False) == (True, False)
    for no in ({"a_low": -0.1}, {"t6": False}, {"t": 1.9}, {"a_low": None}):
        assert ask(book(0.1, 3), **no) == (False, True)


@pytest.mark.parametrize(("family", "timing", "gate"), [
    ("industry", "lag1", None), ("industry", "lag1", "quiet market and industry"),
    ("industry", "at_1530", None), ("peers", "lag1", None)])
def test_trades_see_only_the_past(panel, early, family, timing, gate):
    n = len(early.days)
    got = []
    for p in (panel, early):
        w = evaluate.World(p)
        got.append(rule.schedule(p, w.formed(126, family), 1.5, allow=w.gate(gate),
                                 timing=timing))
    a, b = got
    fixed = ["x", "y", "side", "entry", "z_entry", "gross", "formed", "signal"]
    pd.testing.assert_frame_equal(a.loc[a["entry"] < n, fixed].reset_index(drop=True), b[fixed])
    a = a[a["entry"] < n].reset_index(drop=True)
    done = a["exit"] < n
    assert done.sum() > 20
    pd.testing.assert_frame_equal(a[done], b[done.to_numpy()])
    assert (b.loc[~done.to_numpy(), "reason"] == "open").all()


def test_the_1530_level_holds_no_later_move(made):
    other = copy.deepcopy(made)
    day, name = made["prices"].index[700], "SYN0010"
    for table in (other["prices"], other["extra"]["price"]):
        table.loc[day, name] *= 1.1
    other["minutes"]["last"][700, made["minutes"]["names"].index(name)] *= 1.1
    a, b = (real.level_1530(fake.panel(m)) for m in (made, other))
    np.testing.assert_allclose(a[700], b[700], rtol=1e-12)


def test_floors_use_the_day_before(made):
    other = copy.deepcopy(made)
    other["extra"]["dollars"].iloc[600] = 0.0
    other["extra"]["price"].iloc[600] = 0.01
    a, b = fake.panel(made), fake.panel(other)
    np.testing.assert_array_equal(a.tradable[600], b.tradable[600])
    np.testing.assert_array_equal(a.short_ok[600], b.short_ok[600])
    assert not b.tradable[601, : b.n].any()


# ------------------------------------------------------------------------------- the pairs' tie
def test_every_family_has_its_tie(panel):
    f = int(formation.formation_rows(panel.days, 1)[8])
    x, y = formation.candidates(panel, f, 252, "industry")
    assert len(x) and (panel.fine[f, x] == panel.fine[f, y]).all()
    assert (panel.company[f, x] != panel.company[f, y]).all()
    ratio = panel.dv[f, x] / panel.dv[f, y]
    assert (np.maximum(ratio, 1 / ratio) <= 3).all()
    x, y = formation.candidates(panel, f, 252, "statistical")
    assert len(x) and (panel.sector[f, x] == panel.sector[f, y]).all()
    assert (panel.fine[f, x] != panel.fine[f, y]).all()
    x, y = formation.candidates(panel, f, 252, "classes")
    assert [(panel.names[a], panel.names[b]) for a, b in zip(x, y, strict=True)] \
        == [("SYN0000", "SYN0001")]
    x, y = formation.candidates(panel, f, 252, "peers")
    assert len(x) and (y >= panel.n).all()


def test_catch_all_codes_are_no_industry():
    got = real.narrow(np.array([3674, 6798, 2800, 7389, -1, 6021]))
    assert got.tolist() == [3674, -1, -1, -1, -1, 6021]


def test_only_the_more_traded_class_outside_the_class_family(panel):
    single = formation._single(panel)
    live = panel.member[:, 0] & panel.member[:, 1]
    assert (single[live, 0] ^ single[live, 1]).all()


def test_each_stock_is_watched_at_most_twice(panel):
    f = formation.form(panel, int(formation.formation_rows(panel.days, 1)[5]), 126, "industry")
    assert np.bincount(np.r_[f.x, f.y]).max() <= CONFIG["formation"]["list_per_stock"]
    assert (np.diff(f.stat) >= 0).all() and (f.gross <= CONFIG["size"]["cap"]).all()


def test_formation_months():
    days = pd.bdate_range("2016-01-04", "2018-03-15")
    assert days[formation.formation_rows(days, 12)].strftime("%Y-%m-%d").tolist() \
        == ["2016-12-30", "2017-12-29"]
    monthly = formation.formation_rows(days, 1)
    assert len(monthly) == 15 and days[monthly[-1]] == pd.Timestamp("2018-02-28")
    assert len(formation.formation_rows(days, 3)) == 5


def test_measure_against_statsmodels_and_the_order_of_names():
    from statsmodels.tsa.stattools import adfuller

    rng = np.random.default_rng(0)
    b = np.cumsum(rng.normal(0, 0.01, 252))
    a = 0.9 * b + fake._gap(rng, 252, 1)[:, 0] * 0.02
    m = formation.measure(a[:, None], b[:, None])
    spread = a - m["beta"][0] * b
    theirs = adfuller(spread, maxlag=1, autolag=None, result_object=False)[0]
    assert m["stat"][0] == pytest.approx(theirs, rel=1e-9)
    assert m["sd"][0] == pytest.approx(spread.std(ddof=1))
    back = formation.measure(b[:, None], a[:, None])
    assert back["beta"][0] == pytest.approx(1 / m["beta"][0])
    assert back["stat"][0] == pytest.approx(m["stat"][0])


def test_costs_by_volume():
    dv = np.array([2e8, 1e8, 5e7, 1.5e7, 1e6, np.nan])
    assert formation.cost_bps(dv).tolist() == [5, 5, 15, 15, 20, 20]


# -------------------------------------------------------------------------------- the trades
def one_pair(panel, x, y, f, sd=0.05, mean=None):
    """A hand-made formation of one pair with beta 1."""
    logs = np.log(panel.close[f])
    mean = logs[x] - logs[y] if mean is None else mean
    one = np.array
    return formation.Formation(row=f, x=one([x]), y=one([y]), beta=one([1.0]), mean=one([mean]),
                               sd=one([sd]), gross=one([0.04]), group=one([7]),
                               half_life=one([5.0]), stat=one([-4.0]))


def small(end_x: int | None = None, pay: float = 0.0, spread=None):
    """Two liquid stocks: y stands still at 100, x follows ``spread`` (log), from row 300 on."""
    days = pd.bdate_range("2016-01-04", periods=420)
    path = np.zeros(420)
    if spread is not None:
        path[300: 300 + len(spread)] = spread
        path[300 + len(spread):] = spread[-1]
    x = 100 * np.exp(path + 0.0002 * (np.arange(420) % 2))
    y = 100 * np.exp(0.03 * (np.arange(420) % 2))            # not pinned
    if end_x is not None:
        x[end_x + 1:] = np.nan
    names = ["SYNA", "SYNB"]
    px = pd.DataFrame({"SYNA": x, "SYNB": y}, index=days).rename_axis("date")
    flat = {"member": True, "suspect": False, "sic": 3674, "sector": 1, "price": 100.0,
            "dollars": 2e8}
    extra = {k: pd.DataFrame(v, index=days, columns=names).rename_axis("date")
             for k, v in flat.items()}
    extra["company"] = pd.DataFrame([[1, 2]] * 420, index=days, columns=names)
    gone = [] if end_x is None else ["SYNA"]
    extra["ends"] = pd.DataFrame({"label": gone, "available": days[[end_x]] if gone else
                                  pd.DatetimeIndex([]), "reason": ["made up"] * len(gone),
                                  **{k: [pay] * len(gone) for k in real.KINDS}})
    extra["market"] = pd.DataFrame({"SYNM": 100.0}, index=days)
    made = {"prices": px, "rf": pd.Series(0.0, index=days), "extra": extra, "minutes": None}
    from bench.panel import synthetic_panel

    p = real.from_panel(px, extra, made["rf"], hedge={"sic": {}, "sector": {}}, classes=[])
    p.pinned[:] = False
    p.bench = synthetic_panel(px, rf=made["rf"])
    return p


def test_entry_the_day_after_and_exit_at_the_mean():
    p = small(spread=np.r_[np.full(10, 0.11), np.full(20, -0.01)])
    t = rule.schedule(p, [one_pair(p, 0, 1, 290)], 1.5)
    # y swings by 0.03, so z is 2.2 on even rows; row 300 is the first that is seen
    first = t.iloc[0]
    assert first["signal"] >= 300 and first["entry"] == first["signal"] + 1
    assert first["side"] == 1 and first["reason"] == "mean" and first["exit"] == 311


def test_divergence_and_time_stop_block_the_pair():
    p = small(spread=np.r_[np.full(10, 0.11), np.full(100, 0.5)])
    t = rule.schedule(p, [one_pair(p, 0, 1, 290)], 1.5)
    assert t["reason"].tolist() == ["diverged"]
    held = rule.schedule(p, [one_pair(p, 0, 1, 290)], 1.5, stops=False)
    assert held["reason"].tolist() == ["time"]
    assert held["exit"].iloc[0] - held["entry"].iloc[0] == CONFIG["trade"]["sessions"]


@pytest.mark.parametrize("sign", [1, -1])
def test_an_ending_leg(sign):
    """The leg that ends pays its delisting return the day after, whichever way it is held; the
    other leg is sold at the close after that; engine and own account agree."""
    end, pay = 306, 0.25
    p = small(end_x=end, pay=pay, spread=np.full(110, sign * 0.12))
    p.pay = {k: np.array([pay, 0.0]) for k in p.pay}
    t = rule.schedule(p, [one_pair(p, 0, 1, 290)], 1.5)
    assert len(t) == 1 and t["reason"].iloc[0] == "leg ended"
    assert t["side"].iloc[0] == sign and t["exit"].iloc[0] == end + 2
    bps = rule.leg_costs(p, t)
    got = rule.results(p, t, bps).iloc[0]
    assert got["ended"] and got["ends_soon"]
    a, e = int(t["entry"].iloc[0]), int(t["exit"].iloc[0])
    x = p.close[end, 0] / p.close[a, 0] * (1 + pay) - 1
    y = p.close[e, 1] / p.close[a, 1] - 1
    assert got["price"] == pytest.approx(0.5 * sign * (y - x))
    run = rule.book(p, t, bps=bps)
    assert run.trades["exit_reason"].tolist() == ["delisted", "leg ended"]
    assert run.trades["ret"].mean() == pytest.approx(got["net"], abs=1e-12)
    # a short leg that is bought out at a premium costs money, a long one earns it
    without = rule.results(p, t, bps, delisting=None).iloc[0]["price"]
    p.pay = {k: np.zeros(2) for k in p.pay}
    assert np.sign(without - rule.results(p, t, bps).iloc[0]["price"]) == -sign


def test_the_seller_must_be_above_the_short_floor():
    p = small(spread=np.full(110, 0.12))
    p.short_ok[:, 0] = False
    assert rule.schedule(p, [one_pair(p, 0, 1, 290)], 1.5).empty


@pytest.mark.parametrize("family", formation.FAMILIES)
def test_engine_agrees_with_the_own_account(panel, family):
    w = evaluate.World(panel)
    t = rule.schedule(panel, w.formed(126, family), 1.5)
    bps = rule.leg_costs(panel, t)
    own, run = rule.results(panel, t, bps), rule.book(panel, t, bps=bps)
    assert len(run.rejected) == 0 and len(run.trades) == 2 * len(t)
    legs = run.trades.set_index("id")["ret"]
    both = 0.5 * (legs.loc[2 * t.index].to_numpy() + legs.loc[2 * t.index + 1].to_numpy())
    np.testing.assert_allclose(both, own["net"], atol=1e-10)
    # the uncompounded daily path is the engine's result but for growth of the account
    path = rule.daily_path(panel, t, bps)
    assert path.sum() == pytest.approx((own["net"] * own["gross"]).sum(), abs=1e-10)
    traded = (run.daily["net"] - run.daily["cash_income"]).to_numpy()
    start = len(path) - len(traded)
    assert np.corrcoef(path[start:], traded)[0, 1] > 0.99


def test_caps(panel):
    t = rule.schedule(panel, evaluate.World(panel).formed(126, "industry"), 1.5)
    limit = CONFIG["trade"]
    for day in range(t["entry"].min(), len(panel.days), 7):
        live = t[(t["entry"] <= day) & (t["exit"] > day)]
        assert len(live) <= limit["open_pairs"]
        if len(live):
            assert np.bincount(np.r_[live["x"], live["y"]]).max() <= limit["per_stock"]
            assert live["group"].value_counts().max() <= limit["per_industry"]


def test_peers_buy_the_stock_and_sell_the_fund(panel):
    t = rule.schedule(panel, evaluate.World(panel).formed(126, "peers"), 1.5)
    assert len(t) and (t["side"] == -1).all() and (t["y"] >= panel.n).all()


def test_the_gates_split_the_entries(panel):
    w = evaluate.World(panel)
    quiet = w.market["quiet"].to_numpy()
    for gate, want in (("quiet", True), ("not quiet", False)):
        t = rule.schedule(panel, w.formed(126, "industry"), 1.5, allow=w.gate(gate))
        assert len(t) and (quiet[t["signal"]] == want).all()


def test_session_and_night_add_up(panel):
    t = rule.schedule(panel, evaluate.World(panel).formed(126, "industry"), 2.0)
    parts = rule.session_and_night(panel, t)
    own = rule.results(panel, t, np.zeros(len(panel.names)))
    plain = ~own["ended"]
    np.testing.assert_allclose(parts.sum(axis=1)[plain], own["price"][plain], atol=1e-10)


# ------------------------------------------------------------------------ reversal, statistics
def test_reversal_buys_the_laggards_of_an_industry(panel):
    low, high = reversal.picks(panel, 500, 21)
    move = panel.close[500] / panel.close[479] - 1
    assert len(low) and not set(low) & set(high) and move[low].mean() < move[high].mean()
    rows, w = reversal.targets(panel, 5)
    np.testing.assert_allclose(w[:5][w[:5].any(axis=1)].sum(axis=1), 0, atol=1e-12)


def test_group_gap_on_known_numbers(panel):
    n = 400
    rng = np.random.default_rng(1)
    entry = np.sort(rng.integers(270, len(panel.days) - 1, n))
    flag = rng.random(n) < 0.4
    t = pd.DataFrame({"entry": entry, "net": 0.01 * flag + rng.normal(0, 0.005, n)})
    got = evaluate.group_gap(panel, t, flag, "net", 500, 1)
    assert got["estimate"] == pytest.approx(t["net"][flag].mean() - t["net"].mean())
    assert got["low"] > 0 and got["p"] < 0.01
    assert evaluate.group_gap(panel, t, np.zeros(n, dtype=bool), "net", 500, 1)["p"] == 1.0


def test_month_blocks_keep_neighbours_together():
    d = evaluate.month_draws(60, 50, 3)
    assert d.shape == (50, 60) and ((d[:, 1] - d[:, 0]) % 60 == 1).all()


def test_made_up_stocks_earn_no_more_than_their_fund():
    """Else buying a stock against its fund would earn without any tie (the first noise check
    failed on that)."""
    gap = []
    for seed in range(6):
        p = fake.panel(fake.make(seed, stocks=400, minutes=False))
        r = p.close[1:] / p.close[:-1] - 1
        gap.append(252 * np.nanmean(r[:, : p.n] - np.take_along_axis(r, p.fund[1:], axis=1)))
    assert abs(np.mean(gap)) < 0.01


def test_planted_pairs_are_found_and_unrelated_prices_are_not():
    before = {}
    for gap in (0.0, 0.03):
        p = fake.panel(fake.make(21, stocks=160, end="2019-12-31", gap=gap, minutes=False))
        grid = evaluate.World(p, free=True).grid("industry")
        before[gap] = evaluate.sharpe(grid.daily["excess"], 300, 1)
    assert before[0.03]["low"] > 1.0
    assert before[0.0]["low"] < 0


def test_a_book_without_any_trade_counts_as_not_passed(made):
    p = fake.panel(made)
    p.short_ok[:] = False
    got = evaluate.run(p, draws=120, lean=True)
    assert all(t["p"] == 1.0 and not t["passes"] for t in got["tests"].values())
    assert got["falsifiers"]["no_return_after_costs"]


# ---------------------------------------------------------------------------- locked, refusals
@pytest.mark.parametrize("end", [None, pd.NaT, "2022-01-03", "2026-12-11"])
def test_the_locked_years_are_refused_before_a_file_is_opened(end, monkeypatch):
    def never(*a, **k):
        raise AssertionError("a file was opened")
    monkeypatch.setattr(real.us_panel, "load", never)
    monkeypatch.setattr(real.pd, "read_parquet", never)
    monkeypatch.setattr(real.np, "load", never)
    for call in (lambda: real.fetch(None, end), lambda: real.minute_prices(end),
                 lambda: real.build_minutes([], pd.DatetimeIndex([]), end)):
        with pytest.raises(real.LockedDates):
            call()


def test_run_refuses_without_a_frozen_plan(monkeypatch):
    from bench import prereg

    def refuse(prereg_id):
        raise prereg.PreregError("not frozen")

    def never(*a, **k):
        raise AssertionError("data was opened")
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    monkeypatch.setattr(run_pairs, "real_panel", never)
    with pytest.raises(prereg.PreregError):
        run_pairs.main(["--stage", "run"])


def test_the_whole_run_through_the_guard_on_made_up_data(monkeypatch, tmp_path):
    """``--stage run`` with made-up data in place of the loaders: the guard's own panel, a registry
    row per engine run and per test in a temporary registry, and a written result."""
    import json

    from bench import engine, prereg, registry

    monkeypatch.undo()                                      # the registry below is a temporary one
    plan = tmp_path / "docs/research/next-level/prereg/pairs_range.md"
    plan.parent.mkdir(parents=True)
    plan.write_bytes(prereg.path_of("pairs_range").read_bytes())
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setattr(prereg, "require_frozen", lambda i: (prereg.load(i), {}))
    made = fake.make(9, stocks=260, gap=0.03)
    monkeypatch.setattr(real, "fetch", lambda start, end: {
        k: made[k] for k in ("prices", "rf", "extra")})
    monkeypatch.setattr(real, "minute_prices", lambda end: made["minutes"])
    monkeypatch.setattr(real, "cache_dir", lambda: tmp_path)
    monkeypatch.setitem(CONFIG, "minute_version", "alpaca_minutes@00000000")
    monkeypatch.setitem(CONFIG["stats"], "bootstrap_draws", 120)
    monkeypatch.setitem(CONFIG["formation"], "list", 40)
    noise = tmp_path / "calibration.json"
    noise.write_text(json.dumps({"passed": True, "code_state": {"sha256": "other"}}))
    with pytest.raises(SystemExit, match="other code"):
        run_pairs.main(["--stage", "run"])
    noise.write_text(json.dumps({"passed": True, "code_state": run_pairs.code_state()}))
    assert registry.registry_path().is_relative_to(tmp_path) and engine.record_run
    run_pairs.main(["--stage", "run"])
    got = json.loads((registry.research_dir() / "results/pairs_range/result.json").read_text())
    assert set(got["tests"]) == set(evaluate.TESTS) and got["books"]["industry"]["trades"] > 100
    rows = pd.read_csv(registry.registry_path())
    assert (rows["purpose"] == "dev").sum() == len(CELLS)
    assert rows["hypothesis_id"].isin(list(evaluate.TESTS)).sum() == 10
    with pytest.raises(SystemExit):                         # a result is not overwritten
        run_pairs.main(["--stage", "run"])


def test_numbers_that_look_like_dates_pass_the_guard():
    """The first run stopped on JNJ's company number 200406. Same tables, same types as ``fetch``
    returns, with such numbers in every table that holds whole numbers."""
    from bench import guard, prereg

    made = fake.make(4, stocks=40, minutes=False)
    days, labels = made["prices"].index, list(made["extra"]["member"].columns)
    tables = {k: made["extra"][k].to_numpy().copy() for k in real.TABLES}
    odd = np.array([200406, 20040601, 201912, 1800])
    for k in ("company", "sic", "sector"):
        tables[k] = tables[k].astype(int)
        tables[k][:, :4] = odd
    tables["price"][:, 5] = 200406.0
    pre = prereg.load("pairs_range")

    def build(frames):
        extra = {**frames, "ends": made["extra"]["ends"], "market": made["extra"]["market"]}
        return guard._build(pre, {"prices": made["prices"], "rf": made["rf"], "extra": extra},
                            kind="dev", dataset=pre.dataset, start=pre.dev_start, end=pre.dev_end)
    whole = {k: pd.DataFrame(v, index=days, columns=labels).rename_axis("date")
             for k, v in tables.items()}
    with pytest.raises(guard.GuardError, match="looks like dates"):
        build(whole)
    own = build(real.as_frames(tables, days, labels))
    got = real.from_panel(own.prices, own.extra, own.rf, hedge=fake.HEDGE, classes=[])
    assert got.company[300, :4].tolist() == odd.tolist() and got.company.dtype.kind == "i"
    np.testing.assert_array_equal(got.company, tables["company"])
    np.testing.assert_array_equal(got.fine, real.narrow(tables["sic"]))
    np.testing.assert_array_equal(got.member, tables["member"])


def test_the_plan_and_the_config_agree():
    from bench import prereg

    pre = prereg.load("pairs_range")
    assert pre.grid == CONFIG["grid"] and len(CELLS) == 6
    assert str(pre.dev_start) == CONFIG["first_signal"] and str(pre.dev_end) == CONFIG["dev_end"]
    assert str(pre.locked_start) == CONFIG["locked_from"] and pre.max_tier == "B"
    for code in CONFIG["data_versions"].values():
        assert code in pre.dataset


def test_three_prices_of_a_session():
    ts = pd.DatetimeIndex(["2020-01-02 09:30", "2020-01-02 15:29", "2020-01-02 15:30",
                           "2020-01-02 15:59", "2020-01-03 12:29", "2020-01-03 12:59"])
    bars = pd.DataFrame({"open": [1, 2, 3, 4, 5, 6], "close": [1.5, 2.5, 3.5, 4.5, 5.5, 6.5]},
                        index=ts)
    days = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06"])
    got = real.three_prices(bars, days, np.array([930.0, 750.0, 930.0]))
    assert got[0].tolist() == [1, 2.5, 4.5] and got[1].tolist() == [5, 5.5, 6.5]
    assert np.isnan(got[2]).all()
