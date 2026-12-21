"""CI gate for changes to the forward paper book (docs/PAPER_WORKFLOW.md).

For every book of ``config/paper.yaml`` whose config hash differs from the one on the base branch
(or that is new) the pull request must

1. bump ``version`` (higher than the base version),
2. point ``record`` to a research record that exists (``meta.json`` in the snapshot folder),
3. carry the record's parameters: for the momentum books the COMPLETE composed set of the record
   (``quantdesk.paper_books.compose_research_params``: base params + strategy base + design
   answers, overridden by the frozen choice), plus the signal definition; for the reversal book the
   universe and costs; for the core book the pre-registered scheme,
4. change ``CHANGELOG.md``,

and a pull request that edits ``history/paper/approved.json`` (the owner agreed in chat, written
with ``python -m quantdesk.paper approve``) must leave every entry it changes equal to the version
and hash of this config, name who agreed, and log it in ``versions.csv``.

    python scripts/check_paper_change.py --base-ref origin/main
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from quantdesk import paper as P  # noqa: E402
from quantdesk import paper_books as PB  # noqa: E402

APPROVED = "history/paper/approved.json"
VERSIONS = "history/paper/versions.csv"


def expected_rotation(bcfg: dict, root: Path) -> dict:
    """Keys a momentum book must carry, from its record."""
    rcfg = yaml.safe_load((root / "config/research/momentum_rotation.yaml").read_text())
    record = bcfg["record"]
    q = PB.compose_research_params(record, rcfg, root=root / "history" / "snapshots")
    exp = PB.paper_params(q)
    sd = rcfg["signals"][q["signal"]]
    return {"keys": exp, "signal_def": sd}


def check_book(book: str, head: dict, base: dict | None, root: Path = ROOT) -> list[str]:
    errs: list[str] = []
    b = head["books"][book]
    if base is not None and book in base["books"]:
        # a base block without a version predates the gate (generation 1): it counts as version 0
        bv = int(base["books"][book].get("version", 0))
        if int(b["version"]) <= bv:
            errs.append(f"{book}: the block changed but version is still {b['version']}; "
                        f"bump it above {bv}")
    rcfg = yaml.safe_load((root / "config/research/momentum_rotation.yaml").read_text())
    meta_p = root / "history" / "snapshots" / rcfg["run"] / b["record"] / "meta.json"
    if not meta_p.exists():
        errs.append(f"{book}: record {b['record']!r} not found ({meta_p.relative_to(root)})")
        return errs
    t = b["type"]
    if t in ("ndx_momentum", "rotation"):
        try:
            exp = expected_rotation(b, root)
        except (KeyError, ValueError) as exc:
            errs.append(f"{book}: cannot compose the record's parameters: {exc}")
            return errs
        for k, v in exp["keys"].items():
            if b.get(k) != v:
                errs.append(f"{book}: {k} is {b.get(k)!r} but the record {b['record']} has {v!r}")
        if b.get("signal_def") != exp["signal_def"]:
            errs.append(f"{book}: signal_def {b.get('signal_def')!r} differs from the research "
                        f"signal {exp['keys']['signal']!r}: {exp['signal_def']!r}")
        if t == "ndx_momentum":
            sd = exp["signal_def"]
            if b.get("lookback") != sd.get("lookback") or b.get("skip") != sd.get("skip"):
                errs.append(f"{book}: lookback/skip differ from signal {exp['keys']['signal']}")
    elif t == "etf_reversal":
        meta = json.loads(meta_p.read_text())
        if list(b["universe"]) != list(meta["universe"]):
            errs.append(f"{book}: universe differs from the record's {meta['universe']}")
        if {k: float(v) for k, v in b["cost_bps"].items()} != {
                k: float(v) for k, v in meta["costs_bps_per_side"].items()}:
            errs.append(f"{book}: cost_bps differ from the record's {meta['costs_bps_per_side']}")
    elif t == "portfolio":
        pcfg = yaml.safe_load((root / "config/research/portfolio.yaml").read_text())
        if b.get("scheme") != "P3" or pcfg["schemes"]["P3"]["members"] != ["mom_ndx", "mom_sp",
                                                                          "etf_rev"]:
            errs.append(f"{book}: scheme must be the pre-registered P3 (momentum + reversal)")
        if int(b["vol_window"]) != pcfg["rules"]["vol_window"] or \
                int(b["vol_min_obs"]) != pcfg["rules"]["vol_min_obs"]:
            errs.append(f"{book}: vol_window / vol_min_obs differ from the pre-registration")
        if float(b["cost_bps"]) != float(pcfg["rules"]["rebalance_cost_bp_per_unit"]):
            errs.append(f"{book}: cost_bps differs from the pre-registered rebalancing cost")
        for c in b["components"]:
            if c not in head["books"]:
                errs.append(f"{book}: component {c} is not a book")
    return errs


def check_approvals(head: dict, new: dict, old: dict, changed_files: list[str]) -> list[str]:
    """Entries of approved.json that this change adds or edits: they must be exactly what the
    config on this branch holds, so nothing else than the reviewed version can be switched on."""
    errs = []
    for book, a in new.items():
        if a == old.get(book):
            continue
        if book not in head["books"]:
            errs.append(f"{APPROVED}: {book} is not a book")
        elif a.get("hash") != P.book_hash(head, book) or \
                int(a.get("version", -1)) != int(head["books"][book]["version"]):
            errs.append(f"{APPROVED}: {book} does not match this config's version and hash; "
                        f"write it with `python -m quantdesk.paper approve`")
        elif not str(a.get("approved_by") or "").strip():
            errs.append(f"{APPROVED}: {book} does not say who agreed")
    if VERSIONS not in changed_files:
        errs.append(f"{APPROVED} changed but {VERSIONS} has no new line")
    return errs


def check(head: dict, base: dict | None, changed_files: list[str], root: Path = ROOT,
          approved: dict | None = None, approved_base: dict | None = None) -> list[str]:
    errs: list[str] = []
    if APPROVED in changed_files:
        errs += check_approvals(head, approved or {}, approved_base or {}, changed_files)
    changed = []
    for book in head["books"]:
        h = P.book_hash(head, book)
        if base is None or book not in base["books"] or P.book_hash(base, book) != h:
            changed.append(book)
    for book in changed:
        errs += check_book(book, head, base, root)
    if changed and "CHANGELOG.md" not in changed_files:
        errs.append(f"books changed ({', '.join(changed)}) but CHANGELOG.md has no new line")
    return errs


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, check=True, capture_output=True,
                          text=True).stdout


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-ref", default="origin/main")
    ap.add_argument("--config", default="config/paper.yaml")
    a = ap.parse_args(argv)
    head = yaml.safe_load((ROOT / a.config).read_text())
    try:
        base = yaml.safe_load(git("show", f"{a.base_ref}:{a.config}"))
    except subprocess.CalledProcessError:
        base = None
    changed_files = git("diff", "--name-only", f"{a.base_ref}...HEAD").split()
    p = ROOT / APPROVED
    approved = json.loads(p.read_text()) if p.exists() else {}
    try:
        approved_base = json.loads(git("show", f"{a.base_ref}:{APPROVED}"))
    except subprocess.CalledProcessError:
        approved_base = {}
    errs = check(head, base, changed_files, approved=approved, approved_base=approved_base)
    if errs:
        print("paper book change check FAILED:")
        for e in errs:
            print("  -", e)
        print("See docs/PAPER_WORKFLOW.md for the change pipeline.")
        return 1
    print("paper book change check passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
