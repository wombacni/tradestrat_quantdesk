# ruff: noqa: E501, E741
"""events_flow-r12: the bench on invented prices. Real coins, real holes, real ties; every price drawn by lot.

Market, groups that move alike, own moves with fat tails. Then either nothing foretells anything, or a coin follows what its
owners' ties did (over the next 24 hours), or its own move turns back. Only the PRESENCE of a bar is taken from the store."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_door as door  # noqa: E402
import r12_lab as lab  # noqa: E402
import r12_maps as maps  # noqa: E402


def world(seed: int, follow: float = 0.0, kind: str = "owners", back: float = 0.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    there = door.hours("quote") > 0
    full = pd.date_range(there.index.min(), there.index.max(), freq="h")
    names = list(there.columns)
    T, N = len(full), len(names)
    fat = lambda *s: rng.standard_t(4, s) / np.sqrt(2)  # noqa: E731
    r = .006 * fat(T, 1) * rng.uniform(.6, 1.4, N) + .003 * fat(T, 12)[:, rng.integers(0, 12, N)] + .007 * fat(T, N) * rng.uniform(.6, 1.5, N)
    if follow or back:
        col = {c: i for i, c in enumerate(names)}
        weeks = np.asarray(full.normalize() - pd.to_timedelta(full.day_of_week, unit="D"))
        for w in np.unique(weeks):
            last = pd.Timestamp(w) - 8 * lab.DAY
            if last < pd.Timestamp("2021-01-25"):
                continue
            W = lab.ties(last)[kind]
            n = [x for x in W.index if x in col]
            c = np.array([col[x] for x in n])
            M = lab.rows_to_one(W.loc[n, n].to_numpy())
            for i in np.flatnonzero(weeks == w):
                if i >= 24:
                    u = r[i - 24:i, c].sum(axis=0)
                    u = u - u.mean()
                    r[i, c] += follow / 24 * (M @ u) - back / 24 * u
    d = pd.DataFrame(np.exp(np.cumsum(r, axis=0)), full, names).loc[there.index]
    return d.where(there)


def one(job: tuple) -> dict:
    scratch, seed, name, kw, bands = job
    maps.SCRATCH = Path(scratch)
    x, got = world(seed, **kw), {}
    for band in bands:
        for how, joint in (("alone", False), ("at once", True)):
            tb = lab.run(x, band, ["owners", "theme", "price"], joint=joint)
            for j, k in enumerate(tb.names):
                for part, v in (("first step after the first hour", tb.b[:, j, 1]), ("all from hour 1 on", tb.total(j))):
                    m, e = tb.weekly(v)
                    got[(name, band, how, k, part)] = (m, e)
    return got


WORLDS = [("nothing", {}, 24), ("owners' ties followed, half of their move in the next day", {"follow": .5}, 4), ("own move turns back by a tenth", {"back": .1}, 4)]

if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor
    bands = sys.argv[2].split(",")
    jobs = [(sys.argv[1], 100 + s, n, kw, bands) for n, kw, runs in WORLDS for s in range(runs)]
    got: dict = {}
    with ProcessPoolExecutor(2) as ex:
        for g in ex.map(one, jobs):
            for k, v in g.items():
                got.setdefault(k, []).append(v)
    for k, v in got.items():
        v = np.array(v)
        t = v[:, 0] / v[:, 1]
        print(f"{' | '.join(k)}: size {v[:, 0].mean():.1f} bp, error said {v[:, 1].mean():.1f}, scatter {v[:, 0].std(ddof=1):.1f}, t mean {t.mean():.1f}, width of t {t.std(ddof=1):.2f}", flush=True)
