# ruff: noqa: E501
"""crypto-r05: how much would a weekly book on the crowd swing, and what could the days there are decide? Prices of 2021 to 31 December 2024 only.

Books on Binance perpetuals with the engine of ml_coin_week_rank_v2 (imported, unchanged): every day at 00:00 UTC the best and the worst fifth of the N largest
coins by dollars (N from the count), a part of E / 14 a side, held seven days, filled at the open a full hour later, one net position a coin, every stake fully paid,
5 bp and the half-spread a side, funding. Ranked by (i) accounts long, (ii) top traders less all, (iii) 200 random orders with the persistence of the crowd measure.

NOTHING BUT SCATTER LEAVES THIS PROGRAM: every series is centred within its calendar year before it is kept; no mean, no sum, no sign of a book is printed or saved.

    r05_power.py time          one random book, seconds and memory
    r05_power.py run           all books, two processes
    r05_power.py tables        the note"""
import os
import pickle
import resource
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import least_squares
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/center/models/week_rank_v2"), str(ROOT / "scripts/research/center/models/week_rank"), str(ROOT / "scripts/nl"), str(ROOT / "scripts/data")]
import v2_engine as ve  # noqa: E402
import wr_engine as we  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
from crypto_base import tables as ct  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(os.environ.get("R05_OUT", "/private/tmp/claude-501/s/348917095205/scratchpad/crypto-r05/quant"))
START, END = pd.Timestamp("2021-01-01"), pd.Timestamp("2024-12-31")
SEED, DRAWS = 20261229, 200
RULES = ve.Rules(parts=14, hold=168, wait=2, fee=5e-4, spread_times=1.0, no_spread=20e-4, end_times=3.0, maintenance=.05, backing=1.0, netting=True)
G = {}


def load():
    """Everything the books need. The tables end on 31 December 2024 (the loader refuses later rows); the ratios are cut there before anything else."""
    n = int(pickle.loads((OUT / "summary.pkl").read_bytes())["n"])
    um = wi.filled(st.config())
    t = ct.grid("um", 60)
    assert t[-1] <= END + pd.Timedelta(days=1)
    c = wi.coins("um")
    mid = np.flatnonzero((t.hour == 0) & (t >= START))
    day = t[mid]
    q = np.nan_to_num(np.asarray(um["quote"], dtype=np.float64))
    on = (np.nan_to_num(np.asarray(um["trades"])) > 0)
    cq, co = np.cumsum(q, axis=1), np.cumsum(on, axis=1)
    all_mid = np.flatnonzero(t.hour == 0)
    all_mid = all_mid[all_mid >= 24]
    dq = pd.DataFrame((cq[:, all_mid] - cq[:, all_mid - 24]).T, t[all_mid])
    live = pd.DataFrame((co[:, all_mid] - co[:, all_mid - 24]).T > 0, t[all_mid])
    med, bars = dq.rolling(30, min_periods=30).median().reindex(day), live.cumsum().reindex(day)
    hs = pd.DataFrame(np.asarray(um["hs"][:, mid]).T, day)
    ok = (med >= 10e6) & (bars >= 60) & live.reindex(day) & hs.notna()
    ok &= med.where(ok).rank(axis=1, ascending=False) <= n
    p = [f"{x.split('/')[0]}" + ("" if x.split("/")[2] == "0" else f"#{int(x.split('/')[2]) + 1}") for x in c.coin]
    r = {k: np.log(pd.read_parquet(S / f"nl_results/coin_neutral/panel/h00/{k}.parquet").loc[:END]) for k in ("ls_all", "ls_top")}
    r = {k: v.reindex(index=v.index.union(day)).reindex(columns=p) for k, v in r.items()}
    known = {"accounts long": r["ls_all"].rolling(3, min_periods=1).mean().reindex(day), "top traders less all": (r["ls_top"] - r["ls_all"]).rolling(3, min_periods=1).mean().reindex(day)}
    use = np.flatnonzero(ok.any().to_numpy())
    um = {k: np.asarray(v[use]) for k, v in um.items()}
    m = wi.market({k: v for k, v in um.items()}, START)
    m.names = [c.coin[j] for j in use]
    row = m.times.get_indexer(day)
    G.update(m=m, ok=ok.to_numpy()[:, use], row=row, day=day, n=n, known={k: v.to_numpy(float)[:, use] for k, v in known.items()})


def fitted():
    """Persistence of the measure: a fixed part, a part that fades, and noise."""
    a = pickle.loads((OUT / "summary.pkl").read_bytes())["auto"]["one vote"]
    h = np.array([7, 28, 91])
    y = np.array([a[f"after {k} days"] for k in h])
    f = least_squares(lambda x: x[0] + x[1] * x[2] ** h - y, [.3, .4, .97], bounds=([0, 0, .5], [1, 1, .9999]))
    return f.x, y


def random_order(seed):
    fix, fade, phi = G["fit"]
    rng = np.random.default_rng([SEED, seed])
    T, N = G["ok"].shape
    x = np.empty((T, N))
    x[0] = rng.normal(size=N)
    e = rng.normal(size=(T, N)) * (1 - phi**2) ** .5
    for t in range(1, T):
        x[t] = phi * x[t - 1] + e[t]
    return fix**.5 * rng.normal(size=N) + fade**.5 * x + max(0, 1 - fix - fade) ** .5 * rng.normal(size=(T, N))


def book(score):
    """Daily returns, centred within the calendar year. The plain series dies here."""
    orders, done = [], np.zeros(len(G["row"]), bool)
    for t, r in enumerate(G["row"]):
        k = np.flatnonzero(G["ok"][t] & np.isfinite(score[t]))
        if len(k) < 20 or r < 0 or r + RULES.wait >= len(G["m"].times):
            continue
        o = k[np.argsort(score[t, k], kind="stable")]
        f, done[t] = len(k) // 5, True
        orders.append(we.Order(int(r), o[:f], o[-f:]))                       # low = long, high = short
    b = ve.run(G["m"], orders, RULES)
    f = b.frame()
    full = pd.Series(done, G["day"]).astype(float).rolling(8, min_periods=8).min() == 1       # only days on which all seven parts stand: the ratios have holes
    f = f[full.reindex(f.index, fill_value=False).to_numpy() & (f.index <= END)]
    x = f["net"]
    side = f["cost"].groupby(f.index.year).sum() / f["turn"].groupby(f.index.year).sum()
    return x - x.groupby(x.index.year).transform("mean"), len(f), 1e4 * side, f["turn"].mean()


def job(k):
    if isinstance(k, str):
        return k, book(G["known"][k])
    return k, book(random_order(k))


def nw(x, lags):
    x = np.asarray(x)
    u = x - x.mean()
    s = u @ u
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k])
    return s**.5 / len(x)


def run():
    t0 = time.time()
    load()
    G["fit"], y = fitted()
    print("persistence asked", y.round(3), "fixed, fading, daily factor", G["fit"].round(4), f"| loaded in {time.time() - t0:.0f} s", flush=True)
    got = {}
    with ProcessPoolExecutor(2, mp_context=get_context("fork")) as pool:
        for i, (k, v) in enumerate(pool.map(job, [*G["known"], *range(DRAWS)])):
            got[k] = v
            if i % 20 == 0:
                print(i, f"{time.time() - t0:.0f} s", flush=True)
    size = pd.Series(G["ok"].sum(axis=1), G["day"])
    rated = {k: pd.Series((G["ok"] & np.isfinite(v)).sum(axis=1), G["day"]) for k, v in G["known"].items()}
    (OUT / "power.pkl").write_bytes(pickle.dumps({"got": got, "fit": G["fit"], "asked": y, "n": G["n"], "size": size, "rated": rated, "seconds": time.time() - t0,
                                                 "GB": (resource.getrusage(resource.RUSAGE_SELF).ru_maxrss + 2 * resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss) / 2**30}))
    print(f"{time.time() - t0:.0f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.2f} GB, a child {resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 2**30:.2f} GB")


def figures(x):
    w = x.groupby(np.arange(len(x)) // 7).sum()[: len(x) // 7]
    out = {"swing a year": 100 * (x @ x / (len(x) - x.index.year.nunique())) ** .5 * 365**.5, "days": len(x), "error a year, days, NW 10": 100 * 365 * nw(x, 10), "error a year, weeks": 100 * 365 / 7 * nw(w, 0), "error a year, weeks, NW 4": 100 * 365 / 7 * nw(w, 4)}
    out["q"] = (nw(x, 10) / nw(x, 0)) ** 2
    out["q weeks"] = (nw(w, 0) * 365 / 7 / (nw(x, 0) * 365)) ** 2
    out |= {f"swing {y}": 100 * g.std() * 365**.5 for y, g in x.groupby(x.index.year)}
    return out


def tables():
    p = pickle.loads((OUT / "power.pkl").read_bytes())
    F = pd.DataFrame({k: figures(v[0]) for k, v in p["got"].items()}).T
    rnd = F.loc[[k for k in F.index if not isinstance(k, str)]].astype(float)
    print("crypto-r05, chances: how much would a weekly book on the crowd swing, and what could be decided? Program: scripts/research/center/crypto/r05_power.py")
    print("Prices of 2021 to 31 December 2024 only. ONLY SCATTER, every series centred within its calendar year; no mean, no sum, no sign of a book was printed or saved.")
    print("Engine of ml_coin_week_rank_v2 by import: E / 14 a side and day, seven parts, one net position a coin, stakes fully paid, filled at the open an hour after the decision, 5 bp and half-spread, funding.")
    print(f"Coins: the {p['n']} largest by dollars (the middle number of the count), at least 10 million a day and 60 bars; there on the middle day of each year:", ", ".join(f"{y} {int(g.median())}" for y, g in p["size"].loc[:END].groupby(p["size"].loc[:END].index.year)))
    for k, s in p["rated"].items():
        s = s.loc[:END]
        print(f"   days with the ratio '{k}' for 20 coins:", ", ".join(f"{y} {int((g >= 20).sum())}" for y, g in s.groupby(s.index.year)), "| days with all seven parts:", p["got"][k][1])
    fix, fade, phi = p["fit"]
    print(f"Random orders: {len(rnd)}, persistence like the measure's (after 7, 28, 91 days {', '.join(f'{x:.2f}' for x in p['asked'])}): fixed part {fix:.2f}, fading part {fade:.2f} with {phi:.3f} a day, the rest noise.")
    print(f"Run: {p['seconds']:.0f} s, about {p['GB']:.1f} GB in all.")
    t = F.loc[[k for k in F.index if isinstance(k, str)]].astype(float)
    t.loc["random, mean of 200"], t.loc["random, 10th"], t.loc["random, 90th"] = rnd.mean(), rnd.quantile(.1), rnd.quantile(.9)
    print("\nScatter, % a year (error = standard error of the mean over the whole span; q = long-run over plain variance)\n" + t.round(2).to_string())
    side = pd.DataFrame({k: v[2] for k, v in p["got"].items()}).T.astype(float)
    print("\nPaid a side, bp (fee and half-spread, by traded dollars), and traded a day, % of the equity")
    for k in p["got"]:
        if isinstance(k, str):
            print(f"   {k}:", ", ".join(f"{y} {v:.1f}" for y, v in side.loc[k].items()), f"| {100 * p['got'][k][3]:.1f}%")
    print("   random, mean:", ", ".join(f"{y} {v:.1f}" for y, v in side.loc[list(rnd.index)].mean().items()), f"| {100 * np.mean([p['got'][k][3] for k in rnd.index]):.1f}%")
    v = max(t.at["accounts long", "swing a year"], t.at["top traders less all", "swing a year"], t.at["random, mean of 200", "swing a year"])
    q = max(1.0, *(t.at[k, "q"] for k in ("accounts long", "top traders less all", "random, mean of 200")))
    print(f"\nUsed below: the largest of the three swings, {v:.1f}% a year, and the largest q, {q:.2f} (never below 1). One-sided p of at most 0.05, normal law.")
    first = pd.Timestamp("2025-09-30")
    d1, d2 = (pd.Timestamp("2026-11-30") - first).days + 1, (pd.Timestamp("2026-12-24") - first).days + 1
    rows = []
    for tag, f in (("swing as measured", 1.0), ("1.3 times", 1.3), ("swing of the random orders", t.at["random, mean of 200", "swing a year"] / v)):
        for lab, d in ((f"there: to 30 November 2026, {d1} days", d1), (f"there: to 24 December 2026, {d2} days", d2), (f"plus one year, {d1 + 365}", d1 + 365), (f"plus two years, {d1 + 730}", d1 + 730), ("one year of new days alone", 365), ("two years of new days alone", 730)):
            e = f * v * (q * 365 / d) ** .5
            rows.append({"swing": tag, "days": lab, "error a year, %": round(e, 1), **{f"true {m}%": round(100 * norm.cdf(m / e - norm.ppf(.95))) for m in (22, 15, 7.5)},
                         "seen in 80 of 100 from, %": round(e * (norm.ppf(.95) + norm.ppf(.8)), 1), "worthless shows 15% or more, in 100": round(100 * norm.sf(15 / e), 1)})
    print("\nChances in 100\n" + pd.DataFrame(rows).set_index(["swing", "days"]).to_string())


if __name__ == "__main__":
    what = sys.argv[1]
    if what == "time":
        t0 = time.time()
        load()
        G["fit"], y = fitted()
        print(f"loaded {time.time() - t0:.0f} s, coins {len(G['m'].names)}, rows {len(G['m'].times)}")
        t0 = time.time()
        x, full, _, _ = job(0)[1]
        print(f"one book {time.time() - t0:.0f} s, days {len(x)}, with all parts {full}, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**30:.2f} GB")
    elif what == "run":
        run()
    else:
        tables()
