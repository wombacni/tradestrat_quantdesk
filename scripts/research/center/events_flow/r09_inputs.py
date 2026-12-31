"""events_flow-r09: the public side. For every Binance perpetual and midnight, series known at that
midnight.

Each input is turned into its rank among all perpetuals alive that day (-0.5 to 0.5), so that it
means the same in
every year and says nothing about the day itself. Age and size are kept apart (TRAITS): the learner
does not get them.

    python scripts/research/center/events_flow/r09_inputs.py       # writes inputs.parquet to the
    store
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
import r09_state as s

SPANS = (2, 3, 14, 60, 90, 180)
PATH = [f"r{k}" for k in (1, 7, 28)] + [f"r{k}" for k in SPANS]
TRAITS = ["age", "size"]
LEAVE = 0.05  # part of the open contracts renewed each day in the ledger input


def daily() -> dict[str, pd.DataFrame]:
    """Day tables (row: the midnight that ends the day), by contract."""
    at = s.midnights()
    hour = {f: s.hourly(f) for f in ("close", "quote", "buy", "funding")}
    out = {
        "close": pd.DataFrame({c: x.reshape(-1, 24)[:, -1] for c, x in hour["close"].items()}, at)
    }
    traded = {c: np.isfinite(x).reshape(-1, 24).any(1) for c, x in hour["close"].items()}
    for f in ("quote", "buy", "funding"):
        out[f] = pd.DataFrame(
            {
                c: np.where(traded[c], np.nansum(x.reshape(-1, 24), 1), np.nan)
                for c, x in hour[f].items()
            },
            at,
        )
    lr = {c: np.r_[np.nan, np.diff(np.log(x))] for c, x in hour["close"].items()}
    out["var"] = pd.DataFrame(
        {
            c: np.where(traded[c], np.nansum(x.reshape(-1, 24) ** 2, 1), np.nan)
            for c, x in lr.items()
        },
        at,
    )
    out["coins"] = pd.DataFrame(
        {
            c: np.where(
                traded[c],
                np.nansum((hour["quote"][c] / hour["close"][c]).reshape(-1, 24), 1),
                np.nan,
            )
            for c in lr
        },
        at,
    )
    names, sym = s.names("um_5"), s.symbols()
    for f in ("oi", "ls_all", "ls_top"):
        a, col = np.load(s.DEV / "um_5" / f"{f}.npy", mmap_mode="r"), {}
        for i, n in enumerate(names):
            x = np.array(a[i, 287::288], dtype=float)
            c = sym[n]
            col[c] = np.where(np.isnan(col[c]), x, col[c]) if c in col else x
        out[f] = pd.DataFrame(col, at).reindex(columns=out["close"].columns)
    return out


def ledger(
    price_in: np.ndarray, now: np.ndarray, oi: np.ndarray, leave: float = LEAVE
) -> np.ndarray:
    """Share of the open contracts opened above today's price, if each day a fixed part leaves at
    random and is
    replaced, and growth of the open contracts enters, both at the day's mean price. A fall lets all
    leave alike."""
    out = np.full(now.shape, np.nan)
    w = np.zeros(now.shape)
    for j in range(len(now)):
        with np.errstate(invalid="ignore", divide="ignore"):
            g = oi[j] / oi[j - 1] if j else np.full(now.shape[1], np.nan)
        known = np.isfinite(g) & (g > 0) & np.isfinite(price_in[j])
        grow = np.where(known, np.maximum(g - 1, 0), 0.0)
        new = np.where(known, (leave + grow) / (1 + grow), 0.0)
        w[: j + 1] *= 1 - new
        w[j] = np.where(known, new, 0.0)
        have = w[: j + 1].sum(0)
        with np.errstate(invalid="ignore"):
            under = (w[: j + 1] * (price_in[: j + 1] > now[j])).sum(0)
        out[j] = np.where(
            (have > 0.5) & np.isfinite(now[j]), under / np.where(have > 0, have, 1), np.nan
        )
    return out


def raw_inputs(t: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    p, q, lp = t["close"], t["quote"], np.log(t["close"])
    f: dict[str, pd.DataFrame] = {f"r{k}": lp - lp.shift(k) for k in (1, 7, 28, *SPANS)}
    roll = lambda x, n, how="mean": getattr(x.rolling(n, min_periods=max(2, int(0.8 * n))), how)()  # noqa: E731
    for k in (7, 28, 90, 180):
        f[f"below_high{k}"] = lp - roll(lp, k, "max")
    for k in (28, 90):
        f[f"above_low{k}"] = lp - roll(lp, k, "min")
        f[f"higher{k}"] = sum((lp.shift(j) > lp).astype(float) for j in range(1, k)).where(
            lp.shift(k - 1).notna()
        ) / (k - 1)
    for k in (7, 28, 90):
        f[f"over_mean{k}"] = lp - np.log(roll(q, k, "sum") / roll(t["coins"], k, "sum"))
    for hl in (2, 5, 20, 60):
        f[f"crude{hl}"] = s.crude(q, p, hl)
    f["swing7"], f["swing28"] = np.sqrt(roll(t["var"], 7)), np.sqrt(roll(t["var"], 28))
    f["swing_ratio"] = f["swing7"] / f["swing28"]
    f["best_day28"], f["worst_day28"] = roll(f["r1"], 28, "max"), roll(f["r1"], 28, "min")
    f["volume1_28"], f["volume7_90"] = q / roll(q, 28), roll(q, 7) / roll(q, 90)
    for k in (1, 7, 28):
        f[f"taker{k}"] = roll(t["buy"], k, "sum") / roll(q, k, "sum") if k > 1 else t["buy"] / q
        f[f"funding{k}"] = roll(t["funding"], k, "sum") if k > 1 else t["funding"]
        f[f"open{k}"] = np.log(t["oi"]) - np.log(t["oi"].shift(k))
    f["open_to_volume"] = t["oi"] * p / roll(q, 7)
    f["ledger"] = pd.DataFrame(
        ledger((q / t["coins"]).to_numpy(), p.to_numpy(), t["oi"].to_numpy()), p.index, p.columns
    )
    la, lt = np.log(t["ls_all"].where(t["ls_all"] > 0)), np.log(t["ls_top"].where(t["ls_top"] > 0))
    f["heads"], f["heads7"], f["heads28"] = la, la - la.shift(7), la - la.shift(28)
    f["top"], f["top7"] = lt, lt - lt.shift(7)
    f["age"] = p.notna().cumsum().astype(float)
    f["size"] = roll(q, 90)
    return f


def ranked(f: dict[str, pd.DataFrame], close: pd.DataFrame) -> pd.DataFrame:
    """Rank among the perpetuals alive that day with 28 days behind them; a missing input stands in
    the middle (0)."""
    alive = close.notna() & close.shift(28).notna()
    at = alive.stack()
    at = at[at].index.rename(["d", "coin"])
    out = {}
    for n, x in f.items():
        x = x.where(alive).replace([np.inf, -np.inf], np.nan)
        out[n] = (x.rank(axis=1, pct=True) - 0.5).stack().rename_axis(["d", "coin"]).reindex(at)
    return pd.DataFrame(out).fillna(0.0).astype("float32")


def main() -> None:
    warnings.simplefilter("ignore", RuntimeWarning)
    t = daily()
    f = raw_inputs(t)
    x = ranked(f, t["close"])
    s.OUT.mkdir(parents=True, exist_ok=True)
    x.to_parquet(s.OUT / "inputs.parquet")
    n = x.groupby("d").size()
    print(
        f"{x.shape[1] - len(TRAITS)} inputs and {len(TRAITS)} traits, coin-days {len(x):,}, "
        "coins a day by year:",
        n.groupby(n.index.year).median().to_dict(),
    )
    print("share of coin-days with an input missing (stands in the middle), by year")
    m = pd.DataFrame(
        {
            k: (x[k] == 0).groupby(x.index.get_level_values(0).year).mean()
            for k in ("r180", "open28", "heads", "ledger", "funding7")
        }
    )
    print(m.round(2).to_string())


if __name__ == "__main__":
    main()
