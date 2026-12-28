# ruff: noqa: E501
"""Doubts about the regional book: is it the failed neutral book again, who carries it, does it hang on coins, days, delay."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from regions_screen import CFG, STORE, scores

sys.path.insert(0, str(STORE))
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights, z  # noqa: E402

A = "2021-04-01"


def main() -> None:
    end = pd.Timestamp(CFG["periods"]["dev"][1])
    P = load(STORE / "nl_results/coin_neutral/panel/h00", end)
    S8, ok, vol, beta, _ = signals(P)
    R = returns(P)
    raw = {k: v.where(ok) for k, v in scores(P).items()}
    Z = {k: z(v.where(v.notna().sum(axis=1) >= CFG["regions"]["least_names"])) for k, v in raw.items()}
    have = pd.concat(Z.values()).notna().groupby(level=0).any()
    al = sum(v.fillna(0) for v in Z.values()).where(ok & have) / 4
    old = {k: z(v) for k, v in S8.items()}

    def slow(s: pd.DataFrame, o: pd.DataFrame = ok, lag: int = 0, RR: pd.DataFrame = R) -> pd.Series:
        h = banded(weights(s, vol, beta, o & s.notna()), o, 0.2, 0.5).shift(lag).fillna(0)
        return book(h, P, RR).loc[A : end - pd.Timedelta(days=2 + lag)].net

    base = {"ALL4": slow(al), "us_share": slow(Z["us_share"])}
    olds = pd.DataFrame({k: slow(v.where(have)) for k, v in old.items()})
    olds["ALL8"] = slow(sum(v.fillna(0) for v in old.values()).where(ok & have) / 8)
    olds["rev1"] = slow(z(-np.log(P["close"]).diff(1).where(ok & have)))
    olds["mom7"] = slow(z(np.log(P["close"]).diff(7).where(ok & have)))
    olds["volume_jump"] = slow(z(np.log(P["quote"].rolling(7).mean() / P["quote"].shift(7).rolling(60).mean()).where(ok & have)))
    print("old signals on the same coins, net Sharpe:", {k: round(sr(v), 2) for k, v in olds.items()})
    for k, x in base.items():
        print(k, "correlation with old books:", olds.corrwith(x).round(2).to_dict())
        X = np.column_stack([np.ones(len(x)), olds.drop(columns="ALL8")])
        co = np.linalg.lstsq(X, x, rcond=None)[0]
        e = x - X[:, 1:] @ co[1:]
        print(k, "left after all of them: Sharpe", round(sr(e), 2), "t", round(nwt(e), 2), {str(y): round(sr(g), 2) for y, g in e.groupby(e.index.year)})
    rng = np.random.default_rng(7)
    q = P["quote"].rolling(30).median().where(ok).rank(axis=1, ascending=False)
    rows = {}
    for k, s in (("ALL4", al), ("us_share", Z["us_share"])):
        o = {"base": base[k], "a day later": slow(s, lag=1), "top 30 coins": slow(s, ok & (q <= 30)), "coins 31-60": slow(s, ok & (q > 30)),
             "moves capped at 15%": slow(s, RR=R.clip(-0.15, 0.15)), "without Bitcoin, Ether": slow(s, ok & ~ok.columns.isin(["BTCUSDT", "ETHUSDT"]))}
        half = []
        for _ in range(6):
            m = pd.Series(rng.random(ok.shape[1]) < 0.5, ok.columns)
            half += [sr(slow(s, ok & m)), sr(slow(s, ok & ~m))]
        x = base[k].sort_values()
        rows[k] = {**{n: round(sr(v), 2) for n, v in o.items()}, "halves of the coins, least, median, most": np.round([min(half), np.median(half), max(half)], 2).tolist(),
                   "without best 10 days": round(sr(base[k].drop(x.index[-10:])), 2), "return, vol": (round(base[k].mean() * 365, 3), round(base[k].std() * 365**0.5, 3))}
    for k, v in rows.items():
        print(k, v)
    trend = pd.read_parquet(STORE / "nl_results/coin_neutral/books.parquet").trend.loc[A:end]
    print("correlation with the coin trend:", {k: round(v.corr(trend), 2) for k, v in base.items()})


if __name__ == "__main__":
    main()
