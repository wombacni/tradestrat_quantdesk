# ruff: noqa: E501
"""events_flow-r05: how many coins on Ethereum have a liquid perpetual, and how much do books drawn BY LOT on them swing?
No chain data, no signal, no return after any reading: the scatter comes from coin-days drawn at random, centred, and only its width is printed. Bars to 31 December 2024."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
S = Path(os.environ["QUANTDESK_STORE"])
D = S / "nl_results/crypto_base/dev"
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "scripts/data")]
from crypto_base import tables as ct  # noqa: E402

ELSEWHERE = "mainly|most transfers|own chain from"


def homes() -> pd.Series:
    c = pd.read_csv(ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r05_contracts.csv")
    away = c.remark.fillna("").str.contains(ELSEWHERE)
    kind = np.where(c.home.eq("ethereum"), "A Ethereum", np.where(c.home.eq("multi") & ~away, "B several chains", np.where(c.home.eq("multi"), "C mainly elsewhere", "D none")))
    return pd.Series(kind, c.symbol).groupby(level=0).min()


def daily():
    """Rows are 00:00 UTC: trade of the 24 hours before, close then, close an hour later, half-spread."""
    t = ct.grid("um", 60)
    coins = pd.read_csv(D / "coins.csv").query("market == 'um'").reset_index(drop=True)
    f = lambda k: np.load(D / "um_60" / f"{k}.npy", mmap_mode="r")  # noqa: E731
    q, c, hs = f("quote"), f("close"), f("hs")
    assert q.shape == (len(coins), len(t)), (q.shape, len(coins), len(t))
    mid = np.flatnonzero(t.hour == 0)
    mid = mid[mid >= 24]
    cq = np.cumsum(np.nan_to_num(np.asarray(q, float)), axis=1)
    dq = pd.DataFrame((cq[:, mid] - cq[:, mid - 24]).T, t[mid], coins.coin)
    px = pd.DataFrame(np.asarray(c[:, mid], float).T, t[mid], coins.coin)
    px1 = pd.DataFrame(np.asarray(c[:, np.minimum(mid + 1, len(t) - 1)], float).T, t[mid], coins.coin)
    h = pd.DataFrame(np.asarray(hs[:, mid], float).T, t[mid], coins.coin)
    return coins, dq, px, px1, h


def eligible(dq, px, floor):
    med = dq.where(dq > 0).rolling(30, min_periods=20).median()
    ok = (med >= floor) & (px.notna().cumsum() >= 30) & px.notna() & (dq > 0)
    return med, ok[ok.index >= "2021-01-02"]


def main() -> None:
    coins, dq, px, px1, hs = daily()
    kind = coins.symbol.map(homes())
    print("perpetuals in the tables:", len(coins), "| without a row in the contract list:", list(coins.symbol[kind.isna()])[:12])
    kind = pd.Series(kind.fillna("D none").to_numpy(), coins.coin)
    ab = kind.isin(["A Ethereum", "B several chains"]).to_numpy()
    for floor in (5e6, 20e6, 10e6):
        med, ok = eligible(dq, px, floor)
        w = ok[ok.index.dayofweek == 0]
        g = pd.DataFrame({k: w.loc[:, (kind == k).to_numpy()].sum(axis=1) for k in sorted(kind.unique())})
        g["A+B"] = g["A Ethereum"] + g["B several chains"]
        print(f"\nliquid perpetuals on Mondays, above {floor / 1e6:.0f} million dollars a day (30-day middle), 30 days old: mean of the year [least week]")
        y = g.groupby(g.index.year)
        print((y.mean().round(0).astype(int).astype(str) + " [" + y.min().astype(int).astype(str) + "]").to_string())
    print("coins that ever stand on the list above 10 million, A+B:", int(ok.loc[:, ab].any().sum()), "| of them without a bar in the last week of 2024:", int((ok.loc[:, ab].any() & px.loc[:, ab].iloc[-7:].isna().all()).sum()))
    st = lambda x: x.to_numpy()[np.isfinite(x.to_numpy())]  # noqa: E731
    v, h = med.reindex(ok.index).where(ok).loc[:, ab], hs.reindex(ok.index).where(ok).loc[:, ab]
    print("\ndaily trade of the A+B coins, million dollars, quarter, middle, upper quarter:", {y: (np.quantile(st(x), [.25, .5, .75]) / 1e6).round(0).tolist() for y, x in v.groupby(v.index.year)})
    print("half-spread as stored, middle and mean:", {y: [round(float(np.median(st(x))), 6), round(float(st(x).mean()), 6)] for y, x in h.groupby(h.index.year)})

    rng = np.random.default_rng(20261230)
    r7, P1, days, K = (px / px.shift(7) - 1).to_numpy(), px1.to_numpy(), px.index, ok.reindex(px.index, fill_value=False).to_numpy() & ab
    M = med.to_numpy()
    out = []
    rank = lambda x: pd.Series(x).rank(pct=True).to_numpy()  # noqa: E731
    for i in range(len(days) - 7):
        k = np.flatnonzero(K[i] & np.isfinite(P1[i]) & np.isfinite(P1[i + 7]) & np.isfinite(r7[i]))
        if len(k) < 15:
            continue
        a, b, f7 = rank(r7[i][k]), rank(M[i][k]), P1[i + 7][k] / P1[i][k] - 1
        for j in rng.choice(len(k), 2, replace=False):
            d = np.hypot(a - a[j], b - b[j])
            d[j] = 9
            out.append((days[i], f7[j] - f7[np.argsort(d)[:5]].mean(), f7[j] > .95))
    e = pd.DataFrame(out, columns=["day", "pair", "doubled"])
    e["pair"] -= e.groupby(e.day.dt.year).pair.transform("mean")
    print("\ncoin-weeks drawn by lot, two a day:", len(e), "| width of one coin against five like it (past week, trade), % a week:", (e.groupby(e.day.dt.year).pair.std() * 100).round(1).to_dict(), "all", round(e.pair.std() * 100, 1), "| coin about doubles within the week, in 1,000:", round(e.doubled.mean() * 1000, 1))
    wk = e.groupby(e.day.dt.to_period("W")).pair.mean()
    n = len(e) / len(wk)
    print("cases a week:", round(n, 1), "| width of the week's mean, %:", round(wk.std() * 100, 2), "| were all independent:", round(e.pair.std() / np.sqrt(n) * 100, 2))
    res = []
    for s in range(100):
        x = []
        for i in range(s % 7, len(days) - 7, 7):
            k = np.flatnonzero(K[i] & np.isfinite(P1[i]) & np.isfinite(P1[i + 7]))
            if len(k) < 15:
                continue
            f7, p, u = P1[i + 7][k] / P1[i][k] - 1, rng.permutation(len(k)), max(len(k) // 5, 3)
            x.append((days[i].year, f7[p[:u]].mean() - f7[p[-u:]].mean()))
        x = pd.DataFrame(x, columns=["y", "s"])
        res.append({**x.groupby("y").s.std().to_dict(), "all": x.s.std()})
    r = pd.DataFrame(res).mean()
    print("one fifth less another, by lot, weekly: width, % a week", (r * 100).round(1).to_dict(), "| as a fully paid book, half on each side, % a year:", (r * 50 * np.sqrt(52)).round(1).to_dict())


if __name__ == "__main__":
    main()
