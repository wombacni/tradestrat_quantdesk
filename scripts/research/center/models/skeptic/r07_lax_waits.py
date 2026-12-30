# ruff: noqa: E501
"""Skeptic of models-r07, second program: waits "until the day ranking agrees", held inside the page's own limits. Coins without a
rank trade at once. ARITHMETIC ONLY, as in r07_ceiling_second_way.py: no price after a decision, no return of a book.

    python r07_lax_waits.py <folder with tables.npz>
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import r07_ceiling as rc  # noqa: E402
from r07_links import YEARS, table  # noqa: E402

K, C = "trees, 24 h, yearly", 6.6


def main() -> None:
    t = table(sys.argv[1])
    keep = np.asarray(t["times"] >= "2022-01-08")
    year = t["times"].year.to_numpy()
    f, w = t[K], t["week"]
    scale = np.nan_to_num(t["price"]) / t["equity"][:, None]
    step = np.select([f < -.6, f < -.2, f < .2, f < .6, f >= .6], [-24.2, 0, 3, 6.1, 15.1], np.nan) / 39.3 * 1.6
    r = {}
    for first4 in (.231, 1 / 6):
        old, rc.FIRST4 = rc.FIRST4, first4
        for share in (1, .5):
            ab = rc.slopes(t, K, 1 / 42, share)
            a, b = (np.array([ab[y][i] for y in YEARS])[year - 2022][:, None] for i in (0, 1))
            r[first4, share] = np.nan_to_num(a * f + b * w)
            if share == 1:
                r[first4, "fifths"] = np.nan_to_num(a * step + b * w)
                print("first four hours", round(first4, 3), "slopes 2024 (bp)", np.round(np.array(ab[2024]) * 1e4, 2), "; the week book itself by this arithmetic, points a year before costs:",
                      {y: round((np.nan_to_num(t["units"] * scale) * r[first4, 1]).sum(1)[keep & (year == y)].mean() * 219000, 1) for y in YEARS})
        rc.FIRST4 = old

    def lax(d, line):
        """Waits while the rank toward the trade is below ``line``; without a rank no wait."""
        return lambda i, s: np.where(np.isfinite(d[i]), s * d[i] < line, False)

    lot = rc.lot(t, K, np.random.default_rng(11))
    print("\n2024, points a year. line = the trade waits while the day rank toward it is below this")
    print("wait  line | gain .231  1/6  fifths | half .231  1/6 | saved at 6.6 | three years .231 | by lot: gain, saved | traded, away")
    for n, name in ((6, "1 d"), (12, "2 d"), (18, "3 d"), (42, "7 d"), (10 ** 6, "none")):
        for line in (-.4, 0, .2, .4, .6):
            h, z = rc.timed(t, lax(f, line), n), rc.timed(t, lax(lot, line), n)
            g = {k: rc.implied(t, h, x, keep) for k, x in r.items()}
            m, z1 = g[.231, 1], rc.implied(t, z, r[.231, 1], keep)
            print(f"{name:5s} {line:+.1f} | {m[2024]:5.2f} {g[1 / 6, 1][2024]:5.2f} {g[.231, 'fifths'][2024]:5.2f} | {g[.231, .5][2024]:5.2f} {g[1 / 6, .5][2024]:5.2f} | {m['cost saved']:5.2f} | "
                  f"{m['all']:5.2f} | {z1[2024]:5.2f} {z1['cost saved']:5.2f} | {m['traded a day']:.3f} {m['away']:.3f}")

    print("\nonly less money than the week book, never a coin it does not hold: closed while the day ranking pays for it")
    u = t["units"]
    for M in (3, 4.3, 7):
        h, out = np.zeros(u.shape[1]), np.empty_like(u)
        for i in range(len(u)):
            s = np.sign(u[i])
            v = r[.231, 1][i] * 1e4 * M * s
            part = np.where(np.abs(u[i]) > 0, np.clip(np.where(s * h > 0, np.abs(h) / np.maximum(np.abs(u[i]), 1e-300), 0), 0, 1), 0)
            part = np.where(v > C, 1, np.where(v < -C, 0, part))
            h = part * u[i]
            out[i] = h
        x, y = rc.implied(t, out, r[.231, 1], keep), rc.implied(t, out, r[.231, .5], keep)
        print(f"edge counts {M} steps: 2024 {x[2024]:.2f}, half {y[2024]:.2f}, cost saved {x['cost saved']:.2f}, traded {x['traded a day']:.3f}, away {x['away']:.3f}")


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
