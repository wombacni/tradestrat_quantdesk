"""events_flow-r09, step 2: how many of a coin's buyers on GMX are under water at each midnight.

Raw position changes of August 2023 to December 2024 -> a table by day and coin: share of the open
buying positions whose average entry price lies above the Binance price of that midnight, for all
accounts and for two halves of them. Nothing by account is written. No price after the midnight is
used.

    python scripts/research/center/events_flow/r09_state.py          # table and the two figures

The table goes to the store (nl_results/center/ef_r09/state.parquet), never into git.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data" / "store"))
DEV = STORE / "nl_results" / "crypto_base" / "dev"
OUT = STORE / "nl_results" / "center" / "ef_r09"
MONTHS = [str(m) for m in pd.period_range("2023-08", "2024-12", freq="M")]
END = pd.Timestamp("2025-01-01")
DAY = 86400
RETURNS = ("r1", "r7", "r28")
LEAST, LEAST_HALF, LEAST_COINS = 40, 15, 8


# ------------------------------------------------------------------ prices at midnight
def names(folder: str) -> list[str]:
    import json

    if folder == "um_5":
        return json.loads((DEV / "um_5" / "done.json").read_text())["names"]
    c = pd.read_csv(DEV / "coins.csv")
    return c.coin[c.market == "um"].tolist()


def symbols() -> pd.Series:
    """Coin name -> contract."""
    c = pd.read_csv(DEV / "coins.csv")
    c = c[c.market == "um"]
    return c.set_index("coin").symbol


def midnights() -> pd.DatetimeIndex:
    return pd.date_range("2020-01-02", END)


def hourly(field: str, wanted: set[str] | None = None) -> dict[str, np.ndarray]:
    """Contract -> hourly row; several lives of one symbol are laid one over the other."""
    sym, a, out = symbols(), np.load(DEV / "um_60" / f"{field}.npy", mmap_mode="r"), {}
    for i, n in enumerate(names("um_60")):
        s = sym[n]
        if wanted is not None and s not in wanted:
            continue
        x = np.array(a[i], dtype=float)
        out[s] = np.where(np.isnan(out[s]), x, out[s]) if s in out else x
    return out


def closes(wanted: set[str] | None = None) -> pd.DataFrame:
    """Price at each midnight (close of the last hour of the day), by contract."""
    return pd.DataFrame(
        {s: x.reshape(-1, 24)[:, -1] for s, x in hourly("close", wanted).items()}, index=midnights()
    )


# ------------------------------------------------------------------ positions
def changes() -> pd.DataFrame:
    mk = pd.read_csv(ROOT / "scripts/research/center/masters/follow/markets.csv")
    mk["market"] = mk.market.str.lower()
    t = pd.concat(
        [pd.read_parquet(STORE / "ext/ma_gmx_accounts" / f"changes_{m}.parquet") for m in MONTHS]
    )
    assert t.timestamp.max() < END.timestamp()
    t["market"] = t.market.str.lower()
    t = t.merge(mk[["market", "contract"]], on="market")
    return t.sort_values(["account", "market", "isLong", "block"], kind="stable", ignore_index=True)


def in_dollars(t: pd.DataFrame, close: pd.DataFrame) -> pd.DataFrame:
    """Raw chain price -> Binance's unit: one power of ten for each market, from the median
    ratio."""
    day = pd.to_datetime(t.timestamp // DAY * DAY + DAY, unit="s")
    row, col = close.index.get_indexer(day), close.columns.get_indexer(t.contract)
    ref = np.where((row >= 0) & (col >= 0), close.to_numpy()[row, col], np.nan)
    power = np.log10(t.executionPrice / ref).groupby(t.market).median().round()
    t = t.assign(px=t.executionPrice / 10.0 ** t.market.map(power))
    return t[(t.px > 0) & np.isfinite(t.px)].reset_index(drop=True)


def entries(t: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Average entry price and opening time after each change (rows sorted by account, market, side,
    block).

    An increase adds dollars / price in coins, so the average is over coins; a decrease leaves it as
    it was.
    A position of one dollar or less counts as closed.
    """
    key = t.groupby(["account", "market", "isLong"], sort=False).ngroup().to_numpy()
    first = np.r_[True, key[1:] != key[:-1]]
    up = (t.type == "increase").to_numpy() & (t.sizeDeltaUsd.to_numpy() > 0)
    add, size, px, ts = (
        t.sizeDeltaUsd.to_numpy(),
        t.sizeInUsd.to_numpy(),
        t.px.to_numpy(),
        t.timestamp.to_numpy(),
    )
    price, opened = np.full(len(t), np.nan), np.zeros(len(t), np.int64)
    p, o, held = np.nan, 0, 0.0
    for i in range(len(t)):
        if first[i]:
            p, o, held = np.nan, 0, 0.0
        if up[i]:
            if held <= 1 or np.isnan(p):
                p, o = px[i], ts[i]
            else:
                p = (held + add[i]) / (held / p + add[i] / px[i])
        price[i], opened[i], held = p, o, size[i]
    return price, opened


def holders(t: pd.DataFrame, close: pd.DataFrame, long: bool = True) -> pd.DataFrame:
    """One row for each open position and midnight: account, contract, day, under water or not, age
    in days."""
    price, opened = entries(t)
    t = t.assign(entry=price, opened=opened)
    t = t[np.isfinite(t.entry)].reset_index(drop=True)
    g = t.groupby(["account", "market", "isLong"], sort=False).timestamp
    until = g.shift(-1).fillna(END.timestamp()).to_numpy()
    keep = ((t.sizeInUsd > 10) & (t.isLong == long)).to_numpy()
    t, until = t[keep], until[keep]
    a, z = (
        t.timestamp.to_numpy() // DAY + 1,
        until // DAY,
    )  # midnights after the change, up to the next one
    n = np.maximum(z - a + 1, 0).astype(int)
    i = np.repeat(np.arange(len(t)), n)
    day = a[i] + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    d = pd.to_datetime(day * DAY, unit="s")
    c = t.contract.to_numpy()[i]
    p = close.to_numpy()[close.index.get_indexer(d), close.columns.get_indexer(c)]
    h = pd.DataFrame(
        {
            "account": t.account.to_numpy()[i],
            "coin": c,
            "d": d,
            "age": day - t.opened.to_numpy()[i] / DAY,
            "under": (p < t.entry.to_numpy()[i]) if long else (p > t.entry.to_numpy()[i]),
        }
    )
    return h[np.isfinite(p)].reset_index(drop=True)


def share(h: pd.DataFrame, tag: str = "") -> pd.DataFrame:
    x = h.groupby(["d", "coin"]).under.agg(["mean", "size"])
    return x.rename(columns={"mean": f"uw{tag}", "size": f"n{tag}"})


def table(h: pd.DataFrame, close: pd.DataFrame, half: np.ndarray | None = None) -> pd.DataFrame:
    half = h.account.to_numpy() % 2 if half is None else half
    x = pd.concat([share(h), share(h[half == 0], "0"), share(h[half == 1], "1")], axis=1)
    lp = np.log(close)
    for k in (1, 7, 28):
        x[f"r{k}"] = (lp - lp.shift(k)).stack().rename_axis(["d", "coin"]).reindex(x.index)
    return x.sort_index()


# ------------------------------------------------------------------ the measure
def rest(y: np.ndarray, r: np.ndarray, d: np.ndarray, least: int = LEAST_COINS) -> np.ndarray:
    """Within each day: rank of y (0 to 1) less what the ranks of the columns of r explain of it,
    straight line."""
    out = np.full(len(y), np.nan)
    order = np.argsort(d, kind="stable")
    cut = np.flatnonzero(np.r_[True, d[order][1:] != d[order][:-1], True])
    for a, b in zip(cut[:-1], cut[1:], strict=True):
        i = order[a:b]
        if len(i) < least:
            continue
        rk = pd.DataFrame(np.c_[y[i], r[i]]).rank(pct=True).to_numpy()
        m = np.c_[np.ones(len(i)), rk[:, 1:]]
        out[i] = rk[:, 0] - m @ np.linalg.lstsq(m, rk[:, 0], rcond=None)[0]
    return out


def log_odds(share: np.ndarray, n: np.ndarray) -> np.ndarray:
    """log(under / not under water), half a buyer added on both sides: on this scale a coin's level
    does not change how strongly its share answers to a return."""
    share, n = np.asarray(share, float), np.asarray(n, float)
    return np.log((share * n + 0.5) / ((1 - share) * n + 0.5))


def level_off(y: np.ndarray, coin: np.ndarray) -> np.ndarray:
    """Less the coin's own mean over the rows handed in."""
    return y - pd.Series(y).groupby(coin).transform("mean").to_numpy()


def by_day(a: np.ndarray, b: np.ndarray, d: np.ndarray, least: int = LEAST_COINS) -> pd.Series:
    """Correlation between coins, for each day."""
    f = pd.DataFrame({"a": a, "b": b, "d": d}).dropna()
    f = f[f.groupby("d").a.transform("size") >= least]
    f[["a", "b"]] -= f.groupby("d")[["a", "b"]].transform("mean")
    s = f.assign(ab=f.a * f.b, aa=f.a**2, bb=f.b**2).groupby("d")[["ab", "aa", "bb"]].sum()
    return (s.ab / np.sqrt(s.aa * s.bb)).where((s.aa > 1e-12) & (s.bb > 1e-12))


def crude(q: pd.DataFrame, close: pd.DataFrame, half_life: float) -> pd.DataFrame:
    """The psychologist's formula: share of the last 250 days' volume traded above today's price,
    older days weigh less."""
    p, v = close.to_numpy(), np.nan_to_num(q.reindex(columns=close.columns).to_numpy())
    out = np.full(p.shape, np.nan)
    for j in range(60, len(p)):
        k = np.arange(max(0, j - 250), j)
        w = v[k] * 0.5 ** ((j - k) / half_life)[:, None] * ~np.isnan(p[k])
        with np.errstate(invalid="ignore", divide="ignore"):
            s = (w * (p[k] > p[j])).sum(0) / w.sum(0)
        out[j] = np.where((~np.isnan(p[k])).sum(0) >= 30, s, np.nan)
    return pd.DataFrame(np.where(np.isnan(p), np.nan, out), close.index, close.columns)


def cells(x: pd.DataFrame, need: list[str]) -> pd.DataFrame:
    """Coin-days with enough buyers in all and in both halves, and enough such coins on the day."""
    x = x[(x.n >= LEAST) & (x.n0 >= LEAST_HALF) & (x.n1 >= LEAST_HALF)].dropna(subset=need)
    return x[x.groupby("d").uw.transform("size") >= LEAST_COINS]


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    t = changes()
    close = closes(set(t.contract))
    t = in_dollars(t, close)
    h = holders(t, close)
    x = table(h, close)
    vol = pd.DataFrame(
        {s: np.nansum(v.reshape(-1, 24), 1) for s, v in hourly("quote", set(t.contract)).items()},
        index=midnights(),
    )
    for hl in (5, 20, 60):
        x[f"q{hl}"] = crude(vol, close, hl).stack().rename_axis(["d", "coin"]).reindex(x.index)
    x.to_parquet(OUT / "state.parquet")
    print(
        f"changes {len(t):,}, accounts {t.account.nunique():,}, contracts {t.contract.nunique()}, "
        f"open positions x midnights (buyers) {len(h):,}"
    )
    print(f"median age {h.age.median():.1f} days, share under water {h.under.mean():.3f}")
    c = cells(x, [*RETURNS, "q5", "q20", "q60"]).reset_index()
    d, r = c.d.to_numpy(), c[list(RETURNS)].to_numpy()
    print(
        f"coin-days {len(c):,}, days {c.d.nunique()}, coins {c.coin.nunique()}, "
        f"coins on the middle day {c.groupby('d').size().median():.0f}, "
        f"buyers in the middle cell {c.n.median():.0f} "
        f"({c.n.quantile(0.1):.0f} to {c.n.quantile(0.9):.0f})"
    )
    rank = lambda y: c.groupby("d")[y].rank(pct=True).to_numpy()  # noqa: E731
    print(f"halves, plain ranks {by_day(rank('uw0'), rank('uw1'), d).mean():.3f}")
    left = [rest(c[k].to_numpy(), r, d) for k in ("uw0", "uw1")]
    print(f"halves, rest after returns {by_day(*left, d).mean():.3f}")
    true = rest(c.uw.to_numpy(), r, d)
    for q in ("q5", "q20", "q60"):
        print(f"{q}, rest after returns {by_day(true, rest(c[q].to_numpy(), r, d), d).mean():.3f}")


if __name__ == "__main__":
    sys.exit(main())
