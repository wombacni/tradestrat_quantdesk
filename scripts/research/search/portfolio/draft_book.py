# ruff: noqa: E501
"""Portfolio draft: books of the surviving sleeves by the rules of draft.yaml (fixed before any combined figure).

    python draft_series.py all && python draft_book.py

Reads the scratch series of draft_series.py (development only), writes draft_*.csv (statistics, no series) and logs
every book looked at in trials.csv. Forward lines: each sleeve keeps its days, its volatility and its correlations, only
its mean is moved to the expectation of draft.yaml."""

import lib
import numpy as np
import pandas as pd
import screen_risk as sr
import yaml
from draft_series import OUT

C = yaml.safe_load((lib.HERE / "draft.yaml").read_text())
CORE = "mom"


def get(name, col="net"):
    s = pd.read_parquet(OUT / f"{name}.parquet")[col]
    assert s.index[-1] <= lib.HARD_DEFAULT
    return s


RF = get("tbill")
DAYS = RF.index


def half2_weights(names):
    """Money inside half 2: inverse of each sleeve's own volatility over its development days, to the nearest 5%."""
    src = {"ev25": "ev25_market"}  # developed on the US market from 1937
    sd = pd.Series({n: get(src.get(n, n)).std() for n in names})
    w = (1 / sd) / (1 / sd).sum()
    r = (w * 20).round() / 20
    assert abs(r.sum() - 1) < 1e-9, r
    return r


def sleeve(n, days):
    a = C["starts"].get(n, "1900")
    return get(n).loc[a:].reindex(days).fillna(RF.reindex(days))


def weights(one):
    if "base" in one:
        w = weights(C["portfolios"][one["base"]]) * (1 - sum(one["add"].values()))
        return pd.concat([w, pd.Series(one["add"])])
    return pd.concat([pd.Series({CORE: 0.5}), half2_weights(one["half2"]) / 2])


def run(X, w0, bps=None):
    """Money at w0 at every month end, drifting in between; the rest of the money in T-bills."""
    bps = C["bps"] if bps is None else bps
    me, rf = sr.month_ends(X.index).to_numpy(), RF.reindex(X.index).to_numpy()
    w0 = np.asarray(w0, float)
    w, out, turn = w0.copy(), [], 0.0
    for t, x in enumerate(X.to_numpy()):
        r = w @ x + (1 - w.sum()) * rf[t]
        w = w * (1 + x) / (1 + r)
        c = 0.0
        if me[t]:
            c = np.abs(w - w0).sum()
            w = w0.copy()
        turn += c
        out.append((1 + r) * (1 - c * bps / 1e4) - 1)
    s = pd.Series(out, X.index)
    s.attrs["turn"] = turn / len(X) * 252
    return s


def frame(w, a, z):
    days = DAYS[(DAYS >= a) & (DAYS <= z)]
    return pd.DataFrame({n: sleeve(n, days) for n in w.index})


def facts(r):
    rf, spy = RF.reindex(r.index), get("SPY").reindex(r.index)
    y = (1 + r).groupby(r.index.year).prod() - 1
    b = np.cov(r - rf, spy - rf)[0, 1] / (spy - rf).var()
    m = (1 + r).resample("ME").prod() - 1
    return {**lib.summary(r, rf), "worst year": y.min(), "which": int(y.idxmin()), "worst month": m.min(), "beta": b}


def months(ix):
    k = ix.to_period("M")
    cut = np.flatnonzero(np.r_[True, k[1:] != k[:-1]])
    return np.split(np.arange(len(ix)), cut[1:])


def draws(ix, n, block, seed, length=None):
    """Row numbers of n histories made of blocks of ``block`` whole calendar months (circular)."""
    M, g = months(ix), np.random.default_rng(seed)
    want = length or len(M)
    for _ in range(n):
        s = g.integers(0, len(M), -(-want // block))
        k = ((s[:, None] + np.arange(block)).ravel()[:want]) % len(M)
        yield np.concatenate([M[i] for i in k])


def stat3(v, rf):
    """(return, Sharpe, loss) of every column."""
    c = np.cumsum(np.log1p(v), axis=0)
    e = v - rf[:, None]
    dd = (np.exp(c - np.maximum(np.maximum.accumulate(c, axis=0), 0)) - 1).min(0)
    return np.exp(c[-1] / len(v) * 252) - 1, e.mean(0) / e.std(0, ddof=1) * 252**0.5, dd


def boot(R, length=None, n=None):
    b = C["bootstrap"]
    v, rf = R.to_numpy(), RF.reindex(R.index).to_numpy()
    return np.array([stat3(v[i], rf[i]) for i in draws(R.index, n or b["draws"], b["block_months"], b["seed"], length)])


def premium(which):
    a = C["market_premium"][which]
    b = C["bond_premium"][which]
    if a == "long_run":
        a = get("market_excess_1963").mean() * 25200
    if b == "long_run":
        u = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"]
        u = u[(u.index >= "1963") & (u.index <= lib.HARD_DEFAULT)]
        b = (u - lib.tbill(u.index)).mean() * 25200
    return a, b


def target(n, which, x):
    """Expected points a year above T-bills of one sleeve; x its excess returns of the window."""
    text = str(C["forward"][n][which])
    if text.startswith("sharpe"):
        return float(text.split()[1]) * x.std() * 252**0.5 * 100
    expo = 0.68 if n == "ev25" else (get(n, "pos").reindex(x.index).mean() if n in ("mom", "ea03") else np.nan)
    return float(eval(text, {"premium": premium(which)[0], "exposure": expo}))  # noqa: S307 (own file)


def moved(X, which):
    """The sleeves with their means moved to the expectation; days on which a sleeve did not exist are bills."""
    Y, T = X.copy(), {}
    rf = RF.reindex(X.index)
    for n in X:
        live = X.index >= C["starts"].get(n, "1900")
        x = (X[n] - rf)[live]
        T[n] = target(n, which, x)
        Y.loc[live, n] = X[n][live] - x.mean() + T[n] / 25200
        if not live.all():  # expectation: the sleeve exists on all days; its share earns the expected mean before too
            Y.loc[~live, n] += T[n] / 25200
    return Y, T


def market_moved(ix, which):
    a, b = premium(which)
    rf = RF.reindex(ix)
    out = {}
    for n, t in (("SPY", a), ("QQQ", a), ("6040", 0.6 * a + 0.4 * b)):
        x = get(n).reindex(ix)
        out[n] = x - (x - rf).mean() + t / 25200
    return pd.DataFrame(out)


def main():
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 40)
    rows, trials, corr, leave, fwd, ci = [], [], [], [], [], []

    def add(book, r, note=""):
        f = facts(r)
        rows.append({"book": book, "from": r.index[0].date(), "to": r.index[-1].date(), **f, "note": note})
        trials.append({"idea": "pf_draft", "variant": book, "book": note or "portfolio", "period": f"{r.index[0].date()} {r.index[-1].date()}",
                       "figure": f"cagr {f['cagr']:.3f}, sharpe {f['sharpe']:.2f}, mdd {f['mdd']:.2f}"})

    for name, one in C["portfolios"].items():
        w = weights(one)
        print(name, w.round(4).to_dict())
        a0 = one.get("start", C["start"])
        X = frame(w, a0, one["end"])
        for a in (a0, C["second_start"]) if name in "ABB_de" else (a0,):
            r = run(X.loc[a:], w)
            add(name, r)
            add(name, run(X.loc[a:], w, 10), "10 bp between sleeves")
            for b in ("SPY", "QQQ", "6040"):
                add(b, get(b).reindex(r.index), f"beside {name}")
            tb = pd.Series({CORE: 0.5})
            add("core half, T-bills", run(X.loc[a:, [CORE]], tb), f"beside {name}")
            f = facts(r)
            add("SPY and T-bills at the same beta", lib.blend(get("SPY").reindex(r.index), RF.reindex(r.index), f["beta"]), f"beside {name}")
            if name in ("A", "B"):
                for lab, src in (("unemployment gate", "mom_gate"), ("no filter", "mom_plain"), ("SPY instead of momentum", "SPY")):
                    Z = X.loc[a:].copy()
                    Z[CORE] = get(src).reindex(Z.index)
                    add(f"{name} with {lab}", run(Z, w), "comparison line")
        r = run(X, w)
        rf = RF.reindex(X.index)
        # correlation of the sleeves, monthly, where both exist
        E = X.copy()
        for n in E:
            E.loc[E.index < C["starts"].get(n, "1900"), n] = np.nan
        E = E.assign(SPY=get("SPY").reindex(X.index))
        m = (1 + E).resample("ME").prod(min_count=15) - 1
        m = m.where(E.notna().resample("ME").mean() > 0.9)
        c = m.corr(min_periods=12)
        corr.append(c.assign(portfolio=name))
        # what each sleeve carries
        full = facts(r)
        for n in w.index:
            keep = w.drop(n)
            q = facts(run(X[keep.index], keep))
            s = facts(sleeve(n, X.index))
            leave.append({"portfolio": name, "sleeve": n, "money": w[n], "points a year": w[n] * (X[n] - rf).mean() * 25200,
                          "return": full["cagr"], "without": q["cagr"], "loss": full["mdd"], "loss without": q["mdd"],
                          "sharpe": full["sharpe"], "sharpe without": q["sharpe"], "own return": s["cagr"], "own vol": s["vol"], "own loss": s["mdd"]})
        # intervals
        B = pd.DataFrame({"book": r, "SPY": get("SPY").reindex(r.index), "6040": get("6040").reindex(r.index),
                          "core and bills": run(X[[CORE]], [0.5]), "blend": lib.blend(get("SPY").reindex(r.index), rf, full["beta"])})
        D = boot(B)
        for j, b in enumerate(B):
            ci.append({"portfolio": name, "what": b, **{f"{k} {q}": np.percentile(D[:, i, j], q) for i, k in enumerate(("return", "sharpe", "loss")) for q in (2.5, 50, 97.5)}})
        for j, b in list(enumerate(B))[1:]:
            ci.append({"portfolio": name, "what": f"book minus {b}", **{f"{k} {q}": np.percentile(D[:, i, 0] - D[:, i, j], q) for i, k in enumerate(("return", "sharpe", "loss")) for q in (2.5, 50, 97.5)},
                       "owner": float(((D[:, 0, 0] >= D[:, 0, j]) & (D[:, 2, 0] >= D[:, 2, j] * 2 / 3)).mean())})
        # forward
        for which in ("central", "low"):
            Y, T = moved(X, which)
            K = market_moved(X.index, which)
            y = run(Y, w)
            lines = pd.DataFrame({name: y, "core half, T-bills": run(Y[[CORE]], [0.5]), "without the core": run(Y.drop(columns=CORE), w.drop(CORE)),
                                  **{k: K[k] for k in K}, "SPY and T-bills at the same beta": lib.blend(K["SPY"], rf, full["beta"])})
            H = boot(lines, length=120, n=2000)
            for j, b in enumerate(lines):
                s = lines[b]
                fwd.append({"portfolio": name, "case": which, "line": b, "above bills": (s - rf).mean() * 25200, "growth above bills": (lib.cagr(s) - lib.cagr(rf)) * 100,
                            "vol": s.std() * 252**0.5, "sharpe": lib.sharpe(s, rf), "loss same days": lib.max_dd(s), "10y loss median": np.median(H[:, 2, j]),
                            "10y loss 5%": np.percentile(H[:, 2, j], 5), "p trails bills 10y": float((H[:, 1, j] < 0).mean()),
                            "p return above SPY": float((H[:, 0, j] >= H[:, 0, 3]).mean()), "p owner": float(((H[:, 0, j] >= H[:, 0, 3]) & (H[:, 2, j] >= H[:, 2, 3] * 2 / 3)).mean()),
                            "sleeves": {k: round(v, 1) for k, v in T.items()} if b == name else ""})
    for nm, d in (("books", rows), ("leave_one_out", leave), ("intervals", ci), ("forward", fwd)):
        d = pd.DataFrame(d)
        d.to_csv(lib.HERE / f"draft_{nm}.csv", index=False, float_format="%.4f")
        print("\n", nm)
        print(d.round(3).to_string(index=False))
    c = pd.concat(corr)
    c.to_csv(lib.HERE / "draft_correlations.csv", float_format="%.3f")
    print(c.round(2).to_string())
    print("premiums", {k: [round(float(v), 2) for v in premium(k)] for k in ("central", "low")})
    lib.log_trial(trials)


if __name__ == "__main__":
    main()
