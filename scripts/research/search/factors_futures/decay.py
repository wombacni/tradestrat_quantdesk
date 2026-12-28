# ruff: noqa: E501
"""F5: what is left of published predictors after their publication, in our copy of the OSAP portfolios (to 2021)."""

import numpy as np
import pandas as pd
from lib import CUT, HERE, F, log

doc = F.osap_signaldoc()
doc = doc[doc["Cat.Signal"] == "Predictor"].set_index("Acronym")
mk = F.french_us_factors("monthly", "ff3").loc[:CUT]
mkt = mk["mkt_rf"] + mk["rf"]

FAMILY = {
    "momentum": "momentum", "earnings growth": "momentum", "earnings forecast": "momentum", "earnings event": "momentum",
    "lead lag": "momentum", "short-term reversal": "reversal", "long term reversal": "reversal",
    "valuation": "value", "profitability": "profitability", "profitability alt": "profitability",
    "investment": "investment/issuance", "investment alt": "investment/issuance", "investment growth": "investment/issuance",
    "external financing": "investment/issuance", "payout indicator": "investment/issuance",
    "accruals": "accounting", "composite accounting": "accounting", "asset composition": "accounting",
    "sales growth": "accounting", "R&D": "accounting", "leverage": "accounting",
    "liquidity": "frictions/risk", "volume": "frictions/risk", "turnover": "frictions/risk", "risk": "frictions/risk",
    "volatility": "frictions/risk", "market risk": "frictions/risk", "default risk": "frictions/risk",
    "cash flow risk": "frictions/risk", "size": "frictions/risk",
}


def table(variant, kind):
    """Per signal: mean monthly return in the three windows. kind: 'ls' or 'long' (long leg minus the market)."""
    d = pd.read_parquet(F.dataset_dir("osap") / "clean" / f"ports_{variant}.parquet",
                        columns=["signalname", "port", "date", "ret"], filters=[("date", "<=", CUT)])
    d["port"] = d["port"].astype(str)
    out = []
    for name, g in d.groupby("signalname", observed=True):
        if name not in doc.index:
            continue
        w = g.pivot(columns="port", values="ret", index="date")
        if kind == "ls":
            if "LS" not in w:
                continue
            r = w["LS"].dropna()
        else:
            legs = sorted(c for c in w.columns if c != "LS")
            r = (w[legs[-1]] - mkt.reindex(w.index)).dropna()
        m = doc.loc[name]
        y = r.index.year
        ins = r[(y >= m["SampleStartYear"]) & (y <= m["SampleEndYear"])]
        gap = r[(y > m["SampleEndYear"]) & (y <= m["Year"])]
        post = r[y > m["Year"]]
        late = r["2005":]
        if len(ins) < 60 or len(post) < 36:
            continue
        out.append({"signal": name, "family": FAMILY.get(m["Cat.Economic"], "other"), "clear": m["Predictability in OP"],
                    "year": m["Year"], "ins": ins.mean() * 12, "gap": gap.mean() * 12 if len(gap) >= 12 else np.nan,
                    "post": post.mean() * 12, "late": late.mean() * 12 if len(late) >= 120 else np.nan,
                    "post_t": post.mean() / post.std() * len(post) ** 0.5, "n_post": len(post)})
    return pd.DataFrame(out).set_index("signal"), d


def summary(t):
    return {"n": len(t), "ins": t["ins"].mean(), "gap": t["gap"].mean(), "post": t["post"].mean(),
            "late": t["late"].mean(), "left": t["post"].mean() / t["ins"].mean(),
            "med_left": t["post"].median() / t["ins"].median(), "positive": (t["post"] > 0).mean(),
            "t2": (t["post_t"] > 2).mean()}


rows = []
for variant, label in (("op", "as published"), ("decilesvw", "deciles, value weighted"),
                       ("liqscreen_me_gt_nyse20pct", "without small caps (above NYSE 20th pct)"),
                       ("liqscreen_price_gt_5", "price above 5 dollars")):
    for kind in ("ls", "long"):
        t, d = table(variant, kind)
        s = summary(t)
        rows.append({"portfolios": label, "leg": kind, "family": "ALL", **s})
        if variant in ("op", "decilesvw"):
            for fam, g in t.groupby("family"):
                rows.append({"portfolios": label, "leg": kind, "family": fam, **summary(g)})
        if variant == "op" and kind == "ls":
            rows.append({"portfolios": label, "leg": kind, "family": "clear predictors only", **summary(t[t["clear"] == "1_clear"])})
        log("F5", f"{variant} {kind}", "to 2021",
            f"n {s['n']} in-sample {s['ins']:.2%} post {s['post']:.2%} left {s['left']:.0%} 2005-21 {s['late']:.2%}")
pd.DataFrame(rows).round(4).to_csv(HERE / "decay.csv", index=False)
pd.set_option("display.width", 200)
print(pd.DataFrame(rows).round(3).to_string())
# sign check of the decile ordering on a signal with a negative published sign
t, d = table("decilesvw", "ls")
print("share of signals with a positive in-sample decile LS:", (t["ins"] > 0).mean())
