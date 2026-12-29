# ruff: noqa: E501
"""Round crypto-r04, question 4: number of cases and the chance to see an effect. Outcomes serve for the scatter only: each is centred within its year at once,
no mean of a rule is printed or kept. Days to 31 December 2024. Stakes fixed and fully paid; a short is closed at the first daily close 90% above its entry and loses the stake.

A = event: S (known two days late) rose by 10% or more within seven days; one case a coin in 28 days.
B = ranked: every Monday all coins whose S grew by 10% or more in 91 days (B2: the fifth with the fastest growth, at least 2%), held 28 days.
Against each case: the five coins nearest in age and dollars traded whose S grew by less than 1% in 91 days, for the same money."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

sys.path[:0] = [str(Path(__file__).parent)]
from r04_count import D, panel  # noqa: E402

H, Z = 28, 1.645


def chance(effect: float, error: float) -> float:
    return 100 * norm.cdf(effect / error - Z)


def nw_error(x: np.ndarray, lags: int) -> float:
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return s**.5 / len(x)


def main() -> None:
    P = panel()
    ok, S, f, q = P["ok"], P["S"].reindex(columns=P["close"].columns), P["fill_last"].where(P["close"].notna()), P["usd"]
    bn = pd.read_csv(D.parents[1] / "nl_results/crypto_base/dev/coins.csv", parse_dates=["first"])
    um = bn[bn.market == "um"].drop_duplicates("symbol").set_index("symbol")
    born = bn.groupby("asset")["first"].min()
    age = {c: (born.get(um.at[c, "asset"]) if c in um.index else f[c].first_valid_index()) for c in f.columns}
    g91, g7, g28 = S / S.shift(91) - 1, S / S.shift(7) - 1, S / S.shift(28) - 1
    path = f.ffill(limit=H)
    fh = P["funding_held"].fillna(0)
    hs = P["hs"].ffill(limit=5).fillna(20e-4)
    still = ok & (g91.abs() < .01)

    def one(d, c):
        i = f.index.get_loc(d)
        if i + H >= len(f):
            return None
        seg = path.iloc[i:i + H + 1]
        e = still.loc[d]
        pool = [x for x in e.index[e] if x != c and np.isfinite(seg[x].iloc[0])]
        if len(pool) < 10 or not np.isfinite(seg[c].iloc[0]):
            return None
        la = np.log([max((d - age[x]).days, 1) if pd.notna(age[x]) else 1000 for x in pool])
        lq = np.log(q.loc[d, pool].to_numpy())
        ac = np.log(max((d - age[c]).days, 1)) if pd.notna(age[c]) else np.log(1000)
        near = np.argsort((la - ac)**2 / la.var() + (lq - np.log(q.at[d, c]))**2 / lq.var())[:5]
        mates = [pool[k] for k in near]
        rel = (seg[c] / seg[c].iloc[0]).to_numpy()
        lost = np.nanmax(rel) >= 1.9
        short = -1.0 if lost else 1 - rel[~np.isnan(rel)][-1]
        lg = np.nanmean([(seg[x].dropna().iloc[-1] / seg[x].iloc[0]) - 1 for x in mates])
        return {"day": d, "coin": c, "out": short + lg, "lost_any": lost, "fund_short": fh[c].iloc[i:i + H].sum(), "fund_long": -fh[mates].iloc[i:i + H].sum().mean(),
                "cost": 2 * (6e-4 + hs.at[d, c]) + 2 * (6e-4 + hs.loc[d, mates].mean()), "grow": np.log(S[c].iloc[min(i + H, len(S) - 1)] / S.at[d, c]) - np.nanmean(np.log(S[mates].iloc[i + H] / S.loc[d, mates])), "age_c": np.exp(ac), "age_m": np.exp(np.median(la[near])), "usd_c": q.at[d, c], "usd_m": np.median(np.exp(lq[near]))}

    def tell(name, cases, gap):
        d = pd.DataFrame([x for x in (one(*k) for k in cases) if x])
        y = d.day.dt.year
        d["c"] = d.out - d.groupby(y).out.transform("mean")                    # centred at once
        w = d.groupby("day").agg(c=("c", "mean"), n=("c", "size"))
        per = d.groupby(d.day.dt.to_period("W")).c.agg(["sum", "size"])
        clustered = (per["sum"]**2).sum()**.5 / len(d) * (1.25 if gap == "event" else 1)   # weeks as clusters; neighbouring weeks overlap
        err = clustered if gap == "event" else max(nw_error(w.c.to_numpy(), k) for k in (4, 8, 13))   # cohorts overlap four weeks, coins stay longer
        print(f"\n{name}\n  cases by year {d.groupby(y).size().to_dict()}, coins {d.coin.nunique()}, weeks {len(per)}, days of 5 or more at once {(w.n >= 5).mean():.0%}")
        print(f"  age in days, case and mates: {d.age_c.median():.0f}, {d.age_m.median():.0f}; dollars a day, millions {d.usd_c.median() / 1e6:.0f}, {d.usd_m.median() / 1e6:.0f}")
        print(f"  cost of both legs {100 * d.cost.median():.2f}% (mean {100 * d.cost.mean():.2f}); funding over 28 days: short leg mean {100 * d.fund_short.mean():+.2f}%, long leg {100 * d.fund_long.mean():+.2f}%; by year short " + str((100 * d.groupby(y).fund_short.mean()).round(2).to_dict()))
        print(f"  scatter of a case {d.c.std():.0%}; error of the mean {100 * err:.2f} points; seen in 80 of 100: {100 * 2.49 * err:.1f} points a case")
        g = d.grow.replace([np.inf, -np.inf], np.nan).dropna()
        dil = float(g.clip(-.5, .5).mean())
        print(f"  supply grows on in the 28 days held, more than the mates': mean {100 * dil:.1f}% (single cases cut at 50%), median {100 * g.median():.1f}%: what a price that falls one for one with supply would bring")
        years = len(per) / 52
        print(f"  that size is seen in {chance(dil, err):.0f} of 100, after cost {chance(dil - d.cost.mean(), err):.0f}; in 23 months more like 2024 alone: 4.85% {chance(.0485 - d.cost.mean(), err * (years / 1.9)**.5):.0f}, half {chance(.0485 / 2 - d.cost.mean(), err * (years / 1.9)**.5):.0f}, that size {chance(dil - d.cost.mean(), err * (years / 1.9)**.5):.0f} (after cost)")
        for full in (.0485,):
            print(f"  chance in 100 at 4.85% a case {chance(full, err):.0f}, at half {chance(full / 2, err):.0f}; after cost {chance(full - d.cost.mean(), err):.0f} and {chance(full / 2 - d.cost.mean(), err):.0f}")
        per_year = 365 / H
        dev = w.c.std() / 2 * per_year**.5
        print(f"  whole book, half short half long, all paid: 4.85% a case would be {100 * per_year * (.0485 - d.cost.mean()) / 2:.0f}% a year before funding, half of it {100 * per_year * (.0485 / 2 - d.cost.mean()) / 2:.0f}%; swing of one cohort a year {dev:.0%}")
        return d

    wk = f.index[(f.index.day_of_week == 0) & (f.index >= "2021-04-05")]
    ev, last = [], {}
    for d in f.index[f.index >= "2021-01-15"]:
        for c in ok.columns[(ok.loc[d] & (g7.loc[d] >= .10)).to_numpy()]:
            if c not in last or (d - last[c]).days >= H:
                ev.append((d, c))
                last[c] = d
    tell("A event, supply up 10% in seven days", ev, "event")
    tell("B ranked, supply up 10% in 91 days", [(d, c) for d in wk for c in ok.columns[(ok.loc[d] & (g91.loc[d] >= .10)).to_numpy()]], "rank")
    top = g91.where(ok).rank(axis=1, pct=True)
    tell("B2 fastest fifth, at least 2%", [(d, c) for d in wk for c in ok.columns[(ok.loc[d] & (top.loc[d] > .8) & (g91.loc[d] >= .02)).to_numpy()]], "rank")

    print("\nHow a choice lasts (supply only): coins up 10% or more in 91 days, their growth in the next 91 days")
    nx = S.shift(-91) / S - 1
    for y in range(2021, 2025):
        a = g91.loc[wk[wk.year == y]].where(ok) >= .10
        b = still.loc[wk[wk.year == y]]
        A, B = nx.loc[a.index].where(a).stack().dropna(), nx.loc[b.index].where(b).stack().dropna()
        print(f"  {y}: chosen, median {A.median():.1%}, again 10% or more {(A >= .1).mean():.0%}, exactly zero {(A.abs() < 1e-6).mean():.0%} | standing still: 10% or more next {(B >= .1).mean():.0%}, exactly zero {(B.abs() < 1e-6).mean():.0%}")
    rk = g28.where(ok).rank(axis=1)
    print("  rank of 28-day growth against that 28 days later:", round(rk.loc[wk].corrwith(rk.shift(-28).loc[wk], axis=1).mean(), 2))
    from crypto_signals import signals
    sig, *_ = signals(P)
    ag = pd.DataFrame({c: [(d - age[c]).days if pd.notna(age[c]) else np.nan for d in wk] for c in f.columns}, index=wk)
    x = g91.where(ok).loc[wk]
    print("  rank of 91-day growth against known signals (60 largest) and age, dollars (all):", {k: round(float(x.corrwith(v.loc[wk], axis=1, method="spearman").mean()), 2) for k, v in {**sig, "age": ag, "dollars": q}.items()})
    # any liquid coin, not the rule's: how often does it nearly double within 28 days
    up = (path.rolling(H).max().shift(-H) / f).loc[wk].where(ok.loc[wk]).stack().dropna()
    print("  any eligible coin 90% higher at some close within 28 days:", {y: f"{x:.1%}" for y, x in (up >= 1.9).groupby(up.index.get_level_values(0).year).mean().items()})


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
