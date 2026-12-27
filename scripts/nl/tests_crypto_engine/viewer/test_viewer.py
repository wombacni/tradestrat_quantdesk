"""The page on a made-up example written by the run's own record code (made-up coins, no networks):
self-contained, holds every record, keeps the later bars apart.

    pytest scripts/nl/tests_crypto_engine/viewer/test_viewer.py
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("torch")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_chart_patterns import targets as tg  # noqa: E402
from tests_crypto_engine import charts, explain, fake, settings, shapes, study  # noqa: E402
from tests_crypto_engine.viewer import build  # noqa: E402

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


def told(up: float) -> dict:
    return {"exit": {"up": up, "down": 0.3, "none": round(0.7 - up, 3)},
            "moves": {k: 0.1 for k in tg.MOVES}, "returns": {k: 0.0 for k in tg.RETURNS},
            "formation": {k: {"10": 0.1, "21": 0.2} for k in explain.FORMING}}


@pytest.fixture(scope="module")
def example(tmp_path_factory):
    """Two records a bar size from ``explain``; what the networks would add is filled in by hand in
    the format of EXPLAIN.md."""
    w = fake.world(5, 25, "2021-01-01", "2022-04-30", um=True)
    m, um = charts.market(w), charts.market(w, "um", start="2021-01-01")
    folder, index, thumbs = tmp_path_factory.mktemp("explain"), [], {}
    explain.begin(folder)
    for size, k in (("h4", 8), ("d1", 24)):
        s = study.prepare(m, settings.spec(size, 30), learn=False)
        s.chart = charts.chart(m, s.spec)                   # with the fine bars, without networks
        t, i = np.nonzero(s.use & (s.range.length > 0))
        ok = (t > 150) & (t < len(s.days) - 25)
        t, i = t[ok][[0, -1]], i[ok][[0, -1]]
        for n, (a, b) in enumerate(zip(t.tolist(), i.tolist(), strict=True)):
            one = explain.record(s, a, b, ["sample", "engine top"], um)
            one["engine"], one["without_balance"] = told(0.4 + 0.1 * n), told(0.25)
            row = [0.5, -1.0] * 30
            one["importance"] = {"engine": {"daily": row, "daily_balance": row[::-1],
                                            "half_hours": [[0.2] * k] * 10,
                                            "half_hours_balance": [[-0.3] * k] * 10}}
            one["build_up"] = {"dates": one["daily"]["dates"][-21:], "exit_up": [None, *[.4] * 20],
                               "formation": {q: [None, *[0.1] * 20] for q in explain.FORMING}}
            near = [f"{size}_2021080100_SYN001", f"{size}_2022040100_SYN999</script>"]
            one["neighbours"] = near
            thumbs[near[0]] = explain.thumb(s, a - 20, b)
            (folder / "records" / f"{one['id']}.json").write_text(json.dumps(one))
            (folder / "later" / f"{one['id']}.json").write_text(json.dumps(explain.later(s, a, b)))
            index.append({q: one[q] for q in ("id", "day", "size", "stock", "why")})
    (folder / "index.json").write_text(json.dumps(index))
    (folder / "thumbs.json").write_text(json.dumps(thumbs))
    shape = {q: [0.1] * 60 for q in ("close", "range", "volume", "balance", "running_balance")}
    (folder / "clusters.json").write_text(json.dumps({"clusters": [
        {"cluster": 0, "size": q, "n": 1000, "share": 1.0, "in_range": 0.3,
         "groups": {"range": 0.2}, **shape} for q in ("h4", "d1")]}))
    return folder, build.build(folder, tmp_path_factory.mktemp("page") / "viewer.html")


class Page(HTMLParser):
    def __init__(self):
        super().__init__()
        self.blocks, self.open, self.links = {}, None, []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.links += [v for k, v in attrs if k in ("src", "href", "action") and v]
        if tag == "script" and a.get("type") == "application/json":
            self.open = (a["class"], a["id"])
            self.blocks[self.open] = ""

    def handle_data(self, data):
        if self.open:
            self.blocks[self.open] += data

    def handle_endtag(self, tag):
        if tag == "script":
            self.open = None


def test_self_contained_and_complete(example):
    _, built = example
    text, page = built["out"].read_text(), Page()
    page.feed(text)
    assert not page.links
    outside = r"@import|url\((?!data:)|fetch\(|XMLHttpRequest|WebSocket|sendBeacon"
    assert not re.search(outside, text) and not re.search(r"https?://", text)
    assert "default-src 'none'" in text
    kinds = [k for k, _ in page.blocks]
    assert built["records"] == kinds.count("record") == kinds.count("later") == 4
    index = json.loads(page.blocks["index", "index"])
    assert index["meta"]["made_up"] and {r["size"] for r in index["records"]} == {"h4", "d1"}


def test_later_bars_are_apart(example):
    _, built = example
    page = Page()
    page.feed(built["out"].read_text())
    for (kind, element), value in page.blocks.items():
        if kind == "record":
            one, after = json.loads(value), json.loads(page.blocks["later", "l-" + element[2:]])
            assert not {"completed", "outcome", "exit"} & set(one)
            assert max(one["daily"]["dates"]) == one["day"] < min(after["dates"])
    script = (HERE / "page.js").read_text()
    assert script.count('load("l-"') == 1 and "function reveal() {" in script


def test_names_and_groups_of_the_page():
    text = (HERE / "page.js").read_text()
    names = text[text.index("const RULES"):text.index("const GROUPS")]
    groups = text[text.index("const GROUPS"):text.index("const COLORS")]
    for g, own in settings.groups().items():
        block = groups[groups.index("bullish reversal" if g == "reversal" else f"{g}:"):]
        listed = set(re.findall(r'"(\w+)"', block[block.index("["):block.index("]")]))
        assert listed == set(own), g
    for k in (*shapes.SHAPES, *study.LEVELS, "in_range"):
        assert re.search(rf"\b{k}: ", names), k
    for k in settings.CONFIG["dropped"]:
        assert k not in text


def test_a_page_with_a_locked_day_is_not_built(example, tmp_path):
    folder, _ = example
    index = json.loads((folder / "index.json").read_text())
    first = json.loads((folder / "records" / f"{index[0]['id']}.json").read_text())
    (tmp_path / "records").mkdir()
    first["day"] = "2025-01-01 04:00"
    (tmp_path / "records" / f"{first['id']}.json").write_text(json.dumps(first))
    (tmp_path / "index.json").write_text(json.dumps(index[:1]))
    with pytest.raises(SystemExit, match="after the development period"):
        build.build(tmp_path)


def test_later_bars_of_a_locked_day_are_not_built(example, tmp_path):
    folder, _ = example
    index = json.loads((folder / "index.json").read_text())[:1]
    for sub in ("records", "later"):
        (tmp_path / sub).mkdir()
        one = json.loads((folder / sub / f"{index[0]['id']}.json").read_text())
        if sub == "later":
            one["dates"][-1] = "2025-01-01 04:00"
        (tmp_path / sub / f"{index[0]['id']}.json").write_text(json.dumps(one))
    (tmp_path / "index.json").write_text(json.dumps(index))
    with pytest.raises(SystemExit, match="past the development period"):
        build.build(tmp_path)


def test_no_real_page_inside_the_repository(example, monkeypatch):
    folder, _ = example
    monkeypatch.setattr(build, "in_temporary", lambda path: False)
    monkeypatch.setenv("QUANTDESK_STORE", str(folder / "store"))
    with pytest.raises(SystemExit, match="repository"):
        build.build(folder, HERE / "viewer.html")
    assert not (HERE / "viewer.html").exists()


@pytest.mark.skipif(not CHROME.exists(), reason="no local Chrome for a headless check")
def test_renders_in_a_browser(example, tmp_path):
    folder, built = example
    ids = [r["id"] for r in json.loads((folder / "index.json").read_text())]

    def dom(anchor):
        run = subprocess.run(
            [str(CHROME), "--headless", "--disable-gpu", "--no-first-run", "--window-size=1400,900",
             "--disable-background-networking", f"--user-data-dir={tmp_path / 'profile'}",
             "--virtual-time-budget=3000", "--dump-dom", f"{built['out'].as_uri()}#{anchor}"],
            capture_output=True, text=True, timeout=90)
        return re.sub(r"<script.*?</script>", "", run.stdout, flags=re.S)

    shown = dom(ids[0])
    assert "the engine sees up to here" in shown and "Made-up example data" in shown
    assert 'class="balance"' in shown and 'class="running"' in shown and "30-minute" in shown
    assert 'class="bought"' in shown and 'class="sold"' in shown and 'class="perpetual"' in shown
    assert "Without signed volume" in shown and "the balance strip" in shown
    assert "What happened after bar t" not in shown and "after-balance" not in shown
    revealed = dom(f"{ids[0]}/later")
    assert "What happened after bar t" in revealed and "after-balance" in revealed
    daily = dom(ids[2])
    assert re.search(r'id="tab-d1" class="tab on"', daily) and "60-minute" in daily
    apart = dom("apart")
    assert apart.count("Cluster 1") == 2 and "No outcome was looked at" in apart
