import numpy as np
import pandas as pd
import pytest
from bench import probes
from bench.panel import synthetic_panel

DAYS = pd.bdate_range("2010-01-04", "2014-12-31")
NAMES = [f"SYN{i}" for i in range(6)]
MONTH_ENDS = pd.DatetimeIndex(pd.Series(DAYS, DAYS).resample("ME").last().to_numpy())


def panel(extra=None, seed=0):
    rng = np.random.default_rng(seed)
    vol = np.linspace(0.005, 0.02, len(NAMES))
    steps = rng.normal(0.0002, 1.0, (len(DAYS), len(NAMES))) * vol
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), DAYS, NAMES)
    return synthetic_panel(prices, extra=extra)


def equal_top(score, top=2):
    rank = score.rank(axis=1, ascending=False)
    return (rank <= top).astype(float) / top


# ------------------------------------------------------------------------- honest signals
def momentum(p, lookback):
    return equal_top(p.prices.pct_change(lookback, fill_method=None))


def monthly_momentum(p, lookback):
    return momentum(p, lookback).loc[MONTH_ENDS]


def trailing_vol(p, lookback):
    vol = p.prices.pct_change(fill_method=None).rolling(lookback).std()
    return equal_top(-vol).where(vol.notna())


# ------------------------------------------------------------------------- leaking signals
def shifted_weights(p, lookback):
    return momentum(p, lookback).shift(-1)


def full_sample_zscore(p, lookback):
    mom = p.prices.pct_change(lookback, fill_method=None)
    z = (mom - mom.stack().mean()) / mom.stack().std()
    return z.clip(-1, 1) / len(NAMES)


def centred_mean(p, lookback):
    smooth = p.prices.rolling(5, center=True, min_periods=1).mean()
    return equal_top(smooth.pct_change(lookback, fill_method=None))


def full_sample_vol_rank(p, lookback):
    vol = p.prices.pct_change(fill_method=None).std()
    weight = equal_top((-vol).to_frame().T).iloc[0]
    return pd.DataFrame([weight] * len(p.prices), p.prices.index)


def month_end_peek(p, lookback):
    return momentum(p, lookback).shift(-1).loc[MONTH_ENDS]


@pytest.mark.parametrize("signal", [momentum, monthly_momentum, trailing_vol])
def test_honest_signals_pass(signal):
    out = probes.lookahead(signal, panel(), {"lookback": 63})
    assert out.passed and out.reacts and out.ok, out.message()
    assert out.first_difference is None and out.errors == []
    assert out.reacts_to == {"prices": True} and len(out.cuts) == 12


@pytest.mark.parametrize("signal", [shifted_weights, full_sample_zscore, centred_mean,
                                    full_sample_vol_rank, month_end_peek])
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_leaks_are_caught(signal, seed):
    out = probes.lookahead(signal, panel(seed=seed), {"lookback": 63}, seed=seed)
    assert not out.passed, out.message()
    first = out.first_difference
    assert first["date"] <= first["cut"] and "LOOK-AHEAD" in out.message()


# ------------------------------------------------------------------------- extras
def monthly_release():
    """A figure for each month, published about three weeks after the month's last day."""
    rng = np.random.default_rng(7)
    values = rng.normal(0, 1, len(MONTH_ENDS) - 1)
    return pd.DataFrame({"available": MONTH_ENDS[:-1] + pd.Timedelta(days=21), "v": values},
                        index=MONTH_ENDS[:-1])


def from_release(p, use_available):
    table = p.extra["macro"]
    stamps = table["available"] if use_available else table.index
    value = pd.Series(table["v"].to_numpy(), pd.DatetimeIndex(stamps))
    value = value.reindex(p.prices.index, method="ffill")
    return pd.DataFrame({"SYN0": (value > 0).astype(float)}, p.prices.index)


@pytest.mark.parametrize("seed", [0, 1, 2, 3])
def test_extra_used_before_it_was_published_is_caught(seed):
    p = panel({"macro": monthly_release()})
    honest = probes.lookahead(from_release, p, {"use_available": True}, seed=seed)
    assert honest.ok, honest.message()
    assert honest.reacts_to == {"prices": False, "macro": True}
    early = probes.lookahead(from_release, p, {"use_available": False}, seed=seed)
    assert not early.passed, early.message()


def test_extra_value_of_tomorrow_is_caught():
    extra = pd.Series(np.random.default_rng(1).normal(size=len(DAYS)), DAYS)

    def signal(p, lead):
        x = p.extra["x"].shift(-lead)
        return pd.DataFrame({"SYN0": (x > 0).astype(float)}, p.prices.index)

    assert probes.lookahead(signal, panel({"x": extra}), {"lead": 0}).ok
    assert not probes.lookahead(signal, panel({"x": extra}), {"lead": 1}).passed


def test_scrambling_leaves_the_known_part_alone():
    p = panel({"macro": monthly_release()})
    cut = DAYS[600]
    rng = np.random.default_rng(0)
    for kind in probes.KINDS:
        new = probes.scramble_prices(p.prices, cut, kind, rng)
        assert new.loc[:cut].equals(p.prices.loc[:cut])
        assert not new.loc[DAYS[601]:].equals(p.prices.loc[DAYS[601]:])
        assert kind == "nan" or (new.to_numpy() > 0).all()
        table = probes.scramble_extra(p.extra["macro"], cut, kind, rng, "macro")
        known = p.extra["macro"]["available"] <= cut
        assert table[known].equals(p.extra["macro"][known])
        assert table["available"].equals(p.extra["macro"]["available"])
        assert not table[~known]["v"].equals(p.extra["macro"][~known]["v"])


def test_mixed_column_types_survive_scrambling():
    table = pd.DataFrame({"flag": DAYS.month > 6, "count": np.arange(len(DAYS)),
                          "label": np.where(DAYS.month > 3, "a", "b")}, DAYS)
    rng = np.random.default_rng(0)
    for kind in probes.KINDS:
        probes.scramble_extra(table, DAYS[10], kind, rng, "t")


# ------------------------------------------------------------------------- the rest
def test_a_signal_that_ignores_the_data_proves_nothing():
    def constant(p):
        return pd.DataFrame(1.0 / len(NAMES), p.prices.index, NAMES)

    out = probes.lookahead(constant, panel(), {})
    assert out.passed and not out.reacts and not out.ok
    assert "proves nothing" in out.message()


def test_a_signal_that_fails_on_changed_data_does_not_pass():
    base = panel()

    def fragile(p):
        if not p.prices.iloc[-1].equals(base.prices.iloc[-1]):
            raise KeyError("boom")
        return momentum(p, 63)

    out = probes.lookahead(fragile, base, {})
    assert not out.passed and "boom" in out.message()


def test_random_signals_and_empty_weights_are_refused():
    def noisy(p):
        return pd.DataFrame(np.random.rand(len(p.prices), 1), p.prices.index, ["SYN0"])

    with pytest.raises(ValueError, match="not deterministic"):
        probes.lookahead(noisy, panel(), {})
    with pytest.raises(ValueError, match="no weight row"):
        probes.lookahead(lambda p: pd.DataFrame(np.nan, p.prices.index, ["SYN0"]), panel(), {})


def test_the_signal_cannot_damage_the_panel():
    def writes(p, lookback):
        p.prices.iloc[0, 0] = 1.0
        return momentum(p, lookback)

    p = panel()
    before = p.prices.copy()
    probes.lookahead(writes, p, {"lookback": 63})
    assert p.prices.equals(before)
