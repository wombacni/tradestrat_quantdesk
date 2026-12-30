# ruff: noqa: E501
"""Count for models-r05: US shares that trade enough, 1999 to 2021. COUNTS, SCATTER OF RANDOM BOOKS AND TURNOVER ONLY.

No return of a rule or signal is computed. Returns after a decision day are used in one place, `random_books`: books drawn by lot, each calendar
year's mean taken out, only their spread is printed. The inputs of `turnover_1999_2009` are built from days up to the decision; nothing after it is read there.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/models/r05_count.py
"""
from __future__ import annotations

import sys
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/center/momentum")]
import r03_wide as w  # noqa: E402

# US consumer prices (CPI-U, yearly mean, 1982-84 = 100), typed in from memory and not checked against a file; only the dollar line hangs on them
CPI = {1998: 163.0, 1999: 166.6, 2000: 172.2, 2001: 177.1, 2002: 179.9, 2003: 184.0, 2004: 188.9, 2005: 195.3, 2006: 201.6, 2007: 207.3, 2008: 215.3, 2009: 214.5,
       2010: 218.1, 2011: 224.9, 2012: 229.6, 2013: 233.0, 2014: 236.7, 2015: 237.0, 2016: 240.0, 2017: 245.1, 2018: 251.1, 2019: 255.7, 2020: 258.8, 2021: 271.0}
DIV = [("1990-01-01", 2.0), ("2001-02-01", 1.8), ("2002-01-01", 1.6), ("2004-01-01", 1.0)]   # Ritter 2026, Nasdaq volume counted twice
LINES = [1e6, 2e6, 5e6, 10e6]                                                               # dollars a day, prices of 2021
MAIN = 2e6
YEAR = 252
BAD = w.JUMP | w.HUGE | w.NOVOL | w.OTC
SPANS = [(1999, 2009), (2010, 2021), (2016, 2021)]


def sectors(sic: pd.Series) -> np.ndarray:
    """Rough industry groups by today's SIC code."""
    s = pd.to_numeric(sic, errors="coerce").fillna(0).astype(int).to_numpy()
    b = [100, 1000, 1500, 2000, 2800, 2900, 3500, 3700, 4000, 4900, 5000, 6000, 6500, 7000, 7370, 7380, 8000, 8100, 10000]
    return np.searchsorted(b, s, side="right")


class Data:
    def __init__(self):
        L = w.lines()
        L = L[L.common & ~L.unit & ~L.blank_cheque]
        self.P = w.Wide(L.sec.to_numpy(), need=("ret", "price", "usd", "mark", "primary", "exch"))
        self.L = L.set_index("sec").loc[self.P.secs]
        self.sector = sectors(self.L.sic)
        e = pd.read_parquet(w.panel.store() / "panel/ends.parquet").set_index("sec")
        self.paid = e.sharadar_reason_v1.reindex(self.P.secs).to_numpy()
        self.reason = e.reason.reindex(self.P.secs).fillna("").to_numpy()
        self.ended = self.L.ended.to_numpy(bool)
        self.last = np.searchsorted(self.P.days.to_numpy(), self.L["last"].to_numpy().astype("datetime64[ns]"))
        self.div = np.ones(len(self.P.days))
        for d, v in DIV:
            self.div[self.P.days >= d] = v

    def dollars(self, t: int, divide: bool = True) -> np.ndarray:
        x = np.nan_to_num(self.P.usd[t - 62 : t + 1])
        if divide:
            x = np.where(self.P.exch[t - 62 : t + 1] == 1, x / self.div[t - 62 : t + 1, None], x)
        return np.median(x, axis=0)

    def base(self, t: int) -> np.ndarray:
        """Every condition but the dollars, from data to the close of t."""
        P = self.P
        seen = P.row[t - YEAR + 1 : t + 1].all(axis=0) if t >= YEAR - 1 else np.zeros(len(P.secs), bool)
        m = P.mark[t - YEAR + 1 : t + 1]
        clean = ~((m & w.HUGE) > 0).any(axis=0) & ~((m[:-1] & w.SPIKE) > 0).any(axis=0) & (P.mark[t] & BAD == 0)
        return P.row[t] & P.primary[t] & (P.exch[t] < 3) & (np.nan_to_num(P.price[t]) >= 5) & seen & clean


def table(head, body):
    print("\n| " + " | ".join(map(str, head)) + " |\n|" + "---|" * len(head))
    for r in body:
        print("| " + " | ".join(str(x) for x in r) + " |")


def counts(D: Data) -> dict:
    P, rows, choice = D.P, {}, {}
    for t in P.ends[12:]:
        y = P.days[t].year
        r = rows.setdefault(y, [])
        base, usd, raw = D.base(t), D.dollars(t), D.dollars(t, divide=False)
        defl = CPI[y] / CPI[2021]
        n = [int((base & (usd >= k * defl)).sum()) for k in LINES]
        u = np.flatnonzero(base & (usd >= MAIN * defl))
        pool = np.flatnonzero(P.row[t] & P.primary[t] & (P.exch[t] < 3))
        rank = np.full(len(P.secs), 10**6)
        rank[pool[np.argsort(-usd[pool], kind="stable")]] = np.arange(1, len(pool) + 1)
        choice[t] = (u, rank)
        if not len(u):
            continue
        soon = D.ended[u] & (D.last[u] <= t + YEAR)
        bad = np.isin(D.reason[u], ["bankruptcy", "regulatory", "distress", "unknown", "voluntary"])
        r.append([len(pool), *n, int((base & (raw >= MAIN * defl)).sum()), D.ended[u].mean(), soon.mean(), (soon & bad).mean(),
                  *np.bincount(np.searchsorted([500, 1000, 2000], rank[u], side="left"), minlength=4) / len(u)])
    table(["Year", "listed", "1m", "2m", "5m", "10m", "2m, no Nasdaq divisor", "gone by 2021", "gone within a year", "of these badly", "rank 1-500", "-1000", "-2000", "beyond"],
          [[y, *[f"{v:.0f}" for v in np.mean(r, axis=0)[:6]], *[f"{v:.1%}" for v in np.mean(r, axis=0)[6:9]], *[f"{v:.0%}" for v in np.mean(r, axis=0)[9:]]] for y, r in rows.items() if y >= 1999])
    return {t: c for t, c in choice.items() if len(c[0])}


def month_after(D: Data, t: int, z: int, u: np.ndarray) -> np.ndarray:
    """What the lines u did from the close of t+1 to the close of z+1. Only `random_books` calls it."""
    P = D.P
    a, b = t + 1, min(z + 1, len(P.days) - 1)
    r = np.nan_to_num(P.ret[a + 1 : b + 1][:, u].astype(float))
    g = np.prod(1 + r, axis=0)
    gone = D.ended[u] & (D.last[u] >= a) & (D.last[u] < b)
    return np.where(gone, g * (1 + np.nan_to_num(D.paid[u])), g) - 1


def random_books(D: Data, choice: dict, draws: int = 300) -> None:
    """Long and short by lot inside each industry group, equal numbers on both sides; the spread of long less short."""
    rng = np.random.default_rng(20261230)
    ts, sizes = list(choice), {"50 and 50": 50, "100 and 100": 100, "a tenth each": 0.10, "a fifth each": 0.20}
    out = {k: [] for k in sizes}
    one, yrs = [], []
    for t, z_ in zip(ts[:-1], ts[1:], strict=True):
        u = choice[t][0]
        x = month_after(D, t, z_, u)
        s = D.sector[u]
        x = x - pd.Series(x).groupby(s).transform("mean").to_numpy()
        one.append(np.sqrt(np.mean(np.clip(x, -1, 1) ** 2)))
        yrs.append(D.P.days[t].year)
        order = np.argsort(rng.random((draws, len(u))) + s[None, :], axis=1)       # by industry group, inside it by lot
        for k, n in sizes.items():
            n = int(n if n > 1 else round(n * len(u)))
            pos = (np.arange(2 * n) + 0.5) * len(u) / (2 * n)                       # evenly over the groups, long and short in turn
            i = order[:, pos.astype(int)]
            out[k].append(x[i[:, 0::2]].mean(axis=1) - x[i[:, 1::2]].mean(axis=1))
    yrs = np.array(yrs)
    body = []
    for a, b in SPANS:
        m = (yrs >= a) & (yrs <= b)
        row = [f"{a}-{b}", int(m.sum()), f"{np.sqrt(np.mean(np.array(one)[m] ** 2)):.1%}"]
        for k in sizes:
            v = np.array(out[k])[m]
            v = v - pd.DataFrame(v).groupby(yrs[m]).transform("mean").to_numpy()
            row.append(f"{np.sqrt((v**2).mean() * 12 / 11) * sqrt(12):.1%}")
        body.append(row)
    print("\nSpread a year of long less short, drawn by lot, one dollar long and one dollar short (half of it with half the money on each side)")
    table(["Span", "months", "a share in a month, less its group", *sizes], body)


def z(x: np.ndarray, s: np.ndarray) -> np.ndarray:
    """Rank inside the universe, less the mean rank of the industry group."""
    r = pd.Series(x).rank(pct=True).fillna(0.5)
    return (r - r.groupby(s).transform("mean")).to_numpy()


def inputs(D: Data, t: int, u: np.ndarray) -> dict[str, np.ndarray]:
    """Inputs in the direction the literature names, from the days to t. Nothing after t is touched."""
    P, s = D.P, D.sector[u]
    R = np.nan_to_num(P.ret[t - YEAR + 1 : t + 1][:, u].astype(float))
    V = np.nan_to_num(P.usd[t - YEAR + 1 : t + 1][:, u].astype(float))
    past = np.prod(1 + R[:-21], axis=0) - 1
    last = np.prod(1 + R[-21:], axis=0) - 1
    vol = R.std(axis=0)
    level = np.cumprod(1 + R, axis=0)
    busy = z(V[-21:].mean(axis=0) / np.maximum(V.mean(axis=0), 1), s)                # dollars against its own year: the shares outstanding are not on file
    even = np.sign(past) * ((R[:-21] > 0).mean(axis=0) - (R[:-21] < 0).mean(axis=0))
    jump = np.sort(R[-21:], axis=0)[-5:].mean(axis=0)
    market = np.prod(1 + R.mean(axis=1)) - 1
    zl, zp = z(last, s), z(past, s)
    out = {"strength of 12 months less the last": zp, "the same, even path": zp * (0.5 + z(even, s)), "last month x busy": zl * 2 * busy, "calm over a year": -z(vol, s),
           "largest days x good market": -z(jump, s) * (1.0 if market > 0 else 0.5), "near the year's high": z(level[-1] / level.max(axis=0), s)}
    if t >= 3 * YEAR:
        old = np.nan_to_num(P.ret[t - 3 * YEAR + 1 : t - YEAR + 1][:, u].astype(float))
        out["fallen in years 2 and 3"] = -z(np.prod(1 + old, axis=0), s)
        same = [np.prod(1 + np.nan_to_num(P.ret[t - k * YEAR + 1 : t - k * YEAR + 22][:, u].astype(float)), axis=0) for k in (1, 2, 3)]
        out["same month of earlier years"] = z(np.mean(same, axis=0), s)
    return out


def turnover_1999_2009(D: Data, choice: dict) -> None:
    ts = [t for t in choice if 1999 <= D.P.days[t].year <= 2009]
    n = len(D.P.secs)
    ways = (("plain", 0.9), ("band 10/30", 0.7), ("band 10/50", 0.5))
    held = {k: {} for k, _ in ways}
    plain, moved, tiers, persist, prev = [], {}, {1: [], -1: []}, {}, {}
    young, cheap, wild = {1: [], -1: []}, {1: [], -1: []}, {1: [], -1: []}
    firstday = np.where(D.P.row.any(axis=0), D.P.row.argmax(axis=0), 10**6)
    for t in ts:
        u, rank = choice[t]
        each = inputs(D, t, u)
        score = np.mean([v / v.std() for v in each.values()], axis=0)
        for k, v in {**each, "all, equal weights": score}.items():
            now = pd.Series(v, index=u)
            if k in prev:
                persist.setdefault(k, []).append(now.corr(prev[k], method="spearman"))
            prev[k] = now
        pct = np.full(n, np.nan)
        pct[u] = pd.Series(score).rank(pct=True).to_numpy()
        sets = {}
        for side in (1, -1):
            p = pct if side == 1 else 1 - pct + 1 / len(u)
            best = np.flatnonzero(p > 0.9)
            sets[side] = set(best)
            tiers[side].append(np.bincount(np.searchsorted([500, 1000, 2000], rank[best], side="left"), minlength=4) / len(best))
            young[side].append((t - firstday[best] < 3 * YEAR).mean() if t > 4 * YEAR else np.nan)
            cheap[side].append((D.P.price[t, best] < 10).mean())
            wild[side].append(np.nanmedian(np.nanstd(D.P.ret[t - 62 : t + 1][:, best].astype(float), axis=0)) * sqrt(252))
            for name, out_at in ways:
                old = held[name].get(side, set())
                keep = {c for c in old if np.isfinite(p[c]) and p[c] > out_at}
                add = [c for c in best[np.argsort(-p[best])] if c not in keep][: max(0, len(best) - len(keep))]
                new = keep | set(add)
                if old:
                    moved.setdefault((name, side), []).append(len(new - old) / len(new))
                held[name][side] = new
        plain.append(sets)
        if len(plain) > 3:
            for side in (1, -1):
                moved.setdefault(("three parts, each held three months", side), []).append(len(sets[side] - plain[-4][side]) / len(sets[side]) / 3)
    print("\nBought a month as a share of the side (the same is sold), all inputs with equal weights, 1999 to 2009")
    table(["Way of holding", "long side", "short side"], [[k, *[f"{np.mean(moved[k, s]):.0%}" for s in (1, -1)]] for k in (*[a for a, _ in ways], "three parts, each held three months")])
    print("\nRank against the month before (Spearman)")
    table(["Input", "link"], [[k, f"{np.mean(v):.2f}"] for k, v in persist.items()])
    print("\nWhat the outer tenths are")
    table(["Side", "rank 1-500", "-1000", "-2000", "beyond", "under three years on file", "under 10 dollars", "swing a year, middle share"],
          [[{1: "best", -1: "worst"}[s], *[f"{v:.0%}" for v in np.mean(tiers[s], axis=0)], f"{np.nanmean(young[s]):.0%}", f"{np.mean(cheap[s]):.0%}", f"{np.mean(wild[s]):.0%}"] for s in (1, -1)])


def look_ahead(D: Data, choice: dict) -> None:
    P, bad = D.P, 0
    for t in [list(choice)[k] for k in (30, 90, 200)]:
        u, _ = choice[t]
        a = inputs(D, t, u)
        keep = {c: getattr(P, c)[t + 1 : t + 300].copy() for c in ("ret", "usd", "price", "row", "mark")}
        for c in keep:
            getattr(P, c)[t + 1 : t + 300] = 0
        b, ub = inputs(D, t, u), np.flatnonzero(D.base(t) & (D.dollars(t) >= MAIN * CPI[P.days[t].year] / CPI[2021]))
        for c, v in keep.items():
            getattr(P, c)[t + 1 : t + 300] = v
        bad += sum(not np.array_equal(a[k], b[k]) for k in a) + (not np.array_equal(u, ub))
    print("\nLater days destroyed at three dates: inputs or lists that changed:", bad)


def main() -> None:
    D = Data()
    print("Panel:", w.stamp(), "| lines", len(D.P.secs), "| sessions", len(D.P.days), "to", D.P.days[-1].date())
    choice = counts(D)
    look_ahead(D, choice)
    random_books(D, choice)
    turnover_1999_2009(D, choice)


if __name__ == "__main__":
    main()
