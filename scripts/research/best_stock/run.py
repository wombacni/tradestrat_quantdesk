# ruff: noqa: E501
"""The best stocks of the past months, held for months. ``python run.py WORK END [--enter]``; settings config/research/best_stock.yaml."""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/nl"), str(ROOT / "scripts/research/neutral")]
CFG = yaml.safe_load((ROOT / "config/research/best_stock.yaml").read_text())
STORE = Path(os.environ["QUANTDESK_STORE"])
PLAN = "best_stock"
LOCKED = pd.Timestamp("2022-01-03")
TWIN = 0.9995


def load(end: str) -> dict:
    from tests_ndx_leaders import stock_join

    from quantdesk import us_panel

    j = stock_join.joined_panel("sp500", end)
    close, member = j.close.copy(), j.member.copy()
    raw = pd.read_csv(STORE / "meta/sp500_membership.csv", parse_dates=["start", "end"])
    folder = STORE / "ext/us_panel"
    up = pd.read_parquet(folder / "close.parquet").loc[:end]
    live_all = {}
    have = set(zip(j.missing.label, pd.to_datetime(j.missing.start), strict=True))    # by interval: a ticker can have two lives
    for x in raw.itertuples():
        if (x.ticker, x.start) not in have or x.ticker not in up:
            continue
        on = (up.index >= x.start) & ((up.index < x.end) if pd.notna(x.end) else True)
        if (up[x.ticker].notna().to_numpy() & on).sum() > 20:
            live_all.setdefault(f"{x.ticker}.up", []).append((x.ticker, on))
    for col, parts in live_all.items():
        close[col] = up[parts[0][0]].reindex(close.index)
        flag = np.logical_or.reduce([p[1] for p in parts])
        member[col] = pd.Series(flag, up.index).reindex(close.index).fillna(False).astype(bool)
    close, member = close.copy(), member.copy()
    twins = same_stock_twice(close, member)
    gone = sorted({b if b.endswith(".up") else a for a, b, _ in twins if a.endswith(".up") or b.endswith(".up")})
    close, member = close.drop(columns=gone), member.drop(columns=gone)          # a member under two tickers: the store's series stays
    paid = us_panel.load(["r1000"], start="2020-01-02", end="2020-01-31", lookback=0).delisting("by_reason_v1")
    spy = pd.read_parquet(STORE / "daily_wide/close.parquet", columns=["SPY"]).SPY.loc[:end].reindex(close.index)
    cash = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3.reindex(close.index, method="ffill") / 100
    return {"close": close, "member": member.reindex(columns=close.columns).fillna(False).astype(bool), "bench": spy, "cash": cash, "paid": paid, "added": sorted(set(live_all) - set(gone)), "twins": twins}


def same_stock_twice(close: pd.DataFrame, member: pd.DataFrame) -> list[tuple[str, str, float]]:
    """Pairs of columns that are members on the same days and move alike (merger partners reach 0.997, one stock twice 0.9995)."""
    r = close.pct_change(fill_method=None).where(member.reindex(columns=close.columns).fillna(False).astype(bool)).iloc[1:]
    out = []
    for _, g in r.groupby(r.index.year):
        x = g.loc[:, g.notna().sum() > 15]
        if x.shape[1] < 2:
            continue
        c = np.triu(np.nan_to_num(x.corr(min_periods=15).to_numpy()), 1)
        out += [(x.columns[a], x.columns[b], round(float(c[a, b]), 5)) for a, b in np.argwhere(c > TWIN)]
    return sorted(set(out))


class Market:
    """Prices with the end of dead series filled: last price less the table's loss, then unchanged."""

    def __init__(self, d: dict):
        self.days = d["close"].index
        c = d["close"].to_numpy(float).copy()
        self.real = np.isfinite(c)
        self.names = list(d["close"].columns)
        T = len(c)
        for k, n in enumerate(self.names):
            at = np.flatnonzero(self.real[:, k])
            if len(at) and at[-1] < T - 1:
                loss = d["paid"].get(n.split(".")[0], 0.0)
                c[at[-1] + 1 :, k] = c[at[-1], k] * (1 + (loss if np.isfinite(loss) else 0.0))
        self.px = pd.DataFrame(c).ffill().to_numpy()
        self.member = d["member"].to_numpy(bool)
        m = pd.Series(np.arange(T), self.days)
        self.ends = m.groupby([self.days.year, self.days.month]).last().to_numpy()
        if self.days[-1].day < 25 and len(self.ends) > 1:
            self.ends = self.ends[:-1]                                           # the last month is not over
        self.bench, self.cash = d["bench"].ffill().to_numpy(float), d["cash"].to_numpy(float)

    def past(self, m: int, watch: int, short: bool) -> np.ndarray:
        """Return over the watch time for members that trade on the signal day; nan where not rankable."""
        t, s = self.ends[m], self.ends[m - watch]
        a = self.px[s].copy()
        a[~self.real[s]] = np.nan
        if short:                                                                 # listed since: from the first price
            young = ~self.real[: s + 1].any(axis=0) & self.real[s : t - 20].any(axis=0)
            for k in np.flatnonzero(young):
                a[k] = self.px[s + np.flatnonzero(self.real[s : t + 1, k])[0], k]
        r = self.px[t] / a - 1
        r[~(self.member[t] & self.real[t])] = np.nan
        return r


def book(mk: Market, watch: int, hold: int, top: int, first: pd.Timestamp, last: pd.Timestamp, phase: int, lag: int = 1, short: bool = False,
         cost: float = 5e-4, choose=None, january: bool = False) -> tuple[pd.Series, list]:
    """Value of one dollar by day from the first fill, and the trades."""
    v, log = np.full(len(mk.days), np.nan), []
    ms = [m for m in range(watch, len(mk.ends)) if mk.days[mk.ends[m]] >= first - pd.Timedelta(days=5) and mk.ends[m] + lag < len(mk.days)]
    if january:
        ms = [m for m in ms if mk.days[mk.ends[m]].month == 12]
    else:
        ms = ms[phase::hold]
    stop = mk.days.searchsorted(last, side="right") - 1
    money, held = 1.0, np.zeros(mk.px.shape[1])
    for i, m in enumerate(ms):
        a = mk.ends[m] + lag
        b = min(mk.ends[ms[i + 1]] + lag if i + 1 < len(ms) else stop, stop)
        if a >= stop:
            break
        r = mk.past(m, watch, short)
        pick = choose(r) if choose else np.argsort(-np.where(np.isfinite(r), r, -np.inf), kind="stable")[: min(top, int(np.isfinite(r).sum()))]
        w = np.zeros_like(held)
        w[pick] = 1 / len(pick)
        money *= 1 - cost * np.abs(w - held).sum()
        rel = mk.px[a : b + 1, pick] / mk.px[a, pick]
        path = money * rel.mean(axis=1)
        v[a : b + 1] = path
        log.append((mk.days[a], [mk.names[k] for k in pick], float(r[pick].mean()), float(path[-1] / money - 1), float(mk.bench[b] / mk.bench[a] - 1)))
        held = np.zeros_like(held)
        held[pick] = rel[-1] / rel[-1].sum()
        money = path[-1]
    return pd.Series(v, mk.days).dropna(), log


def mean_book(mk: Market, watch: int, hold: int, top: int, first, last, **k) -> tuple[pd.Series, list[pd.Series]]:
    """Every starting month as a book of its own; the mean of the daily returns (equal money each day)."""
    v = [book(mk, watch, hold, top, first, last, p, **k)[0] for p in range(hold)]
    start = max(x.index[0] for x in v)
    v = [x.loc[start:] / x.loc[start] for x in v]
    return pd.concat([x.pct_change() for x in v], axis=1).mean(axis=1).iloc[1:], v


def nwt(x: np.ndarray, lags: int = 12) -> float:
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return float(x.mean() / (s**0.5 / len(x)))


def figures(r: pd.Series, mk: Market) -> dict:
    b = pd.Series(mk.bench, mk.days).pct_change().reindex(r.index)
    c = pd.Series(mk.cash, mk.days).reindex(r.index).ffill() / 252
    yrs = len(r) / 252
    eq = (1 + r).cumprod()
    m = np.log1p(r).resample("ME").sum() - np.log1p(b).resample("ME").sum()
    mo = pd.DataFrame({"r": (r - c), "b": (b - c)}).resample("ME").sum()
    beta = mo.r.cov(mo.b) / mo.b.var()
    al = (mo.r - beta * mo.b).to_numpy()
    return {"a year": eq.iloc[-1] ** (1 / yrs) - 1, "SPY": (1 + b).prod() ** (1 / yrs) - 1, "vol": r.std() * 252**0.5, "sharpe": (r - c).mean() / r.std() * 252**0.5,
            "SPY sharpe": (b - c).mean() / b.std() * 252**0.5, "max loss": (eq / eq.cummax()).min() - 1, "t lead": nwt(m.to_numpy()), "beta": beta, "alpha": al.mean() * 12, "t alpha": nwt(al)}


def enter() -> None:
    from bench import prereg

    _, row = prereg.require_frozen(PLAN)
    path = ROOT / "docs/research/next-level/locked_reads.csv"
    if any(f",{PLAN},locked," in x for x in path.read_text().splitlines()):
        return
    with path.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow([dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), PLAN, "locked", "S&P 500 members (stock_join and us_panel), daily",
                                                     "2022-01-03:2026-12-11", row["sha256"], row["commit"], "lead session of 28 Dec 2026, on the owner's request", 4])


def main() -> None:
    work, end = Path(sys.argv[1]), sys.argv[2]
    if pd.Timestamp(end) >= LOCKED:
        enter()
    work.mkdir(parents=True, exist_ok=True)
    mk = Market(load(end))
    last = mk.days[-1]
    P = CFG["periods"]
    span = {k: (pd.Timestamp(a), min(pd.Timestamp(b), last)) for k, (a, b) in P.items()}
    n = pd.Series((mk.member & mk.real).sum(axis=1), mk.days)
    print("members with a price by year", n.groupby(n.index.year).mean().round(0).astype(int).to_dict())

    q = CFG["picture"]
    a, b = span["picture"]
    v, log = book(mk, q["watch_months"], q["hold_months"], 1, a, b, 0, lag=0, short=True, cost=0.0, january=True)
    print("\nPICTURE: 10,000 became", round(10_000 * v.iloc[-1]), "SPY", round(10_000 * mk.bench[mk.days.get_loc(v.index[-1])] / mk.bench[mk.days.get_loc(v.index[0])]), "largest loss", round((v / v.cummax()).min() - 1, 3))
    for d, s, was, got, sp in log:
        print(f"  {d.date()} {s[0]:10s} past {was:7.0%}  then {got:7.0%}  SPY {sp:6.0%}")
    for name, k in (("rankable all year", {"short": False, "lag": 0, "cost": 0.0}), ("and a day later, 5 bp", {"short": False, "lag": 1})):
        for top in (1, 2, 3):
            x, lg = book(mk, 12, 12, top, a, b, 0, january=True, **k)
            print(f"January, {name}, best {top}: 10,000 became {10_000 * x.iloc[-1]:,.0f}; largest loss {(x / x.cummax()).min() - 1:.0%}", [" ".join(z[1]) for z in lg] if top == 1 else "")
    for s, e in span.values():
        if e <= s:
            continue
        print(f"\nBEST ONE, 12 months, by starting month, {s.year} to {e.year}: money from 10,000")
        out = {}
        for p in range(12):
            x, lg = book(mk, 12, 12, 1, s, e, p)
            out[x.index[0].strftime("%b")] = round(10_000 * x.iloc[-1])
        bench = 10_000 * mk.bench[mk.days.searchsorted(e, side="right") - 1] / mk.bench[mk.days.searchsorted(s)]
        print("  ", out, "| median", int(np.median(list(out.values()))), "| SPY", round(bench))

    rows, daily = [], {}
    for (w, h, t), (k, (s, e)) in product(product(CFG["grid"]["watch_months"], CFG["grid"]["hold_months"], CFG["grid"]["names"]), span.items()):
        if e <= s:
            continue
        r, vs = mean_book(mk, w, h, t, s, e)
        f = figures(r, mk)
        cagr = [x.iloc[-1] ** (252 / len(x)) - 1 for x in vs]
        rows.append({"period": k, "watch": w, "hold": h, "names": t, **f, "worst start": min(cagr), "best start": max(cagr), "starts above SPY": np.mean(np.array(cagr) > f["SPY"])})
        daily[k, w, h, t] = r
    G = pd.DataFrame(rows)
    G.to_csv(work / "grid.csv", index=False)
    pd.set_option("display.width", 220, "display.max_columns", 40)
    for k, g in G.groupby("period", sort=False):
        print(f"\nGRID {k}: SPY {g.SPY.mean():.1%} a year, Sharpe {g['SPY sharpe'].mean():.2f}. Return a year, mean of all starting months")
        print((g.pivot_table(index=["names", "watch"], columns="hold", values="a year") * 100).round(1).to_string())
        print("Sharpe\n", g.pivot_table(index=["names", "watch"], columns="hold", values="sharpe").round(2).to_string())
        print("cells above SPY in return", round((g["a year"] > g.SPY).mean(), 2), "in Sharpe", round((g.sharpe > g["SPY sharpe"]).mean(), 2), "| lead with t above 2:", int((g["t lead"] > 2).sum()), "of", len(g), "| alpha t above 2:", int((g["t alpha"] > 2).sum()),
              "| median largest loss", round(g["max loss"].median(), 2))
        print(g[(g.watch == 12) & (g.hold == 12)].drop(columns=["period", "watch", "hold"]).round(3).to_string(index=False))

    c = CFG["claim"]
    res = {}
    for k in span:
        if (k, 12, 12, 1) in daily:
            r = pd.concat([daily[k, c["watch_months"], c["hold_months"], t] for t in c["names"]], axis=1).mean(axis=1)
            res[k] = figures(r, mk)
            y = r.groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1)
            sp = pd.Series(mk.bench, mk.days).pct_change().reindex(r.index).groupby(r.index.year).apply(lambda x: (1 + x).prod() - 1)
            print(f"\nCLAIM {k}:", {a1: round(float(b1), 3) for a1, b1 in res[k].items()}, "\n  years, book and SPY:", {int(i): (round(float(y[i]), 2), round(float(sp[i]), 2)) for i in y.index})

    rng = np.random.default_rng(28)
    a, b = span["picture"]
    for name, pool in (("any member", None), ("one of the ten best", 10), ("one of the 50 best", 50)):
        def pick(r, pool=pool):
            ok = np.flatnonzero(np.isfinite(r)) if pool is None else np.argsort(-np.where(np.isfinite(r), r, -np.inf))[:pool]
            return rng.choice(ok, 1)
        got = np.array([book(mk, 12, 12, 1, a, b, 0, january=True, choose=pick)[0].iloc[-1] for _ in range(CFG["random_draws"] // 5)]) * 10_000
        print(f"RANDOM each January, {name}: median {np.median(got):,.0f}, 5% {np.quantile(got, 0.05):,.0f}, 95% {np.quantile(got, 0.95):,.0f}, 99% {np.quantile(got, 0.99):,.0f}, best {got.max():,.0f}")
    (work / "claim.json").write_text(json.dumps(res, indent=1, default=float))
    pd.DataFrame({"_".join(map(str, k)): r for k, r in daily.items()}).to_parquet(work / "daily.parquet")


if __name__ == "__main__":
    main()
