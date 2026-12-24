"""The ticker names of the site: the lookup (quantdesk/names.py) and the text of the popover
(site/assets/tickers.js, run in Node)."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from quantdesk import names, radar, universes

ROOT = Path(__file__).resolve().parents[1]
NODE = shutil.which("node")


def _instruments() -> dict:
    return yaml.safe_load((ROOT / "config" / "instruments.yaml").read_text())


def test_instruments_are_complete_entries():
    for sym, e in _instruments().items():
        assert isinstance(sym, str) and e["name"], sym
        assert set(e) <= {"name", "kind", "about"}, sym          # an unquoted comma adds keys
        assert e["kind"] in names.KINDS and e["kind"] != "stock", sym


def test_every_non_stock_symbol_of_the_configs_has_a_name_by_hand():
    known = _instruments()
    books = yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"].values()
    market = yaml.safe_load((ROOT / "config" / "market.yaml").read_text())
    funds = set(universes.SECTOR_ETFS + universes.INDUSTRY_ETFS + universes.MULTI_ASSET)
    for book in books:
        universe = book.get("universe")
        if isinstance(universe, dict):
            universe = universe.get("symbols")
        funds.update(universe or [])
    for part in ("groups", "world"):
        funds.update(t for group in market[part].values() for t in group)
    assert sorted(funds - set(known)) == []
    odd = {s for s in names.config_symbols() | names.history_symbols()
           if not s.replace("-", "").replace(".", "").isalpha()}
    assert sorted(odd - set(known)) == []


def test_every_config_and_paper_symbol_has_a_name_or_is_a_stock_with_a_name_source(tmp_path):
    """Stocks get their names in the CI build (radar members, symbol directory): with those
    sources holding them, no symbol of the configs or the paper history is left without one."""
    paper = names.history_symbols(ROOT)
    wanted = names.config_symbols() | paper
    given = yaml.safe_load((ROOT / "config" / "names.yaml").read_text())
    by_hand = set(_instruments()) | set(given)
    directory = tmp_path / "directory.json"
    directory.write_text(json.dumps({s: [f"{s} Corp", "stock"] for s in wanted - by_hand}))
    got = names.build_names(tmp_path, directory=directory)["names"]
    assert sorted(s for s in wanted if not got[s].get("name")) == []
    assert all(got[s]["kind"] == "stock" for s in wanted - by_hand)


def test_shape_sources_and_a_symbol_without_a_name(tmp_path):
    (tmp_path / "radar").mkdir()
    members = {"t": ["VEEV", "AAPL"], "n": ["Veeva Systems", "Apple Inc"]}
    (tmp_path / "radar" / "index.json").write_text(
        json.dumps({"synthetic": False, "stocks": members}))
    directory = tmp_path / "directory.json"
    directory.write_text(json.dumps({"ZZZZ": ["Zed", "stock"], "VEEV": ["Other", "stock"],
                                     "QYLD": ["Covered calls", "etf"]}))
    got = names.build_names(tmp_path, directory=directory)
    assert got["schema"] == 1
    n = got["names"]
    assert n["VEEV"] == {"kind": "stock", "name": "Veeva Systems", "page": "#/markets/stock/VEEV"}
    assert n["AAPL"]["name"] == "Apple"                      # config/names.yaml wins
    assert n["AGG"] == {"name": "iShares Core US Aggregate Bond ETF", "kind": "etf",
                        "about": "US aggregate bonds"}
    assert n["SPY"]["page"] == "#/markets/SPY" and n["^VIX"]["kind"] == "index"
    assert n["MRNA"]["name"] == "Moderna"                    # config/member_names.yaml
    assert n["AA"] == {"kind": "stock"}                    # delisted: no source
    assert all(e["kind"] in names.KINDS for e in n.values())
    for e in n.values():
        assert set(e) <= {"name", "kind", "about", "page", "listed"}


def test_synthetic_radar_names_are_not_used(tmp_path):
    (tmp_path / "radar").mkdir()
    (tmp_path / "radar" / "index.json").write_text(json.dumps(
        {"synthetic": True, "stocks": {"t": ["VEEV"], "n": ["Made up"]}}))
    n = names.build_names(tmp_path, directory=tmp_path / "none.json")["names"]
    assert n["VEEV"]["name"] == "Veeva Systems"              # from the committed file


def test_the_radar_keeps_the_symbol_directory(tmp_path):
    fixtures = ROOT / "tests" / "fixtures"
    texts = {"nasdaq": (fixtures / "nasdaqlisted_sample.txt").read_text(),
             "other": (fixtures / "otherlisted_sample.txt").read_text()}
    radar.save_directory(texts, tmp_path / "directory.json")
    radar.save_directory({}, tmp_path / "directory.json")    # a failed download keeps the file
    got = json.loads((tmp_path / "directory.json").read_text())
    assert got and all(len(v) == 2 and v[1] in ("stock", "etf") for v in got.values())


def test_every_paper_symbol_and_index_member_has_a_real_name(tmp_path):
    """From the committed files alone, as a build without radar or symbol directory would have it.
    A new index member that is missing: ``python scripts/member_names.py <universe.csv>``."""
    got = names.build_names(tmp_path, directory=tmp_path / "none.json")["names"]
    gen = ROOT / "history" / "paper" / "gen2"
    state = json.loads((gen / "state.json").read_text())
    held = names.paper_symbols(ROOT)
    wanted = held | set(state["members"]) | set(state["members_sp500"])
    assert {"MRNA", "VEEV", "AGG"} <= held
    assert sorted(s for s in wanted if not got.get(s, {}).get("name")) == []


@pytest.mark.skipif(NODE is None, reason="needs Node")
def test_ticker_markup_and_popover_text(tmp_path):
    for f in (ROOT / "site" / "assets").glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(
        'import { tickerHtml, namedHtml, pairHtml, popoverOf } from "./tickers.js";\n'
        'console.log(JSON.stringify([tickerHtml("A<B"), namedHtml("VEEV"), pairHtml("KO/PEP"),\n'
        '  popoverOf("ZZ", undefined), popoverOf("^VIX", { name: "VIX", kind: "index",\n'
        '  about: "Swings", page: "#/markets/^VIX" })]));\n')
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    bad, named, pair, unknown, vix = json.loads(out.stdout)
    assert 'data-symbol="A&lt;B"' in bad and 'role="button"' in bad and 'tabindex="0"' in bad
    assert "tk-nm" not in named                              # no name loaded: the ticker alone
    assert pair.count("data-symbol") == 2
    assert unknown["title"] == "ZZ" and "No name on file" in unknown["html"]
    assert "Index" in vix["html"] and "Swings" in vix["html"]
    assert 'href="#/markets/%5EVIX"' in vix["html"]
