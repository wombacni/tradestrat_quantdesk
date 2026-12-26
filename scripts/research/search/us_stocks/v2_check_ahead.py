# ruff: noqa: E501
"""Look-ahead test of the second agent's books: with every price, list and filing after 28 June 2019 cut away,
the picks before that day must be the same."""

import pandas as pd
import v2_core
from us23_compare_lib import his
from v2_batch import features

for tag in "SR":
    v2_core.END = "2021-12-31"
    a = v2_core.Panel(tag)
    v2_core.END = "2019-06-28"
    b = v2_core.Panel(tag)
    b.f = b.f[b.f["accepted"] < pd.Timestamp("2019-06-29", tz="UTC")]
    x = {a.days[t]: {a.names[j] for j in h} for t, h in his(a).items()}
    y = {b.days[t]: {b.names[j] for j in h} for t, h in his(b).items()}
    assert len(y) >= 28 and all(x[d] == y[d] for d in y), tag
    t = b.signals[-1]
    p, q = features(a, t), features(b, t)
    for k in p:
        u, v = (s[k][1] if isinstance(s[k], tuple) else s[k] for s in (p, q))
        u, v = u.rename(index=dict(enumerate(a.names))), v.rename(index=dict(enumerate(b.names)))
        pd.testing.assert_series_equal(u.sort_index(), v.sort_index(), check_names=False)
    print(tag, "same picks on", len(y), "signal days; same scores for", len(p), "new rules")
    e = v2_core.us_panel.load(
        v2_core.SETS[tag], start="2017-01-03", end="2021-12-31"
    ).ends.set_index("label")
    held = {n: d for d, h in x.items() for n in h}
    gone = [n for n, d in held.items() if n in e.index and 0 <= (e.loc[n, "last"] - d).days <= 33]
    print("   reasons for holdings that ended:", e.loc[gone, "reason"].value_counts().to_dict())
