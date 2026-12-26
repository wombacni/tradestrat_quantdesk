# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Third round: co18 (CFTC positions), co19 (how the base is reset), co20 (buying broken pegs)."""
import numpy as np
import pandas as pd

import base as b
import screen_more as m
import screen_timing as s
from base import H

PEGS = ["DAI", "PYUSD", "TUSD", "USDC", "USDG", "USDQ", "USDS", "USDT", "UST"]


def cot():
    c = pd.read_parquet(b.STORE / "ext/futures_proxies/clean/cot_financial.parquet",
                        filters=[("market", "==", "BITCOIN - CHICAGO MERCANTILE EXCHANGE")]).reset_index()
    seen = pd.DatetimeIndex(pd.to_datetime(c["available"])).tz_localize(None).normalize()
    c = c[seen <= b.COIN_END].set_index(seen[seen <= b.COIN_END] + pd.Timedelta(days=1)).sort_index()
    oi = c["open_interest"]
    am = (c["asset_mgr_long"] - c["asset_mgr_short"]) / oi
    small = (c["nonrept_long"] - c["nonrept_short"]) / oi
    lev = (c["lev_short"] - c["lev_long"]) / oi
    med = lambda x: x.rolling(52).median()
    sig = {"a": (am > am.shift(4)).where(am.shift(4).notna()), "b": (small < med(small)).where(med(small).notna()),
           "c": (lev < med(lev)).where(med(lev).notna())}
    print(len(c), "reports from", c.index[0].date())
    for k, x in sig.items():
        x = x.dropna()
        m.judge("cot", s.both(b.lagged(x.astype(float))), "co18", k, start=x.index[0] + 24 * H)


def reset():
    d = s.P[s.P.index.hour == 0].loc[b.START:]
    r = d.pct_change().dropna().to_numpy()
    for k in "abc":
        x, path, n = np.array([0.5, 0.5]), [], 0
        for i, q in enumerate(r):
            x = x * (1 + q)
            w = x[0] / x.sum()
            if (k == "b" and d.index[i + 1].day == 1) or (k == "c" and abs(w - 0.5) > 0.05):
                x = np.full(2, x.sum() / 2) * (1 - abs(w - 0.5) * 2 * 26e-4)
                n += 1
            path.append(x.sum())
        v = pd.Series(np.r_[1, path], d.index)
        z = b.stats(v, s.RF)
        per = " ".join(f"{p}: {v.loc[a:e].iloc[-1] / v.loc[a:e].iloc[0] - 1:.0%}" for p, (a, e) in b.PERIODS.items())
        m.say("co19", k, "2016-04..2024", f"ret {z['ret']:.1%} S {z['sharpe']:.2f} dd {z['maxdd']:.0%} resets a year {n / 8.75:.0f} | {per}")


def pegs():
    px = {}
    for c in PEGS:
        f = b.STORE / f"ext/crypto/clean/kraken_hourly/{c}USD.parquet"
        d = pd.read_parquet(f, columns=["bar_end", "close", "volume"],
                            filters=[("bar_end", "<=", (b.COIN_END + 24 * H).tz_localize("UTC").to_pydatetime())])
        d = d[d["volume"] > 0]
        px[c] = pd.Series(d["close"].to_numpy(), pd.DatetimeIndex(d["bar_end"]).tz_convert("UTC").tz_localize(None))
    for k, low, most in (("a", 0.99, None), ("b", 0.98, None), ("c", 0.99, 30)):
        out = []
        for c, x in px.items():
            i = 0
            while i < len(x) - 1:
                if x.iloc[i] >= low:
                    i += 1
                    continue
                e = i + 1                                       # the next traded hour's close
                j = e
                while j < len(x) - 1 and x.iloc[j] <= 0.998 and not (most and x.index[j] - x.index[e] > pd.Timedelta(days=most)):
                    j += 1
                j = min(j + 1, len(x) - 1)
                out.append((c, x.index[e], x.index[j], x.iloc[j] / x.iloc[e] * (1 - 26e-4) ** 2 - 1))
                i = j + 1
        t = pd.DataFrame(out, columns=["coin", "in", "out", "net"])
        t["days"] = (t["out"] - t["in"]).dt.total_seconds() / 86400
        by = " ".join(f"{c}: {len(g)} trades mean {g['net'].mean():.2%} worst {g['net'].min():.0%} median days {g['days'].median():.1f}" for c, g in t.groupby("coin"))
        yr = " ".join(f"{y}:{len(g)}/{g['net'].sum():.0%}" for y, g in t.groupby(t["in"].dt.year))
        no = t[t["coin"] != "UST"]
        m.say("co20", k, "2017..2024", f"{len(t)} trades net mean {t['net'].mean():.2%} median {t['net'].median():.2%} hit {(t['net'] > 0).mean():.0%} sum {t['net'].sum():.0%}, without UST {no['net'].sum():.0%} | "
              f"{by} | year trades/sum {yr} | longest {t['days'].max():.0f} days")


if __name__ == "__main__":
    cot()
    reset()
    pegs()
