# ruff: noqa  (exploratory search code)
"""IN03 learned: which sessions pay? Evening decision from daily bars, 18 equity funds pooled, next session's return.
Changed BEFORE the first look: daily bars from 2001 instead of the 15:40 state from 2016 (four test years were too few).
Yearly walk-forward: fit on all earlier years (from 2001), first test year 2006, embargo one day by construction.
Position: for each fund long the session if the forecast beats the cost (else flat), 1/18 each."""
import sys
import warnings

from lib import *
import s06_after_down as d

warnings.filterwarnings("ignore")
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

U, ss, c, o, bps = d.U, d.ss, d.c, d.o, d.bps
vix = cbind("VIX")
V = vix.reindex(vix.index.union(ss.index)).ffill().reindex(ss.index)
E2 = etf(("adj_close", "adj_open", "high", "low", "close", "volume"), tick=U)
nt = o / c.shift(1) - 1
sd = ss.rolling(60, min_periods=40).std()
hl = (E2["close"] - E2["low"]) / (E2["high"] - E2["low"])


def feats():
    f = {"s1": ss / sd, "s2": ss.shift(1) / sd, "s5": ss.rolling(5).sum() / sd / 5**.5, "n1": nt / sd, "n5": nt.rolling(5).sum() / sd / 5**.5,
         "r20": c.pct_change(20) / sd / 20**.5, "r250": c.pct_change(250) / sd / 250**.5, "ibs": hl - .5,
         "vol": np.log(sd / ss.rolling(250, min_periods=120).std()), "volu": np.log(E2["volume"] / E2["volume"].rolling(20).mean()),
         "rel": (ss.sub(ss["SPY"], axis=0)) / sd}
    com = {"vix": np.log(V / 20), "vixr": np.log(V / V.rolling(20).mean()), "vix1": np.log(V).diff(), "mkt1": ss["SPY"] / sd["SPY"], "dow": pd.Series(ss.index.dayofweek, ss.index).astype(float)}
    X = {k: v.replace([np.inf, -np.inf], np.nan) for k, v in f.items()} | {k: pd.concat([v] * len(U), axis=1, keys=U) for k, v in com.items()}
    X = pd.concat({k: v[U].stack(future_stack=True) for k, v in X.items()}, axis=1)
    return X


def main():
    X = feats()
    y = (ss.shift(-1) / sd).stack(future_stack=True).reindex(X.index).clip(-5, 5)
    ok = X.notna().all(axis=1) & y.notna()
    X, y = X[ok].clip(-8, 8), y[ok]
    dt_ = X.index.get_level_values(0)
    M = {"A ridge": lambda: make_pipeline(StandardScaler(), Ridge(1000)),
         "B trees": lambda: HistGradientBoostingRegressor(max_depth=3, max_iter=100, learning_rate=.05, min_samples_leaf=500, l2_regularization=10, random_state=0),
         "C network": lambda: make_pipeline(StandardScaler(), MLPRegressor(hidden_layer_sizes=(16, 8), alpha=10, max_iter=30, early_stopping=True, random_state=0))}
    nxt = ss.shift(-1)
    for v, mk in ((k, x) for k, x in M.items() if len(sys.argv) < 2 or k[0] in sys.argv[1]):
        out = []
        for yr in range(2006, 2022):
            tr, te = dt_ < pd.Timestamp(f"{yr - 1}-12-31"), dt_.year == yr
            m = mk().fit(X[tr], y[tr])
            out.append(pd.Series(m.predict(X[te]), X.index[te]))
        p = pd.concat(out).unstack()[U]
        ic = p.corrwith(nxt.loc[p.index], axis=1, method="spearman").mean()
        exp = p * sd.loc[p.index]
        pos = exp.gt(2 * bps / 1e4)
        w = pos.astype(float) / len(U)
        q = book(w, nxt.loc[p.index], bps, d.spy.shift(-1).loc[p.index])
        q["always_bp"] = round(nxt.loc[p.index].mean().mean() * 1e4, 1)
        g = (w * nxt.loc[p.index].fillna(0)).sum(axis=1) - (w * bps * 2 / 1e4).sum(axis=1)
        q["years"] = (g.groupby(g.index.year).sum() * 100).round(1).to_dict()
        fear = (V.loc[p.index] > 20)
        q["fear_share_of_positions"] = round(pos[fear].sum().sum() / pos.sum().sum(), 2)
        q["rank_corr_across_funds"] = round(ic, 3)
        rule = ((ss < -.5 * sd) & pd.concat([V > 20] * len(U), axis=1, keys=U)).loc[p.index].astype(float) / len(U)
        gr = (rule * nxt.loc[p.index].fillna(0)).sum(axis=1) - (rule * bps * 2 / 1e4).sum(axis=1)
        q["rule_IN24_same_years"] = stats(gr)["sharpe"]
        q["corr_with_rule"] = round(g.corr(gr), 2)
        log("IN03", v, "2006..2021 out of fit", q)


if __name__ == "__main__":
    main()
