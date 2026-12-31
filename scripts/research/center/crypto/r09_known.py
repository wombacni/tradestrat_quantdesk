# ruff: noqa: E501, B905
"""crypto-r09: how well the coming funding rate is known 15, 5, 1 and 0 minutes before the stamp.

    python r09_known.py     -> notes/crypto-r09_known.txt, <store>/nl_results/center/crypto/r09/known.parquet

Reads only premium bars that END at or before the stamp; later ones would show the price and are dropped at once.
Rebuilt rate: minute means (open+high+low+close)/4 of the premium index, weights 1, 2, ... n over the interval so
far, plus the clamped interest: P + clamp(0.01% - P, -0.05%, 0.05%), times hours/8 or not (shown both ways).
"""
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
RAW, OUT = STORE / "ext/cr_funding_minutes/raw/data/futures/um/daily/premiumIndexKlines", STORE / "nl_results/center/crypto/r09"
NOTE = ROOT / "docs/research/center/departments/crypto/notes/crypto-r09_known.txt"
AHEAD = (60, 15, 5, 1, 0)
MIN = np.timedelta64(1, "m")


def premium(symbol: str) -> pd.Series:
    parts = []
    for f in sorted((RAW / symbol / "1m").glob("*.zip")):
        with zipfile.ZipFile(f) as z:
            head = z.open(z.namelist()[0]).read(1).isdigit()
            t = pd.read_csv(z.open(z.namelist()[0]), header=None, skiprows=0 if head else 1, usecols=[0, 1, 2, 3, 4])
        parts.append(t)
    t = pd.concat(parts)
    end = pd.to_datetime(t[0], unit="ms") + pd.Timedelta("1min")
    p = pd.Series(t[[1, 2, 3, 4]].mean(axis=1).to_numpy(), index=end)
    return p[~p.index.duplicated()].sort_index()


def settle(p: np.ndarray, hours: float, scaled: bool) -> float:
    w = np.arange(1, len(p) + 1)
    m = (p * w).sum() / w.sum()
    r = m + np.clip(0.0001 - m, -0.0005, 0.0005)
    return r * hours / 8 if scaled else r


def rebuilt(p: pd.Series, stamp: pd.Timestamp, hours: int) -> dict | None:
    x = p[(p.index > stamp - pd.Timedelta(hours=hours)) & (p.index <= stamp)]
    if len(x) < 0.95 * 60 * hours:
        return None
    out = {}
    for a in AHEAD:
        y = x[x.index <= stamp - pd.Timedelta(minutes=a)].to_numpy()
        if len(y) == 0:
            return None
        out[f"r{a}"], out[f"s{a}"] = settle(y, hours, False), settle(y, hours, True)
    return out


def build() -> pd.DataFrame:
    t = pd.read_parquet(OUT / "stamps.parquet")
    t = t[t.stamp.between("2021-01-01", "2024-12-31 23:00")]
    rows = []
    for s in sorted(d.name for d in RAW.iterdir()):
        p = premium(s)
        days = set(p.index.normalize())
        mine = t[(t.symbol == s) & t.stamp.dt.normalize().isin(days)]
        for x in mine.itertuples():
            r = rebuilt(p, x.stamp, x.hours)
            if r:
                rows.append({"plain": s, "stamp": x.stamp, "hours": x.hours, "rate": x.rate, "day": x.day, "before5": x.before5, "prev": x.prev, **r})
    return pd.DataFrame(rows)


def main() -> None:
    lines = []

    def say(s: str) -> None:
        lines.append(s)
        print(s)

    k = build()
    k["year"] = k.stamp.dt.year
    say(f"{len(k)} stamps rebuilt from premium bars that ended at or before the stamp, {k.plain.nunique()} contracts, {k.stamp.min()} to {k.stamp.max()}")
    say("\n1. Which formula? middle and 90% of |rebuilt at 0 minutes - paid|, bp, |paid| from 0.1%: without and with hours/8")
    big = k[k.rate.abs() >= 0.001]
    for (h, y), g in big.groupby(["hours", "year"]):
        a, b = 1e4 * (g.r0 - g.rate).abs(), 1e4 * (g.s0 - g.rate).abs()
        say(f"  {h} h, {y}: n {len(g):5d} | {a.median():6.2f} {a.quantile(.9):7.2f} | {b.median():6.2f} {b.quantile(.9):7.2f}")
    fit = big.groupby(["hours", "year"]).apply(lambda g: (g.s0 - g.rate).abs().median() < (g.r0 - g.rate).abs().median(), include_groups=False)
    use = np.array([bool(fit.get((h, y), False)) for h, y in zip(k.hours, k.year)])
    for a in AHEAD:
        k[f"e{a}"] = np.where(use, k[f"s{a}"], k[f"r{a}"])
    k.to_parquet(OUT / "known.parquet", index=False)
    neg = k[k.rate <= -0.003]
    say("\n2. Paid -0.3% or lower: |expected - paid| in bp, middle, 90%, 99%; share expected at -0.2% or lower; at -0.3% or lower")
    for a in AHEAD:
        d = 1e4 * (neg[f"e{a}"] - neg.rate).abs()
        say(f"  {a:2d} min before: {d.median():5.1f} {d.quantile(.9):6.1f} {d.quantile(.99):6.1f} | {(neg[f'e{a}'] <= -0.002).mean():.1%} | {(neg[f'e{a}'] <= -0.003).mean():.1%}")
    say("\n3. Expected at the line or lower (what a rule would act on): stamps (dollars of the 24 hours are known only for paid rates from 0.1%, the others are kept); paid at the line; paid -0.2%; paid above -0.1%; mean expected and paid, bp")
    for z in (0.003, 0.005, 0.01):
        for a in (15, 5):
            for lab, m in (("all", k.year > 0), ("4 h", k.hours == 4), ("8 h", k.hours == 8)):
                g = k[(k[f"e{a}"] <= -z) & m & ~(k.day < 1e6)]
                if len(g) >= 20:
                    say(f"  {-z:.1%} {a:2d} min {lab:4s}: {len(g):5d} | {(g.rate <= -z).mean():.1%} | {(g.rate <= -0.002).mean():.1%} | {(g.rate > -0.001).mean():.1%} | {1e4 * g[f'e{a}'].mean():6.1f} {1e4 * g.rate.mean():6.1f}")
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    sys.exit(main())
