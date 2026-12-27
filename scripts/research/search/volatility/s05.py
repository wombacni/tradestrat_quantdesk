"""VO07: volatility targeting on realised variance from minute bars (momentum book, QQQ)."""

import importlib.util

import numpy as np
import pandas as pd
from lib import CUT, EXT, HERE, SCR, funds, log, report, rf, stats


def five_minute_rv() -> pd.Series:
    """Daily sum of squared 5-minute returns, regular session, QQQ (cached once)."""
    out = SCR / "qqq_rv.parquet"
    if not out.exists():
        parts = []
        for y in range(2016, 2022):
            d = pd.read_parquet(
                EXT / f"alpaca_minutes/bars/QQQ/{y}.parquet", columns=["ts", "open", "close"]
            )
            d = d[d.ts < CUT + pd.Timedelta(days=1)]
            t = d.ts.dt.hour * 60 + d.ts.dt.minute
            d = d[(t >= 570) & (t < 960)].set_index("ts")
            g = d.index.normalize()
            last = d.close.groupby([g, d.index.floor("5min")]).last()
            first = np.log(d.open.groupby(g).first())
            lp = np.log(last)
            step = lp.groupby(level=0).diff()
            step = step.fillna(lp - first.reindex(lp.index.get_level_values(0)).values)
            parts.append((step**2).groupby(level=0).sum())
        pd.concat(parts).to_frame("rv").to_parquet(out)
    return pd.read_parquet(out).rv


d = pd.read_parquet(
    EXT / "etf_daily/clean/daily.parquet",
    columns=["date", "ticker", "adj_open", "adj_close"],
    filters=[("date", "<=", CUT), ("ticker", "in", ["QQQ"])],
)
d = (d if "date" in d.columns else d.reset_index()).set_index("date").sort_index()
night = np.log(d.adj_open / d.adj_close.shift(1))
r = funds()
cash = rf(r.index)
q = d.adj_close.pct_change().reindex(r.index)
five = (five_minute_rv() + night**2).reindex(r.index).dropna()
daily = (np.log1p(q) ** 2).reindex(five.index)

spec = importlib.util.spec_from_file_location("plib", HERE.parent / "portfolio/lib.py")
plib = importlib.util.module_from_spec(spec)
spec.loader.exec_module(plib)
book = plib.load("ndx5")
assert book.index.max() <= CUT

forms = {
    "5min 21d": five.rolling(21).mean(),
    "5min 5d": five.rolling(5).mean(),
    "5min 1-5-21": (five + five.rolling(5).mean() + five.rolling(21).mean()) / 3,
    "daily 21d (plain)": daily.rolling(21).mean(),
    "daily 5d (plain)": daily.rolling(5).mean(),
    "daily 1-5-21 (plain)": (daily + daily.rolling(5).mean() + daily.rolling(21).mean()) / 3,
}
S = "2017-01-10"
rows = []
for name, asset in (("momentum book", book), ("QQQ", q.dropna())):
    for f, var in forms.items():
        vol = np.sqrt(var)
        w = (vol.expanding(200).median() / vol).clip(upper=1.0).dropna()
        w = w.reindex(r.index).shift(2).loc[S:].reindex(asset.loc[S:].index)
        net = w * asset.loc[S:] + (1 - w) * cash.reindex(w.index) - w.diff().abs().fillna(0) * 5e-4
        k = float(w.mean())
        const = k * asset.loc[S:] + (1 - k) * cash.reindex(w.index)
        s = stats(const, cash)
        rows.append(
            report(
                "VO07",
                f"{f}, {name}",
                net,
                cash,
                r.SPY,
                w.to_frame("x"),
                {"const_cagr": s["cagr"], "const_sr": s["sr"], "const_dd": s["dd"]},
            )
        )
    s = stats(asset.loc[S:], cash)
    print(name, "untouched", {n: (round(v, 3) if n != "dd_date" else v) for n, v in s.items()})
log(rows, "vo07")
print(
    pd.DataFrame(rows)[["variant", "const_cagr", "const_sr", "const_dd"]]
    .round(3)
    .to_string(index=False)
)
