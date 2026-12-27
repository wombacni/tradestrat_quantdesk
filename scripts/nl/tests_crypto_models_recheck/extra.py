"""Recheck of crypto_models, step 5: what the 24-hour models add to simple signals, tails, own
alpha, and the finds of the search in the judging years.

    python scripts/nl/tests_crypto_models_recheck/extra.py <discoveries.csv of the run>
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from own import (
    BLOCK,
    MAP,
    WORK,
    Data,
    average,
    costs,
    fifth,
    flat,
    forecasts,
    hold,
    rank,
    readings,
    spread,
    verdict,
)
from probes import Day, both, cell, row_corr

sys.path.insert(0, str(MAP))
from prep import START, TABLES, table  # noqa: E402


def perp_state(x: Data, name: str, k) -> np.ndarray:
    """An hourly table of the perpetuals at the decisions ``k``, in the columns of spot."""
    coins = pd.read_csv(TABLES / "coins.csv", dtype=str, keep_default_na=False)
    spot = coins.loc[coins["market"] == "spot", "asset"].to_numpy()
    um = coins.loc[coins["market"] == "um", "asset"].to_numpy()
    from own import MAP_WORK
    v = np.load(MAP_WORK / f"um_{name}.npy", mmap_mode="r")
    at = x.t[k] - int((START["um"] - START["spot"]) / pd.Timedelta(hours=1))
    v = np.array(v[:, at]).T
    out = np.full((len(k), len(spot)), np.nan)
    for j, a in enumerate(spot):
        for i in np.flatnonzero(um == a):
            out[:, j] = np.where(np.isnan(out[:, j]), v[:, i], out[:, j])
    return out


def more_flat(z, d: Day, others: list) -> np.ndarray:
    """As ``flat``, with further ranks taken out."""
    y = rank(np.where(d.use, z, np.nan)) + 1e-6 * np.random.default_rng(3).random(z.shape)
    v, b = (np.nan_to_num(rank(np.where(d.use, q, np.nan))) for q in (d.vol, d.beta))
    r = [np.nan_to_num(rank(np.where(d.use, q, np.nan))) for q in others]
    out = np.full(z.shape, np.nan)
    for t in range(len(z)):
        k = np.isfinite(y[t])
        if k.sum() < 5 + len(r):
            continue
        a = np.column_stack([np.ones(k.sum()), v[t, k], v[t, k] ** 2, b[t, k],
                             *(q[t, k] for q in r)])
        out[t, k] = y[t, k] - a @ np.linalg.lstsq(a, y[t, k], rcond=None)[0]
    return out


def money(d: Day, held, slices: int = 1) -> tuple[np.ndarray, np.ndarray]:
    """(return before costs, after costs) of a daily book in equal parts."""
    w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
    gross = (w * np.nan_to_num(d.f)).sum(axis=1)
    return gross, gross - costs(held, d.f, d.hs, slices, d.day)[0]


def alpha(y: np.ndarray, xs: list, lags: int = 7) -> tuple[float, float]:
    """(alpha a day, its Newey-West t)."""
    a = np.column_stack([np.ones(len(y)), *xs])
    ok = np.isfinite(a).all(axis=1) & np.isfinite(y)
    a, y = a[ok], y[ok]
    w = np.linalg.lstsq(a, y, rcond=None)[0]
    u = a * (y - a @ w)[:, None]
    s = u.T @ u
    for j in range(1, lags + 1):
        g = u[j:].T @ u[:-j]
        s += (1 - j / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(a.T @ a)
    v = inv @ s @ inv
    return float(w[0]), float(w[0] / np.sqrt(v[0, 0]))


def finds(path: str) -> pd.DataFrame:
    """Six of the ten finds of the search again, in the judging years, from the hourly tables."""
    run = pd.read_csv(path).set_index("name")
    x = Data()
    d = Day(x)
    keep = np.asarray(d.time >= pd.Timestamp("2023-01-01"))
    rows = x.t[d.k]
    names = ("ret_4h", "largest_bar_24h", "largest_bar_168h", "illiquidity_24h", "illiquidity_168h",
             "top_volume_168h")
    got = {n: np.full(d.use.shape, np.nan) for n in names}
    for j in np.flatnonzero(d.use[keep].any(axis=0)):
        c, q, hi, lo, n = (np.array(table("spot", k)[j]).astype(float) for k in (
            "close", "quote", "high", "low", "trades"))
        on = n > 0
        level = pd.Series(np.where(on, c, np.nan)).ffill(limit=120)
        got["ret_4h"][:, j] = (level / level.shift(4) - 1).to_numpy()[rows]
        r = np.abs(np.log(level / level.shift(1)).where(on, 0.0).fillna(0.0))
        vol = pd.Series(np.nan_to_num(q))
        for m in (24, 168):
            total = r.rolling(m).sum()
            got[f"largest_bar_{m}h"][:, j] = (r.rolling(m).max() / total).to_numpy()[rows]
            got[f"illiquidity_{m}h"][:, j] = (total / vol.rolling(m).sum()).to_numpy()[rows]
        for t in np.flatnonzero(keep & d.use[:, j]):
            s = slice(rows[t] - 167, rows[t] + 1)
            h, w, v, o = hi[s], lo[s], np.nan_to_num(q[s]), on[s]
            top, low = h[o].max(), w[o].min()
            if top <= low:
                continue
            line = top - 0.2 * (top - low)
            with np.errstate(all="ignore"):
                part = np.where(h > w, (h - np.maximum(w, line)) / (h - w), h >= line)
            got["top_volume_168h"][t, j] = (np.clip(part, 0, 1) * v)[o].sum() / v[o].sum()
    out = []
    zero_fee = np.asarray((d.time >= pd.Timestamp("2022-07-08"))
                          & (d.time < pd.Timestamp("2023-03-23")))
    for n in names:
        z = np.where(d.use, got[n], np.nan)
        if n != "ret_4h" and "bar" not in n:                  # Bitcoin's volume says nothing then
            z[zero_fee, int(x.d["btc"])] = np.nan
        r, way = run.loc[f"{n} 24h"], int(run.loc[f"{n} 24h", "direction"])
        s = way * spread(flat(z, d.vol, d.beta, d.use), d.e["eb"])[keep]
        v = verdict(s, d.time[keep], "week")
        out.append({"find": n, "expected": way, "run_bp": r["estimate"] * 1e4, "run_p": r["p"],
                    "own_bp": way * v["estimate"] * 1e4, "own_p": v["p"]})
    return pd.DataFrame(out)


def main() -> None:
    x = Data()
    d = Day(x)
    z = {m: v[d.k][:, :, 1] for m, v in forecasts(x, "monthly").items()}
    k, use = d.k, d.use
    fund, accounts, top = (perp_state(x, n, k) for n in ("fund72", "ls_all", "ls_top"))
    with np.errstate(all="ignore"):
        ratio = top / accounts
    simple = {"low funding (3 days)": -fund, "few accounts long": -accounts,
              "top traders over all": ratio, "bought less sold (24 h)": x["imb24"][k],
              "fell in 24 h": -x["past24"][k], "strong over 28 days": x["past672"][k]}
    held = {n: d.held(np.where(use, v, np.nan)) for n, v in simple.items()}
    parts = [np.nan_to_num(rank(np.where(use, v, np.nan))) for n, v in simple.items()
             if n in ("low funding (3 days)", "few accounts long", "top traders over all")]
    simple["mean of the first three"] = np.where(use, np.mean(parts, axis=0), np.nan)
    held["mean of the first three"] = d.held(simple["mean of the first three"])
    rows = []
    for n, v in simple.items():
        v = np.where(use, v, np.nan)
        s = spread(flat(v, d.vol, d.beta, use), d.e["eb"])
        rows.append({"signal": n, "neutral spread": cell(verdict(s, d.time, "week")),
                     "before costs": f"{np.nanmean(average(d.e['e1'], held[n])) * 1e4:.1f}",
                     "book: class / net of beta": both(d, d.net(held[n])),
                     **{f"goes with {m}": f"{row_corr(v, z[m], use):.2f}" for m in z}})
    t = pd.DataFrame(rows).set_index("signal")
    t.to_csv(WORK / "simple.csv")
    print(t.to_string())
    out = {}
    first = [v for n, v in simple.items() if n != "mean of the first three"]
    cut = np.array(d.f)                                       # every coin alike, best and worst 1%
    v = np.where(use, d.f, np.nan)
    low, high = np.nanquantile(v, 0.01, axis=1), np.nanquantile(v, 0.99, axis=1)
    cut = np.clip(cut, low[:, None], high[:, None])
    all_low, all_high = np.nanquantile(v, [0.005, 0.995])
    cut2 = np.clip(d.f, all_low, all_high)
    # own versions of the four simple books the plan names, one decision a day
    winners = hold(np.where(use, x["past672"][k], np.nan), use, 7, d.day)
    up = use & (x["past672"][k] > 0)
    share = up.sum(axis=1) / np.maximum(use.sum(axis=1), 1)
    names = pd.Series(x.names).str.split("/").str[1].to_numpy()
    up[:, np.isin(names, ["BTC", "ETH"])] = False
    losers = fifth(np.where(use, x["past24"][k], np.nan)) == 0
    four = {"all": (use & np.isfinite(d.f), 1), "trend": (up, 1), "losers": (losers, 1),
            "winners": (winners, 7)}
    four = {n: np.array(money(d, h, s)) * (share if n == "trend" else 1) for n, (h, s) in
            four.items()}
    btc = np.nan_to_num(d.f[:, int(x.d["btc"])])
    for m in z:
        h = d.held(z[m])
        g, n = money(d, h)
        s = d.net(h)
        a, b = alpha(g, [v[0] for v in four.values()]), alpha(n, [v[1] for v in four.values()])
        c = alpha(n, [four["all"][0], btc])
        e = alpha(s["e1"], [money(d, held[q])[1] - four["all"][0] for q in (
            "low funding (3 days)", "few accounts long", "top traders over all", "fell in 24 h")])
        e_cut, e_cut2 = (readings(q, use, d.cls, d.beta) for q in (cut, cut2))
        out[m] = {
            "returns of all coins cut at the day's best and worst 1%": both(d, d.net(h, e=e_cut)),
            f"returns of all coins cut at {all_low * 100:.0f}% and +{all_high * 100:.0f}%":
                both(d, d.net(h, e=e_cut2)),
            "alpha on four simple books, before costs, bp (t)": f"{a[0] * 1e4:.1f} ({a[1]:.2f})",
            "alpha on four simple books, after costs, bp (t)": f"{b[0] * 1e4:.1f} ({b[1]:.2f})",
            "alpha on all coins and Bitcoin, bp (t)": f"{c[0] * 1e4:.1f} ({c[1]:.2f})",
            "alpha of the gain on the map's four signals, bp (t)": f"{e[0] * 1e4:.1f} ({e[1]:.2f})",
            "neutral spread without the six simple signals": cell(verdict(spread(more_flat(
                z[m], d, first), d.e["eb"]), d.time, "week"))}
        for q, word in ((slice(0, 365), "2022"), (slice(365, None), "2023 and 2024")):
            b = alpha(n[q], [v[1][q] for v in four.values()])
            out[m][f"the same after costs, {word}"] = f"{b[0] * 1e4:.1f} ({b[1]:.2f})"
    t = pd.DataFrame(out)
    t.to_csv(WORK / "adds.csv")
    print(t.to_string())
    f = finds(sys.argv[1])
    f.round(4).to_csv(WORK / "search.csv", index=False)
    print(f.round(4).to_string())
    assert BLOCK["week"] == 4


if __name__ == "__main__":
    main()
