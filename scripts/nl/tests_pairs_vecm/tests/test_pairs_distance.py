"""The distance method on made-up prices."""

import numpy as np
import pytest
from pairs_toys import COSTS, panel_of, run, sessions
from tests_pairs_vecm import distance, select_pairs, simulate
from tests_pairs_vecm.rule import RULE


def stocks(values: np.ndarray) -> select_pairs.Stocks:
    n, m = values.shape
    return select_pairs.Stocks(
        days=sessions(n), names=np.array([f"SYN{k}" for k in range(m)]), close=values,
        raw=values.copy(), dollar=np.full((n, m), 5e7), member=np.ones((n, m), bool),
        sector=np.array(["a"] * (m - 1) + ["b"]))


def test_the_closest_pairs_within_a_sector_with_no_limit_per_name():
    n = 260
    t = np.arange(n)
    base = 10 * (1 + 0.001 * t + 0.02 * np.sin(t / 7))
    values = np.column_stack([base, 3 * base * (1 + 0.0004 * np.sin(t)),     # close to 0
                              base * (1 + 0.001 * np.cos(t)),                 # close to 0 and 1
                              base * (1 + 0.3 * t / n), base])                # far; other sector
    s = stocks(values)
    chosen, funnel = distance.select(s, 255, {**RULE, "distance": {"pairs": 3, "entry": 2.0}})
    assert [(p["x"], p["y"]) for p in chosen] == [("SYN0", "SYN1"), ("SYN0", "SYN2"),
                                                  ("SYN1", "SYN2")]
    assert funnel == {"members": 5, "eligible": 5, "pairs": 6, "selected": 3}
    index = values[3:255, :2] / values[3, :2]
    assert chosen[0]["ssd"] == pytest.approx(float(((index[:, 0] - index[:, 1]) ** 2).sum()))
    assert chosen[0]["sd"] == pytest.approx(float((index[:, 0] - index[:, 1]).std(ddof=1)))


def test_the_indices_restart_on_the_day_before_the_first_fill():
    n, f = 40, 20
    x, y = np.full(n, 20.0), np.full(n, 80.0)
    x[:f - 1] = 33.0                      # what was before F-1 does not count
    x[23:30] = 21.0                       # +5% against y: 2.5 sd
    x[30:] = 19.9                         # crossed
    s = stocks(np.column_stack([x, y, x]))
    chosen = {"x": "SYN0", "y": "SYN1", "sd": 0.02, "rank": 1, "sector": "a"}
    pair = distance._pair(s, {"SYN0": 0, "SYN1": 1}, {"SYN0": 0, "SYN1": 1}, f, None, chosen)
    assert pair.offset == f - 1 and pair.z[0] == 0 and pair.weights == (0.5, 0.5)
    panel = panel_of({"SYN0": x, "SYN1": y})
    ledger = simulate.book(panel, [simulate.Cohort(f, None, (pair,))], distance.cell(), COSTS)
    one = ledger.trades.iloc[0]
    assert (one["entry_date"], one["exit_date"]) == (panel.prices.index[24],
                                                     panel.prices.index[31])
    assert one["side"] == "short_x" and one["z_entry"] == pytest.approx(2.5)
    assert one["gross_at_entry"] == pytest.approx((1 / 6) / 20)
    result, _ = run(panel, [simulate.Cohort(f, None, (pair,))],
                    {"entry": 2.0, "exit": "zero", "stop": "none"})
    assert result.diagnostics["pairs"]["largest_difference_to_the_ledger"] < 1e-12


def test_no_entry_at_exactly_two_standard_deviations_and_no_cap():
    assert distance.cell().cap == np.inf and distance.cell().entry == 2.0
    z = np.array([0.0, 2.0, 2.0, 9.0, 9.0, 9.0])
    pair = simulate.Pair(0, 1, 0, z, (0.5, 0.5), {"x": "SYN0", "y": "SYN1"})
    sched = simulate.schedule([simulate.Cohort(1, None, (pair,))], distance.cell(),
                              np.full((6, 2), 10.0))
    assert [(t.entry, t.side) for t in sched.trades] == [(4, 1)]
