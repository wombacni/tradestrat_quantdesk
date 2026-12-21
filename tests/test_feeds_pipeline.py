import json
import logging
import re
from pathlib import Path

import pandas as pd
import yaml

from quantdesk import pipeline
from quantdesk.feeds import run
from quantdesk.feeds.adapters.finnhub import Finnhub
from quantdesk.feeds.adapters.official import Official
from tests.test_feeds_planner import KEY, SRC, FakeTD, FakeYahoo, mk, ts

KEYSHAPED = re.compile(r"(?i)(apikey|api_key|token)\W{0,6}[0-9a-f]{32}|" + KEY)


def _sources_file(tmp_path) -> Path:
    raw = yaml.safe_load(open("config/data_sources.yaml"))
    raw["cache"]["dir"] = str(tmp_path / "c")
    p = tmp_path / "ds.yaml"
    p.write_text(yaml.safe_dump(raw))
    return p


def test_build_with_feeds_has_src_on_every_item_and_quality(tmp_path, monkeypatch, caplog):
    monkeypatch.setenv("TWELVEDATA_API_KEY", KEY)
    monkeypatch.setattr(pipeline, "load_intraday", lambda *a, **k: (_ for _ in ()).throw(
        RuntimeError("no network in tests")))
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    ad = run.Adapters(td=FakeTD(), yahoo=FakeYahoo(env={}), finnhub=Finnhub(env={}),
                      official=Official(env={}))
    with caplog.at_level(logging.INFO):
        run.refresh(SRC, cache, ad, ts("2026-12-21 15:37"), "intraday", ledger)
        out = tmp_path / "out"
        pipeline.build_market_data("config/market.yaml", str(out), "yahoo",
                                   sources_path=str(_sources_file(tmp_path)))
    m = json.loads((out / "market.json").read_text())
    assert all("src" in a for a in m["assets"]), [a["ticker"] for a in m["assets"]
                                                  if "src" not in a][:5]
    items = [i for c in m["world"] for i in c["items"] if not i.get("missing")]
    assert items and all("src" in i for i in items)
    assert any(i["key"] == "EURUSD=X" for i in items)
    dq = m["data_quality"]
    assert dq["primary"] == "twelvedata" and "yahoo" in dq["live"] and dq["checked"] > 10
    spy = next(a for a in m["assets"] if a["ticker"] == "SPY")
    assert spy["src"]["id"] == "twelvedata" and spy["last"] == 101.0
    assert (out / "data_quality.json").exists()
    # no key-shaped string in anything written or logged
    for f in [*out.rglob("*.json"), *(tmp_path / "c").rglob("*")]:
        if f.is_file() and f.suffix in (".json", ".csv"):
            assert not KEYSHAPED.search(f.read_text()), f
    assert not KEYSHAPED.search(caplog.text)


def test_synthetic_build_marks_data_quality(tmp_path):
    pipeline.build_market_data("config/market.yaml", str(tmp_path), "synthetic")
    dq = json.loads((tmp_path / "market.json").read_text())["data_quality"]
    assert dq["primary"] == "synthetic" and dq["live"] == ["synthetic"]


def test_close_rollup_and_quality_json(tmp_path):
    cache, ledger = mk(tmp_path, "2026-12-21 15:37")
    rows = [{"ts": "2026-12-21T15:37:00Z", "id": "SPY", "a": "twelvedata", "b": "yahoo",
             "kind": "level", "dev_bp": d, "tol_bp": 8, "ok": d <= 8, "flag": "ok"}
            for d in (1.0, 3.0, 12.0)]
    cache.append_deviations("2026-12-21", rows)
    csv = tmp_path / "dev.csv"
    assert run.close_rollup(cache, "2026-12-21", str(csv)) == 1
    assert run.close_rollup(cache, "2026-12-21", str(csv)) == 1      # idempotent per date
    df = pd.read_csv(csv)
    assert len(df) == 1 and df.iloc[0]["breaches"] == 1 and df.iloc[0]["max_bp"] == 12
    q = run.quality_json(cache, ts("2026-12-21 22:00"))
    assert q["pairs"][0]["n"] == 3 and abs(q["pairs"][0]["breach_rate"] - 1 / 3) < 1e-3


def test_site_never_references_a_data_api_or_key():
    # source ids are display labels; no API host, key name or credential parameter may appear
    bad = re.compile(r"(?i)api\.twelvedata|twelvedata\.com|finnhub\.io|apikey|api_key|token=|"
                     r"x-finnhub|TWELVEDATA_API_KEY")
    hits = []
    for f in Path("site").rglob("*"):
        if f.suffix in (".js", ".html", ".css", ".webmanifest") and f.is_file():
            for ln, line in enumerate(f.read_text().splitlines(), 1):
                if bad.search(line):
                    hits.append(f"{f}:{ln}")
    assert not hits, hits
