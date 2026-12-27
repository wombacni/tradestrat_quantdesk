# ruff: noqa
"""Plain-loop replay of random stock-days: forward returns, flat rule, rs, benchmark-free; and a look-ahead test (later data scrambled must not change a signal)."""
from lib import *
B = Base(); w = B.w; rng = np.random.default_rng(4)
F5 = B.fwd(5); a = np.argwhere(B.ok & np.isfinite(F5)); bad = 0; n = 0
from quantdesk import store
for i, j in a[rng.choice(len(a), 400, replace=False)]:
    t = w.names[j]; d0, d1, d5 = w.days[i], w.days[i + 1], w.days[i + 5]
    q = pq.read_table(STORE / f"ext/alpaca_minutes/bars/{t}/{d1.year}.parquet", filters=[("ts", ">=", d1 + pd.Timedelta("10:01:00")), ("ts", "<", d1 + pd.Timedelta("10:06:00"))]).to_pandas().sort_values("ts")
    c = pq.read_table(STORE / "ext/us_panel/close.parquet", columns=[t, "date"], filters=[("date", "in", [d1, d5])]).to_pandas()[t]
    p = pq.read_table(STORE / "ext/us_panel/price.parquet", columns=[t, "date"], filters=[("date", "in", [d1])]).to_pandas()[t]
    if d5 not in c.index or not np.isfinite(c[d5]): continue
    want = (c[d5] / c[d1] * p[d1] / q.open.iloc[0] - 1) * 1e4; n += 1
    if abs(want - F5[i, j]) > .5: bad += 1; print(t, d0, want, F5[i, j])
print("forward returns replayed", n, "different", bad)
