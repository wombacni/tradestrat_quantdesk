# ruff: noqa: E501
"""The checked daily panel of US shares from the bought prices (docs/research/next-level/data/sharadar.md).

Specification: docs/research/center/departments/momentum/notes/momentum-r03_panel_spec.md. Settings:
config/research/sharadar_panel.yaml (thresholds of the ending patterns: config/us_panel.yaml). Only
statistics are printed. Everything daily stays under $QUANTDESK_STORE/ext/sharadar/panel/.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/sharadar/panel.py build | check [--into side]
    ... panel.py swap side

Others read it with `load(columns, start, end)`. A `spike` is known one session after its day
(column `known_on`): never signal or fill on it on the day itself.
"""
from __future__ import annotations

import gc
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import yaml

from quantdesk import exchange_holidays

ROOT = Path(__file__).resolve().parents[3]
CONFIG = ROOT / "config/research/sharadar_panel.yaml"
MODEL = ROOT / "config/us_panel.yaml"
REIT, BLANK = "6798", "6770"                      # SIC codes, named in the specification
PARTS = 5                                        # companies are built in this many portions, for memory
PAID = ["acquisitioncash", "acquisitionstock", "acquisitionelectcash", "acquisitionelectstock"]
NO_TERMS = ["acquisitionby", "mergerto", "spacmerger"]
COLUMNS = ["date", "sec", "ret", "price", "usd", "mark", "member", "primary", "exch", "known_on"]


def config() -> dict:
    cfg = yaml.safe_load(CONFIG.read_text())
    cfg["still"] = yaml.safe_load(MODEL.read_text())["delisting"]
    return cfg


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar"


def folder() -> Path:
    """The panel's folder. A rebuild goes to a side folder (`--into`) and is swapped in when checked."""
    return store() / os.environ.get("SHARADAR_PANEL", "panel")


def load(columns: list[str] | None = None, start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Rows of the panel from `start` to `end` (inclusive); `date` and `sec` always come along.
    Only the asked years are read; nothing after the config's last day is ever handed out."""
    cfg = config()
    first, last = pd.Timestamp(cfg["first"]), pd.Timestamp(cfg["last"])
    start = pd.Timestamp(start) if start else first
    end = pd.Timestamp(end) if end else last
    if end > last or start > last:
        raise ValueError(f"the panel ends on {last.date()}; later days are closed")
    cols = ["date", "sec"] + [c for c in (columns or COLUMNS) if c not in ("date", "sec")]
    parts = []
    for y in range(max(start.year, first.year), end.year + 1):
        f = folder() / "days" / f"{y}.parquet"
        x = pq.read_table(f, columns=cols).to_pandas(date_as_object=False)
        parts.append(x[(x.date >= start) & (x.date <= end)])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=cols)


# ------------------------------------------------------------------------------------- reading
def compact(x: pd.DataFrame) -> pd.DataFrame:
    """From the vendor's columns to what `compute` takes."""
    return pd.DataFrame({"ticker": x.ticker.astype("category"), "date": pd.to_datetime(x.date).astype("datetime64[s]"),
                         "close": x.close.astype("float32"), "closeadj": x.closeadj.astype("float64"),
                         "closeunadj": x.closeunadj.astype("float64"),
                         "usd": (x.close * x.volume).astype("float32"), "traded": x.volume > 0})


def panel_lines(tickers: pd.DataFrame, sp500: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """All lines of the chosen category, and every S&P 500 member of another one."""
    t = tickers[tickers.table == "stocks"].copy()
    common = t.category.fillna("").str.startswith(cfg["category_starts"])
    day = pd.to_datetime(sp500.date)
    ever = set(sp500.ticker[(day >= pd.Timestamp(cfg["first"])) & (day <= pd.Timestamp(cfg["last"]))
                            & sp500.action.isin(["historical", "added", "removed"])])
    t["common"] = common
    return t[common | t.ticker.isin(ever)]


def company_of(lines: pd.DataFrame) -> np.ndarray:
    """Lines with the same CIK are one company, else each its own."""
    cik = lines.secfilings.astype(str).str.extract(r"CIK=0*(\d+)")[0]
    return np.where(cik.notna(), "c" + cik.fillna(""), "p" + lines.permaticker.astype(str).to_numpy()).astype(object)


def read_inputs(cfg: dict, cut: pd.Timestamp) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, np.ndarray]:
    """actions, sp500, tickers and the calendar, with no row after `cut` (the ticker table has no dates to cut by)."""
    d = store() / "clean"
    actions = pd.read_parquet(d / "actions.parquet")
    keep = pd.to_datetime(actions.date) <= cut
    if cut >= pd.Timestamp(cfg["last"]):
        # The ticker table names today's exchange, so the walk back needs every move since, also those
        # after the last day (a fact about the past exchange, no price). A cut build stands for a file of
        # that day: no later move.
        keep |= actions.action.isin(["exchangefrom", "exchangeto"])
    actions = actions[keep]
    sp500 = pd.read_parquet(d / "sp500.parquet")
    sp500 = sp500[pd.to_datetime(sp500.date) <= cut]
    tickers = pd.read_parquet(d / "tickers.parquet")
    f = pq.ParquetFile(d / "stocks.parquet")
    seen: set = set()
    for g in range(f.num_row_groups):
        seen |= set(pc.unique(f.read_row_group(g, columns=["date"])["date"].cast(pa.int32())).to_numpy().tolist())
    cal = np.array(sorted(seen)).astype("datetime64[D]").astype("datetime64[s]")
    return actions, sp500, tickers, cal[(cal >= np.datetime64(cfg["first"], "s")) & (cal <= np.datetime64(cut, "s"))]


def read_raw(cfg: dict, cut: pd.Timestamp, only: set, actions: pd.DataFrame) -> pd.DataFrame:
    """The prices of the lines `only` and of every buyer paying in shares, to `cut`."""
    d = store() / "clean"
    want = only | set(actions.contraticker[actions.action.isin(["acquisitionstock", "acquisitionelectstock"])].dropna())
    names = pa.array(sorted(want))
    codes = {k: i for i, k in enumerate(sorted(want))}
    f = pq.ParquetFile(d / "stocks.parquet")
    parts: dict[str, list] = {k: [] for k in ("ticker", "date", "close", "closeadj", "closeunadj", "usd", "traded")}
    for g in range(f.num_row_groups):
        t = f.read_row_group(g, columns=["ticker", "date", "close", "closeadj", "closeunadj", "volume"])
        t = t.filter(pc.and_(pc.less_equal(t["date"], pa.scalar(cut.date(), pa.date32())), pc.is_in(t["ticker"], value_set=names)))
        parts["ticker"].append(pc.index_in(t["ticker"], value_set=names).to_numpy().astype(np.int16))
        parts["date"].append(t["date"].cast(pa.int32()).to_numpy().astype(np.int32))
        close, volume = t["close"].to_numpy(), t["volume"].to_numpy()
        parts["close"].append(close.astype(np.float32))
        parts["closeadj"].append(t["closeadj"].to_numpy().astype(np.float64))
        parts["closeunadj"].append(t["closeunadj"].to_numpy().astype(np.float64))
        parts["usd"].append((close * volume).astype(np.float32))
        parts["traded"].append(volume > 0)
    a = {}
    for k in list(parts):
        a[k] = np.concatenate(parts.pop(k))
    assert len(codes) < 32000
    raw = pd.DataFrame({"ticker": pd.Categorical.from_codes(a.pop("ticker"), categories=list(codes)),
                        "date": a.pop("date").astype("datetime64[D]").astype("datetime64[s]")}, copy=False)
    for k in list(a):
        raw[k] = a.pop(k)
    return raw


# ------------------------------------------------------------------------------------- pieces
def members(sp500: pd.DataFrame, cal: np.ndarray) -> tuple[dict[str, list[tuple[int, int]]], dict]:
    """Per symbol the spells [first session, session after) of membership; and the check against the
    quarterly lists. Started from the first list: changes between the first day and that list are undone."""
    s = sp500.assign(day=pd.to_datetime(sp500.date).astype("datetime64[s]"))
    lists = {d: set(g.ticker) for d, g in s[s.action == "historical"].groupby("day")}
    if not lists:
        return {}, {}
    first = min(lists)
    ev = s[s.action.isin(["added", "removed"]) & (s.day >= cal[0])]
    by = {d: (set(g.ticker[g.action == "removed"]), set(g.ticker[g.action == "added"])) for d, g in ev.groupby("day")}
    state = set(lists[first])
    for d in sorted((d for d in by if d <= first), reverse=True):
        state = (state - by[d][1]) | by[d][0]
    open_: dict[str, int] = {n: 0 for n in state}
    spells: dict[str, list[tuple[int, int]]] = {}
    checks, pending = {}, sorted(lists)

    def check(upto):
        while pending and pending[0] < upto:
            q = pending.pop(0)
            checks[str(q.date())] = {"ours": len(state), "list": len(lists[q]), "only_ours": len(state - lists[q]),
                                     "only_list": len(lists[q] - state)}

    for d in sorted(by):
        check(d)
        out, in_ = by[d]
        at = int(np.searchsorted(cal, np.datetime64(d, "s")))
        for n in out - in_:
            if n in open_:
                spells.setdefault(n, []).append((open_.pop(n), at))
        for n in in_:
            open_.setdefault(n, at)
        state = (state - out) | in_
    check(pd.Timestamp(cal[-1]) + pd.Timedelta(days=1))
    for n, a in open_.items():
        spells.setdefault(n, []).append((a, len(cal)))
    return spells, checks


def exchange_events(actions: pd.DataFrame) -> dict[str, list[tuple[np.datetime64, str, str]]]:
    """Per symbol (date, left, came to), in date order."""
    e = actions[actions.action.isin(["exchangefrom", "exchangeto"])]
    e = e.assign(day=pd.to_datetime(e.date).astype("datetime64[s]"))
    w = e.pivot_table(index=["ticker", "day"], columns="action", values="contraname", aggfunc="first").reset_index()
    for c in ("exchangefrom", "exchangeto"):
        if c not in w:
            w[c] = np.nan
    w = w.sort_values(["ticker", "day"])
    return {k: [(np.datetime64(d, "s"), f, t) for d, f, t in zip(g.day, g.exchangefrom, g.exchangeto, strict=True)]
            for k, g in w.groupby("ticker")}


def exchange_of(dates: np.ndarray, events: list, last: str) -> np.ndarray:
    """The exchange on each day, walked back from the last one through the moves."""
    if not events:
        return np.full(len(dates), last, dtype=object)
    days = np.array([e[0] for e in events])
    names = [events[0][1]] + [e[2] for e in events]
    for i, n in enumerate(names):          # a side of a move that is not on file
        if not isinstance(n, str):
            names[i] = names[i - 1] if i else last
    return np.array(names, dtype=object)[np.searchsorted(days, dates, side="right")]


def pattern(close: np.ndarray, raw: float, cfg: dict) -> str:
    """No action on file: what the last prices look like (split-adjusted shape, traded level)."""
    c = cfg["still"]
    s, d = c["still"], c["distress"]
    w = close[-d["sessions"]:].astype(float)
    left = w[-1] / w.max()
    t = w[-s["sessions"]:]
    if len(t) == s["sessions"] and t.min() > 0 and t.max() / t.min() - 1 < s["range"]:
        return "deal_pattern"
    if raw < d["price"] or left < 1 - d["fall"]:
        return "distress"
    if raw >= c["good_standing"]["price"] and left >= c["good_standing"]["of_high"]:
        return "good_standing"
    return "unknown"


def payment(near: pd.DataFrame, last_price: float, price_of, limit: float) -> tuple[float, str]:
    """What a holder got as a share of the last close as traded, and whether it is known. Cash and
    shares add up; where the holder could choose, the lower of the believable choices."""
    def legs(cash: str, stock: str) -> float | None:
        x = near[near.action.isin([cash, stock])].drop_duplicates(["action", "value", "contraticker"])
        if not len(x):
            return None
        total = 0.0
        for a, v, buyer in zip(x.action, x.value, x.contraticker, strict=True):
            total += v if a == cash else v * price_of(buyer)
        return total

    base = legs("acquisitioncash", "acquisitionstock")
    choices = [base] + [legs(a, "") if "cash" in a else legs("", a) for a in ("acquisitionelectcash", "acquisitionelectstock")]
    choices = [c / last_price for c in choices if c is not None]
    there = [c for c in choices if c == c]
    good = [c for c in there if abs(c - 1) <= limit]
    if good:
        return min(good), "known"
    return (min(there), "not_believed") if there else (np.nan, "missing")


def reason_of(near: pd.DataFrame) -> str:
    kinds = set(near.action)
    for reason, actions in (("bankruptcy", ["bankruptcyliquidation"]), ("regulatory", ["regulatorydelisting"]),
                            ("paid", PAID), ("deal_terms_unknown", NO_TERMS), ("voluntary", ["voluntarydelisting"])):
        if kinds & set(actions):
            return reason
    return ""


def unit_flags(symbols: pd.Series, category: pd.Series, actions: pd.DataFrame, cfg: dict) -> np.ndarray:
    """Units (share and warrant in one), which the vendor files as a second class of common stock."""
    c = cfg["units"]
    named = set(actions.contraticker[actions.action == c["action"]].dropna())
    return ((category == c["category"]) & (symbols.str.contains(c["symbol"], regex=True) | symbols.isin(named))).to_numpy(bool)


def month_end_sessions(cal: np.ndarray) -> np.ndarray:
    """Positions of each month's last session. The last day read is one only if the exchange has no
    later session in its month."""
    month = cal.astype("datetime64[M]")
    last = not exchange_holidays.nyse_month_sessions_after(pd.Timestamp(cal[-1]).date())
    return np.flatnonzero(np.append(month[1:] != month[:-1], last))


def primary_flags(sec: np.ndarray, company: np.ndarray, at: np.ndarray, usd: np.ndarray, starts: np.ndarray,
                  month_ends: np.ndarray, cfg: dict) -> np.ndarray:
    """Rows sorted by line and day; `starts` marks where each line begins. Decided at each month's last
    session with data to that close: the class with the highest median dollars of the last 63 sessions."""
    span = cfg["primary"]["sessions"]
    bounds = np.append(starts, len(sec))
    rows = []
    for i in range(len(starts)):
        a, b = bounds[i], bounds[i + 1]
        t = at[a:b]
        lo = np.searchsorted(month_ends, t[0])
        hi = np.searchsorted(month_ends, t[-1] + span)
        for m in range(lo, hi):
            e = month_ends[m]
            j = np.searchsorted(t, e, side="right")
            k = np.searchsorted(t, e - span, side="right")
            if j > k:
                rows.append((company[a], m, t[j - 1] != e, float(np.median(usd[a + k:a + j])), sec[a]))
    d = pd.DataFrame(rows, columns=["company", "month", "absent", "usd", "sec"])
    if not len(d):
        return np.zeros(len(sec), bool)
    # a class with a row on the deciding day first; then the most traded; then the lower number
    d = d.sort_values(["company", "month", "absent", "usd", "sec"], ascending=[True, True, True, False, True])
    d = d.drop_duplicates(["company", "month"])
    chosen = np.sort(d["sec"].to_numpy(np.int64) * 1000 + d["month"].to_numpy(np.int64))
    month = np.searchsorted(month_ends, at, side="right") - 1
    key = sec.astype(np.int64) * 1000 + month
    pos = np.minimum(np.searchsorted(chosen, key), len(chosen) - 1)
    return (month >= 0) & (chosen[pos] == key)


# ------------------------------------------------------------------------------------- compute
def compute(raw: pd.DataFrame, actions: pd.DataFrame, sp500: pd.DataFrame, tickers: pd.DataFrame, cfg: dict,
            cal: np.ndarray | None = None, only: set | None = None) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict]:
    """days, lines, ends, counts. `raw` as `compact` returns it; rows outside first..last are dropped.
    A portion of the lines (`only`) needs the calendar of all of them (`cal`) and whole companies."""
    first, last = np.datetime64(cfg["first"], "s"), np.datetime64(cfg["last"], "s")
    date = raw.date.to_numpy().astype("datetime64[s]")
    if cal is None:
        cal = np.unique(date)
        cal = cal[(cal >= first) & (cal <= last)]
    info = panel_lines(tickers, sp500, cfg)
    if only is not None:
        info = info[info.ticker.isin(only)]
    names = np.asarray(raw.ticker.cat.categories)
    code = raw.ticker.cat.codes.to_numpy()
    sec_of_code = np.full(len(names), -1, np.int64)
    perma = dict(zip(info.ticker, info.permaticker, strict=True))
    for i, n in enumerate(names):
        sec_of_code[i] = perma.get(n, -1)
    at_all = np.searchsorted(cal, date).astype(np.int32)

    # prices of the buyers, for takeovers paid in shares
    buyers = set(actions.contraticker[actions.action.isin(["acquisitionstock", "acquisitionelectstock"])].dropna())
    isbuyer = np.isin(names, list(buyers))[code] & (date <= last)
    bp = pd.Series(raw.closeunadj.to_numpy()[isbuyer], index=pd.MultiIndex.from_arrays([names[code[isbuyer]], date[isbuyer]]))
    bp = bp[~bp.index.duplicated()]

    keep = np.flatnonzero((sec_of_code[code] >= 0) & (date >= first) & (date <= last))
    order = keep[np.lexsort((at_all[keep], sec_of_code[code[keep]]))]
    del keep, isbuyer
    sec = sec_of_code[code[order]].astype(np.int32)
    at = at_all[order]
    del at_all
    n = len(order)
    new = np.ones(n, bool)
    new[1:] = sec[1:] != sec[:-1]
    starts = np.flatnonzero(new)
    counts = {"rows_out": int(n), "duplicate_line_days": int((~new[1:] & (at[1:] == at[:-1])).sum())}
    if counts["duplicate_line_days"]:
        raise ValueError("two rows of one line on one day")

    adj = raw.closeadj.to_numpy()[order]
    ret = np.full(n, np.nan)
    ok = ~new
    ok[1:] &= adj[:-1] > 0
    ret[ok] = adj[ok] / adj[np.flatnonzero(ok) - 1] - 1
    counts["closeadj_zero_or_less"] = int((adj <= 0).sum())
    price = raw.closeunadj.to_numpy()[order]
    counts["price_zero_or_less"] = int((price <= 0).sum())
    close = raw.close.to_numpy()[order]
    usd = raw.usd.to_numpy()[order]
    traded = raw.traded.to_numpy()[order]
    lcode = code[order][starts]
    del order, code, date
    lsym, lsec = names[lcode], sec[starts]
    by_sym = info.set_index("ticker")
    li = by_sym.loc[lsym]

    # exchange of the day
    ev = exchange_events(actions)
    exnames: dict[str, int] = {}
    exch = np.zeros(n, np.int8)
    bounds = np.append(starts, n)
    days_ = cal[at]
    differ = 0
    for i, (s, lastex) in enumerate(zip(lsym, li.exchange.fillna("OTC"), strict=True)):
        a, b = bounds[i], bounds[i + 1]
        e = ev.get(s, [])
        if e and e[-1][2] != lastex:
            differ += 1
        x = exchange_of(days_[a:b], e, lastex)
        for u in pd.unique(x):
            exch[a:b][x == u] = exnames.setdefault(u, len(exnames))
    counts["last_move_differs_from_ticker_table"] = differ
    listed = np.array([k in cfg["exchanges"] for k in exnames])[exch]

    # marks
    m = cfg["marks"]
    follows = np.zeros(n, bool)
    follows[:-1] = ~new[1:] & (at[1:] == at[:-1] + 1)
    back = np.full(n, np.nan)
    back[:-1] = ret[1:]
    jump = (ret >= m["jump"]["up"]) | (ret <= m["jump"]["down"])
    spike = follows & (((ret >= m["jump"]["up"]) & (back <= m["spike"]["back_down"]))
                       | ((ret <= m["jump"]["down"]) & (back >= m["spike"]["back_up"])))
    mark = (jump * m["jump"]["bit"] | spike * m["spike"]["bit"] | (ret > m["huge"]["up"]) * m["huge"]["bit"]
            | ~traded * m["no_volume"]["bit"] | ~listed * m["otc"]["bit"]).astype(np.uint8)
    known_on = np.full(n, np.datetime64("NaT", "s"))
    where = np.flatnonzero(spike)
    known_on[where] = cal[at[where] + 1]
    del back, jump, follows

    # members
    spells, quarter_checks = members(sp500, cal)
    member = np.zeros(n, bool)
    for i, s in enumerate(lsym):
        a, b = bounds[i], bounds[i + 1]
        for lo, hi in spells.get(s, []):
            member[a:b] |= (at[a:b] >= lo) & (at[a:b] < hi)

    # companies and the class in force
    company = company_of(li)
    cid = pd.factorize(company)[0]
    sizes = np.diff(bounds)
    month_ends = month_end_sessions(cal)
    unit = unit_flags(pd.Series(lsym), li.category.reset_index(drop=True), actions, cfg)
    share = np.repeat(~unit, sizes)                      # a unit never competes: the company's share takes the place
    share_starts = np.flatnonzero(new[share])
    primary = np.zeros(n, bool)
    primary[share] = primary_flags(sec[share], np.repeat(cid, sizes)[share], at[share], usd[share], share_starts, month_ends, cfg)

    # lines
    sic = li.siccode.astype(str).str.replace(r"\.0$", "", regex=True).to_numpy()
    lastrow = bounds[1:] - 1
    stated = pd.to_datetime(li.lastpricedate).to_numpy().astype("datetime64[s]")
    ended = (stated < last) & (days_[lastrow] < cal[-1])   # a series that reaches the last day read has not ended
    lines = pd.DataFrame({"sec": lsec, "symbol": lsym, "company": company, "common": li.common.to_numpy(bool), "sic": sic,
                          "reit": sic == REIT, "blank_cheque": sic == BLANK, "unit": unit, "first": days_[starts], "last": days_[lastrow], "ended": ended})

    # endings
    lo, hi = cfg["ending"]["action_days"]
    acts = actions.assign(day=pd.to_datetime(actions.date).astype("datetime64[s]"))
    acts = acts[acts.action.isin(["bankruptcyliquidation", "regulatorydelisting", "voluntarydelisting", *PAID, *NO_TERMS])]
    by_line = {k: g for k, g in acts.groupby("ticker")}
    tables = cfg["ending"]["tables"]
    rows = []
    for i in np.flatnonzero(ended):
        a, z = bounds[i], lastrow[i]
        day = pd.Timestamp(days_[z])
        near = by_line.get(lsym[i])
        if near is not None:
            lag = (near.day - day).dt.days
            near = near[(lag >= lo) & (lag <= hi)]
        reason = reason_of(near) if near is not None else ""
        share, status, on_file = np.nan, "", bool(reason)
        if reason == "paid":
            share, status = payment(near, price[z], lambda t, d=days_[z]: bp.get((t, d), np.nan), cfg["ending"]["payment_range"])
        elif reason == "deal_terms_unknown":
            status = "missing"
        if not reason:
            reason = pattern(close[a:z + 1], price[z], cfg)
        row = {"sec": lsec[i], "last": days_[z], "book": cal[at[z] + 1], "reason": reason, "action_on_file": on_file,
               "paid_share": share, "payment": status}
        for name, t in tables.items():
            if reason == "paid":
                row[name] = share - 1 if status == "known" and t["paid"] == "known" else (t["deal_terms_unknown"])
            else:
                row[name] = t[reason]
        rows.append(row)
    ends = pd.DataFrame(rows, columns=["sec", "last", "book", "reason", "action_on_file", "paid_share", "payment", *tables])

    days = pd.DataFrame({"date": days_, "sec": sec, "ret": ret.astype(np.float32), "price": price.astype(np.float32),
                         "usd": usd, "mark": mark, "member": member, "primary": primary,
                         "exch": pd.Categorical.from_codes(exch, categories=list(exnames)), "known_on": known_on}, copy=False)
    counts.update(lines_in=int(len(info)), lines_out=int(len(lines)), lines_without_a_day=int(len(info) - len(lines)),
                  sessions=int(len(cal)), companies=int(len(set(company))), ended=int(ended.sum()), ends_booked=int(len(ends)),
                  quarter_lists=quarter_checks)
    return days, lines, ends, counts


# ------------------------------------------------------------------------------------- build
def sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def portions(cfg: dict, cut: pd.Timestamp, exchange: dict | None = None):
    """(days, lines, ends, counts) for one portion of the companies after the other. `exchange`
    replaces the ticker table's exchange of the named symbols (look-ahead check)."""
    actions, sp500, tickers, cal = read_inputs(cfg, cut)
    if exchange is not None:
        new = tickers.ticker.map(exchange).where(tickers.table == "stocks")
        tickers = tickers.assign(exchange=new.fillna(tickers.exchange))
    info = panel_lines(tickers, sp500, cfg)
    part = pd.util.hash_array(company_of(info)) % PARTS
    for k in range(PARTS):
        only = set(info.ticker[part == k])
        yield compute(read_raw(cfg, cut, only, actions), actions, sp500, tickers, cfg, cal, only)
        gc.collect()
        pa.default_memory_pool().release_unused()


def build() -> None:
    cfg = config()
    out = folder()
    (out / "days").mkdir(parents=True, exist_ok=True)
    tmp = out / "_parts"
    tmp.mkdir(exist_ok=True)
    all_lines, all_ends, all_counts = [], [], []
    for k, (days, lines, ends, counts) in enumerate(portions(cfg, pd.Timestamp(cfg["last"]))):
        year = days.date.to_numpy().astype("datetime64[Y]").astype(int) + 1970
        for y in np.unique(year):
            x = days.iloc[np.flatnonzero(year == y)].assign(exch=lambda x: x.exch.astype(str))
            t = pa.Table.from_pandas(x, preserve_index=False)
            for c in ("date", "known_on"):
                t = t.set_column(t.schema.get_field_index(c), c, t[c].cast(pa.date32()))
            pq.write_table(t.replace_schema_metadata(None), tmp / f"{y}-{k}.parquet")
        del days
        all_lines.append(lines)
        all_ends.append(ends)
        all_counts.append(counts)
    counts = {k: (v if k in ("quarter_lists", "sessions") else sum(c[k] for c in all_counts)) for k, v in all_counts[0].items()}
    lines = pd.concat(all_lines).sort_values("sec", ignore_index=True)
    ends = pd.concat(all_ends).sort_values("sec", ignore_index=True)
    counts["rows_by_year"] = {}
    for y in sorted({int(f.name[:4]) for f in tmp.glob("*.parquet")}):
        files = sorted(tmp.glob(f"{y}-*.parquet"))
        t = pa.concat_tables([pq.read_table(f) for f in files]).sort_by([("date", "ascending"), ("sec", "ascending")])
        pq.write_table(t, out / "days" / f"{y}.parquet", compression="zstd")
        counts["rows_by_year"][y] = t.num_rows
        for f in files:
            f.unlink()
    tmp.rmdir()
    lines.to_parquet(out / "lines.parquet", index=False)
    ends.to_parquet(out / "ends.parquet", index=False)
    counts["ends_by_reason"] = ends.reason.value_counts().to_dict()
    meta = {"source": {f.name: sha(f) for f in sorted((store() / "clean").glob("*.parquet"))},
            "config": {f.name: sha(f) for f in (CONFIG, MODEL)}, "code": sha(Path(__file__)), "counts": counts}
    (out / "meta.json").write_text(json.dumps(meta, indent=1, default=str))
    assert sum(counts["rows_by_year"].values()) == counts["rows_out"]
    print(json.dumps({k: v for k, v in counts.items() if k != "quarter_lists"}, default=str))


def swap(side: str) -> None:
    """Put the side folder in the panel's place; the old build (our own output) is removed."""
    new, now, old = store() / side, store() / "panel", store() / "panel_old"
    assert (new / "meta.json").exists() and (new / "checks.json").exists() and not old.exists()
    now.rename(old)
    new.rename(now)
    shutil.rmtree(old)


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if "--into" in sys.argv:
        os.environ["SHARADAR_PANEL"] = sys.argv[sys.argv.index("--into") + 1]
    if what == "build":
        build()
    elif what == "check":
        sys.path.insert(0, str(Path(__file__).parent))
        import panel_check

        panel_check.run()
    elif what == "swap":
        swap(sys.argv[2])
    else:
        raise SystemExit("panel.py build | check [--into side] ; swap side")
