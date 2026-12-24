"""The three ZipLime copies of SEC filings: tidy tables and checks (no strategy figures).

The raw parquet partitions stay as downloaded; ``clean`` holds only what a test would read first.
"""

from __future__ import annotations

import json

import common
import pandas as pd
import pyarrow.parquet as pq

INSIDER, NPORT, F13 = "sec_insider_trading", "sec_nport_holdings", "sec_13f"
# fund -> SEC series id (from the filings table). SPY is a unit investment trust and files no
# N-PORT; IVV is added as the other S&P 500 fund.
FUNDS = {"IWB": "S000004347", "IWM": "S000004344", "IJH": "S000004307", "IJR": "S000004313",
         "QQQ": "S000101292", "IVV": "S000004310", "SPY": None}
TRADE_COLUMNS = [
    "logical_transaction_id", "accession_number", "revision", "superseded_by", "form_type",
    "knowledge_date", "knowledge_estimated", "transaction_date", "ticker", "issuer_cik",
    "insider_cik", "is_director", "is_officer", "is_ten_percent_owner", "officer_title",
    "transaction_code", "shares", "price", "transaction_value", "shares_owned_after",
    "is_10b5_1", "quality_flags"]


def _parts(dataset: str, table: str) -> list:
    files = sorted((common.dataset_dir(dataset) / "raw" / "data" / table).rglob("*.parquet"))
    files = [f for f in files if "_delta_log" not in f.parts]
    if not files:
        raise FileNotFoundError(f"{dataset}: no files under raw/data/{table}")
    return files


def _read(dataset: str, table: str, columns=None, filters=None) -> pd.DataFrame:
    return pd.concat([pq.ParquetFile(f).read(columns=columns).to_pandas() if filters is None
                      else pq.read_table(f, columns=columns, filters=filters, partitioning=None)
                      .to_pandas() for f in _parts(dataset, table)], ignore_index=True)


def clean_insider() -> None:
    t = _read(INSIDER, "transactions", TRADE_COLUMNS,
              [("transaction_code", "in", ["P", "S"]), ("is_derivative", "=", False)])
    t = t.sort_values(["knowledge_date", "accession_number"]).reset_index(drop=True)
    common.save_clean(t, INSIDER, "open_market_trades")
    f = _read(INSIDER, "features").sort_values(["knowledge_day", "ticker"])
    common.save_clean(f.reset_index(drop=True), INSIDER, "features")


def clean_nport() -> None:
    filings = _read(NPORT, "filings")
    common.save_clean(filings, NPORT, "filings")
    ids = {v: k for k, v in FUNDS.items() if v}
    h = _read(NPORT, "holdings", None, [("series_id", "in", list(ids))])
    h["fund"] = h.series_id.map(ids)
    keep = filings[["accession_number", "filed_date", "is_amendment"]]
    h = h.merge(keep.drop_duplicates("accession_number"), on="accession_number", how="left")
    h["map_ticker"] = h.cusip.map(cusip_tickers())
    cols = ["fund", "report_date", "filed_date", "is_amendment", "accession_number", "ticker",
            "map_ticker",
            "cusip", "isin", "issuer_name", "issuer_cik", "issuer_cik_confidence", "balance",
            "unit", "value_usd", "percent_of_net_assets", "asset_category", "payoff_profile"]
    h = h[cols].sort_values(["fund", "report_date", "filed_date", "cusip"])
    common.save_clean(h.reset_index(drop=True), NPORT, "etf_holdings")


def cusip_tickers() -> pd.Series:
    """CUSIP -> ticker from the security master already in the store (``sec_fundamentals``), the
    latest symbol seen. Today's knowledge: a join key, not the symbol of the report date."""
    path = (common.dataset_dir("sec_fundamentals") / "raw" / "ZipLime__security-master" / "data"
            / "cusip_map" / "part-00000.parquet")
    m = pd.read_parquet(path, columns=["cusip", "ticker", "last_seen"]).dropna()
    return m.sort_values("last_seen").drop_duplicates("cusip", keep="last").set_index(
        "cusip").ticker


def clean_13f() -> None:
    for table in ("features", "managers"):
        d = _read(F13, table).sort_values("knowledge_date").reset_index(drop=True)
        common.save_clean(d, F13, table)


def clean() -> None:
    clean_insider()
    clean_nport()
    clean_13f()


def _span(s: pd.Series) -> list[str]:
    s = pd.to_datetime(s.dropna(), utc=True)
    return [str(s.min().date()), str(s.max().date())]


def _save(dataset: str, res: dict) -> None:
    check = common.dataset_dir(dataset) / "download_check.json"
    res["download"] = json.loads(check.read_text())
    (common.dataset_dir(dataset) / "clean" / "checks.json").write_text(
        json.dumps(res, indent=1, default=str))
    print(dataset, json.dumps(res, default=str))


def check_insider() -> None:
    t = common.read_clean(INSIDER, "open_market_trades")
    k = pd.to_datetime(t.knowledge_date, utc=True)
    traded = pd.to_datetime(t.transaction_date, errors="coerce", utc=True)
    f = common.read_clean(INSIDER, "features")
    _save(INSIDER, {
        "trades": len(t), "by_code": t.transaction_code.value_counts().to_dict(),
        "knowledge_span": _span(k), "tickers": int(t.ticker.nunique()),
        "duplicate_id_revision": int(t.duplicated(["logical_transaction_id", "revision"]).sum()),
        "superseded_rows": int(t.superseded_by.notna().sum()),
        "missing_ticker": int(t.ticker.isna().sum()),
        "traded_after_known": int((traded > k).sum()),
        "traded_before_2000": int((traded < pd.Timestamp("2000-01-01", tz="UTC")).sum()),
        "price_missing_or_zero": int((t.price.isna() | (t.price <= 0)).sum()),
        "price_over_1m": int((t.price > 1e6).sum()),
        "value_over_10bn": int((t.transaction_value > 1e10).sum()),
        "knowledge_estimated": int(t.knowledge_estimated.sum()),
        "rows_by_year": {int(y): int(n) for y, n in k.dt.year.value_counts().sort_index()
                         .items()},
        "features_rows": len(f), "features_span": _span(f.knowledge_day),
        "features_duplicate_ticker_day": int(f.duplicated(["entity_id", "knowledge_day"]).sum())})


def check_nport() -> None:
    f = common.read_clean(NPORT, "filings")
    h = common.read_clean(NPORT, "etf_holdings")
    funds = {}
    for fund, g in h.groupby("fund"):
        last = g.drop_duplicates("accession_number").sort_values("filed_date") \
            .drop_duplicates("report_date", keep="last").accession_number
        g = g[g.accession_number.isin(last)]
        eq = g[g.asset_category == "EC"]
        n = eq.groupby("report_date").size()
        weight = g.groupby("report_date").percent_of_net_assets.sum()
        funds[fund] = {"reports": len(n), "first": str(n.index.min()), "last": str(n.index.max()),
                       "equity_positions_min_median_max": [int(n.min()), int(n.median()),
                                                           int(n.max())],
                       "weight_sum_pct_range": [round(float(weight.min()), 1),
                                                round(float(weight.max()), 1)],
                       "share_without_ticker": round(float(eq.ticker.isna().mean()), 3),
                       "share_without_map_ticker": round(float(eq.map_ticker.isna().mean()), 3),
                       "duplicate_cusip_rows": int(eq[eq.cusip.notna()].duplicated(
                           ["accession_number", "cusip"]).sum())}
    _save(NPORT, {"filings": len(f), "report_span": _span(f.report_date),
                  "duplicate_accession": int(f.accession_number.duplicated().sum()),
                  "series": int(f.series_id.nunique()), "funds": funds,
                  "funds_not_found": [k for k, v in FUNDS.items() if v not in set(f.series_id)],
                  "ivv_vs_desk_sp500": ivv_vs_desk(h)})


def ivv_vs_desk(h: pd.DataFrame) -> dict:
    """Share of the desk's S&P 500 members on a report date whose symbol is in IVV's holdings
    (the filing's ticker, else ``map_ticker``)."""
    m = pd.read_csv(common.ext_root().parent / "meta" / "sp500_membership.csv")
    out = {}
    g = h[(h.fund == "IVV") & (h.asset_category == "EC")]
    for day, x in g.groupby("report_date"):
        d = pd.Timestamp(day)
        on = m[(pd.to_datetime(m.start) <= d)
               & (pd.to_datetime(m.end).fillna(pd.Timestamp("2100-01-01")) > d)]
        mine = set(on.ticker.str.replace(".", "-", regex=False))
        theirs = set(x.ticker.fillna(x.map_ticker).dropna().str.replace(r"[./ ]", "-", regex=True))
        out[str(d.date())] = len(mine & theirs) / len(mine)
    s = pd.Series(out)
    return {"reports": len(s), "median": round(float(s.median()), 3),
            "min": round(float(s.min()), 3), "max": round(float(s.max()), 3)}


def check_13f() -> None:
    res = {}
    for table, key in (("features", ["ticker", "knowledge_date"]), ("managers", None)):
        d = common.read_clean(F13, table)
        k = pd.to_datetime(d.knowledge_date, utc=True)
        res[table] = {"rows": len(d), "knowledge_span": _span(k), "columns": list(d.columns),
                      "exact_duplicates": int(d.astype(str).duplicated().sum()),
                      "rows_by_year": {int(y): int(n) for y, n in
                                       k.dt.year.value_counts().sort_index().items()}}
        if key:
            res[table]["duplicate_ticker_time"] = int(d.duplicated(key).sum())
            num = d.select_dtypes("number")
            res[table]["negative_values_by_column"] = {
                c: int((num[c] < 0).sum()) for c in num if (num[c] < 0).any()}
    _save(F13, res)


def check() -> None:
    check_insider()
    check_nport()
    check_13f()
