# ruff: noqa: E501
"""models-r02, the skeptic on the read, fourth and fifth attack of the head: could the shorts and the best coins be held, what 10 October
2025 may have been worth if the exchange had closed winners, and what orders an account of 25,000 dollars would send.
python r02_read_hold.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, np, pd, we
from r02_read_errors import holdings

ACCOUNT = 25_000


def main(folder):
    R = Built(folder, "read")
    b, m, q = R.book(), R.get("market"), R.get("quote")
    asset, on, y = R.assets(), R.on(b), 365 / R.on(b).sum()
    w, u = holdings(R)
    day = (m.times - pd.Timedelta(hours=1)).normalize()
    judged = np.asarray((day >= R.a) & (day <= R.z))
    e = pd.Series(b.equity[:-1], b.days).reindex(day).to_numpy()
    du = np.diff(np.vstack([np.zeros(u.shape[1]), u]), axis=0)
    size = np.abs(du) * np.nan_to_num(m.open) / e[:, None] * ACCOUNT
    size[~judged] = 0
    size[np.abs(du) < 1e-12] = 0
    price, fund = b.price[on].sum(1) / b.equity[:-1][on, None], b.funding[on].sum(1) / b.equity[:-1][on, None]
    each = pd.DataFrame(b.by_coin()[on], b.days[on])
    noon = np.flatnonzero(judged)[::24] + 12
    print("1. the best coins and the largest losses; points a year")
    c_sum = each.sum().to_numpy() * y * 100
    for c in [*np.argsort(-c_sum)[:6], *np.argsort(c_sum)[:3]]:
        x = u[:, c]
        side = np.sign(x[noon])
        g = each[c].to_numpy() * y * 100
        entry, worst, last = 0.0, 0.0, 0.0
        for k in np.flatnonzero(judged):
            if x[k] != last:
                entry = float(we.entry_price(np.array([last]), np.array([x[k]]), np.array([entry]), np.array([m.open[k, c] if m.traded[k, c] else m.mark[k, c]], float))[0])
                last = x[k]
            if last < 0:
                worst = max(worst, float(m.high[k, c]) / entry if m.traded[k, c] else 0)
        s = size[:, c]
        v = np.nan_to_num(q[:, c])
        i = np.flatnonzero(s > 0)
        hours = np.flatnonzero(judged & (np.abs(x) > 0))
        print(f"   {m.names[c]:24s} net {c_sum[c]:+.2f}, price {price[:, c].sum() * y * 100:+.2f}, funding {fund[:, c].sum() * y * 100:+.2f}; days net long {np.sum(side > 0)} ({g[side > 0].sum():+.2f}), net short {np.sum(side < 0)} ({g[side < 0].sum():+.2f}); hours held without a trade {int((~m.traded[hours, c]).sum())}; orders {len(i)}, middle {np.median(s[i]):.0f} dollars, largest share of the hour's volume {np.max(s[i] / np.maximum(v[i], 1)):.4%}, thinnest hour {v[i].min():,.0f} dollars; highest price over entry while short {worst:.2f} (closing near 1.90)")
    hv, short = np.abs(w[judged]), w[judged] < 0
    print(f"   all shorts: hours without a trade of a contract held short {np.sum(short & ~m.traded[judged]) / short.sum():.4%} of short hours")
    # ---------------------------------------------------------------- 10 October 2025
    print("2. 10 October 2025")
    a = np.flatnonzero(day == pd.Timestamp("2025-10-10"))
    move = np.nanmedian(np.where(m.traded[a], m.low[a] / m.mark[a - 1], np.nan), axis=1)
    k = a[int(np.nanargmin(move))]
    before, eq = m.mark[k - 1].astype(float), e[k]
    print(f"   hour that ends {m.times[k]}: middle low over the close before {np.nanmin(move):.2f}; net money before {np.nansum(u[k - 1] * before) / eq:.3f}, long {np.nansum(np.where(u[k - 1] > 0, u[k - 1] * before, 0)) / eq:.2f}, short {np.nansum(np.where(u[k - 1] < 0, u[k - 1] * before, 0)) / eq:.2f}")
    d = b.deals
    alive = d[(d["entry"] <= k - 1) & (d["exit"] > k)]
    c, un = alive["coin"].to_numpy(int), alive["units"].to_numpy(float)
    net = np.bincount(c, un, len(m.names))
    after = np.bincount(c, un * alive["exit_price"].to_numpy(float), len(m.names))      # what the parts were really worth at their ends
    low, close = m.low[k].astype(float), m.mark[k].astype(float)
    shorts = np.flatnonzero((net < 0) & m.traded[k])
    gain = -net * (before - low)
    ten = shorts[np.argsort(-gain[shorts])[:10]]
    hour_long = np.nansum(np.where(net > 0, net * (close - before), 0)) / eq
    print(f"   in that hour, points of the account: shorts {np.nansum(net[shorts] * (close - before)[shorts]) / eq * 100:+.2f}, longs {hour_long * 100:+.2f}; the day {b.frame().loc['2025-10-10', 'net']:+.2%}, the next {b.frame().loc['2025-10-11', 'net']:+.2%}")
    for nm, g in (("the ten shorts that gained most", ten), ("every net short", shorts)):
        really = after[g] - net[g] * before[g]
        at_low = net[g] * (low[g] - before[g])
        at_close = net[g] * (close[g] - before[g])
        print(f"   {nm} ({len(g)}): from the close before to the planned ends {really.sum() / eq * 100:+.2f} points; closed at the low {at_low.sum() / eq * 100:+.2f} (difference {(at_low - really).sum() / eq * 100:+.2f}); closed at the hour's close {(at_close - really).sum() / eq * 100:+.2f}; closed at the price before the fall, longs kept {-really.sum() / eq * 100:+.2f}")
        print(f"      in points a year over the read: {(at_low - really).sum() / eq * y * 100:+.2f}, {(at_close - really).sum() / eq * y * 100:+.2f}, {-really.sum() / eq * y * 100:+.2f}")
    print("      names of the ten:", ", ".join(asset[ten]))
    # ---------------------------------------------------------------- orders of an account
    print(f"3. an account of {ACCOUNT:,} dollars, never grown")
    at = np.nonzero(size)
    s = size[at]
    date = np.asarray(m.times[at[0]])
    least = np.where(asset[at[1]] == "BTC", np.where(date >= np.datetime64("2026-04-14"), 50, 100), np.where(asset[at[1]] == "ETH", 20, 5)).astype(float)
    n = judged.sum() / 24
    yr = pd.DatetimeIndex(date).year.to_numpy()
    for nm, z in (("both years", np.full(len(s), True)), ("2025", yr == 2025), ("2026", yr == 2026)):
        dd = len(np.unique(day[judged & ((day.year == int(nm)) if nm[0] == "2" else True)]))
        t = s[z]
        print(f"   {nm}: orders {len(t)}, a day {len(t) / dd:.0f}; dollars 5, 25, 50, 75, 95%: {np.quantile(t, (.05, .25, .5, .75, .95)).round(1).tolist()}; below the smallest order {np.mean(t < least[z]):.1%} of orders, {t[t < least[z]].sum() / t.sum():.2%} of the money traded; below 10 dollars {np.mean(t < 10):.0%}, {t[t < 10].sum() / t.sum():.1%}")
    print(f"   traded a year {s.sum() / n * 365:,.0f} dollars, fees and spread {b.frame().loc[R.a:R.z, 'cost'].mean() * 365 * ACCOUNT:,.0f}")
    lowest = {i: float(np.mean(s * i / ACCOUNT < least)) for i in (5_000, 10_000, 25_000, 50_000, 100_000)}
    money = {i: float((s * (s * i / ACCOUNT < least)).sum() / s.sum()) for i in lowest}
    print("   share of orders below the smallest, by account:", {k: f"{v:.0%} ({money[k]:.1%} of the money)" for k, v in lowest.items()})
    # positions wait until the change is large enough: how far from the plan, no return
    gap, sent, held = 0.0, 0, 0.0
    for c in np.flatnonzero(size.any(0)):
        have, floor = 0.0, 100.0 if asset[c] == "BTC" else 20.0 if asset[c] == "ETH" else 5.0
        scale = np.nan_to_num(m.mark[:, c]) / e * ACCOUNT
        ks = np.flatnonzero(size[:, c] > 0)
        for i, k in enumerate(ks):
            if abs(u[k, c] - have) * scale[k] >= floor:
                have, sent = u[k, c], sent + 1
            to = ks[i + 1] if i + 1 < len(ks) else np.flatnonzero(judged)[-1]
            gap += (np.abs(u[k:to, c] - have) * scale[k:to]).sum()
            held += (np.abs(u[k:to, c]) * scale[k:to]).sum()
    print(f"   if a change waits until it reaches the smallest order: positions lie {gap / held:.2%} of the money away from the plan on average, {sent} orders instead of {len(s)}")
    pos = np.abs(w[judged]) * ACCOUNT
    p = pos[pos > 0]
    print(f"   positions: held at once {(pos > 0).sum(1).mean():.0f}, dollars 5, 50, 95%: {np.quantile(p, (.05, .5, .95)).round(0).tolist()}; below 5 dollars {np.mean(p < 5):.1%} of position hours, {p[p < 5].sum() / p.sum():.2%} of the money")
    del hv


if __name__ == "__main__":
    main(sys.argv[1])
