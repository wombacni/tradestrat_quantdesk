"""What the owner's marks say about recognition. Never used for anything about money.

    python scripts/nl/tests_crypto_engine2/mark/marks_report.py [marks_2026-12-27.json]
    python scripts/nl/tests_crypto_engine2/mark/marks_report.py <mark2/marks2_...json> [--outcomes]

Without a name the newest ``marks_*.json`` of the first round is read; the key is taken from the
folder of the marks. ``--outcomes`` (second round) looks up what came after each chart and compares
his forecast with the engine's reading: only once the plan of stage 2 is frozen. Printed: his
precision for the second version's calls by kind and for the first version's rejected ones, what
he sees where the engine saw nothing, how far he and the first readings agree, whether the
engine's quality says what he says, whether his marks changed on the way, and the conditions that
separate his "real" from his "not" best.

Two figures are kept apart. *real*: he sees a pattern there. *right*: and the engine's name for it
is right. A corrected name is a pattern found and a name missed.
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


# mirror images share their rules and are read together where single kinds are too few
PAIRS = {"head and shoulders": ("head_shoulders", "inverse_head_shoulders"),
         "double": ("double_top", "double_bottom"), "triple": ("triple_top", "triple_bottom"),
         "ascending, descending triangle": ("ascending_triangle", "descending_triangle"),
         "symmetrical triangle": ("symmetrical_triangle",),
         "wedges": ("falling_wedge", "rising_wedge"), "channels": ("channel_up", "channel_down"),
         "rectangle": ("rectangle",), "flags": ("flag", "bear_flag"), "pennant": ("pennant",),
         "bowls": ("cup", "rounding_bottom")}


def share(k: int, n: int) -> str:
    lo, hi = wilson(k, n)
    return f"{k} of {n} = {k / n:.0%} ({lo:.0%} to {hi:.0%})" if n else "none"


def joined(marks: dict, key: dict) -> pd.DataFrame:
    if marks["set"] != key["set"]:
        raise SystemExit("these marks belong to another set of charts")
    rows = []
    place = {k: n for n, k in enumerate(key["charts"])}
    for m in marks["marks"]:
        if "mark" not in m:                                    # only the direction was given
            continue
        h = key["charts"][m["id"]]
        rows.append({k: v for k, v in h.items() if k != "items"} | {
            "id": m["id"], "place": place[m["id"]], "mark": m["mark"],
            "first": m.get("first", m["mark"]), "saw": bool(m.get("saw_list_before")),
            "right": m["mark"] == "real" and not m.get("name"),
            "other_name": m.get("name") or "", "note": m.get("note") or "",
            "seconds": m.get("seconds"), "items": h.get("items")})
    return pd.DataFrame(rows)


def by_kind(f: pd.DataFrame) -> pd.DataFrame:
    rows = []
    pairs = [(k, f[f["name"].isin(v)]) for k, v in PAIRS.items() if len(v) > 1]
    for name, own in [*f.groupby("name"), *(q for q in pairs if len(q[1])), ("all", f)]:
        n, k = len(own), int((own["mark"] == "real").sum())
        lo, hi = wilson(k, n)
        rows.append({"kind": name, "marked": n, "real": k,
                     "borderline": int((own["mark"] == "borderline").sum()),
                     "not": int((own["mark"] == "not").sum()), "precision": k / n, "low": lo,
                     "high": hi, "other name": int((own["other_name"] != "").sum()),
                     "right": int(own["right"].sum()), "right share": own["right"].mean()})
    return pd.DataFrame(rows).set_index("kind").round(2)


def kappa(a: pd.Series, b: pd.Series) -> float:
    """Agreement beyond chance on "real or not real"."""
    a, b = a.eq("real"), b.eq("real")
    same, chance = (a == b).mean(), a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return float((same - chance) / (1 - chance)) if chance < 1 else np.nan


def calibration(f: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """(his marks by the engine's quality, chance that a real one has more points than another)."""
    f = f[f["quality"].notna()]
    band = pd.cut(f["quality"], [0, 70, 78, 82, 86, 90, 100])
    t = f.groupby(band, observed=True).agg(
        n=("id", "size"), real=("mark", lambda x: (x == "real").mean()), right=("right", "mean"),
        no=("mark", lambda x: (x == "not").mean())).round(2)
    a, b = (f.loc[(f["mark"] == "real") == w, "quality"].to_numpy() for w in (True, False))
    more = (a[:, None] > b[None, :]).mean() + 0.5 * (a[:, None] == b[None, :]).mean()
    return t, float(more) if len(a) and len(b) else np.nan


def on_the_way(f: pd.DataFrame, parts: int = 4) -> pd.DataFrame:
    """Marks by the place of the chart in the row, for each origin: do they change?"""
    q = pd.cut(f["place"], parts, labels=range(1, parts + 1))
    return f.groupby(["source", q], observed=True).agg(
        n=("id", "size"), real=("mark", lambda x: (x == "real").mean()),
        no=("mark", lambda x: (x == "not").mean()), seconds=("seconds", "median"),
        notes=("note", lambda x: (x != "").sum())).round(2)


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


def steadiness(marks: dict, key: dict) -> dict:
    """The charts that came twice: how often did he say the same?"""
    m, out = {x["id"]: x for x in marks["marks"]}, []
    for k, h in key["charts"].items():
        a, b = m.get(h.get("again") or ""), m.get(k)
        if a and b and "mark" in a and "mark" in b:
            out.append((a["mark"] == b["mark"], {a["mark"], b["mark"]} == {"real", "not"},
                        a.get("way_first"), b.get("way_first")))
    both = [(x, y) for *_, x, y in out if {x, y} <= {"up", "down"}]
    return {"twice": len(out), "same mark": sum(q[0] for q in out),
            "real against not": sum(q[1] for q in out), "direction twice": len(both),
            "same direction": sum(x == y for x, y in both)}


def views(marks: dict, key: dict) -> pd.DataFrame:
    """His expectation, given before he saw the engine's, beside the engine's own readings. Every
    chart once; ``his``, ``books``, ``gauge``: 1 up, -1 down, 0 none."""
    side, rows = {"up": 1, "down": -1}, []
    for m in marks["marks"]:
        h = key["charts"][m["id"]]
        if h.get("again") or m.get("way_saw_engine"):
            continue
        c = h.get("context") or {}
        g = c.get("gauge")
        rows.append({"id": m["id"], "source": h["source"], "size": h["size"], "i": h["i"],
                     "t": h["t"], "broken": h["source"] in ("v1", "v2"), "side": h.get("side", 0),
                     "his": side.get(m.get("way_first"), 0), "books": c.get("expects") or 0,
                     "gauge": 0 if g is None or abs(g) < 20 else int(np.sign(g))})
    return pd.DataFrame(rows)


def outcomes(f: pd.DataFrame) -> pd.DataFrame:
    """Which came first after the chart: two usual ranges up (1) or down (0)? Neither: a half."""
    from tests_crypto_engine2 import coins as ck
    from tests_crypto_engine2.direction import first_way

    first = []
    for r in f.itertuples():
        a, s = ck.piece_at(r.size, r.i, r.t)
        first.append(first_way(s)[r.t - a])
    f, rows = f.assign(first=first), []
    for who in ("his", "books", "gauge"):
        for word, own in (("all charts", f), ("not broken yet", f[~f["broken"]]),
                          ("those with his view", f[f["his"] != 0])):
            own = own[(own[who] != 0) & own["first"].notna()]
            hit = np.where(own[who] > 0, own["first"], 1 - own["first"])
            n = len(own)
            rows.append({"who": who, "charts": word, "n": n, "right": hit.mean() if n else np.nan,
                         "error": hit.std() / np.sqrt(n) if n else np.nan})
    return pd.DataFrame(rows)


def report(marks: dict, key: dict, later: bool = False) -> None:
    again = {k for k, h in key["charts"].items() if h.get("again")}
    f = joined(marks, key)
    f = f[~f["id"].isin(again)].reset_index(drop=True)
    print(f"{len(f)} of {len(key['charts'])} charts marked;",
          f"median {f['seconds'].median():.0f} seconds a chart;",
          f"{(f['first'] != f['mark']).sum()} marks changed after the first click,",
          f"{f['saw'].sum()} given with the checklist open")
    for source, title in (("v2", "Second version, complete patterns: is it there?"),
                          ("v2 forming", "Second version, forming patterns"),
                          ("v1", "First version, signals the first audit rejected")):
        own = f[f["source"] == source]
        if len(own):
            print(f"\n{title}\n{by_kind(own).to_string()}")
            print("a pattern:", share(int((own["mark"] == "real").sum()), len(own)),
                  "| under the engine's name:", share(int(own["right"].sum()), len(own)))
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
    for title, own in (("second version", f[f["source"] == "v2"]),
                       ("both versions", f[f["source"].isin(["v1", "v2"])])):
        if len(own) > 10 and "quality" in own and own["quality"].notna().any():
            t, more = calibration(own)
            print(f"\nHis marks by the engine's quality, {title} (a real one has more points in "
                  f"{more:.0%} of pairs; 50% is chance)\n{t.to_string()}")
    print("\nBy place in the row (quarters)")
    print(on_the_way(f).to_string())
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
    if again:
        print("\nCharts that came twice:", steadiness(marks, key))
        v = views(marks, key)
        both = v[(v["his"] != 0) & (v["books"] != 0)]
        print(f"A view on the direction for {(v['his'] != 0).sum()} of {len(v)} charts; the books' "
              f"side in {share(int((both['his'] == both['books']).sum()), len(both))}")
        if "sort" in f:
            print(by_kind(f[f["source"] == "v2"].assign(name=lambda x: x["sort"])).to_string())
        if later:
            print(outcomes(v).round(3).to_string())
    notes = f[f["note"] != ""]
    if len(notes):
        print("\nNotes")
        for r in notes.itertuples():
            print(f"  {r.id} {r.source} {getattr(r, 'name', '')} [{r.mark}] {r.note}")


if __name__ == "__main__":
    named = [a for a in sys.argv[1:] if not a.startswith("--")]
    if named:
        path = Path(named[0])
    else:
        found = sorted(FOLDER.glob("marks_*.json"), key=lambda q: q.stat().st_mtime)
        if not found:
            raise SystemExit(f"no marks_*.json in {FOLDER}")
        path = found[-1]
    print(path)
    beside = path.parent if (path.parent / "key.json").exists() else FOLDER
    report(json.loads(path.read_text()), json.loads((beside / "key.json").read_text()),
           "--outcomes" in sys.argv)
