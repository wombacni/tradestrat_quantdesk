# ruff: noqa: E501
"""models-r06, gate 1: what published US stock signals are worth together, each counted from the year after its paper.

The rule is in docs/research/center/departments/models/rounds/models-r06.md (dac8dc09), its numbers in
config/research/ml_signal_crowd.yaml. Nothing after the last day named there is read.

    python scripts/research_center.py run -- python scripts/research/center/models/r06_gate1.py --log
"""
from __future__ import annotations

import argparse
import csv
import json
import os
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.optimize import brentq

ROOT = Path(__file__).resolve().parents[4]
CONFIG = ROOT / "config/research/ml_signal_crowd.yaml"
NOTE = ROOT / "docs/research/center/departments/models/notes/r06_gate1.json"
TRIALS = Path(__file__).with_name("trials.csv")
YEAR = np.sqrt(12)
TIMINGS = ("published", "delayed")


@dataclass
class World:
    """Months in the rows (PeriodIndex without a hole), signals in the columns."""
    ls: pd.DataFrame            # long less short, as published
    nl: pd.DataFrame            # names on the long side
    ns: pd.DataFrame
    first: pd.DataFrame         # long less short on the first trading day of the month, large names lead
    first_strict: pd.DataFrame  # the same, weights as published, all sizes
    names: pd.Series            # names of the size sort, by month
    rf: pd.Series
    year: pd.Series             # of the paper
    kind: pd.Series
    period: pd.Series           # months between two renewals of the signal
    turn: pd.Series             # share of a side renewed a month
    long: pd.DataFrame | None = None
    long_first: pd.DataFrame | None = None
    market: pd.Series | None = None
    market_first: pd.Series | None = None
    everybody: pd.Series | None = None   # all names of the size sort, equal weights


@dataclass
class Book:
    years: pd.DataFrame         # one row a year: signals, K, n, M, ...
    share: dict                 # year -> share by signal
    size: dict                  # year -> size by signal
    months: pd.DataFrame        # published, delayed, strict, trading (at the rule's spread), dollars, k
    parts: pd.DataFrame         # share x size x return of each signal, published timing


# ---------------------------------------------------------------- reading

def read(path, columns, end, filters=()):
    """A table up to `end`; the limit is part of the read itself."""
    end = pd.Timestamp(end)
    t = pd.read_parquet(path, columns=columns, filters=[*filters, ("date", "<=", end)])
    if "date" not in t:
        t = t.reset_index()
    if not len(t) or t.date.max() > end:
        raise AssertionError(f"{path}: empty or past {end.date()}")
    return t


def turnover(t, doc, c):
    """Share of one side renewed a month for every signal of `doc`; `t` is long: signalname, port, date, turn in per cent."""
    p = doc.period
    fast = doc.kind.isin(c["fast_kinds"])
    group = pd.Series(np.select([(p == 1) & fast, p == 1, p.isin([3, 6])], ["monthly, fast", "monthly, other", "3 or 6"], "yearly or rarer"), doc.index)
    own = (t[t.port.isin(c["ports"])].groupby(["signalname", "port"]).turn.mean().groupby("signalname").mean() / 100)
    out = own.reindex(doc.index)
    middle = out.groupby(group).median()
    middle_all = out.median()
    lo, hi = c["middle_allowed"]
    if not lo <= middle_all <= hi:
        raise AssertionError(f"middle signal renews {middle_all:.3f} of a side; the rule stops here")
    n_own = int(out.notna().sum())
    for s in c["takes_new_every_month"]:
        if s in out:
            out[s] = own[c["new_every_month"]]
    out = out.fillna(group.map(middle))
    return out, {"found by name": n_own, "middle signal": middle_all, "middle by class": middle.to_dict(), "new every month": own[c["new_every_month"]]}


def load(cfg):
    store = Path(os.environ["QUANTDESK_STORE"])
    path = {k: store / v for k, v in cfg["data"].items()}
    end, start = cfg["end"], ("date", ">=", pd.Timestamp(cfg["read_from"]))
    d = pd.read_parquet(path["doc"])
    d = d[d["Cat.Signal"] == "Predictor"].set_index("Acronym")
    doc = pd.DataFrame({"year": d.Year, "kind": d["Cat.Data"], "period": d["Portfolio Period"].fillna(1)})

    p = read(path["ports"], ["signalname", "port", "date", "ret", "Nlong", "Nshort"], end, [start])
    p["m"] = p.date.dt.to_period("M")
    months = pd.period_range(p.m.min(), pd.Period(end, "M"), freq="M", name="m")
    wide = lambda t, v: t.pivot(index="m", columns="signalname", values=v).reindex(index=months, columns=doc.index)  # noqa: E731
    ls = p[p.port == "LS"]
    legs = p[p.port != "LS"]
    top = legs.groupby("signalname").port.max()
    low = legs.groupby("signalname").port.min()
    long = wide(legs[legs.port == legs.signalname.map(top)], "ret")
    short = wide(legs[legs.port == legs.signalname.map(low)], "ret")
    gap = (long - short - wide(ls, "ret")).abs()
    size = legs[legs.signalname == cfg["costs"]["k"]["size_sort"]]
    everybody = (size.ret * size.Nlong).groupby(size.m).sum() / size.Nlong.groupby(size.m).sum()

    y0 = ("date", ">=", pd.Timestamp(f"{cfg['years']['first']}-01-01"))
    days = read(path["daily"], ["date"], end, [("port", "==", "LS"), y0]).date.drop_duplicates()
    firsts = days.groupby(days.dt.to_period("M")).min()
    on = ("date", "in", list(firsts))
    cols = ["signalname", "port", "date", "ret"]
    dv = read(path["daily"], cols, end, [on]).assign(m=lambda x: x.date.dt.to_period("M"))
    ds = read(path["daily_strict"], cols, end, [on, ("port", "==", "LS")]).assign(m=lambda x: x.date.dt.to_period("M"))
    dl = dv[(dv.port != "LS") & (dv.port == dv.signalname.map(top))]

    fm = read(path["market"], ["date", "series", "value"], end, [start]).assign(m=lambda x: x.date.dt.to_period("M")).pivot(index="m", columns="series", values="value").reindex(months)
    fd = read(path["market_daily"], ["date", "series", "value"], end, [on]).assign(m=lambda x: x.date.dt.to_period("M")).pivot(index="m", columns="series", values="value").reindex(months)
    ct = cfg["turnover"]
    t = read(path["turnover"], ["signalname", "port", "date", "turn"], ct["to"], [("date", ">=", pd.Timestamp(ct["from"]))])
    turn, said = turnover(t, doc, ct)
    said |= {"largest gap between long less short and its two sides": float(gap.max().max()), "months of returns read": f"{months[0]} to {months[-1]}", "first days": len(firsts), "last first day": str(firsts.max().date())}
    w = World(ls=wide(ls, "ret"), nl=wide(ls, "Nlong"), ns=wide(ls, "Nshort"), first=wide(dv[dv.port == "LS"], "ret"), first_strict=wide(ds, "ret"),
              names=size.groupby("m").Nlong.sum().reindex(months), rf=fm["RF"], year=doc.year, kind=doc.kind, period=doc.period, turn=turn, long=long, long_first=wide(dl, "ret"),
              market=fm["Mkt-RF"] + fm["RF"], market_first=fd["Mkt-RF"] + fd["RF"], everybody=everybody.reindex(months))
    return w, said


# ---------------------------------------------------------------- the rule

def clean(w, floor):
    """A month with fewer names on a side than the floor is missing everywhere."""
    return w.ls.where((w.nl >= floor) & (w.ns >= floor))


def counting(r, w, cfg, year, pool):
    """Signals that count in `year`, their sizes, and the months they were judged on; all from data to December of the year before."""
    c = cfg["counts"]
    last = pd.Period(f"{year - 1}-12", "M")
    past = r.loc[last - c["window"] + 1:last]
    ids = [s for s in pool if w.year[s] <= year - 1 and past[s].count() >= c["least"]]
    past = past[ids]
    return past, (cfg["size"]["target"] / (past.std() * YEAR)).clip(upper=cfg["size"]["cap"])


def mean_variance_shares(sized, c):
    """Form B: links and ratios pulled in, inverse, no negative share, sum one."""
    sd = sized.std()
    ratio = sized.mean() / sd
    link = sized.corr(min_periods=c["pair_least"]).fillna(0).to_numpy(copy=True)
    link *= 1 - c["link_shrink"]
    np.fill_diagonal(link, 1.0)
    if np.linalg.eigvalsh(link).min() <= 0:
        raise AssertionError("links cannot be inverted")
    aim = (1 - c["ratio_shrink"]) * ratio + c["ratio_shrink"] * ratio.mean()
    raw = pd.Series(np.linalg.solve(link, aim), sized.columns) / sd
    raw = raw.clip(lower=0)
    return raw / raw.sum()


def left_after_cancelling(past, share, size, names, on_sides, factor):
    """K: the share of the dollars short that is left once the signals' positions cancel."""
    swing = (past.fillna(0) * share * size).sum(axis=1).std()
    parts = (share * size * past.std()).sum()
    there = on_sides.dropna()
    if not share[there.index].sum() > 0:
        return 1.0, np.nan, swing * YEAR, parts * YEAR      # no names known: nothing cancels
    n = ((np.sqrt(there) * share[there.index]).sum() / share[there.index].sum()) ** 2
    return min(1.0, factor * np.sqrt(names / n) * swing / parts), n, swing * YEAR, parts * YEAR


def half_spread(year, c):
    return c["half_spread"][max(y for y in c["half_spread"] if y <= year)]


def make_book(w, cfg, *, form="A", floor=None, pool=None):
    c, k = cfg["costs"], cfg["costs"]["k"]
    if pool is None:
        out = set(cfg["counts"]["with_funds"])
        pool = [s for s in w.ls if s not in out]
    if form == "C":
        pool = [s for s in pool if w.kind[s] in cfg["home_made"]]
    r = clean(w, cfg["counts"]["floor"] if floor is None else floor)
    monthly = w.period == 1
    first = w.first.fillna(0).where(monthly, 0.0, axis=1)
    strict = w.first_strict.fillna(0).where(monthly, 0.0, axis=1)
    years, shares, sizes, months, parts = [], {}, {}, [], []
    for y in range(cfg["years"]["first"], cfg["years"]["last"] + 1):
        past, size = counting(r, w, cfg, y, pool)
        ids = past.columns
        if not len(ids):
            raise AssertionError(f"no signal counts in {y}")
        dec = past.index[-1]
        if form == "B":
            long_past = r.loc[dec - cfg["mean_variance"]["window"] + 1:dec, ids]
            share = mean_variance_shares(long_past * size, cfg["mean_variance"])
        else:
            share = pd.Series(1 / len(ids), ids)
        sides = (w.nl.loc[dec, ids] + w.ns.loc[dec, ids]).where(r.loc[dec, ids].notna())
        kk, n, swing, part = left_after_cancelling(past, share, size, w.names[dec], sides, k["factor"])
        now = r.loc[f"{y}-01":f"{y}-12", ids]
        put = share * size
        live = now.notna() * put
        f, s = first.loc[now.index, ids], strict.loc[now.index, ids]
        months.append(pd.DataFrame({
            "published": (now * put).sum(axis=1),
            "delayed": ((now - f) * put).sum(axis=1),
            "strict": ((now - s) * put).sum(axis=1),
            "trading": 4 * half_spread(y, c) * c["trades_left"] * (live * (w.turn[ids] + c["restore"])).sum(axis=1),
            "dollars": live.sum(axis=1), "live": now.notna().sum(axis=1), "k": kk, "rf": w.rf[now.index]}))
        parts.append(now * put)
        link = past.corr(min_periods=cfg["mean_variance"]["pair_least"]).to_numpy()[np.triu_indices(len(ids), 1)]
        years.append({"year": y, "signals": len(ids), "live": now.notna().sum(axis=1).mean(), "with a share": int((share > 1e-9).sum()), "K": kk, "M": w.names[dec], "n": n, "swing of the book before": swing,
                      "swing of a part before": part, "mean link before": np.nanmean(link) if len(link) else np.nan, "sum of sizes": put.sum(), "largest share": (live.div(live.sum(axis=1), axis=0)).max().max()})
        shares[y], sizes[y] = share, size
    return Book(pd.DataFrame(years).set_index("year"), shares, sizes, pd.concat(months), pd.concat(parts))


def left_of(m, left, cfg):
    """`left` as K, as the larger of K and 0.55, as 0.25, or any number."""
    c = cfg["costs"]
    if left == "K":
        return m.k
    if left == "high":
        return m.k.clip(lower=c["left_high"])
    return pd.Series(c["left_low"] if left == "low" else float(left), m.index)


def after_costs(m, timing, left, cfg, spread_times=1.0, fee=None):
    fee = cfg["costs"]["fee"] if fee is None else fee
    return m[timing] - spread_times * m.trading - left_of(m, left, cfg) * (fee / 12 + m.rf) * m.dollars


def ratio(x):
    return float(x.mean() / x.std() * YEAR)


def cut(x, span):
    return x.loc[f"{span[0]}-01":f"{span[1]}-12"]


def drawdown(x):
    v = np.concatenate([[1.0], (1 + x).cumprod()])
    return float((v / np.maximum.accumulate(v) - 1).min())


def stats(x):
    s = ratio(x)
    e = np.sqrt((12 + s ** 2 / 2) / len(x))
    return {"mean": float(x.mean() * 12), "swing": float(x.std() * YEAR), "ratio": s, "interval": [s - 1.96 * e, s + 1.96 * e], "largest loss": drawdown(x)}


def lower(m, cfg, span, left=None, drop=(), best=0, **kw):
    """The lower ratio of the two timings; left None means before costs."""
    out = []
    for t in TIMINGS:
        x = cut(m[t] if left is None else after_costs(m, t, left, cfg, **kw), span)
        x = x[~x.index.isin([pd.Period(d, "M") for d in drop])]
        if best:
            x = x.drop(x.nlargest(best).index)
        out.append(ratio(x))
    return min(out)


def answer(before, late, high, low, g):
    if before < g["before"] or late < g["before_late"] or low < g["after"]:
        return "closed"
    return "open" if high >= g["after"] else "hangs on the cancelling"


def gate(m, cfg):
    y, g = cfg["years"], cfg["gate"]
    full, late = (y["first"], y["last"]), (g["late_from"], y["last"])
    f = {"before": lower(m, cfg, full), "before, late": lower(m, cfg, late), **{f"after, {k}": lower(m, cfg, full, k) for k in ("K", "high", "low")}}
    f["answer"] = answer(f["before"], f["before, late"], f["after, high"], f["after, low"], g)
    s = m.assign(delayed=m.strict, published=m.strict)
    h = {"before": lower(s, cfg, full), "before, late": lower(s, cfg, late), **{f"after, {k}": lower(s, cfg, full, k) for k in ("K", "high", "low")}}
    both = {k: min(h[k], f[k]) for k in h}
    f["answer with the strict delay as well"] = answer(both["before"], both["before, late"], both["after, high"], both["after, low"], g)
    f["hangs on the delay"] = f["answer"] != "closed" and f["answer with the strict delay as well"] != f["answer"]
    f["strict"] = h
    f["head's three conditions, K alone"] = [bool(f["before"] >= g["before"]), bool(f["before, late"] >= g["before_late"]), bool(f["after, K"] >= g["after"])]
    return f


def break_even(m, cfg, aim):
    """The share of the dollars short left at which the ratio after costs is `aim`, lower timing; None if not even zero is enough."""
    span = (cfg["years"]["first"], cfg["years"]["last"])
    f = lambda left: lower(m, cfg, span, left) - aim  # noqa: E731
    if f(0.0) < 0:
        return None
    return None if f(3.0) > 0 else float(brentq(f, 0, 3))


def report(book, cfg):
    m, b = book.months, cfg["beside"]
    full = (cfg["years"]["first"], cfg["years"]["last"])
    lefts = {"K": "K", "larger of K and 0.55": "high", "0.25": "low"}
    out = {"spans": {}, "after costs": {}, "a dollar on each side": {}}
    for a, z in b["spans"]:
        span = (a, z)
        out["spans"][f"{a}-{z}"] = {**{t: ratio(cut(m[t], span)) for t in (*TIMINGS, "strict")}, **{f"after, {k}": lower(m, cfg, span, v) for k, v in lefts.items()}}
    out["before costs"] = {t: stats(cut(m[t], full)) for t in (*TIMINGS, "strict")}
    for k, v in lefts.items():
        worse = min(TIMINGS, key=lambda t: ratio(after_costs(m, t, v, cfg)))
        x = after_costs(m, worse, v, cfg)
        out["after costs"][k] = {"timing": worse, **stats(x), "published": ratio(after_costs(m, "published", v, cfg)), "delayed": ratio(after_costs(m, "delayed", v, cfg)), "strict": ratio(after_costs(m, "strict", v, cfg))}
        dollar = x / (left_of(m, v, cfg) * m.dollars)
        s = stats(dollar)
        out["a dollar on each side"][k] = {"money a year over T-bills": s["mean"], "swing": s["swing"], "largest loss": s["largest loss"], "fully paid, money a year": s["mean"] / 2, "fully paid, swing": s["swing"] / 2, "fully paid, largest loss": drawdown(dollar / 2)}
    out["costs a year"] = {"trading": float(m.trading.mean() * 12), "short side at K": float((m.k * (cfg["costs"]["fee"] / 12 + m.rf) * m.dollars).mean() * 12), "of it lost interest": float((m.k * m.rf * m.dollars).mean() * 12)}
    out["without"] = {k: {"before": lower(m, cfg, full, drop=v), "after, K": lower(m, cfg, full, "K", drop=v)} for k, v in b["without"].items()}
    out["without the best three months"] = {f"{a}-{z}": {"before": lower(m, cfg, (a, z), best=b["best_months"]), "after, K": lower(m, cfg, (a, z), "K", best=b["best_months"])} for a, z in b["spans"]}
    out["spread times"] = {str(x): {k: lower(m, cfg, full, v, spread_times=x) for k, v in lefts.items()} for x in b["spread_times"]}
    out["fee 2%"] = {k: lower(m, cfg, full, v, fee=b["fee"]) for k, v in lefts.items()}
    out["share left at which 0.7 is met"] = break_even(m, cfg, cfg["gate"]["after"])
    out["share left at which nothing is earned"] = break_even(m, cfg, 0.0)
    out["largest share of one signal in a month"] = float(book.years["largest share"].max())
    big = book.parts.stack().dropna()
    top = big.abs().idxmax()
    out["largest move by one signal in a month"] = {"month": str(top[0]), "signal": top[1], "points": float(big[top])}
    y = m.index.year
    grow = lambda x: {int(k): float(v) for k, v in ((1 + x).groupby(y).prod() - 1).items()}  # noqa: E731
    out["by year"] = {"published": grow(m.published), "delayed": grow(m.delayed), "after costs, K, delayed": grow(after_costs(m, "delayed", "K", cfg))}
    out["table by year"] = {k: {int(i): float(x) for i, x in v.items()} for k, v in book.years.items()}
    return out


def singles(w, book, cfg):
    """The average signal alone, over the months in which it is live in the book."""
    b, monthly = cfg["beside"], w.period == 1
    out = {}
    for t, f in (("published", None), ("delayed", w.first)):
        r = book.parts.notna() * 1.0
        r = w.ls.loc[r.index, r.columns].where(r > 0)
        if f is not None:
            r = r - f.loc[r.index, r.columns].fillna(0).where(monthly[r.columns], 0.0, axis=1)
        for name, x in (("", r), (", late", r.loc[str(cfg["gate"]["late_from"]):])):
            x = x.loc[:, x.count() >= b["single_least"]]
            s = x.mean() / x.std() * YEAR
            out[t + name] = {"signals": len(s), "mean ratio": float(s.mean()), "middle ratio": float(s.median()), "above zero": float((s > 0).mean()), "mean a year": float(x.mean().mean() * 12), "swing": float(x.std().mean() * YEAR)}
    c = r.corr(min_periods=b["single_least"]).to_numpy()
    out["mean link between live signals"] = float(np.nanmean(c[np.triu_indices(len(c), 1)]))
    return out


def long_line(w, book, cfg):
    """Second line: the long sides of the same live signals at equal shares, less a yardstick; an idle signal's share holds the yardstick."""
    live = book.parts.notna()
    ids, idx = live.columns, live.index
    n = pd.Series(idx.year, idx).map(book.years.signals)
    put = live.div(n, axis=0)
    long = w.long.loc[idx, ids]
    held = put.where(long.notna(), 0.0)
    off = (w.long_first.loc[idx, ids].sub(w.market_first[idx], axis=0)).fillna(0).where(w.period[ids] == 1, 0.0, axis=1)
    over = {k: (long.sub(y[idx], axis=0) * held).sum(axis=1) for k, y in (("market", w.market), ("all names", w.everybody))}
    half = pd.Series([half_spread(y, cfg["costs"]) for y in idx.year], idx)
    cost = 2 * half * (held * (w.turn[ids] + cfg["costs"]["restore"])).sum(axis=1)
    m = pd.DataFrame({"published": over["market"], "delayed": over["market"] - (off * held).sum(axis=1), "over all names": over["all names"], "cost": cost})
    ex = (w.market - w.rf)[idx]
    total = m.published + ex
    beta = float(np.cov(total, ex)[0, 1] / ex.var())
    spans = [tuple(s) for s in cfg["beside"]["spans"]]
    out = {"beta": beta, "cost a year": float(cost.mean() * 12), "after beta, a year": float((total - beta * ex).mean() * 12), "largest loss of the book itself, with T-bills": drawdown(total + w.rf[idx])}
    for k in ("published", "delayed", "over all names"):
        out[k] = {"before": stats(m[k]), "after": stats(m[k] - cost), "ratio by span, after": {f"{a}-{z}": ratio(cut(m[k] - cost, (a, z))) for a, z in spans}}
    after = {t: ratio(m[t] - cost) for t in TIMINGS}
    out["lower timing, after"] = min(after.values())
    out["by year, published less the market, before"] = {int(k): float(v) for k, v in m.published.groupby(idx.year).sum().items()}
    return m, out


def run(w, cfg):
    full, late = (cfg["years"]["first"], cfg["years"]["last"]), (cfg["gate"]["late_from"], cfg["years"]["last"])
    books = {f: make_book(w, cfg, form=f) for f in "ABC"}
    line, line_out = long_line(w, books["A"], cfg)
    side = {"with the 26": make_book(w, cfg, pool=list(w.ls)), "floor of 50 names": make_book(w, cfg, floor=cfg["beside"]["floor"])}
    free = [s for s in w.ls if s not in set(cfg["counts"]["with_funds"])]
    for k in w.kind.value_counts().index:
        try:
            side[f"only {k}"] = make_book(w, cfg, pool=[s for s in free if w.kind[s] == k])
        except AssertionError:
            side[f"only {k}"] = None    # no signal of this kind counts in some year
    short = lambda b: {"before": lower(b.months, cfg, full), "before, late": lower(b.months, cfg, late), **{f"after, {k}": lower(b.months, cfg, full, k) for k in ("K", "high", "low")}, "mean number": float(b.years.signals.mean())}  # noqa: E731
    out = {"gate on A": gate(books["A"].months, cfg), **{f: report(b, cfg) for f, b in books.items()}, "beside A": {k: short(b) if b else "no book in some year" for k, b in side.items()},
           "single signals": singles(w, books["A"], cfg), "long line": line_out}
    return books, line, out


# ---------------------------------------------------------------- writing

def rounded(x, digits=4):
    if isinstance(x, dict):
        return {str(k): rounded(v, digits) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v, digits) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else round(float(x), digits)
    return int(x) if isinstance(x, np.integer) else x


def log(out, cfg):
    stamp = datetime.now(UTC).strftime("%Y-%m-%d %H:%M:%S")
    span = f"{cfg['years']['first']}-01 to {cfg['years']['last']}-12"
    rows = []
    for f, what in (("A", "equal shares"), ("B", "shrunk mean and variance"), ("C", "equal shares, accounts, price and trading signals only")):
        s = out[f]
        k = s["table by year"]["K"].values()
        rows.append([f"form {f}: {what}; costs with K", s["after costs"]["K"]["ratio"],
                     f"after costs with K ({min(k):.2f} to {max(k):.2f}), {s['after costs']['K']['timing']} timing (the lower); before costs {s['before costs']['published']['ratio']:.3f} published, {s['before costs']['delayed']['ratio']:.3f} delayed; statistics in notes/r06_gate1.json"])
    s = out["long line"]
    rows.append(["long line: long sides of A at equal shares less the market, nothing cancelled", s["lower timing, after"], f"after costs, no K; beta {s['beta']:.2f}; before costs {s['published']['before']['ratio']:.3f} published, {s['delayed']['before']['ratio']:.3f} delayed"])
    with TRIALS.open("a", newline="") as h:
        for params, x, note in rows:
            csv.writer(h, lineterminator="\n").writerow([stamp, "models-r06", "quant", "ml_signal_crowd", params, "ext/osap ports_liqscreen_me_gt_nyse20pct, daily_predictorvw; ext/osap_costs; ext/french", span, "dev", f"{x:.3f}", note])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--log", action="store_true", help="append the four rows to trials.csv")
    a = ap.parse_args()
    cfg = yaml.safe_load(CONFIG.read_text())
    w, said = load(cfg)
    books, line, out = run(w, cfg)
    out = rounded({"data": said, **out})
    NOTE.write_text(json.dumps(out, indent=1) + "\n")
    folder = Path(os.environ["QUANTDESK_STORE"]) / cfg["out"]
    folder.mkdir(parents=True, exist_ok=True)
    for f, b in books.items():
        m = b.months
        b.months.assign(**{f"net_{t}_{k}": after_costs(m, t, k, cfg) for t in TIMINGS for k in ("K", "high", "low")}).to_parquet(folder / f"form_{f}.parquet")
    line.to_parquet(folder / "long_line.parquet")
    if a.log:
        log(out, cfg)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
