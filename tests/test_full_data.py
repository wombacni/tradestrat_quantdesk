"""What a private build adds (quantdesk/full_data.py), and that a public one has none of it."""

import json
import shutil
import subprocess

import numpy as np
import pandas as pd
import pytest

from quantdesk import full_data, paper, private_overlay, radar, tearsheet

DAYS = pd.bdate_range("2024-01-01", periods=6)


@pytest.fixture(autouse=True)
def public(monkeypatch):
    monkeypatch.delenv(private_overlay.READ_ENV, raising=False)


@pytest.fixture
def private(tmp_path, monkeypatch):
    (tmp_path / "overlay" / "records").mkdir(parents=True)
    monkeypatch.setenv(private_overlay.READ_ENV, str(tmp_path / "overlay"))


def read(out, index):
    rows = [r for p in index["pages"] for r in json.loads((out / p).read_text())]
    return pd.DataFrame(rows, columns=index["columns"])


def test_a_long_table_is_complete_and_every_page_is_small(tmp_path):
    n = 5000
    t = pd.DataFrame({"date": "2024-01-02", "symbol": [f"S{i}" for i in range(n)],
                      "ret": np.linspace(-0.1, 0.1, n)})
    t.loc[7, "ret"] = np.nan
    index = full_data.write_table(tmp_path, "x/table", t, limit=20_000)
    assert index["rows"] == n and len(index["pages"]) > 5
    assert all((tmp_path / p).stat().st_size <= 20_000 for p in index["pages"])
    got = read(tmp_path, index)
    assert list(got["symbol"]) == list(t["symbol"]) and pd.isna(got["ret"][7])
    # the page reads row k from page k // page_rows
    assert json.loads((tmp_path / index["pages"][1]).read_text())[0][1] == f"S{index['page_rows']}"
    assert full_data.write_table(tmp_path, "x/none", t.iloc[:0])["pages"] == []


def test_holdings_and_orders_follow_the_target_weights():
    w = pd.DataFrame({"A": [0, .5, .5, .5002, 0, -.2], "B": [0, .5, .5, .4998, 0, 0]}, index=DAYS)
    px = pd.DataFrame({"A": np.arange(10., 16), "B": 5.0}, index=DAYS)
    held = full_data.holdings(w)
    days = DAYS.strftime("%Y-%m-%d")
    assert [tuple(r) for r in held.to_numpy()][:2] == [(days[5], "A", -0.2), (days[4], None, 0.0)]
    assert set(held["date"]) == {days[1], days[4], days[5]}      # drift is not a new holding
    orders = full_data.orders(w, px, cost_bps=5)
    assert list(orders["side"]) == ["sell", "sell", "sell", "buy", "buy"]
    first = orders.iloc[0]
    assert (first["price"], first["weight"]) == (15.0, -0.2)
    assert first["cost"] == pytest.approx(0.2 * 5e-4)


def test_radar_prices_only_on_a_private_build(tmp_path, private, monkeypatch):
    radar.for_site(tmp_path / "priv", "synthetic")
    monkeypatch.delenv(private_overlay.READ_ENV)
    radar.for_site(tmp_path / "pub", "synthetic")
    a, b = tmp_path / "priv" / "radar", tmp_path / "pub" / "radar"
    index = json.loads((a / "index.json").read_text())
    plain = json.loads((b / "index.json").read_text())
    assert index.pop("prices")["n"] == len(plain["stocks"]["t"]) + len(plain["sectors"]) + 1
    assert index == plain and not (b / "prices").exists()
    for f in b.glob("*.json"):
        assert f.name == "index.json" or f.read_text() == (a / f.name).read_text()
    bars = json.loads((a / "prices" / f"{plain['stocks']['t'][0]}.json").read_text())
    n = len(bars["dates"])
    assert n > 250 and all(len(bars[k]) == n for k in "ohlcav")
    assert all(lo <= c <= h for lo, c, h in zip(bars["l"], bars["c"], bars["h"], strict=True))


def test_bars_are_quoted_prices(tmp_path):
    f = pd.DataFrame({"open": [9.0], "high": [11.0], "low": [8.0], "close": [10.0],
                      "volume": [7.0], "close_raw": [20.0]}, index=DAYS[:1])
    radar.save_bars(tmp_path / "bars.parquet", {"A": f, "B": None})
    got = full_data.bars_payload("A", radar.load_bars(tmp_path / "bars.parquet")["A"], "x")
    assert (got["o"], got["h"], got["l"], got["c"], got["a"], got["v"]) == (
        [18.0], [22.0], [16.0], [20.0], [10.0], [7])
    assert radar.load_bars(tmp_path / "none.parquet") == {}


def test_weekly_points_when_daily_ones_do_not_fit():
    r = pd.Series(0.001, pd.bdate_range("2020-01-01", periods=600))
    both = [tearsheet.curves(r, r, None, None, None, None, gross=r, daily=d) for d in (True, False)]
    cut = tearsheet.weekly_curves(both[0])
    assert cut["sampling"].startswith("weekly")
    assert {**cut, "sampling": ""} == {**both[1], "sampling": ""}


def test_display_flag_is_ignored_in_private(private, monkeypatch):
    assert private_overlay.displayable(False)
    monkeypatch.delenv(private_overlay.READ_ENV)
    assert not private_overlay.displayable(False) and private_overlay.displayable(True)


def test_paper_page_has_the_broker_records_only_in_private(tmp_path, private, monkeypatch):
    monkeypatch.setattr(paper, "build_paper", lambda cfg: {"books": [], "asof": None})
    monkeypatch.setattr(paper, "full_records", lambda cfg: {"fills": [1]})
    args = type("Args", (), {"out": str(tmp_path / "site")})()
    private_overlay.begin_site(args.out)
    monkeypatch.delenv(private_overlay.READ_ENV)      # that step of the workflow has no overlay
    paper.cmd_build({}, args)
    assert json.loads((tmp_path / "site" / "paper.json").read_text())["full"] == {"fills": [1]}
    private_overlay.begin_site(args.out)
    paper.cmd_build({}, args)
    assert "full" not in json.loads((tmp_path / "site" / "paper.json").read_text())


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
def test_texts_say_not_stored_instead_of_withheld(tmp_path):
    for f in (paper.Path(__file__).parents[1] / "site" / "assets").glob("*.js"):
        shutil.copy(f, tmp_path / f.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(
        'import { whyNoDaily, NO_CURVE } from "./lab-kit.js";\n'
        'import { costPaths } from "./strategy-robustness.js";\n'
        'const p = { gross: { cagr: .1 }, net: { cagr: .08 } };\n'
        'const t = { periods: { oos: { label: "Out" } }, info: {},'
        ' cost_paths: { periods: { oos: p }, missing: ["double"] } };\n'
        'console.log(JSON.stringify([whyNoDaily({}) === NO_CURVE,'
        ' whyNoDaily({ daily_missing: true }), costPaths(t, "S"), costPaths({}, "S")]));\n')
    out = subprocess.run(["node", "t.js"], cwd=tmp_path, capture_output=True, text=True,
                         timeout=30)
    assert out.returncode == 0, out.stderr
    same, missing, cost, none = json.loads(out.stdout)
    assert same and "not been stored" in missing and "licence" not in missing
    assert "at double cost was never computed" in cost and none == ""
