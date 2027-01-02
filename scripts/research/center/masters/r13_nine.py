# ruff: noqa: E501
"""Round masters-r13, after looks 1 to 10: what do the nine figures say together? Mean, spread and words of the nine against nine
worthless signs in invented worlds with the same books. From the real side only the monthly leads already taken are read; no price, no
new comparison.

    python r13_nine.py <scratch>/build
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402
import r13_looks3to10 as E  # noqa: E402

WAY = {"silent": 1} | E.WAY
COST = {"silent": K.COST} | E.COST


def tell(x: pd.DataFrame) -> dict:
    """x: months by sign, lead in the sign's direction."""
    lead = 1200 * x.mean()
    ratio = lead / np.array([1200 * L.error(x[k]) for k in x])
    words = [E.word(x[k], COST[k]) for k in x]
    mean = x.mean(axis=1)
    return {"mean of the nine leads": lead.mean(), "its errors": mean.mean() / L.error(mean), "mean ratio": ratio.mean(), "spread of the ratios": ratio.std(), "above zero": (lead > 0).sum(),
            "pillars": words.count("PILLAR"), "blocks or better": sum(w != "NOT CARRYING" for w in words), "mean good": lead[[k for k in x if WAY[k] > 0]].mean(), "mean bad": lead[[k for k in x if WAY[k] < 0]].mean()}


def main() -> None:
    out = Path(sys.argv[1])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    real = pd.read_parquet(out / "looks3to10.parquet").lead.unstack(0)
    real["silent"] = pd.read_parquet(out / "look1.parquet").lead
    real = real[list(WAY)] * pd.Series(WAY)
    months = H.months("learning")
    tick = np.array(sorted(g.ticker.unique()))
    ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
    pairs = {k: K.pairs(g, s, k) for k in WAY}
    rng, rows, links = np.random.default_rng(9), [], []
    for _ in range(200):
        r = rng.normal(0, .09, (len(months), len(tick))) + rng.normal(0, .03, (len(months), 12))[:, ind] + rng.normal(.01, .05, (len(months), 1))
        ret = pd.DataFrame(r, index=months, columns=tick)
        x = pd.DataFrame({k: L.book(p, ret).lead * WAY[k] for k, p in pairs.items()})
        rows.append(tell(x))
        links.append(x.corr().to_numpy())
    w, t = pd.DataFrame(rows), tell(real)
    print("THE NINE AGAINST NINE WORTHLESS SIGNS, 200 invented worlds, same books\n")
    print(pd.DataFrame({"the nine": pd.Series(t), "worthless, mean": w.mean(), "95 of 100 below": w.quantile(.95), "worlds as high or higher": pd.Series({k: f"{100 * (w[k] >= v).mean():.0f} in 100" for k, v in t.items()})}).to_string(float_format=lambda v: f"{v:.2f}"))
    c = real.corr()
    c0 = pd.DataFrame(np.mean(links, axis=0), index=c.index, columns=c.columns)
    print("\nmonthly leads that move together in truth, beyond 0.25 (in brackets: what shared companies give in invented worlds):")
    print("  ", "; ".join(f"{a} and {b} {c.loc[a, b]:+.2f} ({c0.loc[a, b]:+.2f})" for i, a in enumerate(c) for b in list(c)[i + 1:] if abs(c.loc[a, b]) > .25) or "none")


if __name__ == "__main__":
    main()
