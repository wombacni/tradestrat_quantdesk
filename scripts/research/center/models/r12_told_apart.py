"""models-r12: which pass-through could be told from which, with few coins. Invented funding only.

Funding of a coin in a quarter = level of the quarter + own level of the coin + noise - b x reward.
Own levels of the coins scatter by 5.5 points: that is the spread of seven coins' mean funding in
Christin and others (2023, table on 18 coins, 2020 to 2023, BNB left out). Seen here: nothing.
"""

from __future__ import annotations

import numpy as np

OWN, NOISE, TIMES, QUARTERS = 5.5, 8.0, 2000, 8
NINE = np.array([4, 4, 6, 15, 10, 15, 9, 15, 15], float)  # round guesses of the level, 9 coins
MORE = np.r_[NINE, 7, 5, 4, 16, 9, 10, 7, 3, 12, 5, 6, 8, 2]  # 22 coins with the hand table


def slopes(rewards: np.ndarray, zeros: int, b: float, rng) -> tuple[float, float]:
    r = np.r_[rewards, np.zeros(zeros)]
    y = -b * r + rng.normal(0, OWN, len(r)) + rng.normal(0, NOISE / np.sqrt(QUARTERS), len(r))
    x = np.c_[np.ones(len(r)), r]
    inv = np.linalg.inv(x.T @ x)
    c = inv @ x.T @ y
    e = y - x @ c
    return -c[1], np.sqrt((inv @ (x.T * e**2) @ x @ inv)[1, 1] * len(r) / (len(r) - 2))


if __name__ == "__main__":
    rng = np.random.default_rng(12)
    print("true b | coins paying, zeros | mean error | share of cases: b=0, 0.5, 1 each refused")
    for rewards, zeros in ((NINE, 0), (NINE, 30), (MORE, 0), (MORE, 30)):
        for b in (0.0, 0.5, 1.0):
            d = np.array([slopes(rewards, zeros, b, rng) for _ in range(TIMES)])
            no = [float(np.mean(np.abs(d[:, 0] - h) > 2 * d[:, 1])) for h in (0.0, 0.5, 1.0)]
            print(
                f"{b:.1f} | {len(rewards)}, {zeros} | {d[:, 0].std():.2f} |",
                *(f"{x:.2f}" for x in no),
            )
