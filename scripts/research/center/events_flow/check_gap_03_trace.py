# ruff: noqa  (checker: one difference after another taken over from the program's table, to size each cause in bp)
import contextlib
import io
import os
from pathlib import Path

import pandas as pd

import check_gap_02_compute as m

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center"
CODE = {"NYSE": "N", "NASDAQ": "T", "AMEX": "A", "ARCA": "P", "CBOE": "Z"}


def figure(s):
    with contextlib.redirect_stdout(io.StringIO()):
        _, c, counts, allc, rep = m.cases_of(s)
    f = m.figures(rep)
    return dict(net=f["net"]["both"]["mean_bp"], gross=f["gross"]["both"]["mean_bp"], long=f["net"]["long"]["mean_bp"],
                short=f["net"]["short"]["mean_bp"], cases=len(rep)), rep


def main():
    A = pd.read_parquet(m.OUT / "stockday.parquet")
    X = pd.read_parquet(S / "ef_gap_auction/market.parquet").set_index(["date", "label"])
    k = pd.MultiIndex.from_frame(A[["date", "label"]])
    P = X.reindex(k)
    there = P.grp.notna().to_numpy()

    def take(a, col, src):
        a = a.copy()
        v = P[src].to_numpy()
        a.loc[there, col] = v[there]
        return a

    print("own, repair (iii) corrected:", figure(A.copy())[0])
    steps = []
    a = A.copy()
    a = a[~a.label.isin(["SKYD", "VMRK"])].copy()
    keep = ~A.label.isin(["SKYD", "VMRK"]).to_numpy()
    P, there = P[keep], there[keep]
    steps.append(("without SKYD and VMRK (program has no panel series for them)", a))
    a = take(a, "usual_size", "usual")
    steps.append(("usual print size as the program has it (splits)", a))
    a = a.copy()
    d = P["div"].to_numpy(float)
    a.loc[there, "div"] = d[there]
    a["A"] = a.C - a["div"]
    steps.append(("ordinary dividends as the program has them", a))
    a = a.copy()
    a["results"] = a.results.astype(bool)
    a.loc[there, "results"] = P.res_known.to_numpy()[there].astype(bool)
    steps.append(("results flags as the program has them", a))
    for name, a in steps:
        f, rep = figure(a.copy())
        print(name, ":", f)
    m.RULE201_IS_WANTED = False
    f, rep = figure(a.copy())
    print("Rule 201 names allowed as like stocks, as in the program :", f)
    a = a.copy()
    a["r201"] = a.r201.astype(bool)
    a.loc[there, "r201"] = P.rule201.to_numpy()[there].astype(bool)
    f, rep = figure(a.copy())
    print("Rule 201 flags as the program has them :", f)
    pc = pd.read_parquet(S / "ef_gap_auction/cases.parquet")
    import numpy as np
    pc["k"] = np.array([0.75, 1, 1.25, 1.5])[pc.rung]
    j = pc.merge(rep.drop(columns="side", errors="ignore").rename(columns={"s": "side"}), on=["date", "label", "side", "k"], how="outer", suffixes=("_p", "_m"), indicator=True)
    print("cases after all steps:", j._merge.value_counts().to_dict())
    print(j[j._merge != "both"][["date", "label", "side", "k", "_merge", "repair"]].to_string(max_rows=30))
    b = j[j._merge == "both"]
    dl = b.lead_p - b.lead_m * 1e4
    print("common cases with lead apart > 0.01 bp:", int((dl.abs() > 0.01).sum()), "max", float(dl.abs().max()))
    j.to_parquet(m.OUT / "joined_after_steps.parquet", index=False)


if __name__ == "__main__":
    main()
