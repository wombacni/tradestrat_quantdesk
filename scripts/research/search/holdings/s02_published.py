# ruff: noqa: E501
"""Prior evidence: published portfolios on institutional ownership (ext/osap), long leg against the market, cut at 2021-12.

Written before the look: the leg the paper calls good, equal weight as published ("op") and the same without the smallest
stocks (above the NYSE 20% point); against the average of all portfolios of the same sort. Months to the paper's sample
end are the authors' sample, the rest is not."""
from __future__ import annotations

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
from hlib import CUT, STORE, log, tstat

SIG = {"DelBreadth": 1998, "RIO_Disp": 2003, "RIO_MB": 2003, "RIO_Turnover": 2003, "RIO_Volatility": 2003, "IO_ShortInterest": 2002}


def main() -> None:
    for f in ("ports_op", "ports_liqscreen_me_gt_nyse20pct"):
        t = pq.read_table(STORE / f"ext/osap/clean/{f}.parquet", columns=["signalname", "port", "date", "ret"],
                          filters=(pc.field("signalname").isin(list(SIG))) & (pc.field("date") <= CUT)).to_pandas()
        assert pd.to_datetime(t["date"]).max() <= CUT
        for s, end in SIG.items():
            w = t[t["signalname"] == s].pivot(index="date", columns="port", values="ret").dropna()
            w.index = pd.to_datetime(w.index)
            legs = [c for c in w.columns if c != "LS"]
            top = w[legs[-1]] - w[legs].mean(axis=1)
            ls = w["LS"]
            out = []
            for a, b in ((1960, end), (end + 1, 2021), (2010, 2021)):
                m = (w.index.year >= a) & (w.index.year <= b)
                if m.sum() > 24:
                    out.append(f"{max(a, w.index.year.min())}-{b}: LS {ls[m].mean() * 12:+.1%} (t {tstat(ls[m]):.1f}), long leg - all {top[m].mean() * 12:+.1%} "
                               f"(t {tstat(top[m]):.1f}), long leg {np.mean(w[legs[-1]][m]) * 12:.1%}")
            print(f, s, legs, *out, sep="\n   ")
            log("HO00", f"published {s}, {f}", f"{w.index.min().date()} to {w.index.max().date()}", "; ".join(out))


if __name__ == "__main__":
    main()
