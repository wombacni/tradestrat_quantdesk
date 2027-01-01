"""masters-r12, second build of the rule: its timing, its arithmetic and its lines, all on invented
data. No test reads a real price.

The share of invented worlds that pass the lines of the first check:

    python tests/test_ma_positions_rule.py chances 200
    python tests/test_ma_positions_rule.py account 200 0.0151
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/masters"


def module(name: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
        sys.modules[name] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sys.modules[name])
    return sys.modules[name]


rule = module("r12_rule")
CFG = rule.settings()
GOODS = rule.not_thin()
COST = rule.costs()
CLOSED = CFG["first_check"]["counted_years"]
LATE = list(range(2015, 2022))

# ------------------------------------------------------------------------------ invented worlds

PUSH, LOUD, AFTER = 0.30, 1.5, 4
SHAPE = {"yearly": 0.255, "common": 0.15, "unit": 0.55, "cost": 2}  # goods of a unit are tied
UNITS = [rule.ground()[g]["unit"].replace("corn_oats", "corn") for g in GOODS]


def world(
    seed: int,
    kind: str,
    size: float | tuple = 0.0,
    start="1992-10-01",
    end="2014-12-31",
    holes=0.0,
    shape=SHAPE,
):
    """Goods whose weekly move is a push by funds plus news; hedgers take the other side.

    ``none``: nothing follows. ``goes_on``: the whole move goes on for four weeks, positions are
    tied to it but add nothing. ``comes_back``: the push comes back, the news goes on.
    ``mixed``: the whole move goes on and the push comes back, each with its own size.
    ``size``: drift a day, in daily swings, per normal weekly move. At each roll the new contract
    starts again at one price, where a round trip costs ``cost`` times the usual.
    """
    rng = np.random.default_rng([12, seed])
    days = pd.bdate_range(start, end)
    n, daily = len(GOODS), shape["yearly"] / np.sqrt(252)
    of = np.unique(UNITS, return_inverse=True)[1]

    def moves() -> np.ndarray:
        one = np.sqrt(shape["common"]) * rng.standard_normal((len(days), 1))
        unit = np.sqrt(shape["unit"]) * rng.standard_normal((len(days), of.max() + 1))[:, of]
        own = 1 - shape["common"] - shape["unit"]
        return one + unit + np.sqrt(own) * rng.standard_normal((len(days), n))

    push, news = np.sqrt(PUSH) * moves(), np.sqrt(1 - PUSH) * moves()
    week = np.cumsum(days.day_of_week == 1) - (days.day_of_week == 1)  # ends with the Tuesday
    weeks = week.max() + 1
    add = np.zeros((weeks, n))
    np.add.at(add, week, push)
    a, add = add / np.sqrt(5), np.zeros((weeks, n))
    np.add.at(add, week, news)
    b = add / np.sqrt(5)
    if kind == "mixed":  # size = (the whole move goes on, the push comes back)
        follow = size[0] * (a + b) - size[1] * a
    else:
        follow = {"none": 0 * a, "goes_on": a + b, "comes_back": b - a}[kind] * size
    drift = np.zeros((weeks, n))
    for k in range(1, AFTER + 1):
        drift[k:] += follow[:-k]
    noise = rng.standard_normal((weeks, n))
    if kind in ("comes_back", "mixed"):
        q = -(LOUD * a / np.sqrt(PUSH) + noise)
    else:  # the same tie to the week's move, but with the whole of it
        t = np.sqrt(PUSH) * LOUD / np.sqrt(LOUD**2 + 1)
        q = -(t * (a + b) + np.sqrt(1 - t**2) * noise)
    r = daily * (push + news + drift[week])
    tuesdays = days[days.day_of_week == 1]
    q = q[: len(tuesdays)] * 0.02 * rng.uniform(0.5, 2, n)
    prices, reports = {}, {}
    for j, g in enumerate(GOODS):
        part = (np.arange(len(days)) + 7 * j) // 63  # a roll every quarter
        name = np.array([f"{m // 12}{m % 12 + 1:02d}00" for m in range(1993 * 12, 2030 * 12, 3)])
        usual = rule.round_trip(pd.DataFrame({"price": [1.0]}), COST.loc[g])[0]
        usual /= shape["cost"] * COST.round_trip_bp[g] / 1e4
        level = usual * pd.Series(1 + r[:, j]).groupby(part).cumprod().to_numpy()
        lean = np.cumsum(rng.normal(0, 0.005, part.max() + 1))[part]
        d = pd.DataFrame(
            {
                "price": level,
                "price_contract": name[part],
                "carry": level * np.exp(lean),
                "carry_contract": name[part + 1],
                "forward": usual,
                "forward_contract": name[part + 1],
            },
            index=days,
        )
        prices[g] = d if not holes else closed_days(d, r[:, j], rng.random(len(days)) < holes)
        oi = (1e6 * rng.uniform(0.9, 1.1, len(tuesdays))).round()
        before = np.r_[oi[0], oi[:-1]]
        net = np.cumsum(q[:, j] * before).round()
        reports[g] = pd.DataFrame(
            {
                "market_code": "a",
                "open_interest": oi,
                "comm_long": 5e7 + net,
                "comm_short": 5e7,
                "available": tuesdays + pd.Timedelta(days=3),
            },
            index=pd.DatetimeIndex(tuesdays, name="report_date"),
        )
    return prices, reports


def closed_days(d: pd.DataFrame, r: np.ndarray, shut: np.ndarray) -> pd.DataFrame:
    """A good is shut on some days of its own, never on the day before or of a roll."""
    roll = d.price_contract.ne(d.price_contract.shift(1)).to_numpy()
    return d[~shut | roll | np.r_[roll[1:], True]]


def check(seed: int, kind: str, size: float, draws: int | None = None) -> dict:
    return judge(*world(seed, kind, size), CLOSED, draws)


def judge(prices: dict, reports: dict, years: list[int], draws: int | None) -> dict:
    """Reports from 1992 on, prices from 2000 on, as in the real run."""
    first = CFG["first_check"]["run"][0]
    prices = {g: d[first:] for g, d in prices.items()}
    return rule.evaluate(
        prices, reports, GOODS, years, apart=False, cfg=CFG, cost=COST, draws=draws, full=False
    )


# ------------------------------------------------------------------------- the worlds, in small


@pytest.fixture(scope="module")
def few():
    """Three worlds of each kind, 60 draws: the large count is run by hand (module text)."""
    sizes = {"none": 0.0, "goes_on": 0.06, "comes_back": 0.06}
    return {k: [check(s, k, z, draws=60) for s in range(3)] for k, z in sizes.items()}


def lines_of(r):
    return rule.first_lines(r, CFG["first_check"])


def test_a_strong_effect_is_found_and_noise_is_not(few):
    assert all(all(lines_of(r).values()) for r in few["comes_back"])
    assert not any(all(lines_of(r).values()) for r in few["none"])


def test_price_alone_does_not_pass_line_two(few):
    for r in few["goes_on"]:
        assert r["figures"]["rule"]["net"]["ratio"] > 0.4  # it earns ...
        got = lines_of(r)
        assert not (got["2a against draws by lot"] and got["2b left over beside four books"])


def test_the_swing_and_the_tie_are_those_of_the_note(few):
    f = [r["figures"]["rule"]["gross"]["swing"] for v in few.values() for r in v]
    assert 0.08 < np.mean(f) < 0.11
    for r in few["none"]:
        rule_tie, drawn = r["tie"]
        assert rule_tie < -0.35 and abs(rule_tie - drawn) < 0.06


def test_the_lines_of_the_test_come_from_the_settings(few):
    lines = CFG["test"]["lines"]
    good = few["comes_back"][0]
    assert all(rule.test_lines(good, lines).values())
    for key, name in zip(lines, rule.test_lines(good, lines), strict=True):
        got = rule.test_lines(good, {**lines, key: 1e9})
        assert [k for k, ok in got.items() if not ok] == [name]


# ------------------------------------------------------------------------------------ look ahead


def books(prices, reports, apart=False):
    w = rule.weeks(prices, reports, GOODS, apart, CFG["rule"])
    m = rule.market(prices, w, apart, 3, COST)
    part = rule.targets((rule.rank(w.push) + rule.rank(w.past)).to_numpy(float), 0.25)
    return pd.DataFrame(rule.book(part, m), m.days, m.goods), m


def paid(w, m):
    return rule.account(w.to_numpy(), m, CFG["rule"]).net()


@pytest.mark.parametrize(
    "day", ["2001-03-06", "2001-03-07", "2001-03-09", "2001-03-12", "2001-03-13"]
)
def test_nothing_after_a_day_changes_the_book_up_to_it(day):
    day = pd.Timestamp(day)
    prices, reports = world(1, "comes_back", 0.05, "2000-01-03", "2001-12-28", holes=0.03)
    whole, m = books(prices, reports)
    gain = paid(whole, m)
    rng = np.random.default_rng(0)
    for g in GOODS:
        d, c = prices[g].copy(), reports[g].copy()
        late = d.index > day
        for k in ("price", "carry", "forward"):
            d.loc[late, k] *= np.exp(rng.normal(0, 0.1, late.sum()))
        late = c.available >= day  # printed on the day itself: too late for its close
        c.loc[late, "comm_long"] += rng.normal(0, 1e5, late.sum())
        c.loc[late, "open_interest"] *= 1.5
        prices[g], reports[g] = d, c
    changed, m = books(prices, reports)
    pd.testing.assert_frame_equal(whole[:day], changed[:day])
    pd.testing.assert_series_equal(gain[:day], paid(changed, m)[:day])
    assert not whole[day:].equals(changed[day:])  # the probe is not blind
    cut, m = books(
        {g: d[:day] for g, d in prices.items()},
        {g: c[c.available <= day] for g, c in reports.items()},
    )
    pd.testing.assert_frame_equal(whole[:day], cut)
    pd.testing.assert_series_equal(gain[:day], paid(cut, m))


def test_the_probe_sees_a_report_that_is_used_too_early():
    prices, reports = world(1, "none", 0, "2000-01-03", "2001-12-28")
    right = books(prices, reports)[0]
    wrong = books(prices, {g: c.assign(available=c.index) for g, c in reports.items()})[0]
    day = pd.Timestamp("2001-03-07")  # the count is of the 6th, printed on the 9th
    assert not right.loc[day].equals(wrong.loc[day])


def test_reports_before_2001_make_no_part_but_serve_for_the_usual_size():
    prices, reports = world(1, "none", 0, "2000-01-03", "2001-12-28")
    w, _ = books(prices, reports)
    # the count of 2 January 2001 is the first; printed on the 5th, filled on the 8th
    assert not w[:"2001-01-07"].any().any() and w.loc["2001-01-08"].any()
    other = {g: c.copy() for g, c in reports.items()}
    other["CORN"].loc[:"2000-12-26", "comm_long"] *= 3
    a, b = (
        rule.parts_of_good(prices["CORN"], x["CORN"], False, CFG["rule"]) for x in (reports, other)
    )
    assert a.push[:"2000"].isna().all() and b.push[:"2000"].isna().all()
    assert (a.push["2001-02":] != b.push["2001-02":]).all()


# --------------------------------------------------------------------------- a slow second count


def by_hand(prices, reports):
    """The same book with loops and lists only, straight from section 2 of the plan."""
    logs, rows = {}, []
    for g in GOODS:
        d = prices[g].reset_index(names="day")
        out = []
        for i in range(len(d)):
            now, old = d.iloc[i], d.iloc[i - 1] if i else None
            if old is None:
                out.append(np.nan)
            elif now.price_contract == old.price_contract:
                out.append(np.log(now.price / old.price))
            elif now.price_contract == old.forward_contract:
                out.append(np.log(now.price / old.forward))
            else:
                out.append(np.nan)
        logs[g] = pd.Series(out, prices[g].index)
    counts = list(reports[GOODS[0]].index)
    for i, c in enumerate(counts[1:], 1):
        push, past, fill = {}, {}, {}
        for g in GOODS:
            x = reports[g]
            net = x.comm_long - x.comm_short
            q = [
                (net.iloc[k] - net.iloc[k - 1]) / x.open_interest.iloc[k - 1]
                for k in range(1, i + 1)
            ]
            if len(q) > 20:
                push[g] = q[-1] / np.mean(np.abs(q[:-1]))
            known = logs[g][:c].iloc[-250:]
            move = logs[g][(logs[g].index > counts[i - 1]) & (logs[g].index <= c)]
            if known.notna().sum() >= 60 and move.isna().sum() < 2 and len(move):
                past[g] = move.sum() / known.std()
            later = logs[g].index[logs[g].index > x.available.iloc[i]]
            fill[g] = later[0] if len(later) else pd.NaT
        both = [g for g in GOODS if g in push and g in past and c.year >= 2001]
        if len(both) < 8:
            rows.append((c, min(f for f in fill.values()), {}))
            continue
        total = {}
        for g in both:
            place = [sum(p[h] < p[g] for h in both) for p in (push, past)]
            total[g] = sum(-1 + 2 * k / (len(both) - 1) for k in place)
        part, k = dict.fromkeys(both, 0.0), round(len(both) / 4)
        for side in (1, -1):
            left = k
            for v in sorted({round(side * x, 9) for x in total.values()}, reverse=True):
                tied = [g for g in both if round(side * total[g], 9) == v]
                for g in tied:
                    part[g] += side * min(left, len(tied)) / len(tied) / k
                left -= min(left, len(tied))
        rows.append((c, max(fill[g] for g in both), part))
    days = sorted(set().union(*[set(x.index) for x in logs.values()]))
    w = pd.DataFrame(0.0, days, GOODS)
    for day in days:
        for _, _, part in [x for x in rows if x[1] <= day][-3:]:
            for g, s in part.items():
                w.loc[day, g] += s / 3
    return w


def test_the_book_is_the_one_counted_by_hand():
    prices, reports = world(3, "comes_back", 0.05, "2000-01-03", "2001-12-31", holes=0.02)
    reports = {g: c[c.available < "2001-12-24"] for g, c in reports.items()}
    fast, slow = books(prices, reports)[0], by_hand(prices, reports)
    assert (slow.abs().sum(axis=1) > 0).mean() > 0.4
    np.testing.assert_allclose(fast.to_numpy(), slow.to_numpy(), atol=1e-12)


# -------------------------------------------------------------------------------- small pieces


def test_ranks_shares_and_ties():
    t = pd.DataFrame([[3.0, 1.0, 1.0, np.nan, 9.0]], columns=list("abcde"))
    got = rule.rank(t).to_numpy()[0]
    np.testing.assert_allclose(got[[0, 1, 2, 4]], [1 / 3, -2 / 3, -2 / 3, 1])
    assert np.isnan(got[3])
    for n, k in {8: 2, 9: 2, 10: 2, 11: 3, 14: 4, 16: 4, 20: 5}.items():
        part = rule.targets(np.arange(n, dtype=float)[None], 0.25)[0]
        assert (part > 0).sum() == (part < 0).sum() == k and part[-1] == 1 / k
    score = np.array([[5, 4, 4, 4, 4, 2, 1, 1.0]])  # two places a side
    np.testing.assert_allclose(rule.targets(score, 0.25)[0], [0.5, *[0.125] * 4, 0, -0.5, -0.5])
    assert not rule.targets(np.zeros((1, 8)), 0.25).any()
    assert not rule.targets(np.full((1, 8), np.nan), 0.25).any()


def two_goods(w, roll=None, r=None, trip=None):
    days = pd.bdate_range("2006-03-01", periods=len(w))
    zero = np.zeros((len(w), 2))
    roll = zero.astype(bool) if roll is None else np.array(roll, bool)
    r = zero if r is None else np.array(r, float)
    usual = np.array([10.0, 20.0]) / 1e4
    trip = zero + usual if trip is None else np.array(trip) / 1e4
    flat = zero[:, 0].astype(bool)
    m = rule.Market(days, ["a", "b"], r, r == r, r != r, roll, None, flat, trip, usual)
    return rule.account(np.array(w, float), m, CFG["rule"])


def test_half_a_round_trip_on_every_change_and_one_for_a_roll():
    a = two_goods(
        [[1, 0], [1, -1], [0, -1], [0, -1]],
        roll=[[0, 0], [1, 0], [0, 0], [1, 1]],
        r=[[0.1, 0.1]] * 4,
    )
    np.testing.assert_allclose(a.gross, [0, 0.1, 0, -0.1], atol=1e-12)  # from the day after
    np.testing.assert_allclose(a.trade * 1e4, [5, 10, 5, 0])
    np.testing.assert_allclose(a.rolls * 1e4, [0, 10, 0, 20])  # only what is held
    np.testing.assert_allclose(a.upper, 2 * (a.trade + a.rolls))


def test_cost_is_that_of_the_day_before_and_a_wrong_unit_stops():
    days = pd.bdate_range("2006-03-01", periods=3)
    one = pd.Series({"spread_ticks": 2, "tick": 0.25, "fee_usd": 5, "multiplier": 50})
    got = rule.round_trip(pd.DataFrame({"price": [200.0, 400.0, 0.0]}, days), one)
    np.testing.assert_allclose(got[:2], [0.6 / 200, 0.6 / 400])
    assert np.isnan(got.iloc[2])
    prices, reports = world(1, "none", 0, "2000-01-03", "2001-12-31")
    w, m = books(prices, reports)
    j = m.goods.index("CORN")
    np.testing.assert_allclose(
        m.trip[1:, j], rule.round_trip(prices["CORN"], COST.loc["CORN"]).iloc[:-1]
    )
    assert two_goods([[1, 0], [1, 0]], trip=[[140, 20], [990, 990]]).trade.sum() > 0  # not paid
    low, high = CFG["rule"]["cost_guard"]  # times the usual 10 bp
    for bad in (9 * low, 11 * high, np.nan):
        with pytest.raises(ValueError, match="cost guard"):
            two_goods([[1, 0], [1, 0]], trip=[[bad, 20], [10, 20]])
    cents = {g: d.assign(price=d.price * 100) if g == "CORN" else d for g, d in prices.items()}
    with pytest.raises(ValueError, match="CORN"):
        paid(*books(cents, reports))


def test_whole_contracts():
    days = pd.bdate_range("2006-03-01", periods=4)
    w = np.array([[0.6, -0.4], [0.6, -0.4], [0.0, -0.4], [0.0, -0.4]])
    r = np.full((4, 2), 0.01)
    roll = np.array([[0, 0], [0, 1], [0, 0], [0, 0]], bool)
    trip, no = np.full((4, 2), 0.001), np.zeros(4, bool)
    m = rule.Market(days, ["a", "b"], r, r == r, r != r, roll, None, no, trip, trip[0])
    value = np.array([[1000.0, 3000.0]] * 4)
    a = rule.whole_contracts(w, m, value, np.array([2.0, 1.0]), 10_000)  # wants 3000 and 2000
    np.testing.assert_allclose(a.at_work, [0, 0.6, 0.6, 0.3])
    np.testing.assert_allclose(a.goods, [0, 2, 2, 1])
    np.testing.assert_allclose(a.gross * 1e4, [0, 0, 0, -30], atol=1e-9)
    np.testing.assert_allclose((a.gross - a.net) * 1e4, [4.5, 3, 3, 0], atol=1e-9)
    tight = rule.whole_contracts(np.array([[1.0, -1.0]] * 4), m, value * 2 / 3 * 1.1, 1.0, 4_000)
    assert tight.at_work.max() <= 1
    table = rule.contracts_of(COST)
    assert table.usd["CORN"] == COST.small_contract_usd["CORN"] and table.times["CORN"] == 20 / 8
    assert table.usd["COCOA"] == COST.contract_usd["COCOA"] and table.times["COCOA"] == 1


def test_left_over_finds_what_the_four_do_not_hold():
    rng = np.random.default_rng(5)
    days = pd.bdate_range("2003-01-01", "2012-12-31")
    x = pd.DataFrame(rng.normal(0, 0.008, (len(days), 4)), days, rule.FOUR)
    x["slope of the curve"] = 0.0  # a book that holds nothing does no harm
    y = 0.5 * x["past move alone"] + rng.normal(0, 0.004, len(days)) + 0.10 / 261
    got = rule.left_over(y, x, 10)
    assert abs(got["gain"] - 0.10) < 3 * got["error"]
    assert 0.8 < got["error"] / (0.004 * np.sqrt(261 / 10)) < 1.2
    assert abs(got["ties"]["past move alone"] - 0.5) < 0.05


def test_a_roll_uses_the_price_of_the_new_contract_and_years_stay_apart():
    days = pd.to_datetime(["1998-12-30", "1998-12-31", "1999-01-04", "1999-01-05", "1999-01-06"])
    d = pd.DataFrame(
        {
            "price": [100.0, 101.0, 102.0, 120.0, 126.0],
            "price_contract": ["A", "A", "A", "B", "D"],
            "forward": [110.0, 111.0, 120.0, 130.0, 131.0],
            "forward_contract": ["B", "B", "B", "C", "C"],
        },
        index=days,
    )
    joined, apart = rule.daily(d, False), rule.daily(d, True)
    assert joined.r.isna().tolist() == [True, False, False, False, True]
    assert joined.r.iloc[3] == 0 and joined.roll.tolist() == [False, False, False, True, True]
    assert apart.r.isna().tolist() == [True, False, True, False, True]


def test_years_apart_end_flat_and_start_empty():
    prices, reports = world(2, "none", 0, "2000-01-03", "2004-12-31")
    keep = [2001, 2003, 2004]
    prices = {g: d[d.index.year.isin(keep)] for g, d in prices.items()}
    w = books(prices, reports, apart=True)[0]
    for y in keep:
        one = w[w.index.year == y]
        assert not one.iloc[-1].any() and not one.iloc[:9].any().any()
    assert w[w.index.year == 2003].abs().sum(axis=1).max() > 1


def test_a_new_code_a_gap_and_a_late_print():
    prices, reports = world(4, "none", 0, "2000-01-03", "2001-12-28")
    c = reports["CORN"].copy()
    c.iloc[60:, c.columns.get_loc("market_code")] = "b"
    c = c.drop(c.index[75])
    got = rule.parts_of_good(prices["CORN"], c, False, CFG["rule"]).push["2001":]
    empty = got.index[got.isna()]
    assert list(empty) == [c.index[60], c.index[75]]


def test_codes_are_joined_at_the_first_report_of_the_next():
    days = pd.date_range("1993-01-05", periods=4, freq="7D")
    c = pd.DataFrame(
        {
            "report_date": [*days, *days[2:]],
            "market_code": ["x"] * 4 + ["y"] * 2,
            "open_interest": 1,
            "comm_long": 1,
            "comm_short": 1,
            "available": [*days, *days[2:]],
        }
    )
    assert list(rule.join_codes(c, ["x", "y"], days[-1]).market_code) == ["x", "x", "y", "y"]
    assert list(rule.join_codes(c, ["x", "z"], days[-1]).market_code) == ["x"] * 4


# --------------------------------------------------------------------------- what stays closed


@pytest.fixture
def small_store(tmp_path, monkeypatch):
    """An invented store that reaches past every cut."""
    folder = tmp_path / "ext/futures_proxies/clean"
    folder.mkdir(parents=True)
    days = pd.date_range("1992-01-01", "2023-12-31", name="date")
    goods = rule.ground()
    one = {"price": 1.0, "price_contract": "A", "carry": 1.0, "carry_contract": "B"}
    one |= {"forward": 1.0, "forward_contract": "B"}
    p = pd.concat([pd.DataFrame({**one, "market": g}, index=days) for g in goods])
    p.to_parquet(folder / "carver_multiple.parquet")
    tue = pd.date_range("1992-01-07", "2023-12-31", freq="7D", name="report_date")
    rep = {"open_interest": 10, "comm_long": 1, "comm_short": 1}
    c = [
        pd.DataFrame({**rep, "market_code": k, "available": tue + pd.Timedelta(days=3)}, index=tue)
        for s in goods.values()
        for k in s["codes"]
    ]
    pd.concat(c).to_parquet(folder / "cot_legacy.parquet")
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    return monkeypatch


@pytest.mark.parametrize(
    "mode, opened",
    [("first_check", []), ("test", []), ("test", ["first_check"]), ("first_check", None)],
)
def test_closed_modes_raise_before_any_file_is_read(small_store, mode, opened):
    def never(*a, **k):
        raise AssertionError("a file was read")

    small_store.setattr(rule, "settings", lambda: {**CFG, "opened": opened})
    small_store.setattr(rule.pd, "read_parquet", never)
    with pytest.raises(rule.Closed):
        rule.load(mode)


@pytest.mark.parametrize("mode, last", [("first_check", 2014), ("test", 2021)])
def test_an_open_mode_is_cut_while_loading(small_store, mode, last):
    small_store.setattr(rule, "settings", lambda: {**CFG, "opened": [mode]})
    prices, reports = rule.load(mode)
    assert len(prices) == len(reports) == 26
    for d, c in zip(prices.values(), reports.values(), strict=True):
        assert d.index.min() == pd.Timestamp("2000-01-03") and d.index.max().year == last
        assert (d.index.day_of_week < 5).all()
        assert c.index.min() >= pd.Timestamp("1992-10-01") and c.available.max().year <= last


def test_no_such_mode():
    with pytest.raises(ValueError):
        rule.load("everything")


# ---------------------------------------------------------------------------- the large count


# Kind and drift size; the sizes were worked out without draws, see the build note.
PLAN = [
    ("none", 0.0),
    ("comes_back", 0.0047),
    ("comes_back", 0.0086),
    ("comes_back", 0.0112),
    ("comes_back", 0.0151),
    ("goes_on", 0.0168),
    ("goes_on", 0.0218),
]


def chances(worlds: int, plan: list, draws: int | None = None) -> None:
    """Share that passes the first check (7 closed years) and the one test (7 years)."""
    one_check, lines = CFG["first_check"], CFG["test"]["lines"]
    print(f"{worlds} worlds | first check: 1 2a 2b 3 all | test: paid ratio upper lead all | both")
    for kind, size in plan:
        got = []
        for s in range(worlds):
            p, c = world(s, kind, size, end="2021-12-31")
            a, b = judge(p, c, CLOSED, draws), judge(p, c, LATE, 0)
            net = a["accounts"]["rule"].net()
            f = rule.figures(net[net.index.year > 2000], 21)
            one = list(rule.first_lines(a, one_check).values())
            two = list(rule.test_lines(b, lines).values())
            row = [100 * f["swing"], 100 * f["gain"], f["ratio"]]
            row.append(a["figures"]["past move alone"]["net"]["ratio"])
            got.append([*row, *one, all(one), *two, all(two), all(one) and all(two)])
        got = np.array(got, float)
        m = got.mean(axis=0)
        print(
            f"{kind:10} {size:.4f} swing {m[0]:.1f} gain {m[1]:.1f} ratio {m[2]:.2f} "
            f"past {m[3]:.2f} |"
            + "".join(f"{v:5.0%}" for v in m[4:9])
            + " |"
            + "".join(f"{v:5.0%}" for v in m[9:14])
            + f" | {m[14]:.0%}",
            flush=True,
        )


def sizes_for(worlds: int, past: float, leads: list) -> list[tuple]:
    """Two drifts that give the past move ``past`` a year gross and the rule each true lead.

    All means are straight lines in the two drifts, so three points on the same worlds suffice.
    """

    def mean(size: tuple) -> np.ndarray:
        got = [judge(*world(s, "mixed", size), CLOSED, 0) for s in range(worlds)]
        past_gross = [r["figures"]["past move alone"]["gross"]["gain"] for r in got]
        return np.array([np.mean(past_gross), np.mean([r["lead net"][0] for r in got])])

    step = 0.01
    zero = mean((0.0, 0.0))
    slope = np.column_stack([mean((step, 0.0)) - zero, mean((0.0, step)) - zero]) / step
    out = [(float((past - zero[0]) / slope[0, 0]), 0.0)]  # positions add nothing
    return out + [tuple(np.linalg.solve(slope, np.array([past, x]) - zero)) for x in leads]


def question(worlds: int, plan: list, draws: int | None = None) -> None:
    """Which figure sees best whether positions add to last week's price; 7 closed years."""
    print("sizes | past gross, true lead net, rule net, its ratio, error of the lead (middle)")
    print("| lead above 0, 1 error | lot 90, 95 | 2b | left over past move 1, 2 errors | lines 1+3")
    for size in plan:
        got = []
        for s in range(worlds):
            r = check(s, "mixed", size, draws)
            f, (gain, error), left = r["figures"], r["lead net"], r["left over"]
            own, four = left["past move alone"], left["the four of line 2b"]
            line = rule.first_lines(r, CFG["first_check"])
            got.append(
                [
                    100 * f["past move alone"]["gross"]["gain"],
                    100 * gain,
                    100 * f["rule"]["net"]["gain"],
                    f["rule"]["net"]["ratio"],
                    100 * error,
                    gain > 0,
                    gain > error,
                    r["place"] >= 0.90,
                    r["place"] >= 0.95,
                    four["gain"] > four["error"],
                    own["gain"] > own["error"],
                    own["gain"] > 2 * own["error"],
                    line["1 ratio after cost"] and line["3 above zero at twice the cost"],
                ]
            )
        got = np.array(got, float)
        m = got.mean(axis=0)
        print(
            f"{size[0]:.4f} {size[1]:.4f} "
            + "".join(f"{v:7.1f}" for v in m[:3])
            + f"{m[3]:7.2f}{np.median(got[:, 4]):7.1f} |"
            + "".join(f"{v:6.0%}" for v in m[5:]),
            flush=True,
        )


def accounts(worlds: int, size: float) -> None:
    """Whole contracts at today's values and today's costs, 2015 to 2021."""
    table = rule.contracts_of(COST).loc[GOODS]
    sizes = [25_000, 50_000, 100_000, 250_000, 1_000_000]
    got = []
    for s in range(worlds):
        p, c = world(s, "comes_back", size, "2013-01-01", "2021-12-31", shape={**SHAPE, "cost": 1})
        w = rule.weeks(p, c, GOODS, False, CFG["rule"])
        m = rule.market(p, w, False, 3, COST)
        b = rule.book(
            rule.targets((rule.rank(w.push) + rule.rank(w.past)).to_numpy(float), 0.25), m
        )
        exact, on = rule.account(b, m, CFG["rule"]), m.days.year >= 2015
        held = np.abs(exact.held[on])
        f = rule.figures(exact.net()[on] / 2, 7)
        rows = [
            [
                f["gain"],
                f["swing"],
                f["ratio"],
                held.sum(1).mean() / 2,
                (held > 1e-12).sum(1).mean(),
            ]
        ]
        value = table.usd.to_numpy() * m.usual / m.trip  # dearer good, cheaper trade: same price
        for capital in sizes:
            x = rule.whole_contracts(b, m, value, table.times.to_numpy(), capital)
            f = rule.figures(x.net[on], 7)
            rows.append(
                [f["gain"], f["swing"], f["ratio"], x.at_work[on].mean(), x.goods[on].mean()]
            )
        got.append(rows)
    got = np.array(got).mean(axis=0)
    print(f"{worlds} worlds of 7 years; gain and swing in % of the capital, after cost")
    print("capital     gain swing ratio | share of gain, of ratio | money at work, goods held")
    for name, v in zip(["any", *sizes], got, strict=True):
        print(
            f"{name!s:>9}{100 * v[0]:7.1f}{100 * v[1]:6.1f}{v[2]:6.2f} |"
            f"{v[0] / got[0][0]:8.0%}{v[2] / got[0][2]:8.0%} |{v[3]:8.0%}{v[4]:7.1f}"
        )


if __name__ == "__main__":
    number = int(sys.argv[2])
    if sys.argv[1] == "account":
        accounts(number, float(sys.argv[3]))
    elif sys.argv[1] == "sizes":
        print(sizes_for(number, 0.08, [0.0, 0.017, 0.03, 0.05]))
    elif sys.argv[1] == "question":  # pairs of sizes, as "sizes" prints them
        pairs = [float(x) for x in sys.argv[3:]]
        question(number, list(zip(pairs[::2], pairs[1::2], strict=True)))
    else:
        wanted = [PLAN[int(i)] for i in sys.argv[3:]] or PLAN
        chances(number, wanted)
