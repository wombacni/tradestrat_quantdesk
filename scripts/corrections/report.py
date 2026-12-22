"""Fill the before/after tables of the correction run from the written records.

    python scripts/corrections/report.py

Reads ``history/snapshots/local-2026-12-22/*/summary.json`` and replaces the text between the
``<!-- T:... -->`` markers in docs/research/next-level/corrections.md and docs/STRATEGIES.md. No
figure in those tables is typed by hand.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from quantdesk import evidence as ev  # noqa: E402

DOCS = (ROOT / "docs/research/next-level/corrections.md", ROOT / "docs/STRATEGIES.md")
LABEL = {"pass": "passed", "inconclusive": "not proven", "no_edge": "no edge",
         "lags_benchmark": "trails benchmark", "loses": "loses"}


def f(x, nd: int = 2) -> str:
    return "n/a" if x is None else f"{x:.{nd}f}".replace("-", "\u2212")


def load() -> list[dict]:
    rows = [json.loads(p.read_text()) for p in sorted((ev.SNAP / ev.RUN).glob("*/summary.json"))]
    order = {"improve": 0, "hold": 1, "retire": 2}
    return sorted(rows, key=lambda s: (order[s["audit"]["verdict"]], s["id"]))


def sync_audit() -> None:
    """Copy the advice of config/audit_verdicts.yaml into the records (the wording may change
    without a rerun)."""
    for p in sorted((ev.SNAP / ev.RUN).glob("*/summary.json")):
        s = json.loads(p.read_text())
        aud = {"date": ev.RUN_DATE, **ev.audit_verdict(s["id"])}
        if s["audit"] == aud:
            continue
        s["audit"] = aud
        p.write_text(json.dumps(s, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
        t = p.parent / "tearsheet.json"
        if t.exists():
            x = json.loads(t.read_text())
            x["info"]["audit"] = aud
            t.write_text(json.dumps(x, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
        print("advice updated:", s["id"])


def metric(s: dict) -> str:
    return "IR" if s["metric"] == "information_ratio" else "SR"


def main_table(rows: list[dict]) -> str:
    out = ["| Strategy | Published before | Corrected headline [95%] | At double cost | "
           "2022 on (ORB, qm: 2024 on) | Same-close fill, impossible | Deflated Sharpe | "
           "Alpha a year (t) | Total-return Sharpe | Test result | Audit |", "|" + "---|" * 11]
    for s in rows:
        o, h, u = s["supersedes"], s["holdout"] or {}, s["upper_bound"] or {}
        old = "new record" if not o else (
            f"{f(o['point'])} ({'IR' if o['metric'] == 'information_ratio' else 'SR'})")
        name = f"`{s['id']}`" + (" (in sample)" if s["in_sample"] else "")
        out.append(
            f"| {name} | {old} | **{f(s['point'])}** [{f(s['lo'])}, {f(s['hi'])}] ({metric(s)}) | "
            f"{f(s['double_cost'])} | {f(h.get('point'))} | {f(u.get('point'))} | "
            f"{f(s['deflated_sharpe'])} | {f(100 * s['alpha_ann'], 1)}% ({f(s['alpha_t'], 1)}) | "
            f"{f(s['total_sharpe'])} | {LABEL[s['verdict']]} | {s['audit']['verdict']} |")
    return "\n".join(out)


def overlay_table(rows: list[dict]) -> str:
    out = ["| Overlay | Published before | Corrected Sharpe | Unchanged strategy, same days | "
           "Difference [95%] | 2022 on | Unchanged, 2022 on | Test result |", "|" + "---|" * 8]
    for s in sorted(rows, key=lambda s: s["id"]):
        b = s["against_base"]
        out.append(f"| `{s['id']}` | {f(s['supersedes']['point'])} | **{f(s['point'])}** | "
                   f"{f(b['base_sharpe'])} | {f(b['diff'])} "
                   f"[{f(b['diff_lo'])}, {f(b['diff_hi'])}] | "
                   f"{f(s['holdout']['point'])} | {f(b['holdout_base_sharpe'])} | "
                   f"{LABEL[s['verdict']]} |")
    return "\n".join(out)


def why_table(rows: list[dict]) -> str:
    out = ["| Strategy | What was corrected | Daily file |", "|---|---|---|"]
    out += [f"| `{s['id']}` | {s['correction']} | {'yes' if s['daily_file'] else 'withheld'} |"
            for s in sorted(rows, key=lambda s: s["id"])]
    return "\n".join(out)


def main() -> None:
    sync_audit()
    rows = load()
    single = [s for s in rows if "__ov_" not in s["id"]]
    over = [s for s in rows if "__ov_" in s["id"]]
    parts = {"main": main_table(single), "overlays": overlay_table(over), "why": why_table(single)}
    for doc in DOCS:
        text = doc.read_text()
        for k, v in parts.items():
            text = re.sub(rf"<!-- T:{k} -->.*?<!-- /T -->",
                          lambda _, k=k, v=v: f"<!-- T:{k} -->\n{v}\n<!-- /T -->", text, flags=re.S)
        doc.write_text(text)
        print("filled", doc.relative_to(ROOT))
    print(len(single), "strategies,", len(over), "overlays; passed:",
          [s["id"] for s in rows if s["verdict"] == "pass"])


if __name__ == "__main__":
    main()
