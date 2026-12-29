# ruff: noqa: E501
"""models-r02, the skeptic on the read, parts C and D: coins, days, months, funding, and how far the result is from chance when weeks
and coins are drawn. python r02_read_carries.py <folder of r02_read_build.py>"""
import csv
import sys

from r02_read_common import Built, blocks, np, pd, sr, st, stats, weeks

DRAWS = 10000


def top3(x):
    """Three largest column sums of draws x coins."""
    return np.sort(x, axis=1)[:, -3:].sum(1)


def main(folder):
    kept = {}
    for which in ("check", "read"):
        R = Built(folder, which)
        b = R.book()
        n = b.frame().loc[R.a:R.z]
        net, y, x = n["net"], 365 / len(n), R.by_coin()
        print("=====", which)
        s = net.sort_values()
        print(f"1. days: ten best {s.iloc[-10:].sum() * y:.1%} points, ten worst {s.iloc[:10].sum() * y:.1%}; without ten best {s.iloc[:-10].mean() * 365:.1%}, without both {s.iloc[10:-10].mean() * 365:.1%}; days above zero {(net > 0).mean():.0%}; best", [(str(d.date()), round(v * 100, 1)) for d, v in s.iloc[-5:].items()], "worst", [(str(d.date()), round(v * 100, 1)) for d, v in s.iloc[:3].items()])
        mo = net.groupby(net.index.to_period("M")).sum()
        print(f"2. months: above zero {(mo > 0).sum()} of {len(mo)}; without the best month {(net.sum() - mo.max()) * y:.1%} ({mo.idxmax()}: {mo.max():.1%}); without three best {(net.sum() - mo.nlargest(3).sum()) * y:.1%}; worst {mo.idxmin()} {mo.min():.1%}")
        h = np.array_split(net, 2)
        print("   halves:", [f"{k.mean() * 365:.1%} (Sharpe {sr(k):.2f})" for k in h], "; funding, points a year, long and short parts:", ((b.funding[R.on(b)] / b.equity[:-1][R.on(b), None, None]).sum((0, 2)) * y * 100).round(1), "; cost", round(n["cost"].sum() * y * 100, 1))
        for lag in (0, 5, 10, 20, 40):
            t = stats.mean_t(net, lag, 365)
            print(f"   t with {lag} lags {t['t']:.2f}", end="")
        w = weeks(net)
        print(f"; weekly sums, 4 lags {stats.mean_t(w, 4, 365 / 7)['t']:.2f}")
        # ---- weeks in blocks of four; coins; both
        W = pd.DataFrame(weeks(x))
        v = W.to_numpy()
        at = blocks(len(v), DRAWS, 4)
        wk = v.sum(1)[at].mean(1) * 365 / 7
        print(f"3. weeks in blocks of four: 95% {np.quantile(wk, .025):.1%} to {np.quantile(wk, .975):.1%}, at or below zero {np.mean(wk <= 0):.2%} of draws; spread {wk.std():.1%}")
        c = v.sum(0)
        c = c[np.abs(v).sum(0) > 0]
        rng = np.random.default_rng(7)
        many = rng.multinomial(len(c), np.full(len(c), 1 / len(c)), DRAWS)
        co = many @ c / len(v) * 365 / 7
        print(f"   coins drawn ({len(c)}): 95% {np.quantile(co, .025):.1%} to {np.quantile(co, .975):.1%}, at or below zero {np.mean(co <= 0):.2%}; spread {co.std():.1%}")
        v = v[:, np.abs(v).sum(0) > 0]
        both, t3 = np.empty(DRAWS), np.empty(DRAWS)
        for i in range(0, DRAWS, 500):
            sums = np.stack([v[k].sum(0) for k in at[i:i + 500]])
            both[i:i + 500] = (sums * many[i:i + 500]).sum(1) / len(v) * 365 / 7
            t3[i:i + 500] = top3(sums) / len(v) * 365 / 7
        print(f"   weeks and coins drawn: 95% {np.quantile(both, .025):.1%} to {np.quantile(both, .975):.1%}, at or below zero {np.mean(both <= 0):.2%}; spread {both.std():.1%} (counts chance inside one coin and week twice: too wide)")
        kept[which] = v
        c = np.sort(c)[::-1] * y
        cs = x.sum().sort_values(ascending=False)
        print(f"4. coins: {(c > 0).sum()} of {len(c)} above zero; middle coin {np.median(c) * 1e4:.1f} hundredths of a point; three best {c[:3].sum():.1%}, ten best {c[:10].sum():.1%}, ten worst {c[-10:].sum():.1%}; without n best:", {k: f"{c[k:].sum():.1%}" for k in (1, 3, 5, 10)}, "; without 3 best and 3 worst", f"{c[3:-3].sum():.1%}")
        for k in cs.index[:6]:
            z = x[k]
            q = z.groupby(z.index.to_period("M")).sum() * y * 100
            print(f"   {k}: {z.sum() * y * 100:.1f} points a year; days held {(z != 0).sum()}, months", {str(a): round(v_, 1) for a, v_ in q[q.abs() > .4].items()})
        ex = net - x[cs.index[:3]].sum(1)
        print(f"   without the three best coins: Sharpe {sr(ex):.2f}, t {stats.mean_t(ex, 10, 365)['t']:.2f}")
    # how unusual are three coins with 12.4 points: 98 weeks drawn from 2022 to 2024
    v = kept["check"]
    rng = np.random.default_rng(3)
    start = rng.integers(0, len(v), (DRAWS, 25))
    at = ((start[:, :, None] + np.arange(4)).reshape(DRAWS, -1)[:, :98]) % len(v)
    s = np.stack([v[k].sum(0) for k in at]) / 98 * 365 / 7
    a, tot = top3(s), s.sum(1)
    print(f"5. 98 weeks drawn from 2022 to 2024: three best coins make {np.median(a):.1%} in the middle (5 to 95%: {np.quantile(a, .05):.1%} to {np.quantile(a, .95):.1%}); 12.4 or more in {np.mean(a >= .124):.1%} of draws; without them above zero in {np.mean(tot - a > 0):.0%}, above 9.5% in {np.mean(tot - a >= .095):.0%}")
    # ---- deflated Sharpe ratio
    R = Built(folder, "read")
    net = R.book().frame().loc[R.a:R.z, "net"]
    with (st.ROOT / "docs/research/next-level/registry.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["candidate"].startswith("ml_coin_week_rank") and r["result_sharpe"] not in ("", "nan")]
    all_ = [float(r["result_sharpe"]) for r in rows]
    dev = [float(r["result_sharpe"]) for r in rows if r["purpose"] == "dev"]
    print("6. probability that the ratio is above zero, one trial:", stats.psr(net, 0.0, 365))
    for nm, z in (("all rows of the line with a ratio", all_), ("rows of the line before the read", dev)):
        print(f"   {nm}: {len(z)} trials, spread {np.std(z, ddof=1):.2f}:", stats.dsr(net, z, None, 365))
    for k in (42, 334 + 42):
        print(f"   {k} trials, spread of the line's ratios:", stats.dsr(net, all_, k, 365))


if __name__ == "__main__":
    main(sys.argv[1])
