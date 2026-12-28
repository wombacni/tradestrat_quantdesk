# ruff: noqa
"""Data checks, no returns of rules: auction proxy against the official cross, off-hours coverage by size and year, how wrong bar-direction signing is (coins)."""
from lib import *
import glob, zipfile, io
B = Base(); w = B.w
yr = w.days.year.to_numpy()
rows = []
for g in (1, 2, 3):
    for y in range(2017, 2022):
        m = B.ok & (B.grp == g) & (yr == y)[:, None]
        tot = w["reg_sh"] + w["a_sh"]
        adv = B.dv
        q = lambda a: float(np.nanmedian(a[m]))
        rows.append(dict(grp=g, year=y, stocks=round(m.sum() / m.any(1).sum()), ts=round(q(w["c_sh"] / w["c_tr"])), ts_dollar=round(q(w["c_dv"] / w["c_tr"])), sz_med=q(w["sz_med"]),
             auct_share=round(q(w["a_sh"] / tot), 3), auct_trades=q(w["a_tr"]), pre_days=round(float((w["pre_n"][m] > 0).mean()), 2), pre_over_01pct=round(float((w["pre_dv"][m] / adv[m] > .001).mean()), 3), pre_over_2pct=round(float((w["pre_dv"][m] / adv[m] > .02).mean()), 4),
             post_days=round(float((w["post_n"][m] > 0).mean()), 2), post_bars=round(float(w["post_n"][m].mean()), 1), post_share=round(q(w["post_dv"] / adv), 4), fill1001=round(float(np.isfinite(w["F1001"][m]).mean()), 3), fill0931=round(float(np.isfinite(w["F0931"][m]).mean()), 3), bars=q(w["reg_n"])))
print(pd.DataFrame(rows).to_string())
# official crosses
c = pd.read_parquet(STORE / "ext/databento/crosses.parquet"); c = c[(c.date <= CUT) & c.official]
r, k = w.days.get_indexer(c.date), w.names.get_indexer(c.ticker); u = (r >= 0) & (k >= 0)
a_sh, a_px = w["a_sh"][r[u], k[u]], w["a_px"][r[u], k[u]]; c = c[u]
z = pd.DataFrame({"ratio": a_sh / c.close_size, "gap": (a_px / c.close_cross - 1) * 1e4, "y": c.date.dt.year}).replace([np.inf, -np.inf], np.nan).dropna()
print("tape 16:00-16:09 volume / official cross size", z.groupby("y").ratio.describe(percentiles=[.05, .5, .95]).round(2).to_string())
print("price gap bp", z.gap.abs().describe(percentiles=[.5, .95, .99]).round(2).to_dict(), "rank corr of size", z.assign(a=a_sh, b=c.close_size).corr("spearman").loc["a", "b"] if False else "")
