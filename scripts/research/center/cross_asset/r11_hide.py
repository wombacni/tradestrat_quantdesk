"""cross_asset-r11, step 1: one text file a row, as it stood before its later years.

Kept: the frozen plan, the development result, the first-years block of the record, the cards and
old texts.
Cut by program: every later block by its key, every list entry of a later year, and in old texts
every sentence,
table row or table column that names a later year, a locked read or a verdict. Nothing is computed.

    python r11_hide.py <output folder>
"""

import csv
import datetime as dt
import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
ROWS = ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r11_rows.csv"
NEXT = ROOT / "docs/research/next-level"
LATER_KEY = re.compile(
    r"holdout|locked|later|^read(_|$)|out_of_sample|verdict|audit|caveat|criteria"
    r"|^full$|since_2010|correct|supersed"
    r"|replication|^tier|falsif|stress|monthly|drawdowns|known_bias"
    r"|outcome|conditions|described after|upper_bound"
    r"|curves|failed|missing$|confirmatory|^result$|^word$|^note$|recomput"
    r"|^claim_loss|sign_test|after_the_claim",
    re.I,
)
LATER_WORD = re.compile(
    r"holdout|held[- ]out|locked|later years|later period|verdict|\bretire\b|falsified|did not hold"
    r"|\btier\b|the one read|fresh years|unseen|afterwards|in the read\b|since then|\bfaded",
    re.I,
)
# title, idea and reason of the knowledge base were written with the result: only these are kept
SAFE_KB = ("group", "family", "asset_class", "horizon", "benchmark", "trials")
DOC_VERDICT = re.compile(
    r"not shown|\bAGAINST\b|CONFIRMED|\bPASS|\bpass(es|ed)?\b|reject|read once"
    r"|\bclosed\b|dropped|null result"
    r"|no edge|no_edge|lags|stays `research`|[Ss]tatus",
)
# paragraphs of docs/STRATEGIES.md on what the rule is and where it comes from, not how it went
DESIGN = re.compile(
    r"^(Family|Intraday strategies|Strateg|Mean reversion|Momentum|\*\*(Idea|Question"
    r"|Mechanics|Rules?\b|Method"
    r"|Cost|Fill model|Universes|Execution checks|Literature|References|Design))",
)
FIGURE = re.compile(r"\d\.\d|\d ?%|\d points|\d bp|\bt -?\d")
VERDICT_ELSEWHERE = re.compile(
    r"fail|\blost\b|nothing|no better|AGAINST|CONFIRMED|Tier|falsified|never ranked"
    r"|retire|spent|faded|\bFOR\b"
)
# files whose development and later figures stand side by side: only these parts are kept
PARTS = {
    "mo_results_auction_short_later": ["development_2017_2021"],
    "cr_new_perp_short": ["step1"],
    "cr_low_bid_later": ["known_years"],
    "ma_gmx_follow": ["step_a", "step_b"],
    "ml_coin_week_rank": [
        "forms",
        "inside",
        "interval",
        "ladder",
        "ranking_by_year",
        "coins_a_decision",
    ],
    "best_stock": [],
    "coin_neutral": [],
    "coin_premia": [],
    "pairs_vecm": [],
    "europe_momentum_oos": [],
    "europe_smallcap_filter": [],
}


def years_in(text):
    """Years named in a text, also the short form of a span (2016-26)."""
    full = [int(y) for y in re.findall(r"(?<!\d)(20[0-4]\d)(?!\d)", text)]
    return full + [
        2000 + int(y) for y in re.findall(r"(?<!\d)20[0-4]\d\s?[-/–]\s?([0-4]\d)(?![\d-])", text)
    ]


def names_later(text, end):
    """True when the text names a year after the first years or speaks of the later read."""
    return bool(LATER_WORD.search(text)) or any(y > end.year for y in years_in(text))


def clean(obj, end):
    """Drop later blocks by key, entries of lists by their date, sentences by their words."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if LATER_KEY.search(str(k)) or any(y > end.year for y in years_in(str(k))):
                continue
            kept = clean(v, end)
            if kept is not None:
                out[k] = kept
        return out
    if isinstance(obj, list):
        out = []
        for v in obj:
            if isinstance(v, dict):
                when = v.get("year") or v.get("test") or v.get("date") or v.get("start")
                when = when[0] if isinstance(when, list) and when else when
                if when is not None and any(y > end.year for y in years_in(str(when))):
                    continue
            kept = clean(v, end)
            if kept is not None:
                out.append(kept)
        return out
    if isinstance(obj, str) and len(obj) > 12:
        kept = cut_sentences(obj, end)
        return kept or None
    return obj


def cut_sentences(text, end):
    parts = re.split(r"(?<=[.;!?])\s+", text)
    return " ".join(p for p in parts if not names_later(p, end)).strip()


def cut_table(lines, end):
    """Drop columns whose head names later years, then rows that do."""
    cells = [[c.strip() for c in x.strip().strip("|").split("|")] for x in lines]
    keep = [i for i, h in enumerate(cells[0]) if not names_later(h, end)]
    out = []
    for n, row in enumerate(cells):
        if n > 1 and names_later(" ".join(row), end):
            continue
        out.append("| " + " | ".join(row[i] for i in keep if i < len(row)) + " |")
    return out


def cut_text(text, end):
    """Old prose: later sentences, table columns, table rows and notes of correction out."""
    out = []
    for block in re.split(r"\n\s*\n", text):
        lines = [x for x in block.splitlines() if x.strip()]
        if not lines or lines[0].lstrip().startswith(">"):
            continue
        table = [x for x in lines if x.lstrip().startswith("|")]
        prose = [x for x in lines if not x.lstrip().startswith("|")]
        if prose:
            kept = cut_sentences(" ".join(x.strip() for x in prose), end)
            if kept:
                out.append(kept)
        if len(table) > 2:
            out.append("\n".join(cut_table(table, end)))
    return "\n\n".join(out)


FIRST_WORD = re.compile(r"develop|\bdev\b|first years", re.I)


def cut_result(text, end):
    """A result page with both periods: table figures of the first years, no verdict row."""
    said = re.compile(r"\byes\b|\bno\b|\bmet\b|missed|fail|pass|needed|[Ff]alsif|[Cc]riteri", re.I)
    out = []
    for block in re.split(r"\n\s*\n", text):
        table = [x for x in block.splitlines() if x.lstrip().startswith("|")]
        if len(table) < 3:
            continue
        cells = [[c.strip() for c in x.strip().strip("|").split("|")] for x in table]
        keep = [i for i, h in enumerate(cells[0]) if i and FIRST_WORD.search(h)]
        keep = [i for i in keep if not names_later(cells[0][i], end)]
        rows = [row for row in cells[2:] if not names_later(row[0], end)]
        if keep:
            rows = [[row[0]] + [row[i] for i in keep if i < len(row)] for row in rows]
            head = [cells[0][0]] + [cells[0][i] for i in keep]
        else:
            rows = [row for row in rows if FIRST_WORD.search(row[0])]
            head = cells[0]
        rows = [row for row in rows if not said.search(" ".join(row))]
        if rows:
            out += [" | ".join(row) for row in [head, *rows]]
    return "\n".join(out)


def other_rows(member):
    """Names of the other rules of the table and the words by which a plan calls its parents."""
    names = {x.split(":")[0] for r in csv.DictReader(ROWS.open()) for x in r["joined"].split(";")}
    names |= {
        "dip_overlay",
        "risk_layer",
        "learned_weights",
        "crypto_map",
        "crypto_models",
        "resid_reversal_sp500",
    }
    names |= {"search_portfolio", "qm_episodic_pivot", "qm_breakout", "hunt_[a-z_]+"}
    words = [
        r"[Tt]he parents?\b",
        r"parents?'s?",
        r"[Dd]esk's (best|other|own record)",
        r"[Ee]ight (older )?signals|older signals|her trees|trend book|swing studies"
        r"|five-name book",
        r"^-? ?\"?Desk",
    ]
    return re.compile("|".join([rf"\b{n}\b" for n in sorted(names - {member})] + words))


def cut_plan(text, member, end):
    """A frozen plan without what it says of other rules' results; figures of later years masked."""
    other = other_rows(member)
    out = []
    for line in re.split(r"(\n\s*\n|\n(?=\s*- |\||[a-z_]+:))", text):
        kept = []
        for part in re.split(r"(?<=[.;!?])(\s+)", line):
            if other.search(part) and (FIGURE.search(part) or VERDICT_ELSEWHERE.search(part)):
                kept.append("[other rule, cut]")
                continue
            if FIGURE.search(part) and any(y > end.year for y in years_in(part)):
                part = re.sub(r"-?\d+\.\d+%?|-?\d+ ?%", "#", part)
            kept.append(part)
        out.append("".join(kept))
    return "".join(out)


def cut_design(text, end):
    """Of an old strategy section the paragraphs on idea, rule, method, sources; no table."""
    blocks = [
        " ".join(x for x in b.splitlines() if not x.lstrip().startswith("|"))
        for b in re.split(r"\n\s*\n", text)
    ]
    kept = [cut_doc(b, end) for b in blocks if DESIGN.search(b.strip())]
    return "\n\n".join(b for b in kept if b)


def cut_doc(text, end):
    """Cut by years and words, then without sentences or rows that carry a verdict."""
    out = []
    for block in cut_text(text, end).split("\n\n"):
        if block.startswith("|"):
            rows = [x for x in block.split("\n") if not DOC_VERDICT.search(x)]
            out.append("\n".join(rows))
        else:
            parts = re.split(r"(?<=[.;!?])\s+", block)
            out.append(" ".join(x for x in parts if not DOC_VERDICT.search(x)))
    return "\n\n".join(x for x in out if x.strip())


def card_text(path, end):
    """A card without its decision, its state and its entry."""
    data = yaml.safe_load(path.read_text())
    for key in ("decision", "status", "kb", "date", "result"):
        data.pop(key, None)
    text = cut_doc("\n\n".join(f"{k}: {v}" for k, v in data.items()), end)
    return cut_plan(text, path.stem, end)


def newest_record(member):
    best = None
    for f in sorted((ROOT / "history/snapshots").glob(f"*/{member}/summary.json")):
        if "lag1" in f.parts[-3]:
            continue
        day = json.loads(f.read_text())["run_date"]
        if best is None or day >= best[0]:
            best = (day, f.parent)
    return best[1] if best else None


def record_text(folder, end):
    out = []
    for name in ("summary", "meta", "tearsheet", "costs", "folds", "trials"):
        f = folder / f"{name}.json"
        if not f.exists():
            continue
        data = json.loads(f.read_text())
        if name == "tearsheet":
            data = {
                "first_years": data["periods"].get("oos"),
                "calendar_years": data["tables"].get("calendar_years"),
                "costs": data.get("costs"),
                "trades": data.get("trades"),
                "folds": data.get("folds"),
            }
            first = data["first_years"]
            if first and first.get("end") and int(first["end"][:4]) > end.year:
                raise SystemExit(f"{folder}: the first block runs past the first years")
        if name == "trials" and isinstance(data, dict):
            data = {k: v for k, v in data.items() if k != "trials"}
        out.append(
            f"### record {name} ({folder.parent.name})\n" + json.dumps(clean(data, end), indent=0)
        )
    return out


def knowledge():
    data = yaml.safe_load((ROOT / "docs/research/knowledge_base.yaml").read_text())
    entries = data if isinstance(data, list) else data["entries"]
    return {e["id"]: e for e in entries}


def looks(member, registry, reads):
    """Looks in the register before the locked read, by purpose; no figure."""
    opened = min(
        (r["timestamp"] for r in reads if r["id"] == member and r["kind"] == "locked"), default=None
    )
    mine = [
        r
        for r in registry
        if r["candidate"] == member and (opened is None or r["timestamp"] < opened)
    ]
    count = {}
    for r in mine:
        count[r["purpose"]] = count.get(r["purpose"], 0) + 1
    first = min((r["timestamp"] for r in mine), default=None)
    return {
        "later_years_opened": opened,
        "looks_before": len(mine),
        "by_purpose": count,
        "first_look": first,
    }


def member_text(member, spec, kb, registry, reads):
    record = newest_record(member)
    end = spec.get("first_end")
    if end is None:
        end = dt.date.fromisoformat(json.loads((record / "summary.json").read_text())["period"][1])
    out = [
        f"## member {member}; first years end {end}",
        "### register\n" + json.dumps(looks(member, registry, reads)),
    ]
    plan = NEXT / f"prereg/{member}.md"
    if plan.exists():
        out.append("### frozen plan, other rules cut\n" + cut_plan(plan.read_text(), member, end))
    if member in kb:
        safe = {k: kb[member][k] for k in SAFE_KB if k in kb[member]}
        out.append(
            "### knowledge base, safe fields\n"
            + yaml.safe_dump(safe, sort_keys=False, allow_unicode=True)
        )
    result = NEXT / f"results/{member}/result.json"
    if result.exists():
        data = json.loads(result.read_text())
        if member in PARTS:
            data = {k: data[k] for k in PARTS[member]}
        elif data.get("stage", "development") not in ("development", "dev"):
            raise SystemExit(f"{member}: result.json is no development file")
        out.append("### development result\n" + json.dumps(clean(data, end), indent=0))
    notes = NEXT / f"results/{member}/DEV_NOTES.md"
    if notes.exists():
        out.append(
            "### development notes, cut\n" + cut_plan(cut_doc(notes.read_text(), end), member, end)
        )
    page = NEXT / f"results/{member}/RESULT.md"
    if page.exists():
        out.append(
            "### result page, only what names the first years\n" + cut_result(page.read_text(), end)
        )
    if record:
        out += record_text(record, end)
    for doc in spec.get("docs", []):
        text = (ROOT / doc).read_text()
        stop = spec.get("stop_at")
        if stop and stop in text:
            text = text.split(stop)[0]
        if doc.endswith(".yaml"):
            kept = card_text(ROOT / doc, end) if "/ideas/" in doc else cut_doc(text, end)
        else:
            kept = cut_plan(cut_doc(text, end), member, end)
        out.append(f"### {doc}, cut\n{kept}")
    if spec.get("section"):
        text = (ROOT / "docs/STRATEGIES.md").read_text()
        part = text.split("\n" + spec["section"], 1)[1]
        out.append(
            "### docs/STRATEGIES.md, its section, cut\n"
            + cut_plan(cut_design(re.split(r"\n## ", part)[0], end), member, end)
        )
        known = yaml.safe_load((ROOT / "config/strategies.yaml").read_text())
        own = next((x for x in known["strategies"] if x.get("id") == member), None)
        if own:
            own.pop("status", None)
            out.append("### config/strategies.yaml\n" + yaml.safe_dump(own, sort_keys=False))
    for conf in spec.get("config", []):
        out.append(
            f"### {conf}, cut\n"
            + "\n".join(
                x for x in (ROOT / conf).read_text().splitlines() if not LATER_WORD.search(x)
            )
        )
    return "\n\n".join(out), end


def numbers(obj, key=""):
    """Every number in a block with its key."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from numbers(v, f"{key}.{k}")
    elif isinstance(obj, list):
        for v in obj:
            yield from numbers(v, key)
    elif isinstance(obj, float):
        yield key, obj


def leaks(member, text):
    """Later figures of the member that stand in its file, at four or more digits of value."""
    found = []
    blocks = []
    record = newest_record(member)
    if record:
        blocks.append(
            ("holdout", json.loads((record / "summary.json").read_text()).get("holdout") or {})
        )
        sheet = record / "tearsheet.json"
        if sheet.exists():
            blocks.append(("sheet", json.loads(sheet.read_text())["periods"].get("holdout") or {}))
    for name in ("result_locked", "locked", "result_replication"):
        f = NEXT / f"results/{member}/{name}.json"
        if f.exists() and name != "result_replication":
            data = json.loads(f.read_text())
            blocks.append(
                (
                    name,
                    {k: data[k] for k in data if re.search("headline|against|alpha|rows|books", k)},
                )
            )
    have = {x.lstrip("-") for x in re.findall(r"-?\d+\.\d+", text)}
    for name, block in blocks:
        for key, value in numbers(block):
            full = f"{abs(value):.10f}".rstrip("0")
            digits = full.replace(".", "").lstrip("0")
            if len(digits) < 5:
                continue
            if str(abs(value)) in have:
                found.append((name, key, value))
    return found


def main(out):
    spec = yaml.safe_load((HERE / "r11_sources.yaml").read_text())
    table = {**spec["members"], **spec["old"]}
    kb = knowledge()
    registry = list(csv.DictReader((NEXT / "registry.csv").open()))
    reads = list(csv.DictReader((NEXT / "locked_reads.csv").open()))
    folder = Path(out)
    folder.mkdir(parents=True, exist_ok=True)
    bad = 0
    for row in csv.DictReader(ROWS.open()):
        texts = [f"# row {row['row']} | {row['family']} | {row['market']} | {row['note']}"]
        for part in row["joined"].split(";"):
            member = part.split(":")[0]
            text, _ = member_text(member, table.get(member, {}), kb, registry, reads)
            hits = leaks(member, text)
            bad += len(hits)
            # names of the keys only: the figures themselves stay hidden
            print(
                f"{row['row']:22s} {part:36s} {len(text):7d} signs, later figures: {len(hits)} "
                f"{sorted({f'{a}{b}' for a, b, _ in hits})[:6]}"
            )
            texts.append(text)
        (folder / f"{row['row']}.txt").write_text("\n\n".join(texts))
    print(f"later figures found in all files: {bad}")


if __name__ == "__main__":
    main(sys.argv[1])
