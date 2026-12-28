# ruff: noqa: E501
"""Parts 2 and 3: what a scale costs by route (futures, margin loan, 2x fund), forced sales, long falls, whipsaw years and the
two fast crashes day by day, on the US market behind the gates. Writes s3_*.csv."""
import numpy as np
import pandas as pd
import rb
from rb import lib

RT = rb.C["routes"]


def simulate(rm, rf, target, flag, route, m=0.30, sell=True, fund_cost=None):
    """Arrays (days, paths). target[t] = notional over money wanted for day t (set at the close before); flag = month's first day.
    Returns money after each day, equity over assets at each close, number of closes under the maintenance line that led to a sale."""
    T, N = rm.shape
    V, A1, A2 = np.ones(N), np.zeros(N), np.zeros(N)  # money, plain notional, 2x fund held
    out, ratio = np.empty((T, N)), np.full((T, N), np.inf)
    calls, due, low = np.zeros(N, int), np.zeros(N, bool), np.zeros(N, bool)
    kind = "fund" if route == "fund_2x" else ("futures" if route == "futures" else "loan")
    sp = RT[route].get("spread", 0.0) / 25200
    prev = np.zeros(N)
    for t in range(T):
        low, due = low & ~flag[t], due & ~flag[t]  # the month's reset restores the scale
        want = np.where(low, np.minimum(target[t], 1), target[t])
        go = flag[t] | (np.abs(want - prev) > 1e-9)
        if kind == "fund":
            w2 = np.clip(want - 1, 0, 1)
            w1 = want - 2 * w2
            n1, n2 = np.where(go, w1 * V, A1), np.where(go, w2 * V, A2)
            V = V - np.abs(n1 - A1) * 5e-4 - np.abs(n2 - A2) * 10e-4
        else:
            n1, n2 = np.where(go, want * V, A1), A2
            V = V - np.abs(n1 - A1) * 5e-4
        A1, A2, prev = n1, n2, want
        cash = V - A1 - A2
        if kind == "futures":  # the whole notional is rolled: the spread is paid on all of it, the money earns bills
            gain = A1 * (rm[t] - rf[t] - sp) + V * rf[t]
            V, A1 = V + gain, A1 * (1 + rm[t])
        elif kind == "loan":
            V = V + A1 * rm[t] + np.where(cash >= 0, cash * rf[t], cash * (rf[t] + sp))
            A1 = A1 * (1 + rm[t])
        else:
            r2 = np.maximum(2 * rm[t] - rf[t] - fund_cost / 25200, -1)
            V = V + A1 * (rm[t] - 0.07 / 25200) + A2 * r2 + cash * rf[t]
            A1, A2 = A1 * (1 + rm[t]), A2 * (1 + r2)
        dead = V <= 0
        V = np.where(dead, 1e-9, V)
        A1 = np.where(dead, 0, A1)
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio[t] = np.where((A1 > V) & (kind != "fund"), V / A1, np.inf)
        if kind == "loan" and sell:
            low = low | due  # the line was broken at the close before: sold at this close, exposure at most 1 until the month ends
            hit = (ratio[t] < m) & ~due & ~low
            calls += hit
            due = hit
        out[t] = V
    return out, ratio, calls


def flags(ix):
    k = np.asarray(ix.year * 12 + ix.month)
    return np.r_[True, k[1:] != k[:-1]]


def one(d, k, route, m=0.30, gate=True, cost=None):
    c = lambda s: np.asarray(s, float)[:, None]  # noqa: E731
    P = k * (d.expo if gate else pd.Series(1.0, d.index))
    v, q, n = simulate(c(d.bench), c(d.rf), c(P), flags(d.index)[:, None], route, m, fund_cost=cost)
    v = pd.Series(v[:, 0], d.index)
    return v.pct_change().fillna(v.iloc[0] - 1), pd.Series(q[:, 0], d.index), int(n[0])


def fund_cost():
    a = pd.read_parquet(lib.STORE / "ext/etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"]).reset_index()
    a["ticker"] = a.ticker.astype(str)
    a = a[(a.date <= lib.HARD_DEFAULT) & a.ticker.isin(["SPY", "SSO"])].pivot(index="date", columns="ticker", values="adj_close").dropna()
    r = a.pct_change().dropna()
    rf = lib.tbill(r.index)
    x = (2 * r.SPY - rf - r.SSO) * 25200
    print(f"SSO against 2 x SPY less the bill, {r.index[0].date()} to {r.index[-1].date()}: {x.mean():.2f} points a year (first half {x.iloc[:len(x) // 2].mean():.2f}, second {x.iloc[len(x) // 2:].mean():.2f})")
    return float(x.mean())


if __name__ == "__main__":
    pd.set_option("display.width", 250, "display.max_columns", 40, "display.max_rows", 200)
    B = pd.read_pickle(rb.SCRATCH / "books.pkl")
    d = B["index_mix"]
    kl = rb.scale_for_loss(d, lib.max_dd(d.bench))
    sso = fund_cost()
    fc = sso + 0.7
    ks = [1.25, 1.5, 2.0]
    rows, tr = [], [{"idea": "rb_routes", "variant": "SSO against twice SPY less the bill", "book": "SSO", "period": "2006 to 2021", "figure": f"{sso:.2f} points a year"}]
    spans = {"1928-2021": ("1928", "2021"), "1961-2021": ("1961", "2021"), "2006-2021": ("2006-06-22", "2021")}
    for lab, (a, z) in spans.items():
        x = d.loc[a:z]
        for g in (True, False):
            for k in [1.0, *ks] + ([round(kl, 3)] if lab == "1928-2021" and g else []):
                for route in ("daily constant 1.5", "futures", "margin_low", "margin_high", "fund_2x"):
                    if route == "fund_2x" and k > 2:
                        continue
                    if route.startswith("daily"):
                        r, n, q = rb.at(x if g else x.assign(net=x.bench, expo=1.0), k), 0, None
                    else:
                        r, q, n = one(x, k, route, gate=g, cost=fc)
                    rows.append({"period": lab, "gated": g, "scale": k, "route": route, "return": rb.cagr(r), "loss": lib.max_dd(r), "index": rb.cagr(x.bench), "index loss": lib.max_dd(x.bench),
                                 "forced sales": n, "lowest equity share": np.nan if q is None else q.min()})
    t = pd.DataFrame(rows)
    t.to_csv(rb.HERE / "s3_routes.csv", index=False, float_format="%.4f")
    print(t.round(3).to_string(index=False))
    tr += [{"idea": "rb_routes", "variant": f"{'gated' if x.gated else 'not gated'} {x.scale:.2f} times, {x.route}", "book": "US market", "period": x.period, "figure": f"cagr {x['return']:.3f}, mdd {x.loss:.2f}, forced sales {x['forced sales']}"} for _, x in t.iterrows()]
    # a pure 2x fund held through the worst paths
    rows = []
    r2 = 2 * d.bench - d.rf - fc / 25200
    for lab, (a, z) in {**rb.C["episodes"]["bear"], "2008": ["2008-01-01", "2008-12-31"], "1929-09 to 1954-12": ["1929-09-04", "1954-12-31"], "2007-10 to 2013-12": ["2007-10-10", "2013-12-31"]}.items():
        x, y = d.bench.loc[a:z], r2.loc[a:z]
        rows.append({"path": lab, "index": (1 + x).prod() - 1, "twice the index's result": 2 * ((1 + x).prod() - 1), "2x fund": (1 + y).prod() - 1, "index loss": lib.max_dd(x), "fund loss": lib.max_dd(y)})
    t2 = pd.DataFrame(rows)
    print(t2.round(3).to_string(index=False))
    t2.to_csv(rb.HERE / "s3_fund.csv", index=False, float_format="%.4f")
    tr += [{"idea": "rb_routes", "variant": "2x fund held", "book": "US market", "period": x.path, "figure": f"fund {x['2x fund']:.2f}, index {x['index']:.2f}"} for _, x in t2.iterrows()]
    # episodes: gate or no gate at the same scale; and constant leverage at the gate's average exposure
    rows = []
    e = d.expo.mean()
    lines = {"index": d.bench, "mix 1x": d.net, "mix 1.5x": rb.at(d, 1.5), "mix 2x": rb.at(d, 2.0), "trend 1.5x": rb.at(B["index_trend"], 1.5), "turn 1.5x": rb.at(B["index_turn"], 1.5)}
    u = d.assign(net=d.bench, expo=1.0)
    lines |= {"index 1.5x": rb.at(u, 1.5), "index 2x": rb.at(u, 2.0), f"index at {1.5 * e:.2f}x (same average share as mix 1.5x)": rb.at(u, 1.5 * e)}
    w = B["winners_turn"]
    lines |= {"winners filtered 1.3x": rb.at(w, 1.3), "winners unfiltered 1.3x": rb.at(B["winners_plain"], 1.3)}
    a_ = B["portfolio_a"]
    lines |= {"portfolio A 1x": a_.net, "portfolio A 1.5x": rb.at(a_, 1.5), "portfolio A 2x": rb.at(a_, 2.0), "desk momentum filtered 1.3x": rb.at(B["mom"], 1.3)}
    for kind, eps in rb.C["episodes"].items():
        for lab, (a, z) in eps.items():
            rows.append({"kind": kind, "episode": lab, **{n: (1 + r.loc[a:z]).prod() - 1 if r.index[0] <= pd.Timestamp(a) else np.nan for n, r in lines.items()}})
    rows.append({"kind": "all", "episode": "return a year", **{n: rb.cagr(r) for n, r in lines.items()}})
    rows.append({"kind": "all", "episode": "largest loss", **{n: lib.max_dd(r) for n, r in lines.items()}})
    rows.append({"kind": "all", "episode": "worst day", **{n: r.min() for n, r in lines.items()}})
    rows.append({"kind": "all", "episode": "worst five days", **{n: np.expm1(np.log1p(r).rolling(5).sum().min()) for n, r in lines.items()}})
    t3 = pd.DataFrame(rows)
    t3.to_csv(rb.HERE / "s3_episodes.csv", index=False, float_format="%.4f")
    print(t3.set_index("episode").drop(columns="kind").T.round(2).to_string())
    tr += [{"idea": "rb_episodes", "variant": n, "book": "1928 to 2021 or own years", "period": x.episode, "figure": f"{x[n]:.3f}"} for _, x in t3.iterrows() for n in lines if pd.notna(x[n])]
    # the two fast crashes, day by day
    for lab, (a, z) in {"1987": ("1987-10-05", "1987-11-05"), "2020": ("2020-02-19", "2020-04-09")}.items():
        r, q, _ = one(d.loc["1986":"2021"], 1.5, "margin_low")
        r2_, q2, _ = one(d.loc["1986":"2021"], 2.0, "margin_low")
        x = pd.DataFrame({"index": d.bench, "share": d.expo, "mix1.5": r, "mix2": r2_}).loc[a:z]
        for c in ("index", "mix1.5", "mix2"):
            x[f"cum {c}"] = (1 + x[c]).cumprod() - 1
        x["equity/assets 1.5"], x["equity/assets 2"] = q, q2
        x["A 1.5x cum"] = (1 + rb.at(a_, 1.5).loc[a:z]).cumprod() - 1 if lab == "2020" else np.nan
        x["winners filt 1.3 cum"] = (1 + rb.at(w, 1.3).loc[a:z]).cumprod() - 1
        print(lab)
        print((x * 100).round(1).to_string())
    rb.log(tr)
