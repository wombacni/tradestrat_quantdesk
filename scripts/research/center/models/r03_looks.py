# ruff: noqa: E501
"""models-r03: the price of every rule in the plan of looks for ml_coin_week_rank on days from 2027 on. Drawn from the days and coins of the fully paid form
in 2022 to 2024 and 2025 to 2026 (both seen, rebuilt with the frozen functions), mean set to a true Sharpe ratio, weeks in blocks of four.
Prints the joint bounds of two looks, the chance of each word, and how many decisions of 2026 had fewer than 20 coins. No figure of a new form."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import multivariate_normal, norm

sys.path.insert(0, str(Path(__file__).resolve().parent / "week_rank_v2"))
import v2_books as vb  # noqa: E402
import v2_engine as ve  # noqa: E402
import v2_read as rd  # noqa: E402
import v2_run as vr  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402

DRAWS, CHECK = 20000, 1.2611833842703064


def bounds(alpha=.05):
    """t at look 1 and 2 (half and all of the days) that a book worth nothing passes at either in ``alpha`` of cases; the first is stricter by the root of 2."""
    def wrong(c):
        both = multivariate_normal([0, 0], [[1, .5**.5], [.5**.5, 1]]).cdf([c * 2**.5, c])
        return 1 - both - alpha
    c = brentq(wrong, 1.5, 2.5)
    return c * 2**.5, c


def contributions():
    cfg, out = v2.config(), []
    um = wi.filled(cfg["first"])
    s = wi.steps(cfg["first"], um)
    m = wi.market(um, pd.Timestamp("2021-12-31 01:00"))
    o = wi.orders(s, *wi.fifths(s.score(s.mix("yearly")), s.step4, cfg["first"]), m, cfg["first"]["hours"])
    out.append((ve.run(m, o, vr.rules(cfg, "stakes")), wi.coins("um")["asset"].to_numpy(), "2022-01-10", "2024-12-29"))
    del um, s, m, o
    p = rd.place()
    j = vt.load(p.folder / "tables", p.split - vb.RUN_UP)
    um = j.filled()
    s = vb.steps(j, um, p.forecasts)
    n = pd.Series(s.step4.sum(1), s.times)
    print("decisions with fewer than 20 coins that have a perpetual, by quarter:", {str(q): f"{x:.1%}" for q, x in (n < 20).groupby(n.index.to_period("Q")).mean().items()})
    print("fewest coins by quarter:", {str(q): int(x) for q, x in n.groupby(n.index.to_period("Q")).min().items()})
    m = vb.market(j, um, p.split - vt.DAY + vt.HOUR)
    b = ve.run(m, vb.orders(s, s.score(s.mix("yearly")), m, cfg), vr.rules(cfg, "stakes"))
    out.append((b, j.coins["um"]["asset"].to_numpy(), "2025-01-13", "2026-11-29"))
    days, turn = [], []
    for b, assets, a, z in out:
        on = (b.days >= a) & (b.days <= z)
        days.append(pd.DataFrame(b.by_coin()[on]).T.groupby(assets).sum().T)
        turn.append(b.frame()["turn"][on].to_numpy())
        x = days[-1].sum(1)
        print(a, z, f"{len(x)} days, Sharpe ratio {x.mean() / x.std() * 365**.5:.2f}, volatility {x.std() * 365**.5:.1%}")
    split = len(days[0])
    return pd.concat(days, ignore_index=True).fillna(0).to_numpy(), np.concatenate(turn), split


def words(x, coins, turn, c, half, best_days=False, best_coins=True):
    """The word of a period: days x, sums by coin, turnover; bound c on t."""
    n = x.shape[1]
    mean, u = x.mean(1), x - x.mean(1, keepdims=True)
    var = (u * u).sum(1) + 2 * sum((1 - j / 11) * (u[:, j:] * u[:, :-j]).sum(1) for j in range(1, 11))
    t = mean / (np.sqrt(var) / n)
    two = np.sort(x, 1)[:, :-2].sum(1) > 0
    three = x.sum(1) - np.sort(coins, 1)[:, -3:].sum(1) > 0
    ten = x.sum(1) - turn * 5e-4 > 0
    ratio = mean / x.std(1, ddof=1) * 365**.5 >= half
    yes, against = (t >= c) & (two | (not best_days)), mean <= 0
    watch = ~yes & ~against & ten & ratio & (three | (not best_coins))
    return yes, watch, against


def main():
    c1, c2 = bounds()
    print(f"bounds on t: first look {c1:.3f} (one-sided p {norm.sf(c1):.4f}), last look {c2:.3f} ({norm.sf(c2):.4f})")
    each, turn, split = contributions()
    net, sd = each.sum(1), each.sum(1).std(ddof=1)
    ok = np.r_[np.arange(0, split - 27, 7), np.arange(split, len(net) - 27, 7)]
    cum, k = np.vstack([np.zeros((1, each.shape[1])), np.cumsum(each, 0)]), np.r_[0, np.cumsum(turn)]
    coin, traded, mean_coin = cum[ok + 28] - cum[ok], k[ok + 28] - k[ok], each.mean(0)
    rows = []
    for true in (0., .5, 1., 1.6):
        rng, got = np.random.default_rng(20261229), {}
        shift = mean_coin * (1 - true * sd / 365**.5 / net.mean())                               # the mean of every coin is scaled, its swings stay
        for _ in range(DRAWS // 250):
            pick = rng.integers(0, len(ok), (250, 26))                                          # 26 blocks of 28 days: two years
            x = net[(ok[pick][:, :, None] + np.arange(28)).reshape(250, -1)] - shift.sum()
            one = words(x[:, :364], coin[pick[:, :13]].sum(1) - shift * 364, traded[pick[:, :13]].sum(1), c1, CHECK / 2)
            two = words(x, coin[pick].sum(1) - shift * 728, traded[pick].sum(1), c2, CHECK / 2)
            on = ~one[0] & ~one[2]                                                              # AGAINST at the first look ends the plan
            for name, v in (("1 CONFIRMED", one[0]), ("1 WORTH WATCHING", one[1]), ("1 AGAINST", one[2]), ("1 NOT SHOWN", ~(one[0] | one[1] | one[2])),
                            ("end CONFIRMED", one[0] | (on & two[0])), ("end WORTH WATCHING", on & two[1]), ("end AGAINST", one[2] | (on & two[2])),
                            ("end NOT SHOWN", on & ~(two[0] | two[1] | two[2])), ("what the clause of the two best days would cost CONFIRMED at look 1, end", words(x[:, :364], coin[pick[:, :13]].sum(1) - shift * 364, traded[pick[:, :13]].sum(1), c1, CHECK / 2, True)[0] ^ one[0]),
                            ("  the same, last look", words(x, coin[pick].sum(1) - shift * 728, traded[pick].sum(1), c2, CHECK / 2, True)[0] ^ two[0]),
                            ("what the clause of the three best coins costs WORTH WATCHING at the end", words(x, coin[pick].sum(1) - shift * 728, traded[pick].sum(1), c2, CHECK / 2, best_coins=False)[1] ^ two[1]),
                            ("ended at look 1 if AGAINST ended it, good at the end", one[2] & two[0])):
                got[name] = got.get(name, 0) + int(v.sum())
        rows.append({"true": true, **{n: round(100 * v / DRAWS, 1) for n, v in got.items()}})
    print(pd.DataFrame(rows).set_index("true").T.to_string())


if __name__ == "__main__":
    st.give_memory_back()
    st.quiet()
    os.environ.setdefault("QUANTDESK_STORE", "")
    main()
