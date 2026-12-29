# ruff: noqa: E501
"""models-r02: chance of each of the four words of the read of ml_coin_week_rank_v2. No figure of version 2 is computed: the days and coins are those of the
FIRST version's main form (seen, rebuilt with its frozen code), halved, less the lost stakes the skeptic expects; weeks are drawn in blocks of four, 99 of them."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "week_rank"))
import wr_engine as we  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_run as wr  # noqa: E402
import wr_settings as st  # noqa: E402

DRAWS, BLOCKS, LOST = 20000, 25, .026                      # 25 blocks of 28 days = 700 days, 692 are judged; lost stakes a year


def parent():
    cfg = st.config()
    um = wi.filled(cfg)
    s = wi.steps(cfg, um)
    m = wi.market(um, pd.Timestamp("2021-12-31 01:00"))
    b = we.run(m, wi.orders(s, *wi.fifths(s.score(s.mix("yearly")), s.step4, cfg), m, cfg["hours"]), wr.rules(cfg))
    on = (b.days >= "2022-01-10") & (b.days <= "2024-12-29")                                    # whole weeks
    return b.by_coin()[on] / 2, b.frame()["turn"][on].to_numpy() / 2


def main():
    st.quiet()
    each, turn = parent()
    days, net = len(each), each.sum(1)
    full = net.mean() * 365 - LOST
    sharpe0 = full / (net.std(ddof=1) * 365**.5)
    print(f"first version halved, less lost stakes: {full:.1%} a year, volatility {net.std(ddof=1) * 365**.5:.1%}, Sharpe {sharpe0:.2f}, {days} days")
    starts = np.arange(0, days - 27, 7)
    c = np.vstack([np.zeros((1, each.shape[1])), np.cumsum(each, 0)])
    block_coin = c[starts + 28] - c[starts]                                                      # blocks x coins
    k = np.r_[0, np.cumsum(turn)]
    block_turn = k[starts + 28] - k[starts]
    mean_coin = each.mean(0)
    extra10 = 5e-4
    table = []
    for name, left in (("nothing left", 0.), ("half left", .5), ("73% left", .73), ("all left", 1.), ("judged: true ratio 0.1, spread 0.5", None)):
        rng = np.random.default_rng(20261229)
        got = {x: 0 for x in ("CONFIRMED", "WORTH WATCHING", "NOT SHOWN", "AGAINST")}
        p_only = 0
        for _ in range(DRAWS // 500):
            pick = rng.integers(0, len(starts), (500, BLOCKS))
            at = (starts[pick][:, :, None] + np.arange(28)).reshape(500, -1)[:, :692]
            # the mean of every coin is scaled, its swings stay; lost stakes are part of the target
            a = np.full(500, left) if left is not None else rng.normal(.1, .5, 500) / sharpe0
            shift, lost = mean_coin * (1 - a)[:, None], LOST * a / 365                             # a day; draws x coins
            x = net[at] - (shift.sum(1) + lost)[:, None]
            mean, u = x.mean(1), x - x.mean(1, keepdims=True)
            var = (u * u).sum(1) + 2 * sum((1 - j / 11) * (u[:, j:] * u[:, :-j]).sum(1) for j in range(1, 11))
            t = mean / (np.sqrt(var) / 692)
            two = np.sort(x, 1)[:, :-2].sum(1) > 0                                              # without the two BEST days: harder than two named ones
            coins = block_coin[pick].sum(1) - shift * 700
            three = coins.sum(1) - lost * 700 - np.sort(coins, 1)[:, -3:].sum(1) > 0
            ten = mean * 692 - block_turn[pick].sum(1) * extra10 * 692 / 700 > 0
            ratio = mean / x.std(1, ddof=1) * 365**.5 >= sharpe0 / 2
            yes = (t >= 1.645) & two
            against = mean <= 0
            watch = ~yes & ~against & ten & ratio & three
            for word, v in (("CONFIRMED", yes), ("WORTH WATCHING", watch), ("AGAINST", against), ("NOT SHOWN", ~yes & ~watch & ~against)):
                got[word] += int(v.sum())
            p_only += int((t >= 1.645).sum())
        table.append({"truth": name, **{w: 100 * n / DRAWS for w, n in got.items()}, "p alone": 100 * p_only / DRAWS})
    print(pd.DataFrame(table).round(1).to_string(index=False))


if __name__ == "__main__":
    st.give_memory_back()
    main()
