"""Write ``docs/research/next-level/data/data.json``: the datasets in figures, for the report.

Rows, dates and sizes are read from the files on disk. Verdicts and limits are the lead's judgement
and stand in ``DATASETS`` below, next to the sheet they come from. No performance figures.

    python scripts/nl/data/build_summary.py
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd
import pyarrow.parquet as pq
from common import dataset_dir, read_clean

REPO = Path(__file__).resolve().parents[3]
OUT = REPO / "docs" / "research" / "next-level" / "data" / "data.json"

# dataset: (verdict, what it enables, main limit, table and date column for the date range)
DATASETS: dict[str, tuple[str, str, str, str, str]] = {
    "etf_daily": ("good", "cross-asset trend, carry and sector rules on tradable funds",
                  "closed funds are missing", "daily", "date"),
    "index_daily": ("limits", "index rules on other markets and earlier decades",
                    "high and low are real only from the year in the sheet", "daily", "date"),
    "futures_proxies": ("limits", "trend and carry on same-contract futures returns",
                        "prices are samples and end in March 2024; rights unclear",
                        "carver_multiple", "date"),
    "fx_rates": ("good", "currencies, T-bill, yield curve, credit spreads",
                 "publication lags are assumed", "fred", "date"),
    "french": ("good", "factor regressions and replication back to 1926",
               "published portfolios, gross, formed at the close they are bought at",
               "f-f_research_data_factors_daily__factors_daily", "date"),
    "aqr": ("good", "replication of published factors across asset classes",
            "gross; redistribution forbidden",
            "betting_against_beta_equity_factors_daily__bab_factors", "date"),
    "osap": ("good", "212 published anomalies before and after publication",
             "gross, formed at the close they are bought at", "ls_op_monthly", "date"),
    "jkp": ("context", "the same factors by country",
            "some small-country months are implausible",
            "all_countries_all_factors_monthly_vw_cap", "date"),
    "cboe_vix_futures": ("on_hold", "term structure and volatility carry by contract",
                         "terms: one personal copy, no test uses it until the owner decides",
                         "contracts", "trade_date"),
    "cboe_indices": ("on_hold", "VIX family and option strategy indices",
                     "terms: one personal copy, no test uses it until the owner decides",
                     "indices", "date"),
    "vol_etps": ("limits", "tradable volatility products", "dead products are missing",
                 "etps", "date"),
    "crypto": ("limits", "Bitcoin and Ether trend, old coins", "old coins are thin with holes",
               "bitstamp_daily", "date"),
    "muni_cef": ("limits", "municipal closed-end funds in January", "dead funds are missing",
                 "", ""),
    "store_audit": ("good", "which members and days of the old store can be trusted",
                    "reasons for missing names rest on Wikipedia", "", ""),
    "calendars": ("good", "event studies with real release times", "see the sheet",
                  "events", "date"),
    "ust_gsw": ("good", "US yield curve and computed bond returns", "fitted, computed returns",
                "curve", "date"),
    "jgb_mof": ("good", "Japanese yields and computed bond returns", "computed returns",
                "curve", "date"),
    "boe_curves": ("limits", "gilt and OIS curves", "30 years only from 2016", "curve", "date"),
    "bund_curve": ("good", "German zero curve and computed returns", "from August 1997 only",
                   "curve", "date"),
    "bis_policy_rates": ("good", "policy rates and differentials to USD",
                         "hyperinflation rows", "policy_daily", "date"),
    "worldbank_pinksheet": ("limits", "monthly commodity prices from 1960",
                            "monthly averages, not month ends", "monthly_long", "date"),
    "cboe_putcall": ("limits", "put/call ratios", "ends 2019-10-04; Cboe terms, local only",
                     "putcall_daily", "date"),
    "sec_insider_trading": ("limits", "insider trades, point in time",
                            "third-party build; filer errors kept", "open_market_trades",
                            "knowledge_date"),
    "sec_nport_holdings": ("limits", "ETF holdings by quarter as index proxies",
                           "no SPY, QQQ from 2025-12, few tickers", "etf_holdings",
                           "report_date"),
    "sec_13f": ("limits", "institutional holdings, point in time", "public up to 45 days late",
                "features", "knowledge_date"),
    "index_changes_zenodo": ("limits", "index membership before 2007 and of other indices",
                             "checked from 2007 only; licence label doubtful, local only",
                             "ndx100_month_end", "date"),
    "us_stocks_delisted": ("limits", "stock tests with part of the delisted names",
                           "see the sheet", "", ""),
}


def date_range(dataset: str, table: str, column: str) -> tuple[str | None, str | None]:
    if not table:
        return None, None
    d = read_clean(dataset, table)
    dates = pd.to_datetime(d[column] if column in d.columns else d.index)
    return str(dates.min().date()), str(dates.max().date())


def describe(dataset: str) -> dict | None:
    folder = dataset_dir(dataset)
    files = sorted((folder / "clean").rglob("*.parquet")) if folder.is_dir() else []
    verdict, enables, limit, table, column = DATASETS[dataset]
    sheet = OUT.with_name(f"{dataset}.md")
    if not files or not sheet.exists():
        return None
    first, last = date_range(dataset, table, column)
    size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
    return {"dataset": dataset, "verdict": verdict, "enables": enables, "main_limit": limit,
            "tables": len(files), "rows": sum(pq.read_metadata(f).num_rows for f in files),
            "range_table": table or None, "first": first, "last": last,
            "size_mb": round(size / 1e6), "sheet": sheet.name}


def survivorship() -> dict:
    """Share of index members with a price by year (last month of each year)."""
    out: dict = {}
    for index in ("sp500", "ndx100"):
        d = read_clean("store_audit", f"member_coverage_{index}").reset_index()
        d["date"] = pd.to_datetime(d["date"])
        last = d.sort_values("date").groupby(d["date"].dt.year).tail(1)
        out[index] = {int(r.date.year): {"clean": round(float(r.share_clean), 3),
                                         "recovered": round(float(r.share_recovered), 3)}
                      for r in last.itertuples()}
    gap = read_clean("store_audit", "equal_weight_gap")
    out["equal_weight_gap_vs_rsp_raw"] = {
        int(r.year): None if pd.isna(r.gap_vs_rsp) else round(float(r.gap_vs_rsp), 4)
        for r in gap.itertuples()}
    return out


def main() -> None:
    rows = {k: describe(k) for k in DATASETS}
    cls = read_clean("store_audit", "coverage_by_class")
    doc = {"generated_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "verdicts": {"good": "passed the section 7 checks, use as described",
                        "limits": "usable only as the sheet says",
                        "context": "for replication or description only",
                        "on_hold": "not used in any test until the owner decides on the terms"},
           "datasets": [r for r in rows.values() if r],
           "unfinished": [k for k, r in rows.items() if r is None],
           "present_store": {"by_class": json.loads(cls.to_json(orient="records")),
                             "survivorship": survivorship()}}
    extra = OUT.with_name("paid_sources.json")
    if extra.exists():
        doc["paid_sources"] = json.loads(extra.read_text(encoding="utf-8"))
    OUT.write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
