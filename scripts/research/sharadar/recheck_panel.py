# ruff: noqa: E501
"""momentum-r03, checker: the Sharadar panel recounted from its specification with own code (not panel.py).
Statistics only are printed. Nothing after 31 December 2021 is read from prices.

    QUANTDESK_STORE=... python scripts/research/sharadar/recheck_panel.py load|figures|compare <scratch>
"""
import datetime as dt
import json
import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import yaml

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ["QUANTDESK_STORE"])
D = STORE / "ext/sharadar/clean"
CFG = yaml.safe_load((ROOT / "config/research/sharadar_panel.yaml").read_text())
LAST = dt.date(2021, 12, 31)
EXCH = ["OTC"] + CFG["exchanges"]  # code 0 = OTC
MAIN = [EXCH.index(k) for k in ("NYSE", "NASDAQ", "NYSEMKT")]
SPANS = CFG["check_french"]["spans"]
TABLES = CFG["ending"]["tables"]
COLS = ("close", "volume", "closeadj", "closeunadj")


def tickers() -> pd.DataFrame:
    t = pd.read_parquet(D / "tickers.parquet")
    t = t[t.table == "stocks"].copy()
    for c in ("firstpricedate", "lastpricedate"):
        t[c] = pd.to_datetime(t[c])
    return t


def actions() -> pd.DataFrame:
    a = pd.read_parquet(D / "actions.parquet")
    a["date"] = pd.to_datetime(a.date)
    return a


def sp500() -> pd.DataFrame:
    s = pd.read_parquet(D / "sp500.parquet")
    s["date"] = pd.to_datetime(s.date)
    return s


# ---------------------------------------------------------------- members

def member_sets(cal: pd.DatetimeIndex, s: pd.DataFrame) -> list[set]:
    """The members on each session: the first quarterly list, events by effective date; earlier days undone."""
    h = s[s.action == "historical"]
    first = h.date.min()
    base = set(h[h.date == first].ticker)
    ev = s[s.action.isin(["added", "removed"])].sort_values("date", kind="stable")
    fwd = ev[ev.date > first]
    back = ev[(ev.date <= first) & (ev.date > cal[0])].iloc[::-1]
    out: list = [None] * len(cal)
    cur, k = set(base), 0
    fl = list(fwd.itertuples())
    for i, d in enumerate(cal):
        if d < first:
            continue
        while k < len(fl) and fl[k].date <= d:
            (cur.add if fl[k].action == "added" else cur.discard)(fl[k].ticker)
            k += 1
        out[i] = frozenset(cur)
    cur, k = set(base), 0
    bl = list(back.itertuples())
    for i in range(len(cal) - 1, -1, -1):
        d = cal[i]
        if d >= first:
            continue
        while k < len(bl) and bl[k].date > d:
            (cur.discard if bl[k].action == "added" else cur.add)(bl[k].ticker)
            k += 1
        out[i] = frozenset(cur)
    return out


def quarter_agreement(s: pd.DataFrame) -> dict:
    h = s[s.action == "historical"]
    first = h.date.min()
    cur = set(h[h.date == first].ticker)
    ev = s[s.action.isin(["added", "removed"]) & (s.date > first)].sort_values("date", kind="stable")
    el, k = list(ev.itertuples()), 0
    res = []
    for q, g in h.groupby("date"):
        while k < len(el) and el[k].date <= q:
            (cur.add if el[k].action == "added" else cur.discard)(el[k].ticker)
            k += 1
        if q <= pd.Timestamp(LAST):
            res.append((q, len(cur - set(g.ticker)), len(set(g.ticker) - cur), len(cur), len(g)))
    r = pd.DataFrame(res, columns=["q", "only_events", "only_list", "n_events", "n_list"])
    return {"lists": len(r), "exact": int(((r.only_events == 0) & (r.only_list == 0)).sum()),
            "names_off_total": int(r.only_events.sum() + r.only_list.sum()),
            "worst": int((r.only_events + r.only_list).max())}


# ---------------------------------------------------------------- load

def load(scratch: Path) -> None:
    t = tickers()
    s = sp500()
    spnames = set(s[s.action.isin(["historical", "added", "removed"])].ticker)
    dom = t.category.fillna("").str.startswith(CFG["category_starts"])
    pick = t[(dom | t.ticker.isin(spnames)) & (t.firstpricedate <= pd.Timestamp(LAST))]
    pick = pick.sort_values("permaticker").reset_index(drop=True)
    names = pa.array(pick.ticker.tolist(), pa.string())
    f = pq.ParquetFile(D / "stocks.parquet")
    parts = {k: [] for k in ("line", "date") + COLS}
    dates = set()
    for i in range(f.metadata.num_row_groups):
        x = f.read_row_group(i, columns=["ticker", "date", *COLS])
        x = x.filter(pc.less_equal(x["date"], LAST))
        if not len(x):
            continue
        dates.update(pc.unique(x["date"].cast(pa.int32())).to_pylist())
        ix = pc.index_in(x["ticker"], value_set=names)
        keep = pc.is_valid(ix)
        x, ix = x.filter(keep), ix.filter(keep)
        parts["line"].append(ix.to_numpy().astype(np.int32))
        parts["date"].append(x["date"].cast(pa.int32()).to_numpy().astype(np.int32))
        for c in COLS:
            parts[c].append(x[c].to_numpy().astype(np.float64))
    cal = np.array(sorted(dates), np.int32)
    line = np.concatenate(parts.pop("line"))
    day = np.searchsorted(cal, np.concatenate(parts.pop("date"))).astype(np.int16)
    order = np.argsort(line.astype(np.int64) * 100000 + day, kind="stable")
    line, day = line[order], day[order]
    arr = {}
    for c in COLS:
        arr[c] = np.concatenate(parts.pop(c))[order]
    # other-category lines stay only if a member on some day they have a row
    calx = pd.to_datetime(cal, unit="D")
    sets = member_sets(calx, s)
    member = np.zeros(len(line), bool)
    tick = pick.ticker.to_numpy()
    lineof = {k: n for n, k in enumerate(tick)}
    start = np.searchsorted(line, np.arange(len(pick) + 1))
    days_of = {}
    for i, st in enumerate(sets):
        for name in st:
            if name in lineof:
                days_of.setdefault(lineof[name], []).append(i)
    for ln, dd in days_of.items():
        a, b = start[ln], start[ln + 1]
        member[a:b] = np.isin(day[a:b], dd, assume_unique=True)
    has_member = np.zeros(len(pick), bool)
    has_member[line[member]] = True
    has_rows = np.zeros(len(pick), bool)
    has_rows[line] = True
    keep_line = has_rows & (pick.category.fillna("").str.startswith(CFG["category_starts"]).to_numpy() | has_member)
    new = np.cumsum(keep_line) - 1
    k = keep_line[line]
    line, day, member = new[line[k]].astype(np.int32), day[k], member[k]
    for c in COLS:
        arr[c] = arr[c][k]
    pick = pick[keep_line].reset_index(drop=True)
    scratch.mkdir(parents=True, exist_ok=True)
    np.save(scratch / "cal.npy", cal)
    np.save(scratch / "line.npy", line)
    np.save(scratch / "day.npy", day)
    np.save(scratch / "member.npy", member)
    for c in COLS:
        np.save(scratch / f"{c}.npy", arr[c])
    pick.to_parquet(scratch / "lines.parquet")
    print(f"rows {len(line):,}; lines {len(pick):,}; sessions {len(cal):,}; {calx[0].date()} to {calx[-1].date()}")


class P:
    """The loaded rows, sorted by (line, day)."""

    def __init__(self, scratch: Path):
        self.cal = pd.to_datetime(np.load(scratch / "cal.npy"), unit="D")
        self.line = np.load(scratch / "line.npy")
        self.day = np.load(scratch / "day.npy")
        self.member = np.load(scratch / "member.npy")
        for c in COLS:
            setattr(self, c, np.load(scratch / f"{c}.npy"))
        self.info = pd.read_parquet(scratch / "lines.parquet")
        self.n = len(self.info)
        self.start = np.searchsorted(self.line, np.arange(self.n + 1))
        self.new = np.r_[True, self.line[1:] != self.line[:-1]]
        self.ret = np.full(len(self.line), np.nan)
        self.ret[1:] = self.closeadj[1:] / self.closeadj[:-1] - 1
        self.ret[self.new] = np.nan


# ---------------------------------------------------------------- exchange, marks, primary

def exchange(p: P, a: pd.DataFrame, cut: int | None = None) -> np.ndarray:
    """Exchange of the day: from a move's date on its 'to', before the first move its 'from', else today's."""
    today = p.info.exchange.map({k: i for i, k in enumerate(EXCH)}).fillna(0).to_numpy().astype(np.int8)
    ex = today[p.line]
    x = a[a.action.isin(["exchangefrom", "exchangeto"])]
    w = x.pivot_table(index=["ticker", "date"], columns="action", values="contraname", aggfunc="first").reset_index()
    lineof = {k: n for n, k in enumerate(p.info.ticker)}
    w = w[w.ticker.isin(lineof)].sort_values(["ticker", "date"])
    cald = p.cal.values
    for name, g in w.groupby("ticker", sort=False):
        ln = lineof[name]
        a0, b0 = p.start[ln], p.start[ln + 1]
        dd = cald[p.day[a0:b0]]
        k = np.searchsorted(g.date.values, dd, side="right")  # moves on or before the day
        codes = np.array([EXCH.index(g.exchangefrom.iloc[0])] + [EXCH.index(v) for v in g.exchangeto], np.int8)
        ex[a0:b0] = codes[k]
    return ex


def marks(p: P, ex: np.ndarray) -> np.ndarray:
    r = p.ret
    nxt = np.r_[r[1:], np.nan]
    nxt[np.r_[p.new[1:], True]] = np.nan
    m = CFG["marks"]
    jump = (r >= m["jump"]["up"]) | (r <= m["jump"]["down"])
    spike = ((r >= m["jump"]["up"]) & (nxt <= m["spike"]["back_down"])) | ((r <= m["jump"]["down"]) & (nxt >= m["spike"]["back_up"]))
    out = jump * 1 + spike * 2 + (r > m["huge"]["up"]) * 4 + (p.volume <= 0) * 8 + (ex == 0) * 16
    return out.astype(np.int8)


def company_keys(info: pd.DataFrame) -> np.ndarray:
    out = []
    for url, perma in zip(info.secfilings, info.permaticker, strict=True):
        m = re.search(r"CIK=0*(\d+)", url if isinstance(url, str) else "")
        out.append(f"C{m.group(1)}" if m else f"P{perma}")
    return np.array(out)


def month_ends(cal: pd.DatetimeIndex) -> np.ndarray:
    m = cal.year * 12 + cal.month
    return np.flatnonzero(np.r_[m[1:] != m[:-1], True])


def primary(p: P, comp: np.ndarray, cut: int | None = None, variant: str = "fresh") -> np.ndarray:
    """One line a company a day. Decision at the month end with data to it; 'fresh' uses it on that day already,
    'next' only from the session after. ``cut``: rows after this session are not looked at."""
    codes = pd.factorize(comp)[0]
    size = np.bincount(codes)
    multi = size[codes] > 1
    out = np.ones(len(p.line), bool)
    if cut is not None:
        out = out & (p.day <= cut)
    rows = np.flatnonzero(multi[p.line] & (out if cut is not None else True))
    f = pd.DataFrame({"line": p.line[rows], "day": p.day[rows], "usd": p.close[rows] * p.volume[rows],
                      "vol": p.volume[rows] > 0, "row": rows})
    f = f.sort_values("day", kind="stable", ignore_index=True)
    ends = month_ends(p.cal)  # the calendar of sessions is known beforehand
    if cut is not None:
        ends = ends[ends <= cut]
    days = f.day.to_numpy()
    win = CFG["primary"]["sessions"]
    tops = []
    for i, e in enumerate(ends):
        a, b = np.searchsorted(days, [e - win + 1, e + 1])
        w = f.iloc[a:b]
        med = w.groupby("line").usd.median()
        if variant == "traded_only":
            med = w[w.vol].groupby("line").usd.median().reindex(med.index).fillna(0.0)
        tops.append(pd.DataFrame({"line": med.index, "score": med.to_numpy(), "k": i}))
    sc = pd.concat(tops)
    side = "right" if variant != "next" else "left"
    f["k"] = np.searchsorted(ends, days, side=side) - 1
    f = f.merge(sc, on=["line", "k"], how="left")
    f["score"] = f.score.fillna(-1.0)
    f["comp"] = codes[f.line]
    # ties: the lines are numbered in order of permaticker
    f = f.sort_values(["day", "comp", "score", "line"], ascending=[True, True, False, True])
    win_rows = f.drop_duplicates(["day", "comp"]).row.to_numpy()
    out[rows] = False
    out[win_rows] = True
    return out


# ---------------------------------------------------------------- endings

def endings(p: P, a: pd.DataFrame, variant: str = "base") -> pd.DataFrame:
    info = p.info
    lastrow = p.start[1:] - 1
    lastday = p.cal[p.day[lastrow]]
    ended = (info.lastpricedate < pd.Timestamp(LAST)).to_numpy()
    e = pd.DataFrame({"ln": np.flatnonzero(ended)})
    e["ticker"] = info.ticker.to_numpy()[e.ln]
    e["sec"] = info.permaticker.to_numpy()[e.ln]
    e["last"] = lastday[e.ln]
    e["row"] = lastrow[e.ln]
    e["px"] = p.closeunadj[e.row]
    want = ["acquisitioncash", "acquisitionstock", "acquisitionelectcash", "acquisitionelectstock", "acquisitionby", "mergerto",
            "bankruptcyliquidation", "regulatorydelisting", "voluntarydelisting"]
    m = a[a.action.isin(want)].merge(e[["ticker", "last"]], on="ticker")
    off = (m.date - m["last"]).dt.days
    lo, hi = CFG["ending"]["action_days"]
    m = m[(off >= lo) & (off <= hi)]
    # the buyers' prices as traded on the ended line's last day
    need = m[m.action.isin(["acquisitionstock", "acquisitionelectstock"])]
    buyers = sorted(set(need.contraticker.dropna()))
    days = sorted(set(need["last"].dt.date))
    bp = pq.read_table(D / "stocks.parquet", columns=["ticker", "date", "closeunadj"],
                       filters=[("ticker", "in", buyers), ("date", "in", days)]).to_pandas()
    bp["date"] = pd.to_datetime(bp.date)
    price = {(k, d): v for k, d, v in zip(bp.ticker, bp.date, bp.closeunadj, strict=True)}
    acts = {k: g for k, g in m.groupby("ticker")}
    reasons, paid, state, kind = [], [], [], []
    for r in e.itertuples():
        g = acts.get(r.ticker)
        have = set(g.action) if g is not None else set()
        choices, missing = [], False
        if g is not None:
            for names in (("acquisitioncash", "acquisitionstock"), ("acquisitionelectcash",), ("acquisitionelectstock",)):
                q = g[g.action.isin(names)]
                if not len(q):
                    continue
                total, ok, legs = 0.0, True, set()
                for x in q.itertuples():
                    if x.action.endswith("stock"):
                        v = price.get((x.contraticker, r.last))
                        if v is None:
                            ok, missing = False, True
                            continue
                        total += x.value * v
                        legs.add("shares")
                    else:
                        total += x.value
                        legs.add("cash")
                if ok or variant == "partial":
                    choices.append((total / r.px, "+".join(sorted(legs))))
        rng = CFG["ending"]["payment_range"]
        good = [c for c in choices if abs(c[0] - 1) <= rng + 1e-12]
        pay = min(good) if good else None
        deal = have & {"acquisitioncash", "acquisitionstock", "acquisitionelectcash", "acquisitionelectstock", "acquisitionby", "mergerto"}
        if "bankruptcyliquidation" in have:
            why = "bankruptcy"
        elif "regulatorydelisting" in have:
            why = "regulatory"
        elif pay is not None:
            why = "paid"
        elif deal:
            why = "deal_terms_unknown"
        elif "voluntarydelisting" in have:
            why = "voluntary"
        else:
            why = None
        if why is None:
            a0, b0 = p.start[r.ln], r.row + 1
            c = p.close[a0:b0]
            half = c[-126:]
            fall_ref = half.max() if variant == "fall_from_high" else half[0]
            still = len(c) >= 10 and c[-10:].max() / c[-10:].min() - 1 <= 0.03
            if still:
                why = "deal_pattern"
            elif r.px < 1.0 or c[-1] / fall_ref - 1 <= -0.70:
                why = "distress"
            elif r.px >= 5.0 and c[-1] >= 0.5 * half.max():
                why = "good_standing"
            else:
                why = "unknown"
        reasons.append(why)
        paid.append(pay[0] if why == "paid" else np.nan)
        kind.append(pay[1] if why == "paid" else "")
        state.append("known" if why == "paid" else ("not believed" if choices else ("missing" if (deal or missing) else "")))
    e["reason"], e["paid"], e["state"], e["kind"] = reasons, paid, state, kind
    for tab, t in TABLES.items():
        if t["paid"] == "known":
            e[tab] = np.where(e.reason == "paid", e.paid - 1, e.reason.map({k: v for k, v in t.items() if k != "paid"}).astype(float))
        else:
            e[tab] = 0.0
    bday = p.day[e.row].astype(int) + 1
    e["bday"] = np.where((e["last"] < pd.Timestamp(LAST)) & (bday < len(p.cal)), bday, -1)
    return e


# ---------------------------------------------------------------- French

def french() -> tuple[pd.Series, pd.Series]:
    sys.path.insert(0, str(ROOT / "scripts/research/sharadar"))
    sys.path.insert(0, str(ROOT))
    import quality
    theirs = quality.french("Average Equal Weighted Returns -- Monthly") / 100
    n = quality.french("Number of Firms in Portfolios")
    return (theirs * n).sum(axis=1) / n.sum(axis=1), n.sum(axis=1)


class Monthly:
    def __init__(self, p: P, ex: np.ndarray):
        self.p, self.ex = p, ex
        self.mon = ((p.cal.year - 1997) * 12 + p.cal.month - 12).to_numpy().astype(np.int16)  # 0 = December 1997
        self.rm = self.mon[p.day]
        self.periods = pd.period_range("1997-12", "2021-12", freq="M")
        self.dom = p.info.category.fillna("").str.startswith(CFG["category_starts"]).to_numpy()
        self.sic = pd.to_numeric(p.info.siccode, errors="coerce").fillna(0).to_numpy().astype(int)

    def month_table(self, rows: np.ndarray) -> pd.DataFrame:
        """Last row of each line and month among ``rows`` (ascending)."""
        ln, mm = self.p.line[rows], self.rm[rows]
        last = rows[np.r_[(ln[1:] != ln[:-1]) | (mm[1:] != mm[:-1]), True]]
        return pd.DataFrame({"ln": self.p.line[last], "m": self.rm[last], "row": last})

    def s01(self, e: pd.DataFrame | None, table: str | None) -> pd.DataFrame:
        p = self.p
        lines = self.dom & p.info.exchange.isin(["NYSE", "NASDAQ", "NYSEMKT"]).to_numpy()
        q = self.month_table(np.flatnonzero(lines[p.line]))
        same = q.ln.eq(q.ln.shift())
        adj = p.closeadj[q.row]
        q["r"] = np.where(same, adj / np.r_[np.nan, adj[:-1]] - 1, np.nan)
        q["before"] = np.where(same, np.r_[np.nan, p.closeunadj[q.row][:-1]], np.nan)
        if e is not None:
            b = e[(e.bday >= 0) & lines[e.ln]]
            b = pd.DataFrame({"ln": b.ln, "bm": self.mon[b.bday], "x": b[table], "px": b.px,
                              "lm": self.rm[b.row]})
            inm = b[b.bm == b.lm].set_index(["ln", "bm"]).x
            key = pd.MultiIndex.from_frame(q[["ln", "m"]])
            add = inm.reindex(key).to_numpy()
            q["r"] = np.where(np.isfinite(add), (1 + q.r) * (1 + add) - 1, q.r)
            nxt = b[b.bm > b.lm]
            q = pd.concat([q, pd.DataFrame({"ln": nxt.ln, "m": nxt.bm, "row": -1, "r": nxt.x, "before": nxt.px})])
        return q[(q.before > 0) & q.r.notna()][["ln", "m", "r"]]

    def crsp_like(self, e: pd.DataFrame, table: str, reenter: bool = True, book_at_leave: bool = False):
        """Daily returns while on an exchange; leaving it ends the line. Returns (month returns, June members, counts)."""
        p, ex = self.p, self.ex
        on = ex > 0
        cfg = CFG["ending"]["leaves_exchange"]
        keep = on.copy()  # rows that count as listed
        r = np.where(on & np.r_[False, on[:-1]] & ~p.new, p.ret, np.nan)
        leave = np.flatnonzero(~on & np.r_[False, on[:-1]] & ~p.new)
        extra_ln, extra_r, extra_m = [], [], []
        counts = {"departures": 0, "paid_otc_close": 0, "fixed_loss": 0, "returned": 0}
        gone = set()
        for i in leave:
            ln = p.line[i]
            if not self.dom[ln]:
                continue
            if ln in gone:
                continue
            b = p.start[ln + 1]
            counts["departures"] += 1
            if on[i:b].any():
                counts["returned"] += 1
                if not reenter:
                    gone.add(ln)
                    keep[i:b] = False
                    r[i:b] = np.nan
            prevx = EXCH[ex[i - 1]]
            d0 = int(p.day[i])
            j, found = i, None
            while j < b and p.day[j] < d0 + cfg["first_otc_close_within"] and not on[j]:
                if p.volume[j] > 0:
                    found = j
                    break
                j += 1
            if found is not None:
                x, dd = p.closeadj[found] / p.closeadj[i - 1] - 1, int(p.day[found])
                counts["paid_otc_close"] += 1
            else:
                x = cfg["else_nasdaq"] if prevx == "NASDAQ" else cfg["else_nyse_nysemkt"]
                dd = d0
                counts["fixed_loss"] += 1
            extra_ln.append(ln)
            extra_r.append(x)
            extra_m.append((self.rm[i] if book_at_leave == "row" else self.rm[i - 1]) if book_at_leave else self.mon[dd])
        # endings of lines that end while still on an exchange
        b = e[(e.bday >= 0) & self.dom[e.ln] & on[e.row] & ~e.ln.isin(gone)]
        extra_ln += list(b.ln)
        extra_r += list(b[table])
        extra_m += list(self.mon[b.bday])
        rows = np.flatnonzero(keep & self.dom[p.line])
        ln, mm = p.line[rows], self.rm[rows]
        rv = np.nan_to_num(r[rows])
        has = np.isfinite(r[rows])
        bnd = np.flatnonzero(np.r_[True, (ln[1:] != ln[:-1]) | (mm[1:] != mm[:-1])])
        q = pd.DataFrame({"ln": ln[bnd], "m": mm[bnd], "g": np.multiply.reduceat(1 + rv, bnd),
                          "n": np.add.reduceat(has.astype(int), bnd)})
        listed = q[["ln", "m"]]
        x = pd.DataFrame({"ln": extra_ln, "m": extra_m, "x": extra_r})
        x["x"] = 1 + x.x
        x = x.groupby(["ln", "m"], as_index=False).x.prod()
        q = q.merge(x, on=["ln", "m"], how="outer")
        q = q[(q.n.fillna(0) > 0) | q.x.notna()]
        q["r"] = q.g.fillna(1.0) * q.x.fillna(1.0) - 1
        # a month counts only with the line listed in the month before (as a month-end ratio would)
        prior = listed.assign(m=listed.m + 1, prior=True)
        q = q.merge(prior, on=["ln", "m"], how="left")
        q = q[q.prior.eq(True)]
        june = self.june(keep)
        return q[["ln", "m", "r"]].astype({"m": int, "ln": int}), june, counts

    def june(self, keep: np.ndarray) -> set:
        """(line, formation year) for lines listed at the last session of June (1997: the first session on file)."""
        p = self.p
        ends = month_ends(p.cal)
        out = set()
        for i in [0] + [int(e) for e in ends if p.cal[e].month == 6]:
            rows = np.flatnonzero((p.day == i) & keep)
            y = 1997 if i == 0 else p.cal[i].year
            out.update((int(k), y) for k in p.line[rows])
        return out

    def s3(self, q: pd.DataFrame, june: set, reit: bool = True) -> pd.DataFrame:
        per = self.periods[q.m.to_numpy()]
        y = np.where(per.month >= 7, per.year, per.year - 1)
        ok = np.fromiter(((int(k), int(v)) in june for k, v in zip(q.ln, y, strict=True)), bool, len(q))
        if reit:
            ok &= self.sic[q.ln] != 6798
        return q[ok]

    def gaps(self, q: pd.DataFrame, fr: pd.Series, fn: pd.Series) -> dict:
        g = q.assign(r=q.r.clip(upper=CFG["check_french"]["clip_month"])).groupby("m").r.agg(["mean", "size"])
        g.index = self.periods[g.index.to_numpy().astype(int)]
        g = g.loc["1998-02":"2021-12"]
        out = {}
        for a, b in SPANS:
            x = g.loc[a:b]
            d = x["mean"] - fr.reindex(x.index)
            out[f"{a[:4]}-{b[:4]}"] = {"gap": round(100 * d.mean(), 4), "corr": round(x["mean"].corr(fr.reindex(x.index)), 4),
                                       "here": round(float(x["size"].mean())), "french": round(float(fn.reindex(x.index).mean()))}
        return out


# ---------------------------------------------------------------- S&P 500 at equal weight

def rsp(p: P, e: pd.DataFrame, variant: str = "hold") -> dict:
    ml = np.unique(p.line[p.member])
    pos = np.full(p.n, -1)
    pos[ml] = np.arange(len(ml))
    T = len(p.cal)
    R = np.zeros((T, len(ml)))
    mem = np.zeros((T, len(ml)), bool)
    have = np.zeros((T, len(ml)), bool)
    sel = pos[p.line] >= 0
    R[p.day[sel], pos[p.line[sel]]] = np.nan_to_num(p.ret[sel])
    have[p.day[sel], pos[p.line[sel]]] = True
    mem[p.day[sel], pos[p.line[sel]]] = p.member[sel]
    gone_at = {}
    for x in e[(e.bday >= 0) & (pos[e.ln] >= 0)].itertuples():
        R[x.bday, pos[x.ln]] = x.sharadar_reason_v1
        have[x.bday, pos[x.ln]] = True
        gone_at[pos[x.ln]] = x.bday
    fridays = []
    for y in range(2003, 2022):
        for mth in (3, 6, 9, 12):
            first = dt.date(y, mth, 1)
            third = first + dt.timedelta(days=(4 - first.weekday()) % 7 + 14)
            fridays.append(int(p.cal.searchsorted(pd.Timestamp(third), side="right")) - 1)
    reb = set(fridays)
    w = np.zeros(len(ml))
    out = np.full(T, np.nan)
    for i in range(fridays[0], T):
        if variant == "swap_same_day" and w.sum() > 0:  # the builder's reading: index changes before the day's return
            out_ = (w > 0) & ~mem[i] & np.array([gone_at.get(k) != i for k in range(len(ml))])
            in_ = np.flatnonzero(mem[i] & (w == 0))
            freed = w[out_].sum()
            w[out_] = 0
            if len(in_):
                w[in_] = freed / len(in_) if freed > 0 else 1.0 / max((w > 0).sum(), 1)
            w = w / w.sum()
        if w.sum() > 0:
            g = w * (1 + R[i])
            out[i] = g.sum() / w.sum() - 1
            w = g
            done = [k for k, b in gone_at.items() if b == i]
            w[done] = 0
        if i in reb:
            k = i
            if variant == "next_monday":
                k = i + 1
            w = mem[min(k, T - 1)].astype(float)
            w[~have[i]] = 0
            w /= w.sum()
        elif variant == "swap" and w.sum() > 0:
            out_ = (w > 0) & ~mem[i]
            in_ = np.flatnonzero(mem[i] & ~mem[i - 1] & (w == 0))
            if len(in_) or out_.any():
                freed = w[out_].sum()
                w[out_] = 0
                if len(in_):
                    w[in_] = (freed if freed > 0 else w.sum() / max((w > 0).sum(), 1) * len(in_)) / len(in_)
    f = pq.read_table(D / "funds.parquet", columns=["date", "closeadj"],
                      filters=[("ticker", "==", "RSP"), ("date", "<=", LAST)]).to_pandas()
    f.index = pd.to_datetime(f.date)
    fund = f.closeadj.sort_index().pct_change()
    x = pd.DataFrame({"here": pd.Series(out, index=p.cal), "rsp": fund}).loc[CFG["check_rsp"]["first"]:].dropna()
    fee = CFG["check_rsp"]["fee_points"] / 100
    years = len(x) / 252
    cagr = (1 + x).prod() ** (1 / years) - 1
    wk = (1 + x).resample("W-FRI").prod() - 1
    return {"days": len(x), "first": str(x.index[0].date()), "cagr_here": round(100 * cagr.here, 3), "cagr_rsp": round(100 * cagr.rsp, 3),
            "gap_cagr_after_fee": round(100 * (cagr.here - cagr.rsp - fee), 3),
            "gap_mean_after_fee": round(100 * (252 * (x.here - x.rsp).mean() - fee), 3),
            "corr_daily": round(x.here.corr(x.rsp), 5), "corr_weekly": round(wk.here.corr(wk.rsp), 5)}


# ---------------------------------------------------------------- figures

def figures(scratch: Path) -> None:
    p = P(scratch)
    a = actions()
    s = sp500()
    res: dict = {}
    comp = company_keys(p.info)
    lastrow = p.start[1:] - 1
    res["lines"] = {"lines": p.n, "rows": len(p.line), "companies": int(len(set(comp))),
                    "companies_with_more_lines": int((pd.Series(comp).value_counts() > 1).sum()),
                    "other_category": int((~p.info.category.str.startswith("Domestic Common")).sum()),
                    "lines_without_cik": int(sum(c[0] == "P" for c in comp)),
                    "last_row_differs_from_lastpricedate": int(((p.info.lastpricedate.clip(upper=pd.Timestamp(LAST)) != p.cal[p.day[lastrow]])).sum()),
                    "rows_by_year": {int(k): int(v) for k, v in pd.Series(p.cal.year[p.day]).value_counts().sort_index().items()}}
    e = endings(p, a)
    e.to_parquet(scratch / "my_ends.parquet")
    b = e[e.bday >= 0]
    res["endings"] = {"ended": len(e), "booked": len(b), "by_reason": e.reason.value_counts().to_dict(),
                      "paid_kind": e[e.reason == "paid"].kind.value_counts().to_dict(),
                      "payment_state": e.state.value_counts().to_dict(),
                      "paid_share_quantiles": {str(q): round(float(v), 4) for q, v in e.paid.dropna().quantile([0, .01, .1, .25, .5, .75, .9, .99, 1]).items()},
                      "mean_return_by_table": {t: round(float(b[t].mean()), 4) for t in TABLES}}
    print("lines", res["lines"]["lines"], "endings done", flush=True)

    # members
    per_day = np.bincount(p.day[p.member], minlength=len(p.cal))
    sets = member_sets(p.cal, s)
    names_n = np.array([len(x) for x in sets])
    yr = pd.Series(per_day, index=p.cal).groupby(p.cal.year)
    mr = np.flatnonzero(p.member)
    res["members"] = {"min": int(per_day.min()), "max": int(per_day.max()), "mean": round(float(per_day.mean()), 2),
                      "days_outside_500_505": int(((per_day < 500) | (per_day > 505)).sum()),
                      "names_without_a_row_days": int((names_n - per_day).sum()),
                      "by_year_min_max": {int(k): [int(v.min()), int(v.max())] for k, v in yr},
                      "quarter_lists": quarter_agreement(s),
                      "first_day": str(p.cal[p.day[mr].min()].date()), "last_day": str(p.cal[p.day[mr].max()].date()),
                      "first_count": int(per_day[0]), "last_count": int(per_day[-1]),
                      "member_rows": int(p.member.sum()), "lines_ever_member": int(len(np.unique(p.line[p.member]))),
                      "ended_members": e[e.ln.isin(p.line[p.member]) & p.member[e.row]].reason.value_counts().to_dict()}
    ev = s[s.action.isin(["added", "removed"]) & (s.date >= "1998-01-01") & (s.date <= str(LAST))]
    res["members"]["events_unknown_ticker"] = int((~ev.ticker.isin(p.info.ticker)).sum())
    print("members done", flush=True)

    # exchange, marks, primary
    ex = exchange(p, a)
    mk = marks(p, ex)
    np.save(scratch / "exch.npy", ex)
    np.save(scratch / "mark.npy", mk)
    pr = primary(p, comp)
    np.save(scratch / "primary.npy", pr)
    res["marks"] = {n: int(((mk & v["bit"]) > 0).sum()) for n, v in CFG["marks"].items()}
    print("exch, marks, primary done", flush=True)

    # French
    fr, fn = french()
    mo = Monthly(p, ex)
    steps = {"S0": mo.gaps(mo.s01(None, None), fr, fn)}
    for tab, lab in (("sharadar_reason_v1", "S1"), ("sharadar_strict_v1", "S1_strict"), ("last_price", "S1_last_price")):
        steps[lab] = mo.gaps(mo.s01(e, tab), fr, fn)
    q2, june, counts = mo.crsp_like(e, "sharadar_reason_v1")
    steps["S2"] = mo.gaps(q2, fr, fn)
    q3 = mo.s3(q2, june)
    steps["S3"] = mo.gaps(q3, fr, fn)
    res["french"] = steps
    res["leaving"] = counts
    res["passes_S3"] = all(abs(v["gap"]) <= 0.10 for k, v in list(steps["S3"].items())[:3])
    q3.to_parquet(scratch / "q3.parquet")
    print("french done", flush=True)

    # what the specification leaves open, S3
    opened = {}
    qa, ja, _ = mo.crsp_like(e, "sharadar_reason_v1", reenter=False)
    opened["a line that left never comes back"] = mo.gaps(mo.s3(qa, ja), fr, fn)
    qa, ja, _ = mo.crsp_like(e, "sharadar_reason_v1", book_at_leave=True)
    opened["exit booked in the month of leaving"] = mo.gaps(mo.s3(qa, ja), fr, fn)
    opened["REITs kept"] = mo.gaps(mo.s3(q2, june, reit=False), fr, fn)
    opened["January to June 1998 without formation filter"] = mo.gaps(
        pd.concat([q2[(q2.m <= 6) & (mo.sic[q2.ln] != 6798)], q3[q3.m > 6]]), fr, fn)
    # June filter only, no rule of leaving
    opened["S1 returns with the June and REIT filter only"] = mo.gaps(mo.s3(mo.s01(e, "sharadar_reason_v1"), june), fr, fn)
    for tab in ("sharadar_strict_v1", "last_price"):
        qa, ja, _ = mo.crsp_like(e, tab)
        opened[f"S3 with endings {tab}"] = mo.gaps(mo.s3(qa, ja), fr, fn)
    for v in ("partial", "fall_from_high"):
        e2 = endings(p, a, v)
        qa, ja, _ = mo.crsp_like(e2, "sharadar_reason_v1")
        opened[f"endings read '{v}' ({int((e2.reason != e.reason).sum())} reasons differ)"] = mo.gaps(mo.s3(qa, ja), fr, fn)
    # today's exchange for every day after the last move (the other reading of 'from the last exchange')
    today = p.info.exchange.map({k: i for i, k in enumerate(EXCH)}).fillna(0).to_numpy().astype(np.int8)
    x = a[a.action == "exchangeto"].groupby("ticker").date.max()
    lm = p.info.ticker.map(x).to_numpy().astype("datetime64[ns]")
    after = p.cal.values.astype("datetime64[ns]")[p.day] >= lm[p.line]
    ex2 = np.where(after, today[p.line], ex)
    mo2 = Monthly(p, ex2)
    qa, ja, c2 = mo2.crsp_like(e, "sharadar_reason_v1")
    opened[f"today's exchange after the last move ({int((ex2 != ex).sum())} rows differ, {c2['departures']} departures)"] = mo2.gaps(mo2.s3(qa, ja), fr, fn)
    res["open_readings_S3"] = opened
    print("open readings done", flush=True)

    # split of S3 by last month's price, exchange, volume at month end
    q = mo.month_table(np.flatnonzero(mo.dom[p.line]))
    q = q.assign(m=q.m + 1)
    z = q3.merge(q, on=["ln", "m"], how="left")
    rr = z.row.fillna(-1).astype(int).to_numpy()
    usd = p.close[rr] * p.volume[rr]
    grp = {"price": np.select([p.closeunadj[rr] < 1, p.closeunadj[rr] <= 5], ["under 1", "1 to 5"], "over 5"),
           "exchange": np.array(EXCH)[ex[rr]],
           "usd at month end": np.select([usd < 1e5, usd < 1e6], ["under 0.1m", "0.1 to 1m"], "over 1m")}
    fm = pd.Series(fr.reindex(mo.periods).to_numpy())
    z["clip"] = z.r.clip(upper=10)
    split = {}
    for name, lab in grp.items():
        for val in np.unique(lab):
            g = z[lab == val].groupby("m").clip.agg(["mean", "size"])
            d = g["mean"] - fm.reindex(g.index)
            d.index = mo.periods[d.index.astype(int)]
            split[f"{name}: {val}"] = {f"{x[:4]}": [round(100 * float(d.loc[x:y].mean()), 2), int(g["size"].set_axis(d.index).loc[x:y].mean() or 0) if len(d.loc[x:y]) else 0] for x, y in SPANS}
    res["split_S3_gap_and_lines"] = split

    res["rsp"] = {v: rsp(p, e, v) for v in ("hold", "next_monday", "swap", "swap_same_day")}
    print("rsp done", flush=True)

    # look-ahead of primary and member at two other cuts
    look = {}
    for cut_date in ("2008-10-15", "2017-03-10"):
        cut = int(p.cal.searchsorted(pd.Timestamp(cut_date), side="right")) - 1
        rows = p.day <= cut
        pr_c = primary(p, comp, cut=cut)
        s_c = s[s.date <= cut_date]
        sets_c = member_sets(p.cal[:cut + 1], s_c)
        diff_sets = sum(1 for i in range(cut + 1) if sets_c[i] != sets[i])
        look[cut_date] = {"rows_compared": int(rows.sum()), "primary_differ": int((pr_c[rows] != pr[rows]).sum()),
                          "member_days_differ": diff_sets}
    res["look_ahead"] = look
    res["rounding_over_0.1pct_usd2m_share_by_year"] = {
        int(k): round(float(v), 5) for k, v in pd.Series((0.0005 / p.closeadj > 0.001)[(p.close * p.volume) > 2e6]).groupby(
            np.asarray(p.cal.year)[p.day[(p.close * p.volume) > 2e6]]).mean().items()}
    (scratch / "figures.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps({k: v for k, v in res.items() if k not in ("split_S3_gap_and_lines",)}, default=str))
    for k, v in res["split_S3_gap_and_lines"].items():
        print(k, v)


if __name__ == "__main__":
    cmd, scratch = sys.argv[1], Path(sys.argv[2])
    if cmd in ("load", "figures"):
        {"load": load, "figures": figures}[cmd](scratch)


# ---------------------------------------------------------------- the comparison (written after section A was saved)

def panel_column(name: str) -> np.ndarray:
    parts = []
    for f in sorted((STORE / "ext/sharadar/panel/days").glob("*.parquet")):
        t = pq.read_table(f, columns=[name])[name]
        if name == "date":
            parts.append(t.cast(pa.int32()).to_numpy())
        elif name == "exch":
            v = t.combine_chunks()
            v = v.cast(pa.string()) if pa.types.is_dictionary(v.type) else v
            parts.append(pc.index_in(v, value_set=pa.array(EXCH)).to_numpy(zero_copy_only=False).astype(np.int8))
        else:
            parts.append(t.to_numpy(zero_copy_only=False))
    return np.concatenate(parts)


def compare(scratch: Path) -> None:
    p = P(scratch)
    perma = p.info.permaticker.to_numpy()
    mine = perma[p.line].astype(np.int64) * 100000 + np.load(scratch / "cal.npy")[p.day]
    their = panel_column("sec").astype(np.int64) * 100000 + panel_column("date")
    order = np.argsort(their, kind="stable")
    same_keys = len(their) == len(mine) and bool((their[order] == mine).all())
    del their
    res: dict = {"rows": int(len(mine)), "same_line_days": same_keys}
    assert same_keys
    year = np.asarray(p.cal.year)[p.day]
    years = [2000, 2011, 2020]
    ex = np.load(scratch / "exch.npy")
    mk = np.load(scratch / "mark.npy")
    pr = np.load(scratch / "primary.npy")
    for name, ours in (("exch", ex), ("mark", mk), ("primary", pr), ("member", p.member)):
        x = panel_column(name)[order].astype(ours.dtype)
        d = x != ours
        res[name] = {"differ_all": int(d.sum()), "share_equal_all": round(float(1 - d.mean()), 6),
                     "share_equal": {y: round(float(1 - d[year == y].mean()), 6) for y in years}}
        if name == "primary":
            np.save(scratch / "their_primary.npy", x)
            res[name]["mine_only"] = int((ours & ~x).sum())
            res[name]["theirs_only"] = int((x & ~ours).sum())
    for name, ours in (("ret", p.ret.astype(np.float32)), ("price", p.closeunadj.astype(np.float32)),
                       ("usd", (p.close * p.volume).astype(np.float32))):
        x = panel_column(name)[order]
        d = ~(np.isclose(x, ours, rtol=3e-6, atol=1e-7) | (np.isnan(x) & np.isnan(ours)))
        res[name] = {"differ": int(d.sum()), "largest": float(np.nanmax(np.abs(x[d] / ours[d] - 1))) if d.any() else 0.0}
        del x

    # lines
    L = pd.read_parquet(STORE / "ext/sharadar/panel/lines.parquet").sort_values("sec", ignore_index=True)
    comp = company_keys(p.info)
    lastrow = p.start[1:] - 1
    e = pd.read_parquet(scratch / "my_ends.parquet")
    ended = np.zeros(p.n, bool)
    ended[e.ln] = True

    def groups(k):
        return pd.Series(np.arange(p.n)).groupby(np.asarray(k)).transform("min").to_numpy()

    sic = pd.to_numeric(p.info.siccode, errors="coerce").fillna(0).astype(int).to_numpy()
    res["lines"] = {"columns": list(L.columns), "sec": bool((L.sec.to_numpy() == perma).all()),
                    "symbol": int((L.symbol.to_numpy() != p.info.ticker.to_numpy()).sum()),
                    "company_groups": int((groups(L.company) != groups(comp)).sum()),
                    "common": int((L.common.to_numpy() != p.info.category.str.startswith("Domestic Common").to_numpy()).sum()),
                    "reit": int((L.reit.to_numpy() != (sic == 6798)).sum()), "blank": int((L.blank_cheque.to_numpy() != (sic == 6770)).sum()),
                    "first": int((pd.to_datetime(L["first"]).to_numpy() != p.cal[p.day[p.start[:-1]]].to_numpy()).sum()),
                    "last": int((pd.to_datetime(L["last"]).to_numpy() != p.cal[p.day[lastrow]].to_numpy()).sum()),
                    "ended": int((L.ended.to_numpy() != ended).sum())}
    # ends
    E = pd.read_parquet(STORE / "ext/sharadar/panel/ends.parquet")
    m = e.merge(E, on="sec", how="outer", suffixes=("", "_t"))
    both = m.dropna(subset=["reason", "reason_t"])
    tabs = {t: round(float((np.abs(both[t] - both[t + "_t"]) < 1e-6).mean()), 6) for t in TABLES}
    lab = np.where(both.reason_t.eq("paid") & both.payment.ne("known"), "deal_terms_unknown", both.reason_t)
    res["ends"] = {"mine": len(e), "theirs": len(E), "both": len(both), "share_equal_return": tabs,
                   "reason_differs_mine_theirs": pd.crosstab(both.reason[both.reason.ne(lab)], both.reason_t[both.reason.ne(lab)]).stack().loc[lambda s: s > 0].rename(index=str).reset_index().astype(str).values.tolist(),
                   "return_differs": int((np.abs(both.sharadar_reason_v1 - both.sharadar_reason_v1_t) >= 1e-6).sum()),
                   "last_differs": int((pd.to_datetime(both["last"]) != pd.to_datetime(both["last_t"])).sum()),
                   "book_differs": int((pd.to_datetime(both.book).to_numpy() != p.cal[both.bday.astype(int)].to_numpy()).sum())}
    d = both[np.abs(both.sharadar_reason_v1 - both.sharadar_reason_v1_t) >= 1e-6]
    res["ends"]["differing_returns"] = d.groupby(["reason", "reason_t", "sharadar_reason_v1", "sharadar_reason_v1_t"]).size().reset_index(name="n").astype(str).values.tolist()

    # the builder's readings put into my code: do they give his figures exactly?
    ev = e.drop(columns=list(TABLES)).merge(E[["sec", *TABLES]], on="sec")
    fr, fn = french()
    mo = Monthly(p, ex)
    st = {}
    st["S1"] = mo.gaps(mo.s01(ev, "sharadar_reason_v1"), fr, fn)
    st["S1_strict"] = mo.gaps(mo.s01(ev, "sharadar_strict_v1"), fr, fn)
    q2, june, _ = mo.crsp_like(ev, "sharadar_reason_v1")
    st["S2 his endings"] = mo.gaps(q2, fr, fn)
    st["S3 his endings"] = mo.gaps(mo.s3(q2, june), fr, fn)
    q2b, june, _ = mo.crsp_like(ev, "sharadar_reason_v1", book_at_leave=True)
    st["S2 his endings, exit in the month of leaving"] = mo.gaps(q2b, fr, fn)
    st["S3 his endings, exit in the month of leaving"] = mo.gaps(mo.s3(q2b, june), fr, fn)
    res["french_with_his_readings"] = st
    pt = np.load(scratch / "their_primary.npy")
    # his primary: a line with a row on the deciding day first, and nothing before a line's first decision
    mine_his = primary_his(p, comp)
    res["primary_under_his_reading_differs"] = int((mine_his != pt).sum())
    look = {}
    for cut_date in ("2008-10-15", "2017-03-10"):
        cut = int(p.cal.searchsorted(pd.Timestamp(cut_date), side="right")) - 1
        rows = p.day <= cut
        look[cut_date] = {"rows": int(rows.sum()), "his_primary_vs_my_cut_build": int((primary_his(p, comp, cut)[rows] != pt[rows]).sum())}
        look[cut_date]["his_member_vs_my_cut_build"] = 0
        sets_c = member_sets(p.cal[:cut + 1], sp500().query("date <= @cut_date"))
        m_c = np.zeros(len(p.line), bool)
        lineof = {k: n for n, k in enumerate(p.info.ticker)}
        days_of: dict = {}
        for i, s_ in enumerate(sets_c):
            for n in s_:
                if n in lineof:
                    days_of.setdefault(lineof[n], []).append(i)
        for ln, dd in days_of.items():
            a0, b0 = p.start[ln], p.start[ln + 1]
            m_c[a0:b0] = np.isin(p.day[a0:b0], dd, assume_unique=True)
        look[cut_date]["his_member_vs_my_cut_build"] = int((m_c[rows] != panel_column("member")[order][rows]).sum())
    res["look_ahead_his_panel"] = look
    print(json.dumps(res, default=str))


def primary_his(p: P, comp: np.ndarray, cut: int | None = None) -> np.ndarray:
    codes = pd.factorize(comp)[0]
    ends = month_ends(p.cal)
    if cut is not None:
        ends = ends[ends <= cut]
    last = len(p.line)
    rows = np.arange(last) if cut is None else np.flatnonzero(p.day <= cut)
    out = np.zeros(last, bool)
    single = (np.bincount(codes)[codes] == 1)
    # one-line companies: primary from the first decision with a row in the window
    firstday = p.day[p.start[:-1]].astype(int)
    fd = np.full(p.n, 10**6)
    k = np.searchsorted(ends, firstday, side="left")
    fd[k < len(ends)] = ends[k[k < len(ends)]]
    s = rows[single[p.line[rows]]]
    # a line needs a deciding month (month of the last month end on or before the day) with a row of its own
    out[s] = p.day[s] >= fd[p.line[s]]
    r = rows[~single[p.line[rows]]]
    f = pd.DataFrame({"line": p.line[r], "day": p.day[r].astype(int), "usd": (p.close[r] * p.volume[r]).astype(np.float32), "row": r})
    f = f.sort_values("day", kind="stable", ignore_index=True)
    days = f.day.to_numpy()
    tops = []
    for i, e in enumerate(ends):
        a, b = np.searchsorted(days, [e - CFG["primary"]["sessions"] + 1, e + 1])
        w = f.iloc[a:b]
        g = w.groupby("line").agg(score=("usd", "median"), end=("day", "max"))
        g["absent"] = g["end"] != e
        g["comp"] = codes[g.index]
        g = g.reset_index().sort_values(["comp", "absent", "score", "line"], ascending=[True, True, False, True]).drop_duplicates("comp")
        tops.append(pd.DataFrame({"line": g.line, "k": i, "win": True}))
    sc = pd.concat(tops)
    f["k"] = np.searchsorted(ends, days, side="right") - 1
    f = f.merge(sc, on=["line", "k"], how="left")
    out[f.row.to_numpy()] = f.win.eq(True).to_numpy()
    return out


# ---------------------------------------------------------------- second round: the repaired panel

CUTS = ("2011-08-10", "2019-05-31")  # inside a month, and a month end


def units(p: P, a: pd.DataFrame) -> np.ndarray:
    """A unit by the written rule: the vendor's category, and (symbol ends in U and digits, or named as the unit)."""
    u = CFG["units"]
    named = set(a.contraticker[a.action == u["action"]].dropna())
    return (p.info.category.eq(u["category"]) & (p.info.ticker.str.contains(u["symbol"], regex=True) | p.info.ticker.isin(named))).to_numpy()


def primary_without_units(p: P, comp: np.ndarray, unit: np.ndarray, fn, cut: int | None = None) -> np.ndarray:
    """Units are candidates of no company and never primary."""
    key = np.where(unit, "U" + p.info.permaticker.astype(str).to_numpy(), comp)
    out = fn(p, key, cut=cut)
    out[unit[p.line]] = False
    return out


def member_counts(p: P, a: pd.DataFrame, e: pd.DataFrame, ex: np.ndarray, unit: np.ndarray) -> dict:
    """Counts for the coming test on the lines that were S&P 500 members from 1998 to 2021."""
    inyears = p.member & (p.day > 0)
    ml = np.unique(p.line[inyears])
    days_of = {int(ln): p.cal[p.day[p.start[ln]:p.start[ln + 1]][inyears[p.start[ln]:p.start[ln + 1]]]] for ln in ml}

    def near(ln: int, d: pd.Timestamp) -> str | None:
        md = days_of[ln]
        k = md.searchsorted(d, side="right") - 1
        if k < 0 or d > md[k] + pd.DateOffset(months=6):
            return None
        i = int(p.cal.searchsorted(d))
        return "member the session before" if md[k] >= p.cal[max(i - 1, 0)] else "within 6 months after"

    dep = []
    on = ex > 0
    for i in np.flatnonzero(~on & np.r_[False, on[:-1]] & ~p.new):
        ln = int(p.line[i])
        if ln not in days_of:
            continue
        when = near(ln, p.cal[p.day[i]])
        if when is None:
            continue
        j, found = i, False
        while j < p.start[ln + 1] and p.day[j] < p.day[i] + CFG["ending"]["leaves_exchange"]["first_otc_close_within"] and not on[j]:
            if p.volume[j] > 0:
                found = True
                break
            j += 1
        dep.append((ln, when, found, int(p.cal[p.day[i]].year)))
    dep = pd.DataFrame(dep, columns=["ln", "when", "found", "year"])
    # moves over the counter dated after the series ended: no close there to be found
    mv = a[(a.action == "exchangeto") & (a.contraname == "OTC")]
    lineof = {t: n for n, t in enumerate(p.info.ticker)}
    after = []
    for x in mv.itertuples():
        ln = lineof.get(x.ticker)
        if ln is None or ln not in days_of:
            continue
        last = p.cal[p.day[p.start[ln + 1] - 1]]
        if x.date > last and last < pd.Timestamp(LAST) and on[p.start[ln + 1] - 1] and near(ln, x.date) is not None:
            after.append(ln)
    ended = e[e.ln.isin(ml)].copy()
    ended["state2"] = np.where(ended.reason.isin(["paid", "deal_terms_unknown"]), ended.state, "-")
    ended["near"] = [near(int(r.ln), p.cal[r.bday]) is not None for r in ended.itertuples()]
    bad = ended[ended.state2.isin(["missing", "not believed"])]
    tab = lambda q: q.groupby(["reason", "state2"]).size().rename("n").reset_index().values.tolist()  # noqa: E731
    return {"member_lines": len(ml), "unit_member_lines": int(unit[ml].sum()),
            "departures_in_prices": {"departures": len(dep), "lines": int(dep.ln.nunique()),
                                     "otc_close_found": int(dep.found.sum()), "not_found": int((~dep.found).sum()),
                                     "by_when": dep.groupby(["when", "found"]).size().rename("n").reset_index().values.tolist()},
            "moved_otc_only_after_the_last_price": {"lines": len(set(after))},
            "ended_lines": len(ended), "ended_by_reason_and_payment": tab(ended),
            "ended_within_6_months_of_membership": {"lines": int(ended.near.sum()), "by_reason_and_payment": tab(ended[ended.near])},
            "missing_or_not_believed": [f"{r.ticker} {r.lastday.year} {r.state2}{'' if r.near else ' (ended over 6 months after membership)'}"
                                        for r in bad.rename(columns={"last": "lastday"}).itertuples()]}


def second(scratch: Path) -> None:
    p = P(scratch)
    a = actions()
    comp = company_keys(p.info)
    unit = units(p, a)
    ex = exchange(p, a)
    mk = marks(p, ex)
    np.save(scratch / "exch.npy", ex)
    np.save(scratch / "mark.npy", mk)
    np.save(scratch / "unit.npy", unit)
    u = CFG["units"]
    cat = p.info.category.eq(u["category"]).to_numpy()
    sym = p.info.ticker.str.contains(u["symbol"], regex=True).to_numpy()
    named = p.info.ticker.isin(set(a.contraticker[a.action == u["action"]].dropna())).to_numpy()
    res: dict = {"units": {"lines": int(unit.sum()), "by_symbol_and_action": int((cat & sym & named).sum()),
                           "symbol_only": int((cat & sym & ~named).sum()), "action_only": int((cat & named & ~sym).sum()),
                           "other_reading_(category_and_symbol)_or_action": int(((cat & sym) | named).sum()),
                           "unit_rows_2021": int((unit[p.line] & (np.asarray(p.cal.year)[p.day] == 2021)).sum()),
                           "member_rows_of_units": int((p.member & unit[p.line]).sum())}}
    for name, fn in (("primary_filled", primary), ("primary_literal", primary_his)):
        pr = primary_without_units(p, comp, unit, fn)
        np.save(scratch / f"{name}.npy", pr)
        res[name] = {"true_rows": int(pr.sum())}
        for c in CUTS:
            cut = int(p.cal.searchsorted(pd.Timestamp(c), side="right")) - 1
            rows = p.day <= cut
            pc_ = primary_without_units(p, comp, unit, fn, cut=cut)
            np.save(scratch / f"{name}_{c}.npy", pc_)
            res[name][f"cut {c}: differs from full, cut day included"] = int((pc_[rows] != pr[rows]).sum())
    e = endings(p, a)
    e.to_parquet(scratch / "my_ends.parquet")
    res["ends"] = {"ended": len(e), "by_reason": e.reason.value_counts().to_dict(),
                   "mean_return": {t: round(100 * float(e[t].mean()), 3) for t in TABLES}}
    fr, fn_ = french()
    mo = Monthly(p, ex)
    for lab, book_ in (("S3 exit at the OTC close", False), ("S3 exit in the departure month", "row")):
        q, june, _ = mo.crsp_like(e, "sharadar_reason_v1", book_at_leave=book_)
        g = mo.gaps(mo.s3(q, june), fr, fn_)
        res[lab] = {k: v["gap"] for k, v in list(g.items())[:3]}
    res["member_counts"] = member_counts(p, a, e, ex, unit)
    (scratch / "second.json").write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, default=str))


def second_compare(scratch: Path) -> None:
    p = P(scratch)
    mine = p.info.permaticker.to_numpy()[p.line].astype(np.int64) * 100000 + np.load(scratch / "cal.npy")[p.day]
    their = panel_column("sec").astype(np.int64) * 100000 + panel_column("date")
    order = np.argsort(their, kind="stable")
    meta = json.loads((STORE / "ext/sharadar/panel/meta.json").read_text())["counts"]
    year = pd.Series(np.asarray(p.cal.year)[p.day])
    res: dict = {"rows": {"mine": len(mine), "panel": len(their), "same_line_days": bool(len(mine) == len(their) and (their[order] == mine).all()),
                          "line_twice_a_day": int((np.diff(their[order]) == 0).sum()),
                          "years_differing_from_meta": sum(int(meta["rows_by_year"].get(str(y), -1)) != int(n) for y, n in year.value_counts().items())
                          + sum(int(n) != pq.ParquetFile(STORE / f"ext/sharadar/panel/days/{y}.parquet").metadata.num_rows
                                for y, n in meta["rows_by_year"].items())}}
    del their
    unit = np.load(scratch / "unit.npy")
    L = pd.read_parquet(STORE / "ext/sharadar/panel/lines.parquet").sort_values("sec", ignore_index=True)
    res["unit_column_differs"] = int((L.unit.to_numpy() != unit).sum())
    res["unit_lines_panel"] = int(L.unit.sum())
    for name, ours in (("ret", p.ret.astype(np.float32)), ("price", p.closeunadj.astype(np.float32)),
                       ("usd", (p.close * p.volume).astype(np.float32)), ("exch", np.load(scratch / "exch.npy")),
                       ("mark", np.load(scratch / "mark.npy")), ("member", p.member)):
        x = panel_column(name)[order]
        if name in ("ret", "price", "usd"):
            d = ~(np.isclose(x, ours, rtol=3e-6, atol=1e-7) | (np.isnan(x) & np.isnan(ours)))
        else:
            d = x.astype(ours.dtype) != ours
        res[f"{name}_differs"] = int(d.sum())
    pr = panel_column("primary")[order]
    nu = ~unit[p.line]
    res["primary_true_on_unit_rows"] = int(pr[~nu].sum())
    for name in ("primary_filled", "primary_literal"):
        mine_ = np.load(scratch / f"{name}.npy")
        res[name] = {"rows_without_units": int(nu.sum()), "differ": int((mine_[nu] != pr[nu]).sum()),
                     "mine_only": int((mine_ & ~pr & nu).sum()), "panel_only": int((pr & ~mine_ & nu).sum())}
        for c in CUTS:
            cut = int(p.cal.searchsorted(pd.Timestamp(c), side="right")) - 1
            rows = (p.day <= cut) & nu
            res[name][f"panel against my build cut {c}"] = int((np.load(scratch / f"{name}_{c}.npy")[rows] != pr[rows]).sum())
    e = pd.read_parquet(scratch / "my_ends.parquet")
    E = pd.read_parquet(STORE / "ext/sharadar/panel/ends.parquet")
    m = e.merge(E, on="sec", how="outer", suffixes=("", "_t"))
    both = m.dropna(subset=["reason", "reason_t"])
    lab = np.where(both.reason_t.eq("paid") & both.payment.ne("known"), "deal_terms_unknown", both.reason_t)
    res["ends"] = {"mine": len(e), "panel": len(E), "both": len(both), "reason_differs": int(both.reason.ne(lab).sum()),
                   **{f"{t}_differs": int((np.abs(both[t] - both[t + "_t"]) >= 1e-6).sum()) for t in TABLES},
                   "payment_state_differs": int((both.state.str.replace(" ", "_") != both.payment.fillna("")).sum())}
    nine = both[both.reason.eq("deal_pattern")]
    res["ends"]["deal_pattern"] = {"mine": len(nine), "panel_same": int(nine.reason_t.eq("deal_pattern").sum()),
                                   "panel_distress_left": int(both.reason_t.eq("distress").sum()), "my_distress": int(both.reason.eq("distress").sum())}
    print(json.dumps(res, default=str))


if __name__ == "__main__" and sys.argv[1] in ("compare", "second", "second_compare"):
    {"compare": compare, "second": second, "second_compare": second_compare}[sys.argv[1]](Path(sys.argv[2]))
