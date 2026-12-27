# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Carry a and b at 1.5 times the spot leg (25% margin was not enough: weekly rises reached 43%)."""
import pandas as pd

import screen_books as s

for k in "abc":
    r = pd.read_parquet(f"/private/tmp/claude-501/s/458681496549/scratchpad/search/crypto_other/carry_{k}.parquet")["r"] * 1.25 / 1.5
    rf = s.RF.reindex(r.index - pd.Timedelta(days=1)).ffill().to_numpy()
    x = r - rf
    v = (1 + r).cumprod()
    print(k, f"ret {v.iloc[-1] ** (365.25 / len(r)) - 1:.1%} over bills {x.mean() * 365:.1%} S {x.mean() / x.std() * 365 ** .5:.1f} dd {(v / v.cummax() - 1).min():.1%}",
          " ".join(f"{y}: {q.sum():.1%}/{x[q.index].sum():.1%}" for y, q in r.groupby(r.index.year) if len(q) > 5),
          f"worst month over bills {x.groupby(x.index.to_period('M')).sum().min():.1%}")
