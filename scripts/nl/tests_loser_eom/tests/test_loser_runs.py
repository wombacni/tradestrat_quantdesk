"""Falsifier 3 with a planted effect, the average book, the data wrapper and a whole run on
made-up data with its saved files (no registry row)."""

from types import SimpleNamespace

import loser_data
import loser_eval
import loser_rule as rule
import numpy as np
import pandas as pd
import pytest
import stockpanel
from bench import registry
from loser_toy import HEDGE, sessions, toy_data, toy_panel

PRE = SimpleNamespace(
    grid={"losers": ["decile", "quintile"], "weight": ["dollar_volume", "equal"],
          "window": ["w9_4", "w8_3"]},
    costs={"bps": {HEDGE: 2, "*": 5}, "borrow_bps": 50, "financing_spread": 0.025},
    cash="tbill", alpha_t=3.0, factors=[])


def planted(window_move: float, other_move: float, noise: float = 0.0005):
    """Four stocks that return ``window_move`` on the w9_4 window days and ``other_move`` on the
    others; 16 stocks around zero."""
    days = sessions("2003-01-02", "2005-06-30")
    rng = np.random.default_rng(3)
    returns = rng.normal(0.0, noise, (len(days), 20))
    inside = np.zeros(len(days), dtype=bool)
    for month in pd.period_range("2003-01", "2005-06", freq="M"):
        inside |= days.isin(rule.month_window(month, "w9_4").earning)
    returns[inside, :4] += window_move
    returns[~inside, :4] += other_move
    data = toy_data(days, returns)
    data["prices"][HEDGE] = 100 * np.cumprod(1 + rng.normal(0.0002, 0.001, len(days)))
    data["extra"]["spy_close"] = data["prices"][HEDGE].rename("spy_close")
    return toy_panel(data, eval_start=pd.Timestamp("2004-03-01"))


def test_falsifier3_sees_losers_that_fall_in_the_window():
    panel = planted(window_move=-0.005, other_move=-0.001)
    out = loser_eval.falsifier3(panel, hedge=HEDGE)
    one = out["windows"]["w9_4"]
    # deciles and quintiles hold the planted four only: -0.5 % against -0.1 % a day
    assert one["within"]["difference"] == pytest.approx(-0.004, abs=3e-4)
    assert one["pooled"]["difference"] == pytest.approx(-0.004, abs=3e-4)
    assert one["within"]["t_newey_west"] < -10 and one["lower"]
    assert one["months"] == 16
    assert out["windows"]["w8_3"]["lower"] and not out["falsified"]


def test_falsifier3_is_falsified_when_the_window_is_not_lower():
    panel = planted(window_move=0.002, other_move=-0.004)
    out = loser_eval.falsifier3(panel, hedge=HEDGE)
    assert not out["windows"]["w9_4"]["lower"] and out["falsified"]


def test_average_book_of_cells_that_order_on_different_days():
    days = sessions("2005-02-01", "2005-02-10")
    a = pd.DataFrame({"X": [-1.0, 0.0]}, index=days[[0, 3]])
    b = pd.DataFrame({"X": [-0.5, 0.0]}, index=days[[1, 4]])
    out = loser_eval.average_book([a, b])
    assert list(out.index) == list(days[[0, 1, 3, 4]])
    assert out["X"].tolist() == [-0.5, -0.75, -0.25, 0.0]


def test_both_volumes_come_through_the_loader_unchanged(monkeypatch):
    """``stockpanel.fetch`` makes both series; the loader only adds the SPY close as traded."""
    days = sessions("2005-02-01", "2005-02-10")
    traded, adjusted = (pd.DataFrame(v, index=days, columns=["AAA"]) for v in (5e7, 4e7))

    def fake(start, end, *, corrected=True):
        prices = pd.DataFrame(100.0, index=days, columns=["AAA", "SPY"])
        return {"prices": prices, "rf": pd.Series(0.0, index=days),
                "extra": {"dollar_volume": adjusted, "dollar_volume_traded": traded}}

    monkeypatch.setattr(stockpanel, "fetch", fake)
    monkeypatch.setattr(loser_data.loaders_xasset, "load_etf_panel",
                        lambda *a, **k: pd.DataFrame({"SPY": 100.0}, index=days))
    extra = loser_data.fetch(None, days[-1])["extra"]
    assert extra["dollar_volume_traded"] is traded and extra["dollar_volume"] is adjusted
    assert rule.VOLUME_EXTRA[rule.DECIDING_VOLUME] == "dollar_volume_traded"
    assert rule.VOLUME_EXTRA[rule.BESIDE_VOLUME] == "dollar_volume"
    assert extra["spy_close"].tolist() == [100.0] * len(days)


def test_a_whole_run_on_made_up_data(tmp_path):
    panel = planted(window_move=-0.005, other_move=-0.001, noise=0.01)
    seen = []
    run = loser_eval.run_period(panel, PRE, uncorrected=panel, hedge=HEDGE,
                                keep=lambda out: seen.append(sorted(out["paths"])))
    cells = 8
    assert len(run["paths"]) == 4 * (cells + 1) + 1 and len(seen) >= 5
    assert set(run["shares"]) == {"all_cells", "adjvol_all_cells"}
    whole = run["shares"]["all_cells"]
    assert whole.comparison["correlation"] > 0.99
    assert (whole.shares.drop(columns=HEDGE) <= 0).all().all()  # short whole shares
    assert (whole.shares == np.trunc(whole.shares)).all().all()
    assert registry.count_trials() == 0  # synthetic panels write no row

    loser_eval.save(run, tmp_path / "dev", {"period": "dev"})
    numbers = loser_eval.statistics(loser_eval.load(tmp_path / "dev"), PRE, kind="dev",
                                    factors=None, n_boot=100, registry_figures=False)
    again = loser_eval.statistics(run, PRE, kind="dev", factors=None, n_boot=100,
                                  registry_figures=False)
    a, b = numbers["deciding"], again["deciding"]
    assert a["alpha_spy"]["grid_average"]["t_alpha"] == pytest.approx(
        b["alpha_spy"]["grid_average"]["t_alpha"])
    assert numbers["falsifier2"]["deciding"]["holds"] == again["falsifier2"]["deciding"]["holds"]
    assert set(numbers["whole_shares"]) == {"all_cells", "adjvol_all_cells"}
    loser_eval.write_stats(tmp_path / "dev", numbers)
    assert (tmp_path / "dev" / "stats.json").exists()
