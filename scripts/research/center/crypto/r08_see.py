"""crypto-r08, step 1: does the map see forced closings? Plan: rounds/crypto-r08.md.

    r08_see.py            all looks of the plan, printed
    r08_see.py explain    added after the figures; decides nothing
Reads open interest, hurried trades and prices up to the end of the hour in which a band is
crossed; no return after that hour. Falls (bands of longs) decide; rises stand beside.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).parent))
import r08_map as M  # noqa: E402
from nl.crypto_base import tables as T  # noqa: E402
from nl.crypto_base.world import universe  # noqa: E402

SEE = M.CFG["see"]
LIKE = ["move", "close_move", "past24", "past168", "usual", "break24", "break168", "oi24", "oi168",
        "rate", "funding", "even", "volume"]


def roll(x, n, how):
    return getattr(pd.DataFrame(x).rolling(n, min_periods=n), how)().to_numpy()


def lag(x, n):
    return np.vstack([np.full((n, x.shape[1]), np.nan), x[:-n]])


def measures(year: str = "2022", end: str = "2022-12-31") -> dict:
    """Hour x coin, everything but the maps; signs are for falls."""
    h = {k: v for k, v in np.load(M.OUT / f"hours_{year}.npz").items()}
    names, first = T.fine_coins("um"), pd.Timestamp(M.CFG["start"])
    times = pd.date_range(first, periods=len(h["start"]), freq="1h")            # start of the hour
    w = T.load(T.DEV_END)
    u, b = universe(w)["um"], w.um
    at = {n: j for j, n in enumerate(b.names)}
    col = np.array([at.get(n, -1) for n in names])
    day = ((times - (b.times[0] - pd.Timedelta(hours=1))) // pd.Timedelta(days=1)).to_numpy() - 1

    def daily(x, empty):
        return np.where(col >= 0, x[day][:, col], empty)
    row = ((times - b.times[0]) // pd.Timedelta(hours=1)).to_numpy()            # bar ended at start
    paid = np.where(b.funding[: row[-1] + 1] != 0, b.funding[: row[-1] + 1], np.nan)
    paid = pd.DataFrame(paid).ffill(limit=24).fillna(0.).to_numpy()
    out = {"times": times, "eligible": daily(u.eligible, False).astype(bool),
           "cls": daily(u.cls, -1), "usual": daily(u.usual_hour, np.nan),
           "funding": np.where(col >= 0, paid[row][:, col], np.nan),
           "outage": b.outage[row + 1]}
    with np.errstate(all="ignore"):
        s, oi = np.log(h["start"].astype(float)), np.log(h["oi0"].astype(float))
        out |= {"s": s, "low": np.log(h["low"]), "high": np.log(h["high"]),
                "end": np.log(h["close"]),
                "past24": s - lag(s, 24), "past168": s - lag(s, 168),
                "oi24": oi - lag(oi, 24), "oi168": oi - lag(oi, 168),
                "gone": (-100 * (np.log(h["oi1"]) - oi)).clip(-SEE["clip"], SEE["clip"]),
                "sold": 100 * (1 - 2 * h["buy"] / np.where(h["quote"] > 0, h["quote"], np.nan)),
                "quote": h["quote"]}
        for n in (24, 168):
            out[f"min{n}"] = lag(roll(out["low"], n, "min"), 1)
            out[f"max{n}"] = lag(roll(out["high"], n, "max"), 1)
    hole = (h["bars"] < SEE["hole"]["bars"]) | (h["still"] > SEE["hole"]["still"])
    hole |= out["outage"][:, None]
    out["clean"] = roll(hole.astype(float), SEE["after_hole"] + 1, "sum") == 0
    r = M.rates(M.read(end)["oi"])
    out["rate"] = r[np.minimum(np.arange(len(times)) // 24, len(r) - 1)]
    return out


def loads(names: list[str], year: str = "2022") -> dict:
    return {n: dict(np.load(M.OUT / f"map_{n}_{year}.npz").items()) for n in names}


def cases(m: dict, maps: dict, side: int, own: str = "main", even: str = "even",
          volume: str = "volume") -> pd.DataFrame:
    """One row an hour and coin that moved at least a usual hour; side 1: falls, -1: rises."""
    way, u = ("down", "up")[side < 0], m["usual"]
    reach = m["low"] if side > 0 else m["high"]
    with np.errstate(all="ignore"):
        x = {"move": side * (m["s"] - reach) / u, "close_move": side * (m["s"] - m["end"]) / u,
             "past24": -side * m["past24"] / u, "past168": -side * m["past168"] / u, "usual": u,
             "oi24": m["oi24"], "oi168": m["oi168"], "rate": m["rate"],
             "funding": side * m["funding"], "even": 100 * maps[even][way],
             "volume": 100 * maps[volume][way], "load": 100 * maps[own][way],
             "gone": m["gone"], "sold": side * m["sold"]}
        for n in (24, 168):
            old = m[f"min{n}"] if side > 0 else m[f"max{n}"]
            x[f"break{n}"] = (side * (old - reach) / u).clip(0)
        ok = m["eligible"] & m["clean"] & (x["move"] >= SEE["least_move"])
        ok &= maps[own]["unknown"] < SEE["most_unknown"]
        ok &= maps[even]["unknown"] < SEE["most_unknown"]
        ok &= maps[volume]["unknown"] < SEE["most_unknown"]
    for v in x.values():
        ok &= np.isfinite(v)
    h, c = np.nonzero(ok)
    d = pd.DataFrame({k: v[h, c] for k, v in x.items()})
    t = m["times"][h]
    return d.assign(hour=h, coin=c, cls=m["cls"][h, c], time=t, day=t.normalize(),
                    month=t.month + 12 * (t.year - 2021), quarter=t.quarter + 4 * (t.year - 2021),
                    block=t.hour // 6, first=t <= pd.Timestamp(SEE["first_half_to"]) + T.DAY)


def by_day(x: np.ndarray, day: np.ndarray) -> tuple[float, float]:
    """Mean and its t, errors by day over all coins."""
    s = pd.DataFrame({"x": x - x.mean(), "d": day}).groupby("d")["x"].sum()
    return float(x.mean()), float(x.mean() / (np.sqrt((s ** 2).sum()) / len(x)))


def extra(d: pd.DataFrame) -> pd.Series:
    out = pd.Series(0., index=d.index)
    for _, g in d.groupby("month"):
        x = np.column_stack([np.ones(len(g)), g["even"], g["volume"]])
        out.loc[g.index] = g["load"] - x @ np.linalg.lstsq(x, g["load"].to_numpy(), rcond=None)[0]
    return out


def pairs(d: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Thick hours and the mean of their controls, row by row. Thick: much more load than the two
    maps without open interest explain (line fitted month by month, no outcome in it)."""
    rank = extra(d).groupby(d["month"]).rank(pct=True)
    thick, thin = (rank > 1 - SEE["thick"]).to_numpy(), (rank <= SEE["thin"]).to_numpy()
    z = d[LIKE].rank(pct=True).sub(.5 / len(d)).clip(1e-6, 1 - 1e-6)
    z = norm.ppf(z.to_numpy()) / np.sqrt(len(LIKE))                # distance = root mean square
    day = d["day"].to_numpy()
    a, b = [], []
    for _, at in d.groupby(["quarter", "cls", "block"]).indices.items():
        t, c = at[thick[at]], at[thin[at]]
        if not len(t) or not len(c):
            continue
        far, near = cKDTree(z[c]).query(z[t], k=min(40, len(c)),
                                        distance_upper_bound=SEE["nearest"])
        for i, ds, js in zip(t, np.atleast_2d(far.T).T, np.atleast_2d(near.T).T, strict=True):
            js = [c[j] for g, j in zip(ds, js, strict=True)
                  if np.isfinite(g) and day[c[j]] != day[i]]
            for j in js[:SEE["controls"]]:
                a.append(i)
                b.append(j)
    x = other(d)        # what is left unlike in a pair is taken out by a line fitted on the thin
    for y in ("gone", "sold"):
        d[f"{y}_x"] = x @ np.linalg.lstsq(x[thin], d[y].to_numpy(float)[thin], rcond=None)[0]
    cols = [*LIKE, "load", "gone", "sold", "gone_x", "sold_x"]
    left = d.iloc[a].reset_index(drop=True)
    right = d.iloc[b][cols].reset_index(drop=True).groupby(np.array(a)).mean()
    left = left.assign(at=a).drop_duplicates("at").set_index("at").sort_index()
    return left, right.loc[left.index], {"thick": int(thick.sum()), "paired": len(left)}


def other(d: pd.DataFrame) -> np.ndarray:
    """Everything but our map: every measure as a line (cut at its outer half percent), its square
    and in fifths; move by close crossed; month by size; hour of the day."""
    def fifths(x):
        return pd.qcut(x.rank(method="first"), 5, labels=False).astype(int)
    parts = [np.ones(len(d)), d[["even", "volume"]].to_numpy(float)]          # these two also uncut
    for k in LIKE:
        v = d[k].clip(*d[k].quantile([.005, .995])).to_numpy(float)
        v = (v - v.mean()) / (v.std() or 1)
        parts += [v, v ** 2]
    groups = [fifths(d["move"]) * 5 + fifths(d["close_move"]), d["month"] * 3 + d["cls"],
              d["time"].dt.hour, *(fifths(d[k]) for k in LIKE)]
    parts += [pd.get_dummies(g, drop_first=True).to_numpy(float) for g in groups]
    return np.column_stack(parts)


def equation(d: pd.DataFrame, y: str, what: str = "load") -> tuple[float, float]:
    """Slope of ``y`` on the load beside everything else; errors by day."""
    q = np.linalg.svd(other(d), full_matrices=False)
    q = q[0][:, q[1] > 1e-8 * q[1][0]]

    def free(v):
        return v - q @ (q.T @ v)
    a, b = free(d[what].to_numpy(float)), free(d[y].to_numpy(float))
    slope = a @ b / (a @ a)
    s = pd.Series(a * (b - slope * a)).groupby(d["day"].to_numpy()).sum()
    return float(slope), float(slope / (np.sqrt((s ** 2).sum()) / (a @ a)))


def look(d: pd.DataFrame, title: str, full: bool = True) -> dict:
    d = d.reset_index(drop=True)
    a, b, n = pairs(d)
    day, half = a["day"].to_numpy(), a["first"].to_numpy()
    out = {"title": title, "cases": len(d), "days": d["day"].nunique(), **n}
    for y in ("gone", "sold"):
        x = (a[y] - b[y] - a[f"{y}_x"] + b[f"{y}_x"]).to_numpy()
        m, t = by_day(x, day)
        out[y] = (a[y].mean(), b[y].mean(), m, t, x[half].mean(), x[~half].mean())
    print(f"\n== {title}\ncases {len(d):,} on {out['days']} days, {d['coin'].nunique()} coins; "
          f"thick {n['thick']:,}, with controls {n['paired']:,} on {len(np.unique(day))} days; "
          f"load thick {a['load'].mean():.2f}% against {b['load'].mean():.2f}%")
    for y, label in (("gone", "open interest gone, %"),
                     ("sold", "surplus of hurried orders, % of volume")):
        p, q, m, t, h1, h2 = out[y]
        print(f"  {label}: {p:.3f} against {q:.3f}, more by {m:.3f} after what is unlike "
              f"({100 * m / abs(q):.0f}% of it), t {t:.1f}; halves {h1:.3f}, {h2:.3f}")
    if full:
        z = (a[LIKE].mean() - b[LIKE].mean()) / d[LIKE].std()
        print("  how alike (difference in deviations):",
              ", ".join(f"{k} {v:+.2f}" for k, v in z.items()))
    for y in ("gone", "sold"):
        s, t = equation(d, y)
        h = [equation(g, y) for g in (d[d["first"]], d[~d["first"]])]
        out[f"eq_{y}"] = (s, t, h[0][0], h[1][0])
        print(f"  equation, {y}: {s:.4f} for each 1% of load, t {t:.1f}; halves {h[0][0]:.4f} "
              f"(t {h[0][1]:.1f}), {h[1][0]:.4f} (t {h[1][1]:.1f})")
    return out


def main() -> None:
    m = measures()
    maps = loads(["main", "lev", "renew", "margin", "even", "volume", "even_lev", "volume_lev",
                  "even_margin", "volume_margin"])
    rivals = {"lev": ("even_lev", "volume_lev"), "margin": ("even_margin", "volume_margin")}
    got = {}
    for side, word in ((1, "FALLS, bands of longs"), (-1, "rises, bands of shorts")):
        d = cases(m, maps, side)
        if side == 1:
            print("load of all cases, %:", d[["load", "even", "volume"]].describe(
                percentiles=[.5, .9, .99]).round(2).to_string())
            print("rank correlation of the load with", d[["load", *LIKE, "gone", "sold"]].corr(
                "spearman")["load"].round(2).to_dict())
        got[side, "main"] = look(d, word)
        for own in ("lev", "renew", "margin"):
            got[side, own] = look(cases(m, maps, side, own, *rivals.get(own, ("even", "volume"))),
                                  f"{word}, neighbour {own}", full=False)
        g = got[side, "main"]
        c1 = g["gone"][2] >= .2 * abs(g["gone"][1]) and g["gone"][3] >= 3 and min(g["gone"][4:]) > 0
        c2 = g["eq_gone"][1] >= 3 and min(g["eq_gone"][2:]) > 0
        c3 = g["sold"][2] > 0 and g["sold"][3] >= 2
        c4 = all(got[side, k]["gone"][2] > 0 and got[side, k]["gone"][3] >= 2
                 for k in ("lev", "renew", "margin"))
        print(f"\n{word}: conditions 1 to 4: {c1}, {c2}, {c3}, {c4}")


def explain() -> None:
    m, maps = measures(), loads(["renew", "even_renew", "volume_renew"])
    for side, word in ((1, "FALLS"), (-1, "rises")):
        look(cases(m, maps, side, "renew", "even_renew", "volume_renew"),
             f"{word}, neighbour renew against maps without open interest renewed as fast")


if __name__ == "__main__":
    explain() if sys.argv[1:] == ["explain"] else main()
