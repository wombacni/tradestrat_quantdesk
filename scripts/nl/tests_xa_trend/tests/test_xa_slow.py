"""A plain-loop version of the whole signal, written from the text of the pre-registration, must
give the same order rows as the fast one."""

import math

import numpy as np
import pandas as pd
import pytest
from made_up import BROAD, CORE, REAL, nyse_days, rates, settings, walks
from tests_xa_trend import rule, sessions

PARAMS = REAL.rule
TIE = PARAMS.tie


def fill_rows(days, calendar):
    """Days whose next session is number 1, 6, 11 or 16 of its month, by counting."""
    number, seen, month = {}, 0, None
    for day in calendar:
        if (day.year, day.month) != month:
            month, seen = (day.year, day.month), 0
        seen += 1
        number[day] = seen
    at = {day: i for i, day in enumerate(calendar)}
    return [i for i, day in enumerate(days) if number[calendar[at[day] + 1]] in (1, 6, 11, 16)]


def returns_of(p):
    return [None if i == 0 or math.isnan(p[i]) or math.isnan(p[i - 1]) else p[i] / p[i - 1] - 1
            for i in range(len(p))]


def states_of(kind, p, rf, n, tbill):
    """The state of one market on every day, one day at a time."""
    out, held = [], 0.0
    for t in range(len(p)):
        closes = p[t - n + 1 : t + 1] if t + 1 >= n else []
        complete = len(closes) == n and not any(math.isnan(x) for x in closes)
        if kind == "return_sign":
            value = 0.0
            if t >= n and not math.isnan(p[t - n]) and not math.isnan(p[t]):
                hurdle = 1.0
                for x in rf[t - n + 1 : t + 1]:
                    hurdle *= 1 + x
                hurdle = hurdle - 1 if tbill else 0.0
                value = float(p[t] / p[t - n] - 1 - hurdle > TIE)
        elif kind == "moving_average":
            value = 0.0
            if complete:
                mean = math.fsum(closes) / n
                value = float(p[t] - mean > TIE * mean)
        else:
            half = n // 2
            low = p[t - half + 1 : t + 1] if t + 1 >= half else []
            if len(low) == half and not any(math.isnan(x) for x in low) and (
                    p[t] <= min(low) * (1 + TIE)):
                held = 0.0
            elif complete and p[t] >= max(closes) * (1 - TIE):
                held = 1.0
            value = held
        out.append(value)
    return out


def vol_at(r, t):
    """sqrt of the exponentially weighted mean of squared returns through t, com = 60."""
    top = bottom = 0.0
    weight = 1.0
    for i in range(t, -1, -1):
        if r[i] is None:
            break
        top += weight * r[i] ** 2
        bottom += weight
        weight *= 60 / 61
    return math.sqrt(top / bottom)


def slow_book(prices, rf, calendar, chosen, version, kind=None, speed=None):
    days, names = prices.index, chosen.markets
    p = {m: prices[m].tolist() for m in names}
    r = {m: returns_of(p[m]) for m in names}
    lookbacks = PARAMS.lookbacks[speed] if speed else ()
    states = {m: [states_of(kind, p[m], rf.tolist(), n, chosen.tbill_hurdle) for n in lookbacks]
              for m in names}
    index, targets = [], []
    for t in fill_rows(days, calendar):
        ready = [m for m in names if sum(x is not None for x in r[m][: t + 1]) >= 253]
        if not targets and len(ready) < 8:
            continue
        b, sd = {}, {}
        for group in dict.fromkeys(chosen.classes[m] for m in ready):
            members = [m for m in ready if chosen.classes[m] == group]
            inverse = {m: 1 / vol_at(r[m], t) for m in members}
            for m in members:
                b[m] = inverse[m] / sum(inverse.values())
            basket = [sum(b[m] * r[m][i] for m in members) for i in range(t - 251, t + 1)]
            sd[group] = float(np.std(basket, ddof=1))
        total = sum(1 / x for x in sd.values())
        target = []
        for m in names:
            if m not in ready:
                target.append(0.0)
                continue
            s = 1.0
            if version != "static":
                values = [states[m][k][t] for k in range(len(lookbacks))]
                if version == "long_short":
                    values = [2 * x - 1 for x in values]
                s = sum(values) / len(values)
            target.append((1 / sd[chosen.classes[m]]) / total * b[m] * s)
        index.append(days[t])
        targets.append(target)
    tranches = [list(targets[0]) for _ in range(4)]
    book = []
    for k, target in enumerate(targets):
        if k:
            tranches[(k - 1) % 4] = target
        book.append([sum(column) / 4 for column in zip(*tranches, strict=True)])
    return pd.DataFrame(book, index=pd.DatetimeIndex(index), columns=names)


def data(decimals):
    days = nyse_days("2015-01-02", "2017-12-29")
    late = {"SYN02": 130, "SYN06": 200, "SYN09": 420, "SYN11": 500}
    prices = walks(days, BROAD.markets, seed=7, decimals=decimals, late=late)
    calendar = sessions.calendar_for(days, "etf", REAL.nyse)
    return prices, rates(days), calendar


@pytest.mark.parametrize("decimals", [None, 1], ids=["smooth", "with_ties"])
@pytest.mark.parametrize("kind", ["return_sign", "moving_average", "breakout"])
@pytest.mark.parametrize("speed", ["fast", "slow"])
def test_fast_equals_slow(decimals, kind, speed):
    prices, rf, calendar = data(decimals)
    for chosen, version in ((BROAD, "long"), (CORE, "long_short")):
        fast = rule.book_weights(prices, rf, calendar, chosen, PARAMS, version=version,
                                 rule=kind, speed=speed)
        slow = slow_book(prices, rf, calendar, chosen, version, kind, speed)
        assert fast.index.equals(slow.index) and list(fast.columns) == list(slow.columns)
        np.testing.assert_allclose(fast.to_numpy(), slow.to_numpy(), rtol=0, atol=1e-10)


def test_fast_equals_slow_static_and_futures_form():
    prices, rf, calendar = data(1)
    fast = rule.book_weights(prices, rf, calendar, BROAD, PARAMS, version="static")
    slow = slow_book(prices, rf, calendar, BROAD, "static")
    np.testing.assert_allclose(fast.to_numpy(), slow.to_numpy(), rtol=0, atol=1e-10)
    futures_universe = settings().universes["futures_before_etfs"]
    for kind in ("return_sign", "breakout"):
        fast = rule.book_weights(prices, rf * 0, calendar, futures_universe, PARAMS,
                                 version="long", rule=kind, speed="fast")
        slow = slow_book(prices, rf * 0, calendar, futures_universe, "long", kind, "fast")
        assert fast.index.equals(slow.index)
        np.testing.assert_allclose(fast.to_numpy(), slow.to_numpy(), rtol=0, atol=1e-10)


def test_the_tie_data_really_holds_ties():
    prices, _, _ = data(1)
    assert (prices.diff() == 0).sum().sum() > 50


@pytest.mark.parametrize("kind", ["return_sign", "moving_average", "breakout"])
def test_rows_do_not_change_when_later_data_is_cut_away_or_changed(kind):
    """Look-ahead: prices AND the T-bill (which the bench's probe leaves alone)."""
    prices, rf, calendar = data(None)
    full = rule.book_weights(prices, rf, calendar, BROAD, PARAMS, version="long", rule=kind,
                             speed="slow")
    for row in (full.index[3], full.index[40], full.index[-2]):
        cut = prices.index.get_loc(row) + 1
        short = rule.book_weights(prices.iloc[:cut], rf.iloc[:cut],
                                  sessions.calendar_for(prices.index[:cut], "etf", REAL.nyse),
                                  BROAD, PARAMS, version="long", rule=kind, speed="slow")
        assert short.index[-1] == row        # the order row exists although its fill day does not
        pd.testing.assert_frame_equal(short, full.loc[:row], rtol=1e-12, atol=1e-15)
        later_prices, later_rf = prices.copy(), rf.copy()
        later_prices.iloc[cut:] *= 1.5
        later_rf.iloc[cut:] += 0.05
        changed = rule.book_weights(later_prices, later_rf, calendar, BROAD, PARAMS,
                                    version="long", rule=kind, speed="slow")
        pd.testing.assert_frame_equal(changed.loc[:row], full.loc[:row], rtol=1e-12, atol=1e-15)
