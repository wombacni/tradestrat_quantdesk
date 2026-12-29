"""Which strategies are Passed, "worth a live paper trade" (PROTOCOL.md, amendment A17).

``config/passed.yaml`` is the one place where the word is given. P1, P5 and P6 are answered there by
hand, each with a source; P2 to P4 are read here from the committed records, and
``tests/test_passed.py`` fails when an entry no longer meets them or a record that meets them is in
neither list. Nothing is computed from returns: every figure stands in the record.

    python -m quantdesk.passed      # the table of all records against P2, P3 and P4
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "config" / "passed.yaml"
CONDITIONS = ("P1", "P2", "P3", "P4", "P5", "P6")


@lru_cache(maxsize=4)
def config(path: Path = CONFIG) -> dict:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def entries() -> dict[str, dict]:
    """``{id: entry}`` of the strategies that are Passed."""
    return config()["passed"]


def note() -> str:
    """What the word means and what it does not, for the site."""
    return config()["note"]


def for_site(sid: str) -> dict | None:
    """What the site shows beside the word, or None for a strategy that is not Passed."""
    e = entries().get(sid)
    if e is None:
        return None
    return {"since": str(e["since"]), "part": e.get("part"), "weak": e["weak"],
            "paper": e.get("paper"), "note": note()}


# ------------------------------------------------------------------ P2 to P4 from the record
def _json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def benchmark_lead(folder: Path) -> tuple[float | None, float | None]:
    """Sharpe ratio minus the benchmark's, ``(earlier, later)`` years, both above T-bills. None
    where the record does not hold the benchmark's figure."""
    s = _json(folder / "summary.json")
    own = s.get("excess_sharpe"), (s.get("holdout") or {}).get("excess_sharpe")
    given = [(s.get("against_benchmark") or {}).get(k) for k in ("development", "locked")]
    stats = _json(folder / "meta.json").get("statistics") or {}
    periods = _json(folder / "tearsheet.json").get("periods") or {}
    out = []
    for mine, diff, a, b in zip(own, given, ("headline", "holdout"), ("oos", "holdout"),
                                strict=True):
        if isinstance((diff or {}).get("sharpe_difference"), float):
            out.append(diff["sharpe_difference"])
            continue
        bench = (stats.get(a) or {}).get("benchmark_excess_sharpe")
        if bench is None:
            bench = ((periods.get(b) or {}).get("benchmark") or {}).get("sharpe_excess")
        out.append(None if bench is None or mine is None else mine - bench)
    return out[0], out[1]


def _all(*checks: bool | None) -> bool | None:
    """False if one is missed, None if one cannot be read from the record, else True."""
    return False if False in checks else None if None in checks else True


def _above(value: float | None, limit: float = 0.0, *, equal: bool = False) -> bool | None:
    return None if value is None else value >= limit if equal else value > limit


def checks(summary: dict, folder: Path) -> dict[str, bool | None]:
    """P2, P3 and P4 of one record: met, missed, or None where the record does not say."""
    rule, later = config()["rule"], summary.get("holdout") or {}
    a, b = summary.get("excess_sharpe"), later.get("excess_sharpe")
    if a is None or b is None:           # no later years kept apart
        return {"P2": False, "P3": False, "P4": False}
    # the figure at double costs is a Sharpe ratio only where that is the record's metric
    dear = later.get("double_cost") if summary["metric"] == "sharpe" else None
    if summary.get("benchmark") is None:  # T-bills are the yardstick
        p4 = a > 0 and b > 0
    else:
        lead = benchmark_lead(folder)
        p4 = _all(_above(summary.get("alpha_ann")), _above(later.get("alpha_ann")),
                  *(_above(x, equal=True) for x in lead))
    return {"P2": a > 0 and b > 0 and b >= rule["kept"] * a,
            "P3": _all(_above(b, rule["later_sharpe"], equal=True),
                       _above(dear, rule["later_sharpe_double_cost"], equal=True)),
            "P4": p4}


MISSED = {
    "P2": "It did not earn after costs in both the years it was built on and later years kept "
          "apart, or the later years were less than half as good.",
    "P3": "The later years were too weak for a paper trade.",
    "P4": "It did not beat its yardstick both before and later.",
}


def why_not(summary: dict, folder: Path) -> str | None:
    """One sentence for a strategy that is not Passed: the reason of the file, else the first
    condition its own figures miss. None where it is Passed."""
    if summary["id"] in entries():
        return None
    listed = config()["not_passed"].get(summary["id"])
    if listed:
        return listed["why"]
    got = checks(summary, folder)
    return next((MISSED[k] for k in ("P2", "P3", "P4") if got[k] is False),
                "It is not in the list of Passed strategies.")


def records(snap_dir: Path = ROOT / "history" / "snapshots") -> dict[str, dict]:
    """``{id: {"summary", "folder", "checks"}}`` of every strategy record, the latest run each."""
    from . import lab  # lab itself reads this module

    out = {}
    for sid, runs in lab.scan_runs(snap_dir).items():
        s, folder = runs[-1]["summary"], runs[-1]["folder"]
        out[sid] = {"summary": s, "folder": folder, "checks": checks(s, folder)}
    return out


def main() -> None:
    word = {True: "yes", False: "no", None: "?"}
    lists = config()
    rows = sorted(records().items(), key=lambda x: -(
        (x[1]["summary"].get("holdout") or {}).get("excess_sharpe") or -9))
    print(f"{'record':34} {'before':>6} {'later':>6} {'2x':>6}  P2  P3  P4  word")
    for sid, r in rows:
        s, h = r["summary"], r["summary"].get("holdout") or {}
        figs = [s.get("excess_sharpe"), h.get("excess_sharpe"), h.get("double_cost")]
        said = "Passed" if sid in lists["passed"] else ", ".join(
            (lists["not_passed"].get(sid) or {}).get("missed", []))
        print(f"{sid:34} " + " ".join("     -" if f is None else f"{f:6.2f}" for f in figs) + "  "
              + " ".join(f"{word[r['checks'][k]]:3}" for k in ("P2", "P3", "P4")) + f" {said}")


if __name__ == "__main__":
    main()
