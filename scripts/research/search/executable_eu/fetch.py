# ruff: noqa: E501, B007, B023, UP031
"""One-off fetch of daily history of European fund listings for the area ``executable_eu`` (lead's exception to the
brief). Repository Yahoo provider only, at most 40 tickers, END FIXED at 2021-12-31 in the call (yfinance's end is
exclusive, so the last day is 2021-12-30). Output goes to the session scratch folder only, never the repo or store."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4]))
from quantdesk.providers.yahoo import YahooProvider  # noqa: E402

OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/executable_eu")
START, END = "2000-01-01", "2021-12-31"
TICKERS = [
    "SXR8.DE", "IUSA.DE", "SXRV.DE", "EQQQ.DE",            # S&P 500, Nasdaq-100
    "IS04.DE", "IUSM.DE", "IUST.DE",                       # Treasuries 20+, 7-10, TIPS
    "IB01.L", "IUSU.DE", "XFFE.DE", "XEON.DE",             # bills, short Treasuries, overnight
    "4GLD.DE", "8PSG.DE", "PPFB.DE",                       # gold
    "SXRS.DE", "XDBC.DE",                                  # commodities
    "DBPG.DE", "LQQ.PA",                                   # 2x
]

if __name__ == "__main__":
    assert len(TICKERS) <= 40 and END == "2021-12-31"
    OUT.mkdir(parents=True, exist_ok=True)
    prov = YahooProvider()
    for t, df in prov.daily(TICKERS, START, END):
        assert df.index.max().year <= 2021
        df.to_parquet(OUT / f"{t}.parquet")
        print(t, len(df), df.index.min().date(), df.index.max().date())
    print("not served:", prov.errors)
