# ruff: noqa: E501
"""Job 2: risk and drawdown control for the momentum books. Forms fixed before the first look (26 Dec 2026).

Books: W the published value-weighted top tenth of US stocks by 12-2 month return (French, daily, gross; 1928-11
to 2021-12, the long sample that decides), N5 and S5 the desk's five-name books (frozen parameters, lag 1, net).
Each form is a daily path of weights on (book, index, hiding place), the rest in T-bills. Decision on data through
the close of t-1, traded at the close of t, earns from t+1. Monthly forms are decided on the last session of the
month. Costs per unit of weight moved: 5 bp (N5, S5), 10 bp (W); doubled beside. Above 1.0: T-bill + 2.5%.

Judged against the same book at the same average weights held constant (the timing gain), against the constant share
of the plain book with the same largest loss, and against 1,000 rotations of the form's own weight path in time (same
exposures, same persistence, wrong dates). The owner's measure: return at least the plain book's, largest loss at most
two thirds of it.
"""

import json
import sys

import lib
import numpy as np
import pandas as pd

FORMS = {
    # volatility sizing of the whole book; the target is the book's own median volatility so far (no hindsight)
    "vol_cap1": "volatility over 126 days against its own past median, never above 1.0, monthly (Barroso, Santa-Clara)",
    "vol_cap15": "the same, up to 1.5 times with financing",
    "var_cap15": "past median variance over the variance of 21 days, up to 1.5 times, monthly (Moreira, Muir)",
    # filters on the whole market
    "trend_out": "index under its 200-day average at month end: T-bills",
    "trend_half": "the same, half the book stays",
    "turn_out": "out only if the index lost over 12 months AND over 1 month (turning points)",
    "breadth_out": "fewer than half of 48 industries above their own 200-day average: T-bills",
    # crash states of momentum
    "panic_half": "index lost over 24 months and its volatility is above its past median: half (Daniel, Moskowitz)",
    "panic_index": "the same state: hold the index instead of the winners",
    "down_index": "index lost over 24 months: hold the index instead (Cooper, Gutierrez, Hameed)",
    # the book's own drawdown
    "dd_half": "book 20% under its 252-day high: half, back at 10%, daily",
    "dd_time": "book 20% under: half, back at the first month end with a gain over 63 days",
    "dd_linear": "share = 1 minus drawdown / 40%, monthly (Grossman, Zhou, in spirit)",
    # where to hide when trend_out is out
    "hide_bonds": "trend_out, 10-year Treasuries instead of T-bills",
    "hide_trend": "trend_out, the desk's ETF trend sleeve instead of T-bills (2008-2018 only)",
}


def month_ends(ix):
    m = ix.to_period("M")
    last = np.append(m[1:] != m[:-1], False)  # the final day of the sample counts as no month end
    return pd.Series(last, index=ix)


def monthly(sig, start):
    """Value known at the close of t-1, taken on the last session t of a month, held from t+1."""
    s = sig.shift(1).where(month_ends(sig.index))
    return s.ffill().shift(1).fillna(start)


def level(r):
    return (1 + r).cumprod()


def exposures(book, idx, ind, name):
    """DataFrame of weights (book, index, hide) held on each day; the rest is T-bills."""
    ix = book.index
    b = level(book)
    m = level(idx)
    lost12, lost1, lost24 = (m / m.shift(k) - 1 < 0 for k in (252, 21, 504))
    under = (m < m.rolling(200).mean()) & m.rolling(200).mean().notna()
    one = pd.Series(1.0, index=ix)
    zero = 0 * one
    w_idx, w_hide = zero, zero

    def out(state, to):  # state on the index calendar -> weight 1 or `to`
        s = pd.Series(np.where(state, to, 1.0), index=state.index)
        return monthly(s, 1.0).reindex(ix).fillna(1.0)

    if name in ("vol_cap1", "vol_cap15", "var_cap15"):
        n, p, cap = (
            (21, 2, 1.5) if name == "var_cap15" else (126, 1, 1.0 if name == "vol_cap1" else 1.5)
        )
        v = book.rolling(n).std() ** p
        e = monthly((v.expanding(252).median() / v).clip(upper=cap), 1.0)
    elif name in ("trend_out", "hide_bonds", "hide_trend"):
        e = out(under, 0.0)
        if name != "trend_out":
            w_hide = 1 - e
    elif name == "trend_half":
        e = out(under, 0.5)
    elif name == "turn_out":
        e = out(lost12 & lost1, 0.0)
    elif name == "breadth_out":
        lv = level(ind)
        ma = lv.rolling(200).mean()
        share = (lv > ma).where(ma.notna()).mean(axis=1)
        e = out(share < 0.5, 0.0)
    elif name in ("panic_half", "panic_index", "down_index"):
        v = idx.rolling(126).std()
        state = lost24 if name == "down_index" else lost24 & (v > v.expanding(252).median())
        e = out(state, 0.5 if name == "panic_half" else 0.0)
        if name != "panic_half":
            w_idx = 1 - e
    else:
        dd = b / b.rolling(252, min_periods=1).max() - 1
        if name == "dd_linear":
            e = monthly((1 + dd / 0.4).clip(0, 1), 1.0)
        else:
            me, gain, on, s = month_ends(ix).to_numpy(), (b / b.shift(63) - 1).to_numpy(), True, []
            for i, d in enumerate(dd.to_numpy()):
                if on and d < -0.2:
                    on = False
                elif not on and (d > -0.1 if name == "dd_half" else (me[i] and gain[i] > 0)):
                    on = True
                s.append(1.0 if on else 0.5)
            e = pd.Series(s, index=ix).shift(2).fillna(1.0)
    return pd.DataFrame({"book": e, "index": w_idx, "hide": w_hide})


def path(w, R, rf, bps):
    """Net daily return of a weight path. w, R: arrays (days, 3)."""
    inv = w.sum(1)
    turn = np.abs(np.diff(w, axis=0, prepend=w[:1])).sum(1)
    return (w * R).sum(1) + (1 - inv) * rf - np.maximum(
        inv - 1, 0
    ) * lib.SPREAD / 252 - turn * bps / 1e4, turn


def screen(tag, book, idx, ind, hides, bps, periods, seed=1):
    rf = lib.tbill(book.index)
    plain = lib.summary(book, rf)
    rows = [{"book": tag, "form": "plain", "period": "all", **plain, "avg": 1.0}]
    rng = np.random.default_rng(seed)
    for name in FORMS:
        if name.startswith("hide") and name not in hides:
            continue
        w = exposures(book, idx, ind, name)
        h = hides.get(name, rf)
        days = book.index.intersection(h.index)
        R = pd.DataFrame({"b": book, "i": idx.reindex(book.index), "h": h.reindex(book.index)}).loc[
            days
        ]
        if R.isna().any().any():
            raise ValueError(f"{tag} {name}: missing returns {R.isna().sum().to_dict()}")
        W, Rv, f = w.loc[days].to_numpy(), R.to_numpy(), rf.loc[days].to_numpy()
        r, turn = path(W, Rv, f, bps)
        r2, _ = path(W, Rv, f, 2 * bps)
        const = np.repeat(W.mean(0)[None], len(W), 0)
        c, _ = path(const, Rv, f, 0)
        s, sb = pd.Series(r, days), book.loc[days]
        k = lib.same_loss_share(sb, rf.loc[days], lib.max_dd(r))
        # rotations of the path in time
        rot = []
        for off in rng.integers(252, len(W) - 252, 1000):
            q, _ = path(np.roll(W, off, 0), Rv, f, bps)
            rot.append((q.mean() * 252, lib.max_dd(q)))
        rot = np.array(rot)
        diff = lib.stats.bootstrap_sharpe_diff(s - rf.loc[days], pd.Series(c, days) - rf.loc[days])
        gain = lib.stats.mean_t(pd.Series(r - c, days))
        pl = lib.summary(sb, rf.loc[days])
        rows.append(
            {
                "book": tag,
                "form": name,
                "period": f"{days[0].date()} {days[-1].date()}",
                **lib.summary(s, rf.loc[days]),
                "avg": float(W[:, 0].mean()),
                "turn_a": float(turn.mean() * 252),
                "changes_a": float((turn > 1e-9).mean() * 252),
                "sharpe_2x": lib.sharpe(r2, f),
                "plain_cagr": pl["cagr"],
                "plain_mdd": pl["mdd"],
                "plain_sharpe": pl["sharpe"],
                "const_cagr": lib.cagr(c),
                "const_mdd": lib.max_dd(c),
                "gain_pts": gain["mean_ann"] * 100,
                "gain_t": gain["t"],
                "dsharpe": diff["diff"],
                "dsharpe_lo": diff["lo"],
                "dsharpe_hi": diff["hi"],
                "same_loss_share": k,
                "same_loss_cagr": lib.cagr(lib.blend(sb, rf.loc[days], k)),
                "p_rot_mean": float((rot[:, 0] >= r.mean() * 252).mean()),
                "p_rot_mdd": float((rot[:, 1] >= lib.max_dd(r)).mean()),
                "owner": bool(lib.cagr(r) >= pl["cagr"] and lib.max_dd(r) >= pl["mdd"] * 2 / 3),
                **{
                    f"dS_{a[:4]}": lib.sharpe(s.loc[a:b], rf.loc[days].loc[a:b])
                    - lib.sharpe(pd.Series(c, days).loc[a:b], rf.loc[days].loc[a:b])
                    for a, b in periods
                    if len(s.loc[a:b]) > 500
                },
            }
        )
    return rows


def main():
    mk = lib.market()
    ind = lib.french("48_industry_portfolios_daily__vw_returns_daily")
    ind = ind.where(ind > -0.99)
    W = (
        lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"]
        .loc["1928-11-01":]
        .rename("W")
    )
    ust = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")[
        "ret"
    ]
    ust = ust[ust.index <= lib.HARD_DEFAULT]
    trend = lib.load("xa_trend")
    out = screen(
        "W",
        W,
        mk["mkt"],
        ind,
        {"hide_bonds": ust},
        10,
        [("1928", "1949"), ("1950", "1974"), ("1975", "1999"), ("2000", "2021")],
    )
    for tag, rid, sym in (("N5", "ndx5", "QQQ"), ("S5", "sp5", "SPY")):
        ief = lib.fund("IEF")
        out += screen(
            tag,
            lib.load(rid),
            lib.fund(sym),
            ind,
            {"hide_bonds": ief, "hide_trend": trend},
            5,
            [("2005", "2012"), ("2013", "2021")],
        )
    d = pd.DataFrame(out)
    d.to_csv(lib.HERE / "risk_forms.csv", index=False, float_format="%.4f")
    lib.log_trial(
        [
            {
                "idea": "pf_risk_forms",
                "variant": r["form"],
                "book": r["book"],
                "period": r["period"],
                "figure": f"gain {r['gain_pts']:.2f} pts t {r['gain_t']:.2f}, dSharpe {r['dsharpe']:.2f}, "
                f"mdd {r['mdd']:.2f}",
            }
            for r in out
            if r["form"] != "plain"
        ]
    )


if __name__ == "__main__":
    if sys.argv[1:] == ["forms"]:
        print(json.dumps(FORMS, indent=1))
    else:
        main()
