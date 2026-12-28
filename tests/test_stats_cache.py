"""A remembered interval is the computed one, and nothing changed is ever taken from memory."""

import json

import numpy as np
import pytest

from quantdesk import stats_cache, validation


@pytest.fixture
def kept(tmp_path):
    path = tmp_path / "stats" / "sharpe_ci.json"
    stats_cache.use(path)
    yield path
    stats_cache.stop()


def _returns(seed=1, n=400):
    return np.random.default_rng(seed).normal(0.0005, 0.01, n)


def test_the_second_build_takes_the_same_figures_from_the_first(kept, monkeypatch):
    x = _returns()
    first = validation.sharpe_ci(x, n_boot=200)
    assert stats_cache.save() == (0, 1)
    stats_cache.use(kept)
    monkeypatch.setattr(validation, "_sharpe_ci", lambda *a: pytest.fail("computed again"))
    assert validation.sharpe_ci(x, n_boot=200) == first
    assert stats_cache.save() == (1, 1)
    stats_cache.stop()
    monkeypatch.undo()
    assert validation.sharpe_ci(x, n_boot=200) == first  # without a memory the same


def test_any_change_is_computed_anew(kept):
    x = _returns()
    validation.sharpe_ci(x, n_boot=200)
    stats_cache.save()
    stats_cache.use(kept)
    y = x.copy()
    y[7] += 1e-9
    for args, kw in (((y,), {"n_boot": 200}), ((x,), {"n_boot": 201}), ((x[1:],), {"n_boot": 200}),
                     ((x,), {"n_boot": 200, "seed": 1}), ((x,), {"n_boot": 200, "ci": 0.9})):
        got = validation.sharpe_ci(*args, **kw)
        assert stats_cache._state["hits"] == 0 and got["n_obs"] == len(args[0])


def test_a_broken_or_older_file_is_ignored_and_unused_values_go(kept):
    kept.parent.mkdir()
    for text in ("{", "[]", json.dumps({"method": "older", "values": {"a": {}}})):
        kept.write_text(text)
        stats_cache.use(kept)
        assert stats_cache._state["old"] == {}
    validation.sharpe_ci(_returns(1), n_boot=50)
    validation.sharpe_ci(_returns(2), n_boot=50)
    stats_cache.save()
    stats_cache.use(kept)
    validation.sharpe_ci(_returns(2), n_boot=50)
    assert stats_cache.save() == (1, 1)
    assert len(json.loads(kept.read_text())["values"]) == 1


def test_the_file_holds_statistics_only(kept):
    x = _returns()
    validation.sharpe_ci(x, n_boot=50)
    stats_cache.save()
    (value,) = json.loads(kept.read_text())["values"].values()
    assert set(value) == {"sharpe", "lo", "hi", "ci", "se", "p_le_zero", "n_obs", "n_boot",
                          "block_length", "block_rule"}


def test_research_and_tests_always_compute():
    assert stats_cache._state["path"] is None and stats_cache.save() == (0, 0)
