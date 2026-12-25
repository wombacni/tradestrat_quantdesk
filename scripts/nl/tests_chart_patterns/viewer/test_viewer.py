"""The viewer on a made-up example written by the run's own record code (no networks, no real
prices): self-contained, parses, holds every record, keeps the later days apart.

    pytest scripts/nl/tests_chart_patterns/viewer/test_viewer.py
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
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT, HERE):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import build  # noqa: E402
from tests_chart_patterns import explain, fake, study  # noqa: E402
from tests_x_rs_short_map import data as sister  # noqa: E402

CHROME = Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


@pytest.fixture(scope="module")
def example(tmp_path_factory):
    """Three records: bars, levels, patterns and later days from ``explain``; what the networks
    would add is filled with made-up numbers in the format of EXPLAIN.md."""
    g = fake.make(5, stocks=30, pattern=0.02)
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"], learn=False)
    t, i = np.nonzero(s.events["base"])
    rows = [(int(a), int(b)) for a, b in zip(t, i, strict=True)
            if 300 < a < len(s.panel.days) - 30][:3]
    folder = tmp_path_factory.mktemp("explain")
    ids = [explain.key(s, a, b) for a, b in rows]
    index = []
    for n, (a, b) in enumerate(rows):
        one = explain.record(s, None, a, b, ["sample", "signal base"])
        three = {"return_5": 0.2 + 0.3 * n, "return_10": 0.5, "return_21": None}
        one["forecasts"] = {"daily": three}
        one["importance"] = {"daily": {"daily": [0.5, -1.0] * 30},
                             "engine": {"daily": [0.1] * 60, "half_hours": [[0.2] * 13] * 10}}
        one["engine"] = {"exit": {"up": 0.4, "down": 0.3, "none": 0.3},
                         "moves": {"move_5": 0.1, "move_10": -0.2},
                         "returns": {"return_5": 0.0, "return_10": 0.0, "return_21": 0.0},
                         "formation": {"base": {"10": 0.2, "21": 0.3},
                                       "head_shoulders": {"10": 0.1, "21": 0.2}}}
        one["build_up"] = {"dates": one["daily"]["dates"][-21:], "exit_up": [None, *[0.4] * 20],
                           "formation": {"base": [None, *[0.1] * 20]}}
        one["neighbours"] = [ids[(n + 1) % 3], "20180105_SYN0001", "20211230_SYN9999</script>"]
        (folder / "records").mkdir(exist_ok=True)
        (folder / "later").mkdir(exist_ok=True)
        (folder / "records" / f"{one['id']}.json").write_text(json.dumps(one))
        after = explain.later(s, None, a, b)
        (folder / "later" / f"{one['id']}.json").write_text(json.dumps(after))
        index.append({k: one[k] for k in ("id", "day", "stock", "why")})
    (folder / "index.json").write_text(json.dumps(index))
    a, b = rows[0]
    (folder / "thumbs.json").write_text(json.dumps(
        {i: explain.thumb(s, a - 50, b) for i in ("20180105_SYN0001", ids[1])}))
    shape = {"close": [0.0] * 60, "range": [1.0] * 60, "volume": [1.0] * 60}
    cluster = {"cluster": 0, "n": 100, "share": 1.0, "in_range": 0.3, "patterns": {"base": 0.02},
               "exits": {"up": 0.4, "down": 0.4, "none": 0.2}, **shape,
               **{f"e1_{h}": {"mean": float("nan"), "low": -0.01, "high": 0.01, "weeks": 100}
                  for h in (5, 10, 21)}}
    (folder / "clusters.json").write_text(json.dumps({"note": "x", "clusters": [cluster]}))
    built = build.build(folder, tmp_path_factory.mktemp("page") / "viewer.html")
    return folder, built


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
    folder, built = example
    text = built["out"].read_text()
    page = Page()
    page.feed(text)
    assert not page.links
    outside = r"@import|url\((?!data:)|fetch\(|XMLHttpRequest|WebSocket|sendBeacon"
    assert not re.search(outside, text)
    # the only addresses are XML namespace names, and there are none here
    assert not re.search(r"https?://", text)
    assert "default-src 'none'" in text
    kinds = [k for k, _ in page.blocks]
    assert built["records"] == kinds.count("record") == kinds.count("later") == 3
    assert kinds.count("thumb") == 2
    loaded = {key: json.loads(v) for key, v in page.blocks.items()}
    index = loaded["index", "index"]
    assert len(index["records"]) == 3 and index["meta"]["made_up"]
    assert loaded["clusters", "clusters"]["clusters"][0]["e1_5"]["mean"] is None


def test_later_days_are_apart(example):
    _, built = example
    page = Page()
    page.feed(built["out"].read_text())
    for (kind, element), value in page.blocks.items():
        if kind != "record":
            continue
        one, after = json.loads(value), json.loads(page.blocks["later", "l-" + element[2:]])
        assert not {"completed", "outcome", "exit"} & set(one)
        assert max(one["daily"]["dates"]) == one["day"] < min(after["dates"])
    script = (HERE / "page.js").read_text()
    assert script.count('load("l-"') == 1 and 'function reveal() {' in script


def test_every_pattern_has_a_name_a_group_and_prices_for_its_anchors(example):
    """The page's lists against the config and the anchors the detectors return."""
    from tests_chart_patterns import library
    from tests_chart_patterns.settings import CONFIG

    text = (HERE / "page.js").read_text()
    names = text[text.index("const RULES"):text.index("const GROUPS")]
    groups = text[text.index("const GROUPS"):text.index("const COLORS")]
    for g, own in CONFIG["groups"].items():
        block = groups[groups.index("bullish reversal" if g == "reversal" else f"{g}:"):]
        listed = set(re.findall(r'"(\w+)"', block[block.index("["):block.index("]")]))
        assert listed == set(own), g
    for k in (*explain.SHAPES_AND_LEVELS, "in_range"):
        assert re.search(rf"\b{k}: ", names), k
    prices = text[text.index("const anchorPrice"):text.index("const strokes")]
    words = {"left shoulder low", "neck", "head low", "second neck", "right shoulder low",
             "upper start", "upper end", "lower start", "lower end"}
    words |= {" ".join(library.SWAP.get(v, v) for v in w.split()) for w in words}
    for w in words | {"pole start", "flag high", "neck low", "third low", "third high", "gap day"}:
        assert f'"{w}": ' in prices, w


def test_no_real_page_inside_the_repository(example, monkeypatch):
    folder, _ = example
    monkeypatch.setattr(build, "in_temporary", lambda path: False)
    monkeypatch.setenv("QUANTDESK_STORE", str(folder / "store"))
    with pytest.raises(SystemExit, match="licensed"):
        build.build(folder, HERE / "viewer.html")
    assert not (HERE / "viewer.html").exists()


@pytest.mark.skipif(not CHROME.exists(), reason="no local Chrome for a headless check")
def test_renders_in_a_browser(example, tmp_path):
    folder, built = example
    first = json.loads((folder / "index.json").read_text())[0]["id"]

    def dom(anchor):
        run = subprocess.run(
            [str(CHROME), "--headless", "--disable-gpu", "--no-first-run", "--window-size=1400,900",
             "--disable-background-networking", f"--user-data-dir={tmp_path / 'profile'}",
             "--virtual-time-budget=3000", "--dump-dom", f"{built['out'].as_uri()}#{anchor}"],
            capture_output=True, text=True, timeout=90)
        # what the script drew, without the script itself
        return re.sub(r"<script.*?</script>", "", run.stdout, flags=re.S)

    shown = dom(first)
    assert "the engine sees up to here" in shown and "Similar charts" in shown
    assert "What happened after day t" not in shown and "after day t: unknown" not in shown
    revealed = dom(f"{first}/later")
    assert "No record for" not in shown and shown.count("daily bars of the neighbour") == 2
    assert "head and shoulders" in shown and "bearish" in shown
    assert "after-volume" in revealed and "after-volume" not in shown
    assert "What happened after day t" in revealed and "after day t: unknown" in revealed
    assert "Cluster 1" in dom("apart")
