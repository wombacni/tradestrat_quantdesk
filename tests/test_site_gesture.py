"""The arithmetic under every finger on the site (site/assets/gesture.js), run in Node, and that
every tab bar marked for the swipe is wired. The movements themselves need a browser."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[1] / "site" / "assets"
NODE = shutil.which("node")
needs_node = pytest.mark.skipif(NODE is None, reason="needs Node")


def js(tmp_path, expression):
    shutil.copy(ASSETS / "gesture.js", tmp_path / "gesture.js")
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(
        'import * as g from "./gesture.js";\n'
        f"console.log(JSON.stringify((() => {{ {expression} }})()));\n"
    )
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    return json.loads(out.stdout)


@needs_node
def test_direction_is_fixed_early_and_never_for_a_slant(tmp_path):
    got = js(
        tmp_path,
        "return [[3, 2], [12, 3], [-12, 3], [3, 12], [10, 10]].map((p) => g.direction(...p));",
    )
    assert got == ["?", "x", "x", "y", ""]


@needs_node
def test_spring_starts_at_the_fingers_place_and_speed_and_never_swings_past(tmp_path):
    got = js(
        tmp_path,
        """return [0, -0.8, 0.5, -9].map((v) => {
          const s = g.spring(300, 0, v);
          const xs = Array.from({ length: 101 }, (_, k) => s.at(s.ms * k / 100).x);
          const first = s.at(0), end = s.at(s.ms).x;
          return { x0: first.x, v0: first.v, end, min: Math.min(...xs), ms: s.ms };
        });""",
    )
    for s in got:
        assert s["x0"] == 300
        assert abs(s["end"]) <= 0.5
        assert s["min"] >= -1e-6  # critically damped: it comes to rest, it does not swing past
        assert 80 <= s["ms"] <= 1200
    assert got[1]["v0"] == pytest.approx(-0.8)
    assert got[2]["v0"] == pytest.approx(0.5)  # a finger still moving away goes on a little first
    assert got[3]["v0"] > -9  # faster than the spring can take without swinging past
    assert got[1]["ms"] <= got[0]["ms"]


@needs_node
def test_where_it_would_rest_decides_not_only_the_way(tmp_path):
    got = js(
        tmp_path,
        """const w = 390;
        return [[-100, 0], [-60, 0], [-40, -0.6], [-150, 0.6], [100, 0], [0, 0]]
          .map(([x, v]) => g.turn(x, v, w));""",
    )
    # far enough, too short, a flick, flicked back, the other side, nothing
    assert got == [1, 0, 1, 0, -1, 0]


@needs_node
def test_a_pull_closes_when_far_or_fast_and_not_when_taken_back(tmp_path):
    got = js(
        tmp_path,
        "const pulls = [[200, 0], [60, 0], [60, 0.6], [200, -0.6], [0, 1]];"
        "return pulls.map(([d, v]) => g.shuts(d, v, 800));",
    )
    assert got == [True, False, True, False, False]


@needs_node
def test_an_end_gives_way_less_and_less(tmp_path):
    got = js(tmp_path, "return [10, 50, 200, 2000, -50].map((d) => g.rubber(d, 390));")
    assert 0 < got[0] < 10 and got[1] < 50 * 0.55 and got[2] < 200 * 0.5 and got[3] < 390
    assert got[4] == pytest.approx(-got[1])


@needs_node
def test_speed_is_that_of_the_last_moments_and_zero_after_a_rest(tmp_path):
    got = js(
        tmp_path,
        """const t = g.tracker();
        for (let k = 0; k <= 20; k++) t.add(k * 10, k < 12 ? 0 : (k - 12) * 10);
        return [t.speed(200), t.speed(400)];""",
    )
    assert got == [pytest.approx(1), 0]


def test_every_swiped_bar_is_wired():
    """A bar marked for the swipe is of use only where the view calls swipeTabs()."""
    marked = {
        p.name
        for p in ASSETS.glob("*.js")
        if p.name != "swipe-tabs.js" and re.search(r"data-swipe-tabs", p.read_text())
    }
    assert {"strategy-view.js", "strategy-live.js", "log-view.js", "market-list.js"} <= marked
    # the switch of the radar pages is one helper; its views do the wiring
    marked = (marked - {"radar-data.js"}) | {"sector-view.js", "sectors-view.js"}
    for name in marked:
        assert "swipeTabs(" in (ASSETS / name).read_text(), name


@needs_node
def test_a_flight_that_takes_over_goes_on_where_the_old_one_is(tmp_path):
    """However late the first picture comes: the new flight is timed from the moment it was asked."""
    got = js(
        tmp_path,
        """const el = { animate: () => ({ startTime: null, cancel() {} }) }, pose = (x) => ({ x });
        const parts = [{ el, pose }];
        const a = g.fly(parts, g.spring(200, 0, -0.5), null, 1000), s = a.now(1060);
        const b = g.fly(parts, g.spring(s.x, 0, s.v), null, 1060);
        const out = [a.now(1000).x, ...[1060, 1090, 1150].map((t) => a.now(t).x - b.now(t).x)];
        a.stop(); b.stop();
        return out;""",
    )
    assert got[0] == 200
    assert all(abs(d) < 0.01 for d in got[1:])


def test_the_mark_of_the_navigation_carries_the_same_names_in_the_same_order():
    page = (ASSETS.parent / "index.html").read_text(encoding="utf-8")
    nav = re.search(r'<nav class="nav".*?</nav>', page, re.S)[0]
    names = re.findall(r'data-board="\w+">(\w+)</a>', nav)
    assert len(names) == 4 and re.findall(r"<span>(\w+)</span>", nav) == names
    swipe = (ASSETS / "swipe.js").read_text(encoding="utf-8")
    settled = swipe[swipe.index("  settled() {"):]
    # Safari: the place is taken over before transitions return, or the mark jumps back
    assert settled.index("getBoundingClientRect") < settled.index('classList.remove("sliding")')
