# ruff: noqa
"""(1) Is the closing auction counted twice on the tape's minute bars? (2) How wrong is volume signed by bar direction? Coins, 5-minute bars, 2021-2024, true taker side."""
from lib import *
import glob, zipfile
B = Base(); w = B.w
pan = pq.read_table(STORE / "ext/us_panel/volume.parquet", columns=[n for n in w.names if n in set(pq.read_schema(STORE / "ext/us_panel/volume.parquet").names)] + ["date"], filters=[("date", "<=", CUT)]).to_pandas().reindex(index=w.days, columns=w.names).to_numpy("float32")
allv = w["reg_sh"] + w["a_sh"] + w["post_dv"] / w["last"] + w["pre_dv"] / w["last"]
c = pd.read_parquet(STORE / "ext/databento/crosses.parquet"); nas = set(c[(c.date <= CUT) & c.official].ticker)
isn = np.array([n in nas for n in w.names])
for lab, col in (("Nasdaq-100 names", isn), ("others, large", ~isn & (B.grp[-250:].max(0) == 1)), ("others, mid and small", ~isn & (B.grp[-250:].max(0) > 1))):
    m = B.ok & col[None, :]
    print(lab, "minute bars / daily volume", np.nanmedian(allv[m] / pan[m]).round(3), " with half the auction", np.nanmedian((allv[m] - w["a_sh"][m] / 2) / pan[m]).round(3), " auction share if counted once", np.nanmedian(w["a_sh"][m] / 2 / pan[m]).round(3))
D = STORE / "ext/crypto_archive/raw/data/spot/monthly/klines"
out = []
for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT", "LTCUSDT", "AVAXUSDT", "LINKUSDT", "ATOMUSDT", "AAVEUSDT"]:
    x = []
    for f in sorted(glob.glob(str(D / s / "5m" / f"{s}-5m-202[1-4]-*.zip"))):
        with zipfile.ZipFile(f) as z: q = pd.read_csv(z.open(z.namelist()[0]), header=None)
        if isinstance(q.iloc[0, 1], str): q = q.iloc[1:].astype(float, errors="ignore")
        x.append(q[[0, 1, 4, 7, 10]].astype(float))
    if not x: print(s, "none"); continue
    q = pd.concat(x); q.columns = ["ts", "o", "c", "v", "b"]
    q["day"] = (q.ts // 86400000).astype(int)
    q["true"] = 2 * q.b - q.v; q["tick"] = q.v * np.sign(q.c.diff()).fillna(0); q["bar"] = q.v * np.sign(q.c - q.o)
    a = q.groupby("day")[["true", "tick", "bar", "v"]].sum(); px = q.groupby("day").c.last(); r = np.log(px).diff()
    n = a.div(a.v, axis=0)
    k = a.rolling(7).sum(); k = k.div(k.v, axis=0)
    def part(y, z, ctl):
        t = pd.concat([y, z, ctl], axis=1).dropna().rank(); C = np.linalg.inv(t.corr().to_numpy()); return -C[0, 1] / np.sqrt(C[0, 0] * C[1, 1])
    out.append(dict(s=s, bar5m=q[["true", "tick"]].corr("spearman").iloc[0, 1], day_tick=n.true.corr(n.tick, "spearman"), day_bar=n.true.corr(n.bar, "spearman"), week_tick=k.true.corr(k.tick, "spearman"),
        sign_agree_day=(np.sign(n.true) == np.sign(n.tick)).mean(), day_ret_true=n.true.corr(r, "spearman"), day_ret_tick=n.tick.corr(r, "spearman"), day_tick_given_ret=part(n.true, n.tick, r), week_tick_given_ret=part(k.true, k.tick, r.rolling(7).sum())))
o = pd.DataFrame(out).set_index("s"); print(o.round(2).to_string()); print(o.mean().round(2).to_string())
