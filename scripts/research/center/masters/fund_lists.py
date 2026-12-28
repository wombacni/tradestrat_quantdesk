"""Names only, no returns: when the two formula funds renewed their lists (SEC N-PORT build in the
store), and how many of the new names have a price in us_panel."""

import glob
import os

import pandas as pd

STORE = os.path.join(os.environ["QUANTDESK_STORE"], "ext")
FUNDS = {"S000044800": "Cornerstone Growth", "S000044801": "Cornerstone Mid Cap 30"}
COLUMNS = ["series_id", "event_date", "cusip", "ticker"]


def main():
    raw = f"{STORE}/sec_nport_holdings/raw/data/pit"
    files = sorted(glob.glob(f"{raw}/knowledge_quarter=*/*.parquet"))
    wanted = [("series_id", "in", list(FUNDS))]
    held = pd.concat(
        pd.read_parquet(f, columns=COLUMNS, filters=wanted) for f in files
    ).drop_duplicates(["series_id", "event_date", "cusip"])
    close = pd.read_parquet(f"{STORE}/us_panel/close.parquet")
    close.index = pd.to_datetime(close.index)
    for series, group in held.groupby("series_id"):
        before = set()
        for day, names in group.groupby("event_date"):
            now = set(names.cusip)
            if before:
                row = close[close.index <= pd.Timestamp(day)].iloc[-1].dropna()
                priced = names.ticker.str.replace(".", "-", regex=False).isin(row.index).sum()
                new = len(now - before)
                print(FUNDS[series], day, "names", len(now), "new", new, "priced", priced)
            before = now


if __name__ == "__main__":
    main()
