# ruff: noqa: E501
"""events_flow-r08: reference list of reopening (halt) auctions of Nasdaq-listed shares, from Databento's own exchange feed (statistics rows of type 16: early, IPO and halt auctions).
Used only to judge the finder in the minute bars. Dates, times, prices and sizes of the auctions themselves; no later price. Cut at 2021-12-31.
Output: $QUANTDESK_STORE/nl_results/center/ef_r08/nasdaq_halts.parquet (not for git). Run: python r08_nasdaq_halts.py"""

import sys

import pandas as pd
from r08_common import LIM, OUT, ROOT, S

sys.path.insert(0, str(ROOT / "scripts/data"))
import databento_prepare as dp

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    out, types = [], {}
    for sym, f in sorted(dp.raw_files(S / "ext/databento/raw", "stat").items()):
        d = dp.read_raw_stat(f)
        d = d[d.ts < LIM]
        for k, n in d.stat_type.value_counts().items():
            types[k] = types.get(k, 0) + int(n)
        out.append(d[d.stat_type == 16].assign(sym=sym))
    r = pd.concat(out, ignore_index=True).sort_values(["sym", "ts"])
    r.to_parquet(OUT / "nasdaq_halts.parquet", index=False)
    print("rows by type", types)
    print("type 16:", len(r), "with a price", int((r.price > 0).sum()), "names", r.sym.nunique())
    m = r.ts.dt.hour * 60 + r.ts.dt.minute
    print(m.describe(), r.quantity.describe())
    print("in the regular session", int(((m >= 571) & (m < 960)).sum()), "by year", r[(m >= 571) & (m < 960)].groupby(r.ts.dt.year).size().to_dict())
    print("days", r[(m >= 571) & (m < 960)].ts.dt.date.nunique())
