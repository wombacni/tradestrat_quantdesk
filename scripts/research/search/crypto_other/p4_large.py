# ruff: noqa: E501
"""Fourth pass, question 1: the models' stored forecasts among large coins. Variants: p4_variants.yaml.

    python p4_large.py [--log]      skill by turnover, then the books; writes p4_skill.csv and p4_books.csv
"""
import sys

import numpy as np
import pandas as pd
from base import log, tables

SCRATCH = tables.Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/crypto_other")
Z = np.load(SCRATCH / "p4_hours.npz")
TIME, HOUR, NAMES = pd.DatetimeIndex(Z["time"]), pd.DatetimeIndex(Z["hour"]), [str(x) for x in Z["names"]]
assert HOUR[-1] == pd.Timestamp("2025-01-01"), "the close of 31 Dec 2024"
USE, BETA, VOL, F, VOLUME = Z["use"], Z["beta"].astype(float), Z["vol"].astype(float), Z["f24"].astype(float), Z["volume"]
P, HS, LAST = Z["price"], np.nan_to_num(Z["hs"], nan=30e-4).astype(float), Z["last"]
BTC = NAMES.index("BTCUSDT/BTC/0")
FEE = 10e-4
SIZE = pd.DataFrame(np.where(USE, -VOLUME, np.nan)).rank(axis=1, method="first").to_numpy()      # 1 = most traded


def rank(x: np.ndarray) -> np.ndarray:
    f = pd.DataFrame(x)
    n = f.notna().sum(axis=1).to_numpy()[:, None]
    return 2 * (f.rank(axis=1).to_numpy() - 1) / np.maximum(n - 1, 1) - 1


FORECAST = {m: np.where(USE, Z[m].astype(float), np.nan) for m in ("M0", "M1", "M2")}
FORECAST["M3"] = np.mean([rank(FORECAST[m]) for m in ("M0", "M1", "M2")], axis=0)


def share(x: np.ndarray) -> np.ndarray:
    """Place in the row, 0 (worst) to 1 (best), as (rank - 0.5) / n; equal values in a drawn order."""
    noise = np.random.default_rng(5).random(x.shape)
    r = pd.DataFrame(pd.DataFrame(x).rank(axis=1).to_numpy() + 0.4 * noise).rank(axis=1).to_numpy()
    return (r - 0.5) / np.maximum(np.isfinite(r).sum(axis=1), 1)[:, None]


def flat(z: np.ndarray) -> np.ndarray:
    """What the ranks of volatility, its square and beta leave of the forecast's rank, over all eligible coins."""
    y = rank(z)
    v, b = (np.nan_to_num(rank(np.where(USE, q, np.nan))) for q in (VOL, BETA))
    out = np.full(z.shape, np.nan)
    for t in range(len(z)):
        k = np.isfinite(y[t])
        if k.sum() >= 20:
            a = np.column_stack([np.ones(k.sum()), v[t, k], v[t, k] ** 2, b[t, k]])
            out[t, k] = y[t, k] - a @ np.linalg.lstsq(a, y[t, k], rcond=None)[0]
    return out


def average(e, k):
    k = k & np.isfinite(e)
    n = k.sum(axis=1)
    return np.where(n > 0, np.where(k, e, 0).sum(axis=1) / np.maximum(n, 1), np.nan)


NET = F - BETA * average(F, USE)[:, None]


def month_draws(index: pd.DatetimeIndex, draws: int = 5000, seed: int = 11) -> tuple[np.ndarray, np.ndarray]:
    m = (index.year * 12 + index.month).to_numpy()
    m = m - m.min()
    return m, np.random.default_rng(seed).integers(0, m.max() + 1, (draws, m.max() + 1))


def interval(x: np.ndarray, index: pd.DatetimeIndex) -> dict:
    """Mean of ``x``, interval and one-sided p from calendar months drawn again."""
    ok = np.isfinite(x)
    m, at = month_draws(index)
    s, n = np.bincount(m[ok], x[ok], m.max() + 1), np.bincount(m[ok], minlength=m.max() + 1)
    b = s[at].sum(axis=1) / n[at].sum(axis=1)
    return {"mean": x[ok].mean(), "low": np.quantile(b, .025), "high": np.quantile(b, .975), "p": (1 + (b <= 0).sum()) / (1 + len(b)), "sd": b.std()}


GROUPS = {"1 to 10": (1, 10), "1 to 20": (1, 20), "21 to 60": (21, 60), "beyond 60": (61, 999), "all, fifths": (1, 999)}


def skill() -> pd.DataFrame:
    rows, midnight = [], np.asarray(TIME.hour == 0)
    for m, z in FORECAST.items():
        n = flat(z)
        for g, (a, b) in GROUPS.items():
            k = (SIZE >= a) & (SIZE <= b)
            cut = 0.2 if "fifths" in g else 1 / 3
            for kind, sig, e in (("neutral", n, NET), ("plain", z, F)):
                q = share(np.where(k, sig, np.nan))
                d = average(e, q > 1 - cut) - average(e, q < cut)
                few = k.sum(axis=1) < 6
                d[few] = np.nan
                r = interval(d, TIME)
                rows.append({"model": m, "group": g, "kind": kind} | {c: v * (1 if c == "p" else 1e4) for c, v in r.items()}
                            | {"at 00 UTC": np.nanmean(d[midnight]) * 1e4}
                            | {str(y): np.nanmean(d[TIME.year == y]) * 1e4 for y in (2022, 2023, 2024)}
                            | {"best less all": np.nanmean(average(e, q > 1 - cut) - average(e, k)) * 1e4, "all less worst": np.nanmean(average(e, k) - average(e, q < cut)) * 1e4})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------ books
def band(z: np.ndarray, member: np.ndarray, rows: np.ndarray, best: bool = True) -> np.ndarray:
    """In at the best (worst) third, stays while in the better (worse) half. ``rows``: decisions of one book."""
    q = share(np.where(member, z, np.nan))[rows]
    if not best:
        q = 1 - q
    now, out = np.zeros(z.shape[1], bool), np.zeros(q.shape, bool)
    for t in range(len(q)):
        with np.errstate(invalid="ignore"):
            now = np.isfinite(q[t]) & ((q[t] > 2 / 3) | (now & (q[t] > 0.5)))
        out[t] = now
    return out


def parts_of(x: np.ndarray) -> np.ndarray:
    s = x.sum(axis=1, keepdims=True)
    return np.divide(x, s, out=np.zeros(x.shape), where=s > 0)


def target(rule: str, z: np.ndarray, n: int, rows: np.ndarray) -> np.ndarray:
    top = SIZE <= n
    rest = top.copy()
    rest[:, BTC] = False
    btc = np.zeros(z.shape[1])
    btc[BTC] = 0.7
    if rule == "tilt":
        return parts_of(top[rows] * 1.0 + band(z, top, rows))
    if rule == "best":
        return parts_of(band(z, top, rows) * 1.0)
    if rule == "avoid":
        return parts_of(top[rows] & ~band(z, top, rows, best=False))
    if rule == "swap":
        return btc + 0.3 * parts_of(band(z, rest, rows) * 1.0)
    if rule == "swap all":
        return btc + 0.3 * parts_of(rest[rows] * 1.0)
    if rule == "all":
        return parts_of(top[rows] * 1.0)
    return btc[None, :].repeat(len(rows), axis=0) / 0.7                  # Bitcoin held


def simulate(w: np.ndarray, rows: np.ndarray, times: float, late: int = 1) -> dict:
    """One book. Decision ``rows[k]`` is traded ``late`` hours after its moment. Marked at 00 UTC."""
    at = HOUR.get_indexer(TIME[rows]) + late
    ok = at < len(HOUR)
    at, w = at[ok], w[ok]
    use = np.flatnonzero((w > 0).any(axis=0))
    w, p, hs, last = w[:, use], P[:, use], HS[:, use], LAST[use]
    units, cash, traded, trips, paid_all = np.zeros(len(use)), 1.0, 0.0, 0, 0.0
    before, value = np.zeros(len(use)), np.ones(len(HOUR))
    for k, i in enumerate(at):
        px = np.nan_to_num(p[i])
        v = cash + units @ px
        now = units * px / v
        step = np.abs(w[k] - now)
        go = (np.abs(w[k] / max(w[k].max(), 1e-12) - before / max(before.max(), 1e-12)) > 0.25) | (step > 0.2 * w[k]) & (step > 1e-9)
        new = np.where(go, w[k], now)
        if new.sum() > 1:                                                # buys give way, nothing is borrowed
            up = np.maximum(new - now, 0)
            new -= up * min(1, (new.sum() - 1) / max(up.sum(), 1e-12))
        d = np.abs(new - now)
        c = (FEE + hs[i]) * times * np.where(i > last, 3, 1)
        pay = d @ c
        new *= 1 - pay / max(new.sum(), 1e-12) if new.sum() + pay > 1 else 1
        traded += d.sum()
        trips += int(((new <= 1e-9) & (now > 1e-9)).sum())
        paid_all += pay
        units = np.divide(new * v, px, out=np.zeros_like(px), where=px > 0)
        cash = v * (1 - new.sum() - pay)
        before = w[k]
        j = at[k + 1] if k + 1 < len(at) else len(HOUR) - 1
        value[i: j + 1] = cash + np.nan_to_num(p[i: j + 1]) @ units
    y = (len(HOUR) - 1) / 8766
    return {"value": value, "turn": traded / y, "trips": trips / y, "paid": paid_all / y}


def book(rule: str, z: np.ndarray, n: int, times: float = 1.0, late: int = 1) -> dict:
    got = []
    for h in range(0, 24, 4):
        rows = np.flatnonzero(TIME.hour == h)
        got.append(simulate(target(rule, z, n, rows), rows, times, late))
    mid = np.flatnonzero(HOUR.hour == 0)
    r = np.stack([g["value"][mid][1:] / g["value"][mid][:-1] - 1 for g in got])
    return {"r": pd.Series(r.mean(axis=0), HOUR[mid][:-1]), "parts": r} | {k: float(np.mean([g[k] for g in got])) for k in ("turn", "trips", "paid")}


def figures(r) -> tuple:
    v = np.cumprod(1 + np.asarray(r), axis=0)
    return v[-1] ** (365.25 / len(v)) - 1, (v / np.maximum(np.maximum.accumulate(v, axis=0), 1) - 1).min(axis=0)


def money(r: np.ndarray, h: np.ndarray, index: pd.DatetimeIndex, draws: int = 2000) -> tuple:
    """Share of histories of drawn months: both halves of the owner's measure, return alone, loss alone."""
    m, at = month_draws(index, draws)
    rows = [np.flatnonzero(m == k) for k in range(m.max() + 1)]
    x = []
    for a in at:
        i = np.concatenate([rows[k] for k in a])
        (ra, da), (rb, db) = figures(r[i]), figures(h[i])
        x.append((ra >= rb, da >= db * 2 / 3))
    x = np.array(x)
    return x.all(axis=1).mean(), x[:, 0].mean(), x[:, 1].mean()


VARIANTS = [("a", "tilt", 10, "all"), ("a", "tilt", 20, "all"), ("a", "best", 20, "all"), ("b", "swap", 20, "swap all"), ("b", "swap", 10, "swap all"),
            ("c", "avoid", 10, "all"), ("c", "avoid", 20, "all")]


def books() -> pd.DataFrame:
    rows, z1 = [], FORECAST["M1"]
    held = book("hold", z1, 1)
    hold = held["r"].to_numpy()
    base = {(c, n, x): book(c, z1, n, x) for c in ("all", "swap all") for n in (10, 20) for x in (1.0, 2.0)}

    def add(idea, name, model, n, times, b, control):
        r, c = b["r"].to_numpy(), None if control is None else control["r"].to_numpy()
        ret, dd = figures(r)
        hr, hd = figures(hold)
        row = {"idea": idea, "rule": name, "coins": n, "model": model, "costs": times, "ret": ret, "dd": dd, "turn": b["turn"], "trips": b["trips"], "paid": b["paid"]}
        for tag, o in (("basket", c), ("btc", hold)):
            if o is not None:
                i = interval(r - o, b["r"].index)
                row |= {f"{tag}_bp": i["mean"] * 1e4, f"{tag}_low": i["low"] * 1e4, f"{tag}_high": i["high"] * 1e4, f"{tag}_p": i["p"]}
        if c is not None:
            row |= {f"{y}_basket_bp": (r - c)[b["r"].index.year == y].mean() * 1e4 for y in (2022, 2023, 2024)}
        row |= {str(y): np.prod(1 + r[b["r"].index.year == y]) - 1 for y in (2022, 2023, 2024)}
        row |= {"money_btc": ret >= hr and dd >= hd * 2 / 3, "owner": ret >= hr and dd >= hd * 2 / 3 and b["trips"] >= 24}
        if times == 1:
            row |= dict(zip(("both", "return_ok", "loss_ok"), money(r, hold, b["r"].index), strict=True))
        rows.append(row)

    add("-", "Bitcoin held", "-", 1, 1.0, held, None)
    for (c, n, x), b in base.items():
        add("-", {"all": "largest, equal parts", "swap all": "70% Bitcoin, 30% largest"}[c], "-", n, x, b, None)
    for m, z in FORECAST.items():
        for idea, rule, n, control in VARIANTS:
            for x in (1.0, 2.0):
                add(idea, rule, m, n, x, book(rule, z, n, x), base[control, n, x])
    return pd.DataFrame(rows)


if __name__ == "__main__":
    here = tables.Path(__file__).parent
    s = skill()
    s.round(4).to_csv(here / "p4_skill.csv", index=False)
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(s.round(2).to_string())
    b = books()
    b.round(5).to_csv(here / "p4_books.csv", index=False)
    print(b.round(3).to_string())
    if "--log" in sys.argv:
        for q in s.to_dict("records"):
            log("p4-q0", f"{q['model']} {q['kind']} spread, turnover {q['group']}", "2022..2024", f"{q['mean']:.1f} bp a day ({q['low']:.1f} to {q['high']:.1f}) p {q['p']:.3f}")
        for q in b.to_dict("records"):
            against = "" if pd.isna(q.get("basket_bp", np.nan)) else f"; against basket {q['basket_bp']:.1f} bp a day p {q['basket_p']:.3f}"
            log(f"p4-q1{q['idea']}", f"{q['rule']} {q['coins']} {q['model']} costs x{q['costs']:.0f}", "2022..2024", f"net {q['ret']:.1%} dd {q['dd']:.0%}{against}")
