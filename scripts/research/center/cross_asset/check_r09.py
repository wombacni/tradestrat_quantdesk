# ruff: noqa: E501, B905
"""Blind recomputation of two grounds of cross_asset-r09 (shares_europe, goods_futures).

Written from the round page and the settings alone, before the lead's program or tables were opened.
    python check_r09.py <out.json>
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/nl/data"))
import loaders_xasset as LX  # noqa: E402

C = yaml.safe_load((ROOT / "config/research/ca_merit_map.yaml").read_text())
END = pd.Timestamp(C["end"])
STORE = Path(os.environ["QUANTDESK_STORE"])
RULES = list(C["rules"])
FAMS = list(dict.fromkeys(v[0] for v in C["rules"].values()))
FAM = np.array([FAMS.index(C["rules"][r][0]) for r in RULES])
SIGN = np.array([C["rules"][r][1] for r in RULES], float)
YEARS = np.arange(C["years"][0], C["years"][1] + 1)
NY = len(YEARS)
NEAR = C["near"]
TURN = pd.read_csv(ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r09_turnover.csv").set_index("rule")["trades"]
MER, BUILD = C["merit"], C["build"]


# ---------------------------------------------------------------- merit of a year
def merit(book: pd.DataFrame, mkt: pd.Series, cost: pd.DataFrame):
    """book: month x rule returns before cost (monthly PeriodIndex); cost: same shape, return units."""
    idx = pd.period_range(book.index.min(), pd.Period(END, "M"), freq="M")
    book, cost = book.reindex(idx), cost.reindex(idx)
    m = mkt.reindex(idx).to_numpy()
    gross = np.full(book.shape, np.nan)
    net = np.full(book.shape, np.nan)
    for j in range(book.shape[1]):
        r = book.iloc[:, j].to_numpy()
        c = cost.iloc[:, j].to_numpy()
        for i in range(len(idx)):
            lo = max(0, i - MER["window"])
            x, y = m[lo:i], r[lo:i]
            ok = np.isfinite(x) & np.isfinite(y)
            if ok.sum() < MER["least"] or not np.isfinite(r[i] + m[i]):
                continue
            x, y = x[ok], y[ok]
            b = np.cov(x, y, ddof=1)[0, 1] / x.var(ddof=1)
            s = np.std(y - b * x, ddof=1)
            z = np.clip((r[i] - b * m[i]) / s, -MER["clip"], MER["clip"])
            gross[i, j] = z
            net[i, j] = z - c[i] / s
    out = []
    for a in (gross, net):
        d = pd.DataFrame(a, index=idx, columns=book.columns)
        g = d.groupby(d.index.year)
        y = (g.mean() * np.sqrt(12)).where(g.count() >= MER["least_months"])
        out.append(y.reindex(index=YEARS, columns=RULES).to_numpy())
    return out


# ---------------------------------------------------------------- shares, published tables
def shares_unit(place: str, cost_bp: float, bill: float):
    base = STORE / "ext/jkp/clean"
    flt = [("location", "==", place), ("date", "<=", END)]
    f = pd.read_parquet(base / "all_countries_all_factors_monthly_vw_cap.parquet", filters=flt + [("name", "in", RULES)])
    k = pd.read_parquet(base / "all_countries_mkt_monthly_vw_cap.parquet", filters=flt)
    assert f.date.max() <= END and k.date.max() <= END
    book = f.pivot(index="date", columns="name", values="ret").reindex(columns=RULES)
    book.index = book.index.to_period("M")
    mkt = k.set_index("date")["ret"]
    mkt.index = mkt.index.to_period("M")
    per = TURN.reindex(RULES).to_numpy() * cost_bp / 1e4 + bill / 100 / 12
    cost = pd.DataFrame(np.tile(per, (len(book), 1)), index=book.index, columns=RULES)
    return merit(book, mkt, cost)


# ---------------------------------------------------------------- goods, own build
def goods_daily(g):
    raw = {}
    for name in g["list"]:
        r = LX.load_futures_returns(name)
        raw[name] = r[r.index <= END].clip(-g["cut"], g["cut"])
    x = pd.concat(raw, axis=1, sort=True).sort_index()
    seen = x.notna()
    alive = seen.cummax()
    # a session: a weekday on which at least a third of the markets listed by then have a price
    ses = x.index[(x.index.dayofweek < 5) & (seen.sum(axis=1) >= np.maximum(1, alive.sum(axis=1) / 3))]
    # returns of other days are carried into the next session
    pos = np.searchsorted(ses.values, x.index.values)
    keep = pos < len(ses)
    lg = np.log1p(x[keep]).groupby(pos[keep]).sum(min_count=1)
    out = np.expm1(lg.reindex(range(len(ses))))
    out.index = ses
    return out


def skew(a):
    d = a - a.mean()
    return (d**3).mean() / (d**2).mean() ** 1.5


def line(y, x):
    xd = x - x.mean()
    b = (xd * (y - y.mean())).sum() / (xd**2).sum()
    return b, y - y.mean() - b * xd


def goods_unit(g):
    dr = goods_daily(g)
    R = dr.to_numpy()
    T, N = R.shape
    vd, ld = BUILD["vol_days"], BUILD["least_days"]
    frac = ld / vd
    vol = dr.rolling(vd, min_periods=ld).std().to_numpy()
    first = np.array([np.argmax(np.isfinite(R[:, i])) for i in range(N)])
    W = 1.0 / np.vstack([np.full((1, N), np.nan), vol[:-1]])
    W = np.where(np.isfinite(R) & np.isfinite(W), W, 0.0)
    with np.errstate(invalid="ignore"):
        mk = (W * np.nan_to_num(R)).sum(1) / W.sum(1)
    px = np.cumprod(1 + np.nan_to_num(R), axis=0)

    per = dr.index.to_period("M")
    months = per.unique()
    code = months.get_indexer(per)
    ends = np.array([np.flatnonzero(code == i)[-1] for i in range(len(months))])
    NM = len(months)
    mr = np.full((NM, N), np.nan)
    mm = np.full(NM, np.nan)
    for i in range(NM):
        rows = np.flatnonzero(code == i)
        a = R[rows]
        n = np.isfinite(a).sum(0)
        mr[i] = np.where(n >= min(10, len(rows)), np.prod(1 + np.nan_to_num(a), axis=0) - 1, np.nan)
        v = mk[rows]
        if np.isfinite(v).any():
            mm[i] = np.prod(1 + np.nan_to_num(v)) - 1
    book = np.full((NM, len(RULES)), np.nan)
    trade = np.full((NM, len(RULES)), np.nan)
    held = [None] * len(RULES)  # drifted weights (long, short) before the rebalance
    nmem = []

    def mean_of(rows, need):
        ok = np.isfinite(rows)
        n = ok.sum(0)
        with np.errstate(invalid="ignore", divide="ignore"):
            return np.where(n >= need, np.where(ok, rows, 0).sum(0) / n, np.nan)

    for m in range(NM - 1):
        e = ends[m]
        s = e - 1
        if s < vd:
            continue
        sig = np.full((len(RULES), N), np.nan)

        def ret(a, b, sess=s):
            # return over sessions (s - a, s - b]
            lo, hi = sess - a, sess - b
            if lo < 0:
                return np.full(N, np.nan)
            w = R[lo + 1 : hi + 1]
            n = np.isfinite(w).sum(0)
            return np.where((n >= np.ceil(frac * (a - b))) & (first <= lo + 1), px[hi] / px[lo] - 1, np.nan)

        for rule, (a, b) in {"ret_3_1": (63, 21), "ret_6_1": (126, 21), "ret_12_1": (252, 21), "ret_12_7": (252, 126),
                             "ret_1_0": (21, 0), "ret_60_12": (1260, 252)}.items():
            sig[RULES.index(rule)] = ret(a, b)
        n252 = np.isfinite(R[s - vd + 1 : s + 1]).sum(0)
        sig[RULES.index("prc_highprc_252d")] = np.where(n252 >= ld, px[s] / px[s - vd + 1 : s + 1].max(0), np.nan)
        # calendar months: lag 12 is the month to be held, one year back
        hold = m + 1

        def lags(ls, hold=hold):
            rows = np.array([mr[hold - k] if hold - k >= 0 else np.full(N, np.nan) for k in ls])
            return mean_of(rows, int(np.ceil(len(ls) / 2)))

        sig[RULES.index("seas_1_1an")] = lags([12])
        sig[RULES.index("seas_2_5an")] = lags([24, 36, 48, 60])
        sig[RULES.index("seas_6_10an")] = lags([72, 84, 96, 108, 120])
        sig[RULES.index("seas_2_5na")] = lags([k for k in range(13, 61) if k % 12])
        sig[RULES.index("seas_6_10na")] = lags([k for k in range(61, 121) if k % 12])

        for i in range(N):
            if m >= 36:
                y = mr[max(0, m - 60) : m, i]
                x = mm[max(0, m - 60) : m]
                ok = np.isfinite(x) & np.isfinite(y)
                if ok.sum() >= 36:
                    sig[RULES.index("beta_60m"), i] = line(y[ok], x[ok])[0]
            y252, x252 = R[s - vd + 1 : s + 1, i], mk[s - vd + 1 : s + 1]
            ok = np.isfinite(y252) & np.isfinite(x252)
            if ok.sum() >= ld:
                y, x = y252[ok], x252[ok]
                low = x < x.mean()
                sig[RULES.index("betadown_252d"), i] = line(y[low], x[low])[0]
                _, res = line(y, x)
                sig[RULES.index("ivol_capm_252d"), i] = res.std(ddof=1)
            y21, x21 = R[s - 20 : s + 1, i], mk[s - 20 : s + 1]
            ok = np.isfinite(y21) & np.isfinite(x21)
            if ok.sum() >= np.ceil(frac * 21):
                y, x = y21[ok], x21[ok]
                _, res = line(y, x)
                top = np.sort(y)[::-1]
                sig[RULES.index("rvol_21d"), i] = y.std(ddof=1)
                sig[RULES.index("ivol_capm_21d"), i] = res.std(ddof=1)
                sig[RULES.index("rmax1_21d"), i] = top[0]
                sig[RULES.index("rmax5_21d"), i] = top[:5].mean()
                sig[RULES.index("rskew_21d"), i] = skew(y)
                sig[RULES.index("iskew_capm_21d"), i] = skew(res)
                xd = x - x.mean()
                sig[RULES.index("coskew_21d"), i] = (res * xd**2).mean() / (np.sqrt((res**2).mean()) * (xd**2).mean())
                v = y252[np.isfinite(y252)]
                if len(v) >= ld:
                    sig[RULES.index("rmax5_rvol_21d"), i] = top[:5].mean() / v.std(ddof=1)

        nxt = np.nan_to_num(mr[m + 1])
        # month returns for the book: compounded days of the held month, a market without days earns nothing
        rows = np.flatnonzero(code == m + 1)
        nxt = np.prod(1 + np.nan_to_num(R[rows]), axis=0) - 1
        sw = 1.0 / vol[s]
        for j in range(len(RULES)):
            v = SIGN[j] * sig[j]
            el = np.flatnonzero(np.isfinite(v) & np.isfinite(sw))
            if len(el) < BUILD["least_members"]:
                held[j] = None
                continue
            order = el[np.argsort(v[el], kind="stable")]
            k = len(el) // BUILD["parts"]
            legs = []
            for members in (order[-k:], order[:k]):
                w = np.zeros(N)
                w[members] = sw[members] / sw[members].sum()
                legs.append(w)
            rl, rs = legs[0] @ nxt, legs[1] @ nxt
            book[m + 1, j] = rl - rs
            old = held[j] if held[j] is not None else (np.zeros(N), np.zeros(N))
            trade[m + 1, j] = np.abs(legs[0] - old[0]).sum() + np.abs(legs[1] - old[1]).sum()
            cap = 1 + rl - rs
            held[j] = (legs[0] * (1 + nxt) / cap, legs[1] * (1 + nxt) / cap)
            if j == 0:
                nmem.append((str(months[m + 1]), len(el)))
    idx = pd.PeriodIndex(months)
    book = pd.DataFrame(book, index=idx, columns=RULES)
    cost = pd.DataFrame(trade * g["cost"] / 1e4 + g["bill"] / 100 / 12, index=idx, columns=RULES)
    mkt = pd.Series(mm, index=idx)
    info = {"trades_per_month_1991_2021": {r: round(float(np.nanmean(trade[(idx.year >= 1991), j])), 3) for j, r in enumerate(RULES)},
            "sessions": int(T), "members_first_1991": next((n for d, n in nmem if d.startswith("1991")), None)}
    return merit(book.dropna(how="all"), mkt, cost), info, book, mkt


# ---------------------------------------------------------------- link of orders
def family_off(a):
    out = np.full_like(a, np.nan)
    for t in range(NY):
        for f in range(len(FAMS)):
            sel = (FAM == f) & np.isfinite(a[t])
            if sel.sum() >= 3:
                out[t, sel] = a[t, sel] - a[t, sel].mean()
    return out


def rule_weights(present, mult):
    n = np.bincount(FAM[present], minlength=len(FAMS))
    w = np.zeros(len(RULES))
    w[present] = mult[FAM[present]] / n[FAM[present]]
    return w


def pair_links(a, mult):
    """[distance index, first year] -> weighted correlation of places."""
    place = np.full_like(a, np.nan)
    for t in range(NY):
        p = np.isfinite(a[t])
        if not p.any():
            continue
        w = rule_weights(p, mult)
        v = np.where(p, a[t], np.inf)
        below = (w[None, :] * (v[None, :] < v[:, None])).sum(1)
        same = (w[None, :] * (v[None, :] == v[:, None])).sum(1)
        place[t, p] = ((below + same / 2) / w.sum())[p]
    out = np.full((len(NEAR), NY), np.nan)
    for i, k in enumerate(NEAR):
        x, y = place[:-k], place[k:]
        p = np.isfinite(x) & np.isfinite(y)
        n = np.zeros((len(x), len(FAMS)))
        for f in range(len(FAMS)):
            n[:, f] = p[:, FAM == f].sum(1)
        with np.errstate(invalid="ignore", divide="ignore"):
            w = np.where(p, mult[FAM][None, :] / n[:, FAM], 0.0)
            sw = w.sum(1)
            x0, y0 = np.nan_to_num(x), np.nan_to_num(y)
            xd = x0 - ((w * x0).sum(1) / sw)[:, None]
            yd = y0 - ((w * y0).sum(1) / sw)[:, None]
            c = (w * xd * yd).sum(1) / np.sqrt((w * xd**2).sum(1) * (w * yd**2).sum(1))
        c[p.sum(1) < 6] = np.nan
        out[i, : NY - k] = c
    return out


def headline(c, years=None):
    """c: distance x year; years: indices of first years (with repeats)."""
    s = c if years is None else c[:, years]
    ok = np.isfinite(s)
    with np.errstate(invalid="ignore"):
        d = np.where(ok, s, 0).sum(1) / ok.sum(1)
    return d


def ground_links(units, mult):
    per = [pair_links(u, mult) for u in units]
    return per, np.mean([headline(c) for c in per], axis=0)


def follow(units_net, mult, years=None):
    """best third by the last five years, after cost, in the next year: itself and less all."""
    res = []
    for a in units_net:
        out = np.full((NY, 2), np.nan)
        for t in range(1, NY):
            past = a[max(0, t - C["follow"]["years"]) : t]
            n = np.isfinite(past).sum(0)
            pm = np.where(n >= C["follow"]["least"], np.nansum(past, 0) / np.maximum(n, 1), np.nan)
            p = np.isfinite(pm) & np.isfinite(a[t])
            if p.sum() < 6:
                continue
            w = rule_weights(p, mult)
            if w.sum() == 0:
                continue
            w = w / w.sum()
            order = np.flatnonzero(p)[np.argsort(-pm[p], kind="stable")]
            cum = np.cumsum(w[order])
            take = np.clip(1 / BUILD["parts"] - (cum - w[order]), 0, w[order])
            best = (take * a[t, order]).sum() / take.sum()
            every = (w[p] * a[t, p]).sum()
            out[t] = best, best - every
        res.append(out)
    m = np.mean(res, axis=0)
    if years is not None:
        m = m[years]
    ok = np.isfinite(m[:, 0])
    return m[ok].mean(0), [int(y) for y in (YEARS[ok] if years is None else [])]


def evaluate(units, seed):
    rng = np.random.default_rng(seed)
    one = np.ones(len(FAMS))
    per, by_k = ground_links(units, one)
    mean = float(by_k.mean())
    # chance: each year's table keeps or changes its sign
    signs = rng.choice([-1.0, 1.0], size=(C["error"]["shuffles"], NY))
    sim = np.zeros(len(signs))
    for c in per:
        d = []
        for i, k in enumerate(NEAR):
            v = c[i, : NY - k]
            ok = np.isfinite(v)
            pr = signs[:, : NY - k][:, ok] * signs[:, k:][:, ok]
            d.append(pr @ v[ok] / ok.sum())
        sim += np.mean(d, axis=0) / len(per)
    p = float((1 + (sim >= mean).sum()) / (1 + len(sim)))
    cache, boots, fol = {}, [], []
    blk = C["error"]["block"]
    for _ in range(C["error"]["draws"]):
        starts = rng.integers(0, NY - blk + 1, size=int(np.ceil(NY / blk)))
        yrs = np.concatenate([np.arange(s, s + blk) for s in starts])[:NY]
        mult = rng.multinomial(len(FAMS), np.ones(len(FAMS)) / len(FAMS)).astype(float)
        key = tuple(mult)
        if key not in cache:
            cache[key] = [pair_links(u, mult) for u in units]
        with np.errstate(invalid="ignore"):
            boots.append(np.mean([headline(c, yrs) for c in cache[key]], axis=0).mean())
        fol.append((key, yrs))
    halves = []
    for lo, hi in C["halves"]:
        vals = []
        for c in per:
            d = []
            for i, k in enumerate(NEAR):
                sel = (YEARS >= lo) & (YEARS + k <= hi)
                d.append(np.nanmean(c[i, sel]))
            vals.append(np.mean(d))
        halves.append(float(np.mean(vals)))
    return {"by_distance": [float(x) for x in by_k], "mean": mean, "chance": p, "error": float(np.nanstd(boots, ddof=1)),
            "halves": halves, "places": [float(headline(c).mean()) for c in per]}, fol


def follow_all(units_net, draws):
    est, years = follow(units_net, np.ones(len(FAMS)))
    cache, sims = {}, []
    for key, yrs in draws:
        if key not in cache:
            mult = np.array(key)
            res = []
            for a in units_net:
                m, _ = _follow_table(a, mult)
                res.append(m)
            cache[key] = np.mean(res, axis=0)
        m = cache[key][yrs]
        ok = np.isfinite(m[:, 0])
        sims.append(m[ok].mean(0) if ok.any() else [np.nan, np.nan])
    se = np.nanstd(np.array(sims), axis=0, ddof=1)
    return {"itself": float(est[0]), "itself_error": float(se[0]), "less_all": float(est[1]), "less_all_error": float(se[1]), "years": [years[0], years[-1]]}


def _follow_table(a, mult):
    """year x (best third, best third less all) of one unit, NaN where no past."""
    out = np.full((NY, 2), np.nan)
    for t in range(1, NY):
        past = a[max(0, t - C["follow"]["years"]) : t]
        n = np.isfinite(past).sum(0)
        pm = np.where(n >= C["follow"]["least"], np.nansum(past, 0) / np.maximum(n, 1), np.nan)
        p = np.isfinite(pm) & np.isfinite(a[t])
        if p.sum() < 6:
            continue
        w = rule_weights(p, mult)
        if w.sum() == 0:
            continue
        w = w / w.sum()
        order = np.flatnonzero(p)[np.argsort(-pm[p], kind="stable")]
        cum = np.cumsum(w[order])
        take = np.clip(1 / BUILD["parts"] - (cum - w[order]), 0, w[order])
        if take.sum() == 0:
            continue
        best = (take * a[t, order]).sum() / take.sum()
        out[t] = best, best - (w[p] * a[t, p]).sum()
    return out, None


def main(out):
    res, keep = {}, {}
    ge = C["grounds"]["shares_europe"]
    eu = [shares_unit(p, ge["cost"], ge["bill"]) for p in ge["places"]]
    (goods, info, book, mkt) = goods_unit(C["grounds"]["goods_futures"])
    for name, units in (("shares_europe", eu), ("goods_futures", [goods])):
        r = {}
        for cost, i in (("before", 0), ("after", 1)):
            tab = [u[i] for u in units]
            r[cost], draws = evaluate(tab, C["error"]["seed"])
            r[cost + "_family_off"], _ = evaluate([family_off(a) for a in tab], C["error"]["seed"])
            if cost == "after":
                r["follow"] = follow_all(tab, draws)
        r["rules_present_by_year"] = [int(np.isfinite(units[0][0][t]).sum()) for t in range(NY)]
        r["mean_merit_after"] = float(np.nanmean([u[1] for u in units]))
        res[name] = r
        for j, u in enumerate(units):
            keep[f"{name}_{j}_gross"], keep[f"{name}_{j}_net"] = u
    res["goods_info"] = info
    Path(out).write_text(json.dumps(res, indent=1))
    np.savez(Path(out).with_suffix(".npz"), **keep)
    book.to_csv(Path(out).with_name("goods_book.csv"))
    mkt.to_csv(Path(out).with_name("goods_mkt.csv"))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main(sys.argv[1])
