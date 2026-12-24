"""Real data of the second map, as ``bench.guard`` wants it, its check (counts and dates only), the
daily values from minute bars, and the panel for the data reading (plan, section 6).

``fetch(start, end)`` returns prices, T-bills and, as dated day x stock frames, membership,
sector, close as traded, traded dollar volume, results days, sales growth and its change, insider
buys and the change in 13F managers; every value stands on the row from which it was public.
"""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import loaders_xasset as xa
import numpy as np
import pandas as pd
from tests_learned_weights import data as v1
from tests_learned_weights_v2 import data as v2
from tests_learned_weights_v2 import rule as v2_rule
from tests_ndx_leaders import data as ndx_data
from tests_ndx_leaders import stock_join
from tests_reversal_lowturn import data as lowturn
from tests_x_rs_onset_map import core
from tests_x_rs_onset_map import data as first_map

from quantdesk import minute_store
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import inputs
from .panel import CONFIG, MINUTES, Panel, Study

LAST: dict = {}
NEW = ".new"


def ext(name: str) -> Path:
    return Path(ndx_data.store_dir()) / "ext" / name


def tickers_of(sources: pd.DataFrame) -> dict[str, list[str]]:
    return {r.column: [*str(r.labels).split(","), str(r.file)] for r in sources.itertuples()}


def company_numbers(sources: pd.DataFrame, columns, days: pd.DatetimeIndex) -> np.ndarray:
    """CIK per day and column, as the first map's sector labels read it."""
    names = {c: {lowturn.normal(x) for x in own} for c, own in tickers_of(sources).items()}
    cik = lowturn.cik_table({c: names[c] for c in columns}, days, lowturn.ticker_spans())
    return cik.bfill().reindex(days).ffill().bfill().to_numpy(dtype=float)


# ------------------------------------------------------------------------------------ filings
def results_days(company: np.ndarray, days: pd.DatetimeIndex, end) -> np.ndarray:
    table = lowturn.events_table(end)
    rows = days.get_indexer(pd.DatetimeIndex(table["available"]))
    out = np.zeros(company.shape, dtype=bool)
    groups = {c: r[r >= 0] for c, r in pd.Series(rows).groupby(table["cik"].to_numpy())
              .apply(lambda x: x.to_numpy()).items()}
    for j in range(company.shape[1]):
        for c in np.unique(company[:, j][np.isfinite(company[:, j])]):
            r = groups.get(c)
            if r is not None and len(r):
                own = r[company[r, j] == c]
                out[own, j] = True
    return out


def filed_sales(companies: set, end) -> pd.DataFrame:
    folder = lowturn.sec_dir("ZipLime__company-fundamentals") / "data" / "fundamentals_wide"
    parts = []
    for path in sorted(folder.glob("**/*.parquet")):
        t = pd.read_parquet(path, columns=["cik", "period_end", "period_kind", "accepted_at",
                                           "revenue"])
        t = t[(t["period_kind"] == "quarter") & (t["revenue"] > 0) & t["accepted_at"].notna()]
        t["cik"] = pd.to_numeric(t["cik"], errors="coerce")
        parts.append(t[t["cik"].isin(companies)])
    t = pd.concat(parts, ignore_index=True)
    t["accepted"] = pd.to_datetime(t["accepted_at"], utc=True)
    t = t[t["accepted"] <= pd.Timestamp(end, tz="America/New_York") + pd.Timedelta(days=1)]
    return t[["cik", "period_end", "accepted", "revenue"]]


def filed_trades(companies: set, end) -> pd.DataFrame:
    t = pd.read_parquet(ext("sec_insider_trading") / "clean" / "open_market_trades.parquet",
                        columns=["issuer_cik", "logical_transaction_id", "revision",
                                 "knowledge_date", "transaction_code", "is_officer", "is_director",
                                 "price", "transaction_value"])
    t["cik"] = pd.to_numeric(t["issuer_cik"], errors="coerce")
    t = t[t["cik"].isin(companies)
          & (t["knowledge_date"] <= pd.Timestamp(end, tz="America/New_York")
             + pd.Timedelta(days=1))]
    return pd.DataFrame({
        "cik": t["cik"], "id": t["logical_transaction_id"], "revision": t["revision"],
        "accepted": t["knowledge_date"], "code": t["transaction_code"],
        "insider": t["is_officer"].fillna(False).astype(bool)
        | t["is_director"].fillna(False).astype(bool),
        "price": t["price"], "value": t["transaction_value"]}).reset_index(drop=True)


def filed_holdings(companies: set, end) -> pd.DataFrame:
    t = pd.read_parquet(ext("sec_13f") / "clean" / "features.parquet",
                        columns=["issuer_cik", "cusip", "period_of_report", "knowledge_date",
                                 "n_managers"])
    t["cik"] = pd.to_numeric(t["issuer_cik"], errors="coerce")
    t = t[t["cik"].isin(companies)
          & (t["knowledge_date"] <= pd.Timestamp(end, tz="America/New_York")
             + pd.Timedelta(days=1))]
    return pd.DataFrame({"cik": t["cik"], "cusip": t["cusip"],
                         "period": pd.to_datetime(t["period_of_report"]),
                         "accepted": t["knowledge_date"], "managers": t["n_managers"]})


def undo_r2(close: pd.DataFrame, listed: list[dict], exempt) -> pd.DataFrame:
    """``close`` without the rescaling that rule R2 made on the exempted stock-days. A named day
    inside the data that R2 did not rescale is an error, not a silent no-op."""
    close = close.copy()
    for column, date in exempt:
        day = pd.Timestamp(date)
        if day > close.index[-1]:
            continue
        case = [x for x in listed if x["column"] == column and pd.Timestamp(x["date"]) == day
                and x["repaired"]]
        if len(case) != 1:
            raise ValueError(f"{column} {date}: rule R2 rescaled nothing here")
        n = case[0]["n"]
        close.loc[day:, column] /= float(n) if n > 0 else 1.0 / abs(n)
    return close


def alpaca_closes(symbol: str) -> dict[str, pd.Series]:
    """Raw closes from Alpaca: of the daily set and the last regular bars of the minute set. Both,
    because they can differ (MRO on 9 March 2020: 4.08 and 3.59; the delisted set has 3.63)."""
    out = {}
    path = ext("alpaca_daily") / "bars" / "raw" / f"{symbol}.parquet"
    if path.exists():
        own = pd.read_parquet(path, columns=["ts", "close"])
        out["daily"] = own.set_index("ts")["close"].sort_index()
    own = pd.read_parquet(ext("alpaca_minutes") / "checks" / "daily.parquet",
                          columns=["ticker", "date", "last"], filters=[("ticker", "==", symbol)])
    if len(own):
        out["minute"] = own.set_index("date")["last"].sort_index()
    return out


def r2_against_alpaca(listed: list[dict], sources: pd.DataFrame) -> list[dict]:
    """Every rescaling of rule R2 from 2016 on beside Alpaca's raw closes of the two days. Real =
    one of Alpaca's sets shows the same raw move and its corporate actions hold no split."""
    c = CONFIG["r2"]
    cases = [x for x in listed if x["repaired"]
             and pd.Timestamp(x["date"]) >= pd.Timestamp(c["check_from"])]
    actions = pd.read_parquet(ext("alpaca_minutes") / "corporate_actions.parquet",
                              columns=["type", "symbol", "ex_date"])
    actions = actions[actions["type"].str.contains("split")]
    symbols = sources.set_index("column")["file"]
    exempt = {(a, pd.Timestamp(b)) for a, b in c["exempt"]}
    out = []
    for case in cases:
        day, symbol = pd.Timestamp(case["date"]), str(symbols[case["column"]])
        closes, same = {}, False
        for kind, own in alpaca_closes(symbol).items():
            before, after = own[own.index < day].iloc[-1:], own[own.index == day]
            if len(before) and len(after):
                closes[kind] = [float(before.iloc[0]), float(after.iloc[0])]
                move = np.log(closes[kind][1] / closes[kind][0])
                same |= abs(move - np.log1p(case["raw_move"])) < c["same_move"]
        split = bool(((actions["symbol"] == symbol)
                      & (actions["ex_date"] == str(day.date()))).any())
        out.append({"column": case["column"], "date": str(day.date()),
                    "set_move": float(case["raw_move"]), "alpaca_closes": closes,
                    "alpaca_lists_a_split": split,
                    "real": bool(same and not split), "exempt": (case["column"], day) in exempt})
    return out


def fetch(start, end) -> dict:
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel("sp500", end, root=ndx_data.store_dir(),
                                     drop_labels=ndx_data.SECOND_CLASSES, with_bars=True)
    dollar = joined.close_raw * joined.bars["volume"]
    close, listed = v2.apply_r2(joined.close, dollar, joined.jumps)
    close = undo_r2(close, listed, CONFIG["r2"]["exempt"])
    days, columns = close.index, list(close.columns)
    prices = close.copy()
    spy = xa.load_etf_panel("adj_close", ["SPY"], end=str(end.date()))
    prices["SPY"] = spy["SPY"].reindex(days)
    rf = tbill_daily(quant_store.read_rates(ndx_data.store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    company = company_numbers(joined.sources, columns, days)
    companies = set(np.unique(company[np.isfinite(company)]).tolist())
    sales = inputs.sales_tables(filed_sales(companies, end), days)
    tables = {
        "results": results_days(company, days, end),
        "sales_growth": inputs.spread(sales["sales_growth"], company),
        "sales_change": inputs.spread(sales["sales_change"], company),
        "insider": inputs.spread(inputs.insider_table(filed_trades(companies, end), days,
                                                      companies), company),
        "breadth": inputs.spread(inputs.breadth_table(filed_holdings(companies, end), days),
                                 company)}
    extra = {"member": joined.member,
             "sector": first_map.sector_table(joined.sources, columns, days),
             "close_raw": joined.close_raw, "dv": v1.traded_dollar_volume(joined, end),
             **{k: pd.DataFrame(v, index=days, columns=columns) for k, v in tables.items()}}
    for frame in extra.values():
        frame.index.name = "date"
    LAST.clear()
    LAST.update(sources=joined.sources, missing=joined.missing, r2=listed)
    return {"prices": prices, "rf": rf, "extra": extra}


def from_panel(prices: pd.DataFrame, extra: dict, minutes: dict | None = None) -> Panel:
    data = first_map.from_panel(prices, extra)
    pick = {k: extra[k].reindex(index=prices.index, columns=data.names).to_numpy()
            for k in ("dv", "results", "sales_growth", "sales_change", "insider", "breadth",
                      "close_raw")}
    return Panel(data, minutes=minutes, **{k: v.astype(bool if k == "results" else float)
                                           for k, v in pick.items()})


# -------------------------------------------------------------------------------- minute bars
def minute_labels(names, sources: pd.DataFrame) -> list[str | None]:
    have = set(minute_store.tickers(ndx_data.store_dir(), "alpaca"))
    own = tickers_of(sources)
    return [next((x for x in own.get(c, []) if x in have), None) for c in names]


def minute_tables(names, sources: pd.DataFrame, days: pd.DatetimeIndex, cache: Path,
                  say=print) -> dict:
    """name -> day x (stocks, SPY). Read once per series; ``cache``: private folder, one file per
    label and end date."""
    cache.mkdir(parents=True, exist_ok=True)
    root, end = ndx_data.store_dir(), str(days[-1].date())
    labels = [*minute_labels(names, sources), "SPY"]
    calendar = minute_store.sessions(None, end, root, source="alpaca")
    out = {k: np.full((len(days), len(labels)), np.nan) for k in MINUTES}
    for j, label in enumerate(labels):
        if label is None:
            continue
        path = cache / f"{label.replace('/', '_')}_{end}.parquet"
        if not path.exists():
            bars = minute_store.read_bars(label, None, end, adjusted=False, store=root,
                                          source="alpaca")
            inputs.minute_values(bars, calendar).to_parquet(path)
        own = pd.read_parquet(path).reindex(days)
        for k in MINUTES:
            out[k][:, j] = own[k].to_numpy(dtype=float)
        if (j + 1) % 100 == 0:
            say(f"minute bars: {j + 1} of {len(labels)} series")
    return out


# ------------------------------------------------------------------------------ data reading
def archive_returns(label: str, days: pd.DatetimeIndex, daily: pd.DataFrame,
                    events: pd.DataFrame, cash: pd.DataFrame) -> tuple[pd.Series, list[str]]:
    """Total-return factor (1 + return) per session from the archive's last regular bars; the series
    ends where a distribution of unknown size falls."""
    own = daily[daily["ticker"] == label].set_index("date")["last"].sort_index()
    own = own[own.index.isin(days) & own.notna()]
    listed = []
    moves = events[(events["ticker"] == label) & events["kind"].isin(["split", "distribution"])]
    factor = pd.Series(1.0, index=own.index)
    for r in moves.itertuples():
        at = own.index.searchsorted(pd.Timestamp(r.date))
        if at >= len(own):
            continue
        if not np.isfinite(r.factor):
            own, factor = own.iloc[:at], factor.iloc[:at]
            day = pd.Timestamp(r.date).date()
            listed.append(f"{label} {day}: distribution of unknown size, cut")
            break
        factor.iloc[at] *= r.factor
    state = json.loads((ext("alpaca_minutes") / "state" / f"{label}.json").read_text())
    paid = pd.Series(0.0, index=own.index)
    for symbol, lo, hi in state["parts"]:
        part = cash[cash["symbol"] == symbol]
        when = pd.to_datetime(part["ex_date"])
        inside = (when >= pd.Timestamp(lo)) & ((when < pd.Timestamp(hi)) if hi else True)
        for day, rate in zip(when[inside], part["rate"][inside], strict=True):
            at = own.index.searchsorted(day)
            if at < len(own):
                paid.iloc[at] += rate
    out = (own * factor + paid) / own.shift(1)
    return out, listed


def better_panel(panel: Panel, sources: pd.DataFrame, missing: pd.DataFrame) -> tuple[Panel, dict]:
    """The panel with every delisted-set series continued from July 2017 on the archive's closes and
    the members without a price added."""
    data, days = panel.data, panel.data.days
    folder = ext("alpaca_minutes")
    daily = pd.read_parquet(folder / "checks" / "daily.parquet", columns=["ticker", "date", "last"])
    events = pd.read_parquet(folder / "events.parquet")
    cash = pd.read_parquet(folder / "corporate_actions.parquet",
                           columns=["type", "symbol", "ex_date", "rate"])
    cash = cash[(cash["type"] == "cash_dividends") & cash["ex_date"].notna()]
    start = int(days.searchsorted(pd.Timestamp(CONFIG["data_reading"]["from"])))
    labels = dict(zip(data.names, minute_labels(data.names, sources), strict=True))
    close, notes, replaced = data.close.copy(), [], []
    for j, name in enumerate(data.names):
        if stock_join.SUFFIX not in name or labels[name] is None \
                or not np.isfinite(close[start:, j]).any():
            continue
        step, listed = archive_returns(labels[name], days, daily, events, cash)
        notes += listed
        step = step.reindex(days).to_numpy()
        before = np.flatnonzero(np.isfinite(close[:start, j]))
        if not len(before):
            step = np.where(np.arange(len(days)) >= start, step, np.nan)
            level = 100.0
        else:
            level = close[before[-1], j]
        new = np.full(len(days) - start, np.nan)
        for k in range(start, len(days)):
            if np.isfinite(step[k]):
                level *= step[k]
                new[k - start] = level
        close[start:, j] = new
        replaced.append(name)
    late = missing[missing["end"].isna()
                   | (missing["end"] > pd.Timestamp(CONFIG["data_reading"]["missing_after"]))]
    have = set(minute_store.tickers(ndx_data.store_dir(), "alpaca"))
    add, member, names = [], [], []
    for r in late.itertuples():
        if r.label not in have:
            continue
        step, listed = archive_returns(r.label, days, daily, events, cash)
        notes += listed
        add.append(100 * step.fillna(1.0).cumprod().reindex(days).to_numpy())
        live = (days >= r.start) & (True if pd.isna(r.end) else days < r.end)
        member.append(np.asarray(live))
        names.append(f"{r.label}{NEW}")
    if names:
        src = pd.DataFrame({"column": names, "labels": [n[:-len(NEW)] for n in names],
                            "file": [n[:-len(NEW)] for n in names]})
        sector = first_map.sector_table(src, names, days).to_numpy()
        close = np.column_stack([close, *add])
        seen_member = np.column_stack([data.member, *member])
        sectors = np.column_stack([data.sector, sector])
    else:
        seen_member, sectors = data.member, data.sector
    all_names = [*data.names, *names]
    (seen,), _ = v2_rule.carry(close, (), v2_rule.from_delisted_set(all_names))
    new = core.Data(days, all_names, close, seen, seen_member, sectors, data.spy)
    wide = {}
    for k in ("dv", "results", "sales_growth", "sales_change", "insider", "breadth", "close_raw"):
        table = getattr(panel, k)
        fill = np.full((len(days), len(names)), False if table.dtype == bool else np.nan)
        wide[k] = np.column_stack([table, fill]).astype(table.dtype)
    return replace(panel, data=new, minutes=None, **wide), {
        "replaced": len(replaced), "added": [n[:-len(NEW)] for n in names], "cut": notes}


# -------------------------------------------------------------------------------------- check
def check(panel: Panel) -> dict:
    """Coverage; no return leaves this function."""
    study = Study(panel)
    f, days = study.f, panel.data.days
    planned = {"onset_63": 5478, "onset_126": 3250, "level_126": 7120}
    counts = {k: int((f.year[e.t] >= CONFIG["first_year"]).sum()) for k, e in study.bases.items()}
    problems = [f"{k}: {counts[k]} events, the plan counted {n}" for k, n in planned.items()
                if abs(counts[k] - n) > 0.01 * n]
    r2 = r2_against_alpaca(LAST["r2"], LAST["sources"]) if LAST else []
    problems += [f"R2 rescaled a real move: {x['column']} {x['date']}" for x in r2
                 if x["real"] != x["exempt"]]
    if not np.isfinite(panel.data.spy).all():
        problems.append("SPY has a session without a close")
    rows = np.flatnonzero(f.month_end & (f.year >= CONFIG["first_year"]))
    own = f.eligible[rows]
    share = {}
    for k in ("dv", "sales_change", "insider", "breadth"):
        good = np.isfinite(getattr(panel, k)[rows]) & own
        share[k] = {int(y): round(float(good[f.year[rows] == y].sum()
                                        / own[f.year[rows] == y].sum()), 3)
                    for y in range(CONFIG["first_year"], CONFIG["last_year"] + 1)}
    recent = core.rolling_sum(panel.results, 63)[rows] > 0.5
    share["results in 63 sessions"] = round(float((recent & own).sum() / own.sum()), 3)
    out = {"first": str(days[0].date()), "last": str(days[-1].date()),
           "columns": len(panel.data.names), "month_end_rows": int(own.sum()),
           "base_events": counts, "share_of_eligible_with_a_value": share,
           "r2_from_2016": r2, "problems": problems}
    if panel.minutes is not None:
        first = np.isfinite(panel.minutes["first"][:, :-1])
        many = core.rolling_sum(first, 63)
        start = pd.Timestamp(CONFIG["intraday"]["first"])
        out["base_events_with_bars"] = {}
        for k, e in study.bases.items():
            late = days[e.t] >= start
            out["base_events_with_bars"][k] = [int((many[e.t, e.i][late] >= 59.5).sum()),
                                               int(late.sum())]
    return out
