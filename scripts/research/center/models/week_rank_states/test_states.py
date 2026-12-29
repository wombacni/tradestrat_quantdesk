"""The file of the kept models: what comes out of it is what the fitted models gave; a changed, a
made-up or a foreign file is refused. Random numbers only."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import states as sm  # noqa: E402

md = sm.models()
NAMES = json.loads((HERE / "inputs.json").read_text())


@pytest.fixture(scope="module")
def file(tmp_path_factory):
    path = tmp_path_factory.mktemp("states") / "states.npz"
    return path, sm.made_up(path, NAMES)


def inputs(n=3000):
    rng = np.random.default_rng(3)
    x = rng.uniform(-1, 1, (n, len(NAMES))).astype(np.float32)
    s = md.M["M2"]
    return x, *(rng.normal(size=(n, len(md.CHANNELS), k)).astype(np.float32) for k in (
        s["hours"], s["days"]))


def test_ridge_and_trees_give_the_numbers_of_the_fit_to_the_last_bit(tmp_path):
    rng = np.random.default_rng(1)
    x = rng.uniform(-1, 1, (6000, len(NAMES))).astype(np.float32)
    x[rng.random(x.shape) < 0.02] = 0                          # equal values, as the ranks have
    y = (x[:, 3] * x[:, 5] + rng.normal(size=len(x))).astype(np.float32)
    setting = {"leaves": 31, "rows_a_leaf": 50, "rounds": 60}
    tree = md._trees(setting, 60, early_stopping=False).fit(x, y)
    w, c = md.Moments(x, y).fit(0.1)
    s = sm.States({"inputs": NAMES}, {"M0/w": w, "M0/c": np.float64(c)} | sm.tree_arrays(tree), "")
    new = rng.uniform(-1.2, 1.2, (5000, len(NAMES))).astype(np.float32)
    assert np.array_equal(s.ridge(new), md.fit_ridge(x, y, 0.1)(new).astype(np.float32))
    assert np.array_equal(s.trees(new), tree.predict(new).astype(np.float32))


def test_the_networks_of_the_file_are_those_that_went_in(file):
    x, h, d = inputs(300)
    s = sm.load(file[0], made_up=True)
    got = []
    for seed in range(1, 6):
        torch.manual_seed(seed)
        net = md.make_net("M2", len(NAMES)).eval()
        with torch.no_grad():
            got.append(net(*(torch.from_numpy(v) for v in (h, d, x))).numpy()[:, 2])
    want = np.mean(got, axis=0).astype(np.float32)
    assert np.array_equal(s.network(x, h, d), want)
    assert set(s.forecasts(x, h, d)) == {"M0", "M1", "M2"}


def test_a_wrong_file_is_refused(file, tmp_path):
    path, total = file
    with pytest.raises(sm.BadStates, match="random"):
        sm.load(path)
    with pytest.raises(sm.BadStates, match="not of 2027"):
        sm.load(path, year=2027, made_up=True)
    with pytest.raises(sm.BadStates, match="sum was entered"):
        sm.load(path, sha256="0" * 64, made_up=True)
    assert sm.load(path, 2026, total, True).header["seeds"] == [1, 2, 3, 4, 5]
    with np.load(path) as f:
        all_ = {k: f[k] for k in f.files}
    all_["M0/w"] = all_["M0/w"] + 1e-9
    np.savez(tmp_path / "x.npz", **all_)
    with pytest.raises(sm.BadStates, match="changed"):
        sm.load(tmp_path / "x.npz", made_up=True)
    with pytest.raises(sm.BadStates, match="exists"):
        sm.made_up(path, NAMES)


def test_inputs_of_another_shape_are_refused(file):
    x, h, d = inputs(4)
    s = sm.load(file[0], made_up=True)
    for bad in ((x[:, :60], h, d), (x.astype(float), h, d), (x, h[:, :, 1:], d)):
        with pytest.raises(sm.BadStates):
            s.forecasts(*bad)
    x[0, 0] = np.nan
    with pytest.raises(sm.BadStates, match="missing"):
        s.forecasts(x, h, d)
