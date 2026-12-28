# ruff: noqa: E501
"""Survivors: overlap of their monthly results, neighbours of the setting (luck measure, nothing is chosen), what they hold.
Reads DISCOVER and CONFIRM only."""

import numpy as np
import pandas as pd
from book import Books, summary
from confirm import code_of
from dlib import CONFIRM, DISCOVER, LEVELS, OUT, log
from work import stage

b = pd.read_pickle(OUT / "confirm_books.pkl")
for r in b.to_dict("records"):
    print(r["name"], r["period"], {k: (round(float(r[k]), 3)) for k in ("gross", "cost", "net", "t", "double", "without_best", "turn", "names", "ret", "ret_same", "loss", "loss_same", "beta", "alpha", "alpha_t")}, r["years"], r["lists"], "weekdays", [round(float(x), 3) for x in r["weekdays"]])
m = {n: pd.concat([x["months"] for _, x in g.iterrows()]) for n, g in b.groupby("name")}
c = pd.DataFrame(m).corr()
print(c.round(2).to_string())
p, folder, _ = stage("confirm")
rows = b.drop_duplicates("name").to_dict("records")
codes = {r["name"]: code_of(p, folder, r, "confirm") for r in rows}
for per, span in (("DISCOVER", DISCOVER), ("CONFIRM", CONFIRM)):
    k = Books(p, span)
    for n, code in codes.items():
        out = []
        for top in (238, 225, 200):
            for weeks in (1, 2, 4, 8):
                if (top, weeks) != (225, 4):
                    s = summary(k.run(code, weeks, top, weekdays=(0, 2, 4)))
                    out.append((s["net"], s["gross"]))
        net, gr = np.array(out).T
        fig = f"11 neighbours (share 5, 10, 20%; held 1, 2, 4, 8 weeks): before cost {gr.min():+.1%} to {gr.max():+.1%}, median {np.median(gr):+.1%}; after {net.min():+.1%} to {net.max():+.1%}, median {np.median(net):+.1%}"
        print(per, n, fig, flush=True)
        log([dict(idea="C3", variant=f"neighbours of {n}", period=per, kind="luck measure", figure=fig)])
# what the top tenth is: mean rank (0 to 1, middle 0.5) of known features, and sectors against the universe
look = ["ret_21", "ret_231_skip21", "beta_252", "risk_252", "book_to_market", "earnings_yield", "ocf_to_price", "gross_margin", "cash_profit_assets", "asset_growth", "share_growth", "leverage_change", "cash_change", "ocf_assets_change", "revenue_growth", "market_value", "rd_assets", "dollars_63"]
t = {}
for n, code in codes.items():
    top = (code >= 225) & (code < LEVELS)
    t[n] = {}
    for f in look:
        v = np.load(folder / f"{f}.npy")
        t[n][f] = v[top & (v != 255)].mean() / LEVELS
print(pd.DataFrame(t).round(2).to_string())
sec = p.sec[p.di, p.sj]
print(pd.DataFrame({"all": np.bincount(sec + 1, minlength=14) / len(sec), **{n: np.bincount(sec[(c_ >= 225) & (c_ < LEVELS)] + 1, minlength=14) / ((c_ >= 225) & (c_ < LEVELS)).sum() for n, c_ in codes.items()}}, index=["none", *p.secs]).round(2).to_string())
