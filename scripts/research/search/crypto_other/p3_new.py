# ruff: noqa: E501
"""Third pass, part 3: three new ideas with holding times of hours to days (co36, co38, co39), fixed in p3_variants.yaml.
Hourly prices only for Bitcoin and Ether; the 20-coin basket on the 6-hourly table. Writes p3_new.csv."""
import sys

import numpy as np
import p3_lib as p
import p3_limiters as q
import pandas as pd


def pair() -> pd.DataFrame:
    """Hourly last trades of Bitcoin and Ether in USDT, to 31 Dec 2024."""
    t = p.tables.coin_table()
    t = t[t["market"] == "spot"].reset_index(drop=True)
    at = [int(t.index[t["asset"] == a][0]) for a in ("BTC", "ETH")]
    x = np.load(p.tables.folder() / "spot_60/close.npy", mmap_mode="r")
    d = pd.DataFrame(np.array(x[at]).T.astype(float), p.tables.grid("spot", 60), ["BTC", "ETH"]).ffill()
    assert d.index[-1] <= pd.Timestamp("2025-01-01")
    return d


def trades(name, enter, leave, d, cost=10.5e-4):
    """Events held in both coins (half each) or in one; returns per event and a daily book line."""
    r = d.reindex(leave).to_numpy() / d.reindex(enter).to_numpy() - 1
    g = r.mean(axis=1)
    return summary(name, pd.Series(g, enter), 2 * cost)


def summary(name, g, round_trip, share=1.0):
    n = g - round_trip
    yr = 7.0
    v = np.cumprod(1 + share * n.to_numpy())
    by = n.groupby(n.index.year).sum()
    return {"rule": name, "events": len(g), "gross_bp": g.mean() * 1e4, "net_bp": n.mean() * 1e4, "t_gross": g.mean() / g.std() * len(g) ** .5,
            "median_bp": g.median() * 1e4, "ret_y": v[-1] ** (1 / yr) - 1, "dd": (v / np.maximum.accumulate(np.r_[1, v])[1:] - 1).min(),
            "net_double_bp": (g - 2 * round_trip).mean() * 1e4, "years_up": int((by > 0).sum()), "18-20": n[:"2020"].mean() * 1e4, "21-24": n["2021":].mean() * 1e4}


def main():
    d, rows = pair(), []
    end = pd.Timestamp("2025-01-01")
    mon = pd.date_range("2018-01-08", end, freq="W-MON")             # the Monday a weekend ends on, 00 UTC
    fri = mon - pd.Timedelta(hours=51)                               # Friday 21 UTC
    week = (d.reindex(mon - pd.Timedelta(hours=54)).to_numpy() / d.reindex(mon - pd.Timedelta(days=7)).to_numpy() - 1).mean(axis=1)
    rows += [trades("co36 a weekend after a rising week", fri[week > 0], mon[week > 0], d), trades("co36 b weekend after a falling week", fri[week <= 0], mon[week <= 0], d)]
    sofar = (d.reindex(mon - pd.Timedelta(hours=3)).to_numpy() / d.reindex(mon - pd.Timedelta(days=7)).to_numpy() - 1).mean(axis=1)
    m = mon[(sofar > 0) & (mon + pd.Timedelta(hours=12) <= end)]
    rows.append(trades("co36 c Monday 00 to 12 after a rising week", m, m + pd.Timedelta(hours=12), d))
    # shocks, each coin on its own, half the book each
    day, dev = d / d.shift(24) - 1, (d / d.shift(24) - 1).iloc[23::24].rolling(30).std()
    dev = dev.reindex(d.index, method="ffill")
    up = d > d.shift(24 * 28)
    grid = d.index[(d.index.hour % 6 == 0) & (d.index >= pd.Timestamp("2018-01-03")) & (d.index <= end - pd.Timedelta(hours=54))]
    for name, on in {"co39 a after a jump": day > 1.5 * dev, "co39 b after a fall": day < -1.5 * dev, "co39 c after a fall in an uptrend": (day < -1.5 * dev) & up}.items():
        got = []
        for c in d:
            free = pd.Timestamp("2000-01-01")
            for t in grid[on.loc[grid, c].to_numpy()]:
                if t >= free:
                    a, z = t + pd.Timedelta(hours=6), t + pd.Timedelta(hours=54)
                    got.append((a, d.at[z, c] / d.at[a, c] - 1))
                    free = z
        g = pd.Series(dict(sorted((a + pd.Timedelta(seconds=i), r) for i, (a, r) in enumerate(got))))
        rows.append(summary(name, g, 21e-4, share=0.5))
    any48 = (d.shift(-54) / d.shift(-6) - 1).loc[grid]
    print("any 48 hours: mean", (any48.mean() * 1e4).round(0).to_dict(), "| any weekend", round(float((d.reindex(mon).to_numpy() / d.reindex(fri).to_numpy() - 1).mean() * 1e4)),
          "| any Monday 00 to 12", round(float((d.reindex(mon[:-1] + pd.Timedelta(hours=12)).to_numpy() / d.reindex(mon[:-1]).to_numpy() - 1).mean() * 1e4)))
    f = pd.DataFrame(rows).set_index("rule")
    print(f.round(2).to_string())
    # dominance turns, books on the 6-hourly table
    sets = [q.chosen(20, 1 + 7 * k, 6 * (k + 1) % 24, without=(p.BTC,)) for k in range(4)]
    btc, out = p.single(p.BTC, np.ones(len(p.T))), []
    lines = {10: [], 20: []}
    for w in map(p.equal, sets):
        r = (np.vstack([np.zeros((1, w.shape[1])), w[:-1]]) * np.nan_to_num(np.vstack([np.zeros((1, w.shape[1])), p.P[1:] / p.P[:-1] - 1]))).sum(axis=1)
        x = pd.Series(np.cumprod(1 + r) / p.P[:, p.BTC])
        for n in lines:
            lines[n].append((x > x.rolling(4 * n).mean()).to_numpy()[:, None])
    for k, n, gate in (("co38 a 10 days", 10, False), ("co38 b 20 days", 20, False), ("co38 c 10 days and trend", 10, True)):
        t = [np.where(s, p.equal(m), btc) * ((p.past(28)[:, [p.BTC]] > 0) if gate else 1) for s, m in zip(lines[n], sets, strict=True)]
        b, hold = p.book(t, p.D), p.book(btc, p.D[:1], band=9)["r"].to_numpy()
        tr = p.book(btc * (p.past(28) > 0), p.D)["r"].to_numpy()
        r = b["r"].to_numpy()
        c, tt = p.nw(r, (tr if gate else hold)[:, None])
        dbl = p.figures(p.book(t, p.D, times=2.0)["r"].to_numpy())
        out.append({"rule": k, "ret": p.figures(r)[0], "dd": p.figures(r)[1], "ret_double": dbl[0], "turn": b["turn"], "trips": b["trips"], "alpha": c[0] * 365, "t": tt[0]})
    b = p.book([p.equal(m) for m in sets], p.D)["r"].to_numpy()
    print("the 20 held", p.figures(b))
    e = pd.DataFrame(out).set_index("rule")
    print(e.round(2).to_string())
    pd.concat([f, e]).round(4).to_csv(p.tables.Path(__file__).with_name("p3_new.csv"))
    if "--log" in sys.argv:
        for k, x in f.iterrows():
            p.log(k[:4], k[5:], "2018..2024", f"{x.events:.0f} events gross {x.gross_bp:.0f} bp net {x.net_bp:.0f} t {x.t_gross:.1f}")
        for k, x in e.iterrows():
            p.log(k[:4], k[5:], "2018..2024", f"net {x.ret:.1%} dd {x.dd:.0%} t {x.t:.1f}")


if __name__ == "__main__":
    main()
