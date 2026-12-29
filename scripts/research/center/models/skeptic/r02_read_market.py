# ruff: noqa: E501
"""models-r02, the skeptic on the read, part B: exposure to the mean coin and to Bitcoin, what is left after it, the selection of
each side against the coins' own mean. python r02_read_market.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, blocks, np, pd, rd, sr, stats, weeks
from r02_read_errors import holdings


def fit(y, x):
    a = np.column_stack([np.ones(len(x)), x])
    return np.linalg.lstsq(a, y, rcond=None)[0]


def main(folder):
    for which in ("check", "read"):
        R = Built(folder, which)
        b, m, s, mean = R.book(), R.get("market"), R.get("steps"), R.get("mean_coin")
        f = b.frame().loc[R.a:R.z]
        i = m.times.get_indexer(f.index)
        c = m.names.index("BTCUSDT/BTC/0")
        paid = np.cumsum(np.nan_to_num(m.mark[:, c]).astype(float) * m.funding[:, c])
        p = m.mark[:, c].astype(float)
        btc = pd.Series((p[i + 24] - p[i] - paid[i + 24] + paid[i]) / p[i], f.index)
        t = pd.DataFrame({"net": f["net"], "gross": f["net"] + f["cost"], "coin": mean.reindex(f.index), "btc": btc}).fillna(0)
        w = weeks(t)
        print("=====", which, f"mean coin {t.coin.mean() * 365:.1%} a year, Bitcoin perpetual {t.btc.mean() * 365:.1%}")
        for nm, x, lag, py in (("daily", t, 10, 365), ("weekly", w, 4, 365 / 7)):
            g = stats.newey_west_alpha(x["net"], x[["coin"]], lag, py)
            h = stats.newey_west_alpha(x["net"], x[["coin", "btc"]], lag, py)
            up, dn = x[x.coin > 0], x[x.coin <= 0]
            print(f"1. {nm}: slope on the mean coin {g['betas']['coin']:.3f} (t {g['t_betas']['coin']:.1f}), left {g['alpha_ann']:.1%} (t {g['t_alpha']:.2f}); with Bitcoin {h['betas']['coin']:.2f} and {h['betas']['btc']:.2f}, left {h['alpha_ann']:.1%} (t {h['t_alpha']:.2f}); slope in ups {fit(up.net, up.coin)[1]:.3f}, in downs {fit(dn.net, dn.coin)[1]:.3f}")
        q = t.groupby(t.index.to_period("Q"))
        money, _ = holdings(R)
        hour = (m.times - pd.Timedelta(hours=1)).normalize()
        on = (hour >= R.a) & (hour <= R.z)
        # beta of each perpetual at the last decision of 00:00, from the frozen table
        beta = np.full((len(f), money.shape[1]), np.nan)
        d = s["times"].get_indexer(f.index)
        for r, k in enumerate(d):
            if k >= 0:
                j = np.flatnonzero(s["pick"][k] >= 0)
                beta[r, s["pick"][k, j]] = s["beta"][k, j]
        beta = pd.DataFrame(beta).ffill().fillna(1.0).to_numpy()
        day = pd.DataFrame(money[on]).groupby(np.repeat(np.arange(len(f)), 24)).mean().to_numpy()
        net, nb = pd.Series(day.sum(1), f.index), pd.Series((day * beta).sum(1), f.index)
        gross = pd.Series(np.abs(day).sum(1), f.index)
        eff = pd.Series(1 / np.maximum(((day / np.abs(day).sum(1, keepdims=True))**2).sum(1), 1e-9), f.index)
        big = pd.Series(np.abs(day).max(1), f.index)
        print("2. by quarter: net %, mean coin %, slope of the day, net money, net beta, gross money, effective number of coins, largest position")
        for k, x in q:
            print(f"   {k}: {x.net.sum() * 100:6.1f} {x.coin.sum() * 100:7.1f} {fit(x.net, x.coin)[1]:6.2f} {net[x.index].mean():6.2f} {nb[x.index].mean():6.2f} {gross[x.index].mean():5.2f} {eff[x.index].mean():5.0f} {big[x.index].max():6.1%}")
        print(f"   net money: mean {net.mean():.3f}, lowest {net.min():.2f}, highest {net.max():.2f}; net beta mean {nb.mean():.3f}, {nb.min():.2f} to {nb.max():.2f}")
        prod = (nb.shift(0) * t.coin)
        print(f"   return that net beta x mean coin explains: {prod.mean() * 365:.1%} a year; left {(t.net - prod).mean() * 365:.1%}, Sharpe {sr(t.net - prod):.2f}, t {stats.mean_t(t.net - prod, 10, 365)['t']:.2f}")
        fifth = pd.qcut(w.coin, 5, labels=False)
        print("3. weeks by the mean coin, worst to best fifth: mean coin", (w.coin.groupby(fifth).mean() * 100).round(1).tolist(), "% a week; the book", (w.net.groupby(fifth).mean() * 365 / 7 * 100).round(0).tolist(), "% a year")
        # the selection of each side, week by week: best and worst fifth against the mean of the ranked coins
        st4, eb, raw = s["step4"], s["eb"], s["f"]
        top, low = rd.outer(np.where(st4, s["score"]["final"], np.nan), st4)
        j = (s["times"] >= R.a - pd.Timedelta(days=7)) & np.isfinite(raw).any(1)
        with np.errstate(all="ignore"):
            def avg(x, u):
                return np.nanmean(np.where(u, x, np.nan), axis=1)
            sel = pd.DataFrame({"best": avg(raw, top) - avg(raw, st4), "worst": avg(raw, st4) - avg(raw, low), "best less beta": avg(eb, top), "worst less beta": -avg(eb, low), "all": avg(raw, st4)}, s["times"])[j]
            mid = pd.DataFrame({"best": np.nanmedian(np.where(top, raw, np.nan), 1) - np.nanmedian(np.where(st4, raw, np.nan), 1), "worst": np.nanmedian(np.where(st4, raw, np.nan), 1) - np.nanmedian(np.where(low, raw, np.nan), 1)}, s["times"])[j]
        ww = pd.concat([sel, mid.add_prefix("middle coin, ")], axis=1)
        ww = ww.groupby(ww.index.to_period("W")).mean()
        ww = ww[ww["best"].notna()]
        at = blocks(len(ww), 10000, 4)
        for k in ww:
            lo, hi = np.quantile(ww[k].to_numpy()[at].mean(1), (.025, .975)) * 1e4
            print(f"4. {k}: {ww[k].mean() * 1e4:.0f} bp a week ({lo:.0f} to {hi:.0f}); by year", (ww[k].groupby(ww.index.year).mean() * 1e4).round(0).to_dict())


if __name__ == "__main__":
    main(sys.argv[1])
