# ruff: noqa: E501
"""Checker's own recomputation of round cross_asset-r12, written from the plan alone.

    python check_r12.py <scratch>             both results; cases and figures to <scratch>/checker
    python check_r12.py <scratch> faults      both results and the fault counts on the same cases
    python check_r12.py <scratch> result3     the third result alone (nothing of the first two is computed)

Prices come only through r12_halves.learning (the learning half). Statistics only are printed.

Choices where the plan was silent:
- sessions are the dates of the file (every paper has a row on each of them from first to last price);
- "listed more than 250 sessions": more than 250 sessions after the first price;
- "payment dated at most 130 days before": 0 to 130 days, the day itself included;
- the factor on a mended first payment is not capped at 1;
- result 2: all papers together for the five windows, pfd and etd apart for sessions 1 to 62 (the first run
  read the sentence as both kinds apart for every window; see the note);
- result 1 asks for no payment within 130 days (the plan states it for result 2 only);
- an index day with fewer than three papers goes to the kept index day before; a thin first one to the next.
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
WINDOWS = [(1, 5), (5, 20), (20, 62), (62, 125), (125, 250), (1, 62)]
BLOCKS = pd.DatetimeIndex([pd.Timestamp("2014-11-01") + pd.DateOffset(months=3 * i) for i in range(28)])


def door(scratch: Path):
    spec = importlib.util.spec_from_file_location("r12_halves", HERE / "r12_halves.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    t, d = mod.learning(scratch)
    assert d.date.max() <= pd.Timestamp("2021-12-31")
    return t.set_index("ticker"), d


class Book:
    """Papers and days as matrices: sessions down, papers across."""

    def __init__(self, scratch: Path):
        t, d = door(scratch)
        self.t = t
        self.cal = pd.DatetimeIndex(np.sort(d.date.unique()))
        self.names = t.index.to_numpy()
        wide = lambda c: d.pivot(index="date", columns="ticker", values=c).reindex(index=self.cal, columns=self.names).to_numpy(float)  # noqa: E731
        close = wide("close")
        self.has = ~np.isnan(close)
        self.close = pd.DataFrame(close).ffill().to_numpy()
        self.unadj = wide("closeunadj")
        self.vol = wide("volume")
        n = len(self.cal)
        self.first = np.array([self.has[:, j].argmax() for j in range(len(self.names))])
        self.last = np.array([n - 1 - self.has[::-1, j].argmax() for j in range(len(self.names))])

        p = pd.read_parquet(scratch / "payments_mended.parquet")
        p = p[p.ticker.isin(self.names) & (p.date <= self.cal[-1])].sort_values(["ticker", "date"]).copy()
        col = pd.Series(np.arange(len(self.names)), index=self.names)
        p["j"] = col.reindex(p.ticker).to_numpy()
        p["s"] = self.cal.searchsorted(p.date)
        scale = self.close[p.s, p.j] / pd.DataFrame(self.unadj).ffill().to_numpy()[p.s, p.j]
        p["paid"] = p.value * np.where(np.isfinite(scale), scale, 1.0)
        head = ~p.duplicated("ticker")
        first_price = t["first"].reindex(p.ticker).to_numpy()
        days = (p.date.to_numpy() - first_price) / np.timedelta64(1, "D")
        cut = head & (p.how == "mended") & t.new.reindex(p.ticker).to_numpy()
        p.loc[cut, "paid"] *= (days[cut.to_numpy()] + 20) / 91.3
        self.pay = p
        self.earliest = p[head].set_index("ticker")

        flow = np.zeros((n, len(self.names)))
        np.add.at(flow, (p.s.to_numpy(), p.j.to_numpy()), p.paid.to_numpy())
        self.cum = flow.cumsum(axis=0)
        # date of the latest payment up to each session
        lastpay = np.full((n, len(self.names)), np.nan)
        day = (p.date - pd.Timestamp("1970-01-01")).dt.days.to_numpy()
        lastpay[p.s.to_numpy(), p.j.to_numpy()] = day
        self.lastpay = pd.DataFrame(lastpay).ffill().to_numpy()
        self.day = ((self.cal - pd.Timestamp("1970-01-01")).days).to_numpy()
        self.isnew = t.new.to_numpy()
        self.group = np.where(t.kind.to_numpy() == "etd", "etd", "pfd")

    def ret(self, j, a: int, b: int):
        """Return from close of session a to close of session b (positions in the calendar)."""
        return (self.close[b, j] + self.cum[b, j] - self.cum[a, j]) / self.close[a, j] - 1

    def yard(self, group: str, a: int) -> np.ndarray:
        age = a - self.first
        ok = (self.group == group) & self.has[a] & (self.vol[a] > 0) & (~self.isnew | (age > 250))
        ok &= (self.unadj[a] >= 20) & (self.unadj[a] <= 30) & (self.day[a] - self.lastpay[a] <= 130)
        return np.flatnonzero(ok)

    def case(self, j: int, a: int, b: int) -> dict:
        y = self.yard(self.group[j], a)
        r = self.ret(y, a, b)
        own = self.ret(j, a, b)
        return {"j": j, "ticker": self.names[j], "group": self.group[j], "a": a, "b": b, "own": own, "yard": r.mean(), "lead": own - r.mean(), "n_yard": len(y)}


def cases1(k: Book) -> pd.DataFrame:
    month = pd.Series(np.arange(len(k.cal)), index=k.cal).groupby(k.cal.to_period("M")).max()
    ends = month.to_numpy()
    rows = []
    for j in np.flatnonzero(k.isnew & (k.t["first"] >= "2019-11-01").to_numpy()):
        f = k.first[j]
        later = ends[ends - f >= 2]
        if not len(later) or f + 1 > k.last[j]:
            continue
        b = int(later[0])
        rows.append(k.case(j, f + 1, b) | {"index_day": k.cal[b], "first": k.cal[f]})
    c = pd.DataFrame(rows)
    sizes = c.index_day.value_counts().sort_index()
    home, kept = {}, None
    for day, size in sizes.items():
        if size >= 3:
            kept = day
        home[day] = kept
    firstkept = next(v for v in home.values() if v is not None)
    c["group_day"] = c.index_day.map(lambda x: home[x] if home[x] is not None else firstkept)
    return c


def figures1(c: pd.DataFrame) -> dict:
    m = c.groupby("group_day")[["lead", "own", "yard"]].mean()
    return {
        "lead_day": m.lead.mean(), "se_day": m.lead.std(ddof=1) / np.sqrt(len(m)), "lead_paper": c.lead.mean(),
        "lead_day_without_best": m.lead.drop(m.lead.idxmax()).mean(), "papers": len(c), "days": len(m),
        "own_day": m.own.mean(), "yard_day": m.yard.mean(),
    }


def cases2(k: Book) -> pd.DataFrame:
    e = k.earliest
    gap = (e.date - k.t["first"].reindex(e.index)).dt.days
    take = set(gap[gap <= 130].index)
    rows = []
    for j in np.flatnonzero(k.isnew):
        if k.names[j] not in take:
            continue
        f = k.first[j]
        for x, y in WINDOWS:
            a, b = int(f + x), int(f + y)
            if b > len(k.cal) - 1 or a > k.last[j]:
                continue
            rows.append(k.case(j, a, b) | {"window": f"{x}-{y}", "first": k.cal[f]})
    return pd.DataFrame(rows)


def month_mean(c: pd.DataFrame) -> dict:
    m = c.groupby(c["first"].dt.to_period("M")).lead.mean()
    mu = m.mean()
    block = BLOCKS.searchsorted(m.index.to_timestamp(), side="right") - 1
    s = (m - mu).groupby(block).sum()
    n = len(s)
    return {"lead": mu, "se": np.sqrt((s**2).sum() * n / (n - 1)) / len(m), "cases": len(c), "months": len(m), "blocks": n}


def figures2(c: pd.DataFrame) -> pd.DataFrame:
    cells = [("all", f"{x}-{y}") for x, y in WINDOWS[:-1]] + [("pfd", "1-62"), ("etd", "1-62")]
    return pd.DataFrame([{"group": g, "window": w} | month_mean(c[(c.window == w) & ((g == "all") | (c.group == g))]) for g, w in cells])


def missing(k: Book, pay: dict, j: int, a: int, b: int) -> float:
    """Value of the payments that the paper's usual interval puts inside (a, b] and that are not in the table.

    An upper bound: a suspended payment counts as missing too.
    """
    if j not in pay:
        return 0.0
    g = pay[j]
    usual = max(g.date.diff().dt.days.median(), 28.0) if len(g) > 2 else 91.3
    da, db = k.cal[a], k.cal[min(b, k.last[j])]
    before = g[g.date <= da]
    if not len(before):
        return 0.0
    seen = pd.concat([before.tail(1), g[(g.date > da) & (g.date <= db)]])
    value = 0.0
    for i in range(1, len(seen)):
        gap = (seen.date.iloc[i] - seen.date.iloc[i - 1]).days
        if gap > 1.5 * usual:
            value += (round(gap / usual) - 1) * seen.paid.iloc[i - 1]
    tail = (db - seen.date.iloc[-1]).days
    if tail > 1.5 * usual:
        value += int(tail / usual - 0.5) * seen.paid.iloc[-1]
    return value


def file_dividends(k: Book, actions: Path) -> pd.DataFrame:
    """Dividends of the source's action table for the door's papers that payments_mended.parquet lacks."""
    a = pq.read_table(actions, columns=["ticker", "date", "value"], filters=[("ticker", "in", sorted(k.names)), ("date", "<=", k.cal[-1].date()), ("action", "==", "dividend")]).to_pandas()
    a["date"] = pd.to_datetime(a.date)
    a = a.merge(k.pay[["ticker", "date"]], on=["ticker", "date"], how="left", indicator=True)
    return a[(a._merge == "left_only") & (a.date >= k.t["first"].reindex(a.ticker).to_numpy())]


def faults(k: Book, c: pd.DataFrame, gone: pd.DataFrame) -> pd.DataFrame:
    """One row of fault counts for each case, on the same cases."""
    pay = {j: g for j, g in k.pay.groupby("j")}
    inferred = k.pay[k.pay.how == "mended"]
    flow = np.zeros_like(k.cum)
    np.add.at(flow, (inferred.s.to_numpy(), inferred.j.to_numpy()), inferred.paid.to_numpy())
    mended = flow.cumsum(axis=0)
    rows = []
    for r in c.itertuples():
        j, a, b = int(r.j), int(r.a), int(r.b)
        y = k.yard(r.group, a)
        ry, ended = k.ret(y, a, b), k.last[y] < b
        miss = np.array([missing(k, pay, i, a, b) for i in y]) / k.close[a, y]
        lack = gone[(gone.ticker == r.ticker) & (gone.date > k.cal[a]) & (gone.date <= k.cal[b])].value.sum()
        rows.append({
            "n_y": len(y), "y_ended": ended.sum(), "ended_lift": (ry[~ended].mean() - ry.mean()),
            "y_miss": (miss > 0).sum(), "y_lift": miss.mean(), "own_lift": missing(k, pay, j, a, b) / k.close[a, j],
            "file_lack": lack / k.close[a, j],
            "mended_net": (mended[b, j] - mended[a, j]) / k.close[a, j] - ((mended[b, y] - mended[a, y]) / k.close[a, y]).mean(),
            "own_ended": k.last[j] < b, "stale_a": k.vol[a, j] == 0, "stale_b": not (k.has[b, j] and k.vol[b, j] > 0),
        })
    return pd.concat([c.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def trim(c: pd.DataFrame) -> pd.DataFrame:
    order = c.lead.sort_values(kind="stable").index
    return c.drop(index=list(order[:3]) + list(order[-3:]))


def report_faults(k: Book, c1: pd.DataFrame, c2: pd.DataFrame, actions: Path) -> None:
    gone = file_dividends(k, actions)
    short = (k.last - k.first + 1) < 126
    print("file dividends not in the table:", len(gone), "on", gone.ticker.nunique(), "papers, all under 126 sessions:", bool(short[pd.Index(k.names).get_indexer(gone.ticker.unique())].all()))
    have = set(k.pay.ticker)
    first_gone = gone.groupby("ticker").date.min()
    back = (first_gone - k.t["first"].reindex(first_gone.index)).dt.days <= 130
    print("new papers with a file dividend by day 130 but none in the table:", sum(n not in have and k.t.new[n] for n in back[back].index))
    print("new papers", int(k.isnew.sum()), "with no payment in the table", sum(n not in have for n in k.names[k.isnew]))

    columns = ["ended_lift", "y_lift", "own_lift", "file_lack", "mended_net"]
    x = faults(k, c1, gone)
    day = 100 * x.groupby("group_day")[columns].mean().mean()
    t, fixed = figures1(trim(x)), figures1(x.assign(lead=x.lead + x.file_lack))
    print("\nRESULT 1 faults (percent points, days alike)\n ", day.round(3).to_dict())
    print(f"  older paper-cases {x.n_y.sum()}: ended inside {x.y_ended.sum()}, payment missing {x.y_miss.sum()}; stale at a {x.stale_a.sum()}, at b {x.stale_b.sum()}; new papers ended inside {x.own_ended.sum()}; cases lacking a file dividend {(x.file_lack > 0).sum()}")
    print(f"  without 3 largest and 3 smallest: days alike {100 * t['lead_day']:.3f}, papers alike {100 * t['lead_paper']:.3f}")
    print(f"  with the lacking file dividends: days alike {100 * fixed['lead_day']:.3f} (error {100 * fixed['se_day']:.3f}), without best {100 * fixed['lead_day_without_best']:.3f}, papers alike {100 * fixed['lead_paper']:.3f}")

    x = faults(k, c2, gone)
    print("\nRESULT 2 faults (percent points, months alike)")
    for g, w in [("all", f"{a}-{b}") for a, b in WINDOWS[:-1]] + [("pfd", "1-62"), ("etd", "1-62")]:
        y = x[(x.window == w) & ((g == "all") | (x.group == g))]
        m = 100 * y.groupby(y["first"].dt.to_period("M"))[columns].mean().mean()
        print(f"  {g} {w}: lead {100 * month_mean(y)['lead']:.3f}, trimmed {100 * month_mean(trim(y))['lead']:.3f} | older ended {y.y_ended.sum()}/{y.n_y.sum()} lifts {m.ended_lift:.3f} | older missing {y.y_miss.sum()} lifts {m.y_lift:.3f} | new missing {(y.own_lift > 0).sum()} takes {m.own_lift:.3f} | mended net {m.mended_net:.3f} | new ended {y.own_ended.sum()}, stale a {y.stale_a.sum()} b {y.stale_b.sum()}")


def cases3(k: Book) -> pd.DataFrame:
    """Result 3: session 20 to 125, against all older papers (wide) and those at 24.50 to 25.50 (near).

    An ended paper's money goes on, from its last day, with the equal mean of the near papers priced to session b
    (`near_on`); the two stretches are compounded.
    """
    e = k.earliest
    gap = (e.date - k.t["first"].reindex(e.index)).dt.days
    take = set(gap[gap <= 130].index)
    rows = []
    for j in np.flatnonzero(k.isnew):
        a, b = int(k.first[j] + 20), int(k.first[j] + 125)
        if k.names[j] not in take or b > len(k.cal) - 1 or a > k.last[j]:
            continue
        y = k.yard(k.group[j], a)
        near = y[(k.unadj[a, y] >= 24.5) & (k.unadj[a, y] <= 25.5)]
        if len(near) < 10:
            continue
        r, on = k.ret(near, a, b), k.ret(near, a, b)
        stay = near[k.last[near] >= b]
        ended = np.flatnonzero(k.last[near] < b)
        for i in ended:
            end = int(k.last[near[i]])
            on[i] = (1 + k.ret(near[i], a, end)) * (1 + k.ret(stay, end, b).mean()) - 1
        own = k.ret(j, a, b)
        rows.append({"ticker": k.names[j], "first": k.cal[k.first[j]], "own": own, "lead_wide": own - k.ret(y, a, b).mean(),
                     "lead_near": own - r.mean(), "lead_near_on": own - on.mean(), "n_wide": len(y), "n_near": len(near), "n_ended": len(ended)})
    return pd.DataFrame(rows)


def report3(c: pd.DataFrame) -> None:
    print("RESULT 3 (percent)")
    for name in ("wide", "near", "near_on"):
        x = c.assign(lead=c["lead_" + name])
        m = month_mean(x)
        print(f"  {name:8s} months alike {100 * m['lead']:.3f} (error {100 * m['se']:.3f}), papers alike {100 * x.lead.mean():.3f}; cases {m['cases']}, months {m['months']}, blocks {m['blocks']}")
    print(f"  near paper-cases ending inside the window: {100 * c.n_ended.sum() / c.n_near.sum():.2f} percent ({c.n_ended.sum()} of {c.n_near.sum()})")
    q = c.n_near.quantile([0, 0.5, 1]).astype(int).tolist()
    print("  near papers per case, least, middle, most:", q)


def main() -> None:
    scratch = Path(sys.argv[1])
    out = scratch / "checker"
    out.mkdir(exist_ok=True)
    k = Book(scratch)
    if sys.argv[2:] == ["result3"]:
        c3 = cases3(k)
        c3.to_parquet(out / "cases3.parquet")
        report3(c3)
        return
    c1, c2 = cases1(k), cases2(k)
    c1.to_parquet(out / "cases1.parquet")
    c2.to_parquet(out / "cases2.parquet")
    f1 = figures1(c1)
    print("RESULT 1 (percent)")
    for key, v in f1.items():
        print(f"  {key:24s} {v:.0f}" if key in ("papers", "days") else f"  {key:24s} {100 * v:.3f}")
    print("  yardstick papers per case: min", c1.n_yard.min(), "median", int(c1.n_yard.median()), "max", c1.n_yard.max())
    f2 = figures2(c2)
    f2[["lead", "se"]] = (100 * f2[["lead", "se"]]).round(3)
    print("\nRESULT 2 (percent)\n" + f2.to_string(index=False))
    print("cases without yardstick:", int((c1.n_yard == 0).sum() + (c2.n_yard == 0).sum()), "; smallest yardstick in result 2:", c2.n_yard.min())
    if sys.argv[2:] == ["faults"]:
        store = Path(os.environ["QUANTDESK_STORE"])
        report_faults(k, c1, c2, store / "ext" / "sharadar" / "clean" / "actions.parquet")


if __name__ == "__main__":
    main()
