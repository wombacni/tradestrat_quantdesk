# ruff: noqa: E501, E741, B905
"""Checker's own recomputation of models-r09 (one account filled from many small occasions).

Written from the plan and the source rows only. Returns of 2017-02 to 2021-12 are used for scatter
alone: nothing but root mean squares and drawdowns of randomly signed days leaves this program.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path("/private/tmp/claude-501/s/873273256953/scratchpad/models/r09/check")
FIRST, LAST = pd.Timestamp("2017-02-01"), pd.Timestamp("2021-12-31")
DRAWS, PATHS = 50, 200
MOMENTS = ["9:28", "9:31", "10:01", "close"]

# saved gain a case before cost, bp, in the direction of the trade (taken from the source rows)
GAIN = {
    "results": 39.6,                      # momentum-r08_look, step 4, cases equal, before cost
    "IS02B": 18.0,                        # trials l.41: gross 18.3 less others 0.3
    "NC01B2": 47.5 + 6.3,                 # l.30, short: -(D+3 less D)
    "NC09C": 54.9 - 18.9,                 # l.43, short
    "NC01C": 25.5 - 0.4,                  # l.4
    "NC08": 13.4 - 0.7,                   # l.38
    "V_break": 30.47, "V_round": 23.67, "R1_triangle": 66.4, "V_air": 45.75,
    "A3_sectors": 40.60 / 2, "B_traded": 22.09 / 2,
    "P04B": 20.6,
    "IN01": 16.6 - 5.7,
    "P10C": 27.7,
}
COST = {p: 7.0 for p in GAIN} | {"results": 39.6 - 32.4, "IS02B": 10.8, "P10C": 10.2, "IN01": 4.07}
IDEAS = [p for p in GAIN if p not in ("V_round", "IN01", "P10C")]


def load():
    d = pd.concat([pd.read_parquet(STORE / f"nl_results/center/ml_small_occasions/cases_{f}.parquet")
                   for f in ("maps", "minutes", "panel")], ignore_index=True)
    d = d[(d.entry >= FIRST) & (d.exit <= LAST)].reset_index(drop=True)
    px = {n: pd.read_parquet(STORE / f"ext/us_panel/{n}.parquet", filters=[("date", "<=", LAST)])
          for n in ("close", "open", "price", "volume", "suspect")}
    days = px["close"].index
    pos = pd.Series(range(len(days)), days)
    d["ie"], d["ix"] = pos.reindex(d.entry).to_numpy(), pos.reindex(d.exit).to_numpy()
    d["held"] = d.ix - d.ie
    d["sessions"] = d.held.clip(lower=1)
    d["nights"] = (d.exit - d.entry).dt.days
    short_night = (d.side < 0) & (d.held > 0)
    d["carry"] = np.where(short_night, 200 * d.nights / 365 + 0.3 * d.held, 0.0)
    d["gain"], d["cost"] = d.part.map(GAIN), d.part.map(COST)
    for k, s in (("full", 1.0), ("half", 0.5), ("quarter", 0.25)):
        d["net_" + k] = s * d.gain - d.cost - d.carry
    return d, px, days


def like_returns(px, days, labels):
    """Excess over like shares (same third of traded money and third of 60-day swing) and raw moves."""
    close, price = px["close"], px["price"].reindex_like(px["close"])
    opn = px["open"].reindex_like(close)
    cc = (close / close.shift(1) - 1).where(price.notna() & price.shift(1).notna())
    oc = (close / opn - 1).where(price.notna())
    money = (price * px["volume"].reindex_like(close)).rolling(20, min_periods=14).median().shift(1)
    swing = cc.rolling(60, min_periods=40).std().shift(1)
    sus = px["suspect"].reindex_like(close).fillna(False).astype(bool)
    pool = (price.shift(1) >= 5) & (money >= 5e6) & swing.notna() & ~sus
    cols = close.columns.get_indexer(labels)
    raw = {"cc": cc.to_numpy(), "oc": oc.to_numpy()}
    M, W, P = money.to_numpy(), swing.to_numpy(), pool.to_numpy()
    exc = {k: np.zeros((len(days), len(labels))) for k in raw}
    plain = {k: np.nan_to_num(np.where(cols >= 0, raw[k][:, cols], np.nan)) for k in raw}
    for t in range(np.searchsorted(days, FIRST), len(days)):
        use = np.flatnonzero(P[t])
        qm, qw = np.quantile(M[t, use], [1 / 3, 2 / 3]), np.quantile(W[t, use], [1 / 3, 2 / 3])
        g = 3 * np.searchsorted(qm, M[t]) + np.searchsorted(qw, W[t])
        g_use = g[use]
        for k, a in raw.items():
            v = a[t, use]
            ok = np.isfinite(v)
            mean = np.bincount(g_use[ok], v[ok], 9) / np.maximum(np.bincount(g_use[ok], minlength=9), 1)
            own = a[t, cols]
            exc[k][t] = np.where(np.isfinite(own) & (cols >= 0), own - mean[g[cols]], 0.0)
    return exc, plain


def fill(groups, places, rng, part, label, ie, ix, side, ideas_own=None, rank=None):
    """One draw of the lot. Returns the taken case indices and the nightly (count, long-short) series."""
    n_days = groups["n_days"]
    taken, held, ending = [], set(), {}
    free = places if ideas_own is None else {p: ideas_own for p in IDEAS}
    night = np.zeros(n_days)
    net_side = np.zeros(n_days)
    open_n = open_s = 0
    for t in range(n_days):
        for m in MOMENTS:
            if m == "close":
                for i in ending.pop(t, ()):
                    held.discard(label[i])
                    if ideas_own is None:
                        free += 1
                    else:
                        free[part[i]] += 1
                    open_n -= 1
                    open_s -= side[i]
            idx = groups.get((t, m))
            if idx is None or (ideas_own is None and free == 0):
                continue
            order = rng.permutation(idx)
            if rank is not None:
                order = order[np.argsort(-rank[order], kind="stable")]
            for i in order:
                if ideas_own is None:
                    if free == 0:
                        break
                elif free[part[i]] == 0:
                    continue
                if label[i] in held:
                    continue
                held.add(label[i])
                ending.setdefault(ix[i], []).append(i)
                taken.append(i)
                if ideas_own is None:
                    free -= 1
                else:
                    free[part[i]] -= 1
                open_n += 1
                open_s += side[i]
        night[t], net_side[t] = open_n, open_s
    return np.array(taken), night, net_side


def drawdown(x):
    c = np.cumsum(x)
    return float((np.maximum.accumulate(np.r_[0.0, c])[1:] - c).max())


def run(name, d, days, exc, plain, col, parts, places, ideas_own=None, ceiling=False, draws=DRAWS, seed=9):
    x = d[d.part.isin(parts)].reset_index(drop=True)
    part, label = x.part.to_numpy(), x.label.to_numpy()
    ie, ix, side = x.ie.to_numpy(), x.ix.to_numpy(), x.side.to_numpy()
    groups = {k: v.to_numpy() for k, v in x.groupby(["ie", "moment"]).groups.items()}
    groups["n_days"] = len(days)
    rank = None
    if ceiling:
        r = x.groupby("part").apply(lambda g: g.net_half.mean() / g.sessions.mean(), include_groups=False)
        rank = x.part.map(r).to_numpy()
    stake = 1 / (places if ideas_own is None else ideas_own * len(parts))
    n_places = places if ideas_own is None else ideas_own * len(parts)
    i0 = int(np.searchsorted(days, FIRST))
    years = (len(days) - i0) / 252
    nets = {k: x["net_" + k].to_numpy() for k in ("full", "half", "quarter")}
    same_day = x.held.to_numpy() == 0
    cidx = col.reindex(x.label).to_numpy()
    rng = np.random.default_rng(seed)
    acc = {k: [] for k in ("cases", "work", "lbs", "full", "half", "quarter", "rms_like", "rms_market",
                           "rms_sign_like")}
    by_part, series = {}, []
    for _ in range(draws):
        tk, night, net_side = fill(groups, places, rng, part, label, ie, ix, side, ideas_own, rank)
        acc["cases"].append(len(tk) / years)
        acc["work"].append(night[i0:].mean() / n_places)
        acc["lbs"].append(net_side[i0:].mean() / n_places)
        for k, v in nets.items():
            acc[k].append(v[tk].sum() * stake / 100 / years)
        for p, c in pd.Series(part[tk]).value_counts().items():
            by_part[p] = by_part.get(p, 0) + c / years / draws
        day = {"like": np.zeros(len(days)), "market": np.zeros(len(days))}
        for i in tk:
            j = cidx[i]
            if np.isnan(j):
                continue
            j = int(j)
            for key, tab in (("like", exc), ("market", plain)):
                if same_day[i]:
                    day[key][ie[i]] += stake * side[i] * tab["oc"][ie[i], j]
                else:
                    day[key][ie[i] + 1:ix[i] + 1] += stake * side[i] * tab["cc"][ie[i] + 1:ix[i] + 1, j]
        # only signed days are kept from here on
        s = {k: v[i0:] * rng.choice([-1.0, 1.0], len(v) - i0) for k, v in day.items()}
        for k in s:
            acc["rms_" + k].append(float(np.sqrt(np.mean(s[k] ** 2)) * np.sqrt(252) * 100))
        series.append(s)
    res = {k: float(np.mean(v)) for k, v in acc.items() if v}
    res["sd_between_draws_half"] = float(np.std(acc["half"]))
    res["by_part"] = {p: round(v, 1) for p, v in sorted(by_part.items(), key=lambda z: -z[1])}
    for key in ("like", "market"):
        for gain_name, g in (("half", res["half"]), ("none", 0.0)):
            dd = []
            for p in range(PATHS):
                s = series[p % draws][key]
                dd.append(drawdown(s * rng.choice([-1.0, 1.0], len(s)) * 100 + g / 252))
            if gain_name == "half":
                c = [np.cumprod(1 + series[p % draws][key] * rng.choice([-1.0, 1.0], len(series[0][key])) + g / 25200)
                     for p in range(PATHS)]
                c = [float((1 - e / np.maximum.accumulate(np.r_[1.0, e])[1:]).max()) * 100 for e in c]
                res[f"loss_{key}_compounded"] = (float(np.median(c)), float(np.quantile(c, 0.95)))
            res[f"loss_{key}_{gain_name}"] = (float(np.median(dd)), float(np.quantile(dd, 0.95)))
    res["chance"] = float(norm.cdf(res["half"] / (res["rms_like"] / np.sqrt(4.95)) - norm.ppf(0.95)))
    res["years"] = years
    print(f"\n== {name}")
    for k, v in res.items():
        print(f"  {k}: {np.round(v, 3) if not isinstance(v, dict) else v}")
    return res


def overlap(d):
    def cells(p):
        x = d[d.part == p]
        return {(l, s, t) for l, s, a, b in zip(x.label, x.side, x.ie.astype(int), x.ix.astype(int))
                for t in (range(a + 1, b + 1) if b > a else (a,))}
    base = cells("V_break")
    out = {}
    for p in ("V_round", "R1_triangle"):
        other = cells(p)
        out[p] = (len(base & other) / min(len(base), len(other)), len(base), len(other))
        print(f"overlap V_break & {p}: {out[p][0]:.3f} of the smaller (share-days {out[p][1]} / {out[p][2]})")
    return out


def main():
    d, px, days = load()
    labels = sorted(set(d.label) & set(px["close"].columns))
    col = pd.Series(range(len(labels)), labels)
    exc, plain = like_returns(px, days, labels)
    print("net a case, bp (gain, cost, mean short carry; net at full, half, quarter)")
    g = d.groupby("part")
    bill = pd.DataFrame({"n": g.size(), "gain": g.gain.first(), "cost": g.cost.first(), "carry": g.carry.mean(),
                         "sessions": g.sessions.mean(), "full": g.net_full.mean(), "half": g.net_half.mean(),
                         "quarter": g.net_quarter.mean()})
    print(bill.round(2).to_string())
    res = {"bill": bill.round(3).to_dict(orient="index"), "overlap": overlap(d)}
    positive = [p for p in IDEAS if bill.half[p] > 0]
    print("ceiling parts:", positive)
    args = (d, days, exc, plain, col)
    res["main10"] = run("main: 12 ideas, 10 places", *args, IDEAS, 10)
    res["p20"] = run("20 places", *args, IDEAS, 20)
    res["p40"] = run("40 places", *args, IDEAS, 40)
    res["own4"] = run("four own places per idea (48)", *args, IDEAS, 48, ideas_own=4)
    res["ceiling"] = run("ceiling, 10 places", *args, positive, 10, ceiling=True)
    # kinder readings, shown only
    res["ceiling5"] = run("extra: ceiling, 5 places", *args, positive, 5, ceiling=True)
    res["ceiling20"] = run("extra: ceiling, 20 places", *args, positive, 20, ceiling=True)
    res["positive_lot"] = run("extra: positive parts only, by lot, 10 places", *args, positive, 10)
    for k in (2, 8, 16):
        res[f"positive_own{k}"] = run(f"extra: positive parts only, {k} own places each", *args, positive,
                                      k * len(positive), ideas_own=k)
    (OUT / "figures.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
