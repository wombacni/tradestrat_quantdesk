"""The market headline and the time label of every price (site/assets/lead.js), run in Node."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[1] / "site" / "assets"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs Node")

NOW = "2026-12-22T12:07:00Z"  # Tuesday, 13:07 in Berlin, US markets shut


def asset(ticker, ret, sigma, last=100.0, date="2026-12-21", final=True, asof=None, **kw):
    src = {"asof": asof or f"{date}T20:59:00Z", "final": final, "flag": "ok", "flags": []}
    return {
        "ticker": ticker,
        "name": kw.pop("name", ticker),
        "group": kw.pop("group", ""),
        "last": last,
        "ret_1d": ret,
        "sigma_move": sigma,
        "date": date,
        "src": {**src, **kw},
    }


def live(ticker, ret, sigma, last=100.0, **kw):
    return asset(
        ticker, ret, sigma, last, date="2026-12-22", final=False, asof="2026-12-22T11:55:00Z", **kw
    )


def js(tmp_path, expression, data, now=NOW):
    for f in ASSETS.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(
        'import { leadLine, leadCandidates, priceTime } from "./lead.js";\n'
        f"const d = {json.dumps(data)}, now = Date.parse({json.dumps(now)});\n"
        f"console.log(JSON.stringify({expression}));\n"
    )
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def lead(tmp_path, assets, world=(), now=NOW):
    return js(tmp_path, "leadLine(d, now)", {"assets": assets, "world": list(world)}, now)


def test_one_short_sentence_with_the_day_of_the_price(tmp_path):
    assert (
        lead(tmp_path, [asset("^GSPC", 0.00655, 0.4, 7349.16)])
        == "The S&P 500 closed 0.7% higher on Monday at 7,349."
    )
    assert (
        lead(tmp_path, [live("SI=F", -0.0258, -0.82, 41.195)])
        == "Silver is down 2.6% today at $41.20."
    )
    assert (
        lead(tmp_path, [live("GC=F", 0.031, 3.4, 3650)])
        == "Gold is up 3.1% today at $3,650, more than 3 times its usual daily move."
    )


def test_a_move_of_today_goes_before_an_equal_one_of_yesterday(tmp_path):
    assert lead(tmp_path, [asset("^NDX", 0.01, 0.8), live("^GDAXI", 0.01, 0.8, 25954)]).startswith(
        "The DAX is up"
    )


def test_a_sector_reads_like_a_sentence(tmp_path):
    a = asset("XLI", -0.0217, -1.5, name="Industrials", group="Sectors")
    assert lead(tmp_path, [a]) == "US industrial stocks closed 2.2% lower on Monday."


def test_payouts_and_doubtful_prices_never_make_the_headline(tmp_path):
    spx = asset("^GSPC", 0.002, 0.1, 7349)
    for flag in ("suspected_distribution", "stale", "disputed", "unconfirmed"):
        assert "S&P 500" in lead(tmp_path, [spx, live("GC=F", -0.05, -5, flags=[flag])])
    # the dollar fund is not a headline market at all: the dollar index is
    assert "S&P 500" in lead(
        tmp_path, [spx, live("UUP", -0.026, -6, name="US dollar", group="Cross-asset")]
    )


def test_yield_in_basis_points(tmp_path):
    y = {
        "kind": "yield",
        "key": "US10Y",
        "name": "US 10Y",
        "last": 5.02,
        "chg_1d": 14.0,
        "sigma_move": 2.2,
        "date": "2026-12-21",
        "src": {"asof": "2026-12-21", "final": True, "flags": []},
    }
    assert lead(tmp_path, [], [{"items": [y]}]) == (
        "The US 10-year yield closed 14 basis points higher on Monday at 5.02%, "
        "more than twice its usual daily move."
    )


@pytest.mark.parametrize(
    "now,item,label,is_live",
    [
        (NOW, asset("SPY", 0, 0), "Mon close", False),
        (NOW, live("DAX", 0, 0), "12:55", True),
        (
            NOW,
            asset("^N225", 0, 0, date="2026-12-22", asof="2026-12-22T06:20:00Z"),
            "today\u2019s close",
            False,
        ),
        ("2026-12-21T21:45:00Z", asset("SPY", 0, 0), "today\u2019s close", False),
        ("2026-12-28T09:00:00Z", asset("SPY", 0, 0, date="2026-12-24"), "Thu close", False),
        ("2027-01-05T09:00:00Z", asset("SPY", 0, 0, date="2026-12-21"), "21 Dec close", False),
        ("2026-12-23T07:00:00Z", live("DAX", 0, 0), "Tue", False),
    ],
)
def test_every_price_says_when_it_is_from(tmp_path, now, item, label, is_live):
    t = js(tmp_path, "priceTime(d, now)", item, now)
    assert (t["label"], t["live"]) == (label, is_live)


def test_live_prices_and_closing_prices_are_on_separate_tabs():
    market = (ASSETS / "market.js").read_text()
    assert '["sectors", "Sectors & stocks"]' in market
    assert "barely moved" not in market
    assert "closing prices" in (ASSETS / "radar.js").read_text()
