"""Data of reversal_lowturn: the fetch functions that ``bench.guard`` calls and the data check.
Nothing here computes a result, and no series from here may be written into the repository.

``fetch(start, end) -> {"prices", "rf", "extra"}``: the panel of ``learned_weights_v2`` (joined
S&P 500 panel with rule R2; R1 is applied in the rule) plus

* ``split_cum``  product of the split ratios up to each day (store: from
  ``stockpanel.later_split_product``; delisted set: its split rows, the join's repaired jumps and
  R2);
* ``cik``        decision date x stock, from the security-master ticker spans;
* ``shares``     cover-page share counts (available = filing date);
* ``industry``   ZipLime SIC spans (available = first filing that states it);
* ``events``     8-K item 2.02 reaction days (available = d0);
* ``vix``        FRED VIXCLS by observation day (reporting only).

:func:`fetch_french` and :func:`fetch_osap` are the replication sets (for the reader).
"""

from __future__ import annotations

from functools import lru_cache

import loaders_factors
import loaders_stocks
import loaders_xasset as xa
import numpy as np
import pandas as pd
from bench import series
from tests_learned_weights.rule import month_end_rows
from tests_learned_weights_v2 import data as v2
from tests_mom_div import nyse_calendar, stockpanel
from tests_ndx_leaders import stock_join

from . import rule

CONFIG = rule.CONFIG
UNFORESEEN = ("2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2012-10-29", "2012-10-30")
#: what the last call of :func:`fetch` knew (join, for the data check)
LAST: dict = {}
store_dir = v2.store_dir


def sec_dir(name: str):
    return store_dir() / "ext" / "sec_fundamentals" / "raw" / name


def normal(ticker: str) -> str:
    return str(ticker).strip().upper().replace(".", "-").replace("/", "-")


# ------------------------------------------------------------------------------ share basis
def split_cum(joined_names, days: pd.DatetimeIndex, end, jumps: pd.DataFrame, r2: list,
              symbols: dict) -> pd.DataFrame:
    """Product of the split ratios from the first day up to each day, per column."""
    ok = {"acknowledge_unapproved": True}
    splits = loaders_stocks.load_splits(**ok)
    splits = splits[splits["ex_date"] <= pd.Timestamp(end)]
    by_symbol = {s: g for s, g in splits.groupby("symbol")}
    repaired: dict[str, list] = {}
    for row in jumps.itertuples():                    # the join's own repairs (within 1%)
        if row.set_to_zero:
            repaired.setdefault(row.column, []).append((row.date, 1.0 / (1.0 + row.raw_move)))
    for one in r2:
        if one["repaired"]:
            n = one["n"]
            repaired.setdefault(one["column"], []).append(
                (one["date"], float(n) if n > 0 else 1.0 / abs(n)))
    out = {}
    for name in joined_names:
        if stock_join.SUFFIX in name:
            ratio = np.ones(len(days))
            own = by_symbol.get(symbols[name])
            events = [] if own is None else list(zip(own["ex_date"], own["ratio"], strict=True))
            for day, value in [*events, *repaired.get(name, [])]:
                at = int(days.searchsorted(pd.Timestamp(day), side="left"))
                if 0 < at < len(days) and value > 0:
                    ratio[at] *= float(value)
            out[name] = np.cumprod(ratio)
        else:
            later = stockpanel.later_split_product(name, end, store_dir())
            if not len(later):
                out[name] = np.ones(len(days))
                continue
            cum = later.iloc[0] / later
            out[name] = cum.reindex(days, method="ffill").fillna(1.0).to_numpy()
    return pd.DataFrame(out, index=days)


# ---------------------------------------------------------------------------------- company
@lru_cache(maxsize=1)
def ticker_spans() -> pd.DataFrame:
    table = pd.read_parquet(
        sec_dir("ZipLime__security-master") / "data" / "identifiers" / "part-00000.parquet",
        columns=["cik", "kind", "value", "valid_from", "valid_to", "observations"])
    table = table[table["kind"] == "ticker"]
    return pd.DataFrame({"cik": table["cik"].astype(int).to_numpy(),
                         "ticker": [normal(v) for v in table["value"]],
                         "start": pd.to_datetime(table["valid_from"]).to_numpy(),
                         "stop": pd.to_datetime(table["valid_to"]).to_numpy(),
                         "observations": table["observations"].to_numpy()})


def cik_table(names: dict, days: pd.DatetimeIndex, spans: pd.DataFrame) -> pd.DataFrame:
    """``names``: column -> set of tickers. Per decision day the CIK of the span with the most
    observations among those (widened by 400 days at each end) that cover the day."""
    pad = pd.Timedelta(days=int(CONFIG["identity"]["span_pad_days"]))
    groups = {t: g for t, g in spans.groupby("ticker")}
    at = days[month_end_rows(days)]
    out = np.full((len(at), len(names)), np.nan)
    for j, tickers in enumerate(names.values()):
        parts = [groups[t] for t in sorted(tickers) if t in groups]
        if not parts:
            continue
        own = pd.concat(parts).sort_values(["observations", "cik"], ascending=[False, True],
                                           kind="stable")
        lo, hi = (own["start"] - pad).to_numpy(), (own["stop"] + pad).to_numpy()
        cik = own["cik"].to_numpy()
        for i, day in enumerate(at.to_numpy()):
            covers = (lo <= day) & (day <= hi)
            if covers.any():
                out[i, j] = cik[np.argmax(covers)]
    return pd.DataFrame(out, index=pd.DatetimeIndex(at, name="date"), columns=list(names))


# ----------------------------------------------------------------------------------- tables
@lru_cache(maxsize=1)
def _shares_all() -> pd.DataFrame:
    table = pd.read_parquet(
        sec_dir("DenyTranDFW__edgar_xbrl_companyfacts")
        / "EntityCommonStockSharesOutstanding.parquet",
        columns=["end", "filed", "val_text", "source_folder"])
    out = pd.DataFrame({
        "cik": pd.to_numeric(table["source_folder"].str.slice(3, 13), errors="coerce"),
        "available": pd.to_datetime(table["filed"], errors="coerce"),
        "stated": pd.to_datetime(table["end"], errors="coerce"),
        "n": pd.to_numeric(table["val_text"], errors="coerce")})
    del table
    out = out.dropna(subset=["cik", "available", "n"])
    out = out[out["n"] > 0]
    out = out.sort_values(["cik", "available", "stated"], kind="stable")
    out = out.drop_duplicates(["cik", "available"], keep="last")   # ties: the latest end
    return out[["cik", "available", "n"]].astype({"cik": float}).reset_index(drop=True)


@lru_cache(maxsize=1)
def _industry_all() -> pd.DataFrame:
    table = pd.read_parquet(
        sec_dir("ZipLime__industry-classification") / "data" / "spans" / "part-00000.parquet",
        columns=["cik", "valid_from", "observations", "industry_code", "sector_code"])
    table = table.dropna(subset=["industry_code", "sector_code"])
    codes = {c: float(k) for k, c in enumerate(sorted(table["industry_code"].unique()))}
    sectors = {c: float(k) for k, c in enumerate(sorted(table["sector_code"].unique()))}
    out = pd.DataFrame({"cik": table["cik"].astype(float),
                        "available": pd.to_datetime(table["valid_from"]),
                        "observations": table["observations"],
                        "industry": table["industry_code"].map(codes),
                        "sector": table["sector_code"].map(sectors)})
    out = out.sort_values(["cik", "available", "observations"], kind="stable")
    out = out.drop_duplicates(["cik", "available"], keep="last")
    return out[["cik", "available", "industry", "sector"]].reset_index(drop=True)


def reaction_days(accepted: pd.Series, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """``day`` (New York day of acceptance) and ``d0``: that day if it is a session and the time
    is before 16:00, else the next session. ``accepted``: tz-aware timestamps."""
    ny = accepted.dt.tz_convert("America/New_York").dt.tz_localize(None)
    day = ny.dt.normalize()
    early = (ny.dt.hour < int(CONFIG["events"]["close_hour"])) & day.isin(sessions)
    at = np.where(early, sessions.searchsorted(day, side="left"),
                  sessions.searchsorted(day, side="right"))
    return pd.DataFrame({"day": day, "d0": sessions[np.minimum(at, len(sessions) - 1)]},
                        index=accepted.index)


@lru_cache(maxsize=1)
def _events_raw() -> pd.DataFrame:
    parts = [pd.read_parquet(path, columns=["cik", "accepted_at", "is_amendment"],
                             filters=[("item_code", "==", CONFIG["events"]["item"])])
             for path in sorted((sec_dir("ZipLime__sec-8k-events") / "data" / "items")
                                .glob("*.parquet"))]
    table = pd.concat(parts, ignore_index=True)
    return table[~table["is_amendment"] & table["accepted_at"].notna()]


def events_table(end) -> pd.DataFrame:
    """One row per CIK and New York day of acceptance (the first filing of the day)."""
    table = _events_raw().sort_values("accepted_at", kind="stable")
    planned = nyse_calendar.planned_sessions("2004-01-02", pd.Timestamp(end)
                                             + pd.Timedelta(days=30))
    sessions = planned.difference(pd.DatetimeIndex(UNFORESEEN))
    days = reaction_days(table["accepted_at"], sessions)
    out = pd.DataFrame({"cik": table["cik"].astype(float), "day": days["day"],
                        "available": days["d0"]})
    out = out.drop_duplicates(["cik", "day"], keep="first")
    out = out[out["available"] <= pd.Timestamp(end)]
    return out[["cik", "available"]].sort_values(["cik", "available"]).reset_index(drop=True)


# ------------------------------------------------------------------------------------ panel
def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period)."""
    end = pd.Timestamp(end)
    raw = v2.fetch(None, end)
    join = dict(v2.LAST_JOIN)
    prices, extra = raw["prices"], dict(raw["extra"])
    days = prices.index
    sources = join["sources"].set_index("column")
    names = [c for c in prices.columns if c != rule.BENCH]
    symbols = {c: sources.at[c, "file"] for c in names}
    tickers = {c: {normal(t) for t in [*str(sources.at[c, "labels"]).split(","),
                                       sources.at[c, "file"]]} for c in names}
    extra["split_cum"] = split_cum(names, days, end, join["jumps"], join["r2"], symbols)
    extra["cik"] = cik_table(tickers, days, ticker_spans())
    wanted = pd.unique(extra["cik"].to_numpy().ravel())
    for key, table in (("shares", _shares_all()), ("industry", _industry_all()),
                       ("events", events_table(end))):
        table = table[table["cik"].isin(wanted) & (table["available"] <= end)]
        extra[key] = table.reset_index(drop=True)
    vix = xa.load_fred("VIXCLS", as_of_available=False)["VIXCLS"].dropna()
    vix.index.name = "date"
    extra["vix"] = vix.loc[:end].rename("vix")
    factors = loaders_factors.french_us_factors("daily", "all")[
        ["mkt_rf", "smb", "hml", "rmw", "cma", "mom", "st_rev"]]
    extra["factors"] = factors.loc[:end].dropna()
    LAST.clear()
    LAST.update(join)
    return {"prices": prices, "rf": raw["rf"], "extra": extra}


# ------------------------------------------------------------------------------ replication
BIG = ["BIG LoPRIOR", "ME5 PRIOR2", "ME5 PRIOR3", "ME5 PRIOR4", "BIG HiPRIOR"]
DECILES = [f"{k:02d}" for k in range(1, 11)]


def _levels(returns: pd.DataFrame, step) -> pd.DataFrame:
    first = returns.index[0] - step
    return series.levels(returns.reindex(returns.index.insert(0, first)))


def fetch_french(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    end = pd.Timestamp(end)
    table = loaders_factors.load_french("25_portfolios_me_prior_1_0", "vw_returns_monthly")
    returns = table[BIG].loc[:end].dropna()
    prices = _levels(returns, pd.offsets.MonthEnd(1))
    prices.index.name = "date"
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"), "extra": {}}


def fetch_osap(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader): daily deciles, value
    weighted (prices) and equal weighted, the monthly table without the smallest fifth, and
    French's lowest decile for the label check."""
    end = pd.Timestamp(end)
    load = loaders_factors.load_osap_ports
    vw = load("STreversal", variant="ctspredictordecilevw", daily=True)[DECILES].loc[:end]
    prices = _levels(vw.dropna(), pd.offsets.BDay(1))
    prices.index.name = "date"
    ew = load("STreversal", variant="ctspredictordecile", daily=True)[DECILES].loc[:end]
    screened = load("STreversal", variant="liqscreen_me_gt_nyse20pct").loc[:end]
    french = loaders_factors.load_french("10_portfolios_prior_1_0", "vw_returns_monthly")
    extra = {}
    for key, table in (("ew", ew), ("screened", screened), ("french_low", french.loc[:end])):
        table = table.copy()
        table.index.name = "date"
        extra[key] = table
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"), "extra": extra}


# ------------------------------------------------------------------------------- data check
def check(panel, m: rule.Market, crosses: list) -> dict:
    """Coverage counts only: no return leaves this function."""
    days = m.days
    planned = nyse_calendar.planned_sessions(days[0], days[-1])
    rows = []
    for c in crosses:
        rows.append({"date": days[c.row], **c.counts,
                     "low_fifth": rule.ceil_share(0.2, len(c.cols)),
                     "low_two_fifths": rule.ceil_share(0.4, len(c.cols))})
    table = pd.DataFrame(rows).set_index("date").fillna(0)
    judged = table[table["universe"] > 0]

    def spread(x: pd.Series) -> dict:
        return {"min": int(x.min()), "median": float(x.median()), "max": int(x.max())}

    has = np.isfinite(m.close)
    years = {}
    for year in sorted(set(days.year)):
        if year < 2011:
            continue
        part = days.year == year
        flag = m.member[part]
        absent = 0
        for one in LAST.get("missing", pd.DataFrame()).itertuples():
            stop = days[-1] + pd.Timedelta(days=1) if pd.isna(one.end) else one.end
            absent += int(((days >= one.start) & (days < stop) & part).sum())
        with_close = float((flag & has[part]).sum())
        years[str(year)] = {
            "member_days_with_a_price": with_close / max(flag.sum() + absent, 1),
            "universe_median": float(judged.loc[judged.index.year == year, "universe"].median())}
    events = panel.extra["events"]
    recent = events[events["available"] >= pd.Timestamp("2011-01-01")]
    per_year = recent.groupby([recent["cik"], recent["available"].dt.year]).size()
    cik = panel.extra["cik"]
    return {
        "first": str(days[0].date()), "last": str(days[-1].date()), "sessions": len(days),
        "planned_but_absent": [str(d.date()) for d in planned.difference(days)
                               if str(d.date()) not in UNFORESEEN],
        "decisions": len(table), "decisions_with_a_universe": len(judged),
        "names_a_month": {k: spread(judged[k]) for k in table.columns},
        "name_months": {k: int(table[k].sum()) for k in table.columns},
        "by_year": years,
        "events": len(events), "events_per_company_year_mean": float(per_year.mean()),
        "columns": int(len(m.names)),
        "columns_from_delisted_set": int(sum(stock_join.SUFFIX in n for n in m.names)),
        "columns_without_any_cik": int(cik.isna().all().sum()),
        "r2_repairs": int(sum(one["repaired"] for one in LAST.get("r2", []))),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
        "vix_stress_months": int(sum(
            panel.extra["vix"].asof(days[c.row]) >= CONFIG["stress_vix"]
            for c in crosses if len(c.cols))),
    }


def problems(checked: dict) -> list[str]:
    out = []
    if checked["planned_but_absent"]:
        out.append(f"sessions absent: {checked['planned_but_absent'][:5]}")
    if not checked["decisions_with_a_universe"]:
        out.append("no decision with a universe")
    elif checked["names_a_month"]["universe"]["min"] < 50:
        out.append("a decision has fewer than 50 names in the universe")
    return out
