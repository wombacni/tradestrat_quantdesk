# ruff: noqa: E402, E501, F403, F405
"""models-r09, count only: cases of `P04 B` (daily panel) and of the two parts left out, for the sums with everything put back:
`P10 C` (opening auction of the Nasdaq-100) and `IN01` (18 funds; by the day's full range at the close instead of 15:40, a stand-in for the count).
Old signal code, no later price joined. Writes cases_panel.parquet and the daily table for scatter (panel_*.parquet) to the store, not for git."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
OLD = Path(os.environ.get("R09_OLD", "/private/tmp/claude-501/s/873273256953/scratchpad/momentum/oldp/search"))
sys.path.insert(0, str(HERE.parents[2] / "search/pressure"))
import lib

lib.SCR, lib.IS = OLD / "pressure", OLD / "intraday_stocks"
import s03_panel as s3

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ml_small_occasions"
CUT = pd.Timestamp("2021-12-31")
np.seterr(all="ignore")


def frame(part, mask, side, first, hold, days, names, moment="close"):
    t, i = np.nonzero(mask)
    ok = t + first + hold < len(days)
    t, i = t[ok], i[ok]
    return pd.DataFrame({"part": part, "signal": days[t], "label": np.array(names)[i], "side": side, "entry": days[t + first], "exit": days[t + first + hold], "moment": moment})


def main():
    out = []
    B = s3.panel()
    v5 = lib.roll(B.vol * B.cum, 5, "sum", 0, 5)
    top = np.all([v5 > lib.sh(v5, 5 * i) for i in range(1, 10)], axis=0)
    w = B.w.days.isocalendar().week.to_numpy()
    wk = np.r_[w[1:] != w[:-1], False][:, None]
    out.append(frame("P04B", B.ok & top & wk, -1, 1, 20, B.w.days, B.w.names))
    del B
    # opening auction 1 swing under the last close, size 3 times the usual
    b = lib.Base()
    q = b.w
    yc = lib.sh(q["price"], 1)
    ok = (b.grp > 0) & (yc >= 5) & (b.dv >= 5e6) & (b.sig > 0) & np.isfinite(q["last"]) & (q["act"] <= .001) & ~lib.sh(b.susp.astype("float32"), 1).astype(bool)
    ok[: b.i0] = False
    from quantdesk import universes
    nd = universes.interval_mask(universes.intervals("ndx100"), q.days).reindex(columns=q.names, fill_value=False).to_numpy()
    c = pd.read_parquet(S / "ext/databento/crosses.parquet")
    c = c[(c.date <= CUT) & c.official]
    r, k = q.days.get_indexer(c.date), q.names.get_indexer(c.ticker)
    u = (r >= 0) & (k >= 0)
    X = {}
    for n in ("open_cross", "open_size"):
        X[n] = np.full(yc.shape, np.nan, dtype="float32")
        X[n][r[u], k[u]] = c[n].to_numpy()[u]
    size = X["open_size"] * b.cum
    out.append(frame("P10C", ok & nd & (size / lib.roll(size, 20, "median", 1) >= 3) & ((X["open_cross"] / yc - 1) / b.sig <= -1), -1, 0, 0, q.days, q.names, "9:31"))
    new = "IWM DIA MDY XLK XLF XLE XLV XLY XLP XLI XLB XLU SMH XBI KRE EEM EFA FXI".split()
    e = pd.read_parquet(S / "ext/etf_daily/clean/daily.parquet", columns=["date", "ticker", "high", "low", "close"], filters=[("ticker", "in", new), ("date", "<=", CUT), ("date", ">=", pd.Timestamp("2017-02-01"))]).reset_index()
    e = {f: e.pivot(index="date", columns="ticker", values=f) for f in ("high", "low", "close")}
    ibs = (e["close"] - e["low"]) / (e["high"] - e["low"])
    out.append(frame("IN01", (ibs < .2).to_numpy(), 1, 0, 1, ibs.index, list(ibs.columns)))
    x = pd.concat(out, ignore_index=True)
    x = x[x.signal >= "2017-01-03"]
    x.to_parquet(OUT / "cases_panel.parquet", index=False)
    print(x.groupby(["part", "side", x.signal.dt.year]).size().unstack().to_string())


if __name__ == "__main__":
    main()
