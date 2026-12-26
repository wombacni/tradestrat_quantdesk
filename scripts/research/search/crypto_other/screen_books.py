# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Screens co01 (carry), co07 (Bitcoin against a basket), co11 (weekend to Nasdaq), co14 (Kraken listings)."""
import sys

import numpy as np
import pandas as pd

import base as b

RF = b.bills()
YEAR = 365.25


def say(idea, var, period, text):
    print(idea, var, period, text)
    if "--log" in sys.argv:
        b.log(idea, var, period, text)


def common():
    """Hourly close of both markets and funding for assets with a spot and a perpetual series; volume of the pair."""
    t = b.tables.coin_table()
    s, u = (t[t["market"] == m].reset_index(drop=True) for m in ("spot", "um"))
    s1, u1 = (x.drop_duplicates("asset", keep="first") for x in (s, u))
    both = [a for a in s1["asset"] if a in set(u1["asset"])]
    # contracts of 1000 coins have another asset price: the ratio of returns is what counts, so units do not matter
    start = pd.Timestamp("2020-01-01")

    def get(m, tab, field):
        x = np.load(b.tables.folder() / f"{m}_60" / f"{field}.npy", mmap_mode="r")
        rows = [tab.index[tab["asset"] == a][0] for a in both]
        g = b.tables.grid(m, 60)
        return pd.DataFrame(np.array(x[rows][:, g.get_indexer([start + b.H])[0]:]).T, g[g > start], both)

    return get("spot", s1, "close"), get("um", u1, "close"), get("um", u1, "funding"), get("spot", s1, "quote"), \
        get("um", u1, "quote")


def carry(spot, perp, fund, weights, fee_spot=26.0, fee_perp=6.0, capital=1.25):
    """Daily return on capital: long spot, short perpetual of equal value, reset at every Monday 00 UTC and at a change."""
    day = spot.index[spot.index.hour == 0]
    w = weights.reindex(day).ffill().fillna(0.0)
    s, p = spot.ffill(), perp.ffill()
    rows, prev, worst = [], pd.Series(0.0, w.columns), 0.0
    f = fund.fillna(0).groupby((fund.index - b.H).floor("D") + pd.Timedelta(days=1)).sum()
    s, p = s.reindex(day), p.reindex(day)
    rs, rp = s.pct_change().fillna(0), p.pct_change().fillna(0)
    lev = pd.Series(1.0, w.columns)
    for i in range(1, len(day)):
        x = w.iloc[i - 1]
        fresh = not np.allclose(x, prev)
        cost = 0.0
        if fresh or day[i - 1].day_of_week == 0:
            cost = (x - prev).abs().sum() * (fee_spot + fee_perp) / 1e4
            if not fresh:
                cost = (x * (lev - 1).abs()).sum() * (fee_spot + fee_perp) / 1e4
            lev = pd.Series(1.0, w.columns)
        gain = (x * lev * (rs.iloc[i] - rp.iloc[i] + f.iloc[i].reindex(w.columns))).sum()
        lev = lev * (1 + rs.iloc[i])
        worst = max(worst, float((lev[x > 0] - 1).max()) if (x > 0).any() else 0)
        prev = x
        rows.append((gain - cost) / capital)
    return pd.Series(rows, day[1:]), worst, w


def carry_row(name, r, w):
    rf = RF.reindex(r.index - pd.Timedelta(days=1)).ffill().to_numpy()
    x = r - rf
    yearly = " ".join(f"{y}:{g.sum():.1%}/{x[g.index].sum():.1%}" for y, g in r.groupby(r.index.year) if len(g) > 5)
    v = (1 + r).cumprod()
    return (f"{name}: ret {v.iloc[-1] ** (YEAR / len(r)) - 1:.1%} over bills {x.mean() * YEAR:.1%} vol {r.std() * YEAR ** .5:.1%} "
            f"S {x.mean() / x.std() * YEAR ** .5:.2f} dd {(v / v.cummax() - 1).min():.1%} on {(w.sum(axis=1) > 0).mean():.0%} "
            f"by year ret/over bills {yearly}")


def co01():
    spot, perp, fund, qs, qu = common()
    day = spot.index[spot.index.hour == 0]
    f7 = fund.rolling(168).sum().reindex(day) * 52.18
    two = pd.DataFrame(0.0, day, spot.columns)
    two[["BTC", "ETH"]] = 0.5
    live = f7[["BTC", "ETH"]]
    bill = (RF.reindex(day - pd.Timedelta(days=1)).ffill() * YEAR).to_numpy()
    on = pd.DataFrame(np.nan, day, ["BTC", "ETH"])
    for c in on:
        on.loc[live[c] > bill + 0.05, c] = 0.5
        on.loc[live[c] < bill, c] = 0.0
    gate = pd.DataFrame(0.0, day, spot.columns)
    gate[["BTC", "ETH"]] = on.ffill().fillna(0).shift(1).fillna(0)
    vol = (qs + qu).rolling(24).sum().reindex(day).rolling(30).median()
    ok = spot.reindex(day).notna() & perp.reindex(day).notna() & (qs.rolling(24).sum().reindex(day).rolling(30).min() > 0)
    rank = vol.where(ok).rank(axis=1, ascending=False)
    pick = f7.where(rank <= 20).rank(axis=1, ascending=False) <= 5
    five = pick.astype(float).div(pick.sum(axis=1).clip(lower=1), axis=0)
    five = five[five.index.day_of_week == 0].reindex(day).ffill().shift(1).fillna(0)
    five.loc[: "2020-06-01"] = 0
    for k, w in (("a", two), ("b", gate), ("c", five)):
        for tag, fs, fp in (("retail 26+6", 26, 6), ("double", 52, 12), ("large venue 11+6", 11, 6)):
            r, worst, ww = carry(spot, perp, fund, w, fs, fp)
            r = r.loc["2020-02-01" if k != "c" else "2020-06-02":]
            text = carry_row(tag, r, ww) + f" largest rise inside a week {worst:.0%}"
            if tag == "retail 26+6":
                r.to_frame("r").to_parquet(f"/private/tmp/claude-501/s/458681496549/scratchpad/search/crypto_other/carry_{k}.parquet")
                say("co01", k, "2020..2024", text)
            else:
                print("     ", text)


def basket(n: int):
    """Daily level of an equal-weight basket of the n most traded coins without Bitcoin, chosen on Mondays (volume of
    30 days, a day late), dead coins included at their last price; and Bitcoin in the same quote (USDT)."""
    close, quote = b.archive("spot", "close"), b.archive("spot", "quote")
    asset = b.tables.coin_table().query("market == 'spot'")["asset"].to_numpy()
    day = close.index[close.index.hour == 0]
    q = quote.rolling(24).sum().reindex(day)
    live = q.rolling(30).min() > 0
    med = q.rolling(30).median().where(live)
    px = close.ffill(limit=24 * 400).reindex(day)
    btc = px.iloc[:, np.flatnonzero(asset == "BTC")[0]]
    med.iloc[:, np.flatnonzero(asset == "BTC")] = np.nan
    pick = (med.rank(axis=1, ascending=False) <= n).astype(float)
    w = pick.div(pick.sum(axis=1).clip(lower=1), axis=0)
    w = w[w.index.day_of_week == 0].reindex(day).ffill().shift(1).fillna(0)
    r = px.pct_change().fillna(0).clip(upper=5)
    gross = (w.shift(1).fillna(0) * r).sum(axis=1)
    turn = w.diff().abs().sum(axis=1)
    return gross, turn, btc.pct_change().fillna(0), day


def co07():
    g, turn, rb, day = basket(10)
    start = "2018-04-01"
    lv, lb = (1 + g).cumprod(), (1 + rb).cumprod()
    hold = (g + rb) / 2 - turn * 0.5 * 31e-4
    for k, n, cash in (("a", 28, False), ("b", 28, True), ("c", 90, False)):
        a, c = lv / lv.shift(n) - 1, lb / lb.shift(n) - 1
        s = (a > c).astype(float)
        risk = (np.maximum(a, c) > 0).astype(float) if cash else s * 0 + 1
        m = day.day_of_week == 0
        s, risk = (x[m].reindex(day).ffill().shift(1).fillna(0) for x in (s, risk))
        wa, wb = s * risk, (1 - s) * risk
        cost = (wa.diff().abs().fillna(0) * 31 + wb.diff().abs().fillna(0) * 26) / 1e4 + wa * turn * 31e-4
        r = (wa.shift(1) * g + wb.shift(1) * rb - cost).loc[start:]
        h, x = hold.loc[start:], rb.loc[start:]
        bb, t = b.nw(r.to_numpy(), np.column_stack([h, x]))
        f = lambda z: f"{(1 + z).prod() ** (YEAR / len(z)) - 1:.1%} S {z.mean() / z.std() * YEAR ** .5:.2f} dd {((1 + z).cumprod() / (1 + z).cumprod().cummax() - 1).min():.0%}"
        per = " ".join(f"{y}:{(1 + q).prod() - 1:.0%}/{(1 + h[q.index]).prod() - 1:.0%}" for y, q in r.groupby(r.index.year))
        say("co07", k, f"{start}..2024", f"net {f(r)} | half basket half BTC {f(h)} | BTC {f(x)} | basket {f((g - turn * 31e-4).loc[start:])} | "
            f"alpha on both {bb[0] * 365:.1%} t {t[0]:.1f} | switches a year {wa.diff().abs().loc[start:].sum() / len(r) * YEAR:.0f} | year rule/half {per}")


def co11():
    p = b.majors()["BTC"]
    q = b.fund("QQQ")
    q = q[q.index >= "2016-01-01"]
    oc = q["adj_close"] / q["adj_open"] - 1
    gap = q["adj_open"] / q["adj_close"].shift(1) - 1
    mon = oc[oc.index.day_of_week == 0]
    sun = mon.index - pd.Timedelta(hours=2)              # Sunday 22 UTC
    wk = p.reindex(sun).to_numpy() / p.reindex(sun - pd.Timedelta(hours=49)).to_numpy() - 1
    bad = wk < -0.03
    x, y = mon[bad], mon[~bad]
    d = x.mean() - y.mean()
    t = d / np.sqrt(x.var() / len(x) + y.var() / len(y))
    z = gap.reindex(mon.index)
    late = mon.index >= "2020-01-01"
    say("co11", "a", "2016..2021", f"Mondays after BTC weekend < -3%: {len(x)}, open to close {x.mean() * 1e4:.0f} bp against {y.mean() * 1e4:.0f} bp, t {t:.1f}; "
        f"overnight gap {z[bad].mean() * 1e4:.0f} against {z[~bad].mean() * 1e4:.0f} bp; 2020-21 only: {mon[bad & late].mean() * 1e4:.0f} against {mon[~bad & late].mean() * 1e4:.0f} bp, n {int((bad & late).sum())}")


def co14():
    k = pd.read_parquet(b.STORE / "ext/crypto/clean/listing.parquet", columns=["exchange", "coin", "quote", "kind", "first_bar"],
                        filters=[("exchange", "==", "kraken"), ("kind", "==", "coin"), ("first_bar", "<=", b.COIN_END.to_pydatetime())])
    close = b.archive("spot", "close")
    t = b.tables.coin_table().query("market == 'spot'")
    close.columns = t["asset"].to_numpy()
    close = close.loc[:, ~close.columns.duplicated()]
    d = close[close.index.hour == 0]
    g, _, rb, day = basket(10)
    lv = (1 + g).cumprod()
    for v, n in (("a", 7), ("b", 28)):
        rows = []
        for r in k.itertuples():
            if r.coin not in d or r.first_bar < pd.Timestamp("2018-01-01"):
                continue
            buy = r.first_bar.normalize() + pd.Timedelta(days=2)      # listed on day 1, bought at the end of day 2
            out = buy + pd.Timedelta(days=n)
            if out > d.index[-1] or buy not in d.index:
                continue
            s = d[r.coin]
            if s.loc[: buy - pd.Timedelta(days=32)].notna().sum() == 0 or np.isnan(s[buy]):
                continue
            end = s.loc[buy:out].ffill().iloc[-1]
            rows.append((buy, end / s[buy] - 1, lv[out] / lv[buy] - 1))
        e = pd.DataFrame(rows, columns=["at", "coin", "basket"])
        e["x"] = e["coin"] - e["basket"]
        m = e.groupby(e["at"].dt.to_period("M"))["x"].mean()
        say("co14", v, "2018..2024", f"{len(e)} listings in {len(m)} months: coin minus basket mean {e['x'].mean():.1%} median {e['x'].median():.1%} "
            f"by month {m.mean():.1%} t {m.mean() / m.std() * len(m) ** .5:.1f}; below basket {(e['x'] < 0).mean():.0%}; "
            + " ".join(f"{y}:{q.mean():.1%}({len(q)})" for y, q in e.groupby(e['at'].dt.year)["x"]))


if __name__ == "__main__":
    which = [a for a in sys.argv[1:] if not a.startswith("--")] or ["co01", "co07", "co11", "co14"]
    for f in which:
        globals()[f]()
