# ruff: noqa: E501
"""Minute bars of a few funds to one row a day (09:31, 09:35, 10:00, 15:40, close), 2016 to 2021 only.

The table goes to the scratch folder, never into the repository.
"""
import sys

import pandas as pd
from lib import DEV_END, ROOT

sys.path.insert(0, str(ROOT))
from quantdesk import minute_store as ms  # noqa: E402

OUT = "/private/tmp/claude-501/s/458681496549/scratchpad/search/etf_allocation/minutes.parquet"
F = "SPY QQQ IWM GLD SLV GDX TLT EEM EWJ EWG EWU EWA EWH EWY EWT EWQ EWI FXI EZU EFA HYG IEF".split()
rows = []
for t in F:
    try:
        b = ms.read_bars(t, "2016-01-01", DEV_END, source="alpaca")
    except Exception as e:  # noqa: BLE001
        print(t, repr(e)[:100])
        continue
    b = b[b.index <= pd.Timestamp(DEV_END) + pd.Timedelta(days=1)]
    d, m = b.index.normalize(), b.index.hour * 60 + b.index.minute
    last = {k: b["close"][m <= v].groupby(d[m <= v]).last() for k, v in
            {"p0931": 570, "p0935": 574, "p1000": 599, "p1540": 939, "pclose": 960}.items()}
    last["open"] = b["open"].groupby(d).first()
    x = pd.DataFrame(last)
    x["ticker"] = t
    rows.append(x)
    print(t, len(x))
pd.concat(rows).rename_axis("date").to_parquet(OUT)
