# ruff: noqa: E501
"""Skeptic, crypto-r02, result of step 1: four odd places in the raw files (RAY against spot, the hour of SWELL, the largest funding, rates out of bounds)."""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r02_result_raw as raw

own, _ = pickle.load(open(Path(sys.argv[1]) / "own.pkl", "rb"))
D, H = raw.D, raw.H
by = {x["sym"]: x for x in own}
for s in ("RAYUSDT", "RAREUSDT"):
    x = by[s]
    a, b = x["day"] + H, x["day"] + 7 * D + H
    p, q = raw.span(s, "5m", a - H, b), raw.spot(s, a - H, b)
    r = (q.close.reindex(p.index).ffill() / p.close).dropna()
    big = r[(r - 1).abs() > .05]
    print(s, "spot over perpetual: at the fill", round(float(r.asof(a)), 4), "median", round(r.median(), 4), "| bars more than 5% apart", len(big), "of", len(r), "from", str(big.index.min()), "to", str(big.index.max()), "| widest", round(float(r.max()), 3), str(r.idxmax()), "| spot's top", str(q.high.idxmax()), round(float(q.high.max() / x["entry"]), 3), "perpetual's top", str(p.high.idxmax()), round(float(p.high.max() / x["entry"]), 3))
for s in ("SWELLUSDT", "GALUSDT", "CYBERUSDT"):
    x = by[s]
    h = raw.span(s, "1h", x["day"], x["day"] + 7 * D + H)
    i = h.close.pct_change().abs().idxmax()
    print(s, "largest hour", i, h.close[(h.index >= i - 3 * H) & (h.index <= i + 3 * H)].round(5).tolist(), "dollars", (h.quote[(h.index >= i - 3 * H) & (h.index <= i + 3 * H)] / 1e6).round(1).tolist())
f = []
for x in own:
    a, b = x["day"] + H, x["day"] + 7 * D + H
    h = raw.span(x["sym"], "1h", a - D, b)
    p = raw.paid(x["sym"], a, b, x["entry"], h.close)
    q = [y for m in pd.period_range(a, b, freq="M") if (y := raw.rates(x["sym"], str(m))) is not None]
    q = pd.concat(q) if q else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    q = q[(q.index > a) & (q.index <= b)]
    f.append((x["sym"], f"{x['day']:%Y-%m-%d}", float(p.sum()), len(p), float(q.abs().max()) if len(q) else np.nan, x["short"], x["forced"] is not None, int(q.index.duplicated().sum())))
F = pd.DataFrame(f, columns=["coin", "day", "funding", "stamps", "largest rate", "short", "forced", "double"]).sort_values("funding")
print(F.head(6).to_string(index=False), "\n", F.tail(3).to_string(index=False), "\nrates beyond 3%:", int((F["largest rate"] > .03).sum()), "| two stamps in one hour:", int(F.double.sum()), "| numbers of stamps", F.stamps.value_counts().to_dict())
