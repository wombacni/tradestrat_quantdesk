# ruff: noqa: E501
"""Plan `cr_new_perp_short`: the tables of 2021 to 2024 beside the desk's own (nl_results/crypto_base/dev). Prints counts and nothing else: no price, no return, no
direction, not even how often a short was closed by force. Nothing is kept. `outcome` is not called here, and a test holds that."""

from __future__ import annotations

import time
from collections import Counter

import numpy as np
import pandas as pd
from build import arch, tables
from cases import (
    FIVE_DAYS,
    HOLD,
    LEAST_DAYS,
    LEAST_USD,
    MEDIAN_DAYS,
    TEN,
    WITHIN,
    Market,
    find,
    period,
    store,
)

DESK_T0 = pd.Timestamp("2020-01-01")


def same(a: np.ndarray, b: np.ndarray, tol: float = 1e-6) -> str:
    """How many numbers stand in both, how many differ, how many stand in one only."""
    p, q = np.isfinite(a), np.isfinite(b)
    m = p & q
    bad = np.abs(a[m] - b[m]) > tol * np.maximum(np.abs(b[m]), 1e-12)
    return f"in both {int(m.sum()):,}, different {int(bad.sum()):,}, only here {int((p & ~q).sum()):,}, only at the desk {int((~p & q).sum()):,}"


def desk(M: Market) -> tuple[dict[str, np.ndarray], dict[str, list[int]]]:
    """The desk's hourly tables on our columns and rows; the pieces of a contract that the desk splits are put together."""
    dev = store() / "nl_results/crypto_base/dev"
    c = pd.read_csv(dev / "coins.csv", keep_default_na=False)
    um = c[c.market == "um"].reset_index(drop=True)
    of = um.groupby("symbol").groups
    off = int((M.t0 - DESK_T0) / pd.Timedelta(hours=1))
    raw = {k: np.load(dev / f"um_60/{k}.npy", mmap_mode="r") for k in ("trades", "close", "quote", "funding")}
    X = {k: np.full((M.T, M.N), np.nan) for k in ("close", "quote", "funding")}
    age = np.zeros(M.N, int)
    for i, s in enumerate(M.symbols):
        for j in of.get(s, []):
            t = np.asarray(raw["trades"][j]) > 0
            on = t[off : off + M.T]
            for k in X:
                x = np.asarray(raw[k][j][off : off + M.T], float)
                m = on if k != "funding" else x != 0
                X[k][m, i] = x[m]
            age[i] += int(t[:off].reshape(-1, 24).any(axis=1).sum())
    X["age0"] = age
    return X, {s: list(v) for s, v in of.items()}


def desk_cases(M: Market, X: dict) -> dict[str, tuple]:
    """Cases and their ten written a second time, from the desk's tables alone, for names of the list. Contract -> (day of decision, the ten)."""
    K = M.K
    t = np.isfinite(X["close"]).reshape(K, 24, M.N)
    usd = np.nansum(X["quote"].reshape(K, 24, M.N), axis=1)
    count, anyone = t.sum(axis=1), t.any(axis=1)
    out = {}
    a, b = M.k("2021-01-01"), M.k(period("dev").last)
    for i in np.flatnonzero(M.candidate):
        d0 = np.flatnonzero(anyone[:, i])
        if not len(d0) or X["age0"][i]:
            continue
        full = [d for d in range(d0[0], min(d0[0] + WITHIN + 1, K)) if count[d, i] == 24]
        if not full or usd[full[0], i] < LEAST_USD or not a <= full[0] + 1 <= b:
            continue
        k = full[0] + 1
        med = pd.DataFrame(usd[k - MEDIAN_DAYS : k]).median().to_numpy()
        ok = anyone[k - MEDIAN_DAYS : k].all(axis=0) & (X["age0"] + anyone[:k].sum(axis=0) >= LEAST_DAYS) & (np.arange(M.N) != i)
        order = sorted(np.flatnonzero(ok), key=lambda j: (-med[j], M.symbols[j]))
        out[M.symbols[i]] = (k, tuple(int(j) for j in order[:TEN]))
    return out


def main() -> None:
    t = time.time()
    P = period("dev")
    M = tables(P)
    F = find(M, P)
    print(f"\nCASES, decisions {P.first} to {P.last}: {len(F.cases)}")
    y = pd.DataFrame({"year": [M.day(c.k).year for c in F.cases], "kind": ["known" if M.known[c.i] else "new" for c in F.cases]})
    print(pd.crosstab(y.year, y.kind, margins=True).to_string())
    print("weeks with a case:", len({M.day(c.k).to_period("W") for c in F.cases}), "| fill:", dict(Counter(c.fill or "trade" for c in F.cases)))
    print("names of the list that are no case:", dict(Counter(w for _, _, w in F.out)))
    print("the same coin four weeks later:", len(F.later), "| old coins on a like day:", len(F.like), "| left out:", dict(Counter(w.split(": ", 1)[0] + ": " + (w.split(": ", 1)[1] if "has no trade" not in w else "no trade at the fill") for _, _, w in F.left)))
    listed = pd.DatetimeIndex(M.first)[M.candidate].strftime("%Y-%m")
    print("first bar outside the first month of names.csv:", int((listed != M.names[M.candidate].symbol.map(pd.read_csv(store_names()).set_index("symbol").first_month)).sum()))

    silent = Counter()
    for c in F.cases:
        a, b = 24 * c.k + 1, 24 * c.k + HOLD + 1
        h = M.hole(c.ten, a, b)
        silent["cases with an hour that is a hole for everybody"] += int(h.any())
        silent["cases with another silent hour of the short"] += int((~M.traded[a:b, c.i] & ~h).any())
        silent["cases with another silent hour of one of the ten"] += int((~M.traded[a:b][:, c.ten] & ~h[:, None]).any())
        silent["cases without a funding stamp or file"] += int(M.no_file(c.i, a, b - 1) or not M.stamp[a:b, c.i].any())
        silent["cases with a stamp in the hour of the fill"] += int(M.stamp[a - 1, c.i])
        silent["cases with a stored book at the fill"] += int(np.isfinite(M.book(c.i, a - 1, -1)))
        silent["cases whose five days after the exit pass the tables"] += int(b + FIVE_DAYS > M.T)
    print(*(f"   {k}: {v}" for k, v in silent.items()), sep="\n")

    X, of = desk(M)
    print("\nAGAINST THE DESK'S TABLES")
    print("contracts here", M.N, "| of them not at the desk", sum(s not in of for s in M.symbols), "| split there", sum(len(of.get(s, [])) > 1 for s in M.symbols))
    print("hourly closes:", same(M.close, X["close"]))
    print("hourly dollars:", same(np.where(M.traded, M.quote, np.nan), X["quote"]))
    live = np.arange(M.T)[:, None] >= np.where(M.traded.any(axis=0), M.traded.argmax(axis=0), M.T)[None, :]
    print("funding by stamp, rates not zero:", same(np.where(live & (M.funding != 0), M.funding, np.nan), X["funding"], 1e-6))
    D = desk_cases(M, X)
    mine = {M.symbols[c.i]: (c.k, tuple(int(j) for j in c.ten)) for c in F.cases}
    both = [s for s in mine if s in D]
    print(f"cases found again from the desk's tables: {len(D)}; in both {len(both)}, only here {sorted(set(mine) - set(D))}, only there {sorted(set(D) - set(mine))}; same day {sum(mine[s][0] == D[s][0] for s in both)}, "
          f"same ten in the same order {sum(mine[s][1] == D[s][1] for s in both)}, same ten coins {sum(set(mine[s][1]) == set(D[s][1]) for s in both)}")

    import json
    dev = store() / "nl_results/crypto_base/dev/um_5"
    at: dict[str, list[int]] = {}
    for k, n in enumerate(json.loads((dev / "done.json").read_text())["names"]):
        at.setdefault(n.split("/")[0], []).append(k)                                           # every piece of a contract that the desk splits after a long pause
    off, tab = int((M.t0 - DESK_T0) / pd.Timedelta(minutes=5)), {k: np.load(dev / f"{k}.npy", mmap_mode="r") for k in ("close", "high", "gap")}
    A, B, absent = {k: [] for k in tab}, {k: [] for k in tab}, Counter()
    for c in [*F.cases, *F.later.values(), *F.like.values()]:
        if M.symbols[c.i] not in at:                                                           # the desk keeps 5-minute bars of coins with 30 days of trades and enough dollars only
            absent["under 30 days with trades up to the end of 2024" if M.any[:, c.i].sum() < MEDIAN_DAYS else "another reason"] += 1
            continue
        a, b = 12 * 24 * c.k, 12 * (24 * c.k + HOLD + 1)
        for q, k in enumerate(("close", "high", "gap")):
            A[k].append(M.five(c.i, a, b)[q])
            x = np.stack([np.asarray(tab[k][j][off + a : off + b], float) for j in at[M.symbols[c.i]]])
            B[k].append(np.where(np.isfinite(x), x, -np.inf).max(axis=0))
            B[k][-1][~np.isfinite(B[k][-1])] = np.nan
    for k in tab:
        print(f"5-minute {k} of the weeks held:", same(np.concatenate(A[k]), np.concatenate(B[k])) if k != "gap" else near(np.concatenate(A[k]), np.concatenate(B[k])))
    print("weeks of contracts for which the desk keeps no 5-minute bars:", dict(absent))
    h = d = n = 0
    for i, w in M.windows.items():
        for s, cl, *_ in w:
            r = np.arange((s + 11) // 12, (s + len(cl)) // 12)
            x, z = cl[12 * r + 11 - s], M.close[r, i]
            m = np.isfinite(x) & np.isfinite(z)
            n, d, h = n + int(m.sum()), d + int((np.abs(x[m] / z[m] - 1) > 1e-9).sum()), h + int((~np.isfinite(x) & np.isfinite(z)).sum())
    print(f"last 5-minute close of an hour against the hourly close: compared {n:,}, different {d}, hour traded but its last bar silent {h}")
    print(f"{arch().name}: {time.time() - t:.0f} s")


def near(a: np.ndarray, b: np.ndarray) -> str:
    """The gap is a difference of two almost equal prices: compared within 0.01 bp."""
    p, q = np.isfinite(a), np.isfinite(b)
    m = p & q
    return f"in both {int(m.sum()):,}, more than 0.01 bp apart {int((np.abs(a[m] - b[m]) > 1e-6).sum()):,}, only here {int((p & ~q).sum()):,}, only at the desk {int((~p & q).sum()):,}"


def store_names():
    from cases import CFG, ROOT
    return ROOT / CFG["names"]["file"]
