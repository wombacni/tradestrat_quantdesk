# ruff: noqa: E501
"""Numbers for the two plans of crypto-r02: cases, costs in the hour of the fill, depth, scatter of the traded form. Days to the end of 2024.

Every outcome is centred within its year and kind before anything is measured; no mean, sign or share of an outcome is printed.
"""

from __future__ import annotations

import os
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "src")]
from crypto_base import tables  # noqa: E402
from crypto_base.world import day_of, universe  # noqa: E402
from tests_crypto_map.measure import once  # noqa: E402
from tests_crypto_map.middle_long import climax_marks  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
DEPTH = STORE / "ext/crypto_archive/reduced/data/futures/um/daily/bookDepth"
FEE, BASKET, MIN_DAY = 5e-4, 10, 1e7


def basket_rows(b, rows: np.ndarray) -> dict[int, np.ndarray]:
    """For each decision row the ten most traded perpetuals: 30 ended days with trades each, 60 days old, by median dollar volume."""
    per = 24
    n = len(b.times) // per
    q = np.nansum(b.quote[: n * per].reshape(n, per, -1), axis=1)
    age = np.cumsum(q > 0, axis=0)
    med = pd.DataFrame(q).rolling(30, min_periods=30).median().to_numpy()
    out = {}
    for r in np.unique(rows):
        d = (r + 1) // per - 1
        x = np.where((age[d] >= 60) & (q[d] > 0), med[d], -1.0)
        out[int(r)] = np.argsort(-x, kind="stable")[:BASKET]
    return out


def outcome(b, r: int, j: int, hold: int, top: np.ndarray, stop: float | None, hedge: bool = True) -> float:
    """Net result of one case as a share of the short stake. Fill one bar after the signal row, exit ``hold`` bars later."""
    a = r + 1
    if a + hold >= len(b.times) or not np.isfinite(b.close[a, j]):
        return np.nan
    p = pd.Series(b.close[a: a + hold + 1, j].astype(float)).ffill().to_numpy() / float(b.close[a, j])
    h = np.nan_to_num(b.high[a: a + hold + 1, j].astype(float) / float(b.close[a, j]), nan=0.0)
    f = np.cumsum(np.nan_to_num(b.funding[a: a + hold + 1, j].astype(float)) * p)
    f -= f[0]
    end, paid = hold, None
    for lim in (stop, 0.9):
        if lim is None:
            continue
        hit = np.flatnonzero(h[1: end + 1] >= 1 + lim)
        if len(hit):
            end = int(hit[0]) + 1
            paid = max(p[end], 1 + lim)
    x = 1 - min(paid if paid is not None else p[end], 2.0) + f[end]
    side = np.nanmax([b.hs[r, j], 1e-4])
    x -= 2 * (FEE + side)
    if hedge:
        k = top[top != j]
        g = pd.DataFrame(b.close[a: a + end + 1, k].astype(float)).ffill().to_numpy()
        ff = np.nansum(b.funding[a + 1: a + end + 1, k], axis=0)
        x += float(np.nanmean(g[-1] / g[0] - 1 - ff)) - 2 * (FEE + 1e-4)
    return x


def centred(x: pd.Series, by: list) -> pd.Series:
    return x - x.groupby(by).transform("mean")


def describe(name: str, d: pd.DataFrame, col: str) -> None:
    x = d.dropna(subset=[col])
    e = x[col].std() / len(x) ** 0.5
    w = float((x.groupby(x.t.dt.to_period("W"))[col].sum() ** 2).sum() ** 0.5 / len(x))
    print(f"  {name:46s} n {len(x):5d}  deviation {x[col].std():6.1%}  error alone {e:.2%}, by week {w:.2%}")


def main() -> None:
    w = tables.load(pd.Timestamp("2024-12-31"), fine=False, trim=False)
    b, u = w.um, universe(w)["um"]
    t = pd.DatetimeIndex(b.times)
    c = tables.coin_table()
    spot = pd.to_datetime(c[c.market == "spot"]["first"]).groupby(c[c.market == "spot"]["asset"]).min()
    n = len(t) // 24
    q = np.nansum(b.quote[: n * 24].reshape(n, 24, -1), axis=1)
    fine = tables.Fine(b) if (tables.folder() / "um_5").exists() else None

    # --- new perpetuals
    new = []
    for j in range(b.n):
        if (b.continued is not None and b.continued[j]) or b.first[j] <= 24 * 60 or b.first[j] >= len(t):
            continue
        day = (b.first[j] + 23) // 24                         # first day all of whose 24 bars exist
        if day >= n or q[day, j] < MIN_DAY:
            continue
        s = spot.get(w.assets[b.asset[j]], pd.NaT)
        known = pd.notna(s) and (t[b.first[j]] - s).days > 30
        new.append((day * 24 + 23, j, "known" if known else "new"))
    N = pd.DataFrame(new, columns=["r", "j", "kind"])
    for shift, nm in ((0, "new"), (28, "placebo")):
        N[f"r_{nm}"] = N.r + shift * 24
    top = basket_rows(b, N.r.to_numpy())
    N["t"] = t[N.r]
    N = N[(N.t >= "2021-01-01") & (N.r + 170 < len(t))].copy()
    N["y"] = N.t.dt.year
    print("NEW PERPETUALS by year and kind\n", pd.crosstab(N.y, N.kind).to_string())
    for col, kw in (("hedged", {}), ("plain", {"hedge": False})):
        N[col] = [outcome(b, r, j, 168, top[r], None, **kw) for r, j in zip(N.r, N.j, strict=True)]
    top2 = basket_rows(b, N.r_placebo[N.r_placebo < len(t)].to_numpy())
    N["placebo"] = [outcome(b, r, j, 168, top2[r], None) if r < len(t) else np.nan for r, j in zip(N.r_placebo, N.j, strict=True)]
    N["less_placebo"] = N.hedged - N.placebo
    for col in ("hedged", "plain", "placebo", "less_placebo"):
        N[col] = centred(N[col], [N.y, N.kind])
        for k in ("all", "known", "new"):
            describe(f"{col}, {k}", N if k == "all" else N[N.kind == k], col)
    d = N[N.y >= 2023]
    # second comparison: a coin at least 60 days old with a like day (dollars within a factor of two, move within five points) at most 45 days away
    n = len(t) // 24
    cl = b.close[23::24][:n].astype(float)
    op = b.open[::24][:n].astype(float)
    mv = cl / op - 1
    age = np.cumsum(q > 0, axis=0)
    took, found = set(), []
    for r, j in zip(N.r, N.j, strict=True):
        dd = (r + 1) // 24 - 1
        lo, hi = max(dd - 45, 0), min(dd + 45, n - 9)
        with np.errstate(all="ignore"):
            far = np.abs(np.log(q[lo: hi + 1] / q[dd, j])) / np.log(2) + np.abs(mv[lo: hi + 1] - mv[dd, j]) / 0.05
            good = (age[lo: hi + 1] >= 60) & (np.abs(np.log(q[lo: hi + 1] / q[dd, j])) <= np.log(2)) & (np.abs(mv[lo: hi + 1] - mv[dd, j]) <= 0.05)
        far = np.where(good, far, np.inf)
        for flat in np.argsort(far, axis=None)[:40]:
            x, k = np.unravel_index(flat, far.shape)
            if not np.isfinite(far[x, k]) or (x + lo, k) in took:
                continue
            took.add((x + lo, k))
            found.append((r, j, (x + lo) * 24 + 23, k))
            break
    print("second comparison: a like day of an old coin found for", len(found), "of", len(N), "| the first full day's dollars, median", f"{np.median([q[(r + 1) // 24 - 1, j] for r, j in zip(N.r, N.j, strict=True)]):,.0f}")
    describe("hedged, all, 2023 and 2024", d, "hedged")

    # --- climax
    v = day_of(np.arange(len(t)), 60)
    ok = np.zeros(b.close.shape, bool)
    ok[v >= 0] = u.eligible[v[v >= 0]]
    r1 = np.full(b.close.shape, np.nan)
    r1[1:] = b.close[1:] / b.close[:-1] - 1
    btc = b.col(w.code("BTC"))
    dead = (t >= "2022-07-08") & (t <= "2023-03-22")
    with np.errstate(all="ignore"):
        hit, _, _ = climax_marks(r1, u.usual_hour[np.clip(v, 0, None)], b.quote, u.median_hour[np.clip(v, 0, None)], b.buy / b.quote, "buying")
    hit &= ok
    hit[dead, btc] = False
    r, k = once(hit, 72)
    C = pd.DataFrame({"r": r, "j": k, "t": t[r]})
    C = C[(C.t >= "2021-01-01") & (C.r + 74 < len(t))].copy()
    C["y"] = C.t.dt.year
    top = basket_rows(b, C.r.to_numpy())
    print("\nCLIMAX by year", C.y.value_counts().sort_index().to_dict())
    for col, kw in (("stop 25%, hedged", {}), ("stop 25%, plain", {"hedge": False})):
        C[col] = centred(pd.Series([outcome(b, a, j, 72, top[a], 0.25, **kw) for a, j in zip(C.r, C.j, strict=True)], C.index), [C.y])
        describe(col, C, col)
    # at most so many new cases a week or a day, first come first served
    C = C.sort_values(["r", "j"])
    C["in_week"] = C.groupby(C.t.dt.to_period("W")).cumcount()
    C["in_day"] = C.groupby(C.t.dt.normalize()).cumcount()
    for nm, m in (("first 10 a week", C.in_week < 10), ("first 2 a day", C.in_day < 2), ("first 3 a day", C.in_day < 3)):
        describe(nm, C[m], "stop 25%, hedged")
        print("     by year", C[m].y.value_counts().sort_index().to_dict())
    wk = C.groupby(C.t.dt.to_period("W")).size()
    print("  cases a week: median", wk.median(), "95 of 100", wk.quantile(.95), "| weights of the map (at most ten a week):", int(np.minimum(wk, 10).sum()), "of", int(wk.sum()))

    # --- the spread in the hour of the fill, from 5-minute bars, and the depth there
    for nm, d in (("new perpetuals", N), ("climax", C)):
        a = d.r.to_numpy() + 1
        hs = np.array([b.hs[x, j] for x, j in zip(a, d.j, strict=True)])
        now = np.full(len(d), np.nan)
        if fine is not None and "gap" in fine.tables:
            col = {int(x): i for i, x in enumerate(fine.cols)}
            g = fine.tables["gap"]
            for i, (x, j) in enumerate(zip(a, d.j, strict=True)):
                if int(j) in col:
                    z = np.asarray(g[fine.at[col[int(j)]], x * 12: x * 12 + 12], dtype=float)
                    if np.isfinite(z).any():
                        now[i] = np.nanmean(np.abs(z)) / 1.0
        for lab, z in (("charged half-spread at the fill", hs), ("gap of the hour of the fill (mean of twelve 5-minute bars)", now)):
            z = z[np.isfinite(z)] * 1e4
            print(f"{nm}, {lab}: n {len(z)}, median {np.median(z):.1f}, mean {z.mean():.1f}, 95 of 100 {np.quantile(z, .95):.1f} bp" if len(z) else f"{nm}, {lab}: none")
        got = []
        for x, j in zip(a, d.j, strict=True):
            sym = b.names[j].split("/")[0]
            f = DEPTH / sym / f"{sym}-bookDepth-{t[x] - pd.Timedelta(minutes=1):%Y-%m-%d}.parquet"
            if t[x].year < 2025 and f.exists():
                z = pd.read_parquet(f)
                z = z[(z.percentage == -1) & (z.bar_end <= t[x])]
                if len(z):
                    got.append(float(z.iloc[-1].notional))
        got = np.array(got)
        if len(got):
            print(f"{nm}: buyers' orders within 1% of the price at the fill, {len(got)} of {len(d)} cases with a stored book: 5 of 100 {np.quantile(got, .05):,.0f}, median {np.median(got):,.0f} dollars, least {got.min():,.0f}")
        else:
            print(f"{nm}: no case with a stored book")
    if len(sys.argv) > 1:
        pickle.dump({"new": N, "climax": C}, open(sys.argv[1], "wb"))


if __name__ == "__main__":
    main()
