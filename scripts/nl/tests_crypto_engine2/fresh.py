"""The fresh audit: 25 of the second version's own calls for each kind, judged by eye.

    python scripts/nl/tests_crypto_engine2/fresh.py draw        # sample and sheets, once
    <python with Pillow> scripts/nl/tests_crypto_engine2/render2.py <store>/.../stage1/fresh
    python scripts/nl/tests_crypto_engine2/fresh.py report      # after eye/<sheet>.txt are written

While the rules were being set only coins with an even number were looked at; the sample comes from
the odd ones, half on each bar size, by seed. Among the charts of every kind, unmarked and in the
same style, lie five of the first version's audited signals of that kind: they show how strict the
reader is this time, compared with the first audit's marks on the very same charts.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import first_version as fv  # noqa: E402
from tests_crypto_engine2 import measure, sheets  # noqa: E402
from tests_crypto_engine2.audit.judge import wilson  # noqa: E402

FOLDER = ck.FOLDER / "fresh"
EACH, OLD = 25, 5
WORD = {"V": "clean", "B": "borderline", "N": "not"}
MARK = re.compile(r"(\d+)([VBN])(?::([A-Z]+))?")


def draw() -> None:
    rng = np.random.default_rng(ck.SEED)
    rows = [r for s in ("h4", "d1") for r in measure.load(s) if r["i"] % 2 == 1]
    old, out, cells, labels = fv.audited(), [], [], []
    for name in d2.KINDS:
        own = {s: [r for r in rows if r["call"].name == name and r["size"] == s]
               for s in ("h4", "d1")}
        few = min(own, key=lambda s: len(own[s]))
        more = "d1" if few == "h4" else "h4"
        n = {few: min(EACH // 2, len(own[few]))}
        n[more] = min(EACH - n[few], len(own[more]))
        part = []
        for s, group in own.items():
            for k in rng.permutation(len(group))[: n[s]]:
                r = group[k]
                a, series = ck.piece_at(s, r["i"], r["t"])
                part.append(({"from": "v2", "name": name, "size": s, "i": r["i"], "t": r["t"],
                              "year": r["year"], "quality": r["call"].quality, "eye1": None},
                             sheets.of_call(series, r["call"])))
        for r in old[old["name"] == name].sample(frac=1, random_state=ck.SEED).itertuples():
            if sum(p[0]["from"] == "v1" for p in part) == OLD:
                break
            a, series = ck.piece_at(r.size, r.i, r.t) or (0, None)
            c = fv.as_call(series, r, a) if series is not None and r.t - a > d2.K["warm"] else None
            if c is not None:
                part.append(({"from": "v1", "name": name, "size": r.size, "i": r.i, "t": r.t,
                              "year": r.year, "quality": c.quality, "eye1": r.eye},
                             sheets.of_call(series, c)))
        for k in rng.permutation(len(part)):
            row, cell = part[k]
            out.append(row | {"place": len(out) + 1})
            cells.append(cell)
            labels.append(f"{len(out)}  {name.replace('_', ' ')}")
    f = pd.DataFrame(out).assign(rules=measure.rules())
    path = FOLDER / "sample.parquet"
    assert not path.exists(), "the sample is drawn once"
    sheets.to_files(FOLDER, "fresh", "is it what it is called?", cells, labels)
    f.to_parquet(path, index=False)
    print(len(f), "charts;", f[f["from"] == "v2"]["name"].value_counts().to_dict())


def marks() -> pd.DataFrame:
    rows = [{"place": int(n), "eye": WORD[v], "why": w} for p in sorted(
        (FOLDER / "eye").glob("*.txt")) for n, v, w in MARK.findall(p.read_text())]
    f = pd.DataFrame(rows)
    assert f["place"].is_unique
    return pd.read_parquet(FOLDER / "sample.parquet").merge(f, on="place", how="left")


def line(own: pd.DataFrame, before: pd.DataFrame | None = None) -> dict:
    n, k = len(own), int((own["eye"] == "clean").sum())
    a = k + int((own["eye"] == "borderline").sum())
    (lo, hi), (lo2, hi2) = wilson(k, n), wilson(a, n)
    row = {"n": n, "clean": k, "borderline": a - k, "not": n - a, "precision": k / n, "low": lo,
           "high": hi, "passable": a / n, "low2": lo2, "high2": hi2}
    if before is not None and len(before):
        m, j = len(before), int((before["eye"] == "valid").sum())
        row |= {"v1_precision": j / m, "v1_low": wilson(j, m)[0], "v1_high": wilson(j, m)[1],
                "v1_passable": 1 - (before["eye"] == "not").mean()}
    return row


def report() -> None:
    f, old = marks(), fv.audited()
    assert f["eye"].notna().all(), f"{f['eye'].isna().sum()} charts without a mark"
    new = f[f["from"] == "v2"]
    rows = [{"name": n} | line(new[new["name"] == n], old[old["name"] == n]) for n in d2.KINDS
            if (new["name"] == n).any()]
    rows.append({"name": "all"} | line(new, old))
    t = pd.DataFrame(rows)
    t.to_csv(FOLDER / "precision.csv", index=False)
    print(t.round(2).to_string())
    for key in ("size", "year"):
        print(new.groupby(key)["eye"].value_counts(normalize=True).unstack().round(2).to_string())
    q = pd.cut(new["quality"], [0, 78, 82, 86, 90, 100])
    print(new.groupby(q, observed=True)["eye"].agg(
        n="size", clean=lambda x: (x == "clean").mean(), bad=lambda x: (x == "not").mean())
        .round(2).to_string())
    why = new[new["eye"] != "clean"].assign(w=lambda x: x["why"].map(list)).explode("w")
    print(pd.crosstab(why["name"], why["w"]).to_string())
    g = f[f["from"] == "v1"].assign(first=lambda x: x["eye1"].replace("valid", "clean"))
    print("the first version's charts, first audit (rows) against this reading")
    print(pd.crosstab(g["first"], g["eye"]).to_string(), "same:",
          round((g["first"] == g["eye"]).mean(), 2))


if __name__ == "__main__":
    {"draw": draw, "report": report}[sys.argv[1]]()
