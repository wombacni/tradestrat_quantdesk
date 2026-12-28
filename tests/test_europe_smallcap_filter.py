"""The fund behind three market filters, on made-up data only: the present filter against the
area's code, look-ahead, the owner's crossing, repairs, readings, refusals and the one read."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
NL = ROOT / "scripts" / "nl"
if str(NL) not in sys.path:
    sys.path.insert(0, str(NL))
from bench import guard, prereg, registry  # noqa: E402
from tests_europe_smallcap_filter import claims, funds, rules, run  # noqa: E402

ALL = ("present", "trend", *rules.OWNER, *rules.DESK, *rules.TOOLKIT)


def market(n=2600, seed=3, first="2010-01-04") -> pd.Series:
    rng = np.random.default_rng(seed)
    wave = 0.0012 * np.sin(np.arange(n) / 130)  # long rises and falls
    return pd.Series(wave + rng.normal(0, 0.01, n), pd.bdate_range(first, periods=n))


# ------------------------------------------------------------------------------- the rules
@pytest.mark.parametrize("form", ALL)
def test_no_form_looks_ahead(form):
    """Cut at t and at t+50: the shares held up to t are the same, and so is t+1's decision base."""
    r = pd.DataFrame({"market": market(), "cash": 0.0001})
    whole = rules.exposure(r, form)
    assert 0.02 < (whole < 1).mean() < 0.98
    for t in (700, 1333, 2100):
        short, longer = rules.exposure(r.iloc[:t], form), rules.exposure(r.iloc[: t + 50], form)
        pd.testing.assert_series_equal(short, longer.iloc[:t], check_freq=False)
        pd.testing.assert_series_equal(short, whole.iloc[:t], check_freq=False)
        later = r.copy()  # other returns from day t-1 on
        later.iloc[t - 1 :, 0] = -0.05
        changed = rules.exposure(later, form)
        pd.testing.assert_series_equal(changed.iloc[: t + 1], whole.iloc[: t + 1])


def test_the_present_filter_is_the_one_of_the_area():
    """Written out a second time: signal of the close before, traded on sessions 5, 10, 15, last."""
    r = market(900)
    level = (1 + r).cumprod().to_numpy()
    month = r.index.to_period("M")
    share = np.zeros(len(r))
    for k in (5, 10, 15, 0):
        inside, session = 1.0, 0
        for t in range(len(r)):
            share[t] += inside / 4
            session = 1 if t == 0 or month[t] != month[t - 1] else session + 1
            last = t + 1 < len(r) and month[t + 1] != month[t]
            if (session == k if k else last) and t >= 1:
                s = t - 1
                inside = float(
                    not (s >= 252 and level[s] < level[s - 252] and level[s] < level[s - 21])
                )
    np.testing.assert_allclose(rules.exposure(r, "present"), share)


def test_the_crossing_goes_out_and_comes_back():
    r = pd.Series(
        [0.002] * 200 + [-0.01] * 40 + [0.01] * 80, pd.bdate_range("2015-01-01", periods=320)
    )
    e = rules.exposure(r, "ema_10_50")
    assert set(e) == {0.0, 1.0} and e.iloc[:201].eq(1).all()
    out = int(np.argmax(e.to_numpy() == 0))
    assert 203 < out < 215  # days after the turn, not months
    assert e.iloc[-1] == 1 and rules.exposure(r, "present").iloc[:230].eq(1).all()
    level = (1 + r).cumprod()
    gap = level.ewm(span=10, adjust=False).mean() / level.ewm(span=50, adjust=False).mean() - 1
    assert (
        gap.iloc[out - 2] < -rules.BAND <= gap.iloc[out - 3]
    )  # seen at t-1, sold at t, out at t+1


def test_costs_and_spells_by_hand():
    days = pd.bdate_range("2020-01-01", periods=5)
    fund = pd.Series([0.1, 0.1, -0.5, 0.2, 0.1], days)
    cash = pd.Series(0.01, days)
    part = pd.DataFrame({0: [1.0, 1, 0, 0, 1]}, days)
    net = rules.book(fund, cash, part[0], 25)
    np.testing.assert_allclose(net, [0.1, 0.1, 0.01 - 0.0025, 0.01, 0.1 - 0.0025])
    s = rules.spells(part, fund, cash).iloc[0]
    assert (s["first"], s["last"], s["open"]) == (days[2], days[3], False)
    assert np.exp(s["fund"]) == pytest.approx(0.5 * 1.2)
    assert rules.largest_loss(fund) == pytest.approx(-0.5)


# ------------------------------------------------------------------------------- the prices
def test_dollar_bars_and_bad_prints_are_repaired():
    days = pd.bdate_range("2008-10-01", "2009-06-30")
    rng = np.random.default_rng(1)
    level = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, len(days))), days)
    usd = pd.Series(np.linspace(1.25, 1.45, len(days)), days)
    prices = {t: level.copy() for t in funds.CFG["funds"]}
    for t in (run.FUND, run.SIGNAL):
        prices[t] = level * usd.where(days <= "2008-12-31", 1.0)
    prices[run.FUND].iloc[100] *= 1.3
    table, dropped = funds.repaired(prices, usd)
    assert dropped[run.FUND] == [days[100]] and dropped[run.SIGNAL] == []
    np.testing.assert_allclose(table[run.SIGNAL], level)
    assert table[run.FUND].iloc[100] == pytest.approx(level.iloc[99])


def test_a_bad_print_is_judged_without_later_days():
    x = pd.Series(100.0, pd.bdate_range("2012-01-02", periods=120))
    p = x.copy()
    p.iloc[60:] *= 1.5
    bad = funds.bad_prints(p, x, 0.07, 21)
    pd.testing.assert_series_equal(
        bad.iloc[:70], funds.bad_prints(p.iloc[:70], x.iloc[:70], 0.07, 21), check_freq=False
    )
    assert bad.iloc[60] and not bad.iloc[-1]


def test_later_prices_are_refused(tmp_path):
    for t in funds.CFG["funds"]:
        pd.DataFrame(
            {"close": [1.0, 1.1]}, pd.DatetimeIndex(["2021-12-30", "2022-01-03"])
        ).to_parquet(tmp_path / f"{t}.parquet")
    with pytest.raises(RuntimeError, match="reaches past 2021-12-31"):
        funds.raw(tmp_path, funds.DEV_END)
    with pytest.raises(ValueError, match="2021 only"):
        funds.published("2022-01-31")


def test_every_development_request_ends_in_2021(monkeypatch, tmp_path):
    asked = []
    monkeypatch.setattr(funds, "_download", lambda end, folder: asked.append(end))
    funds.fetch_development(tmp_path)
    assert asked == ["2021-12-31"]


# ------------------------------------------------------------------------------- the claims
def test_the_readings():
    def m(ratio, behind, held=-0.30, share=0.8, growth=0.05, loss=-0.1):
        return {
            "held_loss": held, "ratio": ratio, "behind": behind, "share": share,
            "growth": growth, "loss": loss, "mix_growth": 0.04, "mix_loss": -0.15,
        }  # fmt: skip

    assert claims.reading(m(0.6, 2.0)) == claims.reading(m(0.6, -3.0)) == "PASS"
    assert claims.reading(m(0.7, 2.0)) == claims.reading(m(0.6, 3.0)) == "NOT SHOWN"
    assert claims.reading(m(0.95, 0.0)) == claims.reading(m(0.5, 6.0)) == "AGAINST"
    assert claims.reading(m(0.2, 0.0, held=-0.15)) == "NOT SHOWN"
    # under 60% invested: only a form better than that share held, on both counts, passes
    assert claims.reading(m(0.4, 1.0, share=0.5)) == "PASS"
    assert claims.reading(m(0.4, 1.0, share=0.5, growth=0.03)) == claims.LESS
    assert claims.reading(m(0.4, 1.0, share=0.5, loss=-0.16)) == claims.LESS
    assert claims.reading(m(0.4, 1.0, share=0.6, growth=0.03)) == "PASS"
    assert claims.reading(m(0.95, 1.0, share=0.5, growth=0.03)) == "AGAINST"


def test_the_same_share_by_hand():
    days = pd.bdate_range("2022-01-03", periods=4)
    held, cash = pd.Series([0.1, -0.2, 0.1, 0.0], days), pd.Series(0.01, days)
    share = pd.Series([1.0, 0, 0, 1], days)
    m = claims.measure(held, rules.book(held, cash, share, 0), cash, share, years=1)
    assert m["share"] == 0.5 and m["loss"] == 0
    assert m["mix_loss"] == pytest.approx(0.5 * -0.2 + 0.5 * 0.01)
    assert claims.beats_mix(m)


def test_the_toolkit_is_called_and_not_copied():
    """Same share as the toolkit's own call; Page-Hinkley again in a plain loop."""
    r = market(1500)
    s = pd.DataFrame({"market": r, "cash": 0.0001})
    d = rules.frame((1 + r).cumprod(), ret=r.to_numpy(), rf=0.0001)
    for form in ("page_hinkley", "kalman"):
        pd.testing.assert_series_equal(
            rules.exposure(s, form), rules.trend_toolkit.exposure(form, d), check_names=False
        )
    x = (np.log1p(r) - np.log1p(0.0001)).to_numpy()
    held, inside, up, down, total, n = np.ones(len(x) + 2), 1.0, 0.0, 0.0, 0.0, 0
    top, weight = 0.0, 0.0
    for t, v in enumerate(x):
        vol = max((top / weight) ** 0.5, 1e-4) if t else max(abs(x[0]), 1e-4)
        z = float(np.clip(v / vol, -8, 8))
        top, weight = top * (1 - 2 / 61) + v * v, weight * (1 - 2 / 61) + 1
        n, total = n + 1, total + z
        z -= max(total / n, 0) if inside else min(total / n, 0)
        up, down = max(0, up + z - 0.1), max(0, down - z - 0.1)
        if down > 11.92 or up > 11.92:
            inside, up, down, total, n = float(up > 11.92), 0.0, 0.0, 0.0, 0
        held[t + 2] = inside
    np.testing.assert_allclose(rules.exposure(s, "page_hinkley"), held[: len(x)])
    with pytest.raises(ValueError, match="cash return"):
        rules.exposure(r, "kalman")


def test_power_tells_a_filter_from_luck():
    r = market(2600) + 0.003 * np.sin(np.arange(2600) / 130)  # trends a crossing must catch
    pool = pd.DataFrame({"fund": r, "market": r, "cash": 0.0}, r.index)
    out = claims.power(pool, ("ema_10_50",), sims=20)
    good, luck = out["ema_10_50", "as measured"], out["ema_10_50", "worthless"]
    assert good["median ratio"] < luck["median ratio"]
    assert sum(good[k] for k in claims.READINGS) == pytest.approx(1)


# ----------------------------------------------------------------------------- the one read
@pytest.fixture
def desk(tmp_path, monkeypatch):
    """The plan in a small repository of its own, and made-up returns in place of the provider."""
    root = tmp_path / "desk"
    folder = root / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    text = prereg.path_of(run.ID).read_text()
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    (folder / f"{run.ID}.md").write_text(text)
    for args in (
        ["init", "-q"],
        ["config", "user.email", "a@b.c"],
        ["config", "user.name", "a"],
        ["add", "-A"],
        ["commit", "-q", "-m", "plan"],
    ):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    monkeypatch.setattr(run, "unchanged_since", lambda commit: None)
    monkeypatch.setattr(funds, "check_files", lambda: None)
    monkeypatch.setattr(run, "preflight", lambda: None)
    monkeypatch.setattr(run, "signals", lambda r: 2 * (run.made_up()[1],))
    asked = []

    def fetch(start, end):
        assert prereg.locked_reads(run.ID)  # logged before anything is fetched
        asked.append(end)
        r, _ = run.made_up()
        return {
            "prices": (1 + r[[run.FUND, run.SIGNAL]]).cumprod(),
            "rf": r[run.CASH],
            "extra": {
                "returns": r,
                "note": pd.DataFrame({"days_apart": [0], "dropped_after_2021": [0]}),
            },
            "static": ("note",),
        }

    monkeypatch.setattr(run, "fetch", fetch)
    return asked


def test_the_read_needs_a_freeze_and_a_reader(desk):
    with pytest.raises(SystemExit, match="needs --reader"):
        run.main(["--stage", "run"])
    with pytest.raises(prereg.PreregError, match="not frozen"):
        run.main(["--stage", "run", "--reader", "somebody"])
    assert desk == [] and prereg.locked_reads(run.ID) == []


def test_the_read_happens_once_and_writes_statistics_only(desk):
    prereg.freeze(run.ID, "HEAD")
    with pytest.raises(guard.GuardError, match="did not develop"):
        run.main(["--stage", "run", "--reader", prereg.load(run.ID).team])
    assert desk == []
    run.main(["--stage", "run", "--reader", "somebody"])
    assert desk == [pd.Timestamp("2026-11-30")]
    out = json.loads((run.results_dir() / "result.json").read_text())
    text = (run.results_dir() / "RESULT.md").read_text()
    assert out["period"] == ["2022-01-03", "2026-11-30"] and out["complete"]
    assert f"**{out['forms']['present']['reading']}** (primary claim" in text
    assert list(out["forms"]) == [*run.FORMS.values(), *funds.CFG["beside"]]
    assert list(run.FORMS.values()) == ["present", "page_hinkley", "kalman"]
    assert list(registry.read()["purpose"]) == 3 * ["locked"] + 4 * ["robustness"]

    def longest(x):
        if isinstance(x, dict | list):
            return max([len(x), *(longest(v) for v in (x.values() if isinstance(x, dict) else x))])
        return 0

    assert longest(out) < 25  # no daily or monthly series
    with pytest.raises(SystemExit, match="read once"):
        run.main(["--stage", "run", "--reader", "somebody"])
    (run.results_dir() / "result.json").unlink()
    with pytest.raises(guard.GuardError, match="already read"):
        run.main(["--stage", "run", "--reader", "somebody else"])


def test_the_words_for_the_three_claims():
    def say(a, b, c):
        forms = zip(run.FORMS.values(), (a, b, c), strict=True)
        return "\n".join(run.sentences({f: {"reading": x} for f, x in forms}))

    text = say("NOT SHOWN", "AGAINST", "PASS")
    assert text.startswith("**NOT SHOWN** (primary claim")
    assert "The form chosen with hindsight passed." in text
    assert "chosen with hindsight" not in say("PASS", "PASS", "NOT SHOWN")
    assert "because little was held" in say("NOT SHOWN", claims.LESS, "NOT SHOWN")


def test_code_that_is_not_in_the_frozen_commit_is_refused():
    with pytest.raises(SystemExit, match="not the file of the frozen commit"):
        run.unchanged_since("0" * 40)


def test_the_plan_the_settings_and_the_code_say_the_same():
    pre, cfg = prereg.load(run.ID), funds.CFG
    months = (pre.locked_end.year - pre.locked_start.year) * 12 + pre.locked_end.month
    assert months == cfg["power"]["months"] and pre.dev_end == funds.DEV_END.date()
    assert pre.max_tier == "C" and pre.costs["bps"] == cfg["costs"]["unit"] and pre.lag == 1
    assert (cfg["rule"]["slow"], cfg["rule"]["fast"]) == (rules.SLOW, rules.FAST)
    assert tuple(cfg["rule"]["days"]) == rules.DAYS
    assert cfg["selection"]["owner"]["band"] == rules.BAND
    assert tuple(cfg["selection"]["owner"]["pairs"]) == rules.OWNER
    assert tuple(cfg["selection"]["desk"]) == rules.DESK
    assert all((ROOT / name).exists() for name in run.CODE)
    assert set(rules.TOOLKIT) == {"page_hinkley", "kalman", "vote"} & set(run.ALL)
    kit = rules.trend_toolkit.SETTINGS["tools"]
    assert kit["page_hinkley"]["params"] == {"shift": 0.2, "arl": 504, "vol": 60}
    text = pre.path.read_text()
    assert all(one["isin"] in text for one in cfg["funds"].values())
