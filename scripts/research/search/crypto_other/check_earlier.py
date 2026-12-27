# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""co09 b on Bitcoin before the screened years (Aug 2012 to Mar 2016, settings unchanged), and how often it stands still."""
import pandas as pd

import base as b
import check_protection as c
import screen_timing as s

d = pd.read_parquet(b.STORE / "ext/crypto/clean/bitstamp_daily.parquet", columns=["date", "close", "volume"],
                    filters=[("coin", "==", "BTC"), ("date", "<=", pd.Timestamp("2016-03-31").to_pydatetime()),
                             ("date", ">=", pd.Timestamp("2012-08-01").to_pydatetime())])
x = d[d["volume"] > 0].set_index("date")["close"].sort_index()
r = x.reindex(pd.date_range(x.index[0], x.index[-1])).ffill().pct_change().dropna()
k = c.line("BTC Aug 2012 to Mar 2016", r)
text = (f"ret {k['ret']:.0%} dd {k['dd']:.0%} S {k['S']:.2f} | hold {k['hold']:.0%} dd {k['hold_dd']:.0%} S {k['hold_S']:.2f} | same exposure "
        f"{k['same_ret']:.0%} dd {k['same_dd']:.0%} | alpha t {k['t_hold']:.1f}")
print(text)
b.log("co09", "b on earlier Bitcoin", "2012-08..2016-03", text)
e = s.protect(True)
for y, q in e.groupby(e.index.year):
    print(y, f"mean exposure {q.mean():.0%}, changes {(q.diff().abs() > 0).sum()}, days at zero {(q == 0).sum()}, days at full {(q > 0.95).sum()}")
flat = (e < 0.05).astype(int)
print("longest spell below 5%:", int(flat.groupby((flat.diff() != 0).cumsum()).sum().max()), "days; longest without a change:",
      int((e.diff().abs() == 0).astype(int).groupby((e.diff().abs() != 0).cumsum()).sum().max()))
v = b.account(s.P.loc[b.START:], s.both(e.reindex(b.GRID, method="ffill")).loc[b.START:], 26)[0]
h = b.account(s.P.loc[b.START:], s.both((e * 0 + 1).reindex(b.GRID, method="ffill")).loc[b.START:], 26)[0]
for y in range(2016, 2025):
    f = lambda z: z.loc[f"{y}-01-01":f"{y + 1}-01-01 00:00"]
    print(y, f"rule {f(v).iloc[-1] / f(v).iloc[0] - 1:.0%} hold {f(h).iloc[-1] / f(h).iloc[0] - 1:.0%}")
