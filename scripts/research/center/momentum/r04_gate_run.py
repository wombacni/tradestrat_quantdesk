# ruff: noqa: E501
"""momentum-r04, the one run of the gate `mo_semis_close`: do SOXL and SOXS push their member shares into the close?

Plan: docs/research/center/departments/momentum/rounds/momentum-r04.md; settings: config/research/mo_semis_close.yaml.

    python r04_gate_run.py --blind SEED --out FOLDER [--seeds N]     one random sign a day on all returns after 15:41
    python r04_gate_run.py --real --release FILE                     once; FILE must hold the sha256 of program and settings
    python r04_gate_run.py --hashes                                  the two sums

Steps: case_table() reads and joins, flip() (blind only) changes the signs, figures() computes. Statistics only: no price,
no list of days, no share with its return. Nothing after 31 December 2021 is read.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import glob
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT))
PROGRAM, SETTINGS = Path(__file__).resolve(), ROOT / "config/research/mo_semis_close.yaml"
NOTES = ROOT / "docs/research/center/departments/momentum/notes"
TRIALS = ROOT / "scripts/research/center/momentum/trials.csv"
RESULT = "momentum-r04_gate_result"
LAST_DAY = pd.Timestamp("2021-12-31")
COLUMNS = ["timestamp", "round", "member", "idea", "params", "dataset", "period", "purpose", "result", "note"]

# In the plan's words or in the text of the settings file, but not as a number there. `phrase` must stand in that file.
PLAN = {
    "cut": (0.99, "99th percentile"),
    "calm_days": (20, "in the 20 days before"),
    "best_days": (5, None),  # "without the five best days"
    "software_sic": (["7370", "7371", "7372", "7373", "7374"], None),  # "software shares", as in r04_gate_count.py
    "early": (("2016-01-04", "2019-08-31"), None),  # "from 2016 to August 2019"
    "least_lines": (16, None),  # a report with fewer share lines is no list of members, as in r04_gate_count.py
    # 2016 to 2019 only: a pool share whose last bar of the day BEFORE is further than this from its official close is another
    # share under the same label (two classes swapped in 2016); the plan is silent on it. The table of 2020 to 2021 has no such case.
    "same_share": (0.05, None),
    # the table the plan was approved on; another one stops the real run before any figure
    "counts": ({"days": 148, "days 2020": 82, "days 2021": 66, "days in the spring of 2020": 37, "members ever": 39, "members with bars": 33, "cases": 4101, "days with software": 71}, None),
}


def plan(k):
    return PLAN[k][0]


def settings(path=SETTINGS) -> dict:
    text = Path(path).read_text()
    for _, phrase in PLAN.values():
        if phrase and phrase not in text:
            raise SystemExit(f"plan and settings differ: '{phrase}' is not in {path}")
    c = yaml.safe_load(text)
    if pd.Timestamp(c["years"]["end"]) > LAST_DAY:
        raise SystemExit("2022 and later stay closed")
    return c


def minute(hhmm: str) -> int:
    return int(hhmm[:2]) * 60 + int(hhmm[3:])


# ------------------------------------------------------------------ the store
class Store:
    """Everything read from disk. A test puts a made-up object with the same methods in its place."""

    def __init__(self):
        self.ext = Path(os.environ["QUANTDESK_STORE"]) / "ext"
        t = pd.read_parquet(self.ext / "sharadar/clean/tickers.parquet", columns=["table", "ticker", "cusips", "siccode"])
        t = t[t.table.eq("stocks")]
        self.cusip = {c: x for x, cs in zip(t.ticker, t.cusips, strict=True) for c in str(cs).split()}
        self.sic = dict(zip(t.ticker, t.siccode.astype(str).str[:4], strict=True))

    def _nport(self, kind, columns, filters=None):
        # folders are quarters of filing; those of 2022 and later are never opened
        files = [f for f in glob.glob(str(self.ext / f"sec_nport_holdings/raw/data/{kind}/**/*.parquet"), recursive=True) if f.split("kind=")[1][:4] <= str(LAST_DAY.year)]
        return pd.concat([pd.read_parquet(f, columns=columns, filters=filters, partitioning=None) for f in sorted(files)], ignore_index=True)

    def days(self, a, b):
        from quantdesk import minute_store as ms
        cal = ms.sessions(a, b, source="alpaca")
        return pd.DatetimeIndex(cal.index[~cal.early_close.astype(bool)]).normalize()

    def labels(self):
        from quantdesk import minute_store as ms
        return set(ms.tickers(source="alpaca"))

    def bars(self, s, a, b):
        from quantdesk import minute_store as ms
        assert pd.Timestamp(b) <= LAST_DAY
        return ms.read_bars(s, a, b, session="regular", adjusted=False, source="alpaca")

    def daily(self, tickers, table, a, b):
        assert pd.Timestamp(b) <= LAST_DAY
        d = pd.read_parquet(self.ext / f"sharadar/clean/{table}.parquet", columns=["ticker", "date", "close", "closeadj", "closeunadj", "volume"],
                            filters=[("ticker", "in", sorted(tickers)), ("date", ">=", pd.Timestamp(a).date()), ("date", "<=", pd.Timestamp(b).date())])
        return d.assign(date=pd.to_datetime(d.date))

    def reports(self, fund):
        side = {"SOXL": "Bull", "SOXS": "Bear"}[fund]
        f = self._nport("filings", ["accession_number", "series_id", "series_name", "report_date", "filed_date", "net_assets"])
        f = f[f.series_name.str.contains(f"Direxion Daily Semiconductor {side} 3X", na=False)].copy()
        f["report_date"], f["filed_date"] = pd.to_datetime(f.report_date), pd.to_datetime(f.filed_date)
        f = f[f.filed_date <= LAST_DAY]
        return f.sort_values("filed_date").drop_duplicates("report_date", keep="first").reset_index(drop=True)

    def lines(self, accession):
        h = self._nport("holdings", ["cusip", "value_usd", "asset_category"], [("accession_number", "==", accession)])
        h = h[h.asset_category.fillna("").str.upper().str.startswith("EC") & (h.value_usd > 0)]
        return h.groupby(h.cusip.map(self.cusip)).value_usd.sum()

    def flows(self, fund):
        r = self.reports(fund)
        f = self._nport("flows", ["accession_number", "month_end", "sales", "reinvestment", "redemption"], [("accession_number", "in", sorted(r.accession_number))])
        return f.assign(month_end=pd.to_datetime(f.month_end))

    def member(self, index, days):
        from quantdesk import universes as un
        return un.membership(index, days).reindex(days).fillna(False).astype(bool)


# ------------------------------------------------------------------ building blocks
def carried_size(days, reports, close):
    """Net assets known on each day: last report filed BEFORE the day x fund price of the day before / price at the report date."""
    out, before = pd.Series(np.nan, days), close.shift().reindex(days)
    for r in reports.sort_values("filed_date").itertuples():
        base = close[close.index <= r.report_date]
        if len(base):
            live = days > r.filed_date
            out[live] = r.net_assets * (before[live] / base.iloc[-1])
    return out


def known_weights(days, lists):
    """Weights of the last list filed before the day. `lists`: [(filed, weights by share)]; a share off the list gets none."""
    shares = sorted(set().union(*[set(w.index) for _, w in lists]))
    out = pd.DataFrame(np.nan, days, shares)
    for filed, w in sorted(lists, key=lambda z: z[0]):
        live = days > filed
        out.loc[live] = np.tile(w.reindex(shares).values, (live.sum(), 1))
    return out


def rebuilt_size(days, reports, flows, daily):
    """Net assets the evening before, with flows: between two reported figures the fund's own return plus the month's sales +
    reinvestment - |redemption| (never the ready column of net flows), spread by the fund's dollars traded; the miss at the
    next report is closed evenly in logs. Uses later reports: a description, no signal."""
    p = daily.set_index("date").sort_index()
    ret, dollars = p.closeadj.pct_change(fill_method=None).fillna(0), p.close * p.volume
    f = flows.drop_duplicates("month_end", keep="first").set_index("month_end")
    f = f.sales.fillna(0) + f.reinvestment.fillna(0) - f.redemption.abs().fillna(0)
    f.index = f.index.to_period("M")
    month = p.index.to_period("M")
    flow = (dollars / dollars.groupby(month).transform("sum") * pd.Series(month.map(f), p.index).astype(float)).fillna(0)
    anchors = {}
    for r in reports.itertuples():
        at = p.index[p.index <= r.report_date]
        if len(at):
            anchors[at[-1]] = r.net_assets
    level, cur, start = pd.Series(np.nan, p.index), np.nan, None
    for t in p.index:
        cur = max(cur * (1 + ret[t]) + flow[t], 0.0) if start is not None else np.nan
        level[t] = cur
        if t in anchors:
            if start is not None and cur > 0:
                seg = level.loc[start:t].index[1:]
                level.loc[seg] *= np.exp(np.log(anchors[t] / cur) * np.arange(1, len(seg) + 1) / len(seg))
            level[t] = cur = anchors[t]
            start = t
    return level.shift().reindex(days)


def day_table(bars, daily, days, cfg):
    """One share, one row a day: move from the last close to 15:40, entry, return to the official close in bp, usual half hour."""
    seen, first = minute(cfg["event"]["seen_at"]), minute(cfg["entry"]["bar"])
    last, half = minute(cfg["entry"]["latest_bar"]), cfg["order"]["usual_half_hour"]
    m, d = bars.index.hour * 60 + bars.index.minute, bars.index.normalize()
    k = d.isin(days)
    b, m, d = bars[k], m[k], d[k]
    o = pd.DataFrame({"p": b.close[m < seen].groupby(d[m < seen]).last()})  # the bar 15:39 ends at 15:40
    e = b[(m >= first) & (m <= last)]
    o["entry"] = e.open.groupby(e.index.normalize()).first()
    h = m >= minute(half["from"])
    o["half"] = (b.close * b.volume)[h].groupby(d[h]).sum()
    o["usual"] = o.half.shift().rolling(half["median_of_days"], min_periods=half["least_days"]).median()
    q = daily.set_index("date").sort_index()
    o = o.join(pd.DataFrame({"official": q.closeunadj, "prev": q.close.shift() * q.closeunadj / q.close}))  # last close on the share basis of the day
    o["mv"] = o.p / o.prev - 1
    o["label_gap"] = np.log(b.close.groupby(d).last() / q.closeunadj).abs().shift().reindex(o.index)  # the day before
    o["r"] = 1e4 * np.log(o.official / o.entry)
    return o.rename_axis("date")


def matched(X, P, k):
    """For every row of X the mean return of the k shares of P with the nearest move on the same day. Index = index of X."""
    got = {d: (g.mv.values, g.r.values, g.share.values) for d, g in P.sort_values(["date", "share"]).groupby("date")}
    out = {}
    for i, d, v in zip(X.index, X.date, X.mv, strict=True):
        mv, r, s = got[d]
        j = np.argsort(np.abs(mv - v), kind="stable")[:k]
        out[i] = (r[j].mean(), np.abs(mv[j] - v).max(), "|".join(s[j]))
    return pd.DataFrame.from_dict(out, orient="index", columns=["ctl", "gap", "twins"]).reindex(X.index)


def case_table(src, cfg, early=False):
    """Returns after 15:41 as they are, not yet in the direction of the move: {"cases", "software", "calm", "counts"}."""
    start, end = (pd.Timestamp(x) for x in (plan("early") if early else (cfg["years"]["start"], cfg["years"]["end"])))
    a = start if early else (start - pd.DateOffset(months=3)).replace(day=1)
    a0 = a - pd.Timedelta(days=12)
    ev, fund, pool = cfg["event"], cfg["order"]["funds"], cfg["controls"]
    days = src.days(a, end)
    have = src.labels()
    rep = {f: src.reports(f) for f in fund}
    lists = []
    for r in rep["SOXL"].itertuples():
        w = src.lines(r.accession_number)
        if len(w) >= plan("least_lines"):
            lists.append((r.filed_date, w / w.sum()))
    ever = set().union(*[set(w.index) for _, w in lists])
    if early:
        lists = lists[:1]  # the report of October 2019, carried back
        ever = set(lists[0][1].index)
    W = known_weights(days, lists) if not early else pd.DataFrame(np.tile(lists[0][1].values, (len(days), 1)), days, lists[0][1].index)
    fd = {k: g for k, g in src.daily({*fund, ev["index"], cfg["hedge"]["fund"]}, "funds", a0, end).groupby("ticker")}
    index = day_table(src.bars(ev["index"], a, end), fd[ev["index"]], days, cfg)
    hedge = day_table(src.bars(cfg["hedge"]["fund"], a, end), fd[cfg["hedge"]["fund"]], days, cfg)
    big = index.mv.reindex(days).abs()
    keep = (big > ev["move_over"]) & (days >= start)
    K = K2 = None
    if not early:
        K = sum(m * carried_size(days, rep[f], fd[f].set_index("date").sort_index().close) for f, m in fund.items())
        K2 = sum(m * rebuilt_size(days, rep[f], src.flows(f), fd[f]) for f, m in fund.items())
        keep &= K > 0
    events = days[keep.values]
    members = sorted(ever & have)
    inside = {n: src.member(n, days) for n in pool["pool"]}
    names = sorted({s for m in inside.values() for s in m.columns[m.any()]} & have)
    names = [s for s in names if s not in ever and src.sic.get(s) not in pool["leave_out_sic"]]
    D = {k: g for k, g in src.daily({*members, *names}, "stocks", a0, end).groupby("ticker")}
    rows, others = [], []
    for s in members + names:
        if s not in D:
            continue
        o = day_table(src.bars(s, a, end), D[s], days, cfg)
        o = o[o.index.isin(events)].assign(share=s).reset_index()
        if s in ever:
            rows.append(o.assign(w=o.date.map(W[s])))
        else:
            in_ = sum(m[s].astype(int) for m in inside.values() if s in m) > 0
            others.append(o[o.date.map(in_).astype(bool)])
    X, P = pd.concat(rows), pd.concat(others).dropna(subset=["r", "mv"])
    other_share = 0
    if early:
        X = X.dropna(subset=["w", "r", "mv"])
        other = P.label_gap > plan("same_share")
        other_share, P = int(other.sum()), P[~other]
        assert not (X.label_gap > plan("same_share")).any()
    else:
        X["thin"] = X.w / X.usual
        X["order"] = X.thin * X.date.map(K * big)
        X["order_flows"] = X.thin * X.date.map(K2 * big)
        X = X.dropna(subset=["w", "order", "r", "mv"])
    X = X.sort_values(["date", "share"]).reset_index(drop=True)
    X = X.join(matched(X, P, pool["nearest"]))
    X["dir"], X["q"] = X.date.map(np.sign(index.mv)), X.date.map(hedge.r)
    assert X[["ctl", "q", "dir"]].notna().all().all() and not X.duplicated(["date", "share"]).any()
    soft = P[P.share.map(src.sic).isin(plan("software_sic"))].groupby("date").agg(sr=("r", "mean"), sm=("mv", "mean"))
    soft["dir"] = np.sign(index.mv).reindex(soft.index)
    soft = soft[(soft.sm.abs() > ev["move_over"]) & (np.sign(soft.sm) == soft.dir)]
    adj = fd[ev["index"]].set_index("date").sort_index().closeadj
    calm = 1 / (adj.pct_change(fill_method=None) ** 2).rolling(plan("calm_days")).mean().shift()
    g = X.groupby("date")
    counts = {"days": len(events), **{f"days {y}": int(n) for y, n in pd.Series(events.year).value_counts().sort_index().items()},
              "members ever": len(ever), "members with bars": len(members), "members with a case": X.share.nunique(), "cases": len(X), "members a day (median)": float(g.size().median()),
              "fewest members on a day": int(g.size().min()), "pool a day (median)": float(P.groupby("date").size().median()), "days with software": len(soft),
              "worst gap to the matched shares, points (median)": round(100 * X.gap.median(), 3),
              "cases whose price at 15:40 is over 30% from the last close": int((X.mv.abs() > .3).sum()), "the same in the pool": int((P.mv.abs() > .3).sum()),
              "cases whose entry is over 20% from the official close, either way": int((X.r.abs() > 2000).sum()), "the same in the pool ": int((P.r.abs() > 2000).sum())}
    if early:
        counts["pool rows left out, another share under the label"] = other_share
    else:
        lo, hi = (pd.Timestamp(cfg["spring_2020"][x]) for x in ("start", "end"))
        tail = {f: r.report_date.max() for f, r in rep.items()}
        counts |= {"days in the spring of 2020": int(((events >= lo) & (events <= hi)).sum()), "order / usual half hour (median)": round(X.order.median(), 3), "the same with rebuilt sizes": round(X.order_flows.median(), 3),
                   "days after the last month with known flows": int((events > min(tail.values())).sum())}
    return {"cases": X, "software": soft, "calm": calm.reindex(events), "counts": counts}


# ------------------------------------------------------------------ signs
AFTER = {"cases": ["r", "q", "ctl"], "software": ["sr"]}  # every return after 15:41


def flip(tables, seed):
    """Blind mode: one random sign for each calendar day, the same for every return after 15:41 of that day."""
    days = sorted(set().union(*[set(t[k].date if k == "cases" else t[k].index) for t in tables for k in AFTER]))
    sign = pd.Series(np.random.default_rng(seed).choice([-1.0, 1.0], len(days)), days)
    out = []
    for t in tables:
        t = dict(t)
        for k, cols in AFTER.items():
            x = t[k].copy()
            s = (x.date.map(sign) if k == "cases" else pd.Series(x.index, x.index).map(sign)).values
            for c in cols:
                x[c] = x[c] * s
            t[k] = x
        out.append(t)
    return out


# ------------------------------------------------------------------ figures
def mean_line(y, unit=None):
    """Mean of a daily series, its error and t; `unit`: groups of days that count as one draw."""
    y = np.asarray(y, float)
    n, e = len(y), y - np.mean(y)
    if n < 3:
        return {"value": np.nan, "error": np.nan, "t": np.nan, "days": n}
    if unit is None:
        se = np.sqrt((e**2).sum() / (n - 1) / n)
    else:
        s = pd.Series(e).groupby(np.asarray(unit)).sum()
        se = np.sqrt((s**2).sum() * len(s) / (len(s) - 1)) / n
    return {"value": y.mean(), "error": se, "t": y.mean() / se, "days": n}


class Slope:
    """Weighted slope of a return on the order, day and share effects and `lag` (None: not) taken out; errors from the
    residuals of the full regression, by day (or by `unit`)."""

    def __init__(self, day, share, order, lag=None, weight=None):
        self.day, days = pd.factorize(pd.Series(day).reset_index(drop=True))
        s, names = pd.factorize(pd.Series(share).reset_index(drop=True))
        o, i = np.asarray(order, float), np.arange(len(s))
        w = np.ones(len(o)) if weight is None else np.asarray(weight, float)
        assert np.isfinite(w).all() and np.isfinite(o).all()
        Z = np.zeros((len(o), len(days) + len(names)))
        Z[i, self.day] = 1
        Z[i, len(days) + s] = 1
        if lag is not None:
            Z = np.c_[Z, np.asarray(lag, float) / np.std(lag)]
        self.q, self.n = np.sqrt(w / w.mean()), len(days)
        self.Z, self.inv = Z, np.linalg.pinv(Z * self.q[:, None])
        self.o = self.rest(o)
        self.wo = self.q**2 * self.o
        self.Q = np.bincount(self.day, self.wo * self.o, self.n)

    def rest(self, v):
        return v - self.Z @ (self.inv @ (v * self.q))

    def fit(self, r, unit=None):
        u = np.bincount(self.day, self.wo * self.rest(np.asarray(r, float)), self.n)
        b = u.sum() / self.Q.sum()
        e = u - b * self.Q
        if unit is not None:  # one label for each row, constant within a day
            of_day = pd.Series(np.asarray(unit)).groupby(self.day).first()
            e = pd.Series(e).groupby(of_day.values).sum().values
        se = np.sqrt((e**2).sum()) / self.Q.sum()
        return {"value": b, "error": se, "t": b / se, "days": self.n}


def normal_order(o):
    o = o.clip(upper=o.quantile(plan("cut")))
    return o / o.mean()


class Figures:
    """All figures of the plan. The regressions depend on nothing after 15:40, so they are set up once and kept for many seeds."""

    def __init__(self, cfg, table, early=None):
        self.cfg, X = cfg, table["cases"]
        self.X, self.date, self.dir = X, X.date, X["dir"]
        lo, hi = (pd.Timestamp(cfg["spring_2020"][k]) for k in ("start", "end"))
        self.o, self.o2 = normal_order(X.order), normal_order(X.order_flows)
        self.lag = X.thin / X.thin.mean() * X.mv.abs().groupby(X.date).transform("mean")
        self.w = X.date.map(table["calm"])
        self.subsets = {"all": X.date.notna(), "calm": ~X.date.between(lo, hi), "rises": X["dir"] > 0, "falls": X["dir"] < 0,
                        **{str(y): X.date.dt.year.eq(y) for y in sorted(X.date.dt.year.unique())}}
        self.slopes = {k: self._slope(m) for k, m in self.subsets.items()}

    def _slope(self, m, order=None, lag=True, weight=True):
        o = self.o if order is None else order
        return Slope(self.X.date[m], self.X.share[m], o[m], self.lag[m] if lag else None, self.w[m] if weight else None)

    def daily(self, X):
        """main figure and matched difference by day, in the direction of the move"""
        return pd.DataFrame({"main": (X["dir"] * (X.r - self.cfg["hedge"]["multiple"] * X.q)).groupby(X.date).mean(), "less_matched": (X["dir"] * (X.r - X.ctl)).groupby(X.date).mean()})

    def three(self, X, Y, k):
        m, sub = self.subsets[k], Y.index.isin(self.X.date[self.subsets[k]])
        return {"main": mean_line(Y.main[sub]), "size_slope": self.slopes[k].fit((X["dir"] * X.r)[m]), "less_matched": mean_line(Y.less_matched[sub])}

    def rule(self, table):
        X = table["cases"]
        Y = self.daily(X)
        a, b = self.three(X, Y, "all"), self.three(X, Y, "calm")
        return a, b, gate(self.cfg, a, b)

    def described(self, table, early):
        X, c = table["cases"], self.cfg["cost_bp"]
        Y, y = self.daily(X), X["dir"] * X.r
        L = {f"{k} only" if k in ("rises", "falls") else f"year {k}": self.three(X, Y, k) for k in self.subsets if k not in ("all", "calm")}
        big = X.order > X.groupby("date").order.transform("median")
        L["larger less smaller orders of the day"] = {"difference": mean_line(y[big].groupby(X.date[big]).mean() - y[~big].groupby(X.date[~big]).mean())}
        L[f"after costs of {c['once']} bp"] = {"main": mean_line(Y.main - c["once"])}
        L[f"after costs of {c['double']} bp"] = {"main": mean_line(Y.main - c["double"])}
        L["without the five best days"] = {"main": mean_line(Y.main.sort_values().iloc[: -plan("best_days")])}
        every = self.subsets["all"]
        L["slope with all days alike"] = {"size_slope": self._slope(every, weight=False).fit(y)}
        L["slope without taking out thinness x move"] = {"size_slope": self._slope(every, lag=False).fit(y)}
        L["slope with sizes rebuilt from flows"] = {"size_slope": self._slope(every, self.o2).fit(y)}
        week = lambda d: pd.Series(d).dt.to_period("W").astype(str).values  # noqa: E731
        L["errors by week"] = {"main": mean_line(Y.main, week(Y.index)), "size_slope": self.slopes["all"].fit(y, week(X.date)), "less_matched": mean_line(Y.less_matched, week(Y.index))}
        S = table["software"]
        S = S[S.index.isin(X.date)]
        plain = y.groupby(X.date).mean()
        L["members less software shares, both over 2% the same way"] = {"difference": mean_line(plain.reindex(S.index) - S["dir"] * S.sr)}
        E = self.daily(early["cases"])
        L["2016 to August 2019, no slope"] = {k: mean_line(E[k]) for k in E}
        return L


def gate(cfg, a, b):
    """The pass rule. a: the three figures, b: the same without the spring of 2020. A figure that is missing closes the gate."""
    p = cfg["pass"]
    c = {
        "1 main figure large enough": a["main"]["value"] >= p["main_bp_at_least"] and a["main"]["t"] > p["main_errors_over"],
        "2 size slope": a["size_slope"]["t"] > p["size_slope_errors_over"],
        "3 matched difference": a["less_matched"]["value"] > p["less_matched_over"],
        "4 all three without the spring of 2020": all(b[k]["value"] > 0 for k in p["without_spring_2020_over_zero"]),
    }
    return {k: bool(v) for k, v in c.items()}


# ------------------------------------------------------------------ writing
def sums():
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (PROGRAM, SETTINGS)}


def fingerprint(X):
    """Sum over the case table, returns without their sign: the same in a blind and in the real run."""
    k = X[["date", "share", "twins"]].assign(**{c: X[c].abs().map("{:.6g}".format) for c in ("order", "mv", "r", "q", "ctl")})
    return hashlib.sha256(k.to_csv(index=False).encode()).hexdigest()


def show(f):
    return f"{f['value']:+.1f} bp, error {f['error']:.1f}, t {f['t']:+.2f}, {f['days']} days"


def text_of(res):
    out = [res["header"], "", f"gate {'OPEN' if res['open'] else 'CLOSED'}", ""]
    out += [f"  {'met    ' if v else 'not met'}  {k}" for k, v in res["conditions"].items()]
    for title, part in (("figures of the pass rule", res["rule"]), ("described, decides nothing", res["described"])):
        out += ["", title] + [f"  {lab:58s}{k:14s}{show(f)}" for lab, fs in part.items() for k, f in fs.items()]
    for title, c in (("table 2020 to 2021", res["counts"]), ("table 2016 to August 2019", res["counts_early"])):
        out += ["", title] + [f"  {k}: {v}" for k, v in c.items()]
    return "\n".join(out + ["", f"case table {res['fingerprint'][:16]}", *[f"sha256 {k} {v}" for k, v in res["sums"].items()], f"code {res['commit']}"]) + "\n"


def log_rows(res, purpose):
    base = {"timestamp": res["time"], "round": "momentum-r04", "member": "quant", "idea": "mo_semis_close", "dataset": f"alpaca_minutes, sharadar, sec_nport_holdings; case table {res['fingerprint'][:12]}"}
    span = f"{res['span'][0]} to {res['span'][1]}"
    rows = []
    for lab, fs in res["rule"].items():
        for k, f in fs.items():
            rows.append(base | {"params": f"{k}, {lab}", "period": span, "purpose": purpose, "result": show(f), "note": f"figure of the pass rule; gate {'open' if res['open'] else 'closed'}"})
    for lab, fs in res["described"].items():
        early = lab.startswith("2016")
        rows.append(base | {"params": lab, "period": " to ".join(plan("early")) if early else span, "purpose": "check", "result": "; ".join(f"{k} {show(f)}" for k, f in fs.items()), "note": "described, decides nothing"})
    return rows


def append(path, rows):
    new = not path.exists()
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerows(rows)


def result(cfg, table, early, header):
    F = Figures(cfg, table)
    a, b, cond = F.rule(table)
    commit = subprocess.run(["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True).stdout.strip()
    return {"header": header, "time": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "span": [str(cfg["years"]["start"]), str(cfg["years"]["end"])], "open": all(cond.values()), "conditions": cond,
            "rule": {"all days": a, "without the spring of 2020": b}, "described": F.described(table, early), "counts": table["counts"], "counts_early": early["counts"],
            "fingerprint": fingerprint(table["cases"]), "sums": sums(), "commit": commit}


def write(res, folder, purpose, trials):
    (folder / f"{RESULT}.json").write_text(json.dumps(res, indent=1, default=float) + "\n")
    (folder / f"{RESULT}.txt").write_text(text_of(res))
    append(trials, log_rows(res, purpose))


def may_run(release, folder=NOTES, trials=TRIALS):
    """Stops the real run unless it was released for exactly this program and these settings, and has not been made."""
    for end in ("json", "txt"):
        if (folder / f"{RESULT}.{end}").exists():
            raise SystemExit(f"{RESULT}.{end} exists: the one run has been made")
    if release is None or not Path(release).is_file():
        raise SystemExit("the real run needs --release FILE")
    words = Path(release).read_text().split()
    for name, s in sums().items():
        if s not in words:
            raise SystemExit(f"the release does not hold the sha256 of {name} as it stands now")
    with open(trials, newline="") as f:
        if next(csv.reader(f)) != COLUMNS:
            raise SystemExit("trials.csv has other columns")


def not_as_planned(counts):
    """{count: (in the plan, now)} where the table is not the one the plan was approved on"""
    return {k: (v, counts.get(k)) for k, v in plan("counts").items() if counts.get(k) != v}


def many(cfg, table, seeds, first):
    """Blind only: how often each condition is met by chance, and the size of the scatter without its sign."""
    F, hits, t, first_y = Figures(cfg, table), [], [], None
    for s in range(first, first + seeds):
        (b,) = flip([table], s)
        a, calm, cond = F.rule(b)
        hits.append({**cond, "main at least 5 bp": a["main"]["value"] >= cfg["pass"]["main_bp_at_least"], "main over 1.65 errors": a["main"]["t"] > cfg["pass"]["main_errors_over"], "gate open": all(cond.values())})
        t.append({f"{k} {lab}": f["t"] for lab, x in (("all", a), ("calm", calm)) for k, f in x.items()} | {"slope value": a["size_slope"]["value"], "main value": a["main"]["value"], "matched value": a["less_matched"]["value"], "slope error": a["size_slope"]["error"]})
        first_y = F.daily(b["cases"]) if first_y is None else first_y
    H, T = pd.DataFrame(hits), pd.DataFrame(t)
    out = [f"{seeds} seeds, share with each condition met"] + [f"  {k:45s}{100 * v:6.1f}%" for k, v in H.mean().items()]
    out += ["", "t over the seeds: mean, sd, share over 1.65, share under -1.65, 5th and 95th percentile"]
    out += [f"  {k:20s}{v.mean():+6.2f}{v.std():6.2f}{100 * (v > 1.65).mean():7.1f}%{100 * (v < -1.65).mean():7.1f}%{v.quantile(.05):+7.2f}{v.quantile(.95):+6.2f}" for k, v in T.filter(regex="all|calm").items()]
    out += ["", "scatter without its sign, bp"] + [f"  {c:14s}root mean square by day {np.sqrt((first_y[c] ** 2).mean()):5.1f}, error of the mean {np.sqrt((first_y[c] ** 2).mean() / len(first_y)):4.2f}" for c in first_y]
    out += [f"  {c:14s}sd over the seeds {T[c].std():4.2f}" for c in ("main value", "matched value", "slope value")] + [f"  slope error as estimated, median over the seeds {T['slope error'].median():4.2f}"]
    return "\n".join(out) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    how = ap.add_mutually_exclusive_group(required=True)
    how.add_argument("--blind", type=int, metavar="SEED")
    how.add_argument("--real", action="store_true")
    how.add_argument("--hashes", action="store_true")
    ap.add_argument("--release")
    ap.add_argument("--out", type=Path)
    ap.add_argument("--seeds", type=int, default=0)
    a = ap.parse_args(argv)
    if a.hashes:
        print("\n".join(f"{s}  {n}" for n, s in sums().items()))
        return
    cfg = settings()
    if a.real:
        if a.out or a.seeds:
            raise SystemExit("--out and --seeds belong to --blind")
        may_run(a.release)
        src = Store()
        table, early = case_table(src, cfg), case_table(src, cfg, early=True)
        off = not_as_planned(table["counts"])
        if off:
            raise SystemExit(f"not the table the plan was approved on (plan, now): {off}; no figure was computed")
        with open(NOTES / f"{RESULT}.txt", "x") as f:  # from here on no second run, also after a crash
            f.write("the real run was started and did not end\n")
        res = result(cfg, table, early, "REAL: mo_semis_close, the one run of the gate (momentum-r04). In bp, in the direction of SOXX's move, before costs.")
        write(res, NOTES, "main", TRIALS)
        print(text_of(res))
        return
    if a.out is None or ROOT in a.out.resolve().parents or a.out.resolve() == ROOT:
        raise SystemExit("a blind run needs --out, a folder outside the repository")
    a.out.mkdir(parents=True, exist_ok=True)
    src = Store()
    table, early = case_table(src, cfg), case_table(src, cfg, early=True)
    bar = "#" * 100
    head = f"{bar}\n#  BLIND  BLIND  BLIND   seed {a.blind}: every day has a random sign. These figures say nothing about the market.\n{bar}"
    bt, be = flip([table, early], a.blind)
    res = result(cfg, bt, be, head)
    write(res, a.out, "BLIND", a.out / "trials_blind.csv")
    print(text_of(res))
    off = not_as_planned(table["counts"])
    print("counts of the plan:", "all met" if not off else f"DIFFERENT (plan, now) {off}")
    if a.seeds:
        t = head + "\n" + many(cfg, table, a.seeds, a.blind)
        (a.out / "many_seeds.txt").write_text(t)
        print(t)


if __name__ == "__main__":
    main()
