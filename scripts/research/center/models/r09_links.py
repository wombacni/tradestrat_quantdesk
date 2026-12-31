# ruff: noqa: B023, B905, C408, E402, E501, E731, E741, UP031
"""models-r09, count only: how many cases, days and places the parts need, and how far they are the same (share-days in common, links of their
daily leads). A part's day is a mean over its open cases of (side x move less like shares); every day carries one random sign, the same for all parts,
drawn without a seed and not kept; only second moments are printed. No mean, no sign, no price after 2021."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ml_small_occasions"
FIRST, CUT = pd.Timestamp("2017-02-01"), pd.Timestamp("2021-12-31")
MAIN = ["results", "IS02B", "NC01B2", "NC09C", "NC01C", "NC08", "V_break", "V_round", "R1_triangle", "V_air", "B_traded", "A3_sectors", "P04B"]


def cases():
    x = pd.concat([pd.read_parquet(OUT / f"cases_{k}.parquet") for k in ("maps", "minutes", "panel")], ignore_index=True)
    x = x[(x.entry >= FIRST) & (x.exit <= CUT)].reset_index(drop=True)
    for c in ("signal", "entry", "exit"):
        x[c] = x[c].astype("datetime64[ns]")
    return x


def tables():
    """Day x share: close-to-close move and open-to-close move, each also less like shares (same third of traded money and of 60-day swing)."""
    lim = [("date", ">=", pd.Timestamp("2016-09-01")), ("date", "<=", CUT)]
    rd = lambda n: pd.read_parquet(S / f"ext/us_panel/{n}.parquet", filters=lim)
    c, p, v, o = rd("close"), rd("price"), rd("volume"), rd("open")
    for t in (c, p, v, o):
        if t.index.name != "date":
            t.set_index("date", inplace=True)
    r = (c / c.ffill().shift() - 1)
    usd = (p * v).rolling(63, min_periods=40).median().shift(1)
    sd = r.rolling(60, min_periods=42).std().shift(1)
    ok = (p.shift(1) >= 5) & (usd >= 5e6) & (sd > 0) & r.notna()
    r = r.where(r.abs() < 3).fillna(0.)
    # the open is on the scale of the level (total return) or of the trades; the move inside the day needs one scale only
    i = (c / o - 1)
    i = i.where(i.abs() < 1)
    cell = (np.ceil(usd.where(ok).rank(axis=1, pct=True) * 3) * 10 + np.ceil(sd.where(ok).rank(axis=1, pct=True) * 3))
    out = {}
    for k, m in (("night", r), ("day", i.fillna(0.))):
        a, g = m.to_numpy(), cell.to_numpy()
        like = np.full(a.shape, np.nan)
        for u in np.unique(g[np.isfinite(g)]):
            q = (g == u) & np.isfinite(m.to_numpy())
            n = q.sum(1)
            mu = np.where(n >= 5, np.where(q, a, 0).sum(1) / np.maximum(n, 1), np.nan)
            like = np.where(q, mu[:, None], like)
        allm = np.nanmean(np.where(ok.to_numpy(), a, np.nan), axis=1)
        like = np.where(np.isfinite(like), like, allm[:, None])
        out[k], out[k + "_less"] = a.astype("float32"), (a - like).astype("float32")
    # funds of IN01 are not in the panel: their own table, less the mean of the eighteen
    e = pd.read_parquet(S / "ext/etf_daily/clean/daily.parquet", columns=["date", "ticker", "adj_close"], filters=[("date", "<=", CUT), ("date", ">=", pd.Timestamp("2016-09-01"))]).reset_index()
    e = e[e.ticker.isin("IWM DIA MDY XLK XLF XLE XLV XLY XLP XLI XLB XLU SMH XBI KRE EEM EFA FXI".split())].pivot(index="date", columns="ticker", values="adj_close").reindex(c.index).pct_change(fill_method=None).fillna(0.)
    names = list(c.columns) + ["fund:" + k for k in e.columns]
    out["night"] = np.hstack([out["night"], e.to_numpy("float32")])
    out["night_less"] = np.hstack([out["night_less"], e.sub(e.mean(axis=1), axis=0).to_numpy("float32")])
    pad = np.zeros((len(c), e.shape[1]), "float32")
    out["day"], out["day_less"] = np.hstack([out["day"], pad]), np.hstack([out["day_less"], pad])
    return c.index, names, out


def place(x, days, names):
    x = x.copy()
    x.loc[x.part.eq("IN01"), "label"] = "fund:" + x.label
    x["i"] = pd.Index(names).get_indexer(x.label)
    x["a"], x["b"] = days.get_indexer(x.entry), days.get_indexer(x.exit)
    return x


def held(x, shape):
    """Net share-days: +1 bought, -1 sold, on the days that bring a move (day after the entry to the exit; the day itself inside a day)."""
    h = np.zeros(shape, "int16")
    q = x[x.i >= 0]
    for a, b, i, s in zip(q.a, q.b, q.i, q.side):
        h[a if a == b else a + 1: b + 1, i] += s
    return h


def main():
    x = cases()
    days, names, T = tables()
    x = place(x, days, names)
    print("cases without a price series:", x[x.i < 0].groupby("part").size().to_dict())
    f, n = days.searchsorted(FIRST), len(days)
    years = (n - f) / 252
    H, rows, D = {}, [], {}
    for k in MAIN + ["IN01", "P10C"]:
        y = x[x.part == k]
        h = held(y, (n, len(names)))
        H[k] = np.sign(h).astype("int8")
        day = bool((y.a == y.b).all())
        m = T["day_less" if day else "night_less"]
        g = np.abs(h).sum(1)
        with np.errstate(invalid="ignore", divide="ignore"):
            D[k] = np.where(g > 0, (h * m).sum(1) / np.maximum(g, 1), np.nan)[f:]
        per = y.groupby("entry").size()
        rows.append({"part": k, "cases a year": round(len(y) / years), "days with a case": int(per.size), "of": n - f, "most on one day": int(per.max()), "held, sessions": 0 if day else int(round((y.b - y.a).mean())),
                     "open at once, mean": round(g[f:].mean(), 1), "days with none open %": round(100 * (g[f:] == 0).mean()), "bought %": round(100 * (y.side > 0).mean()), "in 2020 %": round(100 * (y.entry.dt.year == 2020).mean())})
    print(pd.DataFrame(rows).to_string(index=False))
    P = MAIN + ["IN01", "P10C"]
    same = pd.DataFrame(index=P, columns=P, dtype=float)
    opp, more = same.copy(), same.copy()
    tot = {k: np.abs(H[k][f:]).sum() for k in P}
    live = max(1, int((np.abs(T["night"][f:, :]) > 0).sum(1).mean()))
    for a in P:
        for b in P:
            if a == b:
                continue
            s = min(a, b, key=lambda k: tot[k])
            big = b if s == a else a
            A, B = H[a][f:], H[b][f:]
            same.loc[a, b] = 100 * ((A * B) > 0).sum() / tot[s]
            opp.loc[a, b] = 100 * ((A * B) < 0).sum() / tot[s]
            # what mere size gives: on each day of the smaller one, the share of all shares that the larger one holds on the same side
            q = H[s][f:]
            e = 0.
            for z in (1, -1):
                e += ((q == z).sum(1) * ((H[big][f:] == z).sum(1) / live)).sum()
            more.loc[a, b] = same.loc[a, b] / (100 * e / tot[s]) if e > 0 else np.nan
    pd.set_option("display.width", 250)
    print("\nshare-days of the smaller part held on the same side by the other, %\n", same.round(0).to_string(na_rep="-"))
    print("\nthe same, on the other side, %\n", opp.round(0).to_string(na_rep="-"))
    print("\nsame side, times what mere size would give (all shares of the panel as the ground)\n", more.round(1).to_string(na_rep="-"))
    z = pd.DataFrame(D)
    z = z.mul(np.random.default_rng().choice([-1., 1.], len(z)), axis=0)
    c = pd.DataFrame({a: {b: (z[a] * z[b]).mean() / np.sqrt((z[a][z[b].notna()] ** 2).mean() * (z[b][z[a].notna()] ** 2).mean()) for b in P} for a in P})
    print("\nlinks of the parts' daily leads (sign random by day)\n", c.round(2).to_string())
    for nm, q in (("main parts", MAIN), ("with the two left out", P)):
        l = np.linalg.eigvalsh(c.loc[q, q].fillna(0).to_numpy()).clip(0)
        print(f"directions, {nm}: {l.sum() ** 2 / (l ** 2).sum():.1f} of {len(q)}")


if __name__ == "__main__":
    sys.exit(main())
