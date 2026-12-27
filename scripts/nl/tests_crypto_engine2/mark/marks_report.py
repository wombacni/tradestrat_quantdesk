"""What the owner's marks say about recognition. Never used for anything about money.

    python scripts/nl/tests_crypto_engine2/mark/marks_report.py [marks_2026-12-27.json]

Without a name the newest ``marks_*.json`` beside the viewer is read. Printed: his precision for
the second version's calls by kind and for the first version's rejected ones, what he sees where
the engine saw nothing, how far he and the first readings agree, and the conditions that separate
his "real" from his "not" best.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_crypto_engine2.audit.judge import wilson  # noqa: E402
from tests_crypto_engine2.mark.build import FOLDER  # noqa: E402

AS = {"clean": "real", "borderline": "borderline", "not": "not"}


def joined(marks: dict, key: dict) -> pd.DataFrame:
    if marks["set"] != key["set"]:
        raise SystemExit("these marks belong to another set of charts")
    rows = []
    for m in marks["marks"]:
        h = key["charts"][m["id"]]
        rows.append({k: v for k, v in h.items() if k != "items"} | {
            "id": m["id"], "mark": m["mark"], "first": m.get("first", m["mark"]),
            "other_name": m.get("name") or "", "note": m.get("note") or "",
            "seconds": m.get("seconds"), "items": h.get("items")})
    return pd.DataFrame(rows)


def by_kind(f: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name, own in [*f.groupby("name"), ("all", f)]:
        n, k = len(own), int((own["mark"] == "real").sum())
        lo, hi = wilson(k, n)
        rows.append({"kind": name, "marked": n, "real": k,
                     "borderline": int((own["mark"] == "borderline").sum()),
                     "not": int((own["mark"] == "not").sum()), "precision": k / n, "low": lo,
                     "high": hi, "other name": int((own["other_name"] != "").sum())})
    return pd.DataFrame(rows).set_index("kind").round(2)


def kappa(a: pd.Series, b: pd.Series) -> float:
    """Agreement beyond chance on "real or not real"."""
    a, b = a.eq("real"), b.eq("real")
    same, chance = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float((same - chance) / (1 - chance)) if chance < 1 else np.nan


def separating(f: pd.DataFrame, least: int = 8) -> pd.DataFrame:
    """For each condition: how often met and how well (0 to 1) in his "real" and in his "not"."""
    rows = [{"mark": r.mark, "condition": k, "met": met, "grade": np.nan if g is None else g}
            for r in f.itertuples() if isinstance(r.items, list) and r.mark != "borderline"
            for k, met, open_, _, _, g in r.items if not open_]
    if not rows:
        return pd.DataFrame()
    g = pd.DataFrame(rows).groupby(["condition", "mark"])[["met", "grade"]].agg(["mean", "size"])
    g.columns = [f"{a}_{b}" for a, b in g.columns]
    t = g[["met_mean", "grade_mean", "met_size"]].unstack()
    if not {("met_size", "real"), ("met_size", "not")} <= set(t.columns):
        return pd.DataFrame()
    t = t[(t["met_size"].fillna(0) >= least).all(axis=1)]
    out = pd.DataFrame({
        "met in real": t["met_mean"]["real"], "met in not": t["met_mean"]["not"],
        "grade in real": t["grade_mean"]["real"], "grade in not": t["grade_mean"]["not"],
        "charts": t["met_size"].sum(axis=1).astype(int)})
    out["difference"] = (out["met in real"] - out["met in not"]) + (
        out["grade in real"] - out["grade in not"]).fillna(0)
    return out.sort_values("difference", ascending=False).round(2)


def report(marks: dict, key: dict) -> None:
    f = joined(marks, key)
    print(f"{len(f)} of {len(key['charts'])} charts marked;",
          f"median {f['seconds'].median():.0f} seconds a chart;",
          f"{(f['first'] != f['mark']).sum()} marks changed after the checklist was seen")
    for source, title in (("v2", "Second version, complete patterns: is it there?"),
                          ("v2 forming", "Second version, forming patterns"),
                          ("v1", "First version, signals the first audit rejected")):
        own = f[f["source"] == source]
        if len(own):
            print(f"\n{title}\n{by_kind(own).to_string()}")
    none = f[f["source"] == "none"]
    if len(none):
        k = int((none["mark"] == "real").sum())
        lo, hi = wilson(k, len(none))
        print(f"\nThe engine saw nothing: {k} of {len(none)} hold a real pattern for him "
              f"({k / len(none):.0%}, {lo:.0%} to {hi:.0%}), "
              f"{(none['mark'] == 'borderline').sum()} a borderline one")
        seen = none.loc[none["mark"] != "not", "other_name"].replace("", "no name given")
        if len(seen):
            print(seen.value_counts().to_string())
    if "eye" in f:
        g = f[f["eye"].notna()].assign(reader=lambda x: x["eye"].map(AS))
        if len(g):
            print("\nHis marks (rows) against the earlier readings by the agents")
            print(pd.crosstab(g["mark"], g["reader"]).to_string())
            print(f"same verdict {(g['mark'] == g['reader']).mean():.0%}, "
                  f"kappa on real or not {kappa(g['mark'], g['reader']):.2f}")
    named = f[(f["other_name"] != "") & (f["source"] != "none")]
    if len(named):
        print("\nAnother name than the engine's")
        print(named.groupby(["name", "other_name"]).size().to_string())
    t = separating(f[f["source"].isin(["v1", "v2"])])
    if len(t):
        print("\nConditions that separate his 'real' from his 'not' best (first ten)")
        print(t.head(10).to_string())
        print("\nConditions that do not help or point the wrong way (last five)")
        print(t.tail(5).to_string())
    notes = f[f["note"] != ""]
    if len(notes):
        print("\nNotes")
        for r in notes.itertuples():
            print(f"  {r.id} {r.source} {getattr(r, 'name', '')} [{r.mark}] {r.note}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        path = Path(sys.argv[1])
    else:
        found = sorted(FOLDER.glob("marks_*.json"), key=lambda q: q.stat().st_mtime)
        if not found:
            raise SystemExit(f"no marks_*.json in {FOLDER}")
        path = found[-1]
    print(path)
    report(json.loads(path.read_text()), json.loads((FOLDER / "key.json").read_text()))
