"""The market headline and the time label of every price (site/assets/lead.js), run in Node, and
where the site shows live prices and where closing prices."""

import json
import re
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


def node(tmp_path, script):
    """Run a module script beside a copy of the site's scripts and read the JSON it prints."""
    for f in ASSETS.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(script)
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


def js(tmp_path, expression, data, now=NOW):
    return node(
        tmp_path,
        'import { leadLine, pickLead, priceTime } from "./lead.js";\n'
        f"const d = {json.dumps(data)}, now = Date.parse({json.dumps(now)});\n"
        f"console.log(JSON.stringify({expression}));\n",
    )


def lead(tmp_path, assets, world=(), now=NOW):
    return js(tmp_path, "leadLine(d, now)", {"assets": assets, "world": list(world)}, now)


def test_one_short_sentence_with_the_day_of_the_price(tmp_path):
    assert (
        lead(tmp_path, [asset("^GSPC", 0.00655, 0.7, 7349.16)])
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


RADAR_VIEWS = ("sectors-view.js", "sector-view.js", "stock-view.js")


def source(name):
    return (ASSETS / name).read_text()


def imported(name):
    """The local modules a script imports from."""
    return set(re.findall(r'from "\./([\w.-]+\.js)"', source(name)))


def test_live_prices_and_closing_prices_are_on_separate_tabs(tmp_path):
    """Live prices are in the market list (market-list.js); the closing prices of the stock radar
    have views of their own, and say that they are closing prices."""
    # separate addresses
    assert 'parts[1] === "list"' in source("market-list.js")
    assert 'parts[1] === "sectors"' in source("sectors-view.js")
    assert 'parts[1] === "sector"' in source("sector-view.js")
    assert 'parts[1] === "stock"' in source("stock-view.js")
    # neither side reads the other's data
    assert "radar-data.js" not in imported("market-list.js")
    assert "loadRadar" not in source("market-list.js")
    for name in RADAR_VIEWS:
        assert not imported(name) & {"market-data.js", "lead.js", "market-list.js"}, name
    # every script that loads the radar is known here: a new one has to say how it labels it
    loads = re.compile(r"\b(loadRadar|loadIndex)\b")
    loaders = {f.name for f in ASSETS.glob("*.js") if loads.search(f.read_text())}
    loaders -= {"market-data.js", "radar-data.js"}  # where the two loaders are defined
    assert loaders == {*RADAR_VIEWS, "markets-board.js", "shell.js"}
    # the full views show the labelled note
    for name in RADAR_VIEWS:
        assert "${closeNote(idx)}" in source(name), name
    note = node(
        tmp_path,
        'import { closeNote } from "./radar-data.js";\n'
        f"const now = new Date({json.dumps(NOW)});\n"
        "const note = (stale) => closeNote({ asof: '2026-12-21', stale }, now);\n"
        "console.log(JSON.stringify([false, true].map(note)));\n",
    )
    assert all("closing prices" in html and "21 Dec" in html for html in note)
    # the board's stock tile dates its figures as of a close; the search shows names only
    assert 'idx.stale ? "data of" : "close"' in source("markets-board.js")
    assert "const { t, n } = radar.stocks;" in source("shell.js")
    assert not re.findall(r"radar\.stocks\.\w+", source("shell.js"))
    for f in ASSETS.glob("*.js"):
        assert "barely moved" not in f.read_text(), f.name


def test_the_headline_names_a_peak_the_price_has_left(tmp_path):
    a = live("BZ=F", 0.0274, 0.98, 90.97)
    a["sigma_day"] = 0.028
    a["src"]["range"] = {"high": 92.02, "high_at": "2026-12-22T13:10:00Z",
                         "low": 88.13, "low_at": "2026-12-21T23:00:00Z"}
    assert lead(tmp_path, [a]) == (
        "Brent crude is up 2.7% today at $90.97, after a high of $92.02.")
    a["last"] = 91.9  # still near the high: nothing to add
    assert lead(tmp_path, [a]) == "Brent crude is up 2.7% today at $91.90."


def index(ticker, ret, sigma, rv_mean, **kw):
    return {**live(ticker, ret, sigma, 27408, **kw), "rv_mean": rv_mean}


def why(tmp_path, assets):
    pick = "(({id, why}) => ({id, why}))(pickLead(d, now))"
    c = js(tmp_path, pick, {"assets": assets, "world": []})
    return c["id"], c["why"]


def test_stocks_lead_over_an_ordinary_move_of_oil(tmp_path):
    """22 Dec 2026, 17:42: Brent moved exactly as usual, the Nasdaq fell 1.8 %."""
    day = [index("^GSPC", -0.0067, -0.42, 0.142), index("^NDX", -0.0176, -0.76, 0.2),
           live("BZ=F", 0.0278, 1.0, 91.2),
           live("XLK", -0.0291, -1.0, name="Technology", group="Sectors")]
    assert why(tmp_path, day) == ("^NDX", "stocks")
    assert lead(tmp_path, day) == (
        "The Nasdaq 100 is down 1.8% today, with technology the weakest sector (\u22122.9%).")


def test_a_real_outlier_leads_when_stocks_are_calm(tmp_path):
    spx = index("^GSPC", 0.003, 0.2, 0.142)
    assert why(tmp_path, [spx, live("GC=F", 0.031, 2.4, 3650)]) == ("GC=F", "event")
    assert why(tmp_path, [spx, live("GC=F", 0.02, 1.6, 3650)]) == ("GC=F", "other")
    # a sector at twice its normal day is no headline, at three times it is
    small = {"name": "Utilities", "group": "Sectors"}
    # while stocks are calm 1.5 is enough
    assert why(tmp_path, [spx, live("XLU", 0.02, 2.4, **small)])[0] == "XLU"
    busy = index("^GSPC", -0.012, -0.9, 0.142)
    assert why(tmp_path, [busy, live("XLU", 0.02, 2.4, **small)]) == ("^GSPC", "stocks")
    assert why(tmp_path, [busy, live("XLU", 0.03, 3.6, **small)]) == ("XLU", "event")


def test_a_quiet_day_is_called_quiet(tmp_path):
    day = [index("^GSPC", 0.002, 0.15, 0.142), live("GC=F", 0.005, 0.4, 3650)]
    assert lead(tmp_path, day) == "A quiet day for stocks: the S&P 500 is up 0.2% today at 27,408."


def test_headline_and_table_share_one_market(tmp_path):
    # a day on which the headline's market is not the largest move against a normal day
    day = [index("^GSPC", -0.0067, -0.42, 0.142), index("^NDX", -0.0176, -0.76, 0.2),
           live("BZ=F", 0.0278, 1.0, 91.2),
           live("XLK", -0.0291, -1.0, name="Technology", group="Sectors")]
    # the table's two functions are private to the view: export them from the copy that is run
    (tmp_path / "list.js").write_text(
        source("market-list.js") + "\nexport { tabsOf, marketTable };\n"
    )
    pick, label, first, sub, href, drawn, largest = node(
        tmp_path,
        'import { tabsOf, marketTable } from "./list.js";\n'
        'import { leadCandidates, pickLead } from "./lead.js";\n'
        f"const d = {json.dumps({'assets': day, 'world': []})};\n"
        f"Date.now = () => Date.parse({json.dumps(NOW)});\n"
        "const tab = tabsOf(d)[0], row = tab.rows[0];\n"
        'const drawn = marketTable(tab).match(/<a class="lrow[^>]*href="([^"]*)"/)[1];\n'
        "console.log(JSON.stringify([pickLead(d).id, tab.label, row.r.key, row.sub, row.r.href,\n"
        "  drawn, leadCandidates(d)[0].id]));\n",
    )
    assert label == "Top moves"
    assert pick != largest  # otherwise this day would not tell the two apart
    assert (first, sub) == (pick, "headline")
    assert drawn == href


def test_the_advice_tag_says_who_gave_it(tmp_path):
    out = node(
        tmp_path,
        'import { auditTag } from "./lab-kit.js";\n'
        'const tag = (a) => auditTag(a, { static: true });\n'
        "const given = [{ verdict: 'hold', by: 'lead' }, { verdict: 'hold' }];\n"
        "console.log(JSON.stringify(given.map(tag)));\n",
    )
    assert "Lead: hold" in out[0] and "Audit" not in out[0]
    assert "Audit: hold" in out[1]
