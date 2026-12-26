# ruff: noqa: E501
"""Look-ahead check of the lit.py signals: values up to a cut do not change when later rows are removed or altered."""

import lib
import lit
import screen_risk as sr

m = lib.market()["mkt"]
cut = "2001-06-29"
short, shaken = m.loc[:cut], m.copy()
shaken.loc[shaken.index > cut] *= -3
for name, f in (("price_under", lit.price_under), ("vol V1", lambda x: lit.vol_states(x, 10)["V1"])):
    a, b, c = f(m).loc[:cut], f(short), f(shaken).loc[:cut]
    assert a.equals(b.reindex(a.index)) and a.equals(c), name
    print("ok", name)
days = m.loc["1995-01-01":cut].index
a = lit.unemployment(days)
lit.END = lib.pd.Timestamp(cut) if hasattr(lib, "pd") else __import__("pandas").Timestamp(cut)
assert a.equals(lit.unemployment(days))
print("ok unemployment (releases after the cut removed)")
# the held exposure of day t uses the signal of t-1 at the latest
s = lit.price_under(m).astype(float)
t = s.copy()
k = s.index[s.index <= cut][-1]
t.loc[k:] = 1 - t.loc[k:]
assert sr.monthly(s, 1.0).loc[:k].equals(sr.monthly(t, 1.0).loc[:k])
print("ok lag")
