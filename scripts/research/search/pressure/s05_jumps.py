# ruff: noqa
"""P02 again on stocks NOT in the S&P 1500 table: Russell names with daily trade counts only (independent stocks, same rule). Then what P05's short side is made of."""
from lib import *
import s03_panel as s3
from types import SimpleNamespace as NS
np.seterr(all="ignore")
B = s3.panel(); w = B.w
known = set(pd.read_parquet(SCR / "base.parquet", columns=["t", "grp"]).query("grp > 0").t.unique())
new = np.array([n not in known for n in w.names])
from quantdesk import alpaca_daily as ad
T = np.full(B.price.shape, np.nan, dtype="float32")
for j, n in enumerate(w.names):
    f = ad.bars_path(n, "raw")
    x = pd.read_parquet(f, columns=["ts", "trades"], filters=[("ts", "<=", CUT + pd.Timedelta(hours=23))])
    i = w.days.get_indexer(pd.DatetimeIndex(x.ts).normalize().tz_localize(None)); u = i >= 0
    T[i[u], j] = x.trades.to_numpy()[u]
T = np.where(np.isfinite(B.price), T, np.nan)
v = B.vol * B.cum
lts = np.log(v / T); lts[~np.isfinite(lts)] = np.nan
rs = lts - roll(lts, 60, "median", 1)
sig = sh(B.sig, 1)
ok = B.ok
x1 = B.ret.copy()
for g in (1, 2, 3):
    m = ok & (B.grp == g); n = m.sum(1); mu = np.where(n > 0, np.where(m, B.ret, 0).sum(1) / np.maximum(n, 1), np.nan); x1 = np.where(B.grp == g, B.ret - mu[:, None], x1)
x1 = x1 / sig
many = T >= 3 * roll(T, 20, "median", 1)
op = pq.read_table(STORE / "ext/us_panel/open.parquet", columns=[*w.names, "date"], filters=[("date", "<=", CUT)]).to_pandas().reindex(index=w.days, columns=w.names).to_numpy(float)
rO = ((sh(B.tr, -5) / sh(op, -1) - 1) * 1e4).astype("float32"); rO[np.abs(rO) > 5e4] = np.nan
rC = ((sh(B.tr, -5) / sh(B.tr, -1) - 1) * 1e4).astype("float32")
def lines(m):
    val = np.where(ok & many & m, rs, np.nan); a = np.full((len(val), 1), np.nan); b = a.copy()
    for i in range(60, len(val)):
        k = val[max(0, i - 250):i]; k = k[np.isfinite(k)]
        if len(k) >= 100: a[i], b[i] = np.percentile(k, [20, 80])
    return m & (rs <= a), m & (rs >= b)
up, dn = x1 >= 2, x1 <= -2
(ulo, uhi), (dlo, dhi) = lines(up), lines(dn)
for lab, s in (("new names", new[None, :]), ("S&P 1500 names, daily counts", ~new[None, :])):
    p = ok & s
    print(lab, "stocks a day", int(p[B.i0:].sum(1).mean()))
    for v_, e, pl in (("A up, crowd", ulo, up), ("B up, large trades", uhi, up), ("C down, crowd", dlo, dn)):
        study(B, "P02", v_ + ", " + lab, p & many & e, rO, 3 * B.c + B.c, 5, pool=p, plain=p & many & pl, others={"close1": rC}, note="filled at the next open, cost there 3 times the close's")
