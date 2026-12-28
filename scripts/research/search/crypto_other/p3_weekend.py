# ruff: noqa: E501
"""Third pass: what is left of co36 a (weekend after a rising week) and co39 a (after a jump)? Checks, no new settings:
other start days of the week, the 28-day trend, each year, later fills, the years before 2018, 20 other coins."""
import sys

import numpy as np
import p3_lib as p
import p3_limiters as q
import p3_new as w
import pandas as pd

H = pd.Timedelta(hours=1)
END = pd.Timestamp("2025-01-01")


def week_rule(d: pd.DataFrame, first: str, weekday: int, late: int = 0, last=END):
    """(return held 51 hours from day 4 21:00, up-week flag, 28-day trend flag at the signal), mean of the coins, for weeks that begin on ``weekday``."""
    end = pd.date_range(first, last, freq="D")
    end = end[end.weekday == weekday]
    x = lambda t: d.reindex(t).to_numpy()  # noqa: E731
    held = (x(end) / x(end - (51 - late) * H) - 1).mean(axis=1)
    sig = (x(end - 54 * H) / x(end - 168 * H) - 1).mean(axis=1) > 0
    trend = (x(end - 54 * H) / x(end - (54 + 672) * H) - 1).mean(axis=1) > 0
    return pd.DataFrame({"r": held * 1e4, "up": sig, "trend": trend}, index=end).dropna()


def t2(a, b):
    return (a.mean() - b.mean()) / (a.var() / len(a) + b.var() / len(b)) ** .5


def show(name, z):
    a, b = z["r"][z["up"]], z["r"][~z["up"]]
    line = f"{name}: after rise {a.mean():.0f} bp (n {len(a)}, t {a.mean() / a.std() * len(a) ** .5:.1f}), after fall {b.mean():.0f} (n {len(b)}), difference t {t2(a, b):.1f}"
    print(line)
    if "--log" in sys.argv:
        p.log("co36", f"check a {name}", "to 2024-12-31", line.split(": ", 1)[1].replace('"', ""))


def main():
    d = w.pair()
    z = week_rule(d, "2018-01-08", 0)
    show("as screened", z)
    print(z[z["up"]].groupby(z.index[z["up"]].year)["r"].agg(["mean", "count"]).round(0).T.to_string())
    print("without the best 5 weekends", round(z["r"][z["up"]].sort_values()[:-5].mean()))
    print("by week and 28-day trend:", z.groupby(["trend", "up"])["r"].agg(["mean", "count", "std"]).round(0).to_dict("index"))
    c, t = p.nw(z["r"].to_numpy(), z[["up", "trend"]].to_numpy(float), lags=4)
    print("regression on both flags:", c.round(0), "t", t.round(1))
    for k, day in enumerate(("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")):
        if k:
            show(f"weeks that end on {day} 00 UTC", week_rule(d, "2018-01-08", k))
    show("three hours later", week_rule(d, "2018-01-08", 0, late=3))
    for c in d:
        show(c, week_rule(d[[c]], "2018-01-08", 0))
    old = pd.DataFrame({"BTC": p._hourly("bitstamp_hourly.parquet", "BTC")}).loc[:"2018-01-01"]
    show("Bitcoin on Bitstamp 2015 to 2017", week_rule(old, "2015-03-02", 0, last=pd.Timestamp("2018-01-01")))
    # 20 most traded others, 6-hourly table: bought Saturday 00 (no 21 UTC row), the week's move to Friday 18
    m, rows = q.chosen(20, 1, 0, without=(p.BTC, p.ETH)), []
    pos = {t: i for i, t in enumerate(p.T)}
    for t in pd.date_range("2018-01-08", END, freq="W-MON"):
        i = pos[t]
        a = p.equal(m[[i - 9]])[0]
        rows.append((t, np.nansum(a * (p.P[i] / p.P[i - 8] - 1)) * 1e4, np.nansum(a * (p.P[i - 9] / p.P[i - 28] - 1)) > 0, True))
    show("20 other coins from Saturday 00", pd.DataFrame(rows, columns=["t", "r", "up", "trend"]).set_index("t"))
    # the book of co36 a against holding and the trend: daily, half and half
    enter, leave = z.index[z["up"]] - 51 * H, z.index[z["up"]]
    on = pd.Series(0.0, d.index)
    for a, b in zip(enter, leave, strict=True):
        on.loc[a + H: b] = 1.0
    hourly = d.pct_change().mean(axis=1) * on
    daily = (1 + hourly).groupby((hourly.index - H).normalize()).prod() - 1
    cost = pd.Series(0.0, daily.index)
    cost.loc[enter.normalize()] += 10.5e-4
    cost.loc[leave - pd.Timedelta(days=1)] += 10.5e-4
    net = (daily - cost).loc["2018-01-03":]
    done = pd.read_pickle(p.SCRATCH / "p3_daily.pkl")
    x = pd.DataFrame({"n": net, "h": done["hold BTC"], "t": done["a BTC, 28-day trend"], "f": done["f BTC, trend and volatility 60%"]}).dropna()
    c, t = p.nw(x["n"].to_numpy(), x[["h", "t"]].to_numpy())
    print("book:", np.round(p.figures(x["n"].to_numpy()), 3), "sharpe", round(p.ratio(x["n"]), 2), "alpha on Bitcoin and its trend", round(c[0] * 365, 3), "t", round(t[0], 1), "correlation", x.corr().loc["n"].round(2).to_dict())
    gaps = pd.Series(enter[1:] - leave[:-1]).max()
    print("longest time out", gaps, "round trips a year", round(len(enter) / 7, 1))
    # co39 a: is a jump more than the trend?
    day, dev = d / d.shift(24) - 1, (d / d.shift(24) - 1).iloc[23::24].rolling(30).std().reindex(d.index, method="ffill")
    g = d.index[(d.index.hour == 0) & (d.index >= "2018-01-03") & (d.index <= END - 54 * H)]
    nxt = (d.shift(-54) / d.shift(-6) - 1).loc[g] * 1e4
    for c in d:
        y = pd.DataFrame({"y": nxt[c], "jump": (day[c] > 1.5 * dev[c]).loc[g].astype(float), "trend": (d[c] > d[c].shift(672)).loc[g].astype(float)}).dropna()
        b, t = p.nw(y["y"].to_numpy(), y[["jump", "trend"]].to_numpy(), lags=4)
        late = y.loc["2022":]
        b2, t_2 = p.nw(late["y"].to_numpy(), late[["jump", "trend"]].to_numpy(), lags=4)
        print("co39 a", c, "extra bp in 48 h of a jump, of the trend:", b[1:].round(0), "t", t[1:].round(1), "| 2022 to 2024", b2[1:].round(0), t_2[1:].round(1))
        if "--log" in sys.argv:
            p.log("co39", f"check a {c}: beside the 28-day trend", "2018..2024", f"jump {b[1]:.0f} bp t {t[1]:.1f}; 2022-24 {b2[1]:.0f} bp t {t_2[1]:.1f}")


if __name__ == "__main__":
    main()
