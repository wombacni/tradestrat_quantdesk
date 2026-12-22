"""Team T2's own data check before rb_core and xa_trend: 31 ETFs and 50 futures markets.

Integrity only: no strategy, no performance. Prints tables; the reading is in
``docs/research/next-level/results/T2_DATA_CHECK.md``.
"""

from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl" / "data"), str(ROOT)]
import common  # noqa: E402
import loaders_factors  # noqa: E402
import loaders_xasset as xa  # noqa: E402

warnings.filterwarnings("ignore")
STORE = Path(os.environ.get("QUANTDESK_STORE", common.ext_root().parent))
ETFS = ("SPY IWM QQQ EFA EEM EWJ EWG EWU EWZ VNQ IEI IEF TLT TIP LQD HYG EMB GLD SLV DBC DBB DBA "
        "DBE USO UNG UUP FXE FXY FXB FXA FXF").split()
PAIRS = {"SPY": "SP500", "GLD": "GOLD", "SLV": "SILVER", "USO": "CRUDE_W", "UNG": "GAS_US",
         "IEF": "US10", "TLT": "US20", "EWG": "DAX", "EWU": "FTSE100", "FXE": "EUR", "FXY": "JPY",
         "FXB": "GBP", "FXA": "AUD", "FXF": "CHF", "UUP": "DX"}
SET1 = ("SP500 FTSE100 HANG US10 US20 GILT CAD10 GOLD SILVER COPPER CRUDE_W GAS_US CORN SOYBEAN "
        "WHEAT SUGAR11 LIVECOW JPY GBP").split()
SET2 = ("DAX FTSE100 HANG IBEX SGX BUND GILT JGB CAD10 CH10 SILVER COPPER PLAT PALLAD CRUDE_W "
        "GAS_US HEATOIL GASOILINE BRENT_W CORN WHEAT SOYBEAN SOYMEAL SOYOIL SUGAR11 COCOA COTTON2 "
        "LIVECOW LEANHOG FEEDCOW OATIES RICE OJ CANOLA AUD CAD CHF EUR GBP JPY MXP ZAR NZD NOK "
        "SEK DX").split()


def longest_run(flag: pd.Series) -> int:
    return int(flag.groupby((~flag).cumsum()).cumsum().max())


def etf_table() -> pd.DataFrame:
    bars = xa.load_etf_daily(ETFS)
    calendar = bars[bars.ticker == "SPY"].index
    rows = []
    for name in ETFS:
        x = bars[bars.ticker == name]
        r = x.adj_close.pct_change()
        old = STORE / "daily" / f"{name}.parquet"
        gap = np.nan
        if old.exists():
            y = pd.read_parquet(old)
            y.index = pd.to_datetime(y["date"] if "date" in y else y.index)
            gap = float((y["close"].pct_change() - r.reindex(y.index)).abs().max())
        rows.append({
            "etf": name, "first": x.index[0].date(), "last": x.index[-1].date(),
            "duplicates": int(x.index.duplicated().sum()),
            "missing": len(calendar[calendar >= x.index[0]].difference(x.index)),
            "stale_run": longest_run(x.close.diff() == 0),
            "zero_volume": int((x.volume == 0).sum()),
            "max": round(r.max(), 3), "min": round(r.min(), 3),
            "distributions": int((x.dividend > 0).sum()),
            "largest_pct": round(100 * float((x.dividend / x.close).max()), 1),
            "return_gap_present_store": gap})
    return pd.DataFrame(rows)


def second_source(end: str = "2018-12-31") -> pd.DataFrame:
    """Development period only: five-day returns of the ETF and of the matching future."""
    prices = xa.load_etf_panel("adj_close", list(PAIRS), end=end)
    rows = []
    for name, market in PAIRS.items():
        a = pd.DataFrame({"etf": prices[name].pct_change(fill_method=None),
                          "future": xa.load_futures_returns(market)}).dropna()
        five = (1 + a).rolling(5).apply(np.prod, raw=True) - 1
        rows.append({"etf": name, "future": market, "days": len(a),
                     "corr_1d": round(a.corr().iloc[0, 1], 3),
                     "corr_5d": round(five.corr().iloc[0, 1], 3)})
    return pd.DataFrame(rows)


def futures_table() -> pd.DataFrame:
    folder = common.dataset_dir("futures_proxies") / "raw" / "carver" / "csvconfig"
    spread = pd.read_csv(folder / "spreadcosts.csv").set_index("Instrument").SpreadCost
    terms = pd.read_csv(folder / "instrumentconfig.csv").set_index("Instrument")
    rows = []
    for name in dict.fromkeys(SET1 + SET2):
        d, r = xa.load_futures_contracts(name), xa.load_futures_returns(name).iloc[1:]
        side = 1e4 * (spread[name] + float(terms.loc[name, "PerBlock"])
                      / float(terms.loc[name, "Pointsize"])) / d.price
        rows.append({
            "market": name, "sets": "1" * (name in SET1) + "2" * (name in SET2),
            "first": d.index[0].date(), "last": d.index[-1].date(),
            "duplicates": int(d.index.duplicated().sum()), "unlinked_rolls": int(r.isna().sum()),
            "weekend_rows": int((d.index.day_of_week >= 5).sum()),
            "longest_gap_days": int(pd.Series(d.index).diff().dt.days.max()),
            "longest_zero_run": longest_run(r == 0), "side_cost_bp_median": round(side.median(), 1),
            "side_cost_bp_max": round(side.max(), 1), "max": round(r.max(), 3),
            "min": round(r.min(), 3)})
    return pd.DataFrame(rows)


def main() -> None:
    print(etf_table().to_string(index=False))
    print(second_source().to_string(index=False))
    print(futures_table().to_string(index=False))
    days = xa.load_futures_contracts("SP500").index
    french = loaders_factors.french_us_factors("daily", "ff3").index
    inside = french[(french >= days[0]) & (french <= days[-1])]
    print("SP500 file:", len(days), "dates,", int((days.day_of_week >= 5).sum()), "on weekends,",
          len(inside.difference(days)), "exchange days missing")


if __name__ == "__main__":
    main()
