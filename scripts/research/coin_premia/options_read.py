# ruff: noqa: E501
"""Plan `coin_options`: straddles sold at the volatility sellers really got. ``python options_read.py WORK [--dev | --continue]``."""

from __future__ import annotations

import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import read as r
from scipy.stats import norm
from straddle_screen import value

C = r.CFG["option_trades"]
F = C["fees"]
N = 30


def quotes(end: str) -> dict[str, pd.DataFrame]:
    """Per coin and day: volatility of trades started by a seller (`bid`), of all trades (`mid`), number of trades."""
    t = pd.concat([pd.read_parquet(p) for p in sorted((r.STORE / "ext/deribit_option_trades").glob("*.parquet"))])
    t = t[(t.day <= end) & ~t.block & (t.iv > 5) & (t.iv < 400)]
    t["tenor"] = (pd.to_datetime(t.expiry, format="%d%b%y") - t.day).dt.days
    t = t[t.tenor.between(*C["tenor_days"])]
    out = {}
    for g, coins in C["groups"].items():
        for c in coins:
            x = t[(t.coin == c) & ((t.strike / t["index"] - 1).abs() <= C["near_the_money"][g])]
            s = x[x.side == "sell"].groupby("day").iv.agg(["median", "size"])
            b = x[x.side == "buy"].groupby("day").iv.median()
            q = pd.DataFrame({"bid": s["median"].where(s["size"] >= C["least_trades"]), "ask": b, "mid": x.groupby("day").iv.median(), "n": x.groupby("day").size()})
            out[c] = q / [100, 100, 100, 1]
    return out


def book(q: pd.DataFrame, px: pd.Series, fund: pd.Series, mult: float = 1.0) -> pd.DataFrame:
    days = px.index
    bid = q.bid.reindex(days).to_numpy()
    mid = q.mid.reindex(days).ffill(limit=10).to_numpy()
    p, T = px.to_numpy(), len(days)
    gross, cost, delta = np.zeros(T), np.zeros(T), np.zeros(T)
    for t in np.flatnonzero(np.isfinite(bid) & np.isfinite(p)):
        k, v0 = p[t], bid[t] - (mult - 1) * max(mid[t] - bid[t], 0)              # at double costs also twice the distance to the middle
        root = np.sqrt(N / 365)
        vega = 2 * k * root * norm.pdf(v0 * root / 2)
        n = 0.1 / (v0 * vega) / N
        e = min(t + N, T - 1)
        tau, s, v = (N - np.arange(e - t + 1)) / 365, p[t : e + 1], pd.Series(mid[t : e + 1]).ffill().fillna(v0).to_numpy()
        val, dl = value(s, k, v, tau)
        got = value(s[:1], k, np.array([v0]), tau[:1])[0][0]                     # money received
        gross[t] += n * (got - val[0])
        gross[t + 1 : e + 1] += n * (-np.diff(val) + dl[:-1] * np.diff(s))
        cost[t] += n * mult * 2 * min(F["option"] * k, F["option_cap"] * got / 2)
        if e == t + N:
            cost[e] += n * mult * min(F["delivery"] * p[e], F["option_cap"] * abs(p[e] - k))
        delta[t:e] += n * dl[:-1]
    f = np.concatenate([[0.0], (delta * p)[:-1] * fund.to_numpy()[1:]])         # the hedge is long `delta` coins
    cost += np.abs(np.diff(delta, prepend=0)) * p * F["hedge_bp"] * 1e-4 * mult
    return pd.DataFrame({"net": gross - f - cost, "gross": gross, "funding": -f, "cost": cost}, days)


def enter() -> None:
    sys.path.insert(0, str(r.ROOT / "scripts/nl"))
    from bench import prereg
    _, row = prereg.require_frozen("coin_options")
    path = r.NL / "locked_reads.csv"
    if any(",coin_options,locked," in x for x in path.read_text().splitlines()):
        if "--continue" not in sys.argv:
            raise SystemExit("already read")
        return
    with path.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow([dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "coin_options", "locked", "Deribit option trades near the money",
                                                     "2025-01-01:2026-12-24", row["sha256"], row["commit"], "lead session of 28 Dec 2026, on the owner's word to load missing data", 0])


def main() -> None:
    dev, work = "--dev" in sys.argv, Path(sys.argv[1])
    a, e = ("2024-12-01", "2024-12-31") if dev else ("2025-01-01", "2026-12-24")
    if not dev:
        enter()
        job = [subprocess.Popen([sys.executable, str(Path(__file__).with_name("fetch_options.py")), *x]) for x in ((a, "2025-12-31"), ("2026-01-01", e))]
        if any([p.wait() for p in job]):
            raise SystemExit("a source did not finish; run again with --continue")
    work.mkdir(parents=True, exist_ok=True)
    Q = quotes(e)
    P = {k: pd.read_parquet(r.PANEL / f"{k}.parquet").loc[a:e] for k in ("close", "funding_day")}
    one, two = {}, {}
    for c, q in Q.items():
        s = f"{c}USDT"
        one[c], two[c] = (book(q, P["close"][s], P["funding_day"][s].fillna(0), m) for m in (1, 2))
        d = q.loc[a:e]
        print(c, "days sold", round(float(d.bid.reindex(P["close"].index).notna().mean()), 2), "trades a day", int(d.n.median()), "median bid, middle, ask", (d[["bid", "mid", "ask"]].median() * 100).round(1).tolist(),
              "half spread", round(float((d.mid - d.bid).median() * 100), 2))
    B, D = {}, {}
    for g, coins in C["groups"].items():
        B[g], D[g] = (sum(x[c] for c in coins) / len(coins) for x in (one, two))
    rows, p = [], {}
    for k, b in {**B, **one}.items():
        x, y = b.net.iloc[1:], (D | two)[k].net.iloc[1:]
        z = x * 0.15 / (x.std() * 365**0.5)
        rows.append({"book": k, "sharpe": r.sr(x), "gross": r.sr(b.gross.iloc[1:]), "double": r.sr(y), "t": r.nwt(x, 30), "ci": r.interval(x), "worst day sd": x.min() / x.std(),
                     "max loss at 15%": (z.cumsum() - z.cumsum().cummax()).min(), **{str(i): r.sr(v) for i, v in x.groupby(x.index.year)}})
        if k in B:
            p[k] = float(1 - norm.cdf(rows[-1]["t"]))
    tab = pd.DataFrame(rows).set_index("book")
    pd.set_option("display.width", 220)
    print(tab.round(2).to_string())
    v, still = {}, True
    for i, k in enumerate(sorted(p, key=p.get)):
        still &= p[k] <= 0.05 / (len(p) - i)
        v[k] = "AGAINST" if tab.sharpe[k] <= 0 else "CONFIRMED" if still and tab.double[k] > 0 else "NOT SHOWN"
    print("p", {k: round(q, 4) for k, q in p.items()}, "verdicts", v)
    T = pd.read_parquet(r.STORE / "nl_results/coin_neutral/books.parquet").trend
    M = pd.DataFrame({**{k: b.net for k, b in B.items()}, "trend": T}).loc[a:e].fillna(0)
    print("correlation\n", M.corr().round(2).to_string())
    pd.DataFrame({k: b.net for k, b in {**B, **one}.items()}).to_parquet(work / "options.parquet")
    (work / "options.json").write_text(json.dumps({"table": tab.to_dict(), "p": p, "verdicts": v}, indent=1, default=str))


if __name__ == "__main__":
    main()
