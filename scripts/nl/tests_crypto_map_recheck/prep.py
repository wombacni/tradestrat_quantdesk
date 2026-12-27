"""Independent check of crypto_map, step 1: from the development tables to small tables.

Own code: nothing of ``crypto_base`` or ``tests_crypto_map`` is imported. It reads the hourly
development tables (they end on 31 December 2024) one coin at a time, memory-mapped, and writes
what the checks need to a working folder outside the repository.

    export QUANTDESK_STORE=<main checkout>/data/store RECHECK_WORK=<folder>
    python scripts/nl/tests_crypto_map_recheck/prep.py

Times: row t of an hourly table is the hour that ended at start + (t + 1) hours; day d ends with
hour 24 d + 23. Signals use rows up to t. An order is filled at the open of hour t + 2.
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

TABLES = Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / "crypto_base" / "dev"
WORK = Path(os.environ["RECHECK_WORK"])
START = {"spot": pd.Timestamp("2017-08-01"), "um": pd.Timestamp("2020-01-01")}
FEE, HOLE = 0.0010, 120
# Token swaps under an unchanged symbol, after a halt of about four days: the hour in which trading
# came back, and new price units per old one (the power of ten next to the jump in the tables).
# RECHECK_SWAPS=adjusted turns the earlier prices into the new units; without it they stay as the
# run read them; =dropped leaves the five coins out.
SWAPS = {
    "DREPUSDT/DREP/0": 100.0,
    "BTCSTUSDT/BTCST/0": 0.1,
    "SUNUSDT/SUN/0": 0.001,
    "COCOSUSDT/COCOS/0": 1000.0,
    "QUICKUSDT/QUICK/0": 0.001,
}
MODE = os.environ.get("RECHECK_SWAPS", "as_run")
HOLDS = (24, 72)


def table(market: str, name: str):
    return np.load(TABLES / f"{market}_60" / f"{name}.npy", mmap_mode="r")


def carried(close: np.ndarray, traded: np.ndarray) -> np.ndarray:
    """Last traded close, at most five days old."""
    at = np.maximum.accumulate(np.where(traded, np.arange(len(close)), -1))
    out = np.where(at >= 0, close[np.maximum(at, 0)], np.nan)
    out[np.arange(len(close)) - at > HOLE] = np.nan
    return out


def change(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full(len(x), np.nan)
    out[n:] = x[n:] / x[:-n] - 1
    return out


def summed(x: np.ndarray, n: int) -> np.ndarray:
    c = np.r_[0.0, np.cumsum(x, dtype=float)]
    out = np.full(len(x), np.nan)
    out[n - 1 :] = c[n:] - c[:-n]
    return out


def due(
    price: np.ndarray, traded: np.ndarray, close: np.ndarray, hs: np.ndarray, over: bool, wait: int
) -> tuple[np.ndarray, np.ndarray]:
    """(price an order due in bar t gets, whether an entry finds a trade within ``wait`` bars)."""
    n = len(price)
    after = np.where(traded, np.arange(n), n)
    after = np.minimum.accumulate(after[::-1])[::-1]
    none = after == n
    got = np.where(none, np.nan, price[np.minimum(after, n - 1)]).astype(float)
    if over and traded.any():
        last = np.flatnonzero(traded)[-1]
        got[none] = close[last] * (1 - 3 * (FEE + np.nan_to_num(hs[last])))
    return got, ~none & (after - np.arange(n) <= wait)


def outcome(got, good, paid, hold: int, delay: int) -> np.ndarray:
    """Return from the fill ``delay`` bars after the signal to the fill ``hold`` later, less the
    funding paid between them. The last row stays inside the tables."""
    n, out = len(got), np.full(len(got), np.nan)
    m = n - delay - hold
    a, b = np.arange(m) + delay, np.arange(m) + delay + hold
    f = got[b] / got[a] - 1
    if paid is not None:
        f = f - (paid[b - 1] - paid[a - 1])
    out[:m] = np.where(good[a], f, np.nan)
    return out


def adjusted(o: np.ndarray, c: np.ndarray, on: np.ndarray, factor: float) -> None:
    """Prices before the swap in the units after it. The swap is the trade after a halt of more than
    90 hours at which the price moved most."""
    k = np.flatnonzero(on)
    jump = np.where(np.diff(k) > 90, np.abs(np.log(c[k[1:]] / c[k[:-1]])), 0.0)
    back = k[1:][np.argmax(jump)]
    if not 0.3 < c[back] / c[k[k < back][-1]] / factor < 3:
        raise ValueError("no such swap in the table")
    o[:back] *= factor
    c[:back] *= factor


def rank_correlation(quote: np.ndarray, size: np.ndarray) -> float:
    a, b = pd.Series(quote).rank().to_numpy(), pd.Series(size).rank().to_numpy()
    return float(np.corrcoef(a, b)[0, 1])


def one_market(m: str, coins: pd.DataFrame) -> dict:
    n, hours = len(coins), table(m, "close").shape[1]
    days = hours // 24
    daily = {
        k: np.full((days, n), np.nan, np.float32)
        for k in (
            "close",
            "level",
            "quote",
            "trades",
            "hs",
            "funding",
            "sigma",
            "usual_day",
            "imb",
            "usual_hour",
            "median_hour",
            "corr",
            "median30",
            "fill",
            "fill_ok",
            "open",
            "high",
        )
    }
    flags = {k: np.zeros((days, n), bool) for k in ("pre", "traded", "over")}
    hourly = {
        k: np.lib.format.open_memmap(WORK / f"{m}_{k}.npy", "w+", np.float32, (hours, n))
        for k in (
            "f24",
            "f72",
            "g24",
            "g72",
            "p24",
            "p72",
            "past24",
            "past1",
            "q24",
            "quote",
            "share",
            "hs",
            "imb24",
            "fund72",
        )
    }
    four = np.full((hours // 4, n), np.nan, np.float32)
    for j in range(n):
        o, c, q, b, k, hs = (
            np.array(table(m, x)[j]) for x in ("open", "close", "quote", "buy", "trades", "hs")
        )
        fund = np.nan_to_num(np.array(table(m, "funding")[j])) if m == "um" else None
        on = k > 0
        swap = SWAPS.get(coins["coin"][j]) if m == "spot" and MODE != "as_run" else None
        if not on.any() or (swap and MODE == "dropped"):
            continue
        if swap:
            adjusted(o, c, on, swap)
        last = np.flatnonzero(on)[-1]
        over = last < hours - 1 - HOLE
        level = carried(c, on)
        got, good = due(o, on, c, hs, over, 24)
        paid = None if fund is None else np.cumsum(fund, dtype=float)
        for h in HOLDS:
            hourly[f"f{h}"][:, j] = outcome(got, good, paid, h, 2)
            hourly[f"g{h}"][:, j] = outcome(got, good, paid, h, 3)
            hourly[f"p{h}"][:, j] = outcome(got, good, None, h, 2)
        q, b = np.nan_to_num(q), np.nan_to_num(b)
        r1 = change(level, 1)
        q24, b24 = summed(q, 24), summed(b, 24)
        with np.errstate(all="ignore"):
            for name, x in (
                ("past24", change(level, 24)),
                ("past1", r1),
                ("q24", q24),
                ("quote", q),
                ("share", b / q),
                ("hs", hs),
                ("imb24", 2 * b24 / q24 - 1),
                ("fund72", summed(fund, 72) if m == "um" else np.nan),
            ):
                hourly[name][:, j] = x
        four[:, j] = change(level[3::4], 1)
        # days
        t = on.reshape(days, 24)
        some = t.any(axis=1)
        end = 23 - np.argmax(t[:, ::-1], axis=1)
        dc = np.where(some, c.reshape(days, 24)[np.arange(days), end], np.nan)
        dq, dk = q.reshape(days, 24).sum(axis=1), k.reshape(days, 24).sum(axis=1)
        dl = pd.Series(dc).ffill(limit=5).to_numpy()
        dr = change(dl, 1)
        s = pd.Series
        med_q = s(dq).rolling(30).median().to_numpy()
        silent = summed((~on).astype(float), 720)[23::24]
        ok = (summed(some.astype(float), 30) == 30) & on[23::24] & (med_q >= 5e6)
        ok &= (silent <= 14.4) & (s(dk).rolling(30).median().to_numpy() >= 5000)
        size, ahead = np.nan_to_num(np.abs(r1)), daily["corr"]
        for d in np.flatnonzero(ok):
            w = slice(24 * d + 24 - 720, 24 * d + 24)
            ahead[d, j] = rank_correlation(q[w], size[w])
            daily["usual_hour"][d, j] = 1.4826 * np.median(size[w])
            daily["median_hour"][d, j] = np.median(q[w])
        dhs = hs[23::24]
        fill, fine = due(dc, some, dc, dhs, over, 1)
        do = np.where(some, o.reshape(days, 24)[np.arange(days), np.argmax(t, axis=1)], np.nan)
        db = b.reshape(days, 24).sum(axis=1)
        with np.errstate(all="ignore"):
            imb = 2 * db / dq - 1
        for name, x in (
            ("close", dc),
            ("level", dl),
            ("quote", dq),
            ("trades", dk),
            ("hs", dhs),
            ("sigma", s(dr).rolling(30).std().to_numpy() * np.sqrt(365)),
            ("usual_day", 1.4826 * s(np.abs(dr)).rolling(30).median().to_numpy()),
            ("imb", imb),
            ("median30", med_q),
            ("fill", fill),
            ("fill_ok", fine),
            ("open", do),
        ):
            daily[name][:, j] = x
        if fund is not None:
            daily["funding"][:, j] = fund.reshape(days, 24).sum(axis=1)
        flags["pre"][:, j], flags["traded"][:, j] = ok, some
        flags["over"][:, j] = over & (np.arange(days) > last // 24)
    for x in hourly.values():
        x.flush()
    still = np.array(np.load(TABLES / f"{m}_5" / "still.npy", mmap_mode="r")).astype(bool)
    return daily | flags | {"four": four, "outage": still.reshape(-1, 12).any(axis=1)}


def fine_table(m: str, name: str, coins: pd.DataFrame) -> None:
    """A 5-minute state (ratios) at the end of every hour."""
    import json

    names = json.loads((TABLES / f"{m}_5" / "done.json").read_text())["names"]
    at = {c: j for j, c in enumerate(coins["coin"])}
    x = np.load(TABLES / f"{m}_5" / f"{name}.npy", mmap_mode="r")
    out = np.full((x.shape[1] // 12, len(coins)), np.nan, np.float32)
    for i, c in enumerate(names):
        if c in at:
            out[:, at[c]] = np.array(x[i, 11::12])
    np.save(WORK / f"{m}_{name}.npy", out)


def slopes(y: np.ndarray, x: np.ndarray, days: int) -> np.ndarray:
    """Slope on x over the last 360 four-hour returns at each midnight, cut to 0..3 and drawn a
    quarter of the way to 1; 1 with fewer than 120 values."""
    ok = np.isfinite(y) & np.isfinite(x)[:, None]
    xx = np.where(ok, np.nan_to_num(x)[:, None], 0.0)
    yy = np.where(ok, np.nan_to_num(y), 0.0).astype(float)
    n = pd.DataFrame(ok.astype(float)).rolling(360, min_periods=1).sum().to_numpy()[5::6]

    def w(v):
        c = np.vstack([np.zeros((1, v.shape[1])), np.cumsum(v, axis=0)])
        e = np.arange(days) * 6 + 6
        return c[e] - c[np.maximum(e - 360, 0)]

    with np.errstate(all="ignore"):
        cov = w(xx * yy) / n - w(xx) * w(yy) / n**2
        var = w(xx * xx) / n - (w(xx) / n) ** 2
        b = cov / var
    b = np.clip(np.where((n >= 120) & np.isfinite(b), b, 1.0), 0, 3)
    return (0.75 * b + 0.25).astype(np.float32)


def universe(got: dict, coins: pd.DataFrame) -> None:
    """Size classes over both markets, the volume filters, eligibility, betas."""
    assets = sorted(coins["asset"].unique())
    size = len(got["spot"]["quote"])
    total, some, above = (np.zeros((size, len(assets)), t) for t in (float, bool, bool))
    code = {}
    for m, g in got.items():
        code[m] = np.array([assets.index(a) for a in coins.loc[coins["market"] == m, "asset"]])
        off = size - len(g["quote"])
        for j, a in enumerate(code[m]):
            total[off:, a] += np.nan_to_num(g["quote"][:, j])
            some[off:, a] |= g["traded"][:, j]
            above[off:, a] |= g["pre"][:, j]
    med = pd.DataFrame(np.where(some, total, np.nan)).rolling(90, min_periods=30).median()
    rank = med.where(above).rank(axis=1, ascending=False, method="first").to_numpy()
    cls = np.where(np.isnan(rank), -1, np.where(rank <= 20, 0, np.where(rank <= 60, 1, 2)))
    for m, g in got.items():
        mine = np.where(g["pre"], cls[size - len(g["quote"]) :][:, code[m]], -1)
        with np.errstate(all="ignore"):
            per = (
                pd.DataFrame(np.where(g["trades"] > 0, g["quote"] / g["trades"], np.nan))
                .rolling(30)
                .median()
                .to_numpy()
            )
        small = np.where(mine == 2, per, np.nan)
        mid = pd.DataFrame(small).median(axis=1).to_numpy()[:, None]
        with np.errstate(all="ignore"):
            odd = (g["corr"] < 0.10) | (small / mid > 5) | (small / mid < 0.2)
        use = g["pre"] & ~odd
        days = len(use)
        before = np.vstack([np.zeros((1, use.shape[1]), bool), use[:-1]]).repeat(6, axis=0)
        r4 = np.where(before, g["four"], np.nan)
        count = np.isfinite(r4).sum(axis=1)
        market = np.where(count > 0, np.nansum(r4, axis=1) / np.maximum(count, 1), np.nan)
        names = coins.loc[coins["market"] == m, "asset"].to_numpy()
        pick = np.flatnonzero(names == "BTC")
        btc = int(pick[np.argmax(g["traded"][:, pick].sum(axis=0))])
        g |= {
            "use": use,
            "cls": mine.astype(np.int8),
            "beta": slopes(g["four"], market, days),
            "beta_btc": slopes(g["four"], g["four"][:, btc].copy(), days),
            "btc": btc,
            "names": names.astype(str),
        }
        np.savez(WORK / f"{m}_days.npz", **g)


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    coins = pd.read_csv(TABLES / "coins.csv", dtype=str, keep_default_na=False)
    got = {}
    for m in ("spot", "um"):
        mine = coins[coins["market"] == m].reset_index(drop=True)
        got[m] = one_market(m, mine)
        print(m, "coins done", flush=True)
    for name in ("ls_all", "ls_top"):
        fine_table("um", name, coins[coins["market"] == "um"].reset_index(drop=True))
    universe(got, coins)
    for m, g in got.items():
        year = (START[m] + pd.to_timedelta(np.arange(len(g["use"])), "D")).year
        print(m, pd.Series(g["use"].sum(axis=1)).groupby(year).mean().round(1).to_dict())


if __name__ == "__main__":
    main()
