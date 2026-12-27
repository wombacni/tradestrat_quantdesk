"""US23 c in small companies against funds that sell something similar, 2017 to 2021."""

from __future__ import annotations

import os
import sys
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl/data"), str(ROOT / "scripts/nl"), str(ROOT)]
os.environ.setdefault("OMP_NUM_THREADS", "2")
import loaders_xasset as xa  # noqa: E402
import pandas as pd  # noqa: E402
from batch5 import score  # noqa: E402
from check1 import log  # noqa: E402
from engine import Sample, against, cagr, drawdown  # noqa: E402

warnings.filterwarnings("ignore")
r = []
for tag in ("S", "R"):
    s = Sample(tag)
    r.append(s.run(s.top(score(s)[2]))["r"])
book = (r[0] + r[1]) / 2
rf = pd.Series(s.rf, index=s.days).reindex(book.index)
for t in ("XSLV", "SMLV", "XMLV", "SMMV", "XSHQ", "SPHQ", "QUAL", "CALF", "DES", "VBR", "VBK",
          "IJT", "QQQ", "USMV"):
    try:
        p = xa.load_etf_panel("adj_close", [t], end="2021-12-31")[t]
    except Exception:                                                            # noqa: BLE001
        print(t, "not in the store")
        continue
    x = p.pct_change(fill_method=None).reindex(book.index).dropna()
    if len(x) < 750:
        print(t, "too short")
        continue
    a = against(book.reindex(x.index), x, rf.reindex(x.index))
    txt = (f"{t} from {x.index[0].date()}: {cagr(x):.1%} vol {x.std() * 252 ** .5:.1%} loss "
           f"{drawdown(x):.0%}; book {cagr(book.reindex(x.index)):.1%}, alpha {a['alpha']:+.1%} "
           f"(t {a['alpha_t']:.1f}) beta {a['beta']:.2f}")
    print(txt)
    log("US23", "check c small against funds", s, txt)
