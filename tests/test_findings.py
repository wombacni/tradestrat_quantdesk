"""Every test of the knowledge base reaches the site (quantdesk/findings.py), and the site's own
rules for the list (site/assets/findings-data.js), run in Node. Committed files only, no store."""

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from quantdesk import findings

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "site" / "assets"
NODE = shutil.which("node")
ENTRIES = yaml.load((ROOT / findings.KB).read_text(encoding="utf-8"),
                    Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))["entries"]


@pytest.fixture(scope="module")
def site(tmp_path_factory):
    out = tmp_path_factory.mktemp("data")
    findings.write_json(out)
    return out


def read(site, name):
    return json.loads((site / name).read_text(encoding="utf-8"))


def test_every_entry_of_the_knowledge_base_is_on_the_site(site):
    index = read(site, "findings.json")
    ids = [e["id"] for e in ENTRIES]
    assert sorted(r["id"] for r in index["tests"]) == sorted(ids)
    assert {p.stem for p in (site / "findings").glob("*.json")} == set(ids)
    assert sum(index["counts"].values()) == len(ids)


def test_each_test_says_what_a_reader_needs(site):
    for e in ENTRIES:
        r = read(site, f"findings/{e['id']}.json")
        assert r["title"] and r["plain"] and r["idea"] and r["result"] and r["reopen"], e["id"]
        assert r["outcome"] in findings.OUTCOMES
        if e["status"] in ("record", "preregistered", "exploratory"):
            assert r["date"] and r["data"] and r["period"] and r["benchmark"], e["id"]
            assert r["limits"] and r["links"], e["id"]


def test_links_lead_to_files_of_the_repository(site):
    urls = [u for e in ENTRIES for _, u in read(site, f"findings/{e['id']}.json")["links"]]
    search = read(site, "findings-search.json")
    urls += [u for r in search["rows"] for _, u in r["links"]] + [a["url"] for a in search["areas"]]
    for u in set(urls):
        kind, path = re.fullmatch(re.escape(findings.REPO) + r"/(blob|tree)/main/(.+)", u).groups()
        assert (ROOT / path).is_dir() if kind == "tree" else (ROOT / path).is_file(), u


def test_newest_first_and_the_last_added_of_a_day_on_top(site):
    rows = read(site, "findings.json")["tests"]
    days = [r["date"] or "" for r in rows]
    assert days == sorted(days, reverse=True)
    order = {e["id"]: i for i, e in enumerate(ENTRIES)}
    first = [r for r in rows if r["date"] == rows[0]["date"]]
    assert [order[r["id"]] for r in first] == sorted((order[r["id"]] for r in first), reverse=True)


def entry(**kw):
    return {"status": "preregistered", "failure_class": "costs", "verdict": "Tier C", **kw}


@pytest.mark.parametrize("kw, expected", [
    ({}, "faded"),
    ({"failure_class": "decay"}, "faded"),
    ({"failure_class": "no_gross_edge"}, "failed"),
    ({"failure_class": "low_power", "interesting": "Held up. Missing: months."}, "promising"),
    ({"failure_class": "low_power"}, "open"),
    ({"failure_class": "none"}, "measured"),
    ({"status": "in_progress", "failure_class": "none"}, "running"),
    ({"status": "idea", "failure_class": "not_tested"}, "untested"),
    ({"status": "removed", "failure_class": "none"}, "untested"),
    # the word comes from config/passed.yaml, not from what a verdict sentence says
    ({"verdict": "Passed: Tier A", "failure_class": "none"}, "measured"),
    ({"id": "coin_neutral", "failure_class": "low_power"}, "passed"),
])
def test_outcome(kw, expected):
    assert findings.outcome(entry(**kw)) == expected


def test_a_run_without_an_entry_is_not_shown_and_an_entry_without_a_plain_sentence_is(tmp_path):
    """The next result needs nothing but its entry: without `plain` the verdict stands in."""
    kb = findings._kb_module()
    new = {**next(e for e in ENTRIES if e["status"] == "preregistered"), "id": "brand_new",
           "tested_on": "2027-01-04", "verdict": "Not shown"}
    new.pop("plain", None)
    rows = findings.tests([*ENTRIES, new], {}, kb)
    assert rows[0]["id"] == "brand_new" and rows[0]["plain"] == "Not shown."


def test_plain_sentences_are_short_and_free_of_the_desks_terms():
    texts = {e["id"]: e["plain"] for e in ENTRIES if e.get("plain")}
    assert len(texts) >= 100
    for i, t in texts.items():
        assert len(t) <= 220, i
        assert not re.search(r"falsifier|Tier [A-C]|deflated|Sharpe|\bp 0\.|\bt \d", t), i


def test_the_catalogue_is_read_whole(site):
    search = read(site, "findings-search.json")
    text = (ROOT / findings.CATALOGUE).read_text(encoding="utf-8")
    table = text[text.index("# The table"):text.index("# Area by area")]
    lines = [ln for ln in table.splitlines() if ln.startswith("|")
             and not ln.startswith(("|---", "| Id, name"))]
    assert len(search["rows"]) == len(lines) >= 80
    assert len({r["key"] for r in search["rows"]}) == len(lines)
    assert all(r["status"] != "other" and r["last"] for r in search["rows"])
    assert len(search["areas"]) >= 20 and all(a["lesson"] for a in search["areas"])


def test_a_broken_row_of_the_catalogue_is_skipped(tmp_path, caplog):
    p = tmp_path / findings.CATALOGUE
    p.parent.mkdir(parents=True)
    p.write_text("State: 1 May 2027.\n## 1. Trend\n| Id, name | Thesis | Status |\n|---|---|---|\n"
                 "| `ab1`: name of it | why | **dropped** |\n| too | short |\n"
                 "| Another | as above, and more | interesting |\n")
    got = findings.catalogue(tmp_path)
    assert got["rows"].pop()["idea"] == "why, and more"
    assert [(r["ids"], r["name"], r["section"], r["label"]) for r in got["rows"]] == [
        ("ab1", "Name of it", "Trend", "Dropped")]
    assert "skipped" in caplog.text


def test_documents_have_titles_and_leave_out_working_files(site):
    pages = [p for g in read(site, "findings-documents.json") for p in g["pages"]]
    paths = {path for _, path in pages}
    assert "docs/HANDOVER.md" in paths
    assert "docs/research/next-level/results/europe_smallcap_filter/RESULT.md" in paths
    assert not [p for p in paths if p.endswith(("STATUS.md", "SITE_ENTRIES.md"))]
    assert all(title for title, _ in pages)


def test_a_fault_in_the_catalogue_does_not_cost_the_tests(tmp_path, monkeypatch):
    def broken(root):
        raise ValueError("unreadable")

    monkeypatch.setattr(findings, "catalogue", broken)
    findings.write_json(tmp_path)
    assert (tmp_path / "findings.json").exists() and (tmp_path / "findings-documents.json").exists()
    assert not (tmp_path / "findings-search.json").exists()


@pytest.mark.skipif(NODE is None, reason="needs Node")
def test_the_rules_of_the_list(site, tmp_path):
    for name in ("findings-data.js", "util.js", "icons.js", "gesture.js"):
        shutil.copy(ASSETS / name, tmp_path / name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(f"""
import {{ readFileSync }} from "node:fs";
import {{ filterTests, tested, groupBy, figure, axisFor }} from "./findings-data.js";
const d = JSON.parse(readFileSync({json.dumps(str(site / "findings.json"))}));
console.log(JSON.stringify({{
  all: filterTests(d, {{}}).length, tested: tested(d).length,
  ideas: filterTests(d, {{ outcome: "untested" }}).length,
  coins: filterTests(d, {{ q: "chart ENGINE" }}).map((r) => r.id),
  none: filterTests(d, {{ q: "zzzz" }}).length,
  days: groupBy(tested(d), (r) => r.date).length,
  figures: [figure(-1.2), figure(-0.0041, true), figure(69), figure(0), figure(null),
    figure(-0.0000001, true)],
  axis: axisFor({{ value: 2, lo: 1, hi: 3 }}),
}}));""")
    got = json.loads(subprocess.run([NODE, str(tmp_path / "t.js")], capture_output=True, text=True,
                                    check=True).stdout)
    index = read(site, "findings.json")
    n = len(index["tests"]) - index["counts"]["untested"]
    assert got["all"] == got["tested"] == n and got["ideas"] == index["counts"]["untested"]
    assert {"crypto_engine2", "crypto_engine2_stage1"} <= set(got["coins"])
    assert got["none"] == 0
    assert got["days"] == len({r["date"] for r in index["tests"] if r["outcome"] != "untested"})
    assert got["figures"] == ["−1.2", "−0.41%", "69", "0", "–", "0.00%"]
    assert got["axis"][0] < 0 < got["axis"][1]
