# ruff: noqa: E501
"""Step 1: does the futures cover track the real fund, 2011 to 2021? Nothing about the rule is computed here."""

import numpy as np
import p2_lib as p
import pandas as pd

c = (p.COVER + p.RF).loc["2011-01-05":]
f = p.R.VIXY.loc[c.index]
ok = c.notna() & f.notna()
c, f = c[ok], f[ok]
net = c - 0.0085 / 252  # the fund's fee (0.85% a year, from memory)
sw = pd.Timestamp("2020-10-26")
for tag, k in (
    ("all", c.index > c.index[0]),
    ("settled 16:15", c.index < sw),
    ("settled 16:00", c.index > sw),
):
    a, b = np.log1p(net[k]), np.log1p(f[k])
    five = lambda s: s.rolling(5).sum().iloc[4::5]  # noqa: E731
    fig = (
        f"corr daily {a.corr(b):.3f}, 5 days {five(a).corr(five(b)):.3f}; log growth a year futures less fee "
        f"{a.mean() * 252:.3f}, fund {b.mean() * 252:.3f}, difference {(a - b).mean() * 252:+.3f}; "
        f"autocorr of the daily difference {(a - b).autocorr():.2f}"
    )
    print(tag, fig)
    p.log(f"tracking against VIXY, {tag}", f"{a.index[0].date()} to {a.index[-1].date()}", fig)
y = pd.DataFrame({"futures": np.log1p(net), "fund": np.log1p(f)}).groupby(c.index.year).sum()
y["diff"] = y.futures - y.fund
print(y.round(3).to_string())
print("largest daily gaps", (np.log1p(net) - np.log1p(f)).abs().nlargest(6).round(3).to_dict())
full = p.COVER.loc["2004-04-01":]
print(
    "days without the cover by year",
    full.isna().groupby(full.index.year).sum().loc[lambda s: s > 0].to_dict(),
)
print("last missing", full[full.isna()].index.max())
