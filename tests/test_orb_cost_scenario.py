"""Cost scenarios of scripts/orb_research.py (DAX CFD vs FDXM-like futures costs)."""

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

from quantdesk.strategies import opening as o

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
_spec = importlib.util.spec_from_file_location("orb_research", ROOT / "scripts" / "orb_research.py")
orb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(orb)

CFD = {"spread": 1.5, "slip_market": 0.5, "slip_stop": 1.0, "commission": 0.0}
BASE = {"market": "EU", "ticker": "X", "mode": "orb", "or_minutes": 5, "entry": "either",
        "stop_atr": 0.5, "exit": "eod", "costs": CFD}


def rt(costs, n=1):
    """Round-trip cost in points of a 'market entry, close exit' day on a gently rising path."""
    days = pd.bdate_range(end="2024-03-14", periods=16)
    frames = []
    for d in days[:-1]:
        i = pd.date_range(f"{d.date()} 09:00", periods=510, freq="1min")
        frames.append(pd.DataFrame({"open": 100.0, "high": 101.0, "low": 99.0, "close": 100.0,
                                    "volume": 1000.0}, index=i))
    last = pd.DataFrame({"open": 100.0, "high": 100.0, "low": 100.0, "close": 100.0,
                         "volume": 1000.0}, index=pd.date_range(f"{days[-1].date()} 09:00",
                                                                 periods=510, freq="1min"))
    last.iloc[0:5, last.columns.get_loc("high")] = [100.2, 100.3, 100.6, 100.5, 100.55]
    last.iloc[0:5, last.columns.get_loc("low")] = [99.9, 100.0, 100.1, 100.3, 100.4]
    last.iloc[0:5, last.columns.get_loc("close")] = [100.1, 100.2, 100.4, 100.45, 100.5]
    last.iloc[5:, last.columns.get_loc("open")] = 100.5
    for c in ("high", "low", "close"):
        last.iloc[5:, last.columns.get_loc(c)] = 100.5
    last.iloc[5, last.columns.get_loc("high")] = 100.7   # breaks the range high 100.6
    bars = pd.concat([*frames, last])
    g = o.build_grid(bars, "EU")
    lg = o.simulate(g, {**BASE, "costs": costs, "cost_mult": n})
    return float(lg.iloc[-1]["cost"])


def test_cfd_scenario_leaves_the_config_costs_unchanged():
    assert orb.apply_cost_scenario(BASE, "cfd") == BASE
    assert orb.apply_cost_scenario(BASE, None) == BASE


def test_futures_scenarios_override_only_costs():
    out = orb.apply_cost_scenario(BASE, "futures")
    assert out["costs"] == orb.COST_SCENARIOS["futures"]
    assert {k: v for k, v in out.items() if k != "costs"} == {k: v for k, v in BASE.items()
                                                              if k != "costs"}
    assert BASE["costs"] == CFD                               # input not mutated
    slip = orb.apply_cost_scenario(BASE, "futures_slip")["costs"]
    assert slip["slip_stop"] > out["costs"]["slip_stop"]


def test_unknown_scenario_is_refused():
    with pytest.raises(ValueError):
        orb.apply_cost_scenario(BASE, "options")


def test_futures_round_trip_is_cheaper_and_double_is_exactly_double():
    f = orb.COST_SCENARIOS["futures"]
    cfd_cost, fut_cost = rt(CFD), rt(f)
    assert 0 < fut_cost < cfd_cost
    # stop entry (spread/2 + slip_stop + commission) + market exit at the close
    assert cfd_cost == pytest.approx((0.75 + 1.0) + (0.75 + 0.5))
    assert fut_cost == pytest.approx((0.5 + 0.25) * 2)
    assert rt(f, n=2) == pytest.approx(2 * fut_cost)
    assert fut_cost < 2.0                                      # about 1.5 points a round trip
