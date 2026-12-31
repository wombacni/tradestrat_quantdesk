# ruff: noqa: E501, B905
"""Round 9 of cross_asset on made-up numbers: a planted lasting merit is found, a level is told apart, nothing looks ahead."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402
import r09_measure as M  # noqa: E402

CFG = B.config()
FAMILY = np.array([v[0] for v in CFG["rules"].values()])
NEAR, FAR = CFG["near"], CFG["far"]


def world(kind: str, years: int, size: float, seed: int) -> np.ndarray:
    """Merit by year and rule: noise of one, and nothing, a level or a moving merit of ``size`` that halves in two years."""
    g = np.random.default_rng(seed)
    n = len(FAMILY)
    noise = g.normal(size=(years, n))
    if kind == "none":
        return noise
    if kind == "level":
        return noise + size * g.normal(size=n)
    phi, x = 0.5**0.5, np.zeros((years, n))
    x[0] = g.normal(size=n)
    for y in range(1, years):
        x[y] = phi * x[y - 1] + np.sqrt(1 - phi**2) * g.normal(size=n)
    return noise + size * x


def test_family_counts_once_and_twins_change_nothing():
    m = world("level", 30, 1.0, 1)
    k = M.links(M.ranks(m, FAMILY), FAMILY)
    j = int(np.flatnonzero(FAMILY == "last_month")[0])
    twin, fam = (
        np.column_stack([m, m[:, j], m[:, j]]),
        np.append(FAMILY, ["last_month", "last_month"]),
    )
    assert np.allclose(k, M.links(M.ranks(twin, fam), fam), atol=1e-9)
    assert np.allclose(np.diagonal(k), 1)
    w = M.weights(np.ones((1, len(FAMILY)), bool), FAMILY)[0]
    assert all(abs(w[FAMILY == f].sum() - 1) < 1e-12 for f in set(FAMILY))


def test_link_is_the_plain_correlation_where_all_weigh_the_same():
    x = np.random.default_rng(2).normal(size=(4, 9))
    k = M.links(x, np.arange(9))
    assert np.allclose(k, np.corrcoef(x))
    x[0, 0] = np.nan
    assert M.links(x, np.arange(9))[0, 1] == pytest.approx(np.corrcoef(x[0, 1:], x[1, 1:])[0, 1])


def test_lasting_merit_is_found_and_none_is_not():
    rng = np.random.default_rng(3)
    for kind, low in (("level", True), ("moving", True), ("none", False)):
        k = M.links(M.ranks(world(kind, 60, 1.0, 4), FAMILY), FAMILY)
        p = M.chance_flipped(k, NEAR, 400, rng)
        assert (p < 0.01) == low, (kind, p)


def test_level_and_moving_merit_are_told_apart():
    rng = np.random.default_rng(5)
    got = {}
    for kind in ("level", "moving"):
        k = np.mean(
            [M.links(M.ranks(world(kind, 90, 1.0, s), FAMILY), FAMILY) for s in range(20)], axis=0
        )
        near, far = M.mean_link(M.by_start(k, [1, 2])), M.mean_link(M.by_start(k, FAR))
        got[kind] = (near, far, float((M.shuffled(k, [1, 2], 200, rng) >= near).mean()))
        if kind == "moving":
            curve = [M.mean_link(M.by_start(k, [d])) for d in range(1, 11)]
            level, move, half = M.half_life(np.array(curve), range(1, 11))
            assert 1.0 <= half <= 4.0 and move > 0.2 and abs(level) < 0.1
    assert abs(got["level"][0] - got["level"][1]) < 0.05 and got["level"][2] > 0.05
    assert got["moving"][0] > got["moving"][1] + 0.15 and got["moving"][2] < 0.02


def test_drawn_links_with_every_year_and_family_once_are_the_link():
    m = world("moving", 31, 1.0, 13)
    m[:9, 2] = np.nan
    r = M.ranks(m, FAMILY)
    plain = M.mean_link(M.by_start(M.links(r, FAMILY), NEAR))
    q = [M.pieces(r, FAMILY, NEAR)]
    one = np.ones((1, 6), int)
    assert M.drawn_links(q, np.arange(31)[None, :], one)[0] == pytest.approx(plain)
    twice = M.drawn_links(q, np.arange(31)[None, :], 2 * one)[0]
    assert twice == pytest.approx(plain)
    picks, mixes = M.drawn_years(31, 5, 300, np.random.default_rng(1)), M.drawn_mixes(6, 300, np.random.default_rng(2))
    wide, _, seen = M.differ([q, q, q], picks, mixes)
    assert wide == pytest.approx(0) and np.allclose(seen, plain)


def test_family_mean_taken_off_leaves_nothing_of_a_family_level():
    g = np.random.default_rng(6)
    level = {f: g.normal() * 3 for f in set(FAMILY)}
    m = g.normal(size=(80, len(FAMILY))) + np.array([level[f] for f in FAMILY])
    assert M.mean_link(M.by_start(M.links(M.ranks(m, FAMILY), FAMILY), NEAR)) > 0.5
    rest = M.without_family(m, FAMILY)
    assert abs(M.mean_link(M.by_start(M.links(M.ranks(rest, FAMILY), FAMILY), NEAR))) < 0.06
    assert np.isnan(rest[:, FAMILY == "last_month"]).all()


def test_size_does_not_hang_on_the_sign_of_a_rule():
    m = world("level", 40, 1.0, 7)
    s = np.where(np.random.default_rng(8).random(m.shape[1]) < 0.5, -1.0, 1.0)
    a, b = (M.mean_link(M.by_start(M.links(x, FAMILY, centre=False), NEAR)) for x in (m, m * s))
    assert a == pytest.approx(b) and 0.4 < a < 2.0


def test_following_uses_no_later_year():
    past, pays = world("level", 30, 1.0, 9), world("level", 30, 1.0, 10)
    a = M.follow(past, pays, FAMILY, 5, 3)
    p2, q2 = past.copy(), pays.copy()
    p2[20:], q2[21:] = 9.0, -9.0
    b = M.follow(p2, q2, FAMILY, 5, 3)
    for n in a:
        assert np.array_equal(a[n][:21], b[n][:21], equal_nan=True)


# --- the build ---------------------------------------------------------------------------------------------------------


def panel(years: int = 14, members: int = 12, drift: float = 0.0, seed: int = 11) -> pd.DataFrame:
    g = np.random.default_rng(seed)
    days = pd.bdate_range("2000-01-03", periods=years * 261)
    common = g.normal(0, 0.006, (len(days), 1))
    x = common + g.normal(0, 0.008, (len(days), members)) + drift * np.linspace(-1, 1, members)
    return pd.DataFrame(x, days, [f"m{i}" for i in range(members)])


def test_a_planted_strength_is_found_by_the_rules_and_lasts():
    b = B.book(panel(drift=0.0012), CFG)
    m = B.merit_years(B.merit_months(b["ret"], b["market"], CFG), CFG)
    assert m["ret_12_1"].dropna().mean() > 1.5 and m["ret_60_12"].dropna().mean() < -1.5
    m = m.dropna(how="all").dropna(axis=1, how="all")
    fam = np.array([CFG["rules"][c][0] for c in m.columns])
    assert M.mean_link(M.by_start(M.links(M.ranks(m.to_numpy(), fam), fam), [1, 2, 3])) > 0.3


def test_weights_see_nothing_after_the_last_but_one_session():
    r = panel()
    a = B.book(r, CFG, keep=True)["weights"]
    ends = B.month_ends(r.index)
    h = 100
    cut = r.copy()
    cut.iloc[ends[h - 1] :] = np.random.default_rng(1).normal(
        0, 0.05, cut.iloc[ends[h - 1] :].shape
    )
    b = B.book(cut, CFG, keep=True)["weights"]
    names = [n for n in CFG["rules"] if (h, n) in a]
    assert len(names) >= 20
    for n in names:
        assert np.allclose(a[(h, n)], b[(h, n)]), n


def test_merit_of_a_year_knows_no_later_year_and_no_earlier_book_changes():
    r = panel()
    m = {}
    for k in (0, 1):
        x = r.copy()
        if k:
            x.loc["2010":] = x.loc["2010":] * -3
        b = B.book(x, CFG)
        m[k] = B.merit_years(B.merit_months(b["ret"], b["market"], CFG), CFG)
    assert np.allclose(m[0].loc[:2009], m[1].loc[:2009], equal_nan=True)
    assert not np.allclose(m[0].loc[2010:], m[1].loc[2010:], equal_nan=True)


def test_book_by_hand():
    r = panel()
    b = B.book(r, CFG, keep=True)
    ends = B.month_ends(r.index)
    h = 60
    s = ends[h - 1] - 1
    past = (1 + r.iloc[s - 251 : s - 20]).prod() - 1
    vol = r.iloc[s - 251 : s + 1].std(ddof=0)
    o = past.sort_values().index
    w = pd.Series(0.0, r.columns)
    w[o[:4]], w[o[-4:]] = (
        -(1 / vol[o[:4]]) / (1 / vol[o[:4]]).sum(),
        (1 / vol[o[-4:]]) / (1 / vol[o[-4:]]).sum(),
    )
    assert np.allclose(b["weights"][(h, "ret_12_1")], w)
    month = (1 + r.iloc[ends[h - 1] + 1 : ends[h] + 1]).prod() - 1
    when = r.index[ends[h]] + pd.offsets.MonthEnd(0)
    assert b["ret"].loc[when, "ret_12_1"] == pytest.approx(float(w @ month))
    gone = b["weights"][(h - 1, "ret_12_1")]
    assert b["trades"].loc[when, "ret_12_1"] == pytest.approx(float(np.abs(w - gone).sum()))


def test_market_part_and_cost_are_taken_off():
    g = np.random.default_rng(12)
    idx = pd.date_range("2000-01-31", periods=240, freq="ME")
    mk = pd.Series(g.normal(0.01, 0.05, 240), idx)
    ret = pd.DataFrame({"a": 0.8 * mk + g.normal(0, 0.02, 240)})
    z = B.merit_months(ret, mk, CFG)
    assert abs(np.corrcoef(z["a"].dropna(), mk[z["a"].notna()])[0, 1]) < 0.15
    dear = B.merit_months(ret, mk, CFG, pd.DataFrame({"a": np.full(240, 0.002)}, idx))
    assert (z["a"] - dear["a"]).dropna().mean() == pytest.approx(0.1, abs=0.02)
    y = B.merit_years(z, CFG)
    assert y["a"].loc[2005] == pytest.approx(z["a"].loc["2005"].mean() * 12**0.5)


def test_no_year_after_2021_can_enter():
    assert (
        str(CFG["end"]) == "2021-12-31"
        and CFG["years"][1] == 2021
        and CFG["coins"]["years"][1] == 2024
    )
