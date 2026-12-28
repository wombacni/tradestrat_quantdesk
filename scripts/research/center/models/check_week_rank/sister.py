"""The sister's side: her trees, D0, C and D, and who the common coins are. Her functions by
import."""

import json

import numpy as np
import pandas as pd
from common import SCRATCH
from crypto_signals import banded, book, load, returns, signals, sr, weights, z
from select_coins import Data
from sklearn.ensemble import HistGradientBoostingRegressor


def trees(folder):
    """The trees of ``crypto_learn.py`` (trees alone), walk forward by month."""
    P = load(folder, "2024-12-30")
    S, ok, vol, beta, _ = signals(P)
    R = returns(P)
    c, q = P["close"], P["quote"]
    r = c.pct_change(fill_method=None)
    X = {k: z(v) for k, v in S.items()}
    extra = {
        "r1": r,
        "r3": c / c.shift(3) - 1,
        "r7": c / c.shift(7) - 1,
        "r90": c / c.shift(90) - 1,
        "volchg": r.rolling(7).std() / r.rolling(60).std(),
        "amihud": (r.abs() / q).rolling(14).mean(),
        "size": q.rolling(30).median(),
        "beta": beta,
        "high": c / c.rolling(28).max(),
        "fund1": -P["funding_day"],
        "oivol": P["oi"] * c / q.rolling(7).mean(),
        "volu": q.rolling(3).mean() / q.rolling(30).mean(),
    }
    X |= {k: z(v.replace([np.inf, -np.inf], np.nan).where(ok)) for k, v in extra.items()}
    f5 = sum(R.shift(-i) for i in range(5))
    m5 = f5.where(ok).mean(axis=1)
    y = z(((f5.sub(m5, axis=0) - (beta - 1).mul(m5, axis=0)) / vol).where(ok))
    F = np.stack([v.reindex(columns=c.columns).to_numpy() for v in X.values()], axis=2)
    Y, OK, days = y.to_numpy(), ok.to_numpy(), c.index
    pred = np.full(Y.shape, np.nan)
    start = days.get_loc("2020-10-01")
    for m in pd.period_range("2021-07", "2024-12", freq="M"):
        te = np.where(days.to_period("M") == m)[0]
        tr = np.arange(start, te[0] - 6)
        a, b = F[tr], Y[tr]
        g = np.isfinite(b)
        md = HistGradientBoostingRegressor(
            max_iter=150,
            learning_rate=0.03,
            max_leaf_nodes=8,
            min_samples_leaf=400,
            l2_regularization=50,
            random_state=0,
        )
        md.fit(a[g], b[g])
        pred[te] = np.where(
            OK[te], md.predict(F[te].reshape(-1, F.shape[2])).reshape(len(te), -1), np.nan
        )
    PR = z(pd.DataFrame(pred, days, c.columns))
    return {"P": P, "R": R, "ok": ok, "vol": vol, "beta": beta, "PR": PR}


def her_book(t, score, ok, rate, a, b):
    w = weights(score, t["vol"], t["beta"], ok)
    return book(banded(w, ok, rate, 0), t["P"], t["R"]).loc[a:b]


def figures(x):
    eq = np.r_[1.0, np.cumprod(1 + x.net.to_numpy())]
    return {
        "sharpe": float(sr(x.net)),
        "ret": float(x.net.mean() * 365),
        "vol": float(x.net.std() * 365**0.5),
        "loss": float((1 - eq / np.maximum.accumulate(eq)).max()),
        "before_costs": float((x.price + x.funding).mean() * 365),
        "cost": float(x.cost.mean() * 365),
        "funding": float(x.funding.mean() * 365),
        "traded_day": float(x.turn.mean()),
        "days": len(x),
        **{f"sharpe_{y}": float(sr(v)) for y, v in x.net.groupby(x.index.year)},
    }


def at_midnight(data, t, values, mask):
    """A table on (decisions x spot coins) at 00:00, moved to (her days x contracts)."""
    days, cols = t["P"]["close"].index, t["P"]["close"].columns
    col = cols.get_indexer(data.g["um_names"])
    out = np.full((len(days), len(cols)), np.nan)
    for n, when in enumerate(data.dec):
        if when.hour or when not in days:
            continue
        i = days.get_loc(when)
        js = np.flatnonzero(mask[n])
        out[i, col[data.chosen[n, js]]] = values[n, js]
    return pd.DataFrame(out, days, cols)


def main():
    out, series = {}, {}
    own = trees(SCRATCH / "panel_unfilled_0")
    for tag, rate in (("daily", 1), ("half_way", 0.5)):
        x = her_book(
            own,
            own["PR"].where(own["ok"] & own["PR"].notna()),
            own["ok"],
            rate,
            "2021-07-02",
            "2024-12-29",
        )
        out[f"D0 {tag}"], series[f"D0 {tag}"] = figures(x), x.net
    print("D0", json.dumps({k: round(v["sharpe"], 4) for k, v in out.items()}), flush=True)

    data = Data()
    t = trees(SCRATCH / "panel_filled_0")
    # common coins: her 60 at 00:00 that also stand in step 4
    full = signals(load(SCRATCH / "panel_filled_0", "2024-12-31"))[1]  # her ok to the last decision
    col = t["ok"].columns.get_indexer(data.g["um_names"])
    common = np.zeros(data.step4.shape, dtype=bool)
    her = full.to_numpy()
    for n, when in enumerate(data.dec):
        if when.hour == 0:
            i = full.index.get_loc(when)
            js = np.flatnonzero(data.step4[n])
            common[n, js] = her[i, col[data.chosen[n, js]]]
    np.save(SCRATCH / "common.npy", common)
    mine_days = at_midnight(data, t, common.astype(float), common)
    com = mine_days.eq(1.0)
    mix = at_midnight(data, t, np.where(common, data.g["mix_yearly"], np.nan), common)
    ours = z(mix.where(com))
    hers = t["PR"].where(com)
    for name, score in (("C", ours), ("D", hers)):
        for tag, rate in (("daily", 1), ("half_way", 0.5)):
            x = her_book(t, score, com & score.notna(), rate, "2022-01-08", "2024-12-29")
            out[f"{name} {tag}"], series[f"{name} {tag}"] = figures(x), x.net
    print({k: round(v["sharpe"], 4) for k, v in out.items()})
    print("common coins a day", float(common[data.dec.hour == 0].sum(axis=1).mean()))

    # her score at the 00:00 decisions, by spot column (for E and the rank test)
    pr = np.full(data.step4.shape, np.nan)
    vals = t["PR"].to_numpy()
    for n, when in enumerate(data.dec):
        if when.hour == 0:
            i = t["PR"].index.get_indexer([when])[0]  # none on 31 December
            if i < 0:
                continue
            js = np.flatnonzero(common[n])
            pr[n, js] = vals[i, col[data.chosen[n, js]]]
    np.save(SCRATCH / "trees_score.npy", pr)
    (SCRATCH / "sister.json").write_text(json.dumps(out))
    pd.DataFrame(series).to_parquet(SCRATCH / "sister_series.parquet")


if __name__ == "__main__":
    main()
