import json
from pathlib import Path

import pandas as pd
import pytest

from quantdesk.feeds import consensus, validate
from quantdesk.feeds.schema import Quote

FX = Path(__file__).parent / "fixtures" / "feeds"
NOW = pd.Timestamp("2026-12-21 15:40", tz="UTC")


def q(src, price, ts="2026-12-21T15:37:00Z", flags=(), **kw):
    return Quote(id="SPY", source=src, source_symbol="SPY", price=price, ts_utc=ts,
                 session_date="2026-12-21", mic="ARCX", flags=list(flags), **kw)


PRI = ["twelvedata", "yahoo", "finnhub"]


@pytest.mark.parametrize("name,cands,outliers,exp_src,exp_flag", [
    ("rule3 single", [q("yahoo", 100)], set(), "yahoo", "single_source"),
    ("rule4 all within tol", [q("twelvedata", 100), q("yahoo", 100.05), q("finnhub", 99.98)],
     set(), "twelvedata", "ok"),
    ("rule5 three sources: nearest to median", [q("twelvedata", 100), q("yahoo", 101),
                                                 q("finnhub", 101.02)], set(), "yahoo", "resolved"),
    ("rule5 two sources: keep primary, disputed", [q("twelvedata", 100), q("yahoo", 101)], set(),
     "twelvedata", "disputed"),
    ("rule5 two sources: primary outlier -> fallback", [q("twelvedata", 100), q("yahoo", 101)],
     {"twelvedata"}, "yahoo", "fallback"),
    ("rule1 stale TD, fresh Yahoo -> Yahoo fallback",
     [q("twelvedata", 100, ts="2026-12-21T14:00:00Z", flags=["stale"]), q("yahoo", 100.1)], set(),
     "yahoo", "fallback"),
    ("rule1 only stale left", [q("twelvedata", 100, flags=["stale"])], set(), "twelvedata",
     "single_source"),
    ("rule1 invalid dropped", [q("twelvedata", -1, flags=["invalid"]), q("yahoo", 100)], set(),
     "yahoo", "single_source"),
    ("not comparable (stamps 40 min apart): no comparison",
     [q("twelvedata", 100), q("yahoo", 105, ts="2026-12-21T14:57:00Z")], set(), "twelvedata",
     "single_source"),
])
def test_selection_rules(name, cands, outliers, exp_src, exp_flag):
    res, rows = consensus.resolve("SPY", cands, PRI, 8.0, NOW, outliers=outliers)
    assert res.quote.source == exp_src and res.flag == exp_flag, name


def test_rule6_unconfirmed_and_display_switch():
    res, _ = consensus.resolve("SPY", [q("yahoo", 100)], PRI, 8.0, NOW, outliers={"yahoo"})
    assert "unconfirmed" in res.extra_flags
    # display off: TD votes but is never the shown source
    res, rows = consensus.resolve("SPY", [q("twelvedata", 100), q("yahoo", 100.02)], PRI, 8.0, NOW,
                                  td_display=False)
    assert res.quote.source == "yahoo" and res.flag == "ok" and len(rows) == 1
    res, _ = consensus.resolve("SPY", [q("twelvedata", 100), q("yahoo", 101), q("finnhub", 100.01)],
                               PRI, 8.0, NOW, td_display=False)
    assert res.quote.source != "twelvedata"


def test_deviation_rows_and_provenance():
    res, rows = consensus.resolve("SPY", [q("twelvedata", 100), q("yahoo", 100.14)], PRI, 8.0, NOW)
    assert rows[0]["dev_bp"] == pytest.approx(14.0, abs=0.1) and not rows[0]["ok"]
    s = res.src()
    assert {"id", "asof", "final", "vs", "dev_bp", "flag", "n"} <= set(s)
    df = pd.DataFrame(rows)
    r = consensus.rollup(df, "2026-12-21")
    assert r.iloc[0]["breaches"] == 1 and r.iloc[0]["pair"] == "twelvedata~yahoo"


def test_yields_compared_in_bp_and_futures_by_returns():
    assert validate.dev_bp(4.45, 4.452, "yield") == pytest.approx(0.2)
    # futures vs spot: levels differ (basis) but returns agree -> within 60 bp
    assert validate.dev_bp(0.0100, 0.0040, "return") == pytest.approx(60)
    assert validate.roll_suspected(0.04, 0.001) and not validate.roll_suspected(0.01, 0.002)


def test_staleness_open_and_closed():
    old = q("twelvedata", 100, ts="2026-12-21T14:00:00Z")
    assert validate.is_stale(old, NOW, 25, "ARCX")
    assert not validate.is_stale(q("yahoo", 100), NOW, 25, "ARCX")
    sat = pd.Timestamp("2026-12-19 12:00", tz="UTC")
    fri = Quote(id="SPY", source="yahoo", source_symbol="SPY", price=1, session_date="2026-12-18",
                mic="ARCX", ts_utc="2026-12-18T21:00:00Z")
    assert not validate.is_stale(fri, sat, 25, "ARCX")
    assert validate.is_stale(fri, NOW, 25, "ARCX")


def test_sanity_and_outlier():
    assert not validate.sane(q("x", -3))
    assert not validate.sane(Quote(id="U", source="x", source_symbol="U", price=25, asset_class="yield"))
    assert validate.is_outlier(validate.zscore(q("x", 90, prev_close=100), 0.01))
    assert not validate.is_outlier(validate.zscore(q("x", 99, prev_close=100), 0.01))


# --------------------------------------------------------------- UUP distribution fixtures
def test_uup_day1_suspected_distribution():
    f = json.loads((FX / "uup_2026-12-21/day1_live.json").read_text())
    r = validate.distribution_check(f["live"], f["prev_close"], f["proxy_ret"], f["beta"],
                                    f["resid_sigma"], f["month"], f["distribution_months"])
    assert r is not None and 0.75 <= r["est_amount"] <= 0.85
    # a normal -0.3 % day with the proxy flat is not flagged
    assert validate.distribution_check(30.40, 30.49, 0.0, 0.85, 0.003, 12, [12]) is None
    # no proxy: z < -4 in a distribution month
    assert validate.distribution_check(29.6952, 30.49, None, 1, 0.003, 12, [12], z=-8)
    assert not validate.distribution_check(29.6952, 30.49, None, 1, 0.003, 6, [12], z=-8)


def test_uup_day2_total_return_clears_flag():
    f = json.loads((FX / "uup_2026-12-21/day2_adjusted.json").read_text())
    assert abs(validate.total_return_1d(f["live"], f["prev_close"], f["dividend"])) < 0.003


def test_adjustment_mismatch_and_beta():
    assert validate.adjustment_mismatch(0.9739, 1.0)
    assert not validate.adjustment_mismatch(0.9990, 0.9995)
    import numpy as np
    rng = np.random.default_rng(1)
    x = pd.Series(rng.normal(0, 0.005, 300))
    y = 0.8 * x + pd.Series(rng.normal(0, 0.001, 300))
    beta, sig = validate.ols_beta(y, x)
    assert 0.75 < beta < 0.85 and sig < 0.002
