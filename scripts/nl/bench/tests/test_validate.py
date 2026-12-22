from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import validate

from quantdesk.validation import combo_key

DAYS = pd.bdate_range("2005-01-03", "2016-12-30")
GRID = {"a": [1, 2, 3, 4, 5]}
CELLS = validate.grid_cells(GRID)
KEYS = [combo_key(c) for c in CELLS]


def noise(seed=0, mean=0.0002):
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(mean, 0.01, (len(DAYS), len(KEYS))), DAYS, KEYS)


def wf(frame, **kw):
    kw.setdefault("switch_cost_bps", 4.0)
    return validate.walk_forward(frame, CELLS, GRID, **kw)


def test_folds_are_expanding_contiguous_and_embargoed():
    out = wf(noise(), embargo_days=5)
    idx = DAYS
    assert out.folds[0]["test"][0] == str(idx[idx >= "2010-01-03"][0].date())
    previous_end = None
    for fold in out.folds:
        assert fold["train"][0] == str(idx[0].date())  # expanding
        lo = idx.get_loc(pd.Timestamp(fold["test"][0]))
        assert idx.get_loc(pd.Timestamp(fold["train"][1])) == lo - 5 - 1
        if previous_end is not None:
            assert lo == previous_end + 1  # no gap, no overlap
        previous_end = idx.get_loc(pd.Timestamp(fold["test"][1]))
    assert out.excess.index.equals(idx[idx >= out.folds[0]["test"][0]])
    assert out.settings["embargo_days"] == 5


@pytest.mark.parametrize("embargo", [1, 5, 21])
def test_no_choice_depends_on_the_test_window_or_the_embargo(embargo):
    frame = noise(3)
    base = wf(frame, embargo_days=embargo)
    rng = np.random.default_rng(1)
    for k, fold in enumerate(base.folds):
        first_unused = DAYS.get_loc(pd.Timestamp(fold["test"][0])) - embargo
        scrambled = frame.copy()
        shape = scrambled.iloc[first_unused:].shape
        scrambled.iloc[first_unused:] = rng.normal(0.01, 0.05, shape)
        again = wf(scrambled, embargo_days=embargo)
        assert [f["params"] for f in again.folds[:k + 1]] == \
            [f["params"] for f in base.folds[:k + 1]]
        assert again.folds[k]["train_metric"] == fold["train_metric"]


def test_training_ends_exactly_at_the_reported_day():
    frame = noise(3)
    base = wf(frame, embargo_days=5)
    last_train = DAYS.get_loc(pd.Timestamp(base.folds[0]["train"][1]))
    for row, changes in ((last_train, True), (last_train + 1, False)):
        bumped = frame.copy()
        bumped.iloc[row] += 0.5
        metric = wf(bumped, embargo_days=5).folds[0]["train_metric"]
        assert (metric != base.folds[0]["train_metric"]) is changes


def test_plateau_beats_a_spike():
    frame = noise(0, mean=0.0) * 0.1
    for key, mean in zip(KEYS, (0.001, 0.001, 0.001, -0.002, 0.0025), strict=True):
        frame[key] += mean
    assert wf(frame).folds[0]["params"] == {"a": 2}  # not the isolated best cell a=5


def test_switch_cost_is_charged_once_and_doubled_at_double_cost():
    frame = noise(0, mean=0.0) * 0.1
    cut = DAYS.searchsorted(pd.Timestamp("2011-01-01"))
    frame.iloc[:cut, 0:2] += 0.001
    frame.iloc[cut:, 0:2] -= 0.002
    frame.iloc[cut:, 3:5] += 0.002  # the choice must move to the other side
    double = frame - 0.0001
    out = wf(frame, excess_2x=double, switch_cost_bps=10.0)
    charged = out.switch_charge[out.switch_charge.abs() > 1e-15]
    switches = sum(a["params"] != b["params"] for a, b in zip(out.folds, out.folds[1:],
                                                              strict=False))
    assert len(charged) == switches >= 1
    assert np.allclose(charged, 10.0 / 1e4)
    day = charged.index[0]
    fold = next(f for f in out.folds if f["test"][0] == str(day.date()))
    key = combo_key(fold["params"])
    assert out.excess[day] == pytest.approx(frame.loc[day, key] - 0.001)
    assert out.excess_2x[day] == pytest.approx(double.loc[day, key] - 0.002)


def test_bad_input_is_refused():
    frame = noise()
    holed = frame.copy()
    holed.iloc[10, 2] = np.nan
    with pytest.raises(ValueError, match="NaN"):
        wf(holed)
    with pytest.raises(ValueError, match="combo_keys"):
        wf(frame.iloc[:, :4])
    with pytest.raises(ValueError, match="embargo"):
        wf(frame, embargo_days=0)
    with pytest.raises(ValueError, match="no fold"):
        wf(frame.loc[:"2008-12-31"])
    with pytest.raises(ValueError, match="same dates"):
        wf(frame, excess_2x=frame.iloc[1:])


def test_grid_average_and_plateau_share():
    frame = pd.DataFrame({"x": [0.01, 0.02], "y": [0.03, -0.02]}, DAYS[:2])
    assert validate.grid_average(frame).tolist() == pytest.approx([0.02, 0.0])
    assert validate.plateau_share([1.0, 0.0, -1.0, 0.1]) == 0.5
    assert validate.plateau_share({"a": np.nan, "b": 0.2}) == 0.5
    with pytest.raises(ValueError):
        validate.plateau_share([])
    assert validate.grid_cells({}) == [{}]


def fake_grid_result():
    """The part of ``engine.GridResult`` that validate reads."""
    frames = []
    for k in range(len(CELLS)):
        net = noise(5)[KEYS[k]]
        rf = pd.Series(0.0001, DAYS)
        frames.append(pd.DataFrame({
            "net": net, "net_2x": net - 0.0001, "gross": net + 0.0001, "excess": net - rf,
            "excess_2x": net - 0.0001 - rf, "rf": rf, "exposure": 1.0, "n_pos": k + 1,
            "turnover": 0.0, "cost": 0.0001, "pre": net + 0.0001}))
    results = [SimpleNamespace(daily=f, ppy=252, dataset="synthetic", info=None,
                               diagnostics={"settings": {"lag": 1}}) for f in frames]
    wide = {c: pd.DataFrame({key: f[c] for key, f in zip(KEYS, frames, strict=True)})
            for c in ("excess", "excess_2x")}
    average = SimpleNamespace(daily=sum(frames) / len(frames))
    return SimpleNamespace(cells=CELLS, results=results, average=average, **wide)


def pre(kind, grid=GRID):
    return SimpleNamespace(headline=kind, grid=grid, costs={"bps": {"A": 2.0, "B": 5.0}})


def test_headline_follows_the_preregistration():
    result = fake_grid_result()
    avg = validate.headline(pre("grid_average"), result)
    assert avg.kind == "grid_average" and avg.folds is None
    assert np.allclose(avg.daily["excess"], validate.grid_average(result.excess))

    walk = validate.headline(pre("walk_forward"), result)
    assert walk.settings["switch_cost_bps"] == 10.0  # twice the dearest side
    assert walk.settings["switch_cost_scaled_by_gross"]
    assert walk.daily.index[0] == pd.Timestamp(walk.folds[0]["test"][0])
    assert np.allclose(walk.daily["excess"], walk.daily["net"] - walk.daily["rf"])
    assert np.allclose(walk.daily["excess_2x"], walk.daily["net_2x"] - walk.daily["rf"])
    assert (walk.lag, walk.ppy, walk.dataset) == (1, 252, "synthetic")
    for fold in walk.folds:
        assert walk.daily.loc[fold["test"][1], "n_pos"] == fold["params"]["a"]
    # trading costs stay linear in their multiple, switch charges included
    assert np.allclose(walk.daily["net"] - walk.daily["net_2x"],
                       walk.daily["pre"] - walk.daily["net"])
    again = validate.walk_forward(result, grid=GRID, switch_cost_bps=10.0)
    assert np.allclose(walk.daily["excess"], again.excess)


def test_headline_refuses_part_of_the_grid():
    with pytest.raises(ValueError, match="pre-registered grid"):
        validate.headline(pre("grid_average", {"a": [1, 2, 3, 4, 5, 6]}), fake_grid_result())
    with pytest.raises(ValueError, match="basis points"):
        validate.switch_cost_of({"ticks_per_side": 1})
