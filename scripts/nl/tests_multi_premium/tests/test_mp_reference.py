"""An independent slow reference of the book (plain loops and dictionaries, no bench.sleeves, no
rule.py arithmetic) against ``rule.book_rows`` on random made-up sleeves over many seeds."""

import math
from collections import Counter

import numpy as np
import pandas as pd
import pytest
from bench.panel import synthetic_panel

from tests_multi_premium import inputs, rule, toy, variants

DAYS = toy.sessions("2007-07-02", "2010-12-31")
TICKERS = [f"SYN{i}" for i in range(10)]
SLEEVES = ["rb_core", "xa_trend", "mom_div", "crypto_trend"]
OVERLAYS = ["tsy_eom", "muni_cef_january"]
WINDOWS = {"sd_252": 252, "sd_756": 756}


# ----------------------------------------------------------------------------- random sleeves
def random_weights(rng, names, signed: bool) -> dict:
    values = rng.random(len(names)) * (rng.random(len(names)) < 0.7)
    if signed:
        values = values * rng.choice([-1.0, 1.0], len(names))
        size = rng.choice([0.0, 0.3, 1.0, 2.5])
    else:
        size = rng.choice([0.0, 0.5, 1.0, 1.0])
    total = np.abs(values).sum()
    return dict(zip(names, values / total * size if total else values * 0.0, strict=True))


def random_input(rng, signed: bool, start: str) -> inputs.SleeveInput:
    names = list(rng.choice(TICKERS, rng.integers(2, 6), replace=False))
    shared = set(rng.choice(len(DAYS), 40, replace=False))  # days when several cells order
    cells_held, cells_orders = [], []
    for _ in range(rng.integers(1, 5)):
        ordering = sorted(i for i in range(len(DAYS))
                          if rng.random() < 0.04 or (i in shared and rng.random() < 0.6))
        orders = pd.DataFrame([random_weights(rng, names, signed) for _ in ordering],
                              index=DAYS[ordering], columns=names)
        held = np.zeros((len(DAYS), len(names)))
        now = random_weights(rng, names, signed)
        for i in range(len(DAYS)):
            if rng.random() < 0.08:
                now = random_weights(rng, names, signed)
            held[i] = [now[n] for n in names]
        cells_orders.append(orders)
        cells_held.append(pd.DataFrame(held, index=DAYS, columns=names))
    days = DAYS[DAYS >= start]
    vol = rng.choice([0.0004, 0.003, 0.008, 0.03])
    values = rng.normal(0, vol, len(days)) + rng.choice([0.0, 0.0, 0.06], len(days), p=[
        0.5, 0.49, 0.01]) * rng.choice([-1, 1], len(days))
    net = pd.Series(values, index=days)
    prices = pd.DataFrame(100.0, index=DAYS, columns=names)
    return inputs.SleeveInput(cells_orders, cells_held, net, net, prices)


def random_case(seed: int):
    rng = np.random.default_rng(seed)
    starts = ["2007-07-02", "2007-07-02", "2008-03-03", "2008-09-02", "2009-05-01"]
    built = {}
    for name in [*SLEEVES, "rb_core_no_gold"]:
        start = starts[0] if name == "mom_div" else str(rng.choice(starts))
        built[name] = random_input(rng, False, start)
    for name in OVERLAYS:
        built[name] = random_input(rng, True, "2007-07-02")
    rf = pd.Series(rng.uniform(0, 2e-4, len(DAYS)), index=DAYS)
    data = inputs.assemble(built, rf, DAYS[-1])
    panel = synthetic_panel(data["prices"], data["rf"], data["extra"])
    chosen = [rule.all_in(), rule.all_in(), rule.all_in(),
              variants.without("rb_core"), variants.without("mom_div"),
              variants.without("tsy_eom"), variants.passed_only({"xa_trend", "tsy_eom"}),
              variants.without_gold(instruments=("SYN1", "SYN2"))][seed % 8]
    return panel, built, rf, chosen


# ------------------------------------------------------------------------------ the reference
def reference(built, rf, roster, vol: str, overlays: str, seen: Counter) -> dict:
    """{date: {instrument: weight}} of the book, from the text of the rule."""
    days = list(DAYS)
    n = len(days)
    first_fill = pd.Timestamp("2009-01-02")
    s = max(i for i in range(n) if days[i] < first_fill)
    net = {name: [float(one.net[d]) if d in one.net.index else None for d in days]
           for name, one in built.items()}
    bills = [float(rf[d]) for d in days]

    def sigma(name, i):
        values = [v for v in net[name][: i + 1] if v is not None][-WINDOWS[vol] :]
        if len(values) < 252:
            return None
        mean = sum(values) / len(values)
        sd = math.sqrt(sum((v - mean) ** 2 for v in values) / (len(values) - 1))
        if math.sqrt(252) * sd < 0.06:
            seen["floor"] += 1
        return max(0.06, math.sqrt(252) * sd)

    def shares_wanted(i):
        raw = {}
        for name, slot in roster.slots.items():
            value = None if slot.sized_by is None else sigma(slot.sized_by, i)
            if value is not None:
                raw[name] = slot.budget / value
        total = sum(raw.values())
        # no sleeve at all: everything stays in cash
        c = {name: raw.get(name, 0.0) / total if total else 0.0 for name in roster.slots}
        surplus = 0.0
        for name, slot in roster.slots.items():
            if slot.cap is not None and c[name] > slot.cap:
                surplus += c[name] - slot.cap
                c[name] = slot.cap
                seen["cap"] += 1
        if roster.remainder in raw:
            c[roster.remainder] += surplus
        else:
            seen["k1_absent"] += 1
        return c

    share = dict.fromkeys(roster.slots, 0.0)
    pending, after, reset_to = None, {}, {}
    following = toy.sessions(str(days[-1].date()), "2011-01-31")[1]
    for i in range(s, n):
        if i > s:
            moves = {}
            for name, slot in roster.slots.items():
                if slot.holds is None:
                    moves[name] = bills[i] if slot.sized_by else 0.0
                else:
                    moves[name] = net[slot.holds][i] or 0.0
            total = 1.0 + sum(share[k] * moves[k] for k in share)
            share = {k: share[k] * (1.0 + moves[k]) / total for k in share}
        if pending is not None:
            share, pending = pending, None
        after[i] = dict(share)
        later = days[i + 1] if i + 1 < n else following
        if i == s or later.month != days[i].month:
            c = shares_wanted(i)
            if i == s or any(abs(c[k] - share[k]) > 0.02 for k in share):
                pending = c
                reset_to[i] = c
                seen["reset"] += i > s
            else:
                seen["band_holds"] += 1

    def orders_on(source, day) -> bool:
        return any(day in own.index for own in built[source].orders)

    def now(source, i) -> dict:
        one, day, out = built[source], days[i], {}
        ordering = orders_on(source, day)
        for orders, held in zip(one.orders, one.held, strict=True):
            row = orders.loc[day] if ordering and day in orders.index else held.loc[day]
            for ticker in held.columns:
                value = 0.0 if ticker in roster.zeroed.get(source, ()) else float(row[ticker])
                out[ticker] = out.get(ticker, 0.0) + value / len(one.held)
        return out

    rows = {}
    for i in range(s, n):
        day = days[i]
        used = reset_to.get(i, after[i])
        writes = i in reset_to
        for name, slot in roster.slots.items():
            if slot.holds and used[name] != 0 and orders_on(slot.holds, day):
                writes = True
        if overlays == "with":
            writes = writes or any(orders_on(src, day) for src, _ in roster.overlays.values())
        if not writes:
            continue
        base, extra = {}, {}
        for name, slot in roster.slots.items():
            if slot.holds:
                for ticker, value in now(slot.holds, i).items():
                    base[ticker] = base.get(ticker, 0.0) + used[name] * value
        if overlays == "with":
            for source, multiple in roster.overlays.values():
                for ticker, value in now(source, i).items():
                    extra[ticker] = extra.get(ticker, 0.0) + multiple * value
        tickers = set(base) | set(extra)

        def gross(f, base=base, extra=extra, tickers=tickers):
            return sum(abs(base.get(t, 0.0) + f * extra.get(t, 0.0)) for t in tickers)

        factor = 1.0
        if gross(1.0) > 1.3:
            low, high = 0.0, 1.0
            for _ in range(100):
                mid = (low + high) / 2
                low, high = (mid, high) if gross(mid) <= 1.3 else (low, mid)
            factor = low
            seen["scaled"] += 1
        rows[day] = {t: base.get(t, 0.0) + factor * extra.get(t, 0.0) for t in tickers}
    return rows


def compare(got: pd.DataFrame, want: dict) -> None:
    assert list(got.index) == sorted(want)
    assert not got.isna().to_numpy().any()
    for day, weights in want.items():
        assert set(k for k, v in weights.items() if v) <= set(got.columns)
        np.testing.assert_allclose(got.loc[day].to_numpy(),
                                   [weights.get(t, 0.0) for t in got.columns], rtol=0,
                                   atol=1e-12, err_msg=str(day.date()))


SEEDS = 32


@pytest.fixture(scope="module")
def seen():
    return Counter()


@pytest.mark.parametrize("seed", range(SEEDS))
def test_the_book_agrees_with_the_reference(seed, seen):
    panel, built, rf, chosen = random_case(seed)
    vol = ["sd_252", "sd_756"][(seed // 8) % 2]
    overlays = "without" if seed % 11 == 10 else "with"
    want = reference(built, rf, chosen, vol, overlays, seen)
    compare(rule.book_rows(panel, chosen, vol, overlays), want)
    assert len(want) > 50


def test_the_random_cases_reached_every_branch(seen):
    if not seen:
        pytest.skip("runs after the comparisons of this module")
    for branch in ("floor", "cap", "k1_absent", "reset", "band_holds", "scaled"):
        assert seen[branch] > 0, branch
