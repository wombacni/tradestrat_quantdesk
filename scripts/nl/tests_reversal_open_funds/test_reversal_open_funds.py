"""reversal_open_funds on made-up prices: the orders, the fills, the gross cap, the second copy of
the book, the placements and the look-ahead probe."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, events, probes  # noqa: E402

from tests_reversal_open_funds import data, report, rule, run_dev, synthetic  # noqa: E402

COSTS = engine.Costs(bps=5, borrow_bps=50, financing_spread=0.025)
GRID = {"exit_above": [0.2, 0.5]}


def frame(values, names=("SYNA",)):
    index = pd.bdate_range("2000-01-03", periods=len(values))
    return pd.DataFrame(np.array(values, float).reshape(len(values), len(names)), index,
                        list(names))


def test_funds_are_the_24_of_the_pre_registration():
    assert len(rule.FUNDS) == len(set(rule.FUNDS)) == 24
    assert len(data.REP_FUNDS) == 16 and "SPY" not in data.REP_FUNDS


def test_ibs_and_flat_bar():
    got = rule.ibs(frame([10, 10]), frame([0, 10]), frame([1, 10]))
    assert got.iat[0, 0] == pytest.approx(0.1) and np.isnan(got.iat[1, 0])


def test_order_fills_at_next_open_and_sale_after_the_exit_close():
    x = frame([0.1, 0.1, 0.3, 0.9, 0.9, 0.9])
    days = x.index
    narrow = rule.orders(x, 0.2, start=days[0], slot=0.125)
    assert narrow[["signal_date", "entry_date", "exit_date"]].values.tolist() == \
        [[days[0], days[1], days[3]]]            # 0.3 at the close of day 2 sells at open 3
    wide = rule.orders(x, 0.5, start=days[0], slot=0.125)
    assert wide["exit_date"].iloc[0] == days[4]
    assert (wide["entry_at"] == "open").all() and (wide["exit_at"] == "open").all()
    later = rule.orders(x, 0.2, start=days[0], slot=0.125, at="close")
    assert (later["entry_at"] == "close").all() and later["exit_date"].iloc[0] == days[3]


def test_nan_changes_nothing_and_a_new_signal_waits_for_the_sale():
    x = frame([0.1, np.nan, 0.6, 0.1, 0.9])
    got = rule.orders(x, 0.5, start=x.index[0], slot=0.125)
    assert got["signal_date"].tolist() == [x.index[0], x.index[3]]
    assert got["exit_date"].iloc[0] == x.index[3]
    assert got["entry_date"].iloc[1] == x.index[4]


def test_day_close_and_stale_variants():
    x = frame([0.1, 0.1, 0.9, 0.9])
    same = rule.orders(x, 0.2, start=x.index[0], slot=0.125, same_day_exit=True)
    assert len(same) == 2 and (same["entry_date"] == same["exit_date"]).all()
    assert (same["entry_at"] == "open").all() and (same["exit_at"] == "close").all()
    stale = frame([0, 1, 0, 0]).astype(bool)
    got = rule.orders(x, 0.2, start=x.index[0], slot=0.125, stale=stale)
    assert got["entry_at"].iloc[0] == "close" and got["exit_at"].iloc[0] == "open"


def _books(panel, exit_above):
    x = rule.signals(panel)
    orders = rule.orders(x, exit_above, start=panel.eval_start, slot=0.125)
    got = events.run_events(panel, orders, COSTS, cash="tbill", info=None, ohlc=data.ohlc(panel),
                            max_gross=1.5, max_positions=12, register=False)
    return x, got


def test_fills_are_at_the_open():
    panel = synthetic.panel(rule.FUNDS[:3], days=200, stale_share=0.0)
    _, got = _books(panel, 0.5)
    first = got.trades[got.trades["exit_reason"] != "open"].iloc[0]
    name, a, b = first["symbol"], first["entry_date"], first["exit_date"]
    buy, sell = panel.extra["open"].at[pd.Timestamp(a), name], \
        panel.extra["open"].at[pd.Timestamp(b), name]
    assert first["ret"] == pytest.approx(sell / buy - 1 - 5e-4 * (1 + sell / buy), rel=1e-9)


@pytest.mark.parametrize("exit_above", [0.2, 0.5])
def test_fast_book_reproduces_the_bench_with_the_cap_binding(exit_above):
    panel = synthetic.panel(rule.FUNDS, days=600, late=False)
    x, got = _books(panel, exit_above)
    assert (got.rejected["reason"].isin(["max_gross", "max_positions"])).any()
    assert got.daily["exposure"].max() <= 1.7
    entry, leave, priority, _ = report.real_entries(panel, x, exit_above)
    net = report.fast_nets(panel, COSTS, entry[None], leave[None], priority[None])[:, 0]
    np.testing.assert_allclose(net, got.daily["net"].to_numpy(), atol=1e-12)


def test_random_runs_do_not_overlap_and_keep_lengths():
    lengths = np.array([1, 3, 2, 5])
    starts, long = rule.random_runs(lengths, 40, 200, np.random.default_rng(0))
    assert (np.sort(long, axis=1) == np.sort(lengths)).all()
    assert (starts[:, 0] >= 0).all()
    assert (starts[:, 1:] >= starts[:, :-1] + long[:, :-1] + 1).all()
    assert (starts[:, -1] + long[:, -1] + 1 <= 40).all()


def test_month_weights_split_over_funds_with_a_price():
    prices = synthetic.panel(rule.FUNDS[:4], days=120, late=True).prices
    w = rule.month_weights(prices, 0.6, list(prices.columns), prices.index[30])
    assert w.index[0] == prices.index[29]
    assert w.iloc[0].tolist() == pytest.approx([0.3, 0.3, 0, 0])
    assert w.sum(axis=1).to_numpy() == pytest.approx(0.6)


def test_look_ahead_probe_and_truncation():
    panel = synthetic.panel(rule.FUNDS[:5], days=300)
    assert all(p["ok"] for p in run_dev.probe_all(panel, GRID))
    x = rule.signals(panel)
    cut = x.index[150]
    whole = rule.decisions(panel, 0.5).loc[:cut]
    short = rule.ibs(*(panel.extra[k].loc[:cut] for k in ("raw_high", "raw_low", "raw_close")))
    pd.testing.assert_frame_equal(x.loc[:cut], short)
    assert (whole != 0).any().any()


def test_probe_catches_a_leak():
    panel = synthetic.panel(rule.FUNDS[:3], days=200)
    leak = probes.lookahead(lambda p: rule.decisions(p, 0.5).shift(-1).fillna(0), panel, {}, cuts=6)
    assert not leak.passed


def test_whole_path_on_made_up_data(tmp_path):
    panel = synthetic.panel(rule.FUNDS, days=600)
    books = report.run_books(panel, grid=GRID, costs=COSTS, cash="tbill", team="test",
                             purpose="dev", other_purpose="robustness", draws=20)
    assert max(books["engine_check_max_abs_daily_gap"].values()) < 1e-10
    out = report.statistics(books, panel)
    assert set(out["books"]) == {"cells", "next_close", "twin", "spy", "spy_beta", "slot_24",
                                 "stale", "day_close"}
    report.write_json(tmp_path / "out.json", out)
