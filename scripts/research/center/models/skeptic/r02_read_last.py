# ruff: noqa: E501
"""models-r02, the skeptic on the read: the same book filled a day later, costs twice, error of the ratio, the first weeks after a fit,
sizes, stakes lost, and what a prior belief becomes. python r02_read_last.py <folder of r02_read_build.py>"""
import dataclasses
import sys

from r02_read_common import Built, correlation, np, pd, sr, stats, v2, ve, vr
from scipy.stats import norm


def main(folder):
    cfg = v2.config()
    for which in ("check", "read"):
        R = Built(folder, which)
        m, o, b = R.get("market"), R.get("stakes")["orders"], R.book()
        f = b.frame().loc[R.a:R.z]
        net = f["net"]
        print("=====", which)
        late = ve.run(m, o, dataclasses.replace(vr.rules(cfg, "stakes"), wait=26)).frame().loc[R.a:R.z]
        print(f"1. filled 24 hours later: {late.net.mean() * 365:.1%}, Sharpe {sr(late.net):.2f}, t {stats.mean_t(late.net, 10, 365)['t']:.2f}; before costs {(late.net + late.cost).mean() * 365:.1%} against {(net + f.cost).mean() * 365:.1%}")
        print(f"2. fee and spread twice: {(net - f.cost).mean() * 365:.1%}, Sharpe {sr(net - f.cost):.2f}, t {stats.mean_t(net - f.cost, 10, 365)['t']:.2f}")
        g = stats.bootstrap_sharpe(net, 10000, 28, 0.95, ppy=365)
        print("3. interval of the ratio, blocks of 28 days:", {k: v for k, v in g.items() if not hasattr(v, "__len__") or len(str(v)) < 60})
        for y, x in net.groupby(net.index.year):
            print(f"   {y}: {x.mean() * 365:.1%}, t {stats.mean_t(x, 10, 365)['t']:.2f}")
        s = R.get("steps")
        c = pd.Series(correlation(s["score"]["final"], s["eb"], s["step4"]), s["times"]).dropna()
        w = c.rolling(84).mean().dropna().iloc[::42]
        print(f"4. rank correlation over any 14 days: middle {w.median():.3f}, 5 to 95% {w.quantile(.05):.2f} to {w.quantile(.95):.2f}; first 14 days of each year:", {y: round(c[f'{y}-01-01':f'{y}-01-14'].mean(), 2) for y in sorted(set(c.index.year))})
        on = R.on(b)
        x = b.by_coin()[on]
        d = s["times"].get_indexer(b.days[on])
        k = np.full(x.shape, -1)
        for r, q in enumerate(d):
            if q >= 0:
                j = np.flatnonzero(s["pick"][q] >= 0)
                k[r, s["pick"][q, j]] = s["cls"][q, j]
        print("5. large, middle, small, no longer ranked: points a year", [round(x[k == i].sum() * 365 / len(x) * 100, 1) for i in (0, 1, 2, -1)])
        e = f["exposure"]
        print(f"   exposure mean {e.mean():.2f}; largest net short of any hour {f['short'].max():.1%}, day {f['short'].idxmax().date()}; mean of the days {f['short'].mean():.1%}")
    # what the outcome does to the belief written down before (true ratio around 0.1, spread 0.5)
    t = stats.mean_t(net, 10, 365)["t"]
    se = sr(net) / t
    v = 1 / (1 / .25 + 1 / se**2)
    mean = v * (.1 / .25 + sr(net) / se**2)
    print(f"6. belief before 0.1 (0.5); read {sr(net):.2f} (error {se:.2f}); after {mean:.2f} ({v**.5:.2f}); zero or below {norm.cdf(-mean / v**.5):.0%}; return at 13.5% swing {mean * .135:.1%} (68%: {(mean - v**.5) * .135:.1%} to {(mean + v**.5) * .135:.1%}); chance of p <= 0.05 before {1 - norm.cdf((1.645 * se - .1) / (.25 + se**2)**.5):.0%}")
    for yrs in (1, 2, 3):
        for true in (0.5, 1.0, 1.63):
            print(f"   {yrs} years to come, true ratio {true}: p at most 0.05 in {1 - norm.cdf(1.645 - true * yrs**.5):.0%}", end=";")
        print()


if __name__ == "__main__":
    main(sys.argv[1])
