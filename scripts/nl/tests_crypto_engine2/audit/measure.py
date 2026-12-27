"""Step 9: the tables of the audit, without a price.

    python scripts/nl/tests_crypto_engine2/audit/measure.py

``precision.csv``: the eye's verdicts by pattern with 95% intervals (Wilson), the checklist's share
of valid detections in all of the run's, and on the shuffled charts. ``by_probability.csv``: both
verdicts by the engine's probability in the bar before the signal, by size class, bar size, year.
``failures.csv``: what is wrong. ``names.csv``: how many names one break carries.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import judge  # noqa: E402
from tests_crypto_engine2.audit.data import (  # noqa: E402
    CANDLES,
    CHART,
    FOLDER,
    LEVELS,
    SEED,
    TWIN,
    Panel,
)

ORDER = (*CHART, *CANDLES, *LEVELS)


def reads(kind: str = "") -> pd.DataFrame:
    end = f"_{kind}" if kind else ""
    return pd.concat([pd.read_parquet(FOLDER / f"read_{s}{end}.parquet") for s in ("h4", "d1")],
                     ignore_index=True)


def precision(e: pd.DataFrame, real: pd.DataFrame, dealt: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for name in ORDER:
        o, r, d = (x[x["rule"] == name] for x in (e, real, dealt))
        n, k = len(o), int((o["eye"] == "valid").sum())
        a = k + int((o["eye"] == "borderline").sum())
        (lo, hi), (lo2, hi2) = judge.wilson(k, n), judge.wilson(a, n)
        rows.append({"rule": name, "looked_at": n, "valid": k, "borderline": a - k, "not": n - a,
                     "precision": k / n, "low": lo, "high": hi, "acceptable": a / n, "low2": lo2,
                     "high2": hi2, "all_detections": len(r),
                     "checklist_valid": (r["code"] == "valid").mean(),
                     "shuffled_detections": len(d) or np.nan,
                     "shuffled_valid": (d["code"] == "valid").mean() if len(d) else np.nan})
    return pd.DataFrame(rows)


def by_group(e: pd.DataFrame, real: pd.DataFrame) -> pd.DataFrame:
    """Chart patterns only. Probabilities differ by rule (a wedge is frequent, a cup rare), so the
    fifths are those of each rule and bar size."""
    out = []
    real = real[real["rule"].isin(CHART)].copy()
    e = e[e["rule"].isin(CHART)].copy()
    real["fifth"] = real.groupby(["rule", "size"])["p_before"].transform(
        lambda x: np.ceil(x.rank(pct=True) * 5))
    e = e.merge(real[["rule", "size", "t", "i", "fifth"]], on=["rule", "size", "t", "i"])
    for key in ("fifth", "cls", "size", "year"):
        for g, own in real.groupby(key):
            o = e[e[key] == g]
            k = int((o["eye"] == "valid").sum())
            # every rule counts the same, else the frequent ones speak alone
            each = own.groupby("rule")["code"].agg(lambda x: (x == "valid").mean())
            lo, hi = judge.wilson(k, len(o))
            out.append({"by": key, "group": g, "eye_n": len(o), "eye_valid": k / max(len(o), 1),
                        "low": lo, "high": hi, "checklist_n": len(own),
                        "checklist_valid": each.mean()})
    return pd.DataFrame(out)


def names(real: pd.DataFrame) -> pd.DataFrame:
    """Chart patterns that fire in the same bar and coin on the same side."""
    r = real[real["rule"].isin(CHART)]
    raw = []
    for s in ("h4", "d1"):
        p = Panel(s)
        for up in (True, False):
            own = [n for n in CHART if (n not in TWIN) == up]
            count = np.sum([p.hit(n) & p.get("use") for n in own], axis=0)
            raw.append({"size": s, "side": "up" if up else "down", "breaks": int((count > 0).sum()),
                        "one_name": float((count == 1).sum() / (count > 0).sum()),
                        "two": float((count == 2).sum() / (count > 0).sum()),
                        "three_or_more": float((count > 2).sum() / (count > 0).sum())})
    assert len(r)
    return pd.DataFrame(raw)


def boundaries(real: pd.DataFrame) -> dict:
    """How the first viewer drew shapes between two lines: from the first to the last touch only."""
    import json

    r = real[real["n"].notna()].sample(4000, random_state=SEED)
    share = []
    for q in r.itertuples():
        k = json.loads(q.anchors)
        for side in ("upper", "lower"):
            share.append((k[f"{side} end"] - k[f"{side} start"]) / q.n)
    share = np.array(share)
    return {"median_share_of_the_line_drawn": float(np.median(share)),
            "lines_drawn_over_less_than_60_percent": float((share < 0.6).mean())}


if __name__ == "__main__":
    e = judge.joined().dropna(subset=["eye"])
    real, dealt = reads(), reads("shuffled")
    t = precision(e, real, dealt)
    t.to_csv(FOLDER / "precision.csv", index=False)
    print(t.round(2).to_string())
    c = e[e["rule"].isin(CHART)]
    print("chart patterns", len(c), c["eye"].value_counts(normalize=True).round(3).to_dict(),
          "code valid -> eye", c[c["code"] == "valid"]["eye"].value_counts(normalize=True).round(3)
          .to_dict())
    g = by_group(e, real)
    g.to_csv(FOLDER / "by_probability.csv", index=False)
    print(g.round(3).to_string())
    f = pd.DataFrame([{"rule": n, "why": w, "count": k} for n, o in e.groupby("rule") for w, k in
                      Counter("".join(o["why"].dropna())).most_common()])
    f.to_csv(FOLDER / "failures.csv", index=False)
    print(f[f["rule"].isin(CHART)].pivot_table(index="rule", columns="why", values="count",
                                               aggfunc="sum").fillna(0).astype(int).to_string())
    miss = {}
    for n, o in real[real["rule"].isin(CHART)].groupby("rule"):
        k = Counter(x for m in o["missed"] for x in m.split("; ") if x)
        miss[n] = {a: round(b / len(o), 2) for a, b in k.most_common(4)}
    pd.Series(miss).to_json(FOLDER / "missed_conditions.json", indent=1)
    for n in CHART:
        print(n, miss[n])
    q = names(real)
    q.to_csv(FOLDER / "names.csv", index=False)
    print(q.round(3).to_string(), boundaries(real))
