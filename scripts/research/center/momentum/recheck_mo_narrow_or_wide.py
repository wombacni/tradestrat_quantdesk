# ruff: noqa: E501
"""Independent recomputation of mo_narrow_or_wide from the written plan. ``python recheck_mo_narrow_or_wide.py OUT.json``.

Only the S&P 500 tables come from scripts/research/best_stock/run.py (``load``); everything after that is written here.
Choices where the plan is silent are marked CHOICE. Prints figures only; monthly series go to the folder of OUT (keep it outside the repository).
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/best_stock")]
CFG = yaml.safe_load((ROOT / "config/research/mo_narrow_or_wide.yaml").read_text())
STORE = Path(os.environ["QUANTDESK_STORE"])
END = pd.Timestamp(CFG["end"])
DRAWS = 2000            # caller: enough
SEED = 77123            # own random numbers
N = 3
MARK_SHIFT = 0          # first table: calendar month ends. 1 (set in the comparison only): first session of the next month, the quant's marks


# ---------------------------------------------------------------- small figures
def nwt(x, lags=12):
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return float(x.mean() / (s**0.5 / len(x)))


def cagr(v_end, months):
    return v_end ** (12 / months) - 1


def mdd(v):
    """v: time x draws (or 1-d), starting value included."""
    return (v / np.maximum.accumulate(v, axis=0)).min(axis=0) - 1


def place_figures(V, S, rv, index_v=None, windows=(1, 3, 5, 10)):
    """V: (months+1) x draws of book value (start 1), S, rv: slice and real three, same base."""
    T = len(S) - 1
    r = V[1:] / V[:-1] - 1
    s = S[1:] / S[:-1] - 1
    a = rv[1:] / rv[:-1] - 1
    g = cagr(V[-1], T)
    mean = 12 * r.mean(axis=0)
    act = (r - s[:, None]).std(axis=0, ddof=1)
    k = max(1.0, float((a - s).std(ddof=1) / np.median(act)))
    score = (12 * a.mean() - np.median(mean)) / (mean.std(ddof=1) * k)
    out = {"months": T,
           "slice_cagr": cagr(S[-1], T), "real_cagr": cagr(rv[-1], T), "book_median_cagr": float(np.median(g)),
           "growth_cost_points": 100 * (cagr(S[-1], T) - float(np.median(g))),
           "slice_10000": 10_000 * S[-1], "real_10000": 10_000 * rv[-1], "book_median_10000": 10_000 * float(np.median(V[-1])),
           "slice_mdd_m": float(mdd(S)), "real_mdd_m": float(mdd(rv)), "book_median_mdd_m": float(np.median(mdd(V))),
           "real_sharpe_raw": float(a.mean() / a.std(ddof=1) * 12**0.5), "slice_sharpe_raw": float(s.mean() / s.std(ddof=1) * 12**0.5),
           "lead_slice_points": 1200 * float((a - s).mean()), "lead_slice_t": nwt(a - s),
           "k": k, "score": float(score), "pct_mean": 100 * float((mean < 12 * a.mean()).mean()), "pct_growth": 100 * float((g < cagr(rv[-1], T)).mean()),
           "books_mean_sd_points": 100 * float(mean.std(ddof=1)), "half_active_var_points": 100 * float(0.5 * np.median(act) ** 2 * 12), "windows": {}}
    if index_v is not None:
        b = index_v[1:] / index_v[:-1] - 1
        out |= {"index_cagr": cagr(index_v[-1], T), "index_10000": 10_000 * index_v[-1], "index_mdd_m": float(mdd(index_v)),
                "lead_index_points": 1200 * float((a - b).mean()), "lead_index_t": nwt(a - b)}
    for h in windows:
        n = 12 * h
        if n > T:
            continue
        sw = S[n:] / S[:-n]
        ratio = (V[n:] / V[:-n]) / sw[:, None]
        rr = (rv[n:] / rv[:-n]) / sw
        q = np.percentile(ratio, [10, 50, 90])
        out["windows"][h] = {"behind": float((ratio < 1).mean()), "p10": float(q[0] - 1), "p50": float(q[1] - 1), "p90": float(q[2] - 1),
                             "money_p10_p50_p90_slice": [float(10_000 * x * np.median(sw)) for x in q] + [float(10_000 * np.median(sw))],
                             "real_behind": float((rr < 1).mean()), "real_median": float(np.median(rr) - 1)}
    return out


# ---------------------------------------------------------------- stocks
def stocks_data():
    import run

    d = run.load(CFG["end"])
    close = d["close"].loc[:END].copy()
    member = d["member"].loc[:END].to_numpy(bool)
    days, names = close.index, list(close.columns)
    C = close.to_numpy(float).copy()
    info = {"false_days": []}
    for col, date, _ in CFG["false_days"]:
        k, i = names.index(col), days.get_loc(pd.Timestamp(date))
        prev = np.flatnonzero(np.isfinite(C[:i, k]))[-1]
        ratio = C[i, k] / C[prev, k]
        C[:i, k] *= ratio
        info["false_days"].append([col, date, round(float(ratio - 1), 4)])
    real = np.isfinite(C)
    ends = pd.read_parquet(STORE / "ext/us_panel/ends.parquet")
    table = yaml.safe_load((ROOT / "config/us_panel.yaml").read_text())["delisting"]["tables"]["by_reason_v1"]
    px_fill = pd.DataFrame(C).ffill().to_numpy()
    L = C.copy()
    loss_of, reason_of, ended_at = np.zeros(len(names)), [None] * len(names), np.full(len(names), 10**9)
    charged = []
    for k, n in enumerate(names):
        at = np.flatnonzero(real[:, k])
        if not len(at) or at[-1] >= len(days) - 1:
            continue
        ended_at[k] = at[-1]
        label = re.sub(r"\.(dl|up)(#\d+)?$", "", n)
        e = ends[(ends.label == label) & ((ends["last"] - days[at[-1]]).abs() <= pd.Timedelta(days=CFG["dead_series"]["match_days"])) & (ends["last"] <= END)]
        loss = 0.0
        if len(e):
            x = e.iloc[0]
            loss = float(x.paid) if pd.notna(x.paid) else float(table[x.reason])   # CHOICE: a known payment beats the table (as delisting() does)
            reason_of[k] = x.reason
        loss_of[k] = loss
        L[at[-1] + 1 :, k] = C[at[-1], k] * (1 + loss)
        if loss:
            charged.append([n, str(days[at[-1]].date()), reason_of[k], round(loss, 3)])
    info["series_with_a_loss"] = len(charged)
    info["series_ended"] = int((ended_at < 10**9).sum())
    px = pd.DataFrame(L).ffill().to_numpy()
    spy = d["bench"].loc[:END].ffill().to_numpy(float)
    return days, names, member, real, px, px_fill, spy, ended_at, reason_of, loss_of, info


def stocks():
    days, names, member, real, px, px_fill, spy, ended_at, reason_of, loss_of, info = stocks_data()
    T, K = len(days), len(names)
    ends = pd.Series(np.arange(T), days).groupby([days.year, days.month]).last().to_numpy()
    md = days[ends]
    m0 = int(np.flatnonzero((md.year == 2000) & (md.month == 12))[0])
    sig = [m for m in range(m0, len(ends)) if ends[m] + 1 < T - 1]
    rng = np.random.default_rng(SEED)
    u = np.zeros((DRAWS, K))
    prev = np.zeros(K, bool)
    slices, picks, realp, sizes = {}, {}, {}, []
    for m in sig:
        t, s = ends[m], ends[m - 6]
        ok = member[t] & real[t] & real[s]
        r = np.where(ok, px[t] / px[s] - 1, -np.inf)
        M = int(ok.sum() * 0.10 + 0.5)                                   # CHOICE: a tenth of the rankable, rounded half up
        order = np.argsort(-r, kind="stable")[:M]
        now = np.zeros(K, bool)
        now[order] = True
        new = np.flatnonzero(now & ~prev)
        u[:, new] = rng.random((DRAWS, len(new)))
        prev = now
        slices[m], realp[m] = order, order[:N]
        picks[m] = order[np.argsort(-u[:, order], axis=1)[:, :N]]
        sizes.append((md[m].year, int(ok.sum()), M))
    s_ = pd.DataFrame(sizes, columns=["y", "rankable", "slice"]).groupby("y").mean().round(1)
    info["slice_by_year"] = {int(y): [float(a), float(b)] for y, (a, b) in s_.iterrows()}

    def part(p):
        ms = [m for m in sig if (m - m0 - p) % 6 == 0 and m >= m0 + p]
        # daily values, before costs, and the cost factor in force
        out = {k: (np.ones((T, n), np.float32), np.ones((T, n), np.float32)) for k, n in (("book", DRAWS), ("slice", 1), ("real", 1))}
        money = {k: np.ones(v[0].shape[1]) for k, v in out.items()}
        fac = {k: np.ones(v[0].shape[1]) for k, v in out.items()}
        held = {k: np.zeros((v[0].shape[1], K)) for k, v in out.items()}
        turn = {k: [] for k in out}
        arith, fills_without_price, dead = [], {"slice": 0, "real": 0}, []
        for i, m in enumerate(ms):
            a = ends[m] + 1
            last = i + 1 >= len(ms)
            b = T - 1 if last else ends[ms[i + 1]] + 1
            S = slices[m]
            rel = px[a : b + 1][:, S] / px_fill[a, S]
            M = len(S)
            weights = {}
            W = np.zeros((DRAWS, M))
            where = np.full(K, -1)
            where[S] = np.arange(M)
            np.put_along_axis(W, where[picks[m]], 1 / N, axis=1)
            weights["book"] = W
            weights["slice"] = np.full((1, M), 1 / M)
            w = np.zeros((1, M))
            w[0, where[realp[m]]] = 1 / N
            weights["real"] = w
            fills_without_price["slice"] += int((~real[a, S]).sum())
            fills_without_price["real"] += int((~real[a, realp[m]]).sum())
            for who, ww in (("slice", S), ("real", realp[m])):
                for k in ww:
                    if ended_at[k] < b and not last:
                        dead.append((who, md[m].year, names[k], reason_of[k] or "no entry", float(loss_of[k])))
            if not last and b - a > 100:
                x = rel[-1] - 1
                arith.append((md[m].year, p, x.var(ddof=1) / 2 * (1 / N - 1 / M) / (1 + x.mean()) ** 2))
            for who, ww in weights.items():
                full = np.zeros((ww.shape[0], K))
                full[:, S] = ww
                tn = np.abs(full - held[who]).sum(axis=1)
                turn[who].append(float(tn.mean()))
                fac[who] = fac[who] * (1 - CFG["places"]["stocks"]["cost_bp_side"] * 1e-4 * tn)
                path = money[who] * (rel @ ww.T)
                out[who][0][a : b + 1] = path
                out[who][1][a : b + 1] = fac[who]
                end = ww * rel[-1]
                end /= end.sum(axis=1, keepdims=True)
                held[who] = np.zeros_like(held[who])
                held[who][:, S] = end
                money[who] = path[-1]
        return out, turn, arith, fills_without_price, dead

    parts = [part(p) for p in range(6)]
    info["turnover_a_rebalance"] = {w: float(np.mean([np.mean(p[1][w][1:]) for p in parts])) for w in ("book", "slice", "real")}
    info["fills_without_price"] = {w: sum(p[3][w] for p in parts) for w in ("slice", "real")}
    dead = pd.DataFrame([x for p in parts for x in p[4]], columns=["who", "year", "name", "reason", "loss"])
    dd = dead[dead.year >= 2015]
    info["ended_while_held_signals_2016_on"] = {f"{w}|{r}": int(len(g)) for (w, r), g in dead[dead.year >= 2016].groupby(["who", "reason"])}
    info["ended_while_held_signals_to_2015"] = int(((dead.year <= 2015)).sum())
    info["ended_loss_charged_signals_2016_on"] = sorted({(x.who, x["name"], x.reason, round(x.loss, 3)) for _, x in dd[dd.loss != 0].iterrows()})

    mend = np.minimum(ends + MARK_SHIFT, T - 1)

    def ix(y, mo):
        return int(np.flatnonzero((md.year == y) & (md.month == mo))[0])

    spans = {"2001_2021": (ix(2001, 5), ix(2021, 12)), "2001_2015": (ix(2001, 5), ix(2015, 12)), "2016_2021": (ix(2015, 12), ix(2021, 12))}
    res, series = {"info": info}, {}
    for tag, (i0, i1) in spans.items():
        monthly = mend[i0 : i1 + 1]
        d0, d1 = mend[i0], mend[i1]
        for cost in ("gross", "net"):
            comp, compd = {}, {}
            for who in ("book", "slice", "real"):
                acc_d = 0
                for p in range(6):
                    g, f = parts[p][0][who]
                    v = g[d0 : d1 + 1].astype(float) * (f[d0 : d1 + 1] if cost == "net" else 1.0)
                    v = v / v[0]
                    acc_d = acc_d + v / 6
                comp[who], compd[who] = acc_d[monthly - d0], acc_d
            spym = spy[monthly] / spy[d0]
            # windows start with equal sixths again: from each part's own values
            F = place_figures(comp["book"], comp["slice"][:, 0], comp["real"][:, 0], spym)
            vm = {}
            for who in ("book", "slice", "real"):
                vm[who] = []
                for p in range(6):
                    g, f = parts[p][0][who]
                    vm[who].append(g[monthly].astype(float) * (f[monthly] if cost == "net" else 1.0))
            F["windows"] = {}
            for h in (1, 3, 5, 10):
                n = 12 * h
                if n > len(monthly) - 1:
                    continue
                w = {who: sum(v[n:] / v[:-n] for v in vm[who]) / 6 for who in vm}
                sw = w["slice"][:, 0]
                ratio = w["book"] / sw[:, None]
                rr = w["real"][:, 0] / sw
                q = np.percentile(ratio, [10, 50, 90])
                F["windows"][h] = {"behind": float((ratio < 1).mean()), "p10": float(q[0] - 1), "p50": float(q[1] - 1), "p90": float(q[2] - 1),
                                   "money_p10_p50_p90_slice": [float(10_000 * x * np.median(sw)) for x in q] + [float(10_000 * np.median(sw))],
                                   "slice_worst_best": [float(10_000 * sw.min()), float(10_000 * sw.max())],
                                   "real_behind": float((rr < 1).mean()), "real_median_money": float(10_000 * np.median(w["real"][:, 0]))}
            F |= {"slice_mdd_d": float(mdd(compd["slice"][:, 0])), "real_mdd_d": float(mdd(compd["real"][:, 0])),
                  "book_median_mdd_d": float(np.median(mdd(compd["book"]))), "index_mdd_d": float(mdd(spy[d0 : d1 + 1])),
                  "real_sharpe_daily_raw": float(np.mean(np.diff(compd["real"][:, 0]) / compd["real"][:-1, 0]) / np.std(np.diff(compd["real"][:, 0]) / compd["real"][:-1, 0], ddof=1) * 252**0.5)}
            res[f"{tag}_{cost}"] = F
            if tag == "2001_2021":
                for who in ("slice", "real"):
                    series[f"{who}_{cost}"] = pd.Series(comp[who][1:, 0] / comp[who][:-1, 0] - 1, md[i0 + 1 : i1 + 1])
                series["index"] = pd.Series(spym[1:] / spym[:-1] - 1, md[i0 + 1 : i1 + 1])
    # one start: each start a book of its own, from the same base
    i0, i1 = spans["2001_2021"]
    monthly = mend[i0 : i1 + 1]
    for cost in ("gross", "net"):
        costs, rcagr, scagr = [], [], []
        for p in range(6):
            v = {}
            for who in ("book", "slice", "real"):
                g, f = parts[p][0][who]
                x = g[monthly].astype(float) * (f[monthly] if cost == "net" else 1.0)
                v[who] = x / x[0]
            sc = cagr(v["slice"][-1, 0], i1 - i0)
            costs.append(sc - cagr(v["book"][-1], i1 - i0))
            rcagr.append(float(cagr(v["real"][-1, 0], i1 - i0)))
            scagr.append(float(sc))
        res[f"one_start_{cost}"] = {"growth_cost_points_median": 100 * float(np.median(np.concatenate(costs))),
                                    "growth_cost_points_by_start": [100 * float(np.median(c)) for c in costs],
                                    "real_cagr_by_start": rcagr, "slice_cagr_by_start": scagr}
    ar = pd.DataFrame([x for p in parts for x in p[2]], columns=["y", "p", "c"])
    res["arithmetic_points_a_year"] = {"all_starts": 200 * float(ar.c.mean()), "start_0": 200 * float(ar[ar.p == 0].c.mean()), "start_5": 200 * float(ar[ar.p == 5].c.mean()),
                                       "signals_to_2015": 200 * float(ar[ar.y <= 2015].c.mean()), "signals_2016_on": 200 * float(ar[ar.y >= 2016].c.mean())}
    return res, pd.DataFrame(series)


# ---------------------------------------------------------------- monthly places
def french(stem):
    x = pd.read_parquet(STORE / f"ext/french/clean/{stem}.parquet")
    w = x.reset_index().pivot(index="date", columns="series", values="value")
    w.index = pd.to_datetime(w.index).to_period("M")
    return w.loc[: END.to_period("M")]


def monthly_place(R, ok_extra, index_r, first, periods, names_n, cost_bp, seed):
    """R: months x names (NaN = no return). Holding month h, signal at the end of h-1, ranking months h-12..h-2."""
    X = R.to_numpy(float)
    T, K = X.shape
    idx = R.index
    h0 = int(idx.get_loc(pd.Period(first, "M")))
    rng = np.random.default_rng(seed)
    u = np.zeros((DRAWS, K))
    prev = np.zeros(K, bool)
    gross = {k: [] for k in ("book", "slice", "real")}
    turn = {k: [] for k in gross}
    held = {k: np.zeros((DRAWS if k == "book" else 1, K)) for k in gross}
    arith, sizes, missing_held = {n: [] for n in names_n}, [], 0
    out = {}
    for n in names_n:
        rng = np.random.default_rng(seed)
        u[:] = 0
        prev = np.zeros(K, bool)
        gross = {k: [] for k in ("book", "slice", "real")}
        turn = {k: [] for k in gross}
        held = {k: np.zeros((DRAWS if k == "book" else 1, K)) for k in gross}
        arith, sizes, missing_held = [], [], 0
        for h in range(h0, T):
            w = X[h - 12 : h - 1]                                # CHOICE: "every month of the watch time" = the eleven ranked months
            ok = np.isfinite(w).all(axis=0) & ok_extra[h - 1]
            past = np.where(ok, np.prod(1 + np.nan_to_num(w), axis=0) - 1, -np.inf)
            M = int(ok.sum() * 0.3333 + 0.5)
            S = np.argsort(-past, kind="stable")[:M]
            now = np.zeros(K, bool)
            now[S] = True
            new = np.flatnonzero(now & ~prev)
            u[:, new] = rng.random((DRAWS, len(new)))
            prev = now
            ret = np.nan_to_num(X[h])                             # a held name without a return earns zero
            missing_held += int((~np.isfinite(X[h, S])).sum())
            pick = S[np.argsort(-u[:, S], axis=1)[:, :n]]
            weights = {"book": np.zeros((DRAWS, K)), "slice": np.zeros((1, K)), "real": np.zeros((1, K))}
            np.put_along_axis(weights["book"], pick, 1 / n, axis=1)
            weights["slice"][0, S] = 1 / M
            weights["real"][0, S[:n]] = 1 / n
            for who, ww in weights.items():
                turn[who].append(np.abs(ww - held[who]).sum(axis=1))
                g = ww @ ret
                gross[who].append(g)
                held[who] = ww * (1 + ret) / (1 + g)[:, None]
            x = ret[S]
            arith.append(x.var(ddof=1) / 2 * (1 / n - 1 / M) / (1 + x.mean()) ** 2)
            sizes.append((int(ok.sum()), M))
        months = idx[h0:]
        G = {k: np.array(v) for k, v in gross.items()}
        U = {k: np.array(v) for k, v in turn.items()}
        res = {"rankable_slice_min_max": [list(map(int, np.min(sizes, axis=0))), list(map(int, np.max(sizes, axis=0)))],
               "turnover_a_month": {k: float(v[1:].mean()) for k, v in U.items()}, "held_months_without_return": missing_held}
        series = {}
        for tag, (a, b) in periods.items():
            sel = (months >= pd.Period(a, "M")) & (months <= pd.Period(b, "M"))
            ib = index_r.reindex(months[sel]).to_numpy(float)
            iv = np.r_[1.0, np.cumprod(1 + ib)]
            for cost in ("gross", "net"):
                c = cost_bp * 1e-4 if cost == "net" else 0.0
                V = {k: np.vstack([np.ones((1, G[k].shape[1])), np.cumprod((1 + G[k][sel]) * (1 - c * U[k][sel]), axis=0)]) for k in G}
                F = place_figures(V["book"], V["slice"][:, 0], V["real"][:, 0], iv)
                F["arithmetic_points_a_year"] = 1200 * float(np.mean(np.array(arith)[sel]))
                res[f"{tag}_{cost}"] = F
                if tag == "full":
                    for who in ("slice", "real"):
                        series[f"{who}_{cost}"] = pd.Series(V[who][1:, 0] / V[who][:-1, 0] - 1, months[sel])
            series_index = pd.Series(ib, months[sel]) if tag == "full" else None
            if tag == "full":
                series["index"] = series_index
        out[n] = (res, pd.DataFrame(series))
    return out


def industries():
    R = french("49_industry_portfolios__vw_returns_monthly")
    f = french("f-f_research_data_factors__factors_monthly")
    index = f["Mkt-RF"] + f["RF"]
    ok = np.ones(R.shape, bool)
    periods = {"full": ("1927-07", "2021-12"), "from1963": ("1963-07", "2021-12")}
    return monthly_place(R, ok, index, "1927-07", periods, [3], 10, SEED + 1)


def countries():
    cfg = CFG["places"]["countries"]
    x = pd.read_parquet(STORE / "ext/jkp/clean/all_countries_mkt_monthly_vw_cap.parquet")
    x = x[x.location.isin(cfg["members"])].copy()
    x["m"] = pd.to_datetime(x.date).dt.to_period("M")
    x = x[x.m <= END.to_period("M")]
    ex = x.pivot(index="m", columns="location", values="ret").sort_index()
    ns = x.pivot(index="m", columns="location", values="n_stocks").sort_index()
    assert len(ex.columns) == 24
    f = french("f-f_research_data_factors__factors_monthly")
    ex = ex.loc[pd.Period("1980-01", "M") :]
    assert (np.diff(ex.index.asi8) == 1).all()
    R = ex.add(f["RF"].reindex(ex.index), axis=0)
    ok = (ns.reindex(ex.index).to_numpy(float) >= cfg["min_shares"])
    g = pd.read_parquet(STORE / "ext/jkp/clean/all_regions_mkt_monthly_vw_cap.parquet")
    g = g[g.location == "developed"]
    gi = pd.Series(g.ret.to_numpy(), pd.to_datetime(g.date).dt.to_period("M")).loc[: END.to_period("M")]
    index = gi + f["RF"].reindex(gi.index)
    periods = {"full": ("1987-01", "2021-12")}
    return monthly_place(R, ok, index, "1987-01", periods, [3], 10, SEED + 2)


def main():
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    res = {}
    for name, fn in (("industries", industries), ("countries", countries)):
        r, s = fn()[3]
        res[name] = r
        s.to_pickle(out.parent / f"series_{name}.pkl")
    r, s = stocks()
    res["stocks"] = r
    s.to_pickle(out.parent / "series_stocks.pkl")
    for cost in ("gross", "net"):
        sc = [res["stocks"][f"2001_2021_{cost}"]["score"], res["industries"][f"full_{cost}"]["score"], res["countries"][f"full_{cost}"]["score"]]
        res[f"joined_score_{cost}"] = [sum(sc) / 3**0.5, sum(sc) / 3, sc]
    out.write_text(json.dumps(res, indent=1, default=float))
    print(json.dumps(res, default=lambda v: float(v), separators=(",", ":")))


if __name__ == "__main__":
    main()
