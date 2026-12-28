"""The page of our own paper account (site/assets/desk-account*.js), run in Node: number formats for
coins and stocks, the text of an own trade as the back end reads it, and the sentence above the
Paper board."""

import json
import shutil
import subprocess
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from quantdesk.desk_account.run import parse_order

ASSETS = Path(__file__).resolve().parents[1] / "site" / "assets"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs Node")


def node(tmp_path, script):
    """Run a module script beside a copy of the site's scripts and read the JSON it prints."""
    for f in ASSETS.glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "run.js").write_text(script)
    done = subprocess.run(
        [NODE, "run.js"], cwd=tmp_path, capture_output=True, text=True, timeout=60
    )
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout)


def data(tmp_path, expr):
    return node(
        tmp_path,
        f"import * as D from './desk-account-data.js';\nconsole.log(JSON.stringify({expr}));",
    )


def test_prices_and_quantities_keep_their_figures(tmp_path):
    prices = "[48605.5, 1664.1558, 240, 1.0321, 5.615, 0.08123, 0.00000412, 0, null]"
    assert data(tmp_path, f"{prices}.map(D.fPrice)") == [
        "48,605.5", "1,664.16", "240.00", "1.0321", "5.615", "0.08123", "0.00000412", "0", "–",
    ]
    got = data(tmp_path, "[935.90344531, 0.002, 12345.6].map(D.fQty)")
    assert got == ["935.9034", "0.002", "12,346"]
    got = data(tmp_path, "[9844.65, 97.56, -975.6, 0, null].map(D.fUsd)")
    assert got == ["$9,845", "$97.56", "−$976", "$0.00", "–"]
    assert data(tmp_path, "[2.12, -61.31, 0].map(D.fUsdSg)") == ["+$2.12", "−$61.31", "$0.00"]


def test_an_amount_is_never_guessed(tmp_path):
    good = data(tmp_path, "['1500', '1,500', '1.500', '$2 500'].map(D.cleanUsd)")
    assert good == [1500, 1500, 1500, 2500]
    bad = "['1500,50', '15.5', '1,50', '-5', '0', '', 'all']"
    assert data(tmp_path, f"{bad}.map(D.cleanUsd)") == [None] * 7


@pytest.mark.parametrize(
    ("symbol", "kind", "side", "usd"),
    [
        (" nvda ", "stock", "buy", "1,500"),
        ("BRK.B", "stock", "sell", "900"),
        ("1000pepe", "coin", "sell", "25"),
        ("BTC", "coin", "close", ""),
    ],
)
def test_the_back_end_reads_what_the_form_sends(tmp_path, symbol, kind, side, usd):
    trade = {"symbol": symbol, "kind": kind, "side": side, "usd": usd}
    q = parse_qs(urlparse(data(tmp_path, f"D.issueUrl({json.dumps(trade)})")).query)
    name, amount = symbol.strip().upper(), "all" if side == "close" else usd.replace(",", "")
    assert q["title"] == [f"Desk trade: {side} {name} {amount}"]
    assert q["body"] == [f"symbol: {name}\nkind: {kind}\nside: {side}\nusd: {amount}"]
    order = parse_order(q["body"][0], "7", "2026-12-28T10:00:00Z")
    kept = name.replace(".", "-") if kind == "stock" else name       # one name for a share class
    assert [order[k] for k in ("symbol", "kind", "side", "usd")] == [kept, kind, side, amount]


def test_a_wrong_entry_says_why(tmp_path):
    got = data(
        tmp_path,
        """[
      D.problemsOf({symbol: '', kind: 'stock', side: 'buy', usd: ''}),
      D.problemsOf({symbol: 'NV DA', kind: 'stock', side: 'buy', usd: '100'}),
      D.problemsOf({symbol: 'NVDA', kind: 'stock', side: 'close'}, [{symbol: 'BTC'}]),
      D.problemsOf({symbol: 'BTC', kind: 'coin', side: 'close'}, [{symbol: 'BTC'}]),
      D.problemsOf({symbol: 'NVDA', kind: 'stock', side: 'buy', usd: '2,000,000'})]""",
    )
    assert [sorted(x) for x in got] == [["symbol", "usd"], ["symbol"], ["symbol"], [], ["usd"]]


def test_the_sentence_covers_whatever_is_there(tmp_path):
    ours = json.dumps({"ret": -0.0069, "today": 0.001, "start": "2026-12-22"})
    alpaca = json.dumps({"ret": 0.0079, "today": 0.004, "start": "2026-12-22"})
    live = json.dumps({"ret": None, "today": 0.0039, "start": None})
    cases = f"[[{ours}, {alpaca}], [{ours}, null], [null, {live}], [null, null]]"
    assert data(tmp_path, f"{cases}.map(([a, b]) => D.leadOf(a, b))") == [
        "Since 22 Dec, our account is down 0.69% and Alpaca up 0.79%.",
        "Our account is down 0.69% since the start.",
        "The Alpaca account is up 0.39% today.",
        "",
    ]


def test_the_line_ends_at_the_figure_beside_it(tmp_path):
    book = {
        "initial": 100, "ret": 0.05, "bench_ret": 0.02, "asof": "2026-12-28T15:31:00Z",
        "daily": [["2026-12-22", 100], ["2026-12-27", 103]],
        "bench": [["2026-12-22", 100], ["2026-12-27", 101]],
    }
    got = data(tmp_path, f"D.sinceStart({json.dumps(book)})")
    assert got["dates"] == ["2026-12-22", "2026-12-27", "2026-12-28"]
    assert got["value"][-1] == 0.05 and got["bench"][-1] == 0.02
    # without a last daily close nothing is measured against zero
    empty = data(tmp_path, "D.duringToday({before: null, course: []})")
    assert empty == {"times": [], "value": []}


def test_a_symbol_nobody_knows_brings_up_what_was_meant(tmp_path):
    names = {s: {"kind": k, "name": n} for s, k, n in (
        ("NVDA", "stock", "Nvidia"), ("MSFT", "stock", "Microsoft"), ("SPY", "etf", "S&P 500"),
        ("BTC", "crypto", "Bitcoin"))}
    got = data(tmp_path, f"""(globalThis.fetch = async () => ({{ ok: true, status: 200,
        json: async () => ({{ names: {json.dumps(names)} }}) }}), await D.loadKinds(),
      [["NVDIA"], ["nvdia"], ["Microsoft"], ["NDVA"], ["NVDA"], ["XY"], ["QQQQQ"], ["Bitcoin"],
       ["Bitcoin", "coin"]]
        .map((a) => D.guesses(...a).map((g) => g.symbol)))""")
    assert got == [["NVDA"], ["NVDA"], ["MSFT"], ["NVDA"], [], [], [], [], ["BTC"]]


def test_a_trade_on_its_way_shows_until_a_build_has_dealt_with_it(tmp_path):
    text = ("id,time,symbol,kind,side,usd\n90,2026-12-28T18:48:29Z,NVDIA,stock,buy,2500\n"
            "95,2026-12-28T19:40:49Z,TPR,stock,buy,1000\n96,2026-12-28T19:50:00Z,BRK-B,stock,buy,500")
    at = "Date.parse('2026-12-28T19:49:40Z')"
    got = data(tmp_path, f"""await import("./desk-account-sent.js").then((S) => {{
      const list = S.parseOrders({json.dumps(text)}), now = {at} + 60e3;
      const sent = (symbol, usd, at) => ({{ symbol, kind: "stock", side: "buy", usd, at }});
      const see = (book, mine = []) =>
        S.onTheWay(book, list, mine, now).map((t) => [t.symbol, t.stage]);
      return [list.length, S.parseOrders("<html>").length,
        see({{ orders_done: ["90"], waiting: [{{ id: "95" }}] }}),
        see({{ orders_done: ["90", "95", "96"] }}, [sent("BRK.B", "500", {at})]),
        see({{ orders_done: ["90", "95", "96"] }},
          [sent("KO", "100", {at}), sent("PG", "100", {at} - 3e6)]),
        see({{ orders_done: ["90", "95", "96"] }}, [sent("TPR", "1000", {at})]),
        see({{}})];
    }})""")
    assert got == [3, 0, [["BRK-B", "taken"]], [], [["KO", "sent"]], [["TPR", "sent"]], []]


def extra(tmp_path, expr):
    return node(tmp_path, "globalThis.localStorage = { getItem: () => null, setItem() {} };\n"
                          "import * as X from './desk-extra.js';\n"
                          f"console.log(JSON.stringify({expr}));")


def test_the_extra_depot_says_what_is_missing_late_or_provisional(tmp_path):
    book = {
        "schema": 1, "status": "running", "start": "2026-03-01", "through": "2026-03-03",
        "asof": "2026-03-04T00:00:00Z", "equity": 10100, "initial": 10000, "ret": 0.01,
        "last_day": 0.002, "long": 5000, "short_": -4900, "corrections": [["2026-02", -1.25]],
        "daily": [["2026-02-28", 10000], ["2026-03-01", 10050], ["2026-03-02", 10080],
                  ["2026-03-03", 10100]],
        "positions": [{"symbol": "AAA", "side": "long", "weight": 0.5, "value": 5000,
                       "change": 0.1}],
    }
    d = json.dumps(book)
    at = "Date.parse('{}')".format
    got = extra(tmp_path, f"""[X.stateOf(null), X.stateOf({{status: 'waiting', start: null}}),
      X.stateOf({{status: 'waiting', start: '2026-03-01'}}),
      X.stateOf({d}, {at('2026-03-05T12:00Z')}),
      X.stateOf({d}, {at('2026-03-06T12:00Z')}), X.fundingText({d}), X.courseOf({d}).value.at(-1),
      X.extraRoute(['paper', 'extra']), X.extraRoute(['paper', 'extra', 'nothing']),
      X.extraSection({d}), X.extraSection(null)]""")
    assert got[0] == "The extra depot has no figures in this build."
    assert got[1] == "It has not begun yet." and got[2].startswith("It begins on 1 Mar")
    assert got[3] == "" and got[4].startswith("New figures are late.")
    assert "provisional" in got[5] and "−$1.25 for February 2026" in got[5]
    assert got[6] == pytest.approx(0.01) and got[7] == {"tab": "overview"} and got[8] is None
    assert "$10,100" in got[9] and "not proven" in got[9] and "one day behind" in got[9]
    assert "no figures" in got[10]


def test_the_bar_counts_positions_above_and_below_their_entry(tmp_path):
    book = {"positions": [{"pnl": 0.02, "pnl_usd": 20}, {"pnl": 0.00006, "pnl_usd": 0.1},
                          {"pnl": -0.01, "pnl_usd": -5}, {"pnl": 0, "pnl_usd": 0}, {"pnl": None}]}
    got = data(tmp_path, f"""[D.winLoss({json.dumps(book)}), D.winLoss({{ positions: [] }}),
      D.wholePercents([1, 1, 1]), D.wholePercents([27, 23, 0]), D.wholePercents([0, 0, 0])]""")
    assert got[0] == {"up": 2, "down": 1, "flat": 1, "n": 4, "upUsd": 20.1, "downUsd": -5}
    assert got[1] is None
    both = data(tmp_path, f"D.winLoss({json.dumps({'books': [book, book]})})")
    assert (both["n"], both["up"], both["downUsd"]) == (8, 4, -10)
    assert got[2] == [34, 33, 33] and got[3] == [54, 46, 0] and got[4] == [0, 0, 0]
