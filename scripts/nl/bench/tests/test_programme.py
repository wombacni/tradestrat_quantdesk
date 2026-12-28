"""The 13 frozen pre-registrations of the programme go through the whole bench on made-up data:
parse, freeze, development, locked read, replication, verdict. The real files are copied; nothing
real is written and no real price is read."""

import re
import shutil
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml
from bench import engine, guard, prereg, registry, stats, tier, validate
from conftest import git

REAL = Path(__file__).resolve().parents[4] / "docs" / "research" / "next-level" / "prereg"
IDS = sorted(p.stem for p in REAL.glob("*.md") if re.match(r"^[a-z][a-z0-9_]*$", p.stem))
NAMES = ["AAA", "BBB", "CCC"]
# Training years before the first judged year, for plans whose walk-forward is the test's own and
# starts earlier than the bench's default of five years: both are fitted from January 2020 and
# judged from January 2022. Their files are frozen; a new plan of this kind says ``headline:
# grid_average`` (its grid is empty, so there is nothing to choose) and needs no line here.
# ml_coin_week_rank judges from January 2022 on forecasts fitted earlier (its file, too, was frozen
# and run before this list was looked at), so on made-up data its second and third year are judged.
OWN_WALK = {"crypto_engine": 2.0, "crypto_models": 2.0, "ml_coin_week_rank": 1.0}
JUDGED = {"ml_coin_week_rank": ["2023", "2024"]}


@pytest.fixture
def programme(git_root):
    folder = prereg.prereg_dir()
    for name in IDS:
        shutil.copy(REAL / f"{name}.md", folder / f"{name}.md")
    git(git_root, "add", "-A")
    git(git_root, "commit", "-q", "-m", "files")
    return git_root


def fetcher(ppy, first="2003-01-01", names=NAMES):
    def fetch(start, end):
        freq = {252: "B", 365: "D", 12: "ME"}[ppy]
        days = pd.date_range(first, end, freq=freq)
        rng = np.random.default_rng(len(days))
        steps = rng.normal(0.08 / ppy, 0.12 / np.sqrt(ppy), (len(days), len(names)))
        prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), days, names)
        return {"prices": prices, "rf": pd.Series(0.02 / ppy, days)}

    return fetch


def signal(panel, **params):
    """Monthly weights that differ a little from cell to cell; no idea behind it."""
    tilt = sum(ord(c) for c in str(sorted(params.items()))) % 7 / 20
    month = panel.prices.index.to_period("M")
    ends = panel.prices.index[np.append(month[1:] != month[:-1], False)]
    row = [0.3 + tilt, 0.2, 0.1][: panel.prices.shape[1]]
    return pd.DataFrame([row] * len(ends), ends, panel.prices.columns)


def terms_of(where, main):
    costs = where.costs if where.costs != "text" else {"bps": 5.0}
    costs = {"bps": 5.0} | {k: v for k, v in costs.items()
                            if k in ("bps", "borrow_bps", "financing_spread")}
    return dict(costs=engine.Costs(**costs), cash=where.cash if where.cash != "text" else "zero",
                lag=where.lag, execution=where.execution)


def test_every_file_is_there_and_parses():
    assert len(IDS) >= 13  # the thirteen of December 2026; later ones follow the same rules
    entries = yaml.safe_load(prereg.TERMS.read_text())
    assert set(entries) <= set(IDS)


@pytest.mark.parametrize("name", IDS)
def test_nothing_of_the_front_matter_is_lost(programme, name):
    raw = yaml.safe_load(prereg._FRONT.match((REAL / f"{name}.md").read_text()).group(1))
    got = prereg.load(name)
    for key, value in raw.items():
        if key in ("replication", "side_reads"):
            assert len(getattr(got, key)) >= len(value)
            for one, item in zip(getattr(got, key), value, strict=False):
                assert {k: getattr(one, k) for k in item} == item
        elif key == "costs":
            for part, number in value.items():
                have = got.costs[part]
                assert have == number or number.items() <= have.items()
        else:
            have = getattr(got, key)
            assert (list(have) if isinstance(value, list) else have) == value, key


def test_freeze_all_and_refuse_a_changed_term(programme, capsys, monkeypatch, tmp_path):
    prereg.main(["freeze-all", "HEAD"])
    assert len(prereg._frozen_rows("eq_composite")) == 1
    assert len(registry.read_csv_rows(prereg.frozen_path(), prereg.FROZEN_HEADER)) == len(IDS)
    other = tmp_path / "terms.yaml"
    other.write_text(prereg.TERMS.read_text().replace("lag: 0", "lag: 1", 1))
    monkeypatch.setattr(prereg, "TERMS", other)
    with pytest.raises(prereg.PreregError, match="terms.yaml"):
        guard.dev_panel("eq_composite", fetcher(12))


def test_a_term_can_add_but_not_replace(programme, monkeypatch, tmp_path):
    other = tmp_path / "terms.yaml"
    other.write_text("crypto_trend: {ppy: 252}\nmom_div: {add_costs: {bps: {SPY: 0}}}\n"
                     "xa_trend: {add_costs: {bps: {SPY: 0}}}\nrb_core: {alpha_t: 1.0}\n")
    monkeypatch.setattr(prereg, "TERMS", other)
    for name, message in (("crypto_trend", "ppy is in the front matter already"),
                          ("mom_div", "further instruments"), ("xa_trend", "further instruments"),
                          ("rb_core", "only be raised")):
        with pytest.raises(prereg.PreregError, match=message):
            prereg.load(name)


@pytest.mark.parametrize("name", IDS)
def test_the_whole_path_of_every_candidate(programme, name):
    digest = prereg.freeze(name, "HEAD")["sha256"]
    pre = prereg.load(name)
    info = engine.RunInfo("3X", name, "h1", "dev", {})
    bps = pre.costs.get("bps")  # futures state ticks per side instead
    priced = bps if isinstance(bps, dict) else {}
    names = [n for n in priced if n not in ("*", "CRYPTO_SLEEVE")][:3] or NAMES

    def load(where):
        early = pd.Timestamp(getattr(where, "start", None) or pre.dev_start)
        return fetcher(where.ppy, early - pd.DateOffset(years=3), names)

    def run(panel, where, purpose):
        return engine.run_grid(panel, signal, where.grid, **terms_of(where, pre),
                               info=replace(info, purpose=purpose))

    dev = guard.dev_panel(name, load(pre))
    assert dev.eval_start >= pd.Timestamp(pre.dev_start) and dev.ppy == pre.ppy
    grid = run(dev, pre, "dev")
    assert grid.results[0].diagnostics["settings"]["financing_spread"] >= 0.025  # amendment A1
    if name in OWN_WALK:
        assert (pre.headline, pre.grid) == ("walk_forward", {})
        with pytest.raises(ValueError, match="no fold"):      # the default still refuses, loudly
            validate.headline(pre, grid)
    head = validate.headline(pre, grid, min_train_years=OWN_WALK.get(
        name, validate.MIN_TRAIN_YEARS))
    if name in OWN_WALK:
        judged = JUDGED.get(name, ["2022", "2023", "2024"])
        assert [f["test"][0][:4] for f in head.folds] == judged
    locked = run(guard.locked_panel(name, digest, load(pre), "reader"), pre, "locked")
    sets = {}
    for one in pre.replication:
        panel = guard.replication_panel(name, digest, one.name, load(one), "reader")
        assert panel.ppy == one.ppy
        assert panel.eval_start >= pd.Timestamp(one.evaluate_from or one.start)
        sets[one.name] = run(panel, one, "replication").average
    for one in pre.side_reads:
        side = guard.side_panel(name, one.name, load(one))
        engine.run_weights(side, signal(side), engine.Costs(0.0), cash="zero", lag=one.lag,
                           info=replace(info, purpose="robustness"))
        with pytest.raises(ValueError, match="purpose"):
            engine.run_weights(side, signal(side), engine.Costs(0.0), cash="zero", info=info)

    index = head.daily.index
    noise = np.random.default_rng(1).normal(0, 0.01, (len(index), 1 + len(pre.factors)))
    base = pd.Series(noise[:, 0], index)
    if pre.ppy == 365:  # SPY has exchange days only
        base = base[index.day_of_week < 5]
    january = pd.Series(np.where(index.month == 1, index.year.astype(float), np.nan), index)
    inputs = tier.from_results(
        pre, head, grid, benchmark=pd.Series(noise[:, 0], index),
        factors=pd.DataFrame(noise[:, 1:], index, pre.factors) if pre.factors else None,
        base={"SPY": base, "60/40": base * 0.6 + 1e-5}, prior_confirmed=True,
        tradable_declared=True, locked=locked.average, replications=sets,
        windows=january if pre.unit == "window" else None, intraday_probe=True)
    verdict = tier.check(inputs)
    assert verdict["tier"] in ("B", "C") and inputs.locked_reads == 1
    timing = verdict["criteria"][2]["numbers"]
    assert timing["lag"] == pre.lag
    if name == "eq_composite":  # monthly, lag 0: an upper bound fails criterion 2 whatever it earns
        assert verdict["criteria"][2]["passed"] is False
        assert inputs.best_dropped == "3 months" and inputs.total_without_best is not None
        assert not any(r.counts for r in inputs.replications)  # sorts that use the formation day
    if name == "muni_cef_january":
        assert inputs.unit == "window" and len(verdict["conditions"]) == 2
        assert inputs.year_share is not None
    if name in ("mom_div", "loser_eom"):
        assert all(r.counts for r in inputs.replications)  # amendment A5: they skip a month
        assert not inputs.needs_factors and inputs.alpha_t_factors is not None  # A6
    if name == "loser_eom":
        assert "needed 3.0" in verdict["criteria"][3]["sentence"]
    if name == "stockbond_flow":
        assert inputs.max_tier == "B" and inputs.needs_factors  # A8 and A6
    # A4: no gate for a grid average; it stays one where a choice by fold is the headline
    assert inputs.pbo_gate is (pre.headline == "walk_forward")
    assert "tier_with_pbo_gate" in verdict
    if name == "multi_premium":
        assert inputs.mix_base in ("SPY", "60/40")
    if name == "index_reversal_live":
        assert timing["execution"] == "intraday_1540"
        assert verdict["criteria"][2]["passed"] is not None
        unprobed = tier.check(replace(inputs, intraday_probe=None))
        assert unprobed["criteria"][2]["passed"] is not True


def test_lag_0_without_the_label_stays_refused(programme):
    prereg.freeze("rb_core", "HEAD")
    panel = guard.dev_panel("rb_core", fetcher(252, names=["SPY", "IEF", "GLD"]))
    pre = prereg.load("rb_core")
    info = engine.RunInfo("3X", "rb_core", "h1", "dev", {})
    with pytest.raises(ValueError, match="does not allow"):
        engine.run_grid(panel, signal, pre.grid, engine.Costs(5.0), cash="tbill", lag=0,
                        execution="intraday_1540", info=info)
    bound = engine.run_grid(panel, signal, pre.grid, engine.Costs(**pre.costs), cash="tbill",
                            lag=0, info=info)  # allowed as an upper bound, but no evidence
    base = pd.Series(np.random.default_rng(0).normal(0, 0.01, len(bound.net)), bound.net.index)
    with pytest.raises(ValueError, match="lag 0"):
        tier.from_results(pre, validate.headline(pre, bound), bound, benchmark=base,
                          prior_confirmed=True, tradable_declared=True)


def test_the_financing_floor_holds_on_real_data_only(programme):
    prereg.freeze("rb_core", "HEAD")
    panel = guard.dev_panel("rb_core", fetcher(252, names=["SPY", "IEF", "GLD"]))
    info = engine.RunInfo("3X", "rb_core", "h1", "dev", {"leverage": 1.5})
    rows = pd.DataFrame([[1.5, 0.0, 0.0]], panel.prices.index[:1], panel.prices.columns)
    out = engine.run_weights(panel, rows, engine.Costs(0.0, financing_spread=0.015),
                             cash="tbill", info=info)
    day = out.daily.iloc[5]
    assert day["financing"] == pytest.approx((day["long"] - 1) * (day["rf"] + 0.025 / 252))
    dear = engine.run_weights(panel, rows, engine.Costs(0.0, financing_spread=0.04),
                              cash="tbill", info=info)
    assert dear.diagnostics["settings"]["financing_spread"] == 0.04


# ---------------------------------------------------------------------- the new statistics
def test_window_table_by_hand():
    days = pd.bdate_range("2020-01-01", "2022-12-31")
    x = pd.Series(0.0, days)
    x["2020-01-10"], x["2021-01-11"], x["2022-01-10"] = 0.03, 0.01, -0.01
    labels = pd.Series(np.where(days.month == 1, days.year.astype(float), np.nan), days)
    out = stats.window_table(x, labels)
    assert out["n_windows"] == 3 and out["mean"] == pytest.approx(0.01)
    assert out["t"] == pytest.approx(0.01 / 0.02 * np.sqrt(3))
    logs = np.log1p([0.03, 0.01, -0.01])
    assert out["largest_share"] == pytest.approx(logs[0] / logs.sum())
    assert out["outside_log"] == 0


def test_window_against_rest():
    rng = np.random.default_rng(0)
    inside = np.arange(5000) % 21 < 4
    x = rng.normal(0, 0.01, 5000) + 0.002 * inside
    out = stats.window_against_rest(x, inside)
    assert out["difference"] == pytest.approx(x[inside].mean() - x[~inside].mean())
    assert out["t"] > 3 and out["days_inside"] == inside.sum()


def test_calendar_days_compound_onto_sessions():
    days = pd.date_range("2024-01-01", "2024-01-31")
    daily = pd.DataFrame(0.0, days, list(validate.DAILY_COLUMNS))
    daily["net"], daily["rf"] = 0.01, 0.001
    path = validate.Headline("single", daily, None, {}, "synthetic", 365, 1)
    sessions = pd.bdate_range("2024-01-01", "2024-01-31")
    out = validate.onto_sessions(path, sessions)
    monday = out.daily.loc["2024-01-08"]
    assert monday["net"] == pytest.approx(1.01**3 - 1)
    assert monday["excess"] == pytest.approx(1.01**3 - 1.001**3)
    assert out.ppy == 252 and (1 + out.daily["net"]).prod() == pytest.approx(1.01**31)
