# ruff: noqa: E501
"""Step 0 of crypto-r06 on made-up bars: fills and costs of resting orders, worked out by hand."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "scripts/research/center/crypto"))
import r06_step0 as p  # noqa: E402

F = {k[:2]: k for k in p.FORMS}
H, N = 10e-4, p.AFTER                                      # half-spread 10 bp: limits 99.9 and 100.1 at a last close of 100


def bars(price=100.05):
    """Quiet bars at one price; each an array 1 x bars."""
    return {k: np.full((1, N), float(price)) for k in ("o", "hi", "lo", "c")}


def run(b, form, sign=1, strict=False, last=100.0, h=H, step=0.01):
    a = [np.array([float(v)]) for v in (sign, last, h, step)]
    filled, price, none = p.rest(*a, b["o"], b["hi"], b["lo"], b["c"], F[form], strict)
    ref, _ = p.reference(b["o"])
    parts = p.costs(a[0], ref, a[2], filled, price)
    return bool(filled[0]), float(price[0]), 1e4 * float(sum(parts.values())[0]), bool(none[0])


def flip(b):
    """All prices mirrored at 100: 100 + x becomes 100 - x, high and low change places."""
    return {"o": 200 - b["o"], "hi": 200 - b["lo"], "lo": 200 - b["hi"], "c": 200 - b["c"]}


def both(b, form, strict=False, **k):
    """Result of a purchase, and of the mirrored sale, which must say the same."""
    x, y = run(b, form, 1, strict, **k), run(flip(b), form, -1, strict, **k)
    assert x[0] == y[0] and x[1] == pytest.approx(200 - y[1], abs=1e-9)
    return x


def test_filled_by_touch_not_strictly():
    b = bars(100.0)
    b["lo"][0, 3] = 99.9
    ok, price, cost, _ = both(b, "F1")
    assert ok and price == pytest.approx(99.9) and cost == pytest.approx(-10 + 2)
    ok, price, cost, _ = both(b, "F1", True)
    assert not ok and price == 100.0 and cost == pytest.approx(10 + 5)


def test_strict_needs_the_larger_of_step_and_one_bp():
    b = bars(100.0)
    b["lo"][0, 3] = 99.89                                  # 0.0100 below 99.9: a step of 0.01, 1 bp is 0.00999
    assert both(b, "F1", True)[0]
    assert not both(b, "F1", True, step=0.02)[0]
    b["lo"][0, 3] = 99.895
    assert not both(b, "F1", True, step=0.001)[0]
    b["lo"][0, 3] = 99.88
    ok, price, cost, _ = both(b, "F1", True, step=0.02)
    assert ok and price == pytest.approx(99.9) and cost == pytest.approx(-8)


def test_opened_beyond_the_limit():
    b = bars(99.5)
    ok, price, cost, _ = both(b, "F2")
    assert ok and price == 99.5 and cost == pytest.approx(2)            # at the reference itself
    ok, price, cost, _ = both(b, "F2", True)                            # strict: pays its limit
    assert ok and price == pytest.approx(99.9) and cost == pytest.approx(1e4 * (99.9 / 99.5 - 1) + 2)


def test_later_open_beyond_a_standing_limit_fills_at_the_limit():
    b = bars(100.0)
    for k in b:
        b[k][0, 2:] = 99.0
    assert both(b, "F2")[1] == pytest.approx(99.9)
    ok, price, cost, _ = both(b, "F5")                                  # set anew at 99.9 before that bar, which opens lower
    assert ok and price == 99.0 and cost == pytest.approx(-100 + 2)


def test_never_filled_taken_at_the_end():
    b = bars(100.0)
    b["o"][0, 6:], b["hi"][0, 6:], b["lo"][0, 6:], b["c"][0, 6:] = 101, 101, 101, 101
    ok, price, cost, none = both(b, "F1")
    assert not ok and price == 101 and not none and cost == pytest.approx(100 + 10 + 5)
    b["lo"][0, 6] = 99                                                  # the first bar after the wait no longer fills
    assert not both(b, "F1")[0] and both(b, "F2")[0]


def test_every_wait_ends_where_it_should():
    for form, wait in {"F1": 6, "F2": 12, "F3": 24, "F4": 48}.items():
        b = bars(100.0)
        b["lo"][0, wait - 1] = 99.0
        assert both(b, form)[0]
        b = bars(100.0)
        b["lo"][0, wait] = 99.0
        assert not both(b, form)[0]


def test_renewed_follows_the_price():
    b = bars(100.0)
    for k in b:
        b[k][0, 1:] = 102.0                                             # jumps in bar 1; the close of bar 1 sets the limit of bar 2
    b["lo"][0, 4] = 101.898
    limit = 102 * (1 - H)
    assert not both(b, "F2")[0]
    ok, price, cost, _ = run(b, "F5")
    assert ok and price == pytest.approx(limit) and cost == pytest.approx(1e4 * (limit / 100 - 1) + 2)
    b["lo"][0, 4] = 101.899
    assert not run(b, "F5")[0]


def test_last_close_form():
    b = bars(100.0)
    assert both(b, "F6")[2] == pytest.approx(2)                         # opens at its limit
    b = bars(100.2)
    b["lo"][0, 20] = 100.0
    ok, price, cost, _ = both(b, "F6")
    assert ok and price == 100.0 and cost == pytest.approx(1e4 * (100 / 100.2 - 1) + 2)


def test_bars_without_a_trade():
    b = bars(100.0)
    for k in b:
        b[k][0, [0, 1, 6, 7]] = np.nan
    b["o"][0, 2], b["o"][0, 8] = 100.05, 100.5
    ref, first = p.reference(b["o"])
    assert ref[0] == 100.05 and first[0] == 2
    ok, price, _, _ = both(b, "F1")
    assert not ok and price == 100.5                                    # first trade after the wait, 10 minutes late
    b = bars(100.0)
    for k in b:
        b[k][0, 6:] = np.nan
    b["c"][0, 5] = 100.3
    ok, price, _, none = both(b, "F1")
    assert none and price == 100.3
    b["o"][0, :12] = np.nan
    assert np.isnan(p.reference(b["o"])[0][0])                          # left out


def walk(n, seed, gaps=True):
    rng = np.random.default_rng(seed)
    c = 100 * np.exp(np.cumsum(rng.normal(0, 8e-4, (n, N)), 1))
    o = np.column_stack([np.full(n, 100.0), c[:, :-1]]) * np.exp(rng.normal(0, 2e-4, (n, N)))
    b = {"o": o, "hi": np.maximum(o, c) * (1 + 5e-4 * rng.random((n, N))), "lo": np.minimum(o, c) * (1 - 5e-4 * rng.random((n, N))), "c": c}
    if gaps:
        k = rng.random((n, N)) < .1
        b = {q: np.where(k, np.nan, v) for q, v in b.items()}
    return b


def slow(sign, last, h, step, o, hi, lo, c, form, strict):
    """The same rules for one order, bar by bar, without arrays."""
    off, wait, renewed = p.FORMS[form]
    limit, close, seen = last * (1 - sign * off * h), last, False
    for k in range(wait):
        if np.isnan(o[k]):
            continue
        if renewed:
            limit = close * (1 - sign * off * h)
        reach = lo[k] if sign > 0 else hi[k]
        if strict:
            if sign * (limit - reach) >= max(step, 1e-4 * limit) - 2e-7 * limit:
                return True, limit
        elif (renewed or not seen) and sign * (o[k] - limit) <= 0:
            return True, o[k]
        elif sign * (reach - limit) <= 0:
            return True, limit
        close, seen = c[k], True
    return False, next(v for v in o[wait:] if not np.isnan(v))


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("form", list(p.FORMS))
def test_against_a_slow_twin_and_noise_after_the_wait(form, strict):
    n = 200
    b, rng = walk(n, 1), np.random.default_rng(2)
    sign, last = rng.choice([-1.0, 1.0], n), 100 * np.exp(rng.normal(0, 3e-4, n))
    h, step = rng.uniform(0, 1e-3, n), np.full(n, .01)
    f, price, _ = p.rest(sign, last, h, step, *b.values(), form, strict)
    for q in range(n):
        assert (f[q], pytest.approx(price[q])) == slow(sign[q], last[q], h[q], step[q], *(v[q] for v in b.values()), form, strict)
    assert 0 < f.mean() < 1 or form[:2] == "F6"
    wait = p.FORMS[form][1]                                              # noise after the wait: fills stay, only the taking price moves
    z = {k: v.copy() for k, v in b.items()}
    for k in z:
        z[k][:, wait + 1:] = rng.uniform(1, 1000, (n, N - wait - 1))
    f2, price2, _ = p.rest(sign, last, h, step, *z.values(), form, strict)
    known = f | np.isfinite(b["o"][:, wait])                             # filled, or a trade in the very first bar after the wait
    assert (f2 == f).all() and (price2[known] == price[known]).all() and known.mean() > .9


@pytest.mark.parametrize("form", list(p.FORMS))
def test_mirror_symmetry(form):
    """Prices flipped at the reference, h of nothing: a sale does what the purchase did, to the last digit of the cost."""
    n = 300
    b = walk(n, 5, gaps=False)
    b["o"][:, 0] = 100.0
    one, h, step, last = np.ones(n), np.zeros(n), np.full(n, .01), 100 + np.random.default_rng(6).normal(0, .03, n)
    f1, p1, _ = p.rest(one, last, h, step, *b.values(), form)
    f2, p2, _ = p.rest(-one, 200 - last, h, step, *flip(b).values(), form)
    ref = np.full(n, 100.0)
    assert (f1 == f2).all()
    assert np.allclose(sum(p.costs(one, ref, h, f1, p1).values()), sum(p.costs(-one, ref, h, f2, p2).values()), atol=1e-12)
