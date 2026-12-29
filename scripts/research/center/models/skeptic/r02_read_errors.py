# ruff: noqa: E501
"""models-r02, the skeptic on the read, part A: largest coin-days against spot, coins that stop trading, young contracts, size
of the fills, cost rates, and who could be ranked. python r02_read_errors.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, np, pd


def holdings(R, form="stakes"):
    """(net money at the close of each hour over the day's first equity, hours x perpetuals; row of the first hour)."""
    b, m = R.book(form), R.get("market")
    d = b.deals
    u = np.zeros((len(m.times) + 1, len(m.names)))
    a, z, c = (d[k].to_numpy(int) for k in ("entry", "exit", "coin"))
    np.add.at(u, (a, c), d["units"].to_numpy(float))
    np.add.at(u, (np.minimum(z, len(m.times)), c), -d["units"].to_numpy(float))
    u = np.cumsum(u, axis=0)[:-1]
    u[np.abs(u) < 1e-12] = 0
    e = pd.Series(b.equity[:-1], b.days).reindex((m.times - pd.Timedelta(hours=1)).normalize()).to_numpy()
    return u * np.nan_to_num(m.mark) / e[:, None], u


def main(folder):
    R = Built(folder, "read")
    b, m, s = R.book(), R.get("market"), R.get("steps")
    on, y = R.on(b), 365 / R.on(b).sum()
    names, asset = np.array(m.names), R.assets()
    each = b.by_coin()[on]
    days = b.days[on]
    # ---- largest coin-days against spot
    sp = R.get("spot")
    where = {n.split("/")[1]: i for i, n in enumerate(sp["names"])}
    spot = pd.DataFrame(sp["close"]).ffill().to_numpy()
    k = np.argsort(-np.abs(each), axis=None)[:40]
    rows = []
    for d, c in zip(*np.unravel_index(k, each.shape), strict=True):
        i = m.times.get_loc(days[d])
        p = m.mark[i + 24, c] / m.mark[i, c] - 1
        j = where.get(asset[c])
        q = spot[i + 24, j] / spot[i, j] - 1 if j is not None else np.nan
        rows.append((str(days[d].date()), names[c], each[d, c] * 100, p * 100, q * 100, (p - q) * 100))
    t = pd.DataFrame(rows, columns=["day", "coin", "points of the day", "perpetual %", "spot %", "apart"])
    print("1. forty largest coin-days: largest distance perpetual to spot", t["apart"].abs().max().round(2), "points; without a spot price", int(t["spot %"].isna().sum()))
    print(t.head(14).round(2).to_string())
    # ---- all held coin-days against spot
    w, u = holdings(R)
    gap = []
    for c in np.flatnonzero(np.abs(each).sum(0) > 0):
        j = where.get(asset[c])
        i = m.times.get_indexer(days)
        with np.errstate(all="ignore"):
            r = m.mark[i + 24, c] / m.mark[i, c] - spot[i + 24, j] / spot[i, j]
        gap.append(np.nansum(np.nan_to_num(r) * w[i, c]))
    print("   price gain of the money at 00:00, perpetual less spot, points a year:", round(sum(gap) * y * 100, 2))
    # ---- coins that stop trading before the end
    last = m.last
    dead = np.flatnonzero((last < len(m.times) - 24) & (last > 0))
    print("2. contracts that stop before the end of the read:", len(dead), "; ever held:", int((np.abs(each[:, dead]).sum(0) > 0).sum()))
    side = ((b.price + b.funding)[on] / b.equity[:-1][on, None, None])
    left = np.full(each.shape, np.inf)
    end_day = (m.times[last[dead]] - pd.Timedelta(hours=1)).normalize()
    for c, e in zip(dead, end_day, strict=True):
        left[:, c] = np.where(days <= e, (e - days).days, np.inf)
    for n in (7, 14, 30, 60):
        near = left < n
        print(f"   last {n} days of a contract: net {each[near].sum() * y * 100:.2f} points a year, long parts {side[:, 0][near].sum() * y * 100:.2f}, short parts {side[:, 1][near].sum() * y * 100:.2f}, coin-days held {int((np.abs(each[near]) > 0).sum())}")
    # ---- young contracts
    t0 = np.where(m.traded.any(0), np.argmax(m.traded, axis=0), len(m.times))
    first = pd.to_datetime(R.get("coins")["um"]["first"]).to_numpy()
    age = (days.to_numpy()[:, None] - first[None]) / np.timedelta64(1, "D")
    for a, z in ((0, 30), (30, 60), (60, 120), (120, 365), (365, 9999)):
        x = (age >= a) & (age < z)
        print(f"3. contracts {a} to {z} days old: net {each[x].sum() * y * 100:.2f} points a year, coin-days {int((np.abs(each[x]) > 0).sum())}")
    del t0
    # ---- fills
    q = R.get("quote")
    du = np.diff(np.vstack([np.zeros(u.shape[1]), u]), axis=0)
    at = np.nonzero(np.abs(du) > 1e-12)
    eq = pd.Series(b.equity[:-1], b.days).reindex((m.times - pd.Timedelta(hours=1)).normalize()).to_numpy()
    money = np.abs(du[at]) * np.nan_to_num(m.open[at]) / eq[at[0]]
    share = money * 1e5 / np.maximum(np.nan_to_num(q[at]), 1)
    print("4. a change of a position with 100,000 dollars in the account:", int(np.median(money * 1e5)), "dollars in the middle,", int(np.quantile(money * 1e5, .99)), "at the 99th; share of the hour's volume: middle", f"{np.median(share):.5%}, 99th {np.quantile(share, .99):.3%}, money above 1% of the hour {money[share > .01].sum() / money.sum():.2%}")
    hs = m.hs[np.maximum(at[0] - 1, 0), at[1]]
    print(f"   half-spread charged, by money: mean {np.average(np.nan_to_num(hs, nan=.002), weights=money) * 1e4:.2f} bp, coins without one {np.isnan(hs).mean():.3%}, 99th {np.nanquantile(hs, .99) * 1e4:.1f} bp")
    # ---- which coins
    use = s["use"]
    sym = pd.Series([n.split("/")[1] for n in s["names"]])
    y0 = s["times"].year == 2025
    print("5. coins ever eligible 2025, 2026:", int(use[y0].any(0).sum()), int(use[~y0].any(0).sum()), "; eligible but without a perpetual, share:", f"{1 - s['step4'].sum() / use.sum():.2%}")
    print("   ever eligible, of the last 124 new names:", ", ".join(sym[468:][use[:, 468:].any(0)]))


if __name__ == "__main__":
    main(sys.argv[1])
