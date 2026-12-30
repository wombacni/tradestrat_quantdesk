# ruff: noqa: E501, B023, B905
"""momentum-r04, side count: the order of the leveraged semiconductor and biotech funds in each member share.

Order for a 3% theme day = 3% x sum L(L-1) x net assets x weight, against the share's dollars a day / 13 (a rough half
hour is about an eighth to a twelfth of the day). Weights from the fund's own share lines (N-PORT). Reports to 31 Dec 2024.
"""

import glob
import os

import pandas as pd

R = os.environ["QUANTDESK_STORE"] + "/ext/sec_nport_holdings/raw/data/"
SH = os.environ["QUANTDESK_STORE"] + "/ext/sharadar/clean/stocks.parquet"
F = pd.concat(
    [
        pd.read_parquet(
            f,
            columns=[
                "accession_number",
                "series_id",
                "series_name",
                "report_date",
                "net_assets",
                "source_quarter",
            ],
        )
        for f in glob.glob(R + "filings/**/*.parquet", recursive=True)
    ]
)
F["report_date"] = pd.to_datetime(F.report_date)
F = F[F.report_date <= "2024-12-31"]
for bull, bear in (
    ("Direxion Daily Semiconductor Bull 3X", "Direxion Daily Semiconductor Bear 3X"),
    ("Direxion Daily S&P Biotech Bull 3X", "Direxion Daily S&P Biotech Bear 3X"),
):
    b, s = (
        F[F.series_name.str.contains(n, regex=False, na=False)]
        .sort_values("report_date")
        .drop_duplicates("report_date", keep="last")
        .set_index("report_date")
        for n in (bull, bear)
    )
    for y in ("2020-10-31", "2021-10-31", "2024-10-31"):
        if pd.Timestamp(y) not in b.index:
            print(bull, y, "no report")
            continue
        r = b.loc[y]
        k = 6 * r.net_assets + 12 * (s.net_assets.get(pd.Timestamp(y), 0.0))
        h = pd.concat(
            [
                pd.read_parquet(
                    f,
                    columns=[
                        "accession_number",
                        "ticker",
                        "issuer_name",
                        "cusip",
                        "value_usd",
                        "asset_category",
                    ],
                    filters=[("accession_number", "==", r.accession_number)],
                )
                for f in glob.glob(R + "holdings/**/*.parquet", recursive=True)
            ]
        )
        h = h[h.asset_category.fillna("").str.upper().str.startswith("EC") & (h.value_usd > 0)]
        t = pd.read_parquet(
            os.path.dirname(SH) + "/tickers.parquet", columns=["table", "ticker", "cusips"]
        )
        t = t[t.table.eq("stocks")].dropna()
        cu = {c: x for x, cs in zip(t.ticker, t.cusips) for c in str(cs).split()}
        h["tk"] = h.cusip.map(cu)
        w = h.dropna(subset=["tk"]).groupby("tk").value_usd.sum()
        w = w / w.sum()
        p = pd.read_parquet(
            SH,
            columns=["ticker", "date", "close", "volume"],
            filters=[
                ("ticker", "in", list(w.index)),
                ("date", ">=", (pd.Timestamp(y) - pd.Timedelta(days=30)).date()),
                ("date", "<=", pd.Timestamp(y).date()),
            ],
        )
        usd = (p.close * p.volume).groupby(p.ticker).median()
        z = (0.03 * k * w / (usd / 9)).dropna()
        print(
            f"{bull[15:]:26s} {y} order for a 3% day ${0.03 * k / 1e6:6.0f}m, share lines matched {len(w)}; order / rough half hour: median {z.median():.3f}, 90th {z.quantile(0.9):.3f}, members over 10%: {(z > 0.10).sum()}"
        )
