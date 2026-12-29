# ruff: noqa: E501
"""The checks of the panel (`panel.py check`), fixed in the specification before the first run.
Statistics only: counts, shares, correlations and mean gaps over many companies. No rule."""
from __future__ import annotations

import gc
import json

import numpy as np
import pandas as pd
import panel
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

MAIN = ["NYSE", "NASDAQ", "NYSEMKT"]             # as quality.py
PRICE_BINS = [-np.inf, 1, 5, np.inf]             # the split the specification asks for
USD_BINS = [-np.inf, 1e6, 5e6, 2e7, np.inf]      # as quality.py


SECONDARY: set = set()                           # symbols the vendor files as a secondary class


def say(title: str, x) -> None:
    print(f"\n== {title}")
    print(x.to_string() if isinstance(x, (pd.DataFrame, pd.Series)) else json.dumps(x, default=str), flush=True)


class Data:
    """The panel as arrays sorted by line and day."""

    def __init__(self, cfg: dict):
        p = panel.store() / "panel"
        self.cfg, self.lines, self.ends = cfg, pd.read_parquet(p / "lines.parquet"), pd.read_parquet(p / "ends.parquet")
        parts: dict[str, list] = {k: [] for k in ("sec", "date", "ret", "price", "usd", "mark", "member", "primary", "ex")}
        self.exnames: dict[str, int] = {}
        for f in sorted((p / "days").glob("*.parquet")):
            t = pq.read_table(f, columns=["sec", "date", "ret", "price", "usd", "mark", "member", "primary", "exch"])
            for k in ("sec", "ret", "price", "usd", "mark"):
                parts[k].append(t[k].to_numpy())
            for k in ("member", "primary"):
                parts[k].append(t[k].to_numpy(zero_copy_only=False))
            parts["date"].append(t["date"].cast(pa.int32()).to_numpy())
            e = t["exch"].to_pandas().astype("category")
            codes = np.array([self.exnames.setdefault(c, len(self.exnames)) for c in e.cat.categories], np.int8)
            parts["ex"].append(codes[e.cat.codes.to_numpy()])
        a = {k: np.concatenate(parts.pop(k)) for k in list(parts)}
        cal = np.unique(a["date"])
        self.cal = cal.astype("datetime64[D]")
        at = np.searchsorted(cal, a.pop("date")).astype(np.int32)
        order = np.lexsort((at, a["sec"]))
        self.at = at[order]
        for k in list(a):
            setattr(self, k, a.pop(k)[order])
        self.n = len(self.at)
        self.new = np.ones(self.n, bool)
        self.new[1:] = self.sec[1:] != self.sec[:-1]
        self.month = self.cal.astype("datetime64[M]").astype(np.int16)  # months since 1970, by session


def totals(d: Data) -> dict:
    meta = json.loads((panel.store() / "panel/meta.json").read_text())["counts"]
    rows = {int(f.stem): pq.ParquetFile(f).metadata.num_rows for f in sorted((panel.store() / "panel/days").glob("*.parquet"))}
    out = {"lines_in": meta["lines_in"], "lines_out": meta["lines_out"], "lines_without_a_day": meta["lines_without_a_day"],
           "lines_in_days": int(d.new.sum()), "lines_table": len(d.lines), "companies": meta["companies"], "sessions": len(d.cal),
           "rows": d.n, "rows_by_year": rows, "rows_match": sum(rows.values()) == meta["rows_out"] == d.n,
           "duplicate_line_days": meta["duplicate_line_days"], "closeadj_zero_or_less": meta["closeadj_zero_or_less"],
           "price_zero_or_less": meta["price_zero_or_less"], "ret_missing_beyond_first": int((np.isnan(d.ret) & ~d.new).sum()),
           "ended": meta["ended"], "ends_booked": len(d.ends), "ends_by_reason": d.ends.reason.value_counts().to_dict(),
           "payment": d.ends[d.ends.reason == "paid"].payment.value_counts().to_dict(),
           "last_move_differs_from_ticker_table": meta["last_move_differs_from_ticker_table"],
           "non_common_lines": int((~d.lines.common).sum()), "reit_lines": int(d.lines.reit.sum()), "blank_cheque_lines": int(d.lines.blank_cheque.sum())}
    say("TOTALS", out)
    y = d.cal.astype("datetime64[Y]").astype(int) + 1970
    base = int(y[0])
    yr = (y - base).astype(np.int8)[d.at]
    gap = np.diff(d.at, prepend=0).astype(np.int32)
    gap -= 1
    gap[d.new] = 0
    q = d.mark
    n = np.bincount(yr)

    def count(x) -> np.ndarray:
        return np.bincount(yr[x], minlength=len(n))

    units = d.lines.symbol.str.match(r".*U\d*$") & d.lines.common & d.lines.symbol.isin(SECONDARY)
    useq = np.isin(d.sec, d.lines.sec[units].to_numpy())
    say("UNITS among the common lines (category Secondary Class, symbol ending in U)", {
        "lines": int(units.sum()), "rows_by_year": {base + i: int(v) for i, v in enumerate(count(useq)) if v},
        "primary_rows_by_year": {base + i: int(v) for i, v in enumerate(count(useq & d.primary)) if v}})
    say("BY YEAR (shares in %)", pd.DataFrame({
        "sessions": np.bincount(y - base), "rows": n, "missing %": 100 * np.bincount(yr, weights=gap) / n,
        "no volume %": 100 * count(q & 8 > 0) / n, "otc %": 100 * count(q & 16 > 0) / n, "jump": count(q & 1 > 0),
        "spike": count(q & 2 > 0), "spike over 1m": count((q & 2 > 0) & (d.usd > 1e6)), "huge": count(q & 4 > 0),
        "primary %": 100 * count(d.primary) / n}, index=range(base, base + len(n))).round(3))
    del gap, useq
    # runs without a trade
    idle = np.flatnonzero(q & 8 > 0)
    brk = np.ones(len(idle), bool)
    brk[1:] = (np.diff(idle) != 1) | d.new[idle[1:]]
    length = np.diff(np.append(np.flatnonzero(brk), len(idle)))
    del idle, brk
    say("RUNS WITHOUT A TRADE", {"runs": len(length), "of 10 sessions or more": int((length >= 10).sum()), "longest": int(length.max()) if len(length) else 0})
    company = pd.Series(pd.factorize(d.lines.company)[0], index=d.lines.sec.to_numpy())
    top = int(d.sec.max()) + 1
    lut = np.zeros(top, np.int64)
    lut[company.index.to_numpy()] = company.to_numpy()
    key = np.sort(lut[d.sec[d.primary]] * 10000 + d.at[d.primary])
    say("PRIMARY", {"company_days_with_two": int((key[1:] == key[:-1]).sum()),
                    "companies_with_more_than_one_line": int((d.lines.company.value_counts() > 1).sum()),
                    "companies_with_common_and_other_lines": int((d.lines.groupby("company").common.nunique() > 1).sum())})
    return out


def endings(d: Data, tickers: pd.DataFrame) -> dict:
    e = d.ends.merge(d.lines[["sec", "symbol", "blank_cheque", "common"]], on="sec")
    t = tickers[tickers.table == "stocks"].set_index("ticker")
    e["year"] = pd.to_datetime(e["last"]).dt.year
    say("ENDS BY REASON AND YEAR", pd.crosstab(e.year, e.reason))
    paid = e[e.payment == "known"].paid_share - 1
    say("KNOWN PAYMENTS, return on the last close (quantiles 1, 25, 50, 75, 99%)", paid.quantile([.01, .25, .5, .75, .99]).round(4))
    none = e[~e.action_on_file]
    name = t.name.reindex(none.symbol).fillna("").str.contains("Acquisition|Capital Corp|Holdings Corp", case=False).to_numpy()
    last_price = d.price[np.flatnonzero(np.append(d.new[1:], True))]
    price = pd.Series(last_price, index=d.sec[d.new]).reindex(none.sec).to_numpy()
    none = none.assign(named=name, near10=(price >= 9.5) & (price <= 11))
    out = {"no_action_ends": len(none), "no_action_blank_cheque": int(none.blank_cheque.sum()), "no_action_price_9.5_to_11": int(none.near10.sum())}
    for lab, x in (("2021", none[none.year == 2021]), ("before_2021", none[none.year < 2021])):
        out[lab] = {"n": len(x), "blank_cheque": int(x.blank_cheque.sum()), "price_9.5_to_11": int(x.near10.sum()),
                    "name_like_a_shell": int(x.named.sum()), "by_reason": x.reason.value_counts().to_dict()}
    say("ENDS WITHOUT ANY ACTION", out)
    return out


def members_check(d: Data, sp500: pd.DataFrame, actions: pd.DataFrame) -> dict:
    cal = d.cal.astype("datetime64[s]")
    spells, quarters = panel.members(sp500, cal)
    listed = np.zeros(len(cal) + 1, int)
    for s in spells.values():
        for a, b in s:
            listed[a] += 1
            listed[b] -= 1
    listed = listed[:-1].cumsum()
    have = np.bincount(d.at[d.member], minlength=len(cal))
    priced = np.bincount(d.at[d.member & (d.price > 0)], minlength=len(cal))
    y = d.cal.astype("datetime64[Y]").astype(int) + 1970
    g = pd.DataFrame({"listed": listed, "rows": have, "priced": priced}).groupby(y)
    t = pd.DataFrame({"members min": g.listed.min(), "members max": g.listed.max(), "rows min": g["rows"].min(), "rows max": g["rows"].max(),
                      "with price %": (100 * g.priced.sum() / g.listed.sum()).round(3),
                      "days outside 500..505": ((pd.Series(have) < 500) | (pd.Series(have) > 505)).groupby(y).sum()})
    say("MEMBERS BY YEAR", t)
    without = {}
    lines = dict(zip(d.lines.symbol, d.lines.sec, strict=True))
    for name, v in spells.items():
        n_listed = sum(b - a for a, b in v)
        n_rows = int((d.member & (d.sec == lines.get(name, -1))).sum())
        if n_listed != n_rows:
            without[name] = n_listed - n_rows
    say("MEMBER DAYS WITHOUT A ROW", {"symbols": len(without), "days": int(sum(without.values())), "symbols_with_over_20_days": sum(v > 20 for v in without.values())})
    q = pd.DataFrame(quarters).T
    say("AGAINST THE QUARTERLY LISTS", {"lists": len(q), "lists_with_a_difference": int(((q.only_ours + q.only_list) > 0).sum()),
                                        "most_only_ours": int(q.only_ours.max()), "most_only_list": int(q.only_list.max()),
                                        "name_differences_summed": int((q.only_ours + q.only_list).sum())})
    ever = np.unique(d.sec[d.member])
    e = d.ends[d.ends.sec.isin(ever)].assign(year=lambda x: pd.to_datetime(x["last"]).dt.year)
    say("ENDED LINES THAT WERE EVER MEMBERS, by year of end and reason", pd.crosstab(e.year, e.reason))
    lastrow = np.append(d.new[1:], True)
    at_end = set(d.sec[lastrow & d.member])
    say("of these, member on their last day", e[e.sec.isin(at_end)].reason.value_counts().to_dict())

    # the store's own list of another source
    csv = pd.read_csv(panel.store().parents[1] / "meta/sp500_membership.csv", parse_dates=["start", "end"])
    old = actions[actions.action.isin(["tickerchangefrom", "tickerchangeto"])]
    alias: dict[str, set] = {}
    for tick, other in zip(old.ticker, old.contraticker, strict=True):
        if tick in spells:
            alias.setdefault(other, set()).add(tick)
    ours = {n: _mask(s, len(cal)) for n, s in spells.items()}
    theirs_raw: dict[str, np.ndarray] = {}
    theirs: dict[str, np.ndarray] = {}
    spans = []
    for r in csv.itertuples():
        a = int(np.searchsorted(cal, np.datetime64(r.start, "s")))
        b = len(cal) if pd.isna(r.end) else int(np.searchsorted(cal, np.datetime64(r.end, "s")))
        if b <= a:
            continue
        cand = [c for c in [r.ticker, r.ticker.replace("-", "."), *sorted(alias.get(r.ticker, ()))] if c in ours]
        best = max(cand, key=lambda c: int(ours[c][a:b].sum()), default=None)
        name = best if best and ours[best][a:b].any() else r.ticker
        theirs.setdefault(name, np.zeros(len(cal), bool))[a:b] = True
        theirs_raw.setdefault(r.ticker, np.zeros(len(cal), bool))[a:b] = True
        spans.append((name, r.start, r.end))
    out = {}
    for lab, other in (("symbols as they stand", theirs_raw), ("former symbols mapped", theirs)):
        both, either = np.zeros(len(cal)), np.zeros(len(cal))
        for n in set(ours) | set(other):
            x, z = ours.get(n, np.zeros(len(cal), bool)), other.get(n, np.zeros(len(cal), bool))
            both += x & z
            either += x | z
        out[lab] = (100 * pd.Series(both).groupby(y).sum() / pd.Series(either).groupby(y).sum()).round(2)
    say("AGAINST meta/sp500_membership.csv, share of member days on which both say member (%)", pd.DataFrame(out))
    ever_o = [n for n in theirs if theirs[n].any()]
    lone_theirs = sum(int(theirs[n].sum()) for n in ever_o if n not in ours)
    lone_ours = sum(int(ours[n].sum()) for n in ours if n not in theirs)
    split = sum(int((ours.get(n, np.zeros(len(cal), bool)) ^ theirs.get(n, np.zeros(len(cal), bool))).sum()) for n in set(ours) | set(theirs))
    say("MEMBER DAYS ONLY ONE LIST HAS", {"all": split, "under_a_symbol_only_the_store_has": lone_theirs, "under_a_symbol_only_sharadar_has": lone_ours})
    diffs = []
    for name, start, end in spans:
        for when, which in ((start, 0), (end, 1)):
            if pd.isna(when) or name not in spells or when < pd.Timestamp("1998-04-01") or when > pd.Timestamp(d.cal[-1]):
                continue
            ds = [(pd.Timestamp(d.cal[s[which]]) - when).days for s in spells[name] if s[which] < len(cal) and s[which] > 0]
            if ds:
                diffs.append((min(ds, key=abs), which))
    z = pd.DataFrame(diffs, columns=["days", "side"])
    z = z[z.days.abs() <= 60]
    res = {side: {"events": len(x), "same day": int((x.days == 0).sum()), "1 to 5 days": int(x.days.abs().between(1, 5).sum()),
                  "6 to 60 days": int((x.days.abs() > 5).sum()), "median": float(x.days.median())}
           for side, x in (("added", z[z.side == 0]), ("removed", z[z.side == 1]))}
    say("DAYS BETWEEN THE TWO DATES OF ONE EVENT (ours less theirs, calendar days)", res)
    return {"years": t.to_dict(), "quarters_differing": int(((q.only_ours + q.only_list) > 0).sum()), "events": res}


def _mask(spells: list, n: int) -> np.ndarray:
    m = np.zeros(n, bool)
    for a, b in spells:
        m[a:b] = True
    return m


# ------------------------------------------------------------------------------------- French
def monthly(d: Data, keep: np.ndarray, log: np.ndarray, counted: np.ndarray, prev_ok: np.ndarray) -> pd.DataFrame:
    """One row per line and month: summed log return of the counted rows, and last month's end."""
    idx = np.flatnonzero(keep).astype(np.int32)
    sec, mon = d.sec[idx], d.month[d.at[idx]]
    first = np.ones(len(idx), bool)
    first[1:] = (sec[1:] != sec[:-1]) | (mon[1:] != mon[:-1])
    b = np.flatnonzero(first)
    z = np.append(b[1:], len(idx)) - 1
    have = counted[idx]
    log_m = np.add.reduceat(np.where(have, log[idx], np.float32(0)), b, dtype=np.float64)
    n = np.add.reduceat(have, b, dtype=np.int32)
    end, sec, mon = idx[z], sec[b], mon[b]
    del idx, have, first
    m = pd.DataFrame({"sec": sec, "month": mon.astype(np.int64), "log": log_m, "n": n, "raw": d.price[end], "ex": d.ex[end],
                      "usd": d.usd[end], "ok": prev_ok[end]})
    same = m.sec.eq(m.sec.shift())
    for c in ("raw", "ex", "usd", "ok"):
        m[c + "_before"] = m[c].shift().where(same)
    m["valid"] = same & (m.raw_before > 0) & (m.ok_before == 1) & (m.n > 0)
    return m


def book(m: pd.DataFrame, ends: pd.DataFrame, month_of: dict, table: str, secs: set) -> pd.DataFrame:
    """The ending return in the month of the session after the last price."""
    last = m.groupby("sec").tail(1)
    last = last.reset_index().merge(ends[ends.sec.isin(secs)][["sec", "book", table]], on="sec")
    last["to"] = last["book"].map(month_of)
    same = last.to == last.month
    m = m.copy()
    s = last[same & last.valid]
    with np.errstate(divide="ignore"):
        m.loc[s["index"], "log"] += np.log1p(s[table].to_numpy())
        n = last[~same & (last.raw > 0) & (last.ok == 1)]
        add = pd.DataFrame({"sec": n.sec, "month": n.to, "log": np.log1p(n[table].to_numpy()), "n": 1, "valid": True,
                            "raw_before": n.raw, "ex_before": n.ex, "usd_before": n.usd})
    return pd.concat([m, add], ignore_index=True)


def against(m: pd.DataFrame, theirs: pd.Series, firms: pd.Series, company: pd.Series, spans: list, clip: float):
    x = m[m.valid].copy()
    x["r"] = np.minimum(np.expm1(x["log"]), clip)
    x["company"] = company.reindex(x.sec).to_numpy()
    x["p"] = pd.PeriodIndex.from_ordinals(x.month.to_numpy(), freq="M")      # ordinal 0 is January 1970
    g = x.groupby("p")
    o = pd.DataFrame({"ours": g.r.mean(), "lines": g.size(), "companies": g.company.nunique(), "crsp": theirs, "firms": firms})
    o = o.loc[spans[0][0]:spans[-1][1]]
    rows = {}
    for a, b in spans:
        q = o.loc[a:b]
        gap = q.ours - q.crsp
        rows[f"{a[:4]}-{b[:4]}"] = {"corr": round(q.ours.corr(q.crsp), 4), "mean gap pts": round(100 * gap.mean(), 3),
                                    "largest pts": round(100 * gap.abs().max(), 1), "lines": round(q.lines.mean()),
                                    "companies": round(q.companies.mean()), "crsp firms": round(q.firms.mean())}
    return pd.DataFrame(rows).T, x


def french(d: Data, tickers: pd.DataFrame) -> dict:
    import quality

    cfg = d.cfg
    theirs, n = quality.french("Average Equal Weighted Returns -- Monthly") / 100, quality.french("Number of Firms in Portfolios")
    theirs, firms = (theirs * n).sum(axis=1) / n.sum(axis=1), n.sum(axis=1)
    spans, clip = cfg["check_french"]["spans"], cfg["check_french"]["clip_month"]
    company = d.lines.set_index("sec").company
    month_of = {pd.Timestamp(c): m for c, m in zip(d.cal, d.month, strict=True)}
    common = np.isin(d.sec, d.lines.sec[d.lines.common].to_numpy())
    t = tickers[(tickers.table == "stocks") & tickers.exchange.isin(MAIN)]
    main = common & np.isin(d.sec, t.permaticker.to_numpy())
    with np.errstate(divide="ignore", invalid="ignore"):
        log = np.log1p(np.nan_to_num(d.ret, nan=0.0))         # float32, summed in float64
    one = np.ones(d.n, bool)
    out, res = {}, {}

    def step(name, m):
        table, x = against(m, theirs, firms, company, spans, clip)
        say(f"FRENCH {name}", table)
        res[name] = table.to_dict("index")
        return x

    # S0 and S1: the lines of quality.py
    m0 = monthly(d, main, log, one, one)
    step("S0 as quality.py", m0)
    x = m0[m0.valid & (m0.raw_before >= 1)]
    step("S0 from 1 dollar", x)
    ends = d.ends
    secs = set(d.sec[main & d.new])
    for table in cfg["ending"]["tables"]:
        step(f"S1 {table}", book(m0, ends, month_of, table, secs))
    head = next(iter(cfg["ending"]["tables"]))

    del m0, x, main
    gc.collect()
    # S2: a line ends when it leaves the exchange
    listed = np.isin(d.ex, [d.exnames[k] for k in cfg["exchanges"] if k in d.exnames])
    prev = np.zeros(d.n, bool)
    prev[1:] = listed[:-1] & ~d.new[1:]
    counted = listed & prev
    log2 = log                                   # changed in place: S0 and S1 are done
    rule = cfg["ending"]["leaves_exchange"]
    nyse = {d.exnames.get("NYSE"), d.exnames.get("NYSEMKT")}
    traded = d.mark & cfg["marks"]["no_volume"]["bit"] == 0
    exits = {"exits": 0, "paid_first_otc_close": 0, "loss_from_config": 0}
    for i in np.flatnonzero(prev & ~listed):
        if not common[i]:
            continue
        exits["exits"] += 1
        j, gross = i, 0.0
        while j < d.n and d.sec[j] == d.sec[i] and not listed[j] and d.at[j] <= d.at[i - 1] + rule["first_otc_close_within"]:
            gross += log[j]
            if traded[j]:
                break
            j += 1
        else:
            j = None
        if j is None:
            gross = np.log1p(rule["else_nyse_nysemkt"] if d.ex[i - 1] in nyse else rule["else_nasdaq"])
            exits["loss_from_config"] += 1
        else:
            exits["paid_first_otc_close"] += 1
        log2[i] = gross
        counted[i] = True
    say("S2 EXITS FROM THE EXCHANGE", exits)
    lastrow = np.append(d.new[1:], True)
    on = set(d.sec[lastrow & listed & common])
    m2 = book(monthly(d, common, log2, counted, listed), ends, month_of, head, on)
    step("S2 exchange of the day", m2)

    # S3: the companies French would choose at the end of the last June; no REIT
    june = {}
    for y in range(1998, 2022):
        june[y] = int(np.searchsorted(d.cal, np.datetime64(f"{y}-07-01")) - 1)
    june[1997] = 0                                   # no June before the data: its first day stands in
    reit = set(d.lines.sec[d.lines.reit])
    keys = []
    for y, s in june.items():
        secs_y = d.sec[(d.at == s) & listed & common]
        keys.append(secs_y.astype(np.int64) * 10000 + y)
    keys = np.concatenate(keys)
    mon = m2.month.to_numpy().astype(int)
    fy = 1970 + mon // 12 - (mon % 12 < 6)
    m3 = m2[np.isin(m2.sec.to_numpy().astype(np.int64) * 10000 + fy, keys) & ~m2.sec.isin(reit)]
    x = step("S3 as French chooses", m3)

    gaps = [res["S3 as French chooses"][k]["mean gap pts"] for k in list(res["S3 as French chooses"])[:3]]
    passed = all(abs(g) <= cfg["check_french"]["passes"] for g in gaps)
    say("FRENCH VERDICT", {"passes": passed, "gaps_first_three_spans": gaps, "limit": cfg["check_french"]["passes"]})
    out = {"steps": res, "passes": passed, "exits": exits}
    if not passed:
        names = {v: k for k, v in d.exnames.items()}
        x = x.assign(price=pd.cut(x.raw_before, PRICE_BINS, labels=["under 1", "1 to 5", "over 5"], right=False),
                     exchange=x.ex_before.map(names), volume=pd.cut(x.usd_before, USD_BINS, labels=["under 1m", "1 to 5m", "5 to 20m", "over 20m"]))
        x["crsp"] = theirs.reindex(x.p).to_numpy()
        total = x.groupby("p").size()
        for by in ("price", "exchange", "volume"):
            g = x.groupby([by, "p"], observed=True).agg(r=("r", "mean"), k=("r", "size"), crsp=("crsp", "first")).reset_index()
            g["gap"] = 100 * (g.r - g.crsp)
            g["share"] = 100 * g.k / total.reindex(g.p).to_numpy()
            g["part"] = g.gap * g.share / 100
            rows = []
            for a, b in spans:
                q = g[(g.p >= pd.Period(a, "M")) & (g.p <= pd.Period(b, "M"))]
                months = q.p.nunique()
                s = q.groupby(by, observed=True).agg(share=("share", "sum"), gap=("gap", "mean"), part=("part", "sum"))
                s["share"] /= months
                s["part"] /= months
                rows.append(s.assign(span=f"{a[:4]}-{b[:4]}"))
            table = pd.concat(rows).reset_index().pivot(index=by, columns="span", values=["share", "gap", "part"]).round(3)
            say(f"S3 SPLIT BY {by.upper()} at the month end before (share %, group mean less CRSP pts, part of the gap pts)", table)
            out[f"split_{by}"] = {f"{k[0]} {k[1]}": v for k, v in table.to_dict().items()}
    return out


# ------------------------------------------------------------------------------------- RSP
def rsp(d: Data) -> dict:
    cfg = d.cfg
    c = cfg["check_rsp"]
    f = pq.read_table(panel.store() / "clean/funds.parquet", columns=["ticker", "date", "closeadj"],
                      filters=[("ticker", "=", "RSP")]).to_pandas(date_as_object=False)
    f = f[f.date <= pd.Timestamp(cfg["last"])].set_index("date").closeadj.sort_index()
    pick = d.member.copy()
    pick[:-1] |= d.member[1:] & ~d.new[1:]
    idx = np.flatnonzero(pick)
    idx = idx[np.argsort(d.at[idx], kind="stable")]
    cut = np.searchsorted(d.at[idx], np.arange(len(d.cal) + 1))
    head = next(iter(cfg["ending"]["tables"]))
    end = {(int(np.searchsorted(d.cal, np.datetime64(b, "D"))), s): r for s, b, r in zip(d.ends.sec, d.ends.book, d.ends[head], strict=True)}
    days = pd.DatetimeIndex(d.cal)
    third = pd.date_range(days[0], days[-1], freq="WOM-3FRI")
    third = third[third.month.isin([3, 6, 9, 12])]
    reset = set(days.searchsorted(third, "right") - 1)
    start = max(t for t in reset if days[t] < pd.Timestamp(c["first"]))
    w: dict[int, float] = {}
    out = {}
    for s in range(start, len(d.cal)):
        rows = idx[cut[s]:cut[s + 1]]
        m = {int(d.sec[i]): (float(d.ret[i]), bool(d.member[i])) for i in rows}
        now = {k for k, v in m.items() if v[1]}
        if s > start:
            gone = [k for k in w if k not in now and (s, k) not in end and not (k in m and m[k][1])]
            new = [k for k in now if k not in w]
            freed = sum(w.pop(k) for k in gone)
            if new:
                each = freed / len(new) if freed > 0 else 1.0 / max(len(w), 1)
                for k in new:
                    w[k] = each
            total = sum(w.values())
            w = {k: v / total for k, v in w.items()}
            r = {}
            for k in w:
                if k in m:
                    r[k] = 0.0 if np.isnan(m[k][0]) else m[k][0]
                else:
                    r[k] = end.get((s, k), 0.0)
            port = sum(w[k] * r[k] for k in w)
            out[days[s]] = port
            w = {k: v * (1 + r[k]) / (1 + port) for k, v in w.items() if (s, k) not in end}
        if s in reset or s == start:
            w = {k: 1.0 / len(now) for k in now}
    ours = pd.Series(out)
    theirs = f.pct_change().reindex(ours.index)
    q = pd.DataFrame({"a": ours, "b": theirs}).loc[c["first"]:].dropna()
    years = len(q) / 252
    ann = (1 + q).prod() ** (1 / years) - 1
    gap = 100 * (ann.a - ann.b) - c["fee_points"]
    corr = q.a.corr(q.b)
    res = {"days": len(q), "gap_points_a_year": round(float(gap), 3), "daily_correlation": round(float(corr), 5),
           "passes": bool(abs(gap) <= c["passes_gap_points_a_year"] and corr >= c["passes_daily_correlation"])}
    y = q.groupby(q.index.year)
    week = q.add(1).resample("W").prod().sub(1)
    diff = q.a - q.b
    res["diagnosis"] = {"weekly_correlation": round(float(week.a.corr(week.b)), 5), "daily_difference_lag1_autocorrelation": round(float(diff.autocorr()), 3),
                        "daily_correlation_from_2009": round(float(q.a.loc["2009":].corr(q.b.loc["2009":])), 5)}
    say("EQUAL WEIGHT OF THE MEMBERS AGAINST RSP", res)
    say("by year: daily correlation, gap points (fee added back), days more than 1 point apart",
        pd.DataFrame({"corr": y.apply(lambda x: x.a.corr(x.b)), "gap": y.apply(lambda x: 100 * ((1 + x.a).prod() - (1 + x.b).prod()) - c["fee_points"]),
                      "days apart": y.apply(lambda x: int(((x.a - x.b).abs() > .01).sum()))}).round(4))
    return res


# ------------------------------------------------------------------------------------- faults
def faults(d: Data, actions: pd.DataFrame) -> dict:
    cfg = d.cfg
    last = pd.Timestamp(cfg["last"]).date()
    names = pa.array(sorted(set(d.lines.symbol)))
    f = pq.ParquetFile(panel.store() / "clean/stocks.parquet")
    n: dict[int, np.ndarray] = {}
    source = 0
    for g in range(f.num_row_groups):
        t = f.read_row_group(g, columns=["ticker", "date", "close", "volume", "closeadj"])
        t = t.filter(pc.and_(pc.less_equal(t["date"], pa.scalar(last, pa.date32())), pc.is_in(t["ticker"], value_set=names)))
        source += t.num_rows
        y = pc.year(t["date"]).to_numpy()
        big = t["close"].to_numpy() * t["volume"].to_numpy() > 2e6      # named in the specification
        adj = t["closeadj"].to_numpy()
        for k in np.unique(y):
            s = (y == k) & big
            v = np.array([s.sum(), (s & (adj < 1.0)).sum(), (s & (adj < 0.2)).sum()])
            n[int(k)] = n.get(int(k), 0) + v
    r = pd.DataFrame(n, index=["rows", "a", "b"]).T.sort_index()
    out = pd.DataFrame({"rows over 2m USD": r.rows, "rounding can exceed 0.1% (closeadj under 1) %": 100 * r.a / r.rows,
                        "can exceed 0.5% (under 0.2) %": 100 * r.b / r.rows}).round(4)
    say("ROUNDING OF closeadj (three decimals)", out)
    res = {"rounding_share_by_year": out.iloc[:, 1].to_dict(), "source_rows_of_the_lines": source, "panel_rows": d.n}
    say("ROWS IN AND OUT", {"vendor rows of the panel's lines to the last day": source, "panel rows": d.n, "match": source == d.n})
    # dividends a day late, against the ex-dates of another vendor (from July 2020)
    from quantdesk import alpaca_daily

    other = alpaca_daily.base(panel.store().parents[1]) / "corporate_actions.parquet"
    if other.exists():
        a = pd.read_parquet(other)
        a = a[a["type"] == "cash_dividends"].assign(day=lambda x: pd.to_datetime(x.ex_date))
        s = actions[actions.action == "dividend"].assign(day=lambda x: pd.to_datetime(x.date))
        s = s[(s.day >= "2020-07-01") & (s.day <= pd.Timestamp(last)) & s.ticker.isin(d.lines.symbol)]
        m = s.merge(a[["symbol", "day", "rate"]], left_on="ticker", right_on="symbol", suffixes=("", "_o"))
        m["lag"] = (m.day - m.day_o).dt.days
        m = m[(m.lag.abs() <= 7) & ((m.value / m.rate.astype(float) - 1).abs() < .005)]
        m = m.loc[m.lag.abs().groupby([m.ticker, m.day]).idxmin()]
        div = {"matched": len(m), "of_sharadar_dividends": len(s), "same_day_%": round(100 * float((m.lag == 0).mean()), 2),
               "one_to_three_days_late_%": round(100 * float(m.lag.between(1, 3).mean()), 2),
               "early_%": round(100 * float((m.lag < 0).mean()), 2)}
        say("DIVIDEND DATES against Alpaca's ex-dates, July 2020 to 2021", div)
        res["dividends"] = div
    return res


# ------------------------------------------------------------------------------------- look-ahead
def look_ahead(cfg: dict, cut: str, adjust: bool) -> dict:
    """Build again from files cut at `cut`; with `adjust` the ticker table carries the exchange of
    that day (it has no dates of its own, so a file of that day cannot be cut from today's)."""
    cut = pd.Timestamp(cut)
    exchange = None
    if adjust:
        ev = panel.exchange_events(pd.read_parquet(panel.store() / "clean/actions.parquet"))
        then = {k: next((f for day, f, _ in v if day > np.datetime64(cut, "s") and isinstance(f, str)), None) for k, v in ev.items()}
        exchange = {k: v for k, v in then.items() if v}
    spike = cfg["marks"]["spike"]["bit"]
    bad = {k: 0 for k in ("member", "primary", "mark", "exch", "price", "usd", "ret", "known_on")}
    only_cut = compared = 0
    full_rows = full_common = 0
    common = set(pd.read_parquet(panel.store() / "panel/lines.parquet").query("common").sec)
    matched_common = 0
    for y in range(int(cfg["first"][:4]), cut.year + 1):
        t = pq.read_table(panel.store() / "panel/days" / f"{y}.parquet", columns=["sec", "date"], filters=[("date", "<=", cut.date())])
        full_rows += t.num_rows
        full_common += int(np.isin(t["sec"].to_numpy(), list(common)).sum())
    for days, _, _, _ in panel.portions(cfg, cut, exchange):
        end = days.date.max()
        year = days.date.to_numpy().astype("datetime64[Y]").astype(int) + 1970
        secs = pa.array(np.unique(days.sec.to_numpy()))
        for y in np.unique(year):
            a = days.iloc[np.flatnonzero(year == y)].sort_values(["date", "sec"])
            t = pq.read_table(panel.store() / "panel/days" / f"{y}.parquet", filters=[("date", "<=", cut.date())])
            b = t.filter(pc.is_in(t["sec"], value_set=secs)).to_pandas(date_as_object=False)
            ka = a.sec.to_numpy().astype(np.int64) * 100000 + a.date.to_numpy().astype("datetime64[D]").astype(np.int64)
            kb = b.sec.to_numpy().astype(np.int64) * 100000 + b.date.to_numpy().astype("datetime64[D]").astype(np.int64)
            both, ia, ib = np.intersect1d(ka, kb, assume_unique=True, return_indices=True)
            compared += len(both)
            only_cut += len(ka) - len(both)
            a, b = a.iloc[ia], b.iloc[ib]
            matched_common += int(a.sec.isin(common).sum())
            last = a.date.to_numpy() == np.datetime64(end)
            for k in bad:
                x, z = a[k].to_numpy(), b[k].to_numpy()
                if k == "exch":
                    x, z = np.asarray(a[k].astype(str)), np.asarray(b[k].astype(str))
                if k == "mark":
                    x, z = np.where(last, x & ~np.uint8(spike), x), np.where(last, z & ~np.uint8(spike), z)
                if k in ("ret", "price", "usd"):
                    diff = ~((x == z) | (np.isnan(x) & np.isnan(z)))
                elif k == "known_on":
                    x, z = x.astype("datetime64[D]"), z.astype("datetime64[D]")
                    diff = ~((x == z) | (np.isnat(x) & np.isnat(z))) & ~last
                else:
                    diff = x != z
                bad[k] += int(diff.sum())
    res = {"cut": str(cut.date()), "exchange_of_that_day_in_ticker_table": adjust,
           "symbols_given_an_earlier_exchange": len(exchange or {}), "rows_compared": compared, "rows_only_in_cut": only_cut,
           "rows_only_in_full": full_rows - compared, "rows_only_in_full_common": full_common - matched_common,
           "rows_that_differ": bad}
    say("LOOK-AHEAD", res)
    return res


def run() -> None:
    cfg = panel.config()
    clean = panel.store() / "clean"
    tickers = pd.read_parquet(clean / "tickers.parquet")
    actions = pd.read_parquet(clean / "actions.parquet")
    actions = actions[pd.to_datetime(actions.date) <= pd.Timestamp(cfg["last"])]
    sp500 = pd.read_parquet(clean / "sp500.parquet")
    sp500 = sp500[pd.to_datetime(sp500.date) <= pd.Timestamp(cfg["last"])]
    SECONDARY.update(tickers.ticker[(tickers.table == "stocks") & (tickers.category == "Domestic Common Stock Secondary Class")])
    d = Data(cfg)
    out = {"totals": totals(d), "endings": endings(d, tickers), "members": members_check(d, sp500, actions),
           "rsp": rsp(d), "french": french(d, tickers)}
    del d.ret, d.mark, d.member, d.primary, d.ex, d.usd
    gc.collect()
    out["faults"] = faults(d, actions)
    (panel.store() / "panel/checks.json").write_text(json.dumps(out, indent=1, default=str))
    del d
    gc.collect()
    out["look_ahead"] = []
    for cut in ("2004-06-30", "2013-06-30"):
        for adjust in (False, True):
            out["look_ahead"].append(look_ahead(cfg, cut, adjust))
            gc.collect()
            (panel.store() / "panel/checks.json").write_text(json.dumps(out, indent=1, default=str))
