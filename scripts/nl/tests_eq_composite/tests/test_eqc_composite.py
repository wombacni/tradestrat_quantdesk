"""Toy data with hand-computed answers for the frozen rule of eq_composite."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[4]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import series  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_eq_composite import composite as c  # noqa: E402
from tests_eq_composite import run_dev  # noqa: E402

TEXT = ROOT / "docs" / "research" / "next-level" / "prereg" / "eq_composite.md"


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """(temporary project root, temporary ``ext`` data folder): nothing real can be touched.
    Kept here and not in a conftest.py: the bench tests import their own by that name."""
    root, ext = tmp_path / "nlroot", tmp_path / "ext"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    ext.mkdir()
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_EXT", str(ext))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root, ext


def months(n, start="2006-01-31"):
    return pd.date_range(start, periods=n, freq="ME", name="date")


# ------------------------------------------------------------------------------- the table
def test_signal_table_is_the_frozen_text():
    after = TEXT.read_text().split("| Group | JKP | OSAP | one-way turnover a year assumed |")[1]
    rows = [line for line in after.split("\n")[2:]]
    seen = {}
    for line in rows:
        if not line.startswith("|"):
            break
        label, jkp, osap, turn = [x.strip() for x in line.strip("|").split("|")]
        name, kind = re.match(r"(.*) \((price|fundamental)\)$", label).groups()
        seen[name] = kind
        group = c.GROUPS[name]
        assert group.jkp == tuple((s.split()[0], {"+": 1, "-": -1}[s.split()[1]])
                                  for s in jkp.split(", "))
        assert group.osap == tuple(osap.split(", "))
        assert group.turnover == int(turn.rstrip("%")) / 100
    assert list(seen) == list(c.GROUPS)
    assert c.PRICE_FIVE == tuple(n for n, k in seen.items() if k == "price")
    assert c.FUNDAMENTAL_FIVE == tuple(n for n, k in seen.items() if k == "fundamental")
    assert set(c.GROUP_SETS["all_ten"]) == set(seen) and len(seen) == 10
    assert len(c.JKP_SIGNS) == 21 == len(c.OSAP_SIGNALS)
    assert not {"Beta", "BetaFP"} & set(c.OSAP_SIGNALS)


# ------------------------------------------------------------------------------- long legs
def test_jkp_long_leg_is_tercile_3_for_plus_and_1_for_minus():
    ports = pd.DataFrame({f"{n}|{p}": [p / 100] for n in c.JKP_SIGNS for p in (1, 2, 3)},
                         index=months(1))
    legs = c.jkp_long_legs(ports).iloc[0]
    minus = {"ivol_capm_252d", "beta_60m", "ret_60_12", "chcsho_12m", "netis_at", "at_gr1",
             "noa_at", "oaccruals_at", "taccruals_at"}
    for name, value in legs.items():
        assert value == (0.01 if name in minus else 0.03), name


def test_osap_long_leg_is_the_mean_of_deciles_8_9_10():
    ports = pd.DataFrame({f"{s}|{p}": [0.5, 0.5] for s in c.OSAP_SIGNALS
                          for p in ("01", "08", "09", "10")}, index=months(2))
    ports["GP|08"], ports["GP|09"], ports["GP|10"] = 0.01, 0.02, 0.06
    ports.loc[ports.index[1], "GP|09"] = np.nan
    legs = c.osap_long_legs(ports)
    assert legs["GP"].iloc[0] == pytest.approx(0.03, abs=1e-15)
    assert np.isnan(legs["GP"].iloc[1])  # one of the three missing: no long leg that month
    assert legs["BM"].tolist() == [0.5, 0.5]


# ------------------------------------------------------------------------------- groups
def test_a_missing_signal_is_left_out_of_its_group_and_logged():
    legs = pd.DataFrame({"ivol_capm_252d": [0.02, 0.04], "beta_60m": [0.06, np.nan],
                         "ret_12_1": [0.01, 0.01]}, index=months(2))
    groups = ("momentum", "low risk")
    g = c.group_returns(legs, groups, "jkp")
    assert g["low risk"].tolist() == pytest.approx([0.04, 0.04])
    assert c.missing_signals(legs, groups, "jkp") == [
        {"date": "2006-02-28", "group": "low risk", "signal": "beta_60m"}]


def test_monthly_reset_is_the_equal_mean_every_month():
    g = pd.DataFrame({"a": [0.10, 0.00, -0.50, 0.20], "b": [0.00, 0.21, 0.10, 0.00]},
                     index=months(4))
    path, w = c.combine(g, "monthly")
    assert path.tolist() == pytest.approx([0.05, 0.105, -0.20, 0.10], abs=1e-15)
    assert (w == 0.5).all().all()


def test_quarterly_drift_by_hand():
    g = pd.DataFrame({"a": [0.10, 0.00, -0.50, 0.20], "b": [0.00, 0.21, 0.10, 0.00]},
                     index=months(4))
    path, w = c.combine(g, "quarterly")
    # January: halves, 5%. Sub-accounts 1.1 and 1.0.
    # February: 1.0/2.1 x 21% = 10%. Sub-accounts 1.1 and 1.21.
    # March: (1.1 x -50% + 1.21 x 10%) / 2.31 = -13/70. Reset at the end of March.
    # April: halves again, 10%.
    assert path.tolist() == pytest.approx([0.05, 0.10, -13 / 70, 0.10], abs=1e-15)
    assert w.iloc[1].tolist() == pytest.approx([1.1 / 2.1, 1.0 / 2.1])
    assert w.iloc[2].tolist() == pytest.approx([1.1 / 2.31, 1.21 / 2.31])
    assert w.iloc[3].tolist() == [0.5, 0.5]
    # the quarter compounds to the mean of the two buy-and-hold sub-accounts
    assert np.prod(1 + path.iloc[:3]) == pytest.approx((1.1 * 1.0 * 0.5 + 1.0 * 1.21 * 1.1) / 2)


def test_quarterly_resets_at_the_ends_of_march_june_september_december():
    rng = np.random.default_rng(1)
    g = pd.DataFrame(rng.normal(0, 0.05, (36, 3)), index=months(36), columns=list("abc"))
    _, w = c.combine(g, "quarterly")
    equal = np.isclose(w, 1 / 3).all(axis=1)
    assert list(w.index[equal].month) == [1, 4, 7, 10] * 3


def test_a_group_without_a_value_keeps_its_share():
    g = pd.DataFrame({"a": [0.2, 0.1, 0.0], "b": [0.0, np.nan, 0.0]}, index=months(3))
    path, w = c.combine(g, "quarterly")
    assert path.tolist() == pytest.approx([0.1, 0.1, 0.0])
    assert w.iloc[1].tolist() == [1.0, 0.0]
    assert w.iloc[2].tolist() == pytest.approx([1.2 / 2.2, 1.0 / 2.2])


# ------------------------------------------------------------------------------- costs
def test_costs_are_mean_turnover_times_two_sides_times_5bp():
    assert c.turnover(c.GROUP_SETS["price_five"]) == pytest.approx(3.6)    # 300,300,100,100,1000
    assert c.turnover(c.GROUP_SETS["fundamental_five"]) == pytest.approx(0.5)
    assert c.turnover(c.GROUP_SETS["all_ten"]) == pytest.approx(2.05)
    assert c.monthly_cost(c.GROUP_SETS["price_five"]) == pytest.approx(0.0003, abs=1e-18)
    assert c.monthly_cost(c.GROUP_SETS["fundamental_five"]) == pytest.approx(0.0005 / 12)
    assert c.monthly_cost(c.GROUP_SETS["all_ten"]) == pytest.approx(0.00205 / 12)


def test_the_engine_subtracts_the_cost_and_nothing_else():
    days = months(2)
    panel = synthetic_panel(pd.DataFrame({"SYN": [100.0, 101.0]}, index=days),
                            pd.Series([0.001, 0.002], index=days), ppy=12)
    active = pd.Series([0.01, -0.02], index=days)
    cost = pd.Series(0.0003, index=days)
    out = series.run_series(panel, active, info=None, cost=cost, lag=0, cash="zero",
                            basis="excess", note="toy")
    # net = (1 + active + rf)(1 - cost) - 1; excess = net - rf = active - cost (1 + active + rf)
    assert out.daily["excess"].tolist() == pytest.approx(
        [0.01 - 0.0003 * 1.011, -0.02 - 0.0003 * 0.982], abs=1e-15)
    assert out.daily["excess_2x"].tolist() == pytest.approx(
        [0.01 - 0.0006 * 1.011, -0.02 - 0.0006 * 0.982], abs=1e-15)


# ------------------------------------------------------------------------------- the grid
def test_us_cells_composite_minus_market_of_the_same_source():
    days = months(3)
    legs = {"jkp": pd.DataFrame(0.02, index=days, columns=list(c.JKP_SIGNS)),
            "osap": pd.DataFrame(0.05, index=days, columns=list(c.OSAP_SIGNALS))}
    markets = {"jkp": pd.Series(0.015, index=days), "osap": pd.Series(0.01, index=days)}
    cells = [{"groups": "price_five", "source": s, "reset": "monthly"} for s in c.SOURCES]
    frames, _, missing = c.us_cells(cells, legs, markets)
    np.testing.assert_allclose(frames["active"].to_numpy(), [[0.005, 0.04]] * 3, atol=1e-15)
    np.testing.assert_allclose(frames["cost"].to_numpy(), 0.0003, atol=1e-18)
    assert all(v == [] for v in missing.values())


def test_replication_long_short_no_further_sign_and_equal_over_countries():
    days = months(3)
    columns = [f"{k}|{n}" for k in ("aaa", "bbb") for n in c.JKP_SIGNS]
    f = pd.DataFrame(0.0, index=days, columns=columns)
    f[[x for x in columns if x.startswith("aaa|")]] = 0.02
    f[[x for x in columns if x.startswith("bbb|")]] = -0.01
    f.loc[days[2], [x for x in columns if x.startswith("bbb|")]] = np.nan  # no country b
    f.loc[days[0], "aaa|beta_60m"] = 0.14  # direction -1 in the paper, taken as it stands
    cells = [{"groups": "price_five", "reset": "monthly"}]
    pooled, by_country, counts = c.pooled_long_short(cells, f, ("aaa", "bbb"))
    a = by_country[c.combo_key(cells[0])]["aaa"]
    # momentum, residual, reversal, seasonality 2%; low risk (2% + 14%) / 2 = 8%
    assert a.iloc[0] == pytest.approx((0.02 * 4 + 0.08) / 5)
    assert pooled.iloc[0, 0] == pytest.approx((a.iloc[0] - 0.01) / 2)
    assert pooled.iloc[1, 0] == pytest.approx(0.005)
    assert pooled.iloc[2, 0] == pytest.approx(0.02)          # only country a has a composite
    assert counts["countries"].tolist() == [2, 2, 1]
    assert counts["signals_aaa"].iloc[0] == 21
    gone = c.missing_country_signals(f, ("aaa", "bbb"))
    assert len(gone) == 21 and {(x["date"], x["country"]) for x in gone} == {("2006-03-31", "bbb")}


# ------------------------------------------------------------------------------- look-ahead
def toy_panel(seed=0, n=48, start="2006-01-31"):
    """What ``run_dev.build`` reads, made up."""
    rng = np.random.default_rng(seed)
    days = months(n, start)

    def noise(columns):
        return pd.DataFrame(rng.normal(0.008, 0.05, (n, len(columns))), index=days,
                            columns=columns)

    extra = {
        "jkp_ports": noise([f"{s}|{p}" for s in c.JKP_SIGNS for p in (1, 2, 3)]),
        "osap_ports": noise([f"{s}|{p}" for s in c.OSAP_SIGNALS for p in c.OSAP_LONG]),
        "markets": pd.DataFrame({"jkp_mkt_excess": rng.normal(0.006, 0.04, n),
                                 "ff_mkt_rf": rng.normal(0.006, 0.04, n),
                                 "rf": rng.uniform(0.0, 0.004, n)}, index=days),
    }
    return synthetic_panel(pd.DataFrame({"SYN": 100 + np.arange(n, dtype=float)}, index=days),
                           extra["markets"]["rf"], extra=extra, ppy=12)


CELLS = [{"groups": g, "source": s, "reset": r} for g in c.GROUP_SETS for s in c.SOURCES
         for r in c.RESETS]


@pytest.mark.parametrize("m", [0, 1, 2, 3, 17, 30, 46])
def test_later_returns_change_neither_the_composite_up_to_m_nor_the_weights_of_m_plus_1(m):
    a = run_dev.build(toy_panel(), CELLS)
    changed = toy_panel()
    for name in ("jkp_ports", "osap_ports", "markets"):
        changed.extra[name].iloc[m + 1 :] *= -3.0
    b = run_dev.build(changed, CELLS)
    for key in a["composite"].columns:
        pd.testing.assert_series_equal(a["composite"][key].iloc[: m + 1],
                                       b["composite"][key].iloc[: m + 1], rtol=0, atol=1e-15)
        pd.testing.assert_frame_equal(a["weights"][key].iloc[: m + 2],
                                      b["weights"][key].iloc[: m + 2], rtol=0, atol=1e-15)
        assert not np.allclose(a["composite"][key].iloc[m + 1 :], b["composite"][key].iloc[m + 1 :])


def test_the_probe_passes_the_rule_and_catches_a_leak(monkeypatch):
    class Probe:  # a synthetic panel cannot be turned into a probe panel with other extras
        def __init__(self, panel, extra=None):
            self.prices, self.eval_start = panel.prices, panel.eval_start
            self.eval_end, self.extra = panel.eval_end, panel.extra if extra is None else extra

        def with_prices(self, prices, extra=None):
            return Probe(self, extra)

    good = run_dev.lookahead_probe(Probe(toy_panel()), CELLS)
    assert good["passed"] and good["reacts"]

    honest = c.combine

    def leaky(returns, reset):  # weights by the month's own return: not knowable beforehand
        path, weights = honest(returns, reset)
        w = 1 + returns.fillna(0).shift(-1).fillna(0)
        w = w.div(w.sum(axis=1), axis=0)
        return (w * returns).sum(axis=1), w

    monkeypatch.setattr(c, "combine", leaky)
    assert not run_dev.lookahead_probe(Probe(toy_panel()), CELLS)["passed"]


# ------------------------------------------------------------------------------- falsifiers
@pytest.mark.parametrize("active, t, low, weak", [(0.02, 2.5, False, False),
                                                  (0.009, 2.5, True, False),
                                                  (0.02, 1.9, False, True),
                                                  (-0.01, -1.0, True, True)])
def test_falsifier_one(active, t, low, weak):
    out = run_dev.falsifiers({"average": {"net_active_ann": active, "alpha_t_lower": t}})
    assert (out["below_1_percent"], out["alpha_t_below_2"]) == (low, weak)
    assert out["falsified_in_development"] == (low or weak)
