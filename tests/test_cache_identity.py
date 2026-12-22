"""Feature caches must never serve one object's results to another one.

CPython gives the id of a dead object to the next one of the same size, so a cache keyed by
``id()`` hands a new panel the features of a dead one, once in a while and depending on the test
order. Each test creates and drops different data in a loop and compares every result with the
one computed on an empty cache. All of them fail on the id()-keyed versions.
"""

import ast
import gc
import weakref
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import swing
from quantdesk.strategies import pullback as pb
from quantdesk.strategies import qullamaggie as qm

ROOT = Path(__file__).resolve().parents[1]
DAYS, N, ROUNDS = 320, 5, 25
IDX = pd.bdate_range("2015-01-02", periods=DAYS)
COLS = [f"S{i}" for i in range(N)]


def frames(seed: int) -> dict:
    rng = np.random.default_rng(seed)
    c = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0.001, 0.02, (DAYS, N)), axis=0)), IDX, COLS)
    o = c * (1 + rng.normal(0, 0.003, (DAYS, N)))
    return {"open": o, "high": np.maximum(o, c) * 1.01, "low": np.minimum(o, c) * 0.99,
            "close": c, "close_raw": c, "volume": c * 0 + 1e6}


def test_qullamaggie_features_belong_to_the_living_panel():
    """The arrays exist beforehand; the loop creates and drops only the small panel object, so
    that the next panel takes the memory (and with it the id) of the last one."""
    p = qm._p({"min_history": 60})
    parts, truth = [], []
    for seed in range(ROUNDS):
        x = qm.Panel.from_frames(frames(seed), COLS)
        parts.append((x.index, x.cols, x.O, x.H, x.L, x.C, x.V, x.R, x.market))
        qm.clear_cache()
        truth.append(qm.base_features(x, p)["adr"])
    del x
    qm.clear_cache()
    for seed in range(ROUNDS):
        panel = qm.Panel(*parts[seed])
        got = qm.base_features(panel, p)["adr"]
        np.testing.assert_array_equal(got, truth[seed])
        assert got is qm.base_features(panel, p)["adr"]           # the same panel: cached
        del panel
        gc.collect()


def test_qullamaggie_cache_dies_with_its_panel_and_keeps_the_latest_few():
    qm.clear_cache()
    panel = qm.Panel.from_frames(frames(1), COLS)
    for m in (50, 60, 70, 80, 90):
        qm.base_features(panel, qm._p({"min_history": m}))
    kept = [k[3] for k in qm._CACHE[panel] if k[0] == "elig"]
    assert kept == [70, 80, 90]                                   # the limit of three still holds
    a = qm.base_features(panel, qm._p({"min_history": 90}))["elig"]
    assert a is qm.base_features(panel, qm._p({"min_history": 90}))["elig"]      # and it caches
    ref = weakref.ref(panel)
    del panel
    gc.collect()
    assert ref() is None and len(qm._CACHE) == 0


def test_swing_features_belong_to_the_given_members_and_benchmark():
    """The data exist beforehand; the loop creates and drops only array views, so that the next
    view takes the memory (and with it the id) of the last one."""
    b = swing.Bars.from_frames(frames(3))
    p = swing.load_params({"min_history": 60})
    member_data, bench_data = [], []
    for k in range(ROUNDS):
        m = np.ones((DAYS, N), dtype=bool)
        m[:, k % N] = False
        member_data.append(m)
        bench_data.append(np.linspace(100, 100 + k, DAYS))
    for k in range(ROUNDS):
        members, bench = member_data[k][:], bench_data[k][:]
        got = swing.features(b, members, bench, p)
        assert not got["elig"][:, k % N].any() and got["elig"][-1].sum() == N - 1
        assert got is swing.features(b, members, bench, p)        # the same objects: cached
        del members, bench, got
        gc.collect()


def test_pullback_setup_belongs_to_the_given_universe():
    px = frames(4)["close"]
    p = pb._p({"min_history": 60})
    eligible = []
    for k in range(ROUNDS):
        eligible.append(pd.DataFrame(True, IDX, COLS))
        eligible[k].iloc[:, k % N] = False
    pb._CACHE.clear()
    for k in range(ROUNDS):
        u = pb.Universe(eligible=eligible[k])
        got = pb._setup(px, COLS, p, u)["elig"]
        assert not got[:, k % N].any() and got[-1].sum() == N - 1
        assert got is pb._setup(px, COLS, p, u)["elig"]           # the same object: cached
        del u, got
        gc.collect()


def test_pullback_prices_are_compared_in_full():
    """Two frames that differ on one day in the middle are different data."""
    a = frames(5)["close"]
    b = a.copy()
    b.iloc[150, 2] *= 1.1                                         # not a multiple of 97, not last
    p = pb._p({"min_history": 60})
    pb._CACHE.clear()
    x, y = (pb._setup(d, COLS, p, None)["C"] for d in (a, b))
    assert y[150, 2] == b.iloc[150, 2] and x[150, 2] == a.iloc[150, 2]


def test_no_cache_key_uses_id():
    """``id()`` does not appear in the package or the research scripts at all."""
    bad = []
    for f in [*(ROOT / "quantdesk").rglob("*.py"), *(ROOT / "scripts").rglob("*.py")]:
        for node in ast.walk(ast.parse(f.read_text())):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) \
                    and node.func.id == "id":
                bad.append(f"{f.relative_to(ROOT)}:{node.lineno}")
    assert not bad, bad
