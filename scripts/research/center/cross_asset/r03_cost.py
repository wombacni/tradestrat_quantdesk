"""Cost of a small trade in share perpetuals of Hyperliquid's operator xyz (cross_asset-r03, B).

The plan is the section "Step B" of the round page.
Settings: config/research/ca_weekend_giveback.yaml.

    python r03_cost.py trial            made-up trades with a known cost, no real data
    python r03_cost.py list             contracts on each Sunday (of the bars only start, trades)
    python r03_cost.py real <fills dir> one run on the real trades

All trades lie in locked years. Prices are used only inside `gaps`; no return, direction or ranking
of a contract is computed, printed or stored.

Readings where the plan is silent are marked CHOICE.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
NOTES = ROOT / "docs/research/center/departments/cross_asset/notes"
CFG = yaml.safe_load((ROOT / "config/research/ca_weekend_giveback.yaml").read_text())["cost"]
READINGS = ("line", "before")
STAKES = CFG["stakes"]
COLS = ["time", "coin", "side", "px", "sz", "crossed", "fee", "builder_fee", "oid", "forced_method"]


# ---------------------------------------------------------------- one contract, one window

def orders(fills: pd.DataFrame) -> pd.DataFrame:
    """Rows of the crossing side without forced closings, one row an order (number and time)."""
    f = fills[fills["crossed"].astype(bool) & ~forced(fills["forced_method"])]
    # `fee` includes what a front-end adds for itself (data sheet, part B): taken off
    f = f.assign(usd=f["px"] * f["sz"], fee=f["fee"] - f["builder_fee"].fillna(0.0))
    g = f.groupby(["coin", "time", "oid", "side"], sort=True, observed=True)
    o = g.agg(usd=("usd", "sum"), sz=("sz", "sum"), fee=("fee", "sum")).reset_index()
    o = o[(o["usd"] > 0) & (o["sz"] > 0)]
    o["price"] = o["usd"] / o["sz"]
    o["buy"] = o["side"].astype(str).str.upper().str[0].eq("B")
    return o


def forced(col: pd.Series) -> pd.Series:
    """True where the row belongs to a forced closing (the mark is empty otherwise)."""
    if col.dtype == bool:
        return col
    s = col.astype("string").str.strip().str.lower()
    return s.notna() & ~s.isin(["", "none", "null", "nan", "false", "{}"])


def seconds(t: pd.Series) -> np.ndarray:
    return (pd.to_datetime(t, utc=True) - pd.Timestamp("2025-01-01", tz="UTC")).dt.total_seconds() \
        .round(3).to_numpy()


def gaps(o: pd.DataFrame) -> pd.DataFrame:
    """Gap of each order against the other side's small orders, both readings, share of price."""
    t, p, buy = seconds(o["time"]), o["price"].to_numpy(), o["buy"].to_numpy()
    small = o["usd"].to_numpy() < CFG["small_usd"]
    out = {r: np.full(len(o), np.nan) for r in READINGS}
    lim = CFG["max_gap_seconds"]
    for side in (True, False):
        me = np.flatnonzero(buy == side)
        ref = small & (buy != side)
        if not len(me) or not ref.any():
            continue
        # CHOICE: several orders of the other side at one instant: the one with the larger gap
        by = pd.Series(p[ref]).groupby(t[ref])
        level = by.min() if side else by.max()
        rt, rp = level.index.to_numpy(), level.to_numpy()
        # CHOICE: an order at the very same instant is neither before nor after
        i0 = np.searchsorted(rt, t[me], "left") - 1
        i1 = np.searchsorted(rt, t[me], "right")
        ok0 = i0 >= 0
        ok1 = i1 < len(rt)
        t0, p0 = rt[np.maximum(i0, 0)], rp[np.maximum(i0, 0)]
        t1, p1 = rt[np.minimum(i1, len(rt) - 1)], rp[np.minimum(i1, len(rt) - 1)]
        ok0 &= t[me] - t0 <= lim
        ok1 &= t1 - t[me] <= lim
        sign = 1.0 if side else -1.0
        span = np.where(t1 > t0, t1 - t0, 1.0)
        line = p0 + (p1 - p0) * (t[me] - t0) / span
        for name, level_, ok in (("line", line, ok0 & ok1), ("before", p0, ok0)):
            # CHOICE: share of the smaller of the two prices
            g = sign * (p[me] - level_) / np.minimum(p[me], level_)
            out[name][me[ok]] = g[ok]
    return pd.DataFrame({"usd": o["usd"].to_numpy(), "buy": buy, **out})


def two_sided(g: pd.Series, buy: pd.Series) -> float:
    """Mean of the buyers' mean and the sellers' mean; empty if one side is missing."""
    return float((g[buy].mean() + g[~buy].mean()) / 2)


def measure(fills: pd.DataFrame) -> dict:
    """Costs a side of one contract in one window; empty where the plan's counts are not reached."""
    row: dict = {"orders": 0, "small_buys": 0, "small_sells": 0}
    row |= {"fee_rate": np.nan, "fee_top": np.nan}
    row |= {f"n{k}_{r}": 0 for k in STAKES for r in READINGS}
    row |= {f"small_{r}": np.nan for r in READINGS}
    row |= {f"{a}{k}_{r}": np.nan for k in STAKES for r in READINGS for a in ("m", "raw")}
    o = orders(fills) if len(fills) else pd.DataFrame()
    if not len(o):
        return row
    row["orders"] = len(o)
    rate = o["fee"] / o["usd"]
    row["fee_rate"] = float(rate.median())
    row["fee_top"] = float(rate[o["usd"] >= CFG["fee_min_usd"]].max())
    g = gaps(o)
    small = g[g["usd"] < CFG["small_usd"]]
    row["small_buys"] = int(small["buy"].sum())
    row["small_sells"] = int((~small["buy"]).sum())
    for r in READINGS:
        s = small[small[r].notna()]
        # CHOICE: "at least five of each" counts orders that have a gap
        if min(int(s["buy"].sum()), int((~s["buy"]).sum())) < CFG["min_side"]:
            continue
        half = two_sided(s[r], s["buy"]) / 2
        # CHOICE: a negative half counts as zero
        row[f"small_{r}"] = floor = max(half, 0.0)
        for k in STAKES:
            b = g[g["usd"].between(k / 2, k * 2) & g[r].notna()]
            row[f"n{k}_{r}"] = len(b)
            # CHOICE: five together, at least one of each side, sides with equal weight
            if len(b) < CFG["min_stake"] or b["buy"].all() or not b["buy"].any():
                continue
            row[f"raw{k}_{r}"] = raw = two_sided(b[r], b["buy"]) - floor
            row[f"m{k}_{r}"] = max(raw, floor)
    return row


# ---------------------------------------------------------------- charging what is not measured

def charge(t: pd.DataFrame) -> pd.DataFrame:
    """Fill the windows without a measure by the plan's rule. Pool: every row of the same kind of
    window in `t` (CHOICE: also contracts below the floor of 50 trades)."""
    t = t.copy()
    for r in READINGS:
        for k in STAKES:
            m, s = t[f"m{k}_{r}"], t[f"small_{r}"]
            state = np.where(m.notna(), "measured", np.where(s.notna(), "size_missing", "nothing"))
            cost, stress = m.copy(), m.fillna(CFG["stress_side"])
            for w in t["window"].unique():
                at = t["window"] == w
                have = at & m.notna()
                extra = (m - s)[have]
                add = np.percentile(extra, CFG["size_missing_pct"]) if have.any() else np.nan
                top = np.percentile(m[have], CFG["nothing_pct"]) if have.any() else 0.0
                worst = max(top, CFG["nothing_floor"])
                miss = at & (state == "size_missing")
                cost[miss] = s[miss] + add if have.any() else np.maximum(s[miss], worst)
                cost[at & (state == "nothing")] = worst
            t[f"state{k}_{r}"], t[f"cost{k}_{r}"], t[f"stress{k}_{r}"] = state, cost, stress
    # the cheap mode never charges above 0.009%, so the highest rate tells the two modes apart
    low = t["fee_top"].notna() & (t["fee_top"] < CFG["fee_top_cut"])
    t["fee_mode"] = np.where(low, "low", "dear")
    t["plan_rule_low"] = t["fee_rate"].notna() & (t["fee_rate"] < CFG["fee_cut"])
    t.loc[t["fee_top"].isna(), "fee_mode"] = "not_measured_dear"
    t["fee"] = np.where(low, CFG["fee_low"], CFG["fee_high"])
    return t


def trips(t: pd.DataFrame, k: int, r: str, what: str = "cost", dear: bool = False) -> pd.Series:
    """Round trip by weekend and contract: both windows and two fees."""
    fee = CFG["fee_high"] if dear else t["fee"]
    s = (t[f"{what}{k}_{r}"] + fee).groupby([t["weekend"], t["contract"]]).agg(["sum", "size"])
    if (s["size"] != 2).any():
        raise SystemExit("a contract without both windows")
    return s["sum"]


def split(t: pd.DataFrame, k: int, r: str, what: str) -> dict:
    """The mean round trip in parts: measured, charged for the unmeasured, fees."""
    m, cost = t[f"m{k}_{r}"], t[f"{what}{k}_{r}"]
    got = m.fillna(t[f"small_{r}"] if what == "cost" else 0.0).fillna(0.0)
    parts = {"measured": got, "charge": cost - got, "fee": t["fee"]}
    keys = [t["weekend"], t["contract"]]
    return {a: float(by_weekend(x.groupby(keys).sum()).mean()) for a, x in parts.items()}


def by_weekend(s: pd.Series) -> pd.Series:
    return s.groupby(level="weekend").mean()


# ---------------------------------------------------------------- contracts of a Sunday

def contracts() -> pd.DataFrame:
    """US shares of xyz by weekend; `listed`: with the floor of trades. Reads only start, trades."""
    m = pd.read_csv(NOTES / "cross_asset-r03_markets.csv", usecols=["venue", "market", "kind"])
    names = m.loc[(m["venue"] == CFG["venue"]) & (m["kind"] == CFG["kind"]), "market"]
    bars = Path(os.environ["QUANTDESK_STORE"]) / "ext/ca_nonstock_perps/bars_2h"
    rows, none = [], []
    h = pd.Timedelta(hours=1)
    for name in sorted(names):
        path = bars / (name.replace(":", "_") + ".parquet")
        if not path.exists():
            none.append(name)
            continue
        n = pd.read_parquet(path, columns=["start", "trades"]).set_index("start")["trades"]
        for sunday, _, _ in CFG["weekends"]:
            sun = pd.Timestamp(sunday, tz="UTC")
            sat, rank = sun - 24 * h, sun + 18 * h
            if n.index[0] > rank - pd.Timedelta(days=CFG["min_age_days"]):
                continue
            if n.get(sat - 2 * h, 0) < 1 or n.get(rank - 2 * h, 0) < 1:
                continue
            total = int(n[(n.index >= sat) & (n.index < rank)].sum())
            rows.append((sunday, name, total, total >= CFG["min_trades"]))
    print(f"US shares of xyz: {len(names)}, without a file of bars: {len(none)} {none}")
    return pd.DataFrame(rows, columns=["weekend", "contract", "trades_weekend", "listed"])


def windows() -> list[tuple[str, str, pd.Timestamp]]:
    out = []
    for sunday, day, hour in CFG["weekends"]:
        out.append((sunday, "sunday", pd.Timestamp(sunday, tz="UTC")
                    + pd.Timedelta(hours=CFG["sunday_hour"])))
        out.append((sunday, "opening", pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=hour)))
    return out


# ---------------------------------------------------------------- real trades

def load(folder: Path, start: pd.Timestamp, names: set[str]) -> pd.DataFrame:
    """Trades of one window: from the files whose name carries its day and one of its two hours."""
    parts = []
    for hour in (start, start + pd.Timedelta(hours=1)):
        for tag in {f"{hour:%Y-%m-%d}_{hour.hour}", f"{hour:%Y-%m-%d}_{hour.hour:02d}"}:
            path = folder / f"{tag}.parquet"
            if path.exists():
                f = pd.read_parquet(path, columns=COLS)
                parts.append(f[f["coin"].isin(names)])
    if not parts:
        raise SystemExit(f"no trades for the window {start}")
    f = pd.concat(parts, ignore_index=True)
    f["time"] = pd.to_datetime(f["time"], utc=True)
    f = f[(f["time"] >= start) & (f["time"] < start + pd.Timedelta(hours=2))]
    for c in ("px", "sz", "fee", "builder_fee"):
        f[c] = f[c].astype(float)
    return f


def real(folder: Path) -> None:
    c = contracts()
    rows, seen = [], []
    for weekend, kind, start in windows():
        want = c[c["weekend"] == weekend]
        f = load(folder, start, set(want["contract"]))
        minutes = f["time"].dt.floor("min").nunique()
        seen.append((weekend, kind, f["time"].min(), f["time"].max(), minutes))
        parts = dict(list(f.groupby(f["coin"].astype(str))))
        for w in want.itertuples():
            row = measure(parts.get(w.contract, f.iloc[:0]))
            rows.append({"weekend": weekend, "contract": w.contract, "window": kind,
                         "listed": w.listed, "trades_weekend": w.trades_weekend, **row})
    t = charge(pd.DataFrame(rows))
    print("\nWindows: first and last trade, minutes of 120 with a trade")
    for weekend, kind, a, b, n in seen:
        print(f"  {weekend} {kind:8s} {a:%m-%d %H:%M} to {b:%m-%d %H:%M}  {n}")
    report(t)
    keep = ["weekend", "contract", "window", "listed", "trades_weekend", "orders", "small_buys",
            "small_sells", "fee_mode"]
    keep += [f"{a}{k}_{r}" for k in STAKES for r in READINGS
             for a in ("n", "state", "cost", "stress")]
    keep += [f"small_{r}" for r in READINGS]
    private = Path(os.environ["QUANTDESK_STORE"]) / "ext/ca_nonstock_perps/notes"
    t[keep].round(7).to_csv(private / "cross_asset-r03_cost.csv", index=False)


def report(t: pd.DataFrame) -> None:
    main = t[t["listed"]]
    big = STAKES[-1]
    line = "{:58s}" + "{:>10s}" * 2
    print("\nPer cent of the stake. " + line.format("Mean round trip", *READINGS).strip())

    def show(label, f):
        v = [f(r) for r in READINGS]
        print(line.format(label, *[f"{100 * x:.3f}" for x in v]))
        return v

    def mean(tab, k, what="cost", dear=False, weekends=None):
        def f(r):
            w = by_weekend(trips(tab, k, r, what, dear))
            return float((w if weekends is None else w.iloc[-weekends:]).mean())
        return f

    v = show("DECIDES: 2,500 dollars, contracts then 12 weekends", mean(main, big))
    s = show(f"  the same, {100 * CFG['stress_side']:.2f}% a side where not measured",
             mean(main, big, "stress"))
    share = {r: float((main[f"state{big}_{r}"] != "measured").mean()) for r in READINGS}
    show("  share of contract-windows not measured, per cent", lambda r: share[r])
    over = any(x > CFG["stress_share"] for x in share.values())
    final = max(s) if over else max(v)
    print(f"  more than a third not measured: {over}. Figure: {100 * final:.3f}%, "
          f"limit {100 * CFG['close_above']:.2f}%: "
          + ("ABOVE, card closed" if final > CFG["close_above"] else "not above"))

    print("\nBeside it")
    show("1,000 dollars", mean(main, STAKES[0]))
    show("dearer fee for every contract", mean(main, big, dear=True))
    show("last six weekends", mean(main, big, weekends=6))
    show("all contracts, without the floor of 50 trades", mean(t, big))
    show("  the same, 0.50% a side where not measured", mean(t, big, "stress"))
    n = main.drop_duplicates(["weekend", "contract"]).set_index(["weekend", "contract"])
    n = n["trades_weekend"]
    third = np.ceil(3 * n.groupby(level="weekend").rank(method="first")
                    / n.groupby(level="weekend").transform("size")).astype(int)
    for i, label in ((1, "fewest"), (2, "middle"), (3, "most")):
        show(f"third with {label} trades of the weekend",
             lambda r, i=i: float(by_weekend(trips(main, big, r)[third == i]).mean()))

    print("\nBy window, a side, without fee, mean of weekends")
    for w in ("sunday", "opening"):
        for k in STAKES:
            x = main[main["window"] == w]
            show(f"{w}, {k} dollars",
                 lambda r, x=x, k=k: float(x.groupby("weekend")[f"cost{k}_{r}"].mean().mean()))
    print("\nMeasured, size missing, nothing (contract-windows of the list, 2,500 dollars)")
    for r in READINGS:
        for w in ("sunday", "opening"):
            st = main.loc[main["window"] == w, f"state{big}_{r}"].value_counts()
            print(f"  {r:7s}{w:9s}", *[f"{a} {int(st.get(a, 0))}"
                                       for a in ("measured", "size_missing", "nothing")])
    print("\nFee held, contract-windows:", main["fee_mode"].value_counts().to_dict())
    other = main["plan_rule_low"] != (main["fee_mode"] == "low")
    print("  read otherwise by the middle rate below 0.03%:", int(other.sum()))
    print("\nWhat the figure is made of, both windows, 2,500 dollars, points of a per cent")
    for what in ("cost", "stress"):
        print("  " + ("the plan's charge" if what == "cost" else "0.50% a side where not measured"))
        for r in READINGS:
            parts = split(main, big, r, what)
            print(f"    {r:7s}", ", ".join(f"{a} {100 * x:.3f}" for a, x in parts.items()),
                  f"= {100 * sum(parts.values()):.3f}")
    print("\nBy weekend: contracts in the list, without the floor, not measured %, round trip %")
    for r in READINGS:
        print(f"  {r}")
        w = by_weekend(trips(main, big, r))
        for d, x in w.items():
            a, b = main[main["weekend"] == d], t[t["weekend"] == d]
            miss = 100 * float((a[f"state{big}_{r}"] != "measured").mean())
            print(f"    {d}  {a['contract'].nunique():3d} {b['contract'].nunique():3d}"
                  f"  {miss:5.1f}  {100 * x:.3f}")
    q = trips(main, big, "line").quantile([0.1, 0.5, 0.9]).tolist()
    z = trips(main, big, "before").quantile([0.1, 0.5, 0.9]).tolist()
    print("\nSpread over contracts and weekends, 10th, 50th, 90th percentile:",
          "line", [round(100 * x, 3) for x in q], "before", [round(100 * x, 3) for x in z])


# ---------------------------------------------------------------- made-up trades

def made_up(rng, half, per_side=120, big=30, drift=0.0, follow=0.5, jumps=0, jump=0.005, swing=0.0,
            extra=0.0, push=0.0, fills=3, runs=0.0, block=0.1):
    """Two hours of trades of one contract and the true cost of its orders in each stake's band.

    An order of x dollars pays half + extra * x / 2500 against the middle price just before it and
    moves the middle for good by push times that size part. drift and swing: move of the middle over
    the window (swing is random). follow: share of buys. runs: chance that a side repeats the last.
    """
    n = rng.poisson(2 * per_side)
    nb = rng.poisson(big)
    time = np.sort(rng.uniform(0, 7200, n + nb))
    time = np.round(np.round(time / block) * block, 3)
    usd = np.where(rng.permutation(n + nb) < n, np.exp(rng.normal(5.3, 1.0, n + nb)).clip(12, 990),
                   np.exp(rng.uniform(np.log(1000), np.log(5000), n + nb)))
    buy = rng.uniform(size=n + nb) < follow
    for i in range(1, n + nb):
        if rng.uniform() < runs:
            buy[i] = buy[i - 1]
    sign = np.where(buy, 1.0, -1.0)
    step = np.diff(np.r_[0.0, time])
    log = drift * time / 7200 + np.cumsum(rng.normal(0, 1, n + nb) * swing * np.sqrt(step / 7200))
    for at in rng.uniform(0, 7200, jumps):
        log += (time >= at) * jump * rng.choice([-1, 1])
    size = extra * usd / 2500
    moved = np.cumsum(sign * push * size) - sign * push * size
    mid = 100 * np.exp(log + moved)
    true = half + size
    price = mid * (1 + sign * true)
    rows = []
    start = pd.Timestamp("2026-01-01", tz="UTC")
    for i in range(n + nb):
        k = rng.integers(1, fills + 1)
        w = rng.dirichlet(np.ones(k))
        off = np.linspace(-1, 1, k) * size[i] * 0.5 if k > 1 else np.zeros(1)
        off = off - (off * w).sum()
        for j in range(k):
            px = price[i] * (1 + sign[i] * off[j])
            r = (start + pd.Timedelta(seconds=time[i]), "xyz:MADE", "B" if buy[i] else "A", px,
                 usd[i] * w[j] / px)
            rows.append((*r, True, 0.00034 * usd[i] * w[j], 0.00025 * usd[i] * w[j],
                         i + 1, None))
            other = "A" if buy[i] else "B"
            rows.append((*r[:2], other, *r[3:], False, 0.0, 0.0, 10**6 + len(rows), None))
    # forced closings far off the price: must be left out
    for i in range(3):
        rows.append((start + pd.Timedelta(seconds=1000.0 * (i + 1)), "xyz:MADE", "A", 80.0, 5.0,
                     True, 0.04, 0.0, 2 * 10**6 + i, "market"))
    f = pd.DataFrame(rows, columns=COLS)
    truth = {"small": float(true[usd < 1000].mean()) if n else np.nan}
    for k in STAKES:
        band = (usd >= k / 2) & (usd <= 2 * k)
        truth[k] = float(true[band].mean()) if band.any() else half + extra * k / 2500
    return f, truth


CASES = {
    "half 0.05%, quiet": {"half": 0.0005},
    "half 0.30%, quiet": {"half": 0.0030},
    "0.05%, price drifts 3% in the window": {"half": 0.0005, "drift": 0.03},
    "0.30%, price drifts 3%": {"half": 0.0030, "drift": 0.03},
    "0.05%, drift 3%, 70% are buyers": {"half": 0.0005, "drift": 0.03, "follow": 0.7},
    "0.05%, ten jumps of 0.5%": {"half": 0.0005, "jumps": 10},
    "0.30%, ten jumps of 0.5%": {"half": 0.0030, "jumps": 10},
    "0.05%, random swing 2%": {"half": 0.0005, "swing": 0.02},
    "0.05%, size costs, no push": {"half": 0.0005, "extra": 0.0006},
    "0.05%, size costs and pushes twice that": {"half": 0.0005, "extra": 0.0006, "push": 2.0},
    "0.30%, size costs and pushes twice that": {"half": 0.0030, "extra": 0.0020, "push": 2.0},
    "0.10%, push, sides in runs, swing 1%": {"half": 0.0010, "extra": 0.0006, "push": 2.0,
                                             "runs": 0.5, "swing": 0.01},
    "thin: 12 a side, 0.15%, swing 1%": {"half": 0.0015, "per_side": 12, "big": 6, "swing": 0.01,
                                         "extra": 0.0010, "push": 1.0},
    "thinner: 5 a side, 0.25%, swing 1%": {"half": 0.0025, "per_side": 5, "big": 2, "swing": 0.01,
                                           "extra": 0.0015, "push": 1.0},
}


def trial(count: int = 400) -> None:
    rng = np.random.default_rng(20261229)
    print(f"Made-up trades, {count} contract-windows a case. Per cent a side. By reading: truth, "
          "mean measured, miss (share measured) [miss without the rule 'never below the small "
          "order's cost']")
    all_rows = []
    for label, case in CASES.items():
        rows, truth = [], []
        for _ in range(count):
            f, tr = made_up(rng, **case)
            rows.append(measure(f))
            truth.append(tr)
        t, tr = pd.DataFrame(rows), pd.DataFrame(truth)
        print(f"\n{label}")
        for name in ("small", *STAKES):
            text = f"  {name!s:6s}"
            means = []
            for r in READINGS:
                m = t[f"small_{r}" if name == "small" else f"m{name}_{r}"]
                ok = m.notna()
                if not ok.any():
                    text += f"  {r}: never measured"
                    continue
                a, b = 100 * tr.loc[ok, name].mean(), 100 * m[ok].mean()
                means.append((b, a))
                text += f"  {r}: {a:.3f} {b:.3f} {b - a:+.3f} ({100 * ok.mean():.0f}%)"
                if name != "small":
                    raw = 100 * t.loc[ok, f"raw{name}_{r}"].mean()
                    text += f" [{raw - a:+.3f}]"
            if means:
                b, a = max(means)
                bad = [w for w, x in (("a fifth", abs(b - a) > a / 5), ("0.03", abs(b - a) > 0.03))
                       if x]
                text += f"  larger: {b - a:+.3f}"
                text += f"  MISS over {' and '.join(bad)}" if bad else ""
            print(text)
        t["case"] = label
        t["truth"] = tr[STAKES[-1]]
        all_rows.append(t)

    print("\nCharging rule on a mixed set (quiet, pushing, thin, thinner cases, 20 windows without "
          "a trade counted with the thinner truth)")
    t = pd.concat(all_rows[-6:], ignore_index=True)
    empty = pd.DataFrame([measure(pd.DataFrame(columns=COLS))] * 20)
    empty["case"], empty["truth"] = "no trades", 0.0040
    t = pd.concat([t, empty], ignore_index=True)
    t["window"] = "sunday"
    t = charge(t)
    big = STAKES[-1]
    for r in READINGS:
        g = t.groupby("case", sort=False)
        for c, x in g:
            st = x[f"state{big}_{r}"].value_counts().to_dict()
            print(f"  {r:7s}{c:42s} truth {100 * x['truth'].mean():.3f}  charged "
                  f"{100 * x[f'cost{big}_{r}'].mean():.3f}  {st}")
    fee = t.groupby("case", sort=False)["fee_mode"].agg(lambda s: s.value_counts().to_dict())
    print("  fee mode, no trades:", fee["no trades"], "others, low fee plus a front-end's:",
          fee.iloc[0])

    a, _ = made_up(np.random.default_rng(1), 0.001, fills=4)
    o = orders(a)
    whole = o.assign(px=o["price"], crossed=True, builder_fee=0.0, forced_method=None)[COLS]
    x, y = measure(a), measure(whole)
    same = all(np.isclose(x[c], y[c], equal_nan=True) for c in x)
    print(f"\nOrders in several rows give the same figures as the same orders in one row: {same}")


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "trial":
        trial()
    elif what == "list":
        c_ = contracts()
        print(c_.groupby("weekend")["listed"].agg(["sum", "size"]).to_string())
    elif what == "real":
        real(Path(sys.argv[2]))
    else:
        raise SystemExit(__doc__)
