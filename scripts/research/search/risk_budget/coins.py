# ruff: noqa: E501
"""The coin book of the third pass ('g five, trend and volatility'), rebuilt with that area's code to get its risky share.
Must equal the area's stored daily series. Memory: volatility only for the coins that are ever chosen."""
import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "crypto_other"))
import p3_lib as p  # noqa: E402

OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/risk_budget")
src = ast.parse((HERE.parent / "crypto_other/p3_limiters.py").read_text())
fn = [x for x in src.body if isinstance(x, ast.FunctionDef) and x.name == "chosen"]
env = {"np": np, "p": p, "BTC": p.BTC, "ETH": p.ETH, "DOM": p.T.day.to_numpy()}
exec(compile(ast.Module(fn, []), "p3_limiters.py", "exec"), env)  # noqa: S102
five = [env["chosen"](5, 1 + 7 * k, 6 * (k + 1) % 24) for k in range(4)]
use = np.flatnonzero(sum(m.any(axis=0) for m in five))
up = np.zeros(p.P.shape, bool)
size = np.zeros(p.P.shape)
x = p.X[:, use]
with np.errstate(invalid="ignore", divide="ignore"):
    up[:, use] = (x[p.PRE:] / x[p.PRE - 112:-112] - 1) > 0
    r = np.full(x.shape, np.nan)
    r[4:] = x[4:] / x[:-4] - 1
    v = np.full(x.shape, np.nan)
    for h in range(4):  # 30 daily returns, one series per hour of decision
        v[h::4] = pd.DataFrame(r[h::4]).rolling(30).std().to_numpy()
    size[:, use] = np.nan_to_num(np.minimum(1, .6 / (v[p.PRE:] * 365 ** .5)))
b = p.book([p.equal(m) * up * size for m in five], p.D)
old = pd.read_pickle(p.SCRATCH / "p3_daily.pkl")
print("largest difference to the stored series:", float((b["r"] - old["g five, trend and volatility"]).abs().max()))
e = b["expo"]
d = pd.DataFrame({"net": b["r"], "expo": e[e.index.hour == 0].iloc[:-1].reindex(b["r"].index), "bench": old["hold BTC"], "rf": 0.0})
q = pd.read_csv(p.tables.Path(__import__("os").environ["QUANTDESK_STORE"]) / "meta/rates.csv")
q = q.assign(date=pd.to_datetime(q[q.columns[0]])).set_index("date").sort_index().loc[:"2024-12-31"]
d["bill"] = q.select_dtypes("number").iloc[:, 0].reindex(q.index.union(d.index)).ffill().reindex(d.index)
print("T-bill column:", q.select_dtypes("number").columns[0], "mean", d["bill"].mean())
assert d[["net", "expo", "bench"]].notna().all().all() and d.index[-1] <= pd.Timestamp("2024-12-31")
d.to_pickle(OUT / "coins.pkl")
f = p.figures
print("book", f(d.net.to_numpy()), "Bitcoin", f(d.bench.to_numpy()), "risky share", d.expo.mean(), d.expo.max())
