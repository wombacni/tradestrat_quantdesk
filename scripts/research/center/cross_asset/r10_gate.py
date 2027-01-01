# ruff: noqa: E501, E741
"""cross_asset-r10, the gate: do people who lost on their other coins bring more of this one to the exchange? No return after a deposit is read, in no step.

    r10_gate.py trial <scratch>   invented prices and deposits on the real days, coins and map; prints how often the gate opens
    r10_gate.py run   <scratch>   once, on the head's word: past prices and the saved deposits; <scratch> holds `people` of the complete load (r10_map.py people)

Plan and lines: docs/research/center/departments/cross_asset/rounds/cross_asset-r10.md, "The gate"."""
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r10_map as m

NOTES = m.ROOT / "docs/research/center/departments/cross_asset/notes"
FLOOR = 1e-4  # a deposit below 0.01% of the usual trade counts as 0.01%
WEEK, LINKS, NEED_DAYS = 7, 180, 60  # loss week d-7..d-1; price links from the 180 days that end at d-8, 60 of them at least
WINDOWS, NEAR, BEFORE, EARLIER = 3, 5, 8, 3  # map windows; nearest coins by price; earlier readings of the coin, at least three
NEEDED = .80  # true size a push needs (the page)
LINE_T, LINE_LOT, LINE_SIZE, LINE_MONTHS = 2.3, .95, .73, 12  # 2.3: t scatters by 1.2 to 1.3 without an effect; 73%: what the program reads in the middle when 80% is true
OWN = ["past", "own_loss", "sd", "trade", "busy", "before", "owners_before"]
LINKED = ["price_broad", "price_near"]


# ------------------------------------------------------------------ the map as known before the loss week
def windows(scratch: Path) -> list[dict]:
    out = []
    for w in m.load(scratch, "month"):
        w = m.admit(w)
        p = w["s"][w["s"].side < 2]
        O, E, _ = m.links(p, w["coins"])
        f = w["f"].loc[w["coins"]].copy()
        f["people"] = np.log(p.drop_duplicates(["who", "coin"]).groupby("coin").size().reindex(w["coins"]).to_numpy() + 1)
        out.append({"end": w["d"][-1], "O": pd.DataFrame(O, w["coins"], w["coins"]), "E": pd.DataFrame(E, w["coins"], w["coins"]), "f": f, "who": w["k"].index.to_numpy()})
    return sorted(out, key=lambda w: w["end"])


def known(ws: list[dict], d: pd.Timestamp) -> list[dict]:
    """The last three windows whose last file ends before the loss week begins (d-8 or earlier)."""
    return [w for w in ws if w["end"] <= d - (WEEK + 1) * m.DAY][-WINDOWS:]


def owners(ws: list[dict]) -> pd.DataFrame:
    """Weights of the other coins by shared owners less what size and age would give; coins of the latest window."""
    c = list(ws[-1]["f"].index)
    O, E = (sum(w[k].reindex(index=c, columns=c).fillna(0).to_numpy() for w in ws) for k in ("O", "E"))
    _, F = m.left(O, E, ws[-1]["f"])
    return pd.DataFrame(m.tilt(O, F), c, c)


# ------------------------------------------------------------------ one row a day and coin
def price_links(lr: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Two sets of weights from daily moves freed of the day: all coins that move alike (by the square of the kinship, so that noise counts little), and the five nearest; each less the mean row, so that rows add to zero like the owners' do."""
    x = lr.sub(lr.mean(axis=1), axis=0)
    r = x.corr(min_periods=NEED_DAYS).fillna(0).to_numpy(copy=True)
    np.fill_diagonal(r, -9)
    broad = np.maximum(r, 0) ** 2
    near = np.zeros_like(r)
    i = np.argsort(-r, axis=1)[:, :NEAR]
    np.put_along_axis(near, i, 1.0, axis=1)
    out = []
    for w in (broad, near):
        w = w / np.maximum(w.sum(axis=1, keepdims=True), 1e-9)
        v = np.repeat(w.mean(axis=0)[None, :], len(w), axis=0)
        np.fill_diagonal(v, 0)
        out.append(w - v / v.sum(axis=1, keepdims=True))
    return out[0], out[1]


def design(days: list[pd.Timestamp], ws: list[dict], lr: pd.DataFrame, listed: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Loss elsewhere by owners and by price links, own past week; everything ends at d-1. lr: log move of each day (row = the day itself)."""
    rows, tilts, cache = [], {}, {}
    for d in days:
        k = known(ws, d)
        if not k:
            continue
        if k[-1]["end"] not in cache:
            cache[k[-1]["end"]] = owners(k)
        D = cache[k[-1]["end"]]
        week = lr.loc[d - WEEK * m.DAY:d - m.DAY]
        old = lr.loc[d - (WEEK + LINKS) * m.DAY:d - (WEEK + 1) * m.DAY]
        assert week.index.max() < d and old.index.max() < week.index.min()
        c = [x for x in D.index if x in lr.columns and listed.at[d - m.DAY, x] and week[x].notna().sum() == WEEK and old[x].notna().sum() >= NEED_DAYS]
        if len(c) < 25:
            continue
        past = week[c].sum().to_numpy()
        loss = np.maximum(0, 1 - np.exp(past)) * 100  # per cent lost, gains count as nothing
        T = D.loc[c, c].to_numpy()
        broad, near = price_links(old[c])
        tilts[d] = (c, T, loss)
        rows.append(pd.DataFrame({"day": d, "coin": c, "owners": T @ loss, "price_broad": broad @ loss, "price_near": near @ loss, "past": past * 100, "own_loss": loss, "sd": lr.loc[d - 30 * m.DAY:d - m.DAY, c].std().to_numpy() * 100}))
    return pd.concat(rows, ignore_index=True), tilts


def before(t: pd.DataFrame, y: str) -> pd.Series:
    """Mean of the coin's last eight readings before d (each freed of its day), at least three."""
    z = t[y] - t.groupby("day")[y].transform("mean")
    return z.groupby(t.coin).transform(lambda s: s.shift(1).rolling(BEFORE, min_periods=EARLIER).mean())


# ------------------------------------------------------------------ the one estimate
def free(a: np.ndarray, day: np.ndarray) -> np.ndarray:
    n = np.bincount(day)
    return a - (np.stack([np.bincount(day, a[:, j]) for j in range(a.shape[1])], axis=1) / n[:, None])[day]


def estimate(t: pd.DataFrame, y: str, tilts: dict, draws: int, seed: int) -> dict:
    """y on the owners' loss BESIDE the two price links and the coin's own past, each day's mean taken out; error by calendar months; the same with the map's names exchanged by lot among coins of like size."""
    t = t.assign(before=before(t, y), owners_before=before(t, "owners")).dropna(subset=["before", *OWN, *LINKED, "owners", y]).reset_index(drop=True)
    t = t[t.groupby("day").coin.transform("size") >= 20].reset_index(drop=True)
    day = pd.factorize(t.day)[0]
    month = pd.factorize(t.day.dt.to_period("M"))[0]
    X = free(t[["owners", *LINKED, *OWN]].to_numpy(float), day)
    Y = free(t[[y]].to_numpy(float), day)[:, 0]
    q, _ = np.linalg.qr(X[:, 1:])
    x = X[:, 0] - q @ (q.T @ X[:, 0])
    v = Y - q @ (q.T @ Y)
    b = x @ v / (x @ x)
    e = v - b * x
    g = np.bincount(month, x * e)
    G = len(g)
    se = np.sqrt((g @ g) * G / (G - 1)) / (x @ x)
    h = np.bincount(month, x * x)
    r = t.groupby("day").owners.rank(pct=True)
    gap = float((t.owners[r > .8].groupby(t.day[r > .8]).mean() - t.owners[r <= .2].groupby(t.day[r <= .2]).mean()).mean())
    out = {"b": float(b), "t": float(b / se), "gap": gap, "size": float(np.exp(b * gap) - 1), "low": float(np.exp((b - 2 * se) * gap) - 1), "high": float(np.exp((b + 2 * se) * gap) - 1), "rows": len(t), "days": int(day.max() + 1), "months": G, "months that count": float(h.sum() ** 2 / (h @ h)),
           "left of the owners beside the links": float(x @ x / (X[:, 0] @ X[:, 0]))}
    if draws:
        out["lot"] = float(np.mean(b > lots(t, tilts, q, v, day, draws, seed)))
    return out


def lots(t, tilts, q, v, day, draws, seed) -> np.ndarray:
    """Slopes with the coins' names on the map exchanged by lot within thirds of size. A coin keeps its two lots for all days, so that a wrong map lasts as long as the true one."""
    rng = np.random.default_rng(seed)
    names = sorted(t.coin.unique())
    at = {c: i for i, c in enumerate(names)}
    k1, k2 = rng.random((draws, len(names))), rng.random((draws, len(names)))
    size = t.groupby("coin").size_class.mean()
    S = np.zeros((len(t), draws))
    for d, rows in t.groupby("day").indices.items():
        c, T, loss = tilts[d]
        here = [x in at for x in c]
        full = np.array([size.get(x, .5) for x in c])
        third = (pd.Series(full).rank(method="first", pct=True).to_numpy() * 2.999).astype(int)
        pos = {x: i for i, x in enumerate(c)}
        r = np.array([pos[x] for x in t.coin.to_numpy()[rows]])
        idx = np.array([at[x] if h else -1 for x, h in zip(c, here, strict=True)])
        for z in range(draws):
            p = np.arange(len(c))
            for a in range(3):
                w = np.flatnonzero((third == a) & (idx >= 0))
                p[w[np.argsort(k1[z, idx[w]])]] = w[np.argsort(k2[z, idx[w]])]
            S[rows, z] = (T[np.ix_(p[r], p)] @ loss)
    S = free(S, day)
    S -= q @ (q.T @ S)
    num, xx = S.T @ v, (S * S).sum(axis=0)
    return num / xx


def verdict(r: dict) -> dict:
    return {"1 beside everything, t at least 2.3": r["t"] >= LINE_T, "2 above 95 of 100 maps by lot": r.get("lot", 0) >= LINE_LOT, "3 size, a true 80% more in the highest fifth (reads 73%)": r["size"] >= LINE_SIZE, "4 at least 12 months that count": r["months that count"] >= LINE_MONTHS}


# ------------------------------------------------------------------ invented prices and deposits
def themes(ws: list[dict], part: float, rng) -> dict[str, int]:
    """Nine themes read from the real map, a share of the coins put elsewhere by lot: how far themes of price and circles of owners are the same."""
    from scipy.cluster.hierarchy import fcluster, linkage
    from scipy.spatial.distance import squareform
    c = sorted({x for w in ws for x in w["f"].index})
    s = sum(w["O"].reindex(index=c, columns=c).fillna(0).to_numpy() for w in ws)
    e = sum(w["E"].reindex(index=c, columns=c).fillna(0).to_numpy() for w in ws)
    L = np.log((s + 1) / (e + 1))
    D = L.max() - L
    np.fill_diagonal(D, 0)
    k = fcluster(linkage(squareform(D, checks=False), "average"), 9, "maxclust")
    k = np.where(rng.random(len(c)) < part, k, rng.integers(1, 10, len(c)))
    return dict(zip(c, k, strict=True))


def world(days, ws, listed, kind: str, size: float, part: float, seed: int, shared: bool = True):
    """Daily moves with market, theme and own part; deposits with the level, the scatter and the floor of the old blocks. kind: none | owners | themes (people bring more of a coin when its THEME lost, whoever owns it).
    shared: coins of a theme are alike in level of deposits and in swing, as linked coins were in the old blocks (the skeptic's finding 4)."""
    rng = np.random.default_rng(seed)
    th = themes(ws, part, rng)
    c = list(th)
    k = np.array([th[x] for x in c])
    idx = pd.date_range("2020-09-01", "2024-12-31")
    swing = np.exp(rng.normal(0, .4, 10)[k] * shared + rng.normal(0, .25, len(c)))
    fat = lambda *s: rng.standard_t(4, s) / np.sqrt(2)  # noqa: E731
    lr = pd.DataFrame(.035 * fat(len(idx), 1) * rng.uniform(.7, 1.3, len(c)) + .02 * fat(len(idx), 10)[:, k] + .04 * swing * fat(len(idx), len(c)), idx, c)
    t, tilts = design(days, ws, lr, listed)
    t["trade"], t["busy"], t["size_class"] = rng.normal(size=len(t)), rng.normal(size=len(t)), size_of(t, ws)
    n = len(t)
    level = dict(zip(c, 1.2 * (.8 * rng.normal(size=10)[k] + .6 * rng.normal(size=len(c)) if shared else rng.normal(size=len(c))), strict=True))
    drift = pd.DataFrame(rng.normal(0, .3, (len(set(t.day)), 10)), sorted(set(t.day)))  # a theme's people are busier on some days, for other reasons
    base = np.log(.0045) + t.coin.map(level) + rng.normal(0, 1.34, n) + .01 * t.own_loss + np.array([drift.at[d, th[x]] for d, x in zip(t.day, t.coin, strict=True)])
    if kind == "themes":
        loss = {d: dict(zip(v[0], v[2], strict=True)) for d, v in tilts.items()}
        mean = []
        for d, x in zip(t.day, t.coin, strict=True):
            o = [l for y, l in loss[d].items() if th[y] == th[x] and y != x]
            mean.append(np.mean(o) if o else np.mean(list(loss[d].values())))
        drive = pd.Series(mean)
    else:
        drive = t.owners
    r = drive.groupby(t.day).rank(pct=True)
    gap = (drive[r > .8].groupby(t.day[r > .8]).mean() - drive[r <= .2].groupby(t.day[r <= .2]).mean()).mean()
    y = base + (np.log(1 + size) / gap * drive if kind != "none" else 0)
    t["rest"] = np.log(np.exp(y) + FLOOR)
    return t, tilts


def size_of(t: pd.DataFrame, ws: list[dict]) -> np.ndarray:
    """Number of people of the coin in the latest window known, as a rank within the day."""
    f = {d: known(ws, d)[-1]["f"].people for d in t.day.unique()}
    p = pd.Series([f[d].get(x, 0) for d, x in zip(t.day, t.coin, strict=True)])
    return p.groupby(t.day.to_numpy()).rank(pct=True).to_numpy()


def gate_days() -> list[pd.Timestamp]:
    """Drawn weeks loaded whole (day d) and the two judged days of the old blocks."""
    have = m.whole(m.NEW)
    w = pd.to_datetime(pd.read_csv(m.ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r10_weeks.csv").day)
    o = [pd.Timestamp(s) for s in (m.OLD / "drawn_days.txt").read_text().split()]
    return sorted([d for d in w if {f"{d:%Y-%m-%d}", f"{d - m.DAY:%Y-%m-%d}"} <= have] + [d for i in range(0, len(o), 4) for d in o[i + 1:i + 3]])


def trial(scratch: Path) -> None:
    runs = int(os.environ.get("RUNS", 100))
    ws, days = windows(scratch), gate_days()
    _, ok, _, _ = m.facts()
    print("coins in the nine themes:", sorted(pd.Series(themes(ws, 1.0, np.random.default_rng(0))).value_counts().tolist(), reverse=True), "| days:", len(days), "| days with a map:", sum(bool(known(ws, d)) for d in days))
    for kind, size, part in (("none", 0, .8), ("none", 0, 1.0), ("owners", NEEDED, .8), ("owners", 1.0, .8), ("themes", NEEDED, 1.0), ("themes", 3.0, 1.0)):
        rs = []
        for s in range(runs):
            t, tilts = world(days, ws, ok, kind, size, part, 1000 + s)
            r = estimate(t, "rest", tilts, 40 if s < 20 else 0, s)
            rs.append(r)
        r = pd.DataFrame(rs)
        print(f"{kind} {size:.0%}, themes like circles {part:.0%} | t middle {r.t.median():.1f}, t line in {np.mean(r.t >= LINE_T):.0%} | above the lot line (first 20) {np.mean(r.lot.dropna() >= LINE_LOT):.0%} | size found: 10th, middle, 90th {r['size'].quantile(.1):.0%} {r['size'].median():.0%} {r['size'].quantile(.9):.0%} | size line {np.mean(r['size'] >= LINE_SIZE):.0%}, lines 1 and 3 {np.mean((r.t >= LINE_T) & (r['size'] >= LINE_SIZE)):.0%} | days {r.days.iloc[0]}, rows {r.rows.iloc[0]}, months {r.months.iloc[0]}, that count {r['months that count'].median():.0f} | own share of the owners {r['left of the owners beside the links'].median():.0%} | error of t {r.t.std():.2f}", flush=True)


# ------------------------------------------------------------------ the run
def real(scratch: Path):
    """Past prices and saved deposits. Opens prices: only after the look of events_flow-r10 and on the head's word."""
    import r05_flows as flows
    M = flows.market()
    ws = windows(scratch)
    lr = M["ret"]
    lr = lr[lr.index <= "2024-12-31"]
    use = ["coin", "who", "kind", "usd", "day"]
    dep = pd.concat([pd.read_parquet(m.NEW / "deposits.parquet", columns=use), pd.read_parquet(m.OLD / "step2_drawn_.parquet", columns=use)], ignore_index=True)
    days = sorted(pd.to_datetime(dep.day.unique()))
    t, tilts = design(days, ws, lr, M["ok"])
    med, trade = M["med"].shift(1), M["trade"]
    usual = [med.at[d, c] for d, c in zip(t.day, t.coin, strict=True)]
    wk = trade.rolling(WEEK).mean().shift(1)
    t["trade"], t["busy"] = np.log(usual), np.log([wk.at[d, c] for d, c in zip(t.day, t.coin, strict=True)]) - np.log(usual)
    t["size_class"] = size_of(t, ws)
    one = dep[dep.kind == "one-way"].copy()
    one["who"] = [m.number(a) for a in one.who]
    move = lr.stack().rename("move")
    one["usd"] *= np.exp(-one.set_index(["day", "coin"]).index.map(move).to_numpy(float))  # dollars at the price of the end of d-1
    one = one.dropna(subset=["usd"])
    part = []
    for d, q in one.groupby("day"):
        seen = set(np.concatenate([w["who"] for w in ws if w["end"] <= d - (WEEK + 1) * m.DAY] or [np.array([], np.int64)]))
        part.append(q.assign(map=q.who.isin(seen)))
    g = pd.concat(part).groupby(["day", "coin", "map"]).usd.sum().unstack(fill_value=0)
    i = pd.MultiIndex.from_frame(t[["day", "coin"]])
    each = pd.concat(part).query("~map").groupby(["day", "coin", "who"]).usd.sum().groupby(["day", "coin"]).agg(["size", lambda u: u.max() / u.sum()]).reindex(i).dropna()
    t.attrs["beside"] = {"senders of the rest, middle coin and day": float(each.iloc[:, 0].median()), "share of the largest of them, middle": float(each.iloc[:, 1].median())}
    for name, k in (("rest", False), ("people", True)):
        t[name] = np.log(g[k].reindex(i).fillna(0).to_numpy() / np.array(usual) + FLOOR)
    return t, tilts


def run(scratch: Path) -> None:
    out = NOTES / "cross_asset-r10_gate.json"
    look = m.ROOT / "docs/research/center/departments/events_flow/notes/events_flow-r10_look.json"
    assert look.exists(), "events_flow-r10 has not looked yet"
    assert "--word" in sys.argv, "the head's word is missing"
    assert not out.exists(), "asked already"
    t, tilts = real(scratch)
    r = {"rest": estimate(t, "rest", tilts, 1000, 20270101), "people": estimate(t, "people", tilts, 0, 1)}
    r["beside"] = t.attrs["beside"]
    r["lines"] = verdict(r["rest"])
    r["open"] = all(r["lines"].values())
    out.write_text(json.dumps(r, indent=1, default=float) + "\n")
    print(json.dumps(r, indent=1, default=float))


if __name__ == "__main__":
    {"trial": trial, "run": run}[sys.argv[1]](Path(sys.argv[2]))
