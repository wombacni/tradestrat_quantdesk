# ruff: noqa: E501
"""Second pass: the long stand-in for the momentum half (published winners, 1% a year cost, filter turn_out), the US
market, bills and 10-year Treasuries, as in the portfolio area's long_two_part.py; saved to the scratch folder."""

import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "portfolio"))
import check_turn  # noqa: E402
import lib  # noqa: E402
import screen_risk as sr  # noqa: E402

OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/factors_futures/p2")
mk = lib.market().loc[:"2021-12-31"]
b = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"].loc[:"2021-12-31"]
W = lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1963-01-02":"2021-12-31"] - 0.01 / 252
e = sr.monthly(check_turn.turn(mk["mkt"], "turn_out"), 1.0).loc[W.index]
rf = mk["rf"].loc[W.index]
win = e * W + (1 - e) * rf - e.diff().abs().fillna(0) * 10 / 1e4
d = pd.DataFrame({"winners": win, "market": mk["mkt"].loc[W.index], "rf": rf, "ust10": b.reindex(W.index).fillna(0.0)})
assert str(d.index.max().date()) <= "2021-12-31"
d.to_parquet(OUT / "long.parquet")
print(d.loc["1984":].mean() * 252)
