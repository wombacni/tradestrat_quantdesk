# ruff: noqa: E501, B905
"""crypto-r09: scatter of the minutes around a stamp, with one random sign a day; no mean is computed.

    python r09_scatter.py     -> notes/crypto-r09_scatter.txt
"""
import json
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
DEV, OUT = STORE / "nl_results/crypto_base/dev", STORE / "nl_results/center/crypto/r09"
NOTE = ROOT / "docs/research/center/departments/crypto/notes/crypto-r09_scatter.txt"
SEED, FIVE = 20261231, pd.Timedelta("5min")
# first bar whose open is paid, last bar whose close is taken; bar 0 starts at the stamp
WINDOWS = {"-5 to +5": (-1, 0), "+5 to +15": (1, 2), "+5 to +35": (1, 6), "+5 to +65": (1, 12), "-30 to -5": (-6, -2)}
rng = np.random.default_rng(SEED)


def moves(t: pd.DataFrame) -> pd.DataFrame:
    names = {n.split("/")[0]: i for i, n in enumerate(json.loads((DEV / "um_5/done.json").read_text())["names"])}
    o, c, q = (np.load(DEV / f"um_5/{k}.npy", mmap_mode="r") for k in ("open", "close", "quote"))
    pos = ((t.stamp - pd.Timestamp("2020-01-01")) / FIVE).astype(int).to_numpy()
    out = {w: np.full(len(t), np.nan) for w in WINDOWS}
    for j, (s, p) in enumerate(zip(t.plain, pos)):
        i = names.get(s)
        if i is None:
            continue
        for w, (a, b) in WINDOWS.items():
            if p + b < q.shape[1] and q[i, p + a] > 0 and q[i, p + b] > 0:
                out[w][j] = 1e4 * (c[i, p + b] / o[i, p + a] - 1)
    return pd.DataFrame(out, index=t.index)


def scrambled(t: pd.DataFrame, side: np.ndarray) -> pd.DataFrame:
    days = t.stamp.dt.normalize()
    sign = pd.Series(rng.choice([-1.0, 1.0], days.nunique()), index=sorted(days.unique()))
    return moves(t).mul(side * days.map(sign).to_numpy(), axis=0)


def error(x: pd.Series, day: pd.Series) -> float:
    x = x.dropna()
    return sqrt((x.groupby(day[x.index]).sum() ** 2).sum()) / len(x)


def chance(net: float, err: float) -> float:
    return 50 * (1 + erf((net / err - 1.645) / sqrt(2)))


def main() -> None:
    lines = []

    def say(s: str) -> None:
        lines.append(s)
        print(s)

    t = pd.read_parquet(OUT / "stamps.parquet")
    t = t[(t.day >= 1e6) & (t.before5 >= 1e5) & t.stamp.between("2021-01-01", "2024-12-31 20:00") & (t.rate.abs() >= 0.002)].reset_index(drop=True)
    day = t.stamp.dt.normalize()
    x = scrambled(t, -np.sign(t.rate.to_numpy()))
    say("crypto-r09, bp, every move times one random sign a day; no mean computed. sd / 1 in 100 / worst / error of a mean by day")
    parts = {"2021-2023": t.stamp < "2024", "2024": t.stamp >= "2024", "2021-2024": t.stamp >= "2021"}
    for z in (0.002, 0.003, 0.005, 0.01):
        for lab, m in (("both signs", t.rate.abs() >= z), ("negative", t.rate <= -z)):
            for years, y in parts.items():
                say(f"\n|rate| >= {z:.1%} {lab}, {years}: {(m & y).sum()} stamps, {day[m & y].nunique()} days, {t.plain[m & y].nunique()} contracts")
                for w in WINDOWS:
                    v = x.loc[m & y, w].dropna()
                    e = error(v, day)
                    say(f"  {w:10s} n {len(v):5d} sd {v.std():6.0f} | {v.quantile(.01):7.0f} | {v.min():7.0f} | error {e:5.1f} | seen net 5, 10, 20 bp: {chance(5, e):3.0f} {chance(10, e):3.0f} {chance(20, e):3.0f}")
    c = pd.read_csv(OUT / "controls.csv", parse_dates=["event", "stamp"])
    e = t.merge(c, left_on=["plain", "stamp"], right_on=["plain", "event"], suffixes=("", "_calm"))
    for z in (0.003, 0.005):
        k = e[e.rate <= -z].drop(columns="stamp").rename(columns={"stamp_calm": "stamp"}).reset_index(drop=True)
        y = scrambled(k, np.ones(len(k)))
        say(f"\ncalm stamps of the same coin and hour, for rates <= -{z:.1%}: {len(k)}")
        for w in WINDOWS:
            v = y[w].dropna()
            say(f"  {w:10s} n {len(v):5d} sd {v.std():6.0f} | {v.quantile(.01):7.0f} | {v.min():7.0f} | error {error(v, k.stamp.dt.normalize()):5.1f}")
    say("\nstamps at the same moment (negative): mean, 90%, largest")
    for z in (0.003, 0.005, 0.01):
        n = t[t.rate <= -z].groupby("stamp").size()
        say(f"  from {z:.1%}: {n.mean():.1f} {n.quantile(.9):.0f} {n.max()}")
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
