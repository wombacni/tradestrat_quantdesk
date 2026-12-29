"""Everything the desk has tested, for the site: ``site/data/findings.json`` and ``findings/``.

The knowledge base, the catalogue of the strategy search and the pages under ``docs/`` are the
sources; this module only reads and words them. So a new result reaches the site with the next build
once its entry exists in ``docs/research/knowledge_base.yaml`` (a result is not finished without it,
``docs/RESULTS.md``), and nothing is copied by hand. Committed files only: no store, no private
overlay, no network. ``docs/RESULTS.md`` ("How a result gets onto the site") describes the path.

``findings.json`` is the index the Research board and the list read, ``findings/<id>.json`` one test
in full, ``findings-search.json`` the strategy search, ``findings-documents.json`` the pages under
``docs/``.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import re
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import yaml

from . import passed

log = logging.getLogger("quantdesk.findings")

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/wombacni/tradestrat_quantdesk"
KB = "docs/research/knowledge_base.yaml"
SEARCH = "docs/research/lines/high_return/search"
CATALOGUE = f"{SEARCH}/CATALOGUE.md"
SCHEMA = 1

# what a reader wants to know first, in the order the site offers it
OUTCOMES = {
    "passed": "Passed",
    "promising": "Interesting, not proven",
    "open": "Not decidable",
    "faded": "Faded or too costly",
    "failed": "No gain shown",
    "measured": "Measurement",
    "running": "Running",
    "untested": "Not tested",
}
OPEN_REASONS = {"low_power", "not_testable"}
FADED_REASONS = {"decay", "costs"}   # there was a gain once, or before costs
LINK_LABELS = {
    "result": "Full result", "prereg": "Plan", "doc": "Background", "record": "Record",
    "code": "Code", "script": "Script",
}

# a status of the catalogue starts with, or contains, one of these; the first match counts
CATALOGUE_STATUS = [
    ("holds as loss reduction", "less_loss", "Smaller losses, not more return"),
    ("small building block", "block", "Small building block"),
    ("ranking real before costs", "not_shown", "Tested, not shown"),
    ("tested and not shown", "not_shown", "Tested, not shown"),
    ("tested: against", "not_shown", "Tested, not shown"),
    ("not shown", "not_shown", "Tested, not shown"),
    ("not confirmable", "no_data", "Data missing"),
    ("interesting", "interesting", "Interesting, not proven"),
    ("reading aid", "measured", "Measurement"),
    ("measurement", "measured", "Measurement"),
    ("dropped", "dropped", "Dropped"),
]
CATALOGUE_FIELDS = {  # column of the catalogue -> field
    "Thesis": "idea", "Question": "idea", "Edge and who pays": "payer", "Tested on": "tested",
    "First look": "first", "Last look": "last", "Result": "last", "Trades": "trades",
    "Can he do it": "doable", "Next step": "next",
}

# documents: the longest matching prefix names the group; a group stands where it is listed
DOC_GROUPS = [
    ("docs/", "The desk"),
    ("docs/research/", "Research overview"),
    ("docs/research/center/", "Research center"),
    ("docs/research/department-review-2026-12/", "Review of December 2026"),
    ("docs/research/next-level/results/", "Results"),
    ("docs/research/next-level/prereg/", "Plans, fixed before the test"),
    ("docs/research/next-level/", "Rules and tools of the tests"),
    ("docs/research/next-level/data/", "Data sheets"),
    ("docs/research/next-level/ideas/", "Ideas"),
    ("docs/research/lines/high_return/search/", "Strategy search"),
    ("docs/research/lines/high_return/trend_toolkit/", "Trend toolkit"),
    ("docs/research/lines/crypto/", "Coins and the chart engine"),
    ("docs/research/lines/", "Research lines"),
    ("docs/research/notes/", "Notes"),
]
# working files of a run, and parts of the site's own design history
SKIP_NAMES = {"STATUS.md", "JOURNAL.md", "SITE_ENTRIES.md", "DEV_NOTES.md"}
SKIP_PREFIXES = ("docs/redesign/",)


def _kb_module():
    """``scripts/knowledge_base.py``: the labels live there and nowhere else."""
    spec = importlib.util.spec_from_file_location("quantdesk_knowledge_base",
                                                  ROOT / "scripts/knowledge_base.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _load_yaml(path: Path):
    return yaml.load(path.read_text(encoding="utf-8"),
                     Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader))


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def plain_text(md: str) -> str:
    """A piece of Markdown as text: no emphasis, no code marks, a link as its words."""
    s = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", str(md))
    return re.sub(r"\s+", " ", s.replace("**", "").replace("`", "")).strip()


def url(path: str, root: Path = ROOT) -> str:
    kind = "tree" if (root / path).is_dir() else "blob"
    return f"{REPO}/{kind}/main/{path}"


# ---------------------------------------------------------------- the knowledge base
def newest_date(text) -> str | None:
    """The last day named in ``tested_on``, which may be a date, a span or a sentence."""
    days = re.findall(r"\d{4}-\d{2}-\d{2}", str(text or ""))
    return max(days) if days else None


def outcome(entry: dict) -> str:
    """One of OUTCOMES, from the entry's status and its main reason. Which tests are Passed
    stands in ``config/passed.yaml`` and nowhere else."""
    status, reason = entry["status"], entry["failure_class"]
    if status == "in_progress":
        return "running"
    if status == "idea" or (status == "removed" and reason == "none"):
        return "untested"
    if entry.get("id") in passed.entries():
        return "passed"
    if reason == "none":
        return "measured"
    if entry.get("interesting"):   # the conditions are checked by scripts/knowledge_base.py
        return "promising"
    if reason in OPEN_REASONS:
        return "open"
    return "faded" if reason in FADED_REASONS else "failed"


def _title(title: str) -> str:
    """Without the review team that ran it: "Turn of the month (review team F)"."""
    return re.sub(r"\s*\((?:review |audit, )?team [^)]*\)$", "", title)


def limits(entry: dict) -> list[str]:
    """How far to trust it, as sentences: how it was tested, the unseen years, the tries."""
    out = []
    status = entry["status"]
    if status == "preregistered":
        out.append("The rules and the pass mark were fixed before the test.")
    elif status == "exploratory":
        out.append("Exploratory: a look at the data, not a test fixed beforehand. "
                   "It can suggest something, not confirm it.")
    elif status == "evidence":
        out.append("A reading of published evidence and of the available data, no test of its own.")
    if entry.get("id") in passed.entries():
        out.append("The rule behind the word Passed was written on 29 December 2026, "
                   "after these results were known.")
    if entry["failure_class"] == "low_power":
        out.append("The data is too short or too noisy to decide. "
                   "Not shown does not mean that there is nothing.")
    if entry["failure_class"] == "not_testable":
        out.append("The data needed for an honest test is missing.")
    trials = entry.get("trials")
    if isinstance(trials, int) and trials > 1:
        out.append(f"{trials:,} settings or looks were counted. "
                   "The more are tried, the easier it is to find a lucky one.")
    locked = str(entry.get("locked_read") or "").strip().rstrip(".")
    if locked.lower().startswith("none"):
        more = re.sub(r"^none(?: opened)?[;:,. ]*", "", locked, flags=re.I)
        out.append("No untouched later years were used" + (f": {more}." if more else "."))
    elif locked and locked.lower() != "n/a":
        out.append(f"Later years, kept aside as the final check: {locked}.")
    return out


def record_texts(root: Path) -> dict[str, str]:
    """``{id: verdict sentence}`` of the records with a page of their own on the site."""
    from . import lab

    return {s["id"]: s["verdict_text"] for s in lab.load_summaries(root / "history/snapshots")}


def _sentence(text: str) -> str:
    text = _cap(str(text).strip())
    return text if text.endswith((".", "!", "?")) else f"{text}."


def tests(entries: list[dict], records: dict[str, str], kb, root: Path = ROOT) -> list[dict]:
    """One row per entry, newest first; inside a day the entry added last comes first."""
    rows = []
    for e in entries:
        reason = e["failure_class"]
        h = e.get("headline") or {}
        links = [[LINK_LABELS.get(k, _cap(k)), url(p, root)]
                 for k in LINK_LABELS for p in [(e.get("links") or {}).get(k)] if p]
        word = passed.for_site(e["id"])
        why = "" if reason in ("none", "not_tested") else _cap(kb.FAILURE_CLASSES[reason])
        if word:    # not a reason against it, but which book of the test is meant
            why = word["part"] or ""
        rows.append({
            "id": e["id"],
            "title": _title(e["title"]),
            "date": newest_date(e.get("tested_on")),
            "kind": _cap(kb.STATUSES[e["status"]]),
            "outcome": outcome(e),
            "why": why,
            # the owner's sentence, else the record's, else the verdict as the desk wrote it
            "plain": _sentence(e.get("plain") or records.get(e["id"]) or e["verdict"]),
            "interesting": e.get("interesting"),
            "passed": word,
            "verdict": _sentence(e["verdict"]),
            "family": e["family"],
            "asset": _cap(str(e["asset_class"])),
            "horizon": _cap(str(e["horizon"])),
            "idea": _sentence(e["idea"]),
            "data": e.get("data"),
            "period": e.get("period"),
            "benchmark": e.get("benchmark"),
            "headline": {"metric": h["metric"], "value": h["value"], "lo": h.get("lo"),
                         "hi": h.get("hi"), "fraction": h.get("unit") == "fraction"}
            if h.get("value") is not None else None,
            "result": _sentence(e["result"]),
            "limits": limits(e),
            "notes": e.get("notes"),
            "reopen": _sentence(e["reopen_if"]),
            "links": links,
            "record": e["id"] in records,
        })
    rows.reverse()
    rows.sort(key=lambda r: r["date"] or "", reverse=True)   # stable: file order inside a day
    return rows


# ---------------------------------------------------------------- the catalogue of the search
def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _tables(text: str):
    """``(heading, header cells, rows)`` of every Markdown table, with the heading above it."""
    heading, lines, i = "", text.splitlines(), 0
    while i < len(lines):
        if lines[i].startswith("#"):
            heading = lines[i].lstrip("#").strip()
        elif lines[i].startswith("|") and re.match(r"\|[\s:|-]+$", "".join(lines[i + 1:i + 2])):
            head, rows, i = _cells(lines[i]), [], i + 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(_cells(lines[i]))
                i += 1
            yield heading, head, rows
            continue
        i += 1


def _ids_and_name(cell: str) -> tuple[str, str]:
    """The desk's own short codes of a row apart from its name: "`EM6`: a fund with the filter"."""
    codes, _, name = cell.partition(": ")
    if name and codes.startswith("`"):
        return plain_text(codes), _cap(plain_text(name))
    m = re.search(r"\s*\(((?:`[^`]+`[, a-z]*)+)\)", cell)
    if m:
        return plain_text(m.group(1)), _cap(plain_text(cell.replace(m.group(0), "")))
    return "", _cap(plain_text(cell))


def catalogue_status(text: str) -> tuple[str, str]:
    low = plain_text(text).lower()
    hits = [(low.index(word), key, label) for word, key, label in CATALOGUE_STATUS if word in low]
    if not hits:
        return "other", "Other"
    _, key, label = min(hits, key=lambda x: x[0])
    return key, label


def catalogue(root: Path = ROOT) -> dict | None:
    """The strategy search: a row per idea or group of ideas, and the lesson per area."""
    path = root / CATALOGUE
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    rows, areas, seen = [], [], Counter()
    for heading, head, body in _tables(text):
        if head[0] == "Id, name" and "Status" in head:
            section, before = re.sub(r"^\d+\.\s*", "", heading), {}
            for cells in body:
                if len(cells) != len(head):
                    log.warning("catalogue row skipped (%d cells, not %d): %s", len(cells),
                                len(head), cells[0][:60])
                    continue
                # "as above" points to the row before, which a reader of one idea does not see
                raw = {c: before[c] + v[len("as above"):] if v.startswith("as above") and before
                       else v for c, v in zip(head, cells, strict=True)}
                before = raw
                ids, name = _ids_and_name(raw["Id, name"])
                key = re.sub(r"[^a-z0-9]+", "_", (ids or name).lower()).strip("_")[:48].strip("_")
                seen[key] += 1
                status, label = catalogue_status(raw["Status"])
                files = dict.fromkeys(re.findall(r"[\w/]+\.md", " ".join(cells)))
                rows.append({
                    "key": key if seen[key] == 1 else f"{key}_{seen[key]}",
                    "ids": ids, "name": name, "section": section,
                    "status": status, "label": label,
                    "status_text": _cap(plain_text(raw["Status"])),
                    **{f: plain_text(raw[c]) for c, f in CATALOGUE_FIELDS.items()
                       if raw.get(c) and plain_text(raw[c]).lower() not in ("none", "n/a")},
                    "links": _area_links(files, root),
                })
        elif head[0] == "Area" and len(head) == 4:
            for cells in body:
                if len(cells) != 4:
                    continue
                slug = plain_text(cells[0]).split(" (")[0]
                file = f"{SEARCH}/areas/{slug}.md"
                if not (root / file).exists():
                    file = f"{SEARCH}/{slug.upper().replace(' ', '_')}.md"
                areas.append({
                    "name": _cap(plain_text(cells[0]).replace("_", " ")),
                    "looks": plain_text(cells[1]),
                    "why": plain_text(cells[2]), "lesson": plain_text(cells[3]),
                    "url": url(file, root) if (root / file).exists() else None,
                })
    state = re.search(r"^State:\s*(.+?)[,.]", text, re.M)
    return {
        "state": state.group(1) if state else None,
        "url": url(CATALOGUE, root),
        "labels": {key: label for _, key, label in CATALOGUE_STATUS},
        "rows": rows,
        "areas": areas,
    }


def _area_links(names, root: Path) -> list[list[str]]:
    """The files a row names, where they exist: an area, a page of the search, a result."""
    out = []
    for name in names:
        base = name.split("/")[-1]
        places = [f"{SEARCH}/areas/{base}", f"{SEARCH}/{base}", f"docs/research/next-level/{name}",
                  f"docs/research/next-level/results/{name}"]
        hit = next((p for p in places if (root / p).is_file()), None)
        if hit is None and "/" not in name:       # CRYPTO_MAP.md and the like: the only one
            found = [p for d in ("next-level/results", "lines/crypto/engine2")
                     for p in (root / "docs/research" / d).rglob(base)]
            hit = found[0].relative_to(root).as_posix() if len(found) == 1 else None
        if hit:
            label = "Full result" if base == "RESULT.md" else base.removesuffix(".md")
            out.append([label.replace("_", " "), url(hit, root)])
    return out


# ---------------------------------------------------------------- documents
def documents(root: Path = ROOT) -> list[dict]:
    """Every page under ``docs/`` by group, with its first heading as the title."""
    groups: dict[str, list] = {label: [] for _, label in DOC_GROUPS}
    by_length = sorted(DOC_GROUPS, key=lambda g: -len(g[0]))
    for p in sorted((root / "docs").rglob("*.md")):
        rel = p.relative_to(root).as_posix()
        if p.name in SKIP_NAMES or rel.startswith(SKIP_PREFIXES):
            continue
        with p.open(encoding="utf-8") as f:
            head = next((ln for ln in f if ln.startswith("# ")), "")
        label = next(name for prefix, name in by_length if rel.startswith(prefix))
        groups[label].append([plain_text(head.lstrip("#")) or p.stem, rel])
    return [{"group": g, "pages": sorted(pages, key=lambda x: x[0].lower())}
            for g, pages in groups.items() if pages]


# ---------------------------------------------------------------- the files
INDEX_FIELDS = ("id", "title", "date", "outcome", "why", "plain", "family", "asset", "idea")


def build(root: Path = ROOT) -> tuple[dict, list[dict]]:
    """``(index, tests)``: the content of ``findings.json`` and of the files in ``findings/``."""
    kb = _kb_module()
    entries = _load_yaml(root / KB)["entries"]
    rows = tests(entries, record_texts(root), kb, root)
    count = Counter(r["outcome"] for r in rows)
    index = {
        "schema": SCHEMA,
        "generated_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "repo": f"{REPO}/blob/main/",
        "last": max((r["date"] for r in rows if r["date"]), default=None),
        "outcomes": OUTCOMES,
        "counts": {k: count.get(k, 0) for k in OUTCOMES},
        "passed_note": passed.note(),
        "families": {k: v.split(" (")[0].split(":")[0] for k, v in kb.FAMILIES.items()},
        "tests": [{k: r[k] for k in INDEX_FIELDS} for r in rows],
    }
    return index, rows


def _write(path: Path, data) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def write_json(out_dir: str | Path, root: Path = ROOT) -> dict:
    """Write the files, return the index. A fault in the catalogue or the pages costs only them."""
    out = Path(out_dir)
    folder = out / "findings"
    folder.mkdir(parents=True, exist_ok=True)
    index, rows = build(root)
    for old in folder.glob("*.json"):            # an entry that is gone leaves no page behind
        old.unlink()
    for r in rows:
        _write(folder / f"{r['id']}.json", r)
    _write(out / "findings.json", index)
    for name, make in (("search", catalogue), ("documents", documents)):
        try:
            _write(out / f"findings-{name}.json", make(root))
        except Exception as exc:
            log.error("findings-%s.json failed: %s", name, exc)
    return index
