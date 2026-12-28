"""Tests of leak.py on a small made-up market: the lean way gives the numbers of the whole way, and
the test fails when something peeks."""

from __future__ import annotations

import contextlib
import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import leak  # noqa: E402
import wr_settings as st  # noqa: E402
from tests_crypto_models import features as ft  # noqa: E402
from tests_crypto_models import made_up  # noqa: E402
from tests_crypto_models import models as md  # noqa: E402
from tests_crypto_models import walk as wk  # noqa: E402

CUT = pd.Timestamp("2021-11-05")


@pytest.fixture(scope="module")
def small():
    with np.errstate(all="ignore"):
        w = made_up.world(5, coins=45, start="2021-01-01", end="2021-11-20")
        g = ft.make_grid(w, start="2021-06-01", end="2021-11-05")
        yield w, g, ft.build(g)


def test_the_inputs_in_pieces_are_the_whole(small):
    _, g, whole = small
    t = leak.build(g, 200)
    assert t.names == whole.names and t.groups == whole.groups
    for a, b in ((t.x, whole.x), (t.m, whole.m), (t.i, whole.i), (t.y[168], whole.y[168])):
        np.testing.assert_array_equal(a, b)


def test_the_bars_in_pieces_and_from_a_file_are_the_same_windows(small, tmp_path):
    import torch

    _, g, t = small
    chip = md.pick_device("cpu")
    a, b = md.Tape(g, t, chip), leak.lean_tape(g, t, chip, tmp_path / "hours.npy", 25)
    k = torch.from_numpy(np.random.default_rng(0).choice(len(t.m), 300, replace=False))
    for x, y in zip(a.windows(k), b.windows(k), strict=True):
        assert torch.equal(x, y)
    assert torch.equal(a.x, b.x)
    np.testing.assert_array_equal(a.hours.numpy(), b.hours)


def test_the_thrifty_fit_gives_the_same_weights(small, tmp_path):
    import torch

    _, g, t = small
    rows = np.random.default_rng(1).choice(len(t.m), 520, replace=False)
    known = np.ones((len(t.m), 3), dtype=bool)
    for name in ("cpu", "mps") if torch.backends.mps.is_available() else ("cpu",):
        tape = leak.lean_tape(g, t, md.pick_device(name), tmp_path / f"{name}.npy")
        got = []
        for way in (contextlib.nullcontext, leak.thrifty_fits):
            with way():
                net = md.Learner("M2", tape, 1, 1e-3)
                net.one_pass(rows, torch.from_numpy(known).to(tape.where))
                got.append({k: v for k, v in net.state().items() if "tracked" not in k})
        assert all(torch.equal(got[0][k], got[1][k]) for k in got[0]) and len(got[0]) > 50


def test_noise_after_the_cut_moves_nothing_before_it_and_a_peek_is_seen(small):
    w, g, whole = small
    e = copy.copy(w)
    rng = np.random.default_rng(2)
    for name in ("spot", "um"):
        b = copy.copy(getattr(w, name))
        first = int(b.times.searchsorted(CUT, side="right"))
        for k in ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding"):
            x = getattr(b, k)
            if x is not None:
                x = np.array(x)
                leak.noisy(x, first, rng, k != "funding")
                setattr(b, k, x)
        b.more = {k: np.array(v) for k, v in b.more.items()}
        for v in b.more.values():
            leak.noisy(v, first, rng, True)
        b._cache = {}
        setattr(e, name, b)
    e.fine_spot, e.universe = None, {}
    plain = copy.copy(w)
    plain.fine_spot, plain.universe = None, {}
    with np.errstate(all="ignore"):
        a, b = (ft.make_grid(x, start="2021-06-01", end="2021-11-05") for x in (plain, e))
        s, t = leak.build(a), leak.build(b)
    n = [int((x.times[y.m] <= CUT).sum()) for x, y in ((a, s), (b, t))]
    assert n[0] == n[1]
    np.testing.assert_array_equal(s.x[:n[0]], t.x[:n[0]])
    peek = [np.roll(x.x[:, 0], -300)[:n[0]] for x in (s, t)]    # an input that belongs to later
    assert not np.array_equal(*peek)


def test_what_a_fit_may_see_reckoned_twice(small):
    _, g, t = small
    window = wk.Window(g, t)
    first = int(g.rows[g.times.get_indexer([pd.Timestamp("2021-10-01")])[0]])
    for c, h in enumerate(ft.HOURS):
        k = np.flatnonzero(window.seen(first)[:, c])
        known = leak.known_again(g.b, g.rows[t.m[k]], t.i[k], h)
        assert first - known.max() >= 24
        assert (known >= g.rows[t.m[k]] + ft.EXIT + h).all()


def test_the_judge_says_no_to_each_single_fault():
    cfg = st.config()
    good = {"M0": {"same_choice": True, "rows": 5, "rows_stored": 5, "largest_difference": 0.0},
            "M1": {"same_choice": True, "rows": 5, "rows_stored": 5, "largest_difference": 0.0},
            "M2": dict.fromkeys("12345", 5e-5), "known": {"x": {"hours_before": 24}},
            "refit": {"rank_correlation": 0.90}, "hours": [0, 4, 8, 12, 16, 20]}
    clean = {"refit": {"rank_correlation": 0.915}}
    assert leak.judge(good, clean, cfg)["passed"]
    for change in (lambda x: x["M1"].update(largest_difference=1e-7),
                   lambda x: x["M0"].update(same_choice=False),
                   lambda x: x["M2"].update({"3": 2e-4}),
                   lambda x: x["refit"].update(rank_correlation=0.89),
                   lambda x: x["known"]["x"].update(hours_before=23),
                   lambda x: x.update(hours=[0])):
        bad = copy.deepcopy(good)
        change(bad)
        assert not leak.judge(bad, clean, cfg)["passed"]
