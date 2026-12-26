# ruff: noqa: E501
"""Job 3: books made of the desk's records with weights from a rule fixed in advance (books.yaml).

python combine.py            all books, correlations (calm and stressed), tables to combo_*.csv
python combine.py add <id>   a new candidate: its correlations with every record and what it adds to each book
Development periods only (lib.load cuts them). Weights: decided on data through the close of t-1 at a month end t,
earned from t+1, drifting in between; 5 bp per unit of weight moved between families (10 bp beside).
"""

import sys

import check_turn
import lib
import numpy as np
import pandas as pd
import screen_risk as sr
import yaml

WIN, MINOBS = 252, 252


def family(ids, days):
    """Equal money in the family's records that exist, reset daily (the records are net of their own costs)."""
    return pd.concat([lib.load(i).reindex(days) for i in ids], axis=1).mean(axis=1)


def rule_weights(X, rule):
    """X: (days, k) returns of the families known at the decision, all complete."""
    k = X.shape[1]
    if rule == "equal":
        return np.full(k, 1 / k)
    sd = X.std(0, ddof=1)
    if rule == "inverse_vol":
        return (1 / sd) / (1 / sd).sum()
    C = np.cov(X, rowvar=False).reshape(k, k)
    w = (1 / sd) / (1 / sd).sum()  # equal risk contribution, fixed point iteration
    for _ in range(500):
        n = w * np.sqrt((w @ C @ w / k) / np.maximum(w * (C @ w), 1e-16))
        n /= n.sum()
        if np.abs(n - w).max() < 1e-10:
            break
        w = 0.5 * (w + n)
    return w


def build(one, window, bps=5, extra=None):
    """Net daily returns, weights after each day's trades and turnover of one book."""
    days = lib.market().loc[window[0] : window[1]].index
    rf = lib.tbill(days)
    sleeves = dict(one["sleeves"])
    if extra:
        sleeves[f"+{extra}"] = [extra]
    F = pd.DataFrame({k: family(v, days) for k, v in sleeves.items()})
    for fam, form in one.get("filter", {}).items():
        e = sr.monthly(check_turn.turn(lib.fund("SPY"), form), 1.0).reindex(days).fillna(1.0)
        F[fam] = e * F[fam] + (1 - e) * rf - e.diff().abs().fillna(0) * bps / 1e4
    X, me = F.to_numpy(), sr.month_ends(days).to_numpy()
    k = X.shape[1]
    w, out, W, T = np.zeros(k), [], [], []
    fixed = np.array([one["fixed"].get(c, 0) for c in F]) if "fixed" in one else None
    if fixed is not None:
        w = fixed.copy()
    for t in range(len(days)):
        x = np.nan_to_num(X[t])
        r = w @ x + (1 - w.sum()) * rf.iloc[t]
        w = w * (1 + x) / (1 + r)  # drift; the rest is T-bills
        turn = 0.0
        if me[t] or (fixed is None and t == 0):
            if fixed is not None:
                new = fixed
            else:
                H = X[max(0, t - WIN) : t]  # through the close of t-1
                ok = (
                    (np.isfinite(H).sum(0) >= MINOBS) & np.isfinite(X[t])
                    if t
                    else np.zeros(k, bool)
                )
                new = np.zeros(k)
                if ok.any():
                    new[ok] = rule_weights(H[:, ok], one["rule"])
            turn = np.abs(new - w).sum()
            w = new.copy()
        out.append((1 + r) * (1 - turn * bps / 1e4) - 1)
        W.append(w)
        T.append(turn)
    return (pd.Series(out, days), pd.DataFrame(W, days, F.columns), pd.Series(T, days), F, rf)


def bench(days):
    spy, qqq, ief = (lib.fund(s).reindex(days) for s in ("SPY", "QQQ", "IEF"))
    me, w, out = sr.month_ends(days).to_numpy(), np.array([0.6, 0.4]), []
    for t, x in enumerate(np.c_[spy, ief]):
        r = w @ x
        w = w * (1 + x) / (1 + r)
        if me[t]:
            w = np.array([0.6, 0.4])
        out.append(r)
    return {"SPY": spy, "QQQ": qqq, "60/40": pd.Series(out, days)}


def versus(r, rf, other, name):
    d = lib.stats.bootstrap_sharpe_diff(r - rf, other - rf)
    return {f"dS_{name}": d["diff"], f"dS_{name}_lo": d["lo"], f"dS_{name}_hi": d["hi"]}


def scaled(r, rf, vol):
    """The book at a constant exposure that gives it this volatility (known only afterwards: a yardstick)."""
    k = vol / (r.std() * 252**0.5)
    return k, lib.blend(r, rf, k)


def run():
    cfg = yaml.safe_load((lib.HERE / "books.yaml").read_text())
    rows = []
    for name, one in cfg["books"].items():
        win = one.get("window", cfg["window"])
        r, w, turn, F, rf = build(one, win)
        r2 = build(one, win, bps=10)[0]
        first = (w.sum(axis=1) > 0).idxmax()
        starts = one.get("report_from", ["2008-03-03", "2009-02-02"])
        for label, a in ((f"from {x[:7]}", pd.Timestamp(x)) for x in starts):
            if first >= a:
                raise ValueError(f"{name}: not invested before {a.date()}")
            x, f = r.loc[a:], rf.loc[a:]
            B = {k: v.loc[a:] for k, v in bench(r.index).items()}
            sing = {i: lib.load(i).reindex(x.index) for i in one.get("singles", ["ndx5", "sp5", "rb_core", "xa_trend"])}
            best = max(sing, key=lambda i: lib.sharpe(sing[i], f))
            k, s = scaled(x, f, B["SPY"].std() * 252**0.5)
            m = lib.stats.newey_west_alpha(x - f, (B["SPY"] - f).rename("spy"))
            rows.append(
                {
                    "book": name,
                    "from": label,
                    **lib.summary(x, f),
                    "sharpe_2x": lib.sharpe(r2.loc[a:], f),
                    "beta_spy": m["betas"]["spy"],
                    "alpha_spy": m["alpha_ann"],
                    "alpha_t": m["t_alpha"],
                    "turn_between": turn.loc[a:].mean() * 252,
                    "best_single": best,
                    **versus(x, f, sing[best], "best"),
                    **versus(x, f, B["SPY"], "SPY"),
                    **versus(x, f, B["60/40"], "6040"),
                    "k_spyvol": k,
                    "cagr_spyvol": lib.cagr(s),
                    "mdd_spyvol": lib.max_dd(s),
                    "last_weights": w.iloc[-1].round(2).to_dict(),
                }
            )
            for b, v in B.items():
                rows.append({"book": b, "from": label, **lib.summary(v, f)})
            for i, v in sing.items():
                rows.append({"book": i, "from": label, **lib.summary(v, f)})
    d = pd.DataFrame(rows).drop_duplicates(["book", "from"])
    d.to_csv(lib.HERE / "combo_books.csv", index=False, float_format="%.4f")
    lib.log_trial(
        [
            {
                "idea": "pf_books",
                "variant": x["book"],
                "book": x["book"],
                "period": f"{x['from']} to 2018",
                "figure": f"sharpe {x['sharpe']:.2f}, cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}",
            }
            for x in d.to_dict("records")
            if x["book"] in cfg["books"]
        ]
    )
    return d


def correlations(ids):
    """Monthly correlations over all common months, and daily ones by a state known the day before (SPY under or
    over its 200-day average); the tail column is the mean return on SPY's worst 5% of days over SPY's own."""
    S = pd.concat([lib.load(i) for i in ids], axis=1, sort=True)
    spy = lib.fund("SPY")
    m = (1 + spy).cumprod()
    stress = (m < m.rolling(200).mean()).shift(1).reindex(S.index).fillna(False).astype(bool)
    mon = (1 + S.fillna(0)).resample("ME").prod() - 1
    mon = mon.where(S.notna().resample("ME").mean() > 0.9)
    s = spy.reindex(S.index)
    tail = {}
    for i in ids:
        x = S[i].dropna()
        z = s.reindex(x.index)
        bad = z <= z.quantile(0.05)
        tail[i] = x[bad].mean() / z[bad].mean()
    return (
        mon.corr(min_periods=24),
        S[~stress].corr(min_periods=250),
        S[stress].corr(min_periods=60),
        pd.Series(tail),
    )


def add(rid):
    cfg = yaml.safe_load((lib.HERE / "books.yaml").read_text())
    ids = [i for i in lib.records() if not i.startswith("_")]
    mon, calm, stress, tail = correlations(ids)
    print(
        pd.DataFrame({"monthly": mon[rid], "calm": calm[rid], "stress": stress[rid]})
        .round(2)
        .to_string()
    )
    print("share of SPY's fall on its worst days:", round(tail[rid], 2))
    x = lib.load(rid)
    win = [
        max(cfg["window"][0], str(x.index[0].date())),
        str(min(lib.HARD["crypto"], x.index[-1]).date()),
    ]
    rows = []
    for name, one in cfg["books"].items():
        if "fixed" in one:
            continue
        own = one.get("window", cfg["window"])
        w = [own[0], min(win[1], own[1])]
        a, *_, rf = build(one, w)
        b, wb, *_ = build(one, w, extra=rid)
        live = wb[f"+{rid}"].gt(0)
        if live.sum() < 250:
            print(name, "less than a year in common")
            continue
        s = live.idxmax()
        a, b, f = a.loc[s:], b.loc[s:], rf.loc[s:]
        rows.append(
            {
                "book": name,
                "from": s.date(),
                "without": lib.sharpe(a, f),
                "with": lib.sharpe(b, f),
                **versus(b, f, a, "add"),
                "mdd without": lib.max_dd(a),
                "mdd with": lib.max_dd(b),
            }
        )
    d = pd.DataFrame(rows)
    lib.log_trial(
        [
            {
                "idea": "pf_add",
                "variant": rid,
                "book": r["book"],
                "period": f"{r['from']} on",
                "figure": f"dSharpe {r['dS_add']:.2f}",
            }
            for r in rows
        ]
    )
    print(d.round(3).to_string(index=False))


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    if sys.argv[1:2] == ["add"]:
        add(sys.argv[2])
    else:
        d = run()
        print(d.round(3).to_string(index=False))
        ids = [i for i in lib.records() if not i.startswith("_")]
        mon, calm, stress, tail = correlations(ids)
        for n, t in (("monthly", mon), ("calm", calm), ("stress", stress)):
            t.round(2).to_csv(lib.HERE / f"combo_corr_{n}.csv")
            print(n, "\n", t.round(2).to_string())
        print("tail beta\n", tail.round(2).to_string())
