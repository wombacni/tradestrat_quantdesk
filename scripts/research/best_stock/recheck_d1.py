# ruff: noqa: E501, E702
"""Second computation of path C of docs/research/next-level/prereg/best_stock_d1.md, from the plan's text alone.
Own simulation; imports nothing of run.py or rerun_d1.py for path C. Statistics only are printed; daily series
and picks stay in the scratch folder. Nothing after 31 December 2021 is read.

    QUANTDESK_STORE=... python scripts/research/best_stock/recheck_d1.py own  <out folder>

Choices where the plan is silent (see notes/momentum-r03_rerun_check.md):
watch = level at the month's last session over level at the last session six months earlier, a row on both;
turnover = |target - drifted holding| (kept names trade the difference only); money of an ended line pays no sale;
T-bill = dtb3 of the previous session, actual days / 360; return a year = growth ** (252 / days) - 1;
alpha, beta = daily excess return on SPY's excess return; windows begin on the second session of their first month.
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

STORE = Path(os.environ["QUANTDESK_STORE"])
PANEL = STORE / "ext/sharadar/panel"
LAST = pd.Timestamp("2021-12-31")
SPANS = {"2001-06..2014": ("2001-06-04", "2014-12-31"), "2001-06..2021": ("2001-06-04", "2021-12-31"),
         "1999-01..2001-05": ("1999-01-05", "2001-05-31"), "1999..2015": ("1999-01-05", "2015-12-31"),
         "2015..2021": ("2015-01-01", "2021-12-31")}


def read_panel():
    ever = set()
    for y in range(1997, 2022):
        t = pq.read_table(PANEL / f"days/{y}.parquet", columns=["sec", "member"])
        ever |= set(pc.unique(t.filter(t["member"])["sec"]).to_pylist())
    keep = pa.array(sorted(ever), pa.int32())
    parts = []
    for y in range(1997, 2022):
        t = pq.read_table(PANEL / f"days/{y}.parquet", columns=["date", "sec", "ret", "mark", "member"])
        parts.append(t.filter(pc.is_in(t["sec"], value_set=keep)).to_pandas(date_as_object=False))
    x = pd.concat(parts, ignore_index=True)
    assert x.date.max() <= LAST
    return x


class World:
    def __init__(self, x: pd.DataFrame, ends: pd.DataFrame):
        self.days = pd.DatetimeIndex(np.sort(x.date.unique()))
        self.secs = np.sort(x.sec.unique())
        i = self.days.get_indexer(x.date)
        j = np.searchsorted(self.secs, x.sec.to_numpy())
        n, m = len(self.days), len(self.secs)
        self.has = np.zeros((n, m), bool); self.has[i, j] = True
        ret = np.zeros((n, m))
        ret[i, j] = np.nan_to_num(x.ret.to_numpy(np.float64))
        self.level = np.cumprod(1 + ret, axis=0)          # no row: unchanged (price carried forward)
        self.member = np.zeros((n, m), bool); self.member[i, j] = x.member.to_numpy()
        self.mark = np.zeros((n, m), np.uint8); self.mark[i, j] = x["mark"].to_numpy()
        month = self.days.to_period("M")
        self.month_ends = np.flatnonzero(np.append(month[1:] != month[:-1], True))
        e = ends[ends.sec.isin(self.secs)]
        self.ends = {int(np.searchsorted(self.secs, s)): (int(self.days.get_loc(b)), float(r), reason, pay)
                     for s, b, r, reason, pay in zip(e.sec, e.book, e.sharadar_reason_v1, e.reason, e.payment, strict=True) if b <= LAST}


def picks_of(w: World, names=3, months=6, allow=None, ban=()):
    """{signal session position: [column positions]} for every month end with six months behind it."""
    out = {}
    me = w.month_ends
    for k in range(months, len(me)):
        t, a = me[k], me[k - months]
        ok = w.member[t] & w.has[t] & w.has[a]
        if allow is not None:
            ok = ok & allow(t)
        for b in ban:
            ok[b] = False
        c = np.flatnonzero(ok)
        if len(c) < names:
            continue
        r = w.level[t, c] / w.level[a, c] - 1
        out[t] = list(c[np.argsort(-r, kind="stable")][:names])    # ties: lower permanent number
    return out


def book(w: World, picks: dict, signals: list, bp, whole=False, log=None, parts=None, charge_paid=False):
    """Value of one start, one row a session from the first fill. `bp` cost a side by session position."""
    n = len(w.days)
    value = np.full(n, np.nan)
    fills = {t + 1: t for t in signals if t + 1 < n}
    first = min(fills)
    hold: dict[int, float] = {}
    fills_of: dict[int, int] = {}
    cash = 1.0
    dead: dict[int, float] = {}           # what each paid-out line brought (only read with charge_paid)
    for d in range(first, n):
        before = cash + sum(hold.values())
        for c in list(hold):
            h0 = hold[c]
            e = w.ends.get(c)
            if e and e[0] == d:
                got = hold.pop(c) * (1 + e[1])
                cash += got
                dead[c] = got
                if log is not None:
                    log.append(("ended", d, c))
            else:
                hold[c] *= w.level[d, c] / w.level[d - 1, c]
            if parts is not None:       # share of this day's return of the book that came from this line, by its holding
                new = hold[c] if c in hold else h0 * (1 + e[1])
                parts.append((d, fills_of[c], c, (new - h0) / before))
        if d in fills:
            names = picks[fills[d]]
            total = cash + sum(hold.values())
            buy = [c for c in names if not (c in w.ends and w.ends[c][0] <= d)]   # ended before the fill: stays money
            if log is not None:
                log.extend(("noprice_at_fill", d, c) for c in names if not w.has[d, c])
            target = {c: total / len(names) for c in buy}
            if whole:
                traded = sum(hold.values()) + sum(target.values())
            else:
                traded = sum(abs(target.get(c, 0) - hold.get(c, 0)) for c in set(target) | set(hold))
            if charge_paid:
                traded += sum(dead.values())
            dead = {}
            total -= bp[d] * 1e-4 * traded
            scale = total / (total + bp[d] * 1e-4 * traded)
            hold = {c: v * scale for c, v in target.items()}
            fills_of = {c: d for c in hold}
            cash = total - sum(hold.values())
        value[d] = cash + sum(hold.values())
    return value


def starts(w: World, picks: dict, first_signal_month: str, bp, whole=False, log=None, charge_paid=False):
    """Six daily return series; start k renews every sixth month end from the k-th after `first_signal_month`."""
    sig = [t for t in sorted(picks) if w.days[t] >= pd.Timestamp(first_signal_month)]
    out, vals = [], []
    for k in range(6):
        v = book(w, picks, sig[k::6], bp, whole, log, charge_paid=charge_paid)
        vals.append(v)
        s = pd.Series(v, index=w.days)
        r = s.pct_change(fill_method=None)
        i = int(np.argmax(~np.isnan(v)))
        r.iloc[i] = v[i] - 1
        out.append(r)
    return pd.concat(out, axis=1), pd.DataFrame(np.column_stack(vals), index=w.days)


def tbill(days: pd.DatetimeIndex) -> pd.Series:
    r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3
    r = r[r.index <= LAST].dropna()
    prev = days.to_series().shift(1)
    prev.iloc[0] = days[0] - pd.offsets.BDay(1)
    rate = r.reindex(pd.DatetimeIndex(prev), method="ffill").to_numpy()
    return pd.Series(rate / 100 * (days - pd.DatetimeIndex(prev)).days.to_numpy() / 360, index=days)


def spy(days: pd.DatetimeIndex) -> pd.Series:
    t = pq.read_table(STORE / "ext/sharadar/clean/funds.parquet", columns=["ticker", "date", "closeadj"],
                      filters=[("ticker", "=", "SPY")]).to_pandas(date_as_object=False)
    s = t[t.date <= LAST].set_index("date").closeadj.sort_index()
    s = s[s.index >= days[0]]
    missing = days.difference(s.index)
    assert not len(missing), f"SPY misses {len(missing)} sessions"
    return s.reindex(days).pct_change()


def stats(r: pd.Series, rf: pd.Series, b: pd.Series | None = None) -> dict:
    assert not r.isna().any()
    x = r - rf.reindex(r.index)
    eq = np.cumprod(1 + r.to_numpy())
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    o = {"from": str(r.index[0].date()), "to": str(r.index[-1].date()), "days": len(r),
         "ret": float(eq[-1] ** (252 / len(r)) - 1), "money": float(1e4 * eq[-1]),
         "sharpe": float(x.mean() / x.std() * np.sqrt(252)), "loss": float((eq / peak - 1).min())}
    if b is not None:
        xb = b.reindex(r.index) - rf.reindex(r.index)
        beta = float(x.cov(xb) / xb.var())
        o["beta"] = beta
        o["alpha"] = float((x.mean() - beta * xb.mean()) * 252)
    return o


def cut(r: pd.Series, span) -> pd.Series:
    return r[(r.index >= span[0]) & (r.index <= span[1])]


def yearly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby(r.index.year).prod() - 1


def newey_t(y: np.ndarray, lags=12) -> float:
    e = y - y.mean()
    s = e @ e
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k])
    return float(y.mean() / np.sqrt(s) * len(y))


def own(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    meta = hashlib.sha256((PANEL / "meta.json").read_bytes()).hexdigest()[:12]
    x = read_panel()
    w = World(x, pd.read_parquet(PANEL / "ends.parquet"))
    del x
    rf, sp = tbill(w.days), spy(w.days)
    n = len(w.days)
    def flat(v):
        return np.full(n, float(v))

    half = np.select([w.days <= "2001-03-31", w.days <= "2005-12-31", w.days <= "2015-12-31"], [40.0, 18.0, 8.0], 7.0)
    picks = picks_of(w)
    log: list = []
    R, _ = starts(w, picks, "1998-07-01", flat(5), log=log)
    C = cut(R.mean(axis=1), ("1999-01-05", "2021-12-31"))
    assert not cut(R, ("1999-01-05", "2021-12-31")).isna().any().any()
    res: dict = {"panel_meta": meta, "sessions": n, "lines_ever_member": int(len(w.secs))}
    for k, s in SPANS.items():
        res[k] = {"C": stats(cut(C, s), rf, sp), "SPY": stats(cut(sp, s).dropna(), rf)}
        m = (1 + cut(C, s)).resample("ME").prod() - (1 + cut(sp, s)).resample("ME").prod()
        res[k]["lead_month"] = float(m.mean())
        res[k]["lead_t_nw12"] = newey_t(m.to_numpy())
    for name, bp in (("10bp", flat(10)), ("half_spread", half)):
        Q = starts(w, picks, "1998-07-01", bp)[0].mean(axis=1)
        res["C_" + name] = {k: stats(cut(Q, s), rf, sp) for k, s in SPANS.items()}
    res["calendar_years"] = {int(y): [round(float(a), 4), round(float(b), 4)]
                             for y, a, b in zip(yearly(C).index, yearly(C), yearly(cut(sp, ("1999-01-05", "2021-12-31"))), strict=True)}
    fy = {}
    for y in range(1999, 2018):
        r = C[C.index.year >= y]
        best = yearly(r).idxmax()
        q = r[r.index.year != best]
        b = sp.reindex(r.index)
        fy[y] = {"C": round(stats(r, rf)["ret"], 4), "SPY": round(stats(b, rf)["ret"], 4), "best": int(best),
                 "C_wo": round(stats(q, rf)["ret"], 4), "SPY_wo": round(stats(b[b.index.year != best], rf)["ret"], 4)}
    res["first_years"] = fy
    res["six_starts"] = {k: [stats(cut(R[i], s), rf)["ret"] for i in range(6)] for k, s in SPANS.items()}
    # depot: six parts left alone, each sold and bought anew
    _, V = starts(w, picks, "1998-07-01", flat(5), whole=True)
    V = V[V.index >= "1999-01-04"]
    res["depot"] = {}
    for k, s in SPANS.items():
        i = int(V.index.searchsorted(pd.Timestamp(s[0])))
        part = V / V.iloc[max(i - 1, 0)]
        tot = cut(part.sum(axis=1).pct_change(), s)
        res["depot"][k] = stats(tot, rf, sp)
    # picks
    sig = [t for t in sorted(picks) if w.days[t] >= pd.Timestamp("1998-07-01") and t + 1 < n]
    P = pd.DataFrame([(w.days[t], w.days[t + 1], k, int(w.secs[c])) for t in sig for k, c in enumerate(picks[t])],
                     columns=["signal", "fill", "rank", "sec"])
    P.to_parquet(out / "picks.parquet", index=False)
    marks = {"signal_or_fill_no_volume_or_otc": 0, "jump_spike_huge_in_window": 0, "no_row_on_fill": 0, "ended_while_held": 0,
             "payment_missing": 0}
    me = list(w.month_ends)
    for t in sig:
        a = me[me.index(t) - 6]
        for c in picks[t]:
            marks["signal_or_fill_no_volume_or_otc"] += bool((w.mark[t, c] | w.mark[t + 1, c]) & 24)
            marks["jump_spike_huge_in_window"] += bool((w.mark[a + 1:t + 2, c] & 7).any())
            marks["no_row_on_fill"] += not w.has[t + 1, c]
            e = w.ends.get(c)
            nxt = min(t + 1 + 126, n - 1)
            later = [u for u in sig if me.index(u) == me.index(t) + 6]
            nxt = later[0] + 1 if later else n - 1
            if e and t + 1 < e[0] <= nxt:
                marks["ended_while_held"] += 1
                marks["payment_missing"] += e[3] == "missing"
    res["picks"] = {"rows": len(P), "month_ends": len(sig), "first": str(w.days[sig[0]].date()), "last": str(w.days[sig[-1]].date()),
                    "names": int(P.sec.nunique()), **marks}
    pd.DataFrame({"C": C, "SPY": sp.reindex(C.index), "rf": rf.reindex(C.index)} | {f"start{i}": R[i].reindex(C.index) for i in range(6)}).to_parquet(out / "daily.parquet")
    (out / "own.json").write_text(json.dumps(res, indent=1, default=float))
    # the one name that helped most (C): sum of its share of the daily return over the six starts
    print(json.dumps(res, default=lambda v: round(float(v), 5)))


def extras(out: Path) -> None:
    """Contribution by name and by pick, and C without the name that helped most (left out of the ranking)."""
    w = World(read_panel(), pd.read_parquet(PANEL / "ends.parquet"))
    rf = tbill(w.days)
    bp = np.full(len(w.days), 5.0)
    picks = picks_of(w)
    sig = [t for t in sorted(picks) if w.days[t] >= pd.Timestamp("1998-07-01")]
    parts: list = []
    for k in range(6):
        book(w, picks, sig[k::6], bp, parts=parts)
    P = pd.DataFrame(parts, columns=["d", "fill", "c", "x"])
    P["x"] /= 6
    P["date"] = w.days[P.d]
    symbol = pd.read_parquet(PANEL / "lines.parquet", columns=["sec", "symbol"]).set_index("sec").symbol

    def name(c):
        return symbol[w.secs[c]]

    res = {}
    for k, s in SPANS.items():
        a = P[(P.date >= s[0]) & (P.date <= s[1])]
        top = a.groupby("c").x.sum().sort_values()
        best = int(top.index[-1])
        Q = starts(w, picks_of(w, ban=(best,)), "1998-07-01", bp)[0].mean(axis=1)
        res[k] = {"best_name": name(best), "C_without_it": stats(cut(Q, s), rf)["ret"]}
    a = P[(P.date >= "2001-06-04") & (P.date <= "2014-12-31")]
    low = a.groupby(["c", "fill"]).x.sum().sort_values().head(3)
    res["worst_picks_2001_2014"] = [{"sec": int(w.secs[c]), "symbol": name(c), "fill": str(w.days[f].date()), "contribution": round(float(v), 4)}
                                    for (c, f), v in low.items()]
    (out / "extras.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def diff(out: Path, seed=20261229) -> None:
    """d of section 5: C less B mended (B's saved daily series), 10,000 draws of whole calendar months."""
    C = pd.read_parquet(out / "daily.parquet")
    B = pd.read_parquet(STORE / "nl_results/best_stock_d1/old_daily.parquet")
    res = {"spy_gap_max": float((C.SPY.reindex(B.index) - B.SPY).abs().max()), "bill_gap_max": float((C.rf.reindex(B.index) - B.bill).abs().max())}
    for k, s in SPANS.items():
        if s[0] < "2001-06-04":
            continue
        b = cut(B["B mended record"], s)
        c = C.C.reindex(b.index)
        month = b.index.to_period("M")
        lc = np.log1p(c).groupby(month).sum().to_numpy()
        lb = np.log1p(b).groupby(month).sum().to_numpy()
        nd = b.groupby(month).size().to_numpy()
        pick = np.random.default_rng(seed).integers(0, len(nd), (10000, len(nd)))
        days = nd[pick].sum(1)
        draws = np.expm1(lc[pick].sum(1) * 252 / days) - np.expm1(lb[pick].sum(1) * 252 / days)
        res[k] = {"d": stats(c, C.rf)["ret"] - stats(b, C.rf)["ret"], "lo": float(np.percentile(draws, 2.5)), "hi": float(np.percentile(draws, 97.5)),
                  "B_mended": stats(b, C.rf, C.SPY), "B": stats(cut(B["B record"], s), C.rf, C.SPY),
                  "daily_corr_C_B_mended": float(np.corrcoef(c, b)[0, 1])}
    (out / "diff.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def cut_book(out: Path) -> None:
    """C cut with an own matching of the old source's series: share of days with returns within 0.0015 of 0.8 or more,
    or (added after the first comparison, for prices stored with three decimals) a correlation of 0.98 or more.
    run.load is used for the OLD prices only."""
    sys.path[:0] = [str(Path(__file__).resolve().parents[3] / p) for p in ("", "scripts/nl", "scripts/research/best_stock")]
    import run as old_loader

    d = old_loader.load(str(LAST.date()))
    close = d["close"]
    assert close.index[-1] <= LAST
    mem = d["member"].reindex(index=close.index, columns=close.columns).fillna(False).to_numpy(bool)
    w = World(read_panel(), pd.read_parquet(PANEL / "ends.parquet"))
    px = close.to_numpy(float)
    ro = np.full(px.shape, np.nan)
    ro[1:] = px[1:] / px[:-1] - 1
    ro = pd.DataFrame(ro, close.index).reindex(w.days).to_numpy()
    rn = np.full(w.level.shape, np.nan)
    rn[1:] = np.where(w.has[1:] & w.has[:-1], w.level[1:] / w.level[:-1] - 1, np.nan)
    month = close.index.to_period("M")
    at = np.flatnonzero(np.append(month[1:] != month[:-1], True))
    oends = {month[i]: i for i in at}
    me = list(w.month_ends)
    allow = {}
    for k in range(6, len(me)):
        t, a = me[k], me[k - 6]
        mask = np.zeros(w.level.shape[1], bool)
        i, j = oends.get(w.days[t].to_period("M")), oends.get(w.days[a].to_period("M"))
        if i is not None and j is not None:
            cols = np.flatnonzero(mem[i] & np.isfinite(px[i]) & np.isfinite(px[j]))
            Y = ro[a + 1:t + 1][:, cols]
            cand = np.flatnonzero(w.has[a + 1:t + 1].sum(0) >= 60)
            X = rn[a + 1:t + 1][:, cand]
            hit, n = np.zeros((len(cand), len(cols))), np.zeros((len(cand), len(cols)))
            for x, y in zip(X, Y, strict=True):
                both = np.isfinite(x[:, None]) & np.isfinite(y[None, :])
                n += both
                hit += both & (np.abs(x[:, None] - y[None, :]) < 0.0015)
            share = np.where(n >= 60, hit / np.maximum(n, 1), 0)
            Zx = np.nan_to_num(X - np.nanmean(X, 0))
            Zy = np.nan_to_num(Y - np.nanmean(Y, 0))
            corr = (Zx.T @ Zy) / np.sqrt(np.outer((Zx**2).sum(0), (Zy**2).sum(0)) + 1e-30)
            score = np.where(n >= 60, np.maximum(share, np.where(corr >= 0.98, corr, 0)), 0)
            best = score.argmax(0)
            mask[cand[best[score[best, np.arange(len(cols))] >= 0.8]]] = True
        allow[t] = mask
    picks = picks_of(w, allow=lambda t: allow[t])
    rf, sp = tbill(w.days), spy(w.days)
    r = starts(w, picks, "2000-12-01", np.full(len(w.days), 5.0))[0].mean(axis=1).loc["2001-06-04":]
    res = {k: stats(cut(r, s), rf, sp) for k, s in SPANS.items() if s[0] >= "2001-06-04"}
    (out / "cut.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1] == "cut":
        cut_book(Path(sys.argv[2]))
    if sys.argv[1] == "diff":
        diff(Path(sys.argv[2]))
    if sys.argv[1] == "extras":
        extras(Path(sys.argv[2]))
    if sys.argv[1] == "own":
        own(Path(sys.argv[2]))
