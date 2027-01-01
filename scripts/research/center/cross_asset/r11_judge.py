"""cross_asset-r11: does what was known before the later years tell held rules from fallen ones?

One row a rule. Scores are means of ranks with signs fixed on the round page; the outcome is the t
of the lead over the rule's own yardstick in the later years. No market data, no return: only the
table of printed figures.

    python r11_judge.py invented            # size and sight of the method on made-up records
    python r11_judge.py judge <table.csv>   # the one judgement, after the traits are sealed
"""
import sys

import numpy as np
import pandas as pd

# sign: +1 = more of it is expected to go with a lead that lasts
SCORES = {
    "card": {
        "cost_share": -1, "bets_a_year": 1, "years_published": -1, "forced_payer": 1, "wall": 1,
    },
    "work": {"foundation": 1, "links": 1, "forms_tried": -1, "long_search": -1},
    "first": {"t_first": 1},
}


def ranks(x):
    return pd.Series(x).rank(pct=True).to_numpy()


def score(table, signs):
    """Mean of the signed ranks; a missing reading counts as the middle."""
    parts = [(table[c].rank(pct=True).fillna(0.5) - 0.5) * s for c, s in signs.items()]
    return pd.concat(parts, axis=1).mean(axis=1).to_numpy()


def link(a, b):
    a, b = ranks(a), ranks(b)
    if a.std() == 0 or b.std() == 0:
        return 0.0
    return float(np.corrcoef(a, b)[0, 1])


def shuffled_order(family, rng):
    """Row order with whole families moved as blocks and mixed inside: keeps their likeness."""
    names = rng.permutation(np.unique(family))
    blocks = [rng.permutation(np.flatnonzero(family == f)) for f in names]
    order = np.concatenate(blocks)
    return np.roll(order, rng.integers(len(order)))


def chance(s, y, family, rng, n=2000):
    """Share of 100 shuffles that lie below the link found."""
    base = np.argsort(family, kind="stable")
    real = link(s, y)
    yb = y[base]
    got = [link(s[shuffled_order(family, rng)], yb) for _ in range(n)]
    return real, 100 * float(np.mean(np.array(got) < real))


def band(s, y, family, rng, n=2000):
    """Middle 90 of 100 links when whole families are drawn again."""
    fams = [np.flatnonzero(family == f) for f in np.unique(family)]
    out = []
    for _ in range(n):
        i = np.concatenate([fams[k] for k in rng.integers(len(fams), size=len(fams))])
        out.append(link(s[i], y[i]))
    return np.percentile(out, [5, 95])


SIZES = [13, 7, 5, 5, 4, 4, 4, 3, 3, 3, 2, 2, 2, 1, 1]  # rows by family, near the real list


def invented(worlds=400, seed=11):
    rng = np.random.default_rng(seed)
    family = np.repeat(np.arange(len(SIZES)), SIZES)
    n = len(family)

    def grouped(share):
        common = rng.normal(size=len(SIZES))[family]
        return np.sqrt(share) * common + np.sqrt(1 - share) * rng.normal(size=n)

    print(f"{n} rows, {len(SIZES)} families; later t = true part (spread 0.7) + luck (spread 1); "
          "0.3 of each side shared in a family")
    print("true link of score and merit | mean link seen | above 95 of 100 shuffles | above 98")
    for rho in (0.0, 0.3, 0.5, 0.7, 0.9):
        seen, hit95, hit98 = [], 0, 0
        for _ in range(worlds):
            s = grouped(0.3)
            merit = rho * s + np.sqrt(1 - rho**2) * grouped(0.3)
            y = 0.7 * merit + grouped(0.3)
            real, place = chance(s, y, family, rng, n=300)
            seen.append(real)
            hit95 += place >= 95
            hit98 += place >= 98
        print(f"{rho:.1f} | {np.mean(seen):.2f} (spread {np.std(seen):.2f}) | "
              f"{100 * hit95 / worlds:.0f} | {100 * hit98 / worlds:.0f}")


def judge(path, seed=11):
    table = pd.read_csv(path)
    rng = np.random.default_rng(seed)
    y = table["t_later"].to_numpy(float)
    family = pd.factorize(table["family"])[0]
    held = y >= 1
    print(f"{len(table)} rows, {family.max() + 1} families; held (t of the later lead at least 1): "
          f"{held.sum()}, by luck alone {0.16 * len(table):.0f}; mean later t {y.mean():.2f}, "
          f"spread {y.std():.2f}")
    for name, signs in SCORES.items():
        s = score(table, signs)
        real, place = chance(s, y, family, rng)
        lo, hi = band(s, y, family, rng)
        print(f"\n== {name}: link {real:.2f}, 90 of 100 from {lo:.2f} to {hi:.2f}, "
              f"above {place:.0f} of 100 shuffles; place of the held {ranks(s)[held].mean():.2f}, "
              f"of the fallen {ranks(s)[~held].mean():.2f}")
        for group in ("family", "market"):
            rest = {g: (table[group] != g).to_numpy() for g in table[group].unique()}
            out = {g: link(s[i], y[i]) for g, i in rest.items()}
            low, high = min(out, key=out.get), max(out, key=out.get)
            print(f"   without one {group}: least {out[low]:.2f} (without {low}), "
                  f"most {out[high]:.2f} (without {high})")
        for c, sign in signs.items():
            use = table[c].notna().to_numpy()
            print(f"   {c} (expected {'+' if sign > 0 else '-'}): "
                  f"link {link(table[c][use], y[use]):.2f} on {use.sum()} rows")
    done = {c for v in SCORES.values() for c in v}
    print("\nnot scored, one by one (one in twenty looks good by luck):")
    for c in table.select_dtypes("number").columns:
        if c in done or c.endswith("_later"):
            continue
        use = table[c].notna().to_numpy()
        real, place = chance(table[c][use].to_numpy(float), y[use], family[use], rng)
        print(f"   {c}: {real:.2f} on {use.sum()} rows, above {place:.0f} of 100 shuffles")
    print("\nby market:")
    for m, g in table.groupby("market"):
        print(f"   {m}: mean later t {g['t_later'].mean():.2f}, {len(g)} rows, "
              f"{int((g['t_later'] >= 1).sum())} held")


if __name__ == "__main__":
    invented() if sys.argv[1] == "invented" else judge(sys.argv[2])
