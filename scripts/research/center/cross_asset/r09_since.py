# ruff: noqa: E501, B905
"""Round 9 of cross_asset: the three questions for US shares since 2006 alone, asked by the head before the look.

Reads the tables of merit that ``r09_map.py run`` saved; same measures, same settings, years 2006 to 2021. What the past would
have picked may look at the five years before, so at 2001 to 2005 too. ``worlds``: what 16 years can see, made-up numbers.

    python r09_since.py worlds
    python r09_since.py run <folder of the tables>
"""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r09_build as B  # noqa: E402
import r09_map as R  # noqa: E402
import r09_measure as M  # noqa: E402


def main(folder: Path) -> None:
    cfg = B.config()
    a, b = cfg["halves"][1]
    e = cfg["error"]
    rng = np.random.default_rng(e["seed"])
    picks = M.drawn_years(b - a + 1, e["block"], e["draws"], rng)
    family = np.array([v[0] for v in cfg["rules"].values()])
    out = {}
    for name, kinds, fam in (("rules", ("gross", "net"), family), ("themes", ("themes", "themes"), np.arange(len(cfg["themes"])))):
        full = [pd.read_csv(folder / f"shares_us__usa__{k}.csv", index_col=0) for k in kinds]
        g, n = (R.frame(t, [a, b]) for t in full)
        o = R.one_ground([g], [n], fam, cfg, picks, rng)
        longer = R.frame(full[1], [a - cfg["follow"]["years"], b])
        f = {k: v[cfg["follow"]["years"]:] for k, v in M.follow(longer, longer, fam, cfg["follow"]["years"], cfg["follow"]["least"]).items()}
        f["best_less_all"], f["plus_less_all"] = f["best"] - f["all"], f["plus"] - f["all"]
        for k, v in f.items():
            o["next_" + k], o["next_" + k + "_error"] = M.mean_link(v[:, None]), R.error(v[:, None], picks)
        out[name] = o
    text = json.dumps(out, indent=1, default=float)
    (R.NOTES / "cross_asset-r09_us_since_2006.json").write_text(text + "\n")


if __name__ == "__main__":
    if sys.argv[1] == "worlds":
        import r09_worlds as W
        for kind, size in (("none", 0), ("level", 0.25), ("level", 0.4), ("level", 0.6), ("level", 0.9), ("moving", 0.4), ("moving", 0.6), ("moving", 0.9)):
            print(W.single(kind, size, 1, 200, 2, 16), flush=True)
    else:
        main(Path(sys.argv[2]))
