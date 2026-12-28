# ruff: noqa: E501
"""Checker of crypto-r01: the main form of the market filter on `America` (A, band 4%, KEEP, m = 0.5) and
comparisons 1 and 2, written from the plan's text alone. Takes the parent from its record (read.py), reads Bitcoin's
spot candles from the zips itself.

    python -I market_filter_check.py [daily series out, outside the repository]
"""

from __future__ import annotations

import io
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral")]
import read  # noqa: E402
import regions_screen as reg  # noqa: E402
from crypto_books import scaled  # noqa: E402
from crypto_signals import banded, book, load, returns, signals, weights  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
END = "2026-12-24"
PERIODS = {"2021-04-01..2024-12-29": ("2021-04-01", "2024-12-29"), "2025-01-01..2026-12-21 (seen)": ("2025-01-01", "2026-12-21")}
FAST, SLOW, BAND, M = 20, 200, 0.04, 0.5


def btc_spot() -> pd.Series:
    """Daily close by UTC day D from the monthly and daily zips."""
    base = STORE / "ext/crypto_archive/raw/data/spot"
    rows = {}
    for f in sorted(base.glob("*/klines/BTCUSDT/1d/*.zip")):
        with zipfile.ZipFile(f) as z:
            for name in z.namelist():
                for line in io.TextIOWrapper(z.open(name)):
                    x = line.split(",")
                    if not x[0].isdigit():
                        continue
                    stamp = int(x[0])
                    day = pd.Timestamp(stamp, unit="us" if stamp > 10**14 else "ms")
                    close = float(x[4])
                    assert rows.get(day, close) == close, f"two closes for {day}"
                    rows[day] = close
    s = pd.Series(rows).sort_index()
    assert (s.index == pd.date_range(s.index[0], s.index[-1])).all(), "days missing"
    return s


def state(close: pd.Series) -> pd.Series:
    """+1 rising, -1 falling; index = the UTC day of the close."""
    r = close.ewm(span=FAST, adjust=False).mean() / close.ewm(span=SLOW, adjust=False).mean() - 1
    out, last = [], None
    for v in r:
        if v > BAND:
            last = 1
        elif v < -BAND:
            last = -1
        out.append(last if last is not None else int(np.sign(v)))
    return pd.Series(out, index=close.index)


def stats(b: pd.DataFrame, h: pd.DataFrame, a: str, e: str, col: str = "net") -> dict:
    b, h = b.loc[a:e], h.loc[a:e]
    n = b[col]
    eq = n.cumsum()
    return {"ret": n.mean() * 365, "dev": n.std() * 365**0.5, "sharpe": n.mean() / n.std() * 365**0.5,
            "maxloss": (eq - eq.cummax()).min(), "maxloss from 0": (eq - eq.cummax().clip(lower=0)).min(),
            "turnover": b.turn.mean() * 365, "net size": h.sum(axis=1).mean(), "gross size": h.abs().sum(axis=1).mean(), "days": len(n)}


def main() -> None:
    P = load(read.PANEL, END)
    _, ok, vol, beta, _ = signals(P)
    R = returns(P)
    F = read.CFG["final"]["regions"]
    _, Z = reg.four(P, ok, "daily_full")
    s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
    h = banded(scaled(weights(s, vol, beta, ok & s.notna()), P, R), ok, F["rate"], F["band"])
    parent = book(h, P, R)
    pd.testing.assert_series_equal(parent.net, read.regions(END, "daily_full")["America"].net, check_names=False)

    close = btc_spot()
    st_close = state(close)
    day = h.index
    st = pd.Series(st_close.reindex(day - pd.Timedelta(days=1)).to_numpy(), index=day)   # row d: closes up to day d-1
    assert st.notna().all()

    cut = pd.DataFrame(False, index=day, columns=h.columns)
    cut[:] = ((h.to_numpy() > 0) & (st.to_numpy()[:, None] < 0)) | ((h.to_numpy() < 0) & (st.to_numpy()[:, None] > 0))
    hf = h.where(~cut, h * M)
    bet = hf.sum(axis=1) - h.sum(axis=1)
    n_ok = ok.sum(axis=1)
    mean_coin = h + ok.astype(float).div(n_ok.replace(0, np.nan), axis=0).mul(bet, axis=0).fillna(0)
    btc = h.copy()
    btc["BTCUSDT"] = btc["BTCUSDT"] + bet
    H = {"1 parent": h, "main form": hf, "2 mean coin": mean_coin, "2 Bitcoin": btc}
    B = {k: book(v, P, R) for k, v in H.items()}
    for b in B.values():
        b["gross"] = b.price + b.funding

    pd.set_option("display.width", 200)
    print("Bitcoin spot closes:", close.index[0].date(), "to", close.index[-1].date(), len(close), "days, none missing")
    for name, (a, e) in PERIODS.items():
        print(f"\n== {name}, 5 bp ==")
        T = pd.DataFrame({k: stats(B[k], H[k], a, e) for k in H})
        print(T.round(4).to_string())
        G = pd.DataFrame({k: stats(B[k], H[k], a, e, "gross") for k in H}).loc[["ret", "dev", "sharpe", "maxloss"]]
        print("before costs (price and funding):")
        print(G.round(4).to_string())
        print("lead of the main form (Sharpe, points a year), after costs | before costs")
        for k in ("1 parent", "2 mean coin", "2 Bitcoin"):
            x = stats(B["main form"], hf, a, e), stats(B[k], H[k], a, e)
            y = stats(B["main form"], hf, a, e, "gross"), stats(B[k], H[k], a, e, "gross")
            print(f"  over {k:12s} {x[0]['sharpe'] - x[1]['sharpe']:+.3f} {100 * (x[0]['ret'] - x[1]['ret']):+.2f} | "
                  f"{y[0]['sharpe'] - y[1]['sharpe']:+.3f} {100 * (y[0]['ret'] - y[1]['ret']):+.2f}")
        s_ = st.loc[a:e]
        print(f"rows falling {int((s_ < 0).sum())}, rising {int((s_ > 0).sum())}; mean coins in the universe {n_ok.loc[a:e].mean():.1f}; "
              f"rows with no coin in the universe {int((n_ok.loc[a:e] == 0).sum())}")

    ch = st.loc["2021-04-01":"2026-12-21"]
    flips = ch[ch.ne(ch.shift()) & ch.shift().notna()]
    print("\nstate on 2021-04-01:", "rising" if ch.iloc[0] > 0 else "falling")
    print("changes of state (decision row; close that made it is the day before):")
    for d, v in flips.items():
        print(f"  {d.date()}  (close of {(d - pd.Timedelta(days=1)).date()})  -> {'rising' if v > 0 else 'falling'}")

    if len(sys.argv) > 1:
        out = {k: b.net for k, b in B.items()} | {f"{k} gross": b.gross for k, b in B.items()} | {f"{k} turn": b.turn for k, b in B.items()}
        pd.DataFrame(out | {"state": st}).to_parquet(sys.argv[1])


if __name__ == "__main__":
    main()
