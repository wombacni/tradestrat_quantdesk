# ruff: noqa
# Skeptic of models-r08 (31 December 2026). First r08_prep.py <file>, then the others with the same <file>; from the repository root, QUANTDESK_STORE set.
# sets of each month with own moves kept; statistics only
import sys, pickle
sys.path.insert(0, "scripts/research/center/models")
import numpy as np, pandas as pd
from r08_set import load, weekly
from r08_ways import at, corr
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform
li, x = load()
x["ok"] = x.ticker.map(li.set_index("ticker").kind).eq("in").to_numpy()
p = weekly(x[x.ok]); w = np.log(p).diff(); ret = p.ffill(limit=1).pct_change(fill_method=None)
assert p.index.max() <= pd.Timestamp("2021-12-31")
g = x.groupby("ticker", sort=False).volume
x["att"] = np.log(g.rolling(63).mean().to_numpy() / g.shift(63).rolling(252, min_periods=126).mean().to_numpy())
out = []
days = [d for d in w.index[3::4] if pd.Timestamp("2007-12-20") <= d <= pd.Timestamp("2021-12-01")]
for d in days:
    e, kept, o, own, r, s, usd = at(d, x, w)
    big = list(own.index[own >= 0.10]); c = corr(o[big])
    gr = fcluster(linkage(squareform(np.clip(1 - c.to_numpy(), 0, 2), checks=False), "average"), 0.5, "distance")
    E = e.set_index("ticker")
    out.append(dict(day=d, funds=big, group=gr, slope=s.loc[big].to_numpy(), usd=usd[big].to_numpy(), age=E.age[big].to_numpy(), att=E.att[big].to_numpy(), own=own[big].to_numpy(), o=o[big], c=c.to_numpy(), left=len(e), kept=len(kept)))
pickle.dump((out, ret, p, w), open(sys.argv[1], "wb"))
f = li.set_index("ticker")
th = "XLB XLE XLF XLI XLK XLP XLU XLV XLY IYR IBB SMH GLD USO UNG FXI EWZ EWJ TLT UUP".split()
print("plan's theme funds: missing/kind not in/first day after 2006-06:", [(t, "missing") if t not in f.index else (t, f.kind[t], str(f["first"][t].date())) for t in th if t not in f.index or f.kind[t] != "in" or f["first"][t] > pd.Timestamp("2006-01-01")])
