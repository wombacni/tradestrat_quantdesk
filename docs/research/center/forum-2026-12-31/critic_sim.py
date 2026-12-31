"""What the desk's rule book does to good and to worthless rules. Made-up data, no market returns.

Part 1 draws single cases (fat tails) and sends one rule through count gate, look and later read.
Part 2 sends 100 ideas through five rule books; what is kept earns for five years to come.
Sharpe ratios are a year, after costs once. Inputs marked GUESS are the writer's.
"""

import numpy as np

RNG = np.random.default_rng(20261231)
# years for the look and for the later read
GROUNDS = {"coins": (4.0, 1.9), "minute bars": (5.0, 5.0), "daily shares": (22.0, 5.0)}
CASES = (50, 200, 1000)
COST = 0.03  # GUESS: cost of a case as a share of its swing (0.10% on 3.3%)
Z05, Z60 = 1.645, 0.253  # one-sided 5%; 60 chances in 100
SIZES = np.array([0.0, 0.35, 0.7, 1.0])  # 0: nothing before costs, so it loses its costs
RICH, POOR = [0.85, 0.08, 0.05, 0.02], [0.95, 0.03, 0.015, 0.005]  # GUESS


def gate(half_size, years):
    """The handbook's count: 60 chances in 100 at half the size the source states."""
    return half_size * np.sqrt(years) >= Z05 + Z60


def later_ok(look, read, drag):
    """A17, P2 and P3: later ratio 0.75, 0.5 at double cost, at least half of the earlier one."""
    return (read >= 0.75) & (read - drag >= 0.5) & (read >= look / 2)


def ratio(size, cases, years, sims):
    """Measured Sharpe ratio a year from single cases (Student t, 4 degrees)."""
    n = int(cases * years)
    out = []
    for _ in range(sims // 250):
        x = RNG.standard_t(4, (250, n)) / np.sqrt(2) + size / np.sqrt(cases)
        out.append(x.mean(1) / x.std(1) * np.sqrt(cases))
    return np.concatenate(out)


def part1(sims=5000):
    print("size cases ground | count gate, look, read (each alone) | all three | without gate")
    for size in (0.0, 0.7, 1.0):
        for cases in CASES:
            for name, (dev, later) in GROUNDS.items():
                drag = COST * np.sqrt(cases)
                net = size if size else -drag
                look, read = ratio(net, cases, dev, sims), ratio(net, cases, later, sims)
                # kind: half of the source's size is the truth, give or take a third
                half = (size or 0.5) * np.exp(RNG.normal(0, 0.35, sims))
                a = gate(half, dev)
                b = (look * np.sqrt(dev) > Z05) & (look - drag > 0)
                c = later_ok(look, read, drag)
                steps = " ".join(f"{100 * v.mean():4.0f}" for v in (a, b, c, a & b & c, b & c))
                print(f"{size:.2f} {cases:5d} {name:13s} {steps}")


def posterior(obs, var, prior, grid):
    """Mean size after the evidence, for a prior on a few sizes (last axis of grid)."""
    like = np.exp(-((obs[..., None] - grid) ** 2) / (2 * var[..., None])) * prior
    return (like * grid).sum(-1) / np.maximum(like.sum(-1), 1e-300)


def part2(label, mix, fade=0.0, bad_loss=None, worlds=4000, ideas=100, years=5):
    """fade: share of the good ones that die on day one ahead. bad_loss: ratio of the worthless."""
    swing, cap, shape = 0.15, 0.10, (worlds, ideas)
    kind = RNG.choice(4, shape, p=mix)
    drag = COST * np.sqrt(RNG.choice(CASES, shape))
    empty = -drag if bad_loss is None else np.full(shape, -bad_loss)
    true = np.where(kind == 0, empty, SIZES[kind])
    dev, later = np.moveaxis(np.array(list(GROUNDS.values()))[RNG.integers(0, 3, shape)], -1, 0)
    # GUESS: 3 in 10 worthless ones were found as the best of 20 on the very years of the look
    mined = (kind == 0) & (RNG.random(shape) < 0.3)
    noise = np.where(mined, RNG.normal(size=(*shape, 20)).max(-1), RNG.normal(size=shape))
    look = true + noise / np.sqrt(dev)
    read = true + RNG.normal(size=shape) / np.sqrt(later)
    half = np.where(kind == 0, 0.5, true) * np.exp(RNG.normal(0, 0.35, shape))
    a = gate(half, dev)
    b = (look * np.sqrt(dev) > Z05) & (look - drag > 0)
    c = later_ok(look, read, drag)
    # the weights always believe in the rich mix and in full costs, also where that is wrong
    grid, prior = np.stack([-drag, *[np.full(shape, s) for s in SIZES[1:]]], -1), np.array(RICH)

    quarters = years * 4
    alive = np.where((kind > 0) & (RNG.random(shape) < fade), empty, true)
    common = RNG.normal(size=(worlds, 1, quarters)) * np.sqrt(0.1)
    own = RNG.normal(size=(*shape, quarters)) * np.sqrt(0.9)
    ahead = alive[..., None] / 4 + (common + own) / 2
    none = np.zeros(shape)
    books = {  # kept once and for all, or (evidence, years of evidence) for moving weights
        "desk today": (a & b & c, None),
        "no count gate": (b & c, None),
        "no gate, read above zero": (b & (read > 0), None),
        "weights, all evidence": (None, (look * dev / 4 + read * later, dev / 4 + later)),
        "weights, days to come": (None, (none, none)),
    }
    good, bad = kind >= 2, kind == 0
    print(f"\n{label}: {good.sum(1).mean():.1f} good ones (0.7 or 1.0) among {ideas} ideas")
    print("book | kept of 100 good, of 100 worthless | at work | points a year | swing | P(loss)")
    for name, (kept, seen) in books.items():
        gain, used, stake = np.zeros((worlds, quarters)), 0.0, none
        for q in range(quarters):
            if kept is not None:
                stake = kept * cap
            else:
                span = np.maximum(seen[1] + q / 4, 1e-6)
                mean = (seen[0] + ahead[..., :q].sum(-1)) / span
                stake = np.clip(posterior(mean, 1 / span, prior, grid), 0, None) * cap
                stake = np.where(stake < 0.1 * cap, 0, stake)
            stake = stake / np.maximum(stake.sum(1, keepdims=True), 1)
            gain[:, q] = (stake * ahead[..., q]).sum(1) * swing
            used += stake.sum(1).mean() / quarters
        year = gain.mean(1) * 400
        print(
            f"{name:26s} {100 * (stake > 0)[good].mean():4.0f} {100 * (stake > 0)[bad].mean():5.1f}"
            f" {100 * used:4.0f}% {year.mean():5.2f} {gain.std(1).mean() * 200:5.2f}"
            f" {100 * (year < 0).mean():4.0f}"
        )


if __name__ == "__main__":
    part1()
    part2("rich, 15 in 100 true", RICH)
    part2("poor, 5 in 100 true", POOR)
    part2("rich, but half of the true ones die", RICH, fade=0.5)
    part2("poor, half die, worthless ones lose only 0.1", POOR, fade=0.5, bad_loss=0.1)
