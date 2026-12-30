# ruff: noqa: E501
"""crypto-r06, step 0: what the day-ahead ranking's own orders on Binance perpetuals would cost if they rested first.

    python r06_step0.py            check of the hurried orders, counts, then the six forms -> notes/crypto-r06_step0.txt
    python r06_step0.py --counts   check and counts only, no fill and no cost

The plan is the section "Plan of step 0" of rounds/crypto-r06.md, my readings of it are in notes/crypto-r06_step0_build.md. The six
forms are the plan's own and no settings to be tried. Read: tables that end on 1 January 2025, 00:00. No return of any book is computed.
"""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
BP = 1e-4
MAKER, TAKER, NO_SPREAD = 2 * BP, 5 * BP, 20 * BP
BEFORE, HOUR, LATEST = 288, 12, 288                      # bars: 24 hours back; an hour for the first trade; 24 hours for the first trade after the wait
#        distance of the limit from the last close in half-spreads, bars of waiting, renewed at every bar
FORMS = {"F1 best price, 30 min": (1, 6, False), "F2 best price, 1 h": (1, 12, False), "F3 best price, 2 h": (1, 24, False),
         "F4 best price, 4 h": (1, 48, False), "F5 best price, 1 h, renewed": (1, 12, True), "F6 last close, 2 h": (0, 24, False)}
AFTER = max(f[1] for f in FORMS.values()) + LATEST
GROUPS = ("strong", "weak openings", "closings", "small adjustments")
THIRDS = ("large", "middle", "small")


def carry(x, start):
    """Last known value before each column of x, start before the first (orders x bars)."""
    a = np.column_stack([start, x])
    at = np.maximum.accumulate(np.where(np.isfinite(a), np.arange(a.shape[1]), 0), axis=1)
    return np.take_along_axis(a, at, 1)


def reference(o):
    """First trade after the moment: open of the first bar with a trade within the hour, and which bar it was."""
    k = np.isfinite(o[:, :HOUR])
    first = np.argmax(k, 1)
    return np.where(k.any(1), o[np.arange(len(o)), first], np.nan), first


def rest(sign, last, h, step, o, hi, lo, c, form, strict=False):
    """Orders (rows) that rest from the first bar on. sign +1 purchase, -1 sale; o, hi, lo, c: orders x bars that start at the moment
    or later, nan without a trade; last: last close before the moment. Gives filled, price paid, no trade found after the wait."""
    off, wait, renewed = FORMS[form]
    n = np.arange(len(sign))
    before = carry(c, last)                                                  # column k: last close before bar k
    limit = (before[:, :wait] if renewed else np.repeat(last[:, None], wait, 1)) * (1 - sign * off * h)[:, None]
    s, reach = sign[:, None], np.where(sign[:, None] > 0, lo[:, :wait], hi[:, :wait])
    with np.errstate(invalid="ignore"):
        if strict:
            touch = s * (reach - limit) <= -np.maximum(step[:, None], BP * limit) + 2e-7 * limit
            price = limit
        else:
            touch = s * (reach - limit) <= 0
            fresh = np.isfinite(o[:, :wait])                                 # an order set just before this bar, with a trade in it
            if not renewed:
                fresh &= np.arange(wait) == reference(o)[1][:, None]
            opened = fresh & (s * (o[:, :wait] - limit) <= 0)
            touch |= opened
            price = np.where(opened, o[:, :wait], limit)
    filled, at = touch.any(1), np.argmax(touch, 1)
    late = o[:, wait:wait + LATEST]
    k = np.isfinite(late)
    end = np.where(k.any(1), late[n, np.argmax(k, 1)], before[:, wait])
    return filled, np.where(filled, price[n, at], end), ~filled & ~k.any(1)


def costs(sign, ref, h, filled, price):
    """Parts of the cost of each order, as shares of the reference: fee, price of the filled, price run away, spread paid at the end."""
    move = sign * (price / ref - 1)
    return {"fee": np.where(filled, MAKER, TAKER), "price, filled": np.where(filled, move, 0.0),
            "run away, unfilled": np.where(filled, 0.0, move), "spread, unfilled": np.where(filled, 0.0, h)}


# --------------------------------------------------------------------------------------------------- the ranking's own orders
def ranking():
    sys.path.insert(0, str(ROOT / "scripts/research/center/models"))
    from r02_arithmetic import S, fifths, flat, rk
    T, f = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True), np.load(S / "crypto_models/run/forecasts.npz")
    days, have = pd.DatetimeIndex(T["days"]), T["have"]
    assert days[0] == pd.Timestamp("2022-01-01") and days[-1] == pd.Timestamp("2024-12-31") and len(days) == 1096
    times, m, i = pd.DatetimeIndex(f["times"]), f["m"], f["i"]
    at = np.full(len(times), -1)
    at[times.get_indexer(days)] = np.arange(len(days))
    k = at[m] >= 0
    z = np.full(have.shape, np.nan)
    z[at[m][k], i[k]] = f["monthly M1"][k][:, 1]
    n = flat(np.where(have, z, np.nan), T["vol"], T["beta"])
    return S, days, have, T["hs"], T["pick"], T["volu"], fifths(n), rk(n)


def orders():
    S, days, have, hs, pick, volu, w, r = ranking()
    size = np.abs(np.diff(w, axis=0))
    traded = size.sum(1).mean()
    paid = 1e4 * (size * (TAKER + np.nan_to_num(hs[1:], nan=NO_SPREAD))).sum(1).mean()
    if round(traded, 2) != 2.36 or round(paid, 1) != 16.0:
        raise SystemExit(f"the hurried orders give {traded:.3f} traded and {paid:.2f} bp a day, not 2.36 and 16.0: stopped")
    print(f"CHECK, hurried orders as published: {traded:.2f} traded, {paid:.1f} bp a day, {paid / traded:.2f} bp a trade: the same as published")
    third = np.full(have.shape, -1)
    for t in range(len(days)):
        j = np.flatnonzero(have[t])
        for q, part in enumerate(np.array_split(j[np.argsort(-volu[t, j], kind="stable")], 3)):
            third[t, part] = q
    t, j = np.nonzero(size)
    now, old, here = w[t + 1, j], w[t, j], have[t + 1, j]
    c = np.where(here, pick[t + 1, j], pick[t, j])
    big = np.where((now * old < 0) | ((old == 0) & (np.abs(r[t + 1, j]) > .8)), 0, np.where(old == 0, 1, np.where(now == 0, 2, 3)))
    x = pd.DataFrame({"t": t + 1, "j": j, "contract": c, "sign": np.sign(now - old), "size": size[t, j], "group": big,
                      "third": np.where(here, third[t + 1, j], third[t, j])})
    assert (x.third >= 0).all() and (c >= 0).all()
    B = S / "crypto_base/dev"
    um = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    um = um[um.market == "um"].coin.to_numpy()
    fine = {n: q for q, n in enumerate(json.load(open(B / "um_5/done.json"))["names"])}
    row5 = np.array([fine.get(n, -1) for n in um])
    H = np.load(B / "um_60/hs.npy", mmap_mode="r")
    hour = ((days - (pd.Timestamp("2025-01-01") - pd.Timedelta(hours=H.shape[1]))) // pd.Timedelta(hours=1)).to_numpy() - 1
    x["h"] = np.asarray(H[x.contract.to_numpy(), hour[x.t.to_numpy()]], float)
    x["no_h"] = x.h.isna()
    x["h"] = x.h.fillna(NO_SPREAD)
    x["row5"] = row5[x.contract]
    return S, days, have, pick, w, row5, x


# --------------------------------------------------------------------------------------------------- bars, a contract at a time
def follow(S, days, have, pick, row5, x, look):
    """Meets every order with its bars. look=False: only which orders are left out."""
    sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT)]
    from crypto_base.costs import price_step
    raw = {k: np.load(S / f"crypto_base/dev/um_5/{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close")}
    grid = pd.date_range(end="2025-01-01", periods=raw["open"].shape[1], freq="5min")     # bar ends
    assert grid[0] == pd.Timestamp("2020-01-01 00:05")
    bar = grid.get_indexer(days + pd.Timedelta(hours=1))                                   # bar that ends at 01:00
    back, ahead = np.arange(1 - BEFORE, 1), np.arange(1, AFTER + 1)
    ref_all, move = np.full(len(x), np.nan), np.full(have.shape, np.nan)
    state = np.where(x.row5 < 0, 1, 0)                                                     # 1 no table, 2 no trade in 24 hours, 3 no open within the hour
    got = {(f, s): (np.zeros(len(x), bool), np.full(len(x), np.nan), np.zeros(len(x), bool)) for f in FORMS for s in (False, True)}
    cell_t, cell_j = np.nonzero(have)
    cell_row = row5[pick[cell_t, cell_j]]

    def cut(a, at):
        k = at[:, None] + ahead
        return np.where(k < len(a), a[np.minimum(k, len(a) - 1)], np.nan)
    by_row = {q: v.to_numpy() for q, v in x.groupby("row5").groups.items()}
    for q in range(len(raw["open"])):
        o, hi, lo, c = (np.array(raw[k][q], float) for k in ("open", "high", "low", "close"))
        cells = np.flatnonzero(cell_row == q)
        if look and len(cells):
            at = bar[cell_t[cells]]
            ref, _ = reference(cut(o, at))
            move[cell_t[cells], cell_j[cells]] = carry(c[at[:, None] + ahead[:HOUR]], np.full(len(at), np.nan))[:, -1] / ref - 1
        k = by_row.get(q)
        if k is None:
            continue
        at = bar[x.t.to_numpy()[k]]
        past = c[at[:, None] + back]
        last = carry(past, np.full(len(k), np.nan))[:, -1]
        OP = cut(o, at)
        ref, _ = reference(OP)
        state[k] = np.where(~np.isfinite(last), 2, np.where(~np.isfinite(ref), 3, 0))
        ref_all[k] = ref
        ok = np.isfinite(last) & np.isfinite(ref)
        if not look or not ok.any():
            continue
        k, at = k[ok], at[ok]
        step = np.array([price_step(np.concatenate([v[a - BEFORE + 1:a + 1] for v in (o, hi, lo, c)])) for a in at])
        HI, LO, C = cut(hi, at), cut(lo, at), cut(c, at)
        for (f, s), (fi, pr, no) in got.items():
            fi[k], pr[k], no[k] = rest(x.sign.to_numpy()[k], last[ok], x.h.to_numpy()[k], step, OP[ok], HI, LO, C, f, s)
    return state, ref_all, move, got


# --------------------------------------------------------------------------------------------------- tables
def mean(v, w):
    return float((v * w).sum() / w.sum()) if w.sum() else np.nan


def interval(v, w, month, draws=10_000, seed=20261230):
    a, b = np.bincount(month, v * w, 36), np.bincount(month, w, 36)
    k = np.random.default_rng(seed).integers(0, 36, (draws, 36))
    return np.quantile(a[k].sum(1) / b[k].sum(1), [.025, .975])


def main():
    pd.set_option("display.width", 250, "display.max_columns", 40)
    S, days, have, pick, w, row5, x = orders()
    look = "--counts" not in sys.argv
    state, ref, move, got = follow(S, days, have, pick, row5, x, look)
    size, year = x["size"].to_numpy(), days.year.to_numpy()[x.t]
    print(f"\nORDERS {len(x)}; without a half-spread in the hourly table (20 bp taken): {x.no_h.sum()}")
    why = {1: "contract without 5-minute table", 2: "no trade in the 24 hours before", 3: "no open within the hour"}
    print("LEFT OUT in every form:")
    for q, n in why.items():
        print(f"  {n}: {(state == q).sum()} orders, {size[state == q].sum() / size.sum():.3%} of the trading")
    d = pd.Series(days[x.t[state > 0]].strftime("%Y-%m-%d")).value_counts().sort_index()
    print(f"  together {(state > 0).sum()} orders, {size[state > 0].sum() / size.sum():.2%} of the trading, by day: " + ", ".join(f"{a} {b}" for a, b in d.items()))
    print("  by year:", {int(y): f"{size[(state > 0) & (year == y)].sum() / size[year == y].sum():.2%}" for y in (2022, 2023, 2024)})
    if not look:
        return
    ok = state == 0
    y, sz, sign, h, r0, yr = x[ok].reset_index(drop=True), size[ok], x.sign.to_numpy()[ok], x.h.to_numpy()[ok], ref[ok], year[ok]
    month = ((yr - 2022) * 12 + days.month.to_numpy()[y.t] - 1).astype(int)
    hurried = TAKER + h
    total, rows = {"hurried": hurried}, []
    keep = {"day": y.t.to_numpy(), "size": sz, "hurried": hurried}
    for strict in (False, True):
        for f in FORMS:
            fi, pr, no = (v[ok] for v in got[f, strict])
            p = costs(sign, r0, h, fi, pr)
            c = sum(p.values())
            keep[f"{f[:2]} {'strict' if strict else 'kind'}"] = c
            if not strict:
                total[f] = c
            a, b = interval(c, sz, month)
            rows.append({"reading": "strict" if strict else "kind", "form": f, "filled %": 100 * mean(fi, sz)} | {k: 1e4 * mean(v, sz) for k, v in p.items()}
                        | {"COST": 1e4 * mean(c, sz), "low": 1e4 * a, "high": 1e4 * b,
                           "a filled order": 1e4 * mean(c[fi], sz[fi]), "an unfilled one": 1e4 * mean(c[~fi], sz[~fi]),
                           "own-coin discount": 1e4 * mean(c - .1 * p["fee"], sz), "no trade after": int(no.sum())})
    t = pd.DataFrame(rows)
    a, b = interval(hurried, sz, month)
    print(f"\nTHE SIX FORMS, bp a trade, weighted by size, {len(y)} orders. Hurried on the same orders: {1e4 * mean(hurried, sz):.2f} ({1e4 * a:.2f} to {1e4 * b:.2f})")
    print("fee + price, filled + run away + spread = COST; those four are spread over all orders. Interval: months drawn again.")
    print(t.round(2).to_string(index=False))
    kind = t[t.reading == "kind"]
    least = kind.loc[kind.COST.idxmin()]
    print(f"\nRULE: least of the six by the kind reading {least.COST:.3f} bp ({least.form}), bar 4.8: step 0 {'PASSES' if least.COST <= 4.8 else 'STOPS'}")

    def cross(label, key, names):
        g = pd.DataFrame({n: {k: 1e4 * mean(v[key == q], sz[key == q]) for k, v in total.items()} for q, n in names.items()}).T
        g.insert(0, "share %", [100 * sz[key == q].sum() / sz.sum() for q in names])
        g.insert(0, "orders", [int((key == q).sum()) for q in names])
        print(f"\n{label}, kind reading, bp a trade")
        print(g.round(2).rename(columns=lambda s: s[:2] if s[0] == "F" else s).to_string())
        return g
    g = cross("BY THE WISH", y.group.to_numpy(), dict(enumerate(GROUPS)))
    q = g[list(total)]
    print("Best split WITH HINDSIGHT (flattered by chance): " + "; ".join(f"{n}: {q.loc[n].idxmin()} {q.loc[n].min():.2f}" for n in GROUPS)
          + f"; together {(q.min(axis=1) * g['share %']).sum() / 100:.2f} bp a trade")
    cross("BY YEAR", yr, {n: str(n) for n in (2022, 2023, 2024)})
    cross("BY THIRD OF SIZE", y.third.to_numpy(), dict(enumerate(THIRDS)))
    # net position with F2 at 02:00, before the remainder is taken
    fi = got["F2 best price, 1 h", False][0]
    open_ = pd.Series(np.where((state == 0) & ~fi, x.sign * size, 0.0)).groupby(x.t.to_numpy()).sum().reindex(range(len(days)), fill_value=0).to_numpy()
    net = (w.sum(1) - open_) / 2
    coin = np.array([np.nanmean(v) if np.isfinite(v).any() else np.nan for v in move])
    use = np.arange(1, len(days))
    n = pd.DataFrame({"day": days.strftime("%Y-%m-%d"), "mean coin %": 100 * coin, "net position % of capital": 100 * net,
                      "net x move, % of capital": 100 * net * coin}).iloc[use]
    print("\nNET POSITION with F2, kind, at 02:00 UTC before the remainder is taken; capital = the fully paid book")
    print("Ten days with the largest move of the mean coin from 01:00 to 02:00:")
    print(n.loc[n["mean coin %"].abs().sort_values(ascending=False).index[:10]].round(2).to_string(index=False))
    print("Largest of all days:")
    print(n.loc[[n["net position % of capital"].abs().idxmax()]].round(2).to_string(index=False))
    np.savez(os.environ.get("R06_OUT", "/dev/null"), **keep) if "R06_OUT" in os.environ else None


if __name__ == "__main__":
    main()
