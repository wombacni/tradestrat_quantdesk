# ruff: noqa: E501
"""The one program for a look of `coin_america_forward`: data rule first, then the ranking, then the money. Nothing else may be used.

``python forward_ic.py PANEL CANDLES FROM TO``: PANEL is the folder ``h00`` built by scripts/research/neutral/crypto_raw.py (it must end at least one day
after TO), CANDLES the name of the folder ``ext/coinbase_<CANDLES>``. Days more than a day after TO are cut on loading.
Days after 2024 are refused unless TO is a look of the plan, its day has passed, and the look stands in locked_reads.csv; a year before the plan is a trial.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import regions_screen as reg  # noqa: E402
from crypto_books import scaled  # noqa: E402
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights, z  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/coin_america_forward.yaml").read_text())
LEAST, DAYS, LAGS = CFG["enough_data"]["least_coins"], CFG["horizon_days"], CFG["newey_west_lags"]


def guard(b: pd.Timestamp) -> None:
    """A trial on old days is free; a look needs its day to have passed and an entered read."""
    if b <= pd.Timestamp("2024-12-31"):
        return
    looks = {pd.Timestamp(v["to"]) for v in CFG["looks"].values()}
    if b not in looks and "--ended-early" not in sys.argv:
        raise SystemExit("not a look of the plan")
    if pd.Timestamp.now() < b + pd.Timedelta(days=2):
        raise SystemExit("this look is not due yet")
    rows = (ROOT / "docs/research/next-level/locked_reads.csv").read_text().splitlines()
    if not any(",coin_america_forward,locked" in x and str(b.date()) in x for x in rows):
        raise SystemExit("enter the look in locked_reads.csv first")


def spearman(s: pd.DataFrame, y: pd.DataFrame) -> pd.Series:
    """Rank correlation of each day over the coins with both; ties averaged; days with fewer than LEAST coins are missing."""
    m = s.notna() & y.notna()
    a, b = s.where(m).rank(axis=1), y.where(m).rank(axis=1)
    a, b = a.sub(a.mean(axis=1), axis=0), b.sub(b.mean(axis=1), axis=0)
    r = (a * b).sum(axis=1) / np.sqrt((a**2).sum(axis=1) * (b**2).sum(axis=1))
    return r.where(m.sum(axis=1) >= LEAST)


def forms(P: dict, folder: str) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """The two scores as in the plan `coin_premia`, and the universe."""
    _, ok, _, _, _ = signals(P)
    raw = {k: v.where(ok) for k, v in reg.scores(P, folder).items() if k.startswith("us")}
    Z = {k: z(v.where(v.notna().sum(axis=1) >= LEAST)) for k, v in raw.items()}
    gap, share = Z["us_premium"], Z["us_share"]
    return {"unchanged": (gap.fillna(0) + share.fillna(0)).where(gap.notna()), "share alone": share}, ok


def rank_correlations(P: dict, F: dict[str, pd.DataFrame], ok: pd.DataFrame) -> pd.DataFrame:
    """Daily figures of each form on its own coins, and their difference on the coins that have both."""
    _, _, vol, beta, _ = signals(P)
    p = P["fill_last"].where(P["close"].notna())

    def later(have: pd.DataFrame) -> pd.DataFrame:
        f = (p.shift(-DAYS) / p - 1).where(have)
        return f.sub(beta.mul(f.mean(axis=1), axis=0)) / vol

    out = {k: spearman(s, later(ok & s.notna())) for k, s in F.items()}
    both = ok & F["unchanged"].notna() & F["share alone"].notna()
    y = later(both)
    out["difference"] = spearman(F["share alone"].where(both), y) - spearman(F["unchanged"].where(both), y)
    return pd.DataFrame(out)


def money(P: dict, F: dict[str, pd.DataFrame], ok: pd.DataFrame, fee: float) -> pd.DataFrame:
    """Daily net return of both books at a fee, built as in `read.py` of coin_premia."""
    _, _, vol, beta, _ = signals(P)
    R, f = returns(P), reg.CFG["final"]["regions"]
    return pd.DataFrame({k: book(banded(scaled(weights(s, vol, beta, ok & s.notna()), P, R), ok, f["rate"], f["band"]), P, R, fee=fee).net for k, s in F.items()})


def main() -> None:
    panel, folder, a, b = Path(sys.argv[1]), sys.argv[2], *map(pd.Timestamp, sys.argv[3:5])
    guard(b)
    P = load(panel, b + pd.Timedelta(days=1))
    if P["close"].index.max() < b:
        raise SystemExit("the panel ends too early")
    F, ok = forms(P, folder)
    last = b - pd.Timedelta(days=DAYS)
    days = pd.date_range(a, last, freq="D")
    enough = float((F["unchanged"].notna().sum(axis=1).reindex(days).fillna(0) >= LEAST).mean())
    if enough < CFG["enough_data"]["share_of_days"]:
        raise SystemExit("not enough data for a verdict: too few days with 20 scored coins; no figure is printed")
    print("days with at least", LEAST, "scored coins:", round(enough, 3))
    x = rank_correlations(P, F, ok).loc[a:last]
    for k in x:
        v = x[k].dropna()
        print(k, "days", len(v), "mean", round(v.mean(), 4), "t", round(nwt(v, LAGS), 2), "by year", v.groupby(v.index.year).mean().round(3).to_dict())
    for fee in CFG["fees_bp_side"]:
        m = money(P, F, ok, fee).loc[a : b - pd.Timedelta(days=1)]
        for k in m:
            c = m[k].cumsum()
            print(f"{fee} bp a side, {k}: {m[k].mean() * 365:.1%} a year, Sharpe {sr(m[k]):.2f}, largest loss (sum of daily returns) {(c - c.cummax().clip(lower=0)).min():.1%}")
        print(f"   share alone less unchanged: {(m['share alone'] - m['unchanged']).mean() * 365:+.1%} a year")


if __name__ == "__main__":
    main()
