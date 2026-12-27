"""Stage 1, the counts: calls of all coins, the same on shuffled bars and on random walks, and the
look-ahead check on real coins. Nothing here looks at what a price did after a call.

    python scripts/nl/tests_crypto_engine2/measure.py all        # calls_<size>[_shuffled].pickle
    python scripts/nl/tests_crypto_engine2/measure.py ahead      # look-ahead check, real coins
    python scripts/nl/tests_crypto_engine2/measure.py walks      # random walks
    python scripts/nl/tests_crypto_engine2/measure.py tables     # per_type.csv, per_year.csv
"""

from __future__ import annotations

import hashlib
import json
import pickle
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import made_up as mu  # noqa: E402

GRID = (0, 70, 75, 80, 85, 90)


def rules() -> str:
    """Fingerprint of the detector and its numbers: the sample is drawn from calls of one state."""
    code = Path(d2.__file__).read_bytes() + json.dumps(d2.K, sort_keys=True).encode()
    return hashlib.sha256(code).hexdigest()[:16]


def population() -> None:
    ck.FOLDER.mkdir(parents=True, exist_ok=True)
    for size in ("d1", "h4"):
        for kind in ("", "shuffled"):
            began = time.time()
            got = ck.calls(size, kind)
            name = f"calls_{size}{'_' + kind if kind else ''}"
            with open(ck.FOLDER / f"{name}.pickle", "wb") as f:
                pickle.dump({"rules": rules(), "rows": got}, f)
            print(name, len(got), f"{time.time() - began:.0f} s", flush=True)


def load(size: str, kind: str = "") -> list[dict]:
    with open(ck.FOLDER / f"calls_{size}{'_' + kind if kind else ''}.pickle", "rb") as f:
        d = pickle.load(f)
    assert d["rules"] == rules(), "calls of another state of the rules: run 'all' again"
    return d["rows"]


def _ahead(job) -> tuple[int, int, int]:
    """(cuts, calls compared, differences) for one coin: cut at t, at t+50, and another future."""
    size, i, seed = job
    rng, cuts, seen, bad = np.random.default_rng([seed, i]), 0, 0, 0
    a, s, _ = max(ck.pieces(size, i), key=lambda q: len(q[1]))
    b = int(rng.integers(0, max(1, len(s) - 700)))              # a stretch of 700 bars
    s = d2.Series.of(*(x[b: b + 700].copy() for x in (s.open, s.high, s.low, s.close, s.volume)),
                     logs=True)

    def text(calls, t):
        return [repr(c.plain()) for c in calls if c.t <= t]
    whole = d2.scan(s, forming=True)
    for t in rng.integers(d2.K["warm"] + 100, len(s) - 51, 3):
        t = int(t)
        want = text(whole, t)
        for other in (mu.first(s, t + 1), mu.first(s, t + 51), mu.other_future(s, t)):
            got = text(d2.scan(other, forming=True), t)
            cuts, seen, bad = cuts + 1, seen + len(want), bad + (got != want)
    return cuts, seen, bad


def ahead(coins: int = 24) -> None:
    out = {}
    for size in ("h4", "d1"):
        rng = np.random.default_rng(ck.SEED + 5)
        long_ = [i for i in np.flatnonzero(ck.panel(size).get("use").any(axis=0))
                 if np.isfinite(ck.panel(size).logs[3][:, i]).sum() > 800]
        some = rng.choice(long_, min(coins, len(long_)), replace=False)
        with ProcessPoolExecutor(ck.WORKERS) as pool:
            got = np.array(list(pool.map(_ahead, [(size, int(i), ck.SEED) for i in some])))
        out[size] = dict(zip(("cuts", "calls_compared", "differences"), got.sum(axis=0).tolist(),
                             strict=True)) | {"coins": len(some)}
    (ck.FOLDER / "look_ahead.json").write_text(json.dumps(out | {"rules": rules()}, indent=1))
    print(out)


def _walk(job):
    seed, fat = job
    return [(c.name, c.quality) for c in d2.scan(mu.walk(5000, seed, fat))]


def walks(n: int = 60) -> pd.DataFrame:
    """Calls in 10,000 judged bars of random walks, even and with spells of volatility."""
    rows = []
    for fat in (False, True):
        with ProcessPoolExecutor(ck.WORKERS) as pool:
            got = [r for p in pool.map(_walk, [(1000 + s, fat) for s in range(n)]) for r in p]
        bars = n * (5000 - d2.K["warm"])
        f = pd.DataFrame(got, columns=["rule", "quality"])
        for name in ("all", *d2.KINDS):
            q = f["quality"] if name == "all" else f.loc[f["rule"] == name, "quality"]
            rows.append({"walk": "spells" if fat else "even", "rule": name, "bars": bars} | {
                f"q{g}": (q >= g).sum() * 1e4 / bars for g in GRID})
    f = pd.DataFrame(rows)
    f.to_csv(ck.FOLDER / "walks.csv", index=False)
    print(f.round(2).to_string())
    return f


def tables() -> None:
    parts, bars = [], {}
    for size in ("h4", "d1"):
        for kind in ("", "shuffled"):
            f = ck.table(load(size, kind))
            parts.append(f.assign(chart=kind or "real"))
        p = ck.panel(size)
        for y in range(2020, 2025):
            bars[size, y] = int(p.get("use")[p.year == y].sum())
    f = pd.concat(parts, ignore_index=True)
    f.to_parquet(ck.FOLDER / "calls.parquet", index=False)
    total = {s: sum(v for (z, _), v in bars.items() if z == s) for s in ("h4", "d1")}
    rows = []
    for (chart, size, name), own in f.groupby(["chart", "size", "rule"]):
        rows.append({"chart": chart, "size": size, "rule": name} | {
            f"q{g}": int((own["quality"] >= g).sum()) for g in GRID} | {
            "per_10000": len(own) * 1e4 / total[size], "median_bars": own["bars"].median(),
            "median_quality": own["quality"].median(), "with_second_name": (
                own["others"] > 0).mean()})
    pd.DataFrame(rows).to_csv(ck.FOLDER / "per_type.csv", index=False)
    y = f.groupby(["chart", "rule", "year"])["quality"].agg(
        **{f"q{g}": lambda x, g=g: int((x >= g).sum()) for g in GRID}).reset_index()
    y.to_csv(ck.FOLDER / "per_year.csv", index=False)
    print("bars", total)
    t = f.pivot_table(index="rule", columns=["size", "chart"], values="t", aggfunc="count")
    t.loc["all"] = t.sum()
    print(t.fillna(0).astype(int).to_string())
    both = {c: f[f["chart"] == c] for c in ("real", "shuffled")}
    print(pd.DataFrame({c: {g: (x["quality"] >= g).sum() * 1e4 / sum(total.values())
                            for g in GRID} for c, x in both.items()}).round(1).to_string())
    print(f[f["chart"] == "real"].pivot_table(index="rule", columns="year", values="t",
                                             aggfunc="count").fillna(0).astype(int).to_string())


if __name__ == "__main__":
    {"all": population, "ahead": ahead, "walks": walks, "tables": tables}[sys.argv[1]]()
