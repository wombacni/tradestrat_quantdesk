# ruff: noqa: E501
"""models-r02, the skeptic: the drawing of r02_v2_words.py once more with another seed, and what hangs on three coins or two days.
Days of the FIRST version only, halved; no figure of version 2.   python scripts/research_center.py run -- python .../r02_v2_words_check.py"""
import sys
from pathlib import Path

import numpy as np

H = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(H), str(H / "week_rank")]
import r02_v2_words as w  # noqa: E402
import wr_settings as st  # noqa: E402


def main():
    st.quiet()
    each, turn = w.parent()
    net = each.sum(1)
    s0 = (net.mean() * 365 - w.LOST) / (net.std(ddof=1) * 365**.5)
    starts = np.arange(0, len(net) - 27, 7)
    c, k, mc = np.vstack([np.zeros((1, each.shape[1])), np.cumsum(each, 0)]), np.r_[0, np.cumsum(turn)], each.mean(0)
    bc, bt = c[starts + 28] - c[starts], k[starts + 28] - k[starts]
    print("mean of the blocks less mean of all days, a year", round((bc.sum(1).mean() / 28 - net.mean()) * 365, 4))
    for name, left in (("nothing left", 0.), ("half", .5), ("all", 1.), ("judged", None)):
        rng, out = np.random.default_rng(3), []
        for _ in range(40):
            p = rng.integers(0, len(starts), (500, 25))
            at = (starts[p][:, :, None] + np.arange(28)).reshape(500, -1)[:, :692]
            a = np.full(500, left) if left is not None else rng.normal(.1, .5, 500) / s0
            shift, lost = mc * (1 - a)[:, None], w.LOST * a / 365
            x = net[at] - (shift.sum(1) + lost)[:, None]
            m = x.mean(1)
            u = x - m[:, None]
            v = (u * u).sum(1) + 2 * sum((1 - j / 11) * (u[:, j:] * u[:, :-j]).sum(1) for j in range(1, 11))
            two = np.sort(x, 1)[:, :-2].sum(1) > 0
            yes = (m / (np.sqrt(v) / 692) >= 1.645) & two
            coins = bc[p].sum(1) - shift * 700
            three = coins.sum(1) - lost * 700 - np.sort(coins, 1)[:, -3:].sum(1) > 0
            ten = m * 692 - bt[p].sum(1) * 5e-4 * 692 / 700 > 0
            watch = ~yes & (m > 0) & ten & three & (m / x.std(1, ddof=1) * 365**.5 >= s0 / 2)
            out.append(np.c_[yes, ~three, watch, ~two, a <= 0])
        r = np.vstack(out)
        y, q = r[:, 0], r[:, 2]
        print(f"{name}: CONFIRMED {y.mean():.3f}, of these gone without three coins {r[y, 1].mean():.2f} | WORTH WATCHING {q.mean():.3f}, of these gone without the two best days {r[q, 3].mean():.2f}"
              f" | true ratio at or below zero: before {r[:, 4].mean():.2f}, given CONFIRMED {r[y, 4].mean():.2f}, given WORTH WATCHING {r[q, 4].mean():.2f}")


if __name__ == "__main__":
    st.give_memory_back()
    main()
