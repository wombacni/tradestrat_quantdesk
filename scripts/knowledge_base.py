"""Knowledge base of tested hypotheses: check the data file and write the tables of the page.

The data file is ``docs/research/knowledge_base.yaml``: one entry per hypothesis, kept by hand.
The page ``docs/research/KNOWLEDGE_BASE.md`` holds prose plus tables between the markers
``<!-- KB:name -->`` and ``<!-- /KB -->``; this script rewrites only those tables.

    python scripts/knowledge_base.py check     # problems in the data file, coverage, stale tables
    python scripts/knowledge_base.py render    # rewrite the tables in the page
    python scripts/knowledge_base.py find reversal   # entries whose id, title, idea or family match

No backtest, no market data: it reads the YAML file and looks at which folders exist.
"""

from __future__ import annotations

import re
import sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
PASSED = ROOT / "config/passed.yaml"    # the strategies that are Passed, and nowhere else
# first run folder of the corrected convention (docs/RESULTS.md, "Folder layout")
CORRECTED = "local-2026-12-22"
DATA = ROOT / "docs/research/knowledge_base.yaml"
PAGE = ROOT / "docs/research/KNOWLEDGE_BASE.md"

STATUSES = {
    "record": "research record",
    "preregistered": "pre-registered test",
    "exploratory": "exploratory",
    "evidence": "evidence stage, no backtest",
    "idea": "idea, never tested",
    "removed": "removed early, no record",
    "in_progress": "in progress",
}
TESTED = ("record", "preregistered", "exploratory")
FAILURE_CLASSES = {
    "no_gross_edge": "no edge before costs",
    "costs": "costs take it",
    "benchmark_beta": "the return is the benchmark's",
    "no_better_than_simpler": "a simpler rule does as well",
    "decay": "faded after the first sample",
    "low_power": "the sample cannot decide",
    "data_or_cost_assumption": "rests on a data or cost assumption",
    "untradable_fill": "needed a price nobody could trade at",
    "selection": "chosen with hindsight",
    "tail_risk": "the loss in the tail rules it out",
    "not_testable": "data or market access missing",
    "not_tested": "never tested",
    "none": "not a failure (measurement or open)",
}
FAMILIES = {
    "momentum": "Momentum (stocks and funds ranked on past return)",
    "trend": "Trend (long or cash on an asset's own trend)",
    "index_reversal": "Index reversal (buying index funds after weak days)",
    "stock_reversal": "Stock reversal",
    "pairs": "Pairs and relative value",
    "swing_breakout": "Swing, breakout and pullback setups",
    "sector_relative": "Sector-relative stock rules",
    "opening_range": "Opening range breakout (intraday)",
    "sessions": "Sessions: overnight, last half hour, intraday momentum",
    "calendar": "Calendar and flow effects",
    "vix_timing": "VIX timing rules and overlays",
    "volatility_premium": "Volatility premium (option selling, VIX roll)",
    "risk_management": "Risk rules: stops, volatility sizing, leverage",
    "risk_premia_mix": "Diversified premia books",
    "portfolio": "Combining strategies",
    "long_short_premia": "Long and short premia across assets",
    "carry": "Carry",
    "factor_themes": "Stock selection on fundamentals and published signals",
    "closed_end_funds": "Closed-end funds and event trades",
    "other_premia": "Credit, income and other premia",
    "machine_learning": "Machine learning",
    "method": "Method: the bar, power, evidence strength",
}
REQUIRED = (
    "id",
    "title",
    "group",
    "status",
    "family",
    "asset_class",
    "horizon",
    "idea",
    "result",
    "verdict",
    "failure_class",
    "reopen_if",
    "links",
    "sources",
)
REQUIRED_TESTED = (
    "data",
    "period",
    "data_read",
    "benchmark",
    "locked_read",
    "reason",
    "idea_source",
)


def load() -> list[dict]:
    return yaml.safe_load(DATA.read_text(encoding="utf-8"))["entries"]


def passed_ids() -> set[str]:
    return set(yaml.safe_load(PASSED.read_text(encoding="utf-8"))["passed"])


def _paths(entry: dict) -> list[str]:
    out = list(entry.get("sources") or [])
    out += [v for v in (entry.get("links") or {}).values() if isinstance(v, str)]
    return out


def record_ids(root: Path = ROOT) -> dict[str, str]:
    """Records the site shows under the corrected convention: the latest folder per strategy id."""
    runs = sorted(p for p in (root / "history/snapshots").glob("local-*") if p.name >= CORRECTED)
    return {d.name: d.relative_to(root).as_posix()
            for run in runs for d in sorted(run.iterdir()) if (d / "summary.json").exists()}


def expected_ids(root: Path = ROOT) -> dict[str, str]:
    """Ids that must have an entry, with the folder that makes each one necessary."""
    need = record_ids(root)
    results = root / "docs/research/next-level/results"
    if results.is_dir():
        for d in sorted(results.iterdir()):
            if d.is_dir():
                need[d.name] = d.relative_to(root).as_posix()
    lines = root / "docs/research/lines"
    if lines.is_dir():
        for d in sorted(lines.iterdir()):
            if d.is_dir():
                need[f"line_{d.name}"] = d.relative_to(root).as_posix()
    return need


def without_record(entries: list[dict], root: Path = ROOT) -> list[str]:
    """A pre-registered test has a strategy record, or says in ``no_record`` why it cannot have one:
    without either it would be missing from the leaderboard, the map and the correlation unseen."""
    have = {p.parent.name for p in (root / "history/snapshots").glob("*/*/summary.json")}
    out = []
    for e in entries:
        i, why = e.get("id", "?"), str(e.get("no_record") or "").strip()
        if i in have and why:
            out.append(f"{i}: has a record, so 'no_record' must go")
        elif e.get("status") == "preregistered" and i not in have and not why:
            out.append(f"{i}: no strategy record (scripts/research_record.py) and no 'no_record'")
    return out


def _interesting(e: dict) -> list[str]:
    """What a machine can check of the conditions for ``interesting`` (KNOWLEDGE_BASE.md, 2)."""
    if "interesting" not in e:
        return []
    i, out = e.get("id", "?"), []
    if not str(e["interesting"] or "").strip():
        out.append(f"{i}: 'interesting' needs the reason and what is missing")
    if i in passed_ids():
        out.append(f"{i}: is Passed (config/passed.yaml), so 'interesting' must go")
    if e.get("status") not in ("preregistered", "record"):
        out.append(f"{i}: 'interesting' is for tests with rules, not for a first look at the data")
    if e.get("failure_class") != "low_power":
        out.append(f"{i}: 'interesting' needs failure_class low_power, no known reason against it")
    if not ((e.get("headline") or {}).get("value") or 0) > 0:
        out.append(f"{i}: 'interesting' needs a main figure above zero")
    return out


def problems(entries: list[dict], root: Path = ROOT) -> list[str]:
    out: list[str] = []
    seen = Counter(e.get("id") for e in entries)
    out += [f"duplicate id: {i}" for i, n in seen.items() if n > 1]
    for e in entries:
        i = e.get("id", "?")
        if not re.fullmatch(r"[a-z0-9_]+", str(i)):
            out.append(f"{i}: id must be lower-case snake_case")
        for k in REQUIRED:
            if e.get(k) in (None, "", [], {}):
                out.append(f"{i}: field '{k}' is missing or empty")
        if e.get("status") not in STATUSES:
            out.append(f"{i}: unknown status {e.get('status')!r}")
        if e.get("failure_class") not in FAILURE_CLASSES:
            out.append(f"{i}: unknown failure_class {e.get('failure_class')!r}")
        if e.get("family") not in FAMILIES:
            out.append(f"{i}: unknown family {e.get('family')!r}")
        if e.get("status") in TESTED:
            for k in REQUIRED_TESTED:
                if e.get(k) in (None, "", []):
                    out.append(f"{i}: tested entry without '{k}'")
            if e.get("failure_class") == "not_tested":
                out.append(f"{i}: a tested entry cannot have failure_class not_tested")
        out += _interesting(e)
        for p in _paths(e):
            if p.startswith(("/", "~")) or ".." in p:
                out.append(f"{i}: path must be relative to the repository: {p}")
            elif not (root / p).exists():
                out.append(f"{i}: path does not exist: {p}")
    out += without_record(entries, root)
    have = {e.get("id") for e in entries}
    for need, folder in expected_ids(root).items():
        if need not in have:
            out.append(f"no entry for {folder} (expected id '{need}')")
    return out


# ---------------------------------------------------------------- tables for the page


def _cell(text) -> str:
    return str(text).replace("|", "/").replace("\n", " ").strip()


def _short(text: str, n: int) -> str:
    text = _cell(text)
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _headline(e: dict) -> str:
    h = e.get("headline")
    if h and h.get("value") is not None:
        rng = (
            f" [{h['lo']:.2f}, {h['hi']:.2f}]"
            if h.get("lo") is not None and h.get("hi") is not None
            else ""
        )
        return f"{h['value']:.2f}{rng} {h['metric']}"
    return _short(e["result"], 150)


def table_counts(entries: list[dict]) -> str:
    good = passed_ids()
    rows = ["| Kind of entry | Count | Passed |", "|---|---|---|"]
    order = [
        ("records", "Research records, corrected 22 Dec 2026"),
        ("overlays", "VIX overlay tests on existing strategies"),
        ("programme", "Pre-registered ideas, December programme"),
        ("followups", "Pre-registered follow-up tests"),
        (
            "exploratory",
            "Exploratory checks of the audit and the review (hypotheses, not findings)",
        ),
        ("lines", "Research lines at the evidence stage (no backtest)"),
        ("early", "Early strategies removed without a record"),
        ("ideas", "Ideas from the literature, never tested"),
    ]
    by = Counter(e["group"] for e in entries)
    for g, label in order:
        tests = g in ("records", "overlays", "programme", "followups")
        n = sum(1 for e in entries if e["group"] == g and e["id"] in good) if tests else "n/a"
        rows.append(f"| {label} | {by.get(g, 0)} | {n} |")
    rows.append(f"| **All entries** | **{len(entries)}** | **{len(good)}** |")
    return "\n".join(rows)


def table_failures(entries: list[dict]) -> str:
    good = passed_ids()
    tested = [e for e in entries
              if e["status"] in ("record", "preregistered") and e["id"] not in good]
    by = Counter(e["failure_class"] for e in tested)
    rows = [f"| Why it did not pass (main reason) | Tests, of {len(tested)} |", "|---|---|"]
    for k, n in by.most_common():
        rows.append(f"| {FAILURE_CLASSES[k]} (`{k}`) | {n} |")
    return "\n".join(rows)


def table_passed(entries: list[dict]) -> str:
    title = {e["id"]: e["title"] for e in entries}
    given = yaml.safe_load(PASSED.read_text(encoding="utf-8"))["passed"]
    rows = ["| Passed | What | Weak points | Paper trade |", "|---|---|---|---|"]
    for i, p in given.items():
        what = _cell(title[i]) + (f". {p['part']}" if p.get("part") else "")
        rows.append(f"| `{i}` | {what} | {_cell(' '.join(p['weak']))} | {p['paper'] or 'none'} |")
    return "\n".join(rows)


def table_family_counts(entries: list[dict]) -> str:
    cols = [
        ("record", "Records"),
        ("preregistered", "Pre-registered"),
        ("exploratory", "Exploratory"),
        ("evidence", "Evidence only"),
        ("idea", "Ideas, untested"),
        ("removed", "Removed"),
    ]
    rows = [
        "| Family | " + " | ".join(c for _, c in cols) + " | Total |",
        "|---|" + "---|" * (len(cols) + 1),
    ]
    for fam, label in FAMILIES.items():
        es = [e for e in entries if e["family"] == fam]
        if not es:
            continue
        by = Counter(e["status"] for e in es)
        rows.append(
            f"| {label} | "
            + " | ".join(str(by.get(s, 0) or "") for s, _ in cols)
            + f" | {len(es)} |"
        )
    return "\n".join(rows)


def table_families(entries: list[dict]) -> str:
    out: list[str] = []
    good = passed_ids()
    for fam, label in FAMILIES.items():
        es = [e for e in entries if e["family"] == fam]
        if not es:
            continue
        tested = [e for e in es if e["status"] != "idea"]
        ideas = [e for e in es if e["status"] == "idea"]
        out.append(f"### {label}\n")
        if tested:
            out.append("| Id | What | Kind | Headline | Verdict | Main reason |")
            out.append("|---|---|---|---|---|---|")
            for e in tested:
                out.append(
                    f"| `{e['id']}` | {_short(e['title'], 90)} | {STATUSES[e['status']]} "
                    f"| {_headline(e)} | {_short(e['verdict'], 110)} "
                    f"| {'passed' if e['id'] in good else FAILURE_CLASSES[e['failure_class']]} |"
                )
            out.append("")
        if ideas:
            out.append(
                "Considered and never tested: "
                + "; ".join(
                    f"{_short(e['title'], 80)} "
                    f"(`{e['id']}`: {_short(e['verdict'].split(' (')[0], 20)})"
                    for e in ideas
                )
                + "."
            )
            out.append("")
    return "\n".join(out).rstrip()


TABLES = {
    "counts": table_counts,
    "failures": table_failures,
    "passed": table_passed,
    "family_counts": table_family_counts,
    "families": table_families,
}
MARK = re.compile(r"(<!-- KB:(\w+) -->\n)((?:(?!<!-- KB:).)*?)(<!-- /KB -->)", re.S)


def rendered(page_text: str, entries: list[dict]) -> str:
    def fill(m: re.Match) -> str:
        name = m.group(2)
        if name not in TABLES:
            raise KeyError(f"unknown table marker KB:{name}")
        return m.group(1) + TABLES[name](entries) + "\n" + m.group(4)

    return MARK.sub(fill, page_text)


def stale_tables(entries: list[dict]) -> bool:
    text = PAGE.read_text(encoding="utf-8")
    return rendered(text, entries) != text


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else "check"
    entries = load()
    if cmd == "render":
        PAGE.write_text(rendered(PAGE.read_text(encoding="utf-8"), entries), encoding="utf-8")
        print(f"wrote the tables of {PAGE.relative_to(ROOT)} from {len(entries)} entries")
        return 0
    if cmd == "find":
        words = [w.lower() for w in argv[2:]]
        for e in entries:
            hay = " ".join(
                str(e.get(k, ""))
                for k in ("id", "title", "idea", "family", "asset_class", "result")
            ).lower()
            if all(w in hay for w in words):
                print(
                    f"{e['id']}  [{STATUSES[e['status']]}; {e['failure_class']}]  {e['title']}\n"
                    f"    {_short(e['result'], 200)}"
                )
        return 0
    found = problems(entries)
    if PAGE.exists() and stale_tables(entries):
        found.append(
            "tables in docs/research/KNOWLEDGE_BASE.md are out of date: "
            "run scripts/knowledge_base.py render"
        )
    for line in found:
        print(line)
    print(f"{len(entries)} entries, {len(found)} problems")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
