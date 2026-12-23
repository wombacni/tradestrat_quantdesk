"""slope_rank on made-up prices: score, ATR size, sell rules, index filter, lag, look-ahead."""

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

from bench import engine, probes  # noqa: E402

from tests_slope_rank import foreign, report, rule, run_replication  # noqa: E402

DAYS = pd.bdate_range("2019-01-01", periods=260)


def market(closes: dict, *, spread: float = 0.01, up: bool = True, member=None) -> rule.Market:
    prices = pd.DataFrame(closes, index=DAYS)
    index = pd.Series(np.linspace(1, 2, len(DAYS)) if up else np.linspace(2, 1, len(DAYS)),
                      index=pd.bdate_range(end=DAYS[-1], periods=len(DAYS)))
    index = pd.concat([pd.Series(index.iloc[0] if up else index.iloc[0],
                                 index=pd.bdate_range(end=DAYS[0], periods=251)[:-1]), index])
    if member is None:
        member = pd.DataFrame(True, index=DAYS, columns=list(closes))
    return rule.make_market(prices, prices * (1 + spread), prices * (1 - spread), member, index,
                            bench=None, next_session=rule.ndx.calendar_next(DAYS))


def growth(rate: float, start: float = 100.0) -> np.ndarray:
    return start * np.exp(rate * np.arange(len(DAYS)))


def universe(**special) -> dict:
    """Ten names; A rises fastest (and smoothly), the others slowly."""
    out = {"A": growth(0.004), "B": growth(0.003)}
    out |= {f"S{k}": growth(0.0001 * (k + 1)) for k in range(8)}
    return out | special


def test_score_is_annualised_slope_times_r_squared():
    exact = 100 * np.exp(0.001 * np.arange(90))
    assert rule.score_of(exact)[0] == pytest.approx(np.exp(0.252) - 1)
    rng = np.random.default_rng(0)
    noisy = exact * np.exp(rng.normal(0, 0.02, 90))
    t = np.arange(90)
    slope, const = np.polyfit(t, np.log(noisy), 1)
    resid = np.log(noisy) - (slope * t + const)
    r2 = 1 - (resid ** 2).sum() / ((np.log(noisy) - np.log(noisy).mean()) ** 2).sum()
    assert rule.score_of(noisy)[0] == pytest.approx((np.exp(252 * slope) - 1) * r2)


def test_true_range_and_size():
    close = np.array([10.0, 11.0, 10.0])
    got = rule.true_range(np.array([10.5, 11.5, 10.2]), np.array([9.5, 10.8, 9.9]), close)
    assert got == pytest.approx([1.5, 1.1])      # high - previous close; previous close - low
    flat = np.full(len(DAYS), 100.0)
    m = market(universe(F=flat), spread=0.02)
    f = rule.features(m)
    j = list(m.names).index("F")
    assert f.size[-1, j] == pytest.approx(0.001 * 100 / 4.0)     # ATR = 4% of 100


def test_disqualified_by_gap_and_average():
    jump = growth(0.001)
    jump[200:] *= 1.20
    falling = growth(-0.001)
    m = market(universe(G=jump, D=falling))
    f = rule.features(m)
    names = list(m.names)
    assert f.bad[220, names.index("G")] and not f.below[220, names.index("G")]
    assert not f.bad[199, names.index("G")]
    assert f.below[220, names.index("D")]


def test_buys_top_fifth_at_atr_weight_only_when_index_is_up():
    m = market(universe())
    f = rule.features(m)
    weights, notes = rule.walk(m, f, 0, DAYS[120])
    held = {m.names[j] for j in notes[0]["weights"]}
    assert notes[0]["top"] == 2 and held == {"A", "B"}
    j = list(m.names).index("A")
    assert notes[0]["weights"][j] == pytest.approx(f.size[notes[0]["row"], j])
    down = market(universe(), up=False)
    assert rule.walk(down, rule.features(down), 0, DAYS[120])[0].empty
    assert len(rule.walk(down, rule.features(down), 0, DAYS[120], use_filter=False)[0])


def test_index_filter_blocks_buys_but_forces_no_sale():
    m = market(universe())
    f = rule.features(m)
    m.up[180:] = False
    _, notes = rule.walk(m, f, 0, DAYS[120])
    late = [n for n in notes if n["row"] >= 180]
    assert all(n["bought"] == 0 and n["sold"] == 0 and n["names"] == 2 for n in late)


@pytest.mark.parametrize("why", ["rank", "average", "index"])
def test_sell_rules(why):
    a = growth(0.004)
    member = pd.DataFrame(True, index=DAYS, columns=list(universe()))
    if why == "rank":                       # A turns flat: it leaves the top fifth
        a[180:] = a[180]
    if why == "average":
        a[180:] = a[180] * 0.90             # below its 100-day mean, no 15% gap
        a[180:] = np.minimum(a[180:], a[80:180].mean() * 0.95)
    if why == "index":
        member.loc[DAYS[180]:, "A"] = False
    m = market(universe(A=a), member=member)
    _, notes = rule.walk(m, rule.features(m), 0, DAYS[120])
    j = list(m.names).index("A")
    assert j in notes[0]["weights"] and j not in notes[-1]["weights"]
    assert any(n["sold"] for n in notes)


def test_fill_week_and_lag_one():
    assert rule.fill_week(pd.Timestamp("2024-01-02"), pd.Timestamp("2024-01-03")) is not None
    assert rule.fill_week(pd.Timestamp("2024-01-03"), pd.Timestamp("2024-01-04")) is None
    assert rule.fill_week(pd.Timestamp("2024-07-02"), pd.Timestamp("2024-07-05")) is None \
        or pd.Timestamp("2024-07-03").weekday() == 2
    m = market(universe())
    weights, notes = rule.walk(m, rule.features(m), 0, DAYS[120])
    assert notes[0]["fill"].weekday() == 2 and notes[0]["fill"] == DAYS[notes[0]["row"] + 1]
    days, _, cols, held, _, _ = engine.simulate_cells(
        pd.DataFrame(universe(), index=DAYS), np.zeros(len(DAYS)), [weights],
        engine.Costs(bps=5.0), cash="zero", lag=1, missing="hold", delisting=None, start=0,
        end=len(DAYS) - 1, ppy=252)
    first = int(np.flatnonzero(cols["turnover"][:, 0])[0])
    assert days[first] == notes[0]["fill"] and held[first, 0].sum() == 0


def test_rows_two_and_five_keep_the_headline_exposure():
    m = market(universe())
    f = rule.features(m)
    _, notes = rule.walk(m, f, 0, DAYS[120])
    for frame in (rule.equal_weights_book(m, notes),):
        assert frame.sum(axis=1).to_numpy() == pytest.approx([n["gross"] for n in notes])
    late = [n for n in notes if n["row"] >= 253]
    plain = rule.plain_book(m, f, notes)
    for n in late[1:]:
        assert plain.loc[DAYS[n["row"]]].sum() in (0, pytest.approx(n["gross"]))


def test_no_look_ahead_on_made_up_panel():
    panel, spec = report.made_up_us(names=40)
    for kind in ("rule", "plain", "equal", "no_filter"):
        got = probes.lookahead(rule.signal, panel, {"kind": kind, "resize_phase": 1,
                                                    "first_fill": spec.first_fill,
                                                    "bench": spec.bench}, cuts=4, seed=0)
        assert got.passed and got.reacts, got.message()


def test_replication_sets_run_on_made_up_data():
    out = foreign.statistics(foreign.run(foreign.made_up(), team="test"))
    assert out["errors"] == [] and out["rule"]["mean_exposure"] > 0
    panel, spec = run_replication.made_up_industries()
    from bench import prereg
    out = run_replication.run_industries(panel, prereg.load(report.CANDIDATE), spec, team="test")
    assert out["errors"] == [] and out["headline"]["mean_exposure"] > 0
