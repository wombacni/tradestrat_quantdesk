# ruff: noqa: E501
"""Step 0: the seen form, 525 cases and 72.4 bp, from the old reduced table. Saves the cases (store)."""

import fall_common as f

COLS = ["open", "close", "R_1000", "P_1000", "L_1000", "F1_1000", "av14"]

if __name__ == "__main__":
    f.OUT.mkdir(parents=True, exist_ok=True)
    d = f.old_rows(COLS)
    c = d[f.cases(d)].sort_values(["date", "t"]).reset_index(drop=True)
    r = -(c.close / c.F1_1000 - 1) * 1e4
    m, se = f.ct(r, c.date)
    s0, easy = f.CFG["step0"], f.CFG["shown"]["easy"]
    n_easy = int(((c.grp.isin(easy["lists"]) | (c.dv20 >= easy["turnover"])) & (c.rawprev >= easy["price"])).sum())
    out = f"{len(c)} cases, {m:.1f} bp, t {m / se:.1f}, by year {r.groupby(c.date.dt.year).mean().round(0).astype(int).to_dict()}; easy part {n_easy}"
    print(out, "| missing", int(r.isna().sum()), "| days", c.date.nunique(), "| most a day", c.groupby("date").size().max())
    f.log("step 0: seen form, 10:01 to the last bar", "rebuild", out, "same figure as IS02 'down 10%' of 27 December; no new look")
    assert len(c) == s0["cases"] and round(m, 1) == s0["bp"], "step 0 not rebuilt"
    c.assign(seen=r).to_parquet(f.OUT / "cases.parquet")
