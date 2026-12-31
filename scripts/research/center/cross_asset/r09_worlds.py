# ruff: noqa: E501, B905
"""Round 9 of cross_asset: the map's measures on made-up worlds. No price, no return is read.

A world is the merit of the 23 rules on nine grounds (17 places) in 31 years. Noise is one, as in a yearly Sharpe ratio;
rules of a family share 60% of it, countries of one ground 40%, all grounds 10%. The true merit of a rule has a spread of
``size`` between rules, 60% of it common to its family; it is a level, or it moves and halves in two years.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402
import r09_map as R  # noqa: E402
import r09_measure as M  # noqa: E402

CFG = B.config()
FAMILY = np.array([v[0] for v in CFG["rules"].values()])
CODE = np.unique(FAMILY, return_inverse=True)[1]
YEARS = CFG["years"][1] - CFG["years"][0] + 1
PLACES = [len(g.get("places", [0])) for g in CFG["grounds"].values() if not g.get("beside")]
E = CFG["error"]


def blend(shape: tuple, g) -> np.ndarray:
    """Normal numbers over rules, 60% common to a family."""
    return np.sqrt(0.6) * g.normal(size=(*shape, CODE.max() + 1))[..., CODE] + np.sqrt(0.4) * g.normal(size=(*shape, len(CODE)))


def truth(kind: str, size: float, years: int, g) -> np.ndarray:
    if size == 0 or kind == "none":
        return np.zeros((years, len(CODE)))
    if kind == "level":
        return size * np.tile(blend((1,), g), (years, 1))
    phi = 0.5 ** (1 / 2.0)
    x = blend((years,), g)
    for y in range(1, years):
        x[y] = phi * x[y - 1] + np.sqrt(1 - phi ** 2) * x[y]
    return size * x


def ground(kind: str, size: float, places: int, g, world: np.ndarray | None = None, years: int = YEARS) -> list[np.ndarray]:
    t = truth(kind, size, years, g)
    w = blend((years,), g) if world is None else world
    own = blend((years,), g)
    return [t + np.sqrt(0.1) * w + np.sqrt(0.4) * own + np.sqrt(0.5) * blend((years,), g) for _ in range(places)]


def single(kind: str, size: float, places: int, n: int, seed: int, years: int = YEARS) -> str:
    g = np.random.default_rng(seed)
    near, far = CFG["near"], CFG["far"]
    picks = M.drawn_years(years, E["block"], 300, g)
    r = []
    for _ in range(n):
        t = ground(kind, size, places, g, years=years)
        k = R.link_table(t, FAMILY)
        u = M.by_start(k, near)
        n2 = M.mean_link(M.by_start(k, [1, 2]))
        mixed = M.shuffled(k, [1, 2], 200, g)
        r.append((M.mean_link(u), R.error(u, picks), M.spread_error(M.drawn_links(R.parts(t, FAMILY, near), picks, M.drawn_mixes(6, 300, g))), M.chance_flipped(k, near, 200, g), n2 - M.mean_link(M.by_start(k, far)),
                  (1 + (mixed >= n2).sum()) / 201))
    a = np.array(r)
    return (f"{kind:7s} size {size:.2f} places {places} years {years}: link {a[:, 0].mean():+.2f} (scatter {a[:, 0].std():.2f}, error by years {a[:, 1].mean():.2f}, by years and families {a[:, 2].mean():.2f}); "
            f"'something lasts' at 1 in 100: {100 * (a[:, 3] <= 0.01).mean():.0f}, at 5: {100 * (a[:, 3] <= 0.05).mean():.0f}; "
            f"near less far {a[:, 4].mean():+.2f} (scatter {a[:, 4].std():.2f}); 'it fades' at 5 in 100: {100 * (a[:, 5] <= 0.05).mean():.0f}")


def whole(name: str, sizes: list[float], kind: str, n: int, seed: int) -> str:
    g = np.random.default_rng(seed)
    picks = M.drawn_years(YEARS, E["block"], 400, g)
    p, h = [], []
    for _ in range(n):
        w = blend((YEARS,), g)
        us, halves = {}, {}
        for i, (s, c) in enumerate(zip(sizes, PLACES)):
            t = ground(kind, s, c, g, w)
            us[str(i)] = R.parts(t, FAMILY, CFG["near"])
            halves[str(i)] = R.half_links(t, FAMILY, CFG)
        m = R.the_map(us, halves, picks, g)
        p.append(m["chance_of_spread"])
        h.append(m["halves_rank_link"])
    p, h = np.array(p), np.array(h)
    lines = "; ".join(f"at {int(100 * c)} in 100: {100 * (p <= c).mean():.0f}, with halves of 0.5: {100 * ((p <= c) & (h >= 0.5)).mean():.0f}" for c in (0.05, 0.1, 0.2, 0.3))
    return f"{name}: grounds differ {lines}; halves' rank link {h.mean():+.2f}, at least 0.5: {100 * (h >= 0.5).mean():.0f}"


def following(kind: str, size: float, places: int, drag: float, n: int, seed: int) -> str:
    """The third with the best five years, in the year after: how often it is called collectable. ``drag``: what cost takes from all."""
    g = np.random.default_rng(seed)
    picks = M.drawn_years(YEARS, E["block"], 300, g)
    r = []
    for _ in range(n):
        f = [M.follow(t - drag, t - drag, FAMILY, CFG["follow"]["years"], CFG["follow"]["least"]) for t in ground(kind, size, places, g)]
        best, all_ = (np.nanmean([x[k] for x in f], axis=0)[:, None] for k in ("best", "all"))
        lead = best - all_
        r.append((M.mean_link(best), R.error(best, picks), M.mean_link(lead), R.error(lead, picks)))
    a = np.array(r)
    own, gain = a[:, 0] > 2 * a[:, 1], a[:, 2] > 2 * a[:, 3]
    return (f"{kind:7s} size {size:.2f} places {places} cost {drag:.2f}: next year {a[:, 0].mean():+.2f} (scatter {a[:, 0].std():.2f}, error stated {a[:, 1].mean():.2f}), "
            f"lead over all rules {a[:, 2].mean():+.2f} ({a[:, 2].std():.2f}, {a[:, 3].mean():.2f}); called collectable {100 * (own & gain).mean():.0f} in 100")


def maps() -> None:
    print("THE MAP, nine grounds")
    for kind in ("level", "moving"):
        print(whole(f"{kind}, all 0.4", [0.4] * 9, kind, 300, 5), flush=True)
        print(whole(f"{kind}, five 0.6 and four 0.0", [0.6, 0, 0.6, 0, 0.6, 0, 0.6, 0, 0.6], kind, 300, 6), flush=True)
        print(whole(f"{kind}, five 0.6 and four 0.25", [0.6, 0.25, 0.6, 0.25, 0.6, 0.25, 0.6, 0.25, 0.6], kind, 300, 7), flush=True)
        print(whole(f"{kind}, two 0.9, seven 0.25", [0.25] * 5 + [0.9, 0.25, 0.9, 0.25], kind, 300, 8), flush=True)
    print(whole("nothing lasts anywhere", [0.0] * 9, "none", 300, 9), flush=True)


def main() -> None:
    print("FOLLOWING THE PAST")
    for places in (1, 4):
        for kind, size, drag in (("none", 0, 0), ("none", 0, 0.2), ("level", 0.4, 0), ("level", 0.4, 0.2), ("level", 0.6, 0.2), ("moving", 0.4, 0), ("moving", 0.6, 0.2)):
            print(following(kind, size, places, drag, 200, 4), flush=True)
    maps()
    print("ONE GROUND")
    for places in (1, 4):
        print(single("none", 0, places, 400, 1), flush=True)
        for kind in ("level", "moving"):
            for size in (0.25, 0.4, 0.6, 0.9):
                print(single(kind, size, places, 200, 2), flush=True)
    for kind in ("none", "level", "moving"):
        print(single(kind, 0.4 if kind != "none" else 0, 1, 100, 3, 91), flush=True)


if __name__ == "__main__":
    main()
