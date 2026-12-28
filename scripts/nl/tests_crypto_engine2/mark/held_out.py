"""What the changes after the first round are worth on the half of his charts they were not set on.

    ENGINE2_RULES=stage1 python scripts/nl/tests_crypto_engine2/mark/held_out.py read
    ENGINE2_RULES=marks1 python scripts/nl/tests_crypto_engine2/mark/held_out.py read
    python scripts/nl/tests_crypto_engine2/mark/held_out.py report

Half A (tuning) and half B were dealt within origin and kind, by seed, before a rule was touched.
The charts are fixed, so the question is: what does the engine say today at the last bar of each?
His word on a chart holds for the name he gave it. Where the new rules give another name he has not
been asked about that name; such a chart counts as "new name", neither right nor wrong, unless it is
the name he had written in himself. Sixteen of the 21 notes fell into half B and were read before
the rules were set: the figures are given without those charts as well.
"""

from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2.mark import build as one  # noqa: E402
from tests_crypto_engine2.mark.marks_report import joined, share  # noqa: E402

SEED = 20261229
MARKS = "marks_2026-12-27.json"
OUT = one.FOLDER.parent / "marks1"
# he calls a narrowing pause after a pole a flag; under the new rules it is one
AS = {("pennant", 1): "flag", ("pennant", -1): "bear_flag"}


def halves(charts: dict, seed: int = SEED) -> dict:
    """A or B for every chart, dealt in turn within origin and kind."""
    rng, groups, out = np.random.default_rng(seed), {}, {}
    for k, h in sorted(charts.items()):
        groups.setdefault((h["source"], h.get("name", "")), []).append(k)
    for g in sorted(groups):
        for k in rng.permutation(groups[g]):
            out[str(k)] = "AB"[len(out) % 2]
    return out


def says(job) -> dict:
    """Best name of the current rules at the last bar of a chart: complete on the side asked, for
    a forming chart forming on either side; for the first engine's signals within three bars."""
    id_, h = job
    a, s = ck.piece_at(h["size"], h["i"], h["t"])
    t, got = h["t"] - a, []
    forming = h["source"] == "v2 forming"
    near = range(-3, 4) if h["source"] == "v1" else (0,)
    for q in near:
        if not d2.K["warm"] <= t + q < len(s):
            continue
        for turned in (False, True):
            side = -1 if turned else 1
            if not forming and side != h["side"]:
                continue
            for x in d2.at_bar(d2.View(s.turned() if turned else s, t + q), turned, not forming):
                got.append((x.quality + d2.K["first"].get(x.name, 0),
                            d2.mirrored(x.name) if turned else x.name))
    return {"id": id_, "says": max(got)[1] if got else ""}


def read() -> None:
    charts = json.loads((one.FOLDER / "key.json").read_text())["charts"]
    jobs = [(k, h) for k, h in charts.items() if h["source"] != "none"]
    with ProcessPoolExecutor(ck.WORKERS) as pool:
        f = pd.DataFrame(pool.map(says, jobs, chunksize=4))
    OUT.mkdir(parents=True, exist_ok=True)
    f.to_csv(OUT / f"at_the_marks_{d2.RULES}.csv", index=False)
    print(d2.RULES, (f["says"] != "").sum(), "of", len(f), "still have a name")


def verdict(r) -> str:
    """What his mark says about the name the engine gives the chart now."""
    if not r.says:
        return "silent"
    own = {r.name, AS.get((r.name, r.side), r.name)}           # the name he was asked about
    if r.other_name and r.says == r.other_name:
        return {"real": "right"}.get(r.mark, r.mark)
    if r.says in own:
        return "right" if r.right else "wrong name" if r.mark == "real" else r.mark
    return "new name"


def report() -> None:
    key = json.loads((one.FOLDER / "key.json").read_text())
    f = joined(json.loads((one.FOLDER / MARKS).read_text()), key)
    f = f[f["source"] != "none"].assign(half=lambda x: x["id"].map(halves(key["charts"])))
    for rules in ("stage1", "marks1"):
        g = pd.read_csv(OUT / f"at_the_marks_{rules}.csv", keep_default_na=False)
        w = f.merge(g, on="id")
        f[rules] = [verdict(r) for r in w.itertuples()]
    order = ["right", "wrong name", "borderline", "not", "new name", "silent"]
    for source in ("v2", "v2 forming", "v1"):
        b = f["half"] == "B"
        for half, own in (("A, tuned on", f[~b]), ("B, held out", f[b]),
                          ("B without notes", f[b & (f["note"] == "")])):
            own = own[own["source"] == source]
            print(f"\n{source}, half {half}: {len(own)} charts")
            t = pd.DataFrame({r: own[r].value_counts() for r in ("stage1", "marks1")}).reindex(
                order).fillna(0).astype(int)
            print(t.T.to_string())
            for r in ("stage1", "marks1"):
                known = own[~own[r].isin(["silent", "new name"])]
                print(f"  {r}: right among those he has judged",
                      share(int((known[r] == "right").sum()), len(known)))
            kept = own[own["right"]]
            print("  of his real ones under the engine's name still so:",
                  share(int((kept["marks1"] == "right").sum()), len(kept)))


if __name__ == "__main__":
    {"read": read, "report": report}[sys.argv[1]]()
