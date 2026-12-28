# ruff: noqa: E501
"""Plan `coin_premia`: regional pressure between coins, and spot against perpetual.

``python read.py WORK --dev`` runs the whole path on 2021 to 2024; without ``--dev`` the read is entered first, then the
files are opened (``--continue`` after a technical stop).
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path[:0] = [str(HERE), str(ROOT / "scripts/research/neutral")]
import engine_screen as eng  # noqa: E402
import regions_screen as reg  # noqa: E402
from crypto_books import scaled  # noqa: E402
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights  # noqa: E402

CFG = reg.CFG
STORE = Path(os.environ["QUANTDESK_STORE"])
PANEL = STORE / "nl_results/coin_neutral/panel/h00"
NL = ROOT / "docs/research/next-level"
DEV = {"regions": 1.23, "America": 1.57, "carry": 3.16}                                            # plan, section 4


def regions(end: str, folder: str) -> dict[str, pd.DataFrame]:
    P = load(PANEL, end)
    _, ok, vol, beta, _ = signals(P)
    R = returns(P)
    F = CFG["final"]["regions"]
    al, Z = reg.four(P, ok, folder)
    parts = {"regions": al, "Korea": (Z["kr_premium"].fillna(0) + Z["kr_share"].fillna(0)).where(Z["kr_premium"].notna()),
             "America": (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna()), "us_share": Z["us_share"]}
    out = {}
    for k, s in parts.items():
        w = scaled(weights(s, vol, beta, ok & s.notna()), P, R)
        out[k] = book(banded(w, ok, F["rate"], F["band"]), P, R)
        out[k]["names"] = (w != 0).sum(axis=1)
    return out


def carry(end: str, spot: Path, mult: float = 1.0, lag: int = 1) -> pd.DataFrame:
    X = {k: pd.read_parquet(PANEL / f"{k}.parquet").loc["2021-01-02":end] for k in ("close", "quote", "funding_day", "hs")}
    days, names = X["close"].index, X["close"].columns
    sc, sq = (pd.read_parquet(spot / f"spot_{k}.parquet") for k in ("close", "quote"))
    P = {f"bn_{k}": X[k] for k in ("close", "quote", "funding_day")}
    c, q = {}, {}
    for n in names:                                                             # the spot pair of the same coin, with or without the thousand
        base = re.sub(r"(USDT).*$", r"\1", n)
        for s in (base, re.sub(r"^(1M|10+)(?=[A-Z])", "", base)):
            if s in sc:
                c[n], q[n] = sc[s], sq[s]
                break
    P["spot_close"], P["spot_quote"] = (pd.DataFrame(x).reindex(index=days, columns=names) for x in (c, q))
    P["spot_funding_day"] = P["spot_close"] * 0
    for k in ("close", "quote", "funding_day"):
        P[f"by_{k}"] = P[f"bn_{k}"] * np.nan
    m = X["hs"].reindex(columns=names).ffill(limit=5).fillna(20e-4)
    f = {k: v * 1e-4 for k, v in eng.E["fee_bp"].items()}
    P["side"] = {"spot": m * CFG["final"]["carry"]["spot_half_spread_over_perp"] + f["spot"], "bn": m + f["binance"], "by": m}
    bill = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3 / 100
    P["bill"] = bill.reindex(days.union(bill.index)).ffill().reindex(days)
    return eng.run(P, pairs=[("spot", "bn")], mult=mult, lag=lag)


def interval(x: pd.Series) -> list[float]:
    rng, v, d = np.random.default_rng(20261228), x.dropna().to_numpy(), []
    for _ in range(3000):                                                       # stationary blocks of 20 days
        st, new = rng.integers(0, len(v), len(v)), rng.random(len(v)) < 1 / 20
        new[0] = True
        s = np.maximum.accumulate(np.where(new, np.arange(len(v)), 0))
        y = v[(st[s] + np.arange(len(v)) - s) % len(v)]
        d.append(y.mean() / y.std() * 365**0.5)
    return [round(float(q), 2) for q in np.quantile(d, [0.025, 0.975])]


def enter() -> None:
    sys.path.insert(0, str(ROOT / "scripts/nl"))
    from bench import prereg
    _, row = prereg.require_frozen("coin_premia")
    path = NL / "locked_reads.csv"
    if any(",coin_premia,locked," in x for x in path.read_text().splitlines()):
        if "--continue" not in sys.argv:
            raise SystemExit("already read")
        return
    with path.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow([
            dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "coin_premia", "locked",
            "Upbit and Coinbase daily candles; ext/crypto_archive: Binance spot daily bars, perpetuals (hourly bars, funding)", "2025-01-01:2026-12-24",
            row["sha256"], row["commit"], "lead session of 28 Dec 2026, on the owner's standing word", 1])


def main() -> None:
    dev, work = "--dev" in sys.argv, Path(sys.argv[1])
    end, a, e = ("2024-12-31", "2021-04-01", "2024-12-29") if dev else ("2026-12-24", "2025-01-01", "2026-12-21")
    folder, spot = ("daily", STORE / "nl_results/coin_premia/dev") if dev else ("daily_full", STORE / "nl_results/coin_premia/full")
    if not dev:
        enter()
        jobs = [[sys.executable, str(HERE / "fetch_regions.py"), w, "2021-01-01", "2026-12-25", "full"] for w in ("upbit", "coinbase")
                if not (STORE / f"ext/{w}_daily_full/provenance.jsonl").exists()]
        if not (spot / "spot_quote.parquet").exists():
            jobs.append([sys.executable, "-W", "ignore", str(HERE / "spot_raw.py"), str(spot), end])
        run = [subprocess.Popen(j) for j in jobs]
        if any(p.wait() for p in run):
            raise SystemExit("a source did not finish; run again with --continue")
    work.mkdir(parents=True, exist_ok=True)
    B = regions(end, folder)
    B["carry"] = carry(end, spot)
    C2 = carry(end, spot, mult=2)
    T = pd.read_parquet(STORE / "nl_results/coin_neutral/books.parquet")
    B = {k: v.loc[a:e] for k, v in B.items()}
    rows = []
    for k, b in B.items():
        n = b.net
        eq = n.cumsum()
        rows.append({"book": k, "return": n.mean() * 365, "vol": n.std() * 365**0.5, "sharpe": sr(n), "gross": sr(b.price + b.funding),
                     "double": sr(C2.net.loc[a:e]) if k == "carry" else sr(n - b.cost), "t": nwt(n, 30 if k == "carry" else 10), "maxloss": (eq - eq.cummax()).min(),
                     "cost": b.cost.mean() * 365, "funding": b.funding.mean() * 365, "names": b.names.mean(), "ci": interval(n),
                     "corr market": n.corr(T.market.loc[a:e]), "corr trend": n.corr(T.trend.loc[a:e]),
                     **{str(y): round(g.sum(), 3) for y, g in n.groupby(n.index.year)}})
    tab = pd.DataFrame(rows).set_index("book")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(tab.round(3).T.to_string())
    print("carry: share of the capital in pairs by year", B["carry"].used.groupby(B["carry"].index.year).mean().round(2).to_dict())
    p = {k: float(1 - norm.cdf(tab.t[k])) for k in DEV}
    v, still = {}, True
    for i, k in enumerate(sorted(p, key=p.get)):                                 # Holm at 5% over the three claims
        still &= p[k] <= 0.05 / (len(p) - i)
        s = tab.sharpe[k]
        good = still and tab.double[k] > 0 and (k == "carry" or s >= DEV[k] / 2)
        v[k] = "AGAINST" if s <= 0 else "CONFIRMED" if good else "NOT SHOWN"
    print("p", {k: round(x, 4) for k, x in p.items()}, "verdicts", v)
    shock = pd.date_range("2025-10-09", "2025-10-11")
    print("Sharpe without 10 and 11 Oct 2025", {k: round(sr(B[k].net.drop(shock, errors="ignore")), 2) for k in ("regions", "carry")})
    M = pd.DataFrame({"regions": B["regions"].net, "trend": T.trend.loc[a:e], "carry": B["carry"].net}).dropna()
    print("correlation\n", M.corr().round(2).to_string())
    mix = (M.regions + M.trend) / 2
    print("regions and trend, half and half: Sharpe", round(sr(mix), 2), "95%", interval(mix), "t", round(nwt(mix), 2), "return", round(mix.mean() * 365, 3),
          "max loss", round((mix.cumsum() - mix.cumsum().cummax()).min(), 3), {str(y): round(g.sum(), 3) for y, g in mix.groupby(mix.index.year)})
    print(pd.DataFrame({k: B[k].net.resample("QE").sum() for k in ("regions", "America", "Korea", "carry")}).round(3).to_string())
    pd.DataFrame({k: b.net for k, b in B.items()}).to_parquet(work / "books.parquet")
    (work / "result.json").write_text(json.dumps({"table": tab.to_dict(), "p": p, "verdicts": v}, indent=1, default=str))


if __name__ == "__main__":
    main()
