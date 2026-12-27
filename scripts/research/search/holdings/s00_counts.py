# ruff: noqa: E501
"""Step 1: counts and dates only (no price, no return). Files with a knowledge date up to 2021 only.

    <python> scripts/research/search/holdings/s00_counts.py
"""
from __future__ import annotations

import os
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
import pandas as pd  # noqa: E402
import pyarrow as pa  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

pa.set_cpu_count(2)
EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
F13, NP = EXT / "sec_13f/raw/data", EXT / "sec_nport_holdings/raw/data"
YEARS = range(2013, 2022)                                     # locked: knowledge from 2022 on is never opened
NQ = ["2019q4"] + [f"{y}q{q}" for y in (2020, 2021) for q in (1, 2, 3, 4)]
pd.set_option("display.width", 220, "display.max_columns", 40, "display.max_rows", 200)


def main() -> None:
    f = pd.concat([pq.read_table(p, columns=["form_type", "manager_cik", "period_of_report", "filing_date",
                                             "accepted_at", "knowledge_estimated", "is_amendment", "amendment_type",
                                             "report_type", "value_quality", "rows_parsed"]).to_pandas()
                   for y in YEARS for p in sorted((F13 / f"filings/knowledge_year={y}").glob("*.parquet"))])
    f["per"] = pd.to_datetime(f["period_of_report"])
    f["filed"] = pd.to_datetime(f["filing_date"])
    f["lag"] = (f["filed"] - f["per"]).dt.days
    print("forms\n", f.groupby(["form_type", "amendment_type"], dropna=False).size())
    print("exact acceptance time share by year\n", 1 - f.groupby(f["filed"].dt.year)["knowledge_estimated"].mean())
    o = f[(f["form_type"] == "13F-HR") & (f["per"] >= "2013-06-30")]
    g = o.groupby("per")
    t = pd.DataFrame({"reports": g.size(), "managers": g["manager_cik"].nunique(), "rows_m": g["rows_parsed"].sum() / 1e6,
                      "lag_med": g["lag"].median(), "lag_p90": g["lag"].quantile(.9), "by45": g["lag"].apply(lambda x: (x <= 45).mean()),
                      "by47": g["lag"].apply(lambda x: (x <= 47).mean()), "by60": g["lag"].apply(lambda x: (x <= 60).mean())})
    a = f[f["form_type"] == "13F-HR/A"].groupby("per")
    t["amend"], t["amend_lag_med"] = a.size(), a["lag"].median()
    t["restate"] = f[f["amendment_type"] == "RESTATEMENT"].groupby("per").size()
    print(t[t["reports"] > 500].round(2).to_string())
    rows = []
    for q in NQ:
        x = pq.read_table(NP / f"filings/kind={q}/part-00000.parquet",
                          columns=["series_id", "is_amendment", "report_date", "filed_date", "net_assets", "fiscal_period_end"]).to_pandas()
        fl = pq.read_table(NP / f"flows/kind={q}/part-00000.parquet", columns=["series_id", "month_end", "net_flow", "sales"]).to_pandas()
        lag = (pd.to_datetime(x["filed_date"]) - pd.to_datetime(x["report_date"])).dt.days
        rows.append(dict(q=q, reports=len(x), series=x["series_id"].nunique(), amend=x["is_amendment"].mean(), first=x["filed_date"].min(),
                         last=x["filed_date"].max(), rep_min=x["report_date"].min(), rep_max=x["report_date"].max(),
                         rep_dates=x["report_date"].nunique(), lag_min=lag.min(), lag_med=lag.median(), lag_p95=lag.quantile(.95),
                         quarterend=pd.to_datetime(x["report_date"]).dt.month.isin([3, 6, 9, 12]).mean(),
                         na_ok=x["net_assets"].notna().mean(), flows=len(fl), flow_series=fl["series_id"].nunique(),
                         flow_ok=fl["net_flow"].notna().mean()))
    print(pd.DataFrame(rows).round(2).to_string())


if __name__ == "__main__":
    main()
