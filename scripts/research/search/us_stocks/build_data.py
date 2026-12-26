"""Point-in-time inputs of the us_stocks screens, written to the scratch folder (never the repo).

    <python> scripts/research/search/us_stocks/build_data.py panels | outer | funda | flows

Everything is cut at DEV_END before anything is computed: prices, lists, filings. ``S`` = S&P 400
and 600 of quantdesk.us_panel (dead names in, delisting table by_reason_v1); ``L`` = S&P 500
members, daily store joined with the delisted set (before 2016 mostly survivors, no delisting
returns); ``R`` = Russell 2000 members (holdings of IWM) that are in neither S&P 400 nor 600, built
like S.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
ROOT = Path(__file__).resolve().parents[4]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

DEV_END = pd.Timestamp("2021-12-31")                 # locked from 2022-01-03: nothing later is read
CUT = pd.Timestamp("2022-01-01", tz="America/New_York")
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks")

FLOWS = ["revenue", "cost_of_revenue", "gross_profit", "research_and_development",
         "selling_general_administrative", "operating_income", "interest_expense", "net_income",
         "depreciation_amortization", "operating_cash_flow", "capital_expenditure",
         "dividends_paid", "share_repurchase", "stock_issued", "debt_issued", "debt_repaid"]
LEVELS = ["cash_and_equivalents", "short_term_investments", "accounts_receivable", "inventory",
          "current_assets", "total_assets", "accounts_payable", "current_liabilities",
          "short_term_debt", "long_term_debt", "total_liabilities", "common_equity",
          "total_equity", "shares_outstanding"]
SHARES = ["shares_diluted_weighted", "eps_diluted"]
COLS = [*FLOWS, *LEVELS, *SHARES]
KINDS = {"quarter": 1, "half_year": 2, "nine_months": 3, "year": 4, "instant": 0}


def store_dir() -> Path:
    from quantdesk import store
    return Path(store.root())


# ------------------------------------------------------------------------------------ panels
def month_rows(days: pd.DatetimeIndex) -> np.ndarray:
    """Last session of each month, except the last one of the data (no next session to trade)."""
    m = days.year * 12 + days.month
    return np.flatnonzero(np.r_[m[1:] != m[:-1], False])


def small_panel(tag: str, universe: list[str], funds: list[str], without: list[str]) -> None:
    from quantdesk import store, us_panel
    from quantdesk.strategies.momentum_rotation import tbill_daily
    p = us_panel.load(universe, start="2017-01-04", end=str(DEV_END.date()), extra=funds)
    assert p.close.index[-1] <= DEV_END
    names = [c for c in p.close.columns if c not in funds]
    days = p.close.index
    member = p.member[names]
    if without:
        q = us_panel.load(without, start="2017-01-04", end=str(DEV_END.date()), verify=False)
        both = member.columns.intersection(q.member.columns)
        member = member.copy()
        member[both] = member[both] & ~q.member[both]
    path = store_dir() / "ext/us_smid_universe/clean/membership.parquet"
    m = pd.read_parquet(path, columns=["index", "date", "label", "known_from", "cik", "sector",
                                       "sector_basis"])
    index = [us_panel.load_config()["indexes"][u] for u in universe]
    m = m[m["index"].isin(index) & (m["known_from"] <= DEV_END)]
    m = m.sort_values(["known_from", "date"], kind="stable")
    from tests_x_rs_smid_map import data as smid
    cik, sector = smid.company_tables(m.assign(sector=m["sector"].where(
        m["sector"].isin(smid.CONFIG["sectors"]))), days, names)
    acts = pd.read_parquet(store_dir() / "ext/alpaca_daily/corporate_actions.parquet")
    acts = acts[acts["type"].isin(["forward_splits", "reverse_splits"])]
    acts = acts.assign(day=pd.to_datetime(acts["ex_date"]))
    acts = acts[acts["day"] <= DEV_END].drop_duplicates(["symbol", "day"])
    sym = pd.read_csv(store_dir() / "ext/us_smid_universe/clean/symbols.csv", dtype=str,
                      keep_default_na=False).set_index("label")["symbol"]
    by = {k: g for k, g in acts.groupby("symbol")}
    split = np.ones((len(days), len(names)))
    first = p.price[names].notna().to_numpy().argmax(axis=0)
    for j, n in enumerate(names):
        for r in by.get(sym.get(n, n), pd.DataFrame()).itertuples():
            at = days.searchsorted(r.day)
            if first[j] < at < len(days):
                split[at, j] = float(r.new_rate) / float(r.old_rate)
    rates = store.read_rates(store_dir()).loc[:DEV_END]
    save(tag, days, names, p.close[names], p.price[names], p.dollar_volume[names], member, cik,
         sector, np.cumprod(split, axis=0), p.suspect[names], tbill_daily(rates, days),
         p.close[funds], pd.Series(p.delisting("by_reason_v1")).reindex(names),
         pd.Series(p.delisting("strict_v1")).reindex(names), member)


def outer() -> None:
    small_panel("R", ["r2000"], ["SPY", "IWM"], ["sp400", "sp600"])


def panels() -> None:
    from tests_reversal_lowturn import data as lowturn
    from tests_x_rs_filter_map import data as second
    from tests_x_rs_smid_map import data as smid

    from quantdesk import store, us_panel
    from quantdesk.strategies.momentum_rotation import tbill_daily

    # S -----------------------------------------------------------------------------------
    p = us_panel.load(["sp400", "sp600"], start="2017-01-04", end=str(DEV_END.date()),
                      extra=["SPY", "IJH", "IJR"], fields=["open"])
    assert p.close.index[-1] <= DEV_END
    funds = p.close[["SPY", "IJH", "IJR"]]
    names = [c for c in p.close.columns if c not in funds.columns]
    days = p.close.index
    lists = smid.lists(DEV_END)
    cik, sector = smid.company_tables(lists, days, names)
    pay = pd.Series(p.delisting("by_reason_v1")).reindex(names)
    strict = pd.Series(p.delisting("strict_v1")).reindex(names)
    big = us_panel.load(["sp400"], start="2017-01-04", end=str(DEV_END.date()), verify=False)
    in400 = big.member.reindex(columns=names).fillna(False)
    acts = pd.read_parquet(store_dir() / "ext/alpaca_daily/corporate_actions.parquet")
    acts = acts[acts["type"].isin(["forward_splits", "reverse_splits"])]
    acts = acts.assign(day=pd.to_datetime(acts["ex_date"]))
    acts = acts[acts["day"] <= DEV_END].drop_duplicates(["symbol", "day"])
    sym = pd.read_csv(store_dir() / "ext/us_smid_universe/clean/symbols.csv", dtype=str,
                      keep_default_na=False).set_index("label")["symbol"]
    by = {s: g for s, g in acts.groupby("symbol")}
    split = np.ones((len(days), len(names)))
    first = p.price[names].notna().to_numpy().argmax(axis=0)
    for j, n in enumerate(names):
        for r in by.get(sym.get(n, n), pd.DataFrame()).itertuples():
            at = days.searchsorted(r.day)
            if first[j] < at < len(days):
                split[at, j] = float(r.new_rate) / float(r.old_rate)
    rates = store.read_rates(store_dir()).loc[:DEV_END]
    save("S", days, names, p.close[names], p.price[names], p.dollar_volume[names],
         p.member[names], cik, sector, np.cumprod(split, axis=0), p.suspect[names],
         tbill_daily(rates, days), funds, pay, strict, in400)

    # L -----------------------------------------------------------------------------------
    got = second.fetch("2005-01-03", DEV_END)
    prices, extra = got["prices"], got["extra"]
    days = prices.index
    assert days[-1] <= DEV_END
    names = [c for c in prices.columns if c != "SPY"]
    src = second.LAST["sources"]
    from tests_ndx_leaders import data as ndx_data
    from tests_ndx_leaders import stock_join
    j2 = stock_join.joined_panel("sp500", DEV_END, root=ndx_data.store_dir(),
                                 drop_labels=ndx_data.SECOND_CLASSES)
    symbols = src.set_index("column")["file"].to_dict()
    cum = lowturn.split_cum(names, days, DEV_END, j2.jumps, second.LAST["r2"], symbols)
    cik = second.company_numbers(src, names, days)
    none = pd.Series(0.0, index=names)
    save("L", days, names, prices[names], extra["close_raw"][names], extra["dv"][names],
         extra["member"][names], cik, extra["sector"][names].to_numpy(), cum.to_numpy(),
         pd.DataFrame(False, index=days, columns=names), got["rf"], prices[["SPY"]], none, none,
         extra["member"][names])


def save(tag, days, names, close, price, dollars, member, cik, sector, split, suspect, rf, funds,
         pay, strict, sub):
    np.savez_compressed(
        OUT / f"panel_{tag}.npz", days=days.to_numpy(), names=np.array(names, dtype=str),
        close=close.to_numpy(np.float64), price=price.to_numpy(np.float32),
        dollars=dollars.to_numpy(np.float32), member=member.to_numpy(bool),
        cik=np.asarray(cik, float), sector=np.asarray(sector, np.int16),
        split=np.asarray(split, np.float32), suspect=suspect.to_numpy(bool),
        rf=rf.reindex(days).to_numpy(float), funds=funds.reindex(days).to_numpy(float),
        fund_names=np.array(funds.columns, dtype=str), pay=pay.to_numpy(float),
        strict=strict.to_numpy(float), sub=sub.to_numpy(bool))
    print(tag, len(days), days[0].date(), days[-1].date(), len(names), "members at end",
          int(member.to_numpy()[-1].sum()), "cik share",
          round(float(np.isfinite(np.asarray(cik)[member.to_numpy()]).mean()), 3), flush=True)


def companies() -> tuple[set, pd.DatetimeIndex]:
    out, at = set(), []
    for tag in "SLR":
        z = np.load(OUT / f"panel_{tag}.npz")
        c = z["cik"]
        out |= set(np.unique(c[np.isfinite(c)]).astype(int).tolist())
        at.append(z["days"][month_rows(pd.DatetimeIndex(z["days"]))])
    return out, pd.DatetimeIndex(np.unique(np.concatenate(at)))


# -------------------------------------------------------------------------------- fundamentals
def near(keys: list[int], want: int, tol: int = 12) -> int | None:
    best = min(keys, key=lambda k: abs(k - want), default=None)
    return best if best is not None and abs(best - want) <= tol else None


def ttm(book: dict, ends: dict, p: int) -> np.ndarray:
    """Twelve months to ``p`` per column: the year itself, else year + part year - the same part a
    year before, else four quarters."""
    nf = len(COLS)
    year = book.get((4, p))
    out = year.copy() if year is not None else np.full(nf, np.nan)
    fy = [e for e in ends[4] if 60 <= p - e <= 300]
    if fy:
        y = max(fy)
        k = round((p - y) / 91.3)
        if k in (1, 2, 3) and (k, p) in book:
            q = near(ends[k], p - 365)
            if q is not None:
                out = np.where(np.isfinite(out), out, book[4, y] + book[k, p] - book[k, q])
    q4 = [near(ends[1], p - d) for d in (0, 91, 182, 273)]
    if None not in q4 and len(set(q4)) == 4:
        out = np.where(np.isfinite(out), out, sum(book[1, e] for e in q4))
    return out


def level(book: dict, ends: dict, p: int) -> np.ndarray:
    out = np.full(len(COLS), np.nan)
    for k in (0, 1, 4, 3, 2):
        v = book.get((k, p))
        if v is not None:
            out = np.where(np.isfinite(out), out, v)
    return out


def funda() -> None:
    from tests_reversal_lowturn import data as lowturn
    want, at = companies()
    folder = lowturn.sec_dir("ZipLime__company-fundamentals") / "data" / "fundamentals_wide"
    parts = []
    for path in sorted(folder.glob("**/*.parquet")):
        year = int(path.parent.name.split("=")[1])
        if not 2006 <= year <= 2021:
            continue
        t = pd.read_parquet(path, columns=["cik", "period_end", "period_kind", "form",
                                           "accepted_at", "currency", *COLS])
        t["cik"] = pd.to_numeric(t["cik"], errors="coerce")
        t = t[t["cik"].isin(want) & t["period_kind"].isin(KINDS) & t["accepted_at"].notna()
              & t["form"].astype(str).str.startswith("10-")]
        t = t[pd.to_datetime(t["accepted_at"], utc=True) < CUT]        # the locked years stay out
        parts.append(t)
    t = pd.concat(parts, ignore_index=True)
    t["accepted"] = pd.to_datetime(t["accepted_at"], utc=True).dt.tz_convert(
        "America/New_York").dt.tz_localize(None).dt.normalize()
    t["end"] = pd.to_datetime(t["period_end"]).to_numpy().astype("datetime64[D]").astype(int)
    t["k"] = t["period_kind"].map(KINDS)
    t = t[t["end"] <= t["accepted"].to_numpy().astype("datetime64[D]").astype(int)]
    t = t.sort_values(["cik", "accepted_at"], kind="stable")
    print("rows", len(t), "companies", t["cik"].nunique(), "of", len(want), flush=True)
    dei = lowturn._shares_all()
    dei = dei[dei["available"] <= DEV_END]
    dei = {c: (g["available"].to_numpy(), g["n"].to_numpy()) for c, g in dei.groupby("cik")}
    names = [f"{c}_{w}" for w in ("now", "ago") for c in COLS]
    rows = []
    stamp = at.to_numpy()
    for cik, own in t.groupby("cik", sort=False):
        book: dict = {}
        ends: dict = {k: [] for k in range(5)}
        # public by the close of day d: accepted on a day before d (evening filings count next day)
        when = np.searchsorted(stamp, own["accepted"].to_numpy(), side="right")
        k, e, v = own["k"].to_numpy(), own["end"].to_numpy(), own[COLS].to_numpy(float)
        acc = own["accepted"].to_numpy()
        i, n, last_acc = 0, len(own), None
        latest, current = None, None
        for m in range(when.min(), len(stamp)):
            fresh = False
            while i < n and when[i] <= m:
                key = (int(k[i]), int(e[i]))
                if key in book:
                    book[key] = np.where(np.isfinite(v[i]), v[i], book[key])
                else:
                    book[key] = v[i].copy()
                    ends[key[0]].append(key[1])
                last_acc, fresh = acc[i], True
                i += 1
            if fresh:
                have = [x for kk in (1, 2, 3, 4) for x in ends[kk]]
                if not have:
                    continue
                latest = max(have)
                a, b = level(book, ends, latest), ttm(book, ends, latest)
                before = near(sorted(set(have) | set(ends[0])), latest - 365)
                if before is None:
                    c = d = np.full(len(COLS), np.nan)
                else:
                    c, d = level(book, ends, before), ttm(book, ends, before)
                nf = len(FLOWS)
                q = near(ends[0] + ends[4], latest - 365)
                if q is not None:
                    c = np.where(np.isfinite(c), c, level(book, ends, q))
                current = np.r_[b[:nf], a[nf:], d[:nf], c[nf:]]
            if current is None or (stamp[m].astype("datetime64[D]").astype(int) - latest) > 230:
                continue
            s = dei.get(float(cik))
            j = -1 if s is None else np.searchsorted(s[0], stamp[m], side="left") - 1
            rows.append((stamp[m], cik, latest, last_acc, s[1][j] if j >= 0 else np.nan,
                         s[0][j] if j >= 0 else np.datetime64("NaT"), *current))
    f = pd.DataFrame(rows, columns=["date", "cik", "period", "accepted", "dei", "dei_day", *names])
    f["period"] = pd.to_datetime(f["period"], unit="D")
    f.to_parquet(OUT / "funda.parquet")
    print("month rows", len(f), flush=True)
    print(f[names].notna().mean().round(2).to_string())


# ------------------------------------------------------------------- insiders and institutions
def flows() -> None:
    want, at = companies()
    ext = store_dir() / "ext"
    t = pd.read_parquet(ext / "sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["issuer_cik", "insider_cik", "logical_transaction_id", "revision",
                                 "knowledge_date", "transaction_date", "transaction_code",
                                 "is_officer", "is_director", "price", "transaction_value"])
    t["cik"] = pd.to_numeric(t["issuer_cik"], errors="coerce")
    t = t[t["cik"].isin(want) & (t["knowledge_date"] < CUT)]
    t = t[(t["is_officer"].fillna(False) | t["is_director"].fillna(False)) & (t["price"] > 0)
          & t["transaction_value"].between(1_000, 50_000_000)]
    t = t.sort_values(["logical_transaction_id", "revision"]).drop_duplicates(
        "logical_transaction_id", keep="first")
    t["day"] = t["knowledge_date"].dt.tz_convert("America/New_York").dt.tz_localize(None) \
        .dt.normalize()
    late = (t["day"] - pd.to_datetime(t["transaction_date"])).dt.days
    t = t[late.between(0, 30)]
    rows = []
    for d in at:
        w = t[(t["day"] < d) & (t["day"] >= d - pd.Timedelta(days=90))]
        b, s = w[w["transaction_code"] == "P"], w[w["transaction_code"] == "S"]
        g = pd.DataFrame({"buyers": b.groupby("cik")["insider_cik"].nunique(),
                          "bought": b.groupby("cik")["transaction_value"].sum(),
                          "sellers": s.groupby("cik")["insider_cik"].nunique(),
                          "sold": s.groupby("cik")["transaction_value"].sum()}).fillna(0.0)
        rows.append(g.assign(date=d).reset_index())
    pd.concat(rows).to_parquet(OUT / "insiders.parquet")
    h = pd.read_parquet(ext / "sec_13f/clean/features.parquet",
                        columns=["issuer_cik", "cusip", "period_of_report", "knowledge_date",
                                 "n_managers", "n_new", "n_exits", "shares_total",
                                 "shares_change_qoq"])
    h["cik"] = pd.to_numeric(h["issuer_cik"], errors="coerce")
    h = h[h["cik"].isin(want) & (h["knowledge_date"] < CUT)]
    h["day"] = h["knowledge_date"].dt.tz_convert("America/New_York").dt.tz_localize(None) \
        .dt.normalize()
    h["period"] = pd.to_datetime(h["period_of_report"])
    h = h.sort_values("knowledge_date", kind="stable")
    rows = []
    for d in at[at >= "2013-09-01"]:
        full = h[(h["day"] < d) & (h["period"] <= d - pd.Timedelta(days=46))
                 & (h["period"] > d - pd.Timedelta(days=240))]
        one = full.drop_duplicates(["cusip", "period"], keep="last")
        one = one.sort_values("n_managers").drop_duplicates(["cik", "period"], keep="last")
        now = one["period"].max()
        a = one[one["period"] == now].set_index("cik")
        prior = one[one["period"] == now - pd.offsets.QuarterEnd(1)].set_index("cik")
        g = a[["n_managers", "n_new", "n_exits", "shares_total"]].join(
            prior[["n_managers", "shares_total"]], rsuffix="_before")
        rows.append(g.assign(date=d).reset_index())
    pd.concat(rows).to_parquet(OUT / "holders.parquet")
    print("insiders and holders written")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for step in sys.argv[1:]:
        {"panels": panels, "outer": outer, "funda": funda, "flows": flows}[step]()
