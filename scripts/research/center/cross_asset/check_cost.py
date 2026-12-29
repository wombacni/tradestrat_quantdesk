"""Checker's recomputation of cross_asset-r03 step B: cost of a round trip.

Written from the plan on the round page only. Prints costs, counts, shares and fees; no price,
return, direction or ranking. Readings: notes/cross_asset-r03_cost_checker.md.
"""

from __future__ import annotations

import argparse
import csv
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data/store"))
BARS = STORE / "ext/ca_nonstock_perps/bars_2h"
MARKETS = ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r03_markets.csv"
SCRATCH = Path("/private/tmp/claude-501/s/348917095205/scratchpad/cross_asset-r03")
FILLS = SCRATCH / "fills"
OUT = SCRATCH / "checker"

# Sunday, closing day, first hour of the opening window (UTC)
WEEKENDS = [
    ("2025-12-07", "2025-12-08", 16),
    ("2026-01-11", "2026-01-12", 16),
    ("2026-02-08", "2026-02-09", 16),
    ("2026-03-29", "2026-03-30", 14),
    ("2026-04-19", "2026-04-20", 14),
    ("2026-05-31", "2026-06-01", 14),
    ("2026-06-14", "2026-06-15", 14),
    ("2026-07-12", "2026-07-13", 14),
    ("2026-08-02", "2026-08-03", 14),
    ("2026-09-06", "2026-09-08", 14),
    ("2026-10-04", "2026-10-05", 14),
    ("2026-11-29", "2026-11-30", 16),
]
STAKES = (1000, 2500)
FIVE_MIN_MS = 300_000

# Readings that can be switched for the sensitivity runs; the first value is the main one.
MAIN = {
    "strict": True,  # neighbours strictly before / after
    "stake_equal_line": False,  # stake mean with equal side weight in the line reading
    "stake_equal_last": True,  # the same in the second reading
    "fee_if_unmeasured": True,  # unmeasured contract-window pays 0.090%
    "pool_by_weekend": False,  # percentiles within the weekend instead of all twelve
    # the quant's choices, switched on only after my figures were saved (--reconcile)
    "fee_top_rate": False,  # cheap mode told by the highest rate of orders of 100 dollars or more
    "stake_both_sides": False,  # stake band needs a buyer and a seller
    "pool_all": False,  # percentiles also over contracts below the floor of 50
    "same_ms_widest": False,  # reference: widest price of a millisecond, gap over lower price
}

# cumulative path from my readings to the quant's
RECONCILE = [
    ("fee read from the trades also where cost is unmeasured", "fee_if_unmeasured", False),
    ("fee mode by highest rate (orders >= 100 dollars)", "fee_top_rate", True),
    ("stake band needs both sides", "stake_both_sides", True),
    ("line reading: stake mean with equal side weight", "stake_equal_line", True),
    ("percentile pool with contracts below the floor", "pool_all", True),
    ("same-millisecond reference and price base", "same_ms_widest", True),
]


def us_shares() -> list[str]:
    with MARKETS.open() as fh:
        rows = list(csv.DictReader(fh))
    return sorted(r["name"] for r in rows if r["venue"] == "hl:xyz" and r["kind"] == "us_share")


def contract_list() -> pd.DataFrame:
    """Contracts of each drawn Sunday, from bar starts and trade counts only."""
    bars = {}
    for name in us_shares():
        path = BARS / f"xyz_{name}.parquet"
        if path.exists():
            bars[name] = pd.read_parquet(path, columns=["start", "trades"])
    out = []
    for i, (sunday, _, _) in enumerate(WEEKENDS):
        sun = pd.Timestamp(sunday, tz="UTC")
        sat = sun - pd.Timedelta(days=1)
        for name, b in bars.items():
            start, trades = b["start"], b["trades"]
            old = start.min() <= sun + pd.Timedelta(hours=18) - pd.Timedelta(days=14)
            fri = trades[start == sat - pd.Timedelta(hours=2)].sum()
            rank = trades[start == sun + pd.Timedelta(hours=16)].sum()
            if not (old and fri > 0 and rank > 0):
                continue
            n = int(trades[(start >= sat) & (start < sun + pd.Timedelta(hours=18))].sum())
            out.append((i, sunday, name, n))
    return pd.DataFrame(out, columns=["w", "sunday", "name", "n_trades"])


def load_window(w: int, kind: str) -> pd.DataFrame:
    sunday, closing, hour = WEEKENDS[w]
    day, h = (sunday, 20) if kind == "sun" else (closing, hour)
    d = pd.read_parquet(FILLS / f"{day}_{h:02d}.parquet")
    lo = pd.Timestamp(day, tz="UTC") + pd.Timedelta(hours=h)
    d = d[(d["time"] >= lo) & (d["time"] < lo + pd.Timedelta(hours=2))]
    d = d[d["coin"].str.startswith("xyz:")]
    d = d[d["crossed"] & d["forced_method"].isna()].copy()
    d["ms"] = d["time"].astype("datetime64[ms, UTC]").astype("int64")
    d["usd"] = d["px"] * d["sz"]
    d["name"] = d["coin"].str[4:]
    return d


def orders_of(d: pd.DataFrame) -> pd.DataFrame:
    g = d.groupby(["name", "oid", "ms"], sort=False)
    assert int(g["side"].nunique().max()) == 1
    o = g.agg(side=("side", "first"), usd=("usd", "sum"), sz=("sz", "sum")).reset_index()
    o["px"] = o["usd"] / o["sz"]
    return o


def add_gaps(o: pd.DataFrame, strict: bool, widest: bool = False) -> pd.DataFrame:
    """Gap of each order of one contract-window: line reading and last-before reading."""
    o = o.sort_values("ms", kind="stable").reset_index(drop=True)
    line = np.full(len(o), np.nan)
    last = np.full(len(o), np.nan)
    ms, px = o["ms"].to_numpy(), o["px"].to_numpy()
    for side, other, sign in (("B", "A", 1.0), ("A", "B", -1.0)):
        ref = o[(o["side"] == other) & (o["usd"] < 1000)].groupby("ms")["px"]
        ref = (ref.min() if side == "B" else ref.max()) if widest else ref.mean()
        idx = np.flatnonzero((o["side"] == side).to_numpy())
        if len(ref) == 0 or len(idx) == 0:
            continue
        rt, rp = ref.index.to_numpy(), ref.to_numpy()
        t = ms[idx]
        before = np.searchsorted(rt, t, side="left" if strict else "right") - 1
        after = np.searchsorted(rt, t, side="right" if strict else "left")
        has_b = before >= 0
        has_b[has_b] = t[has_b] - rt[before[has_b]] <= FIVE_MIN_MS
        has_a = after < len(rt)
        has_a[has_a] = rt[after[has_a]] - t[has_a] <= FIVE_MIN_MS
        j = idx[has_b]
        r0 = rp[before[has_b]]
        last[j] = sign * (px[j] - r0) / (np.minimum(px[j], r0) if widest else px[j])
        both = has_b & has_a
        b, a = before[both], after[both]
        span = (rt[a] - rt[b]).astype(float)
        frac = np.divide(t[both] - rt[b], span, out=np.zeros_like(span), where=span > 0)
        j = idx[both]
        r1 = rp[b] + frac * (rp[a] - rp[b])
        line[j] = sign * (px[j] - r1) / (np.minimum(px[j], r1) if widest else px[j])
    return o.assign(line=line, last=last)


def side_mean(x: pd.DataFrame, col: str, equal: bool) -> float:
    if not equal:
        return float(x[col].mean())
    return float(x.groupby("side")[col].mean().mean())


def measure(o: pd.DataFrame, col: str, equal: bool, both: bool = False) -> dict:
    """Small cost and stake costs of one contract-window in one reading (NaN = not measured)."""
    o = o[o[col].notna()]
    small = o[o["usd"] < 1000]
    n = small["side"].value_counts()
    nb, na = int(n.get("B", 0)), int(n.get("A", 0))
    res = {"n_small_buy": nb, "n_small_sell": na, "small": np.nan}
    if nb >= 5 and na >= 5:
        res["small"] = max(0.0, side_mean(small, col, True) / 2)
    for s in STAKES:
        x = o[(o["usd"] >= s / 2) & (o["usd"] <= 2 * s)]
        res[f"n_{s}"] = len(x)
        res[f"raw_{s}"] = np.nan
        sided = not both or x["side"].nunique() == 2
        if len(x) >= 5 and sided and not np.isnan(res["small"]):
            res[f"raw_{s}"] = max(side_mean(x, col, equal) - res["small"], res["small"])
    return res


def all_windows(lst: pd.DataFrame, opt: dict) -> pd.DataFrame:
    """One row per contract, window and reading, for all contracts of the list."""
    rows = []
    for w in range(len(WEEKENDS)):
        names = lst[lst["w"] == w]
        for kind in ("sun", "open"):
            d = load_window(w, kind)
            d = d[d["name"].isin(set(names["name"]))]
            d = d.assign(rate=(d["fee"] - d["builder_fee"].fillna(0)) / d["usd"])
            rate = d.groupby("name")["rate"].median()
            paid = d.assign(net=d["fee"] - d["builder_fee"].fillna(0))
            paid = paid.groupby(["name", "oid", "ms"])[["net", "usd"]].sum()
            paid = paid[paid["usd"] >= 100]
            top = (paid["net"] / paid["usd"]).groupby("name").max()
            gapped = {
                name: add_gaps(g, opt["strict"], opt["same_ms_widest"])
                for name, g in orders_of(d).groupby("name")
            }
            empty = pd.DataFrame(columns=["side", "usd", "line", "last"])
            for c in names.itertuples():
                o = gapped.get(c.name, empty)
                med = rate.get(c.name, np.nan)
                for col in ("line", "last"):
                    r = measure(o, col, opt[f"stake_equal_{col}"], opt["stake_both_sides"])
                    r.update(w=w, sunday=c.sunday, name=c.name, n_trades=c.n_trades,
                             kind=kind, reading=col, n_orders=len(o), mid_rate=med,
                             top_rate=top.get(c.name, np.nan))
                    rows.append(r)
    return pd.DataFrame(rows)


def fill_in(x: pd.DataFrame, stake: int, opt: dict) -> pd.DataFrame:
    """Charge for unmeasured cases, and the fee, for one set of contracts."""
    x = x.copy()
    x["measured"] = x[f"raw_{stake}"].notna()
    x["cost"] = x[f"raw_{stake}"]
    x["why"] = np.where(x["measured"], "measured",
                        np.where(x["small"].notna(), "size", "nothing"))
    by = ["reading", "kind"] + (["w"] if opt["pool_by_weekend"] else [])
    for key, g in x.groupby(by):
        m = g[g["measured"]]
        p75 = np.percentile(m[f"raw_{stake}"] - m["small"], 75)
        p90 = max(np.percentile(m[f"raw_{stake}"], 90), 0.0025)
        sel = np.ones(len(x), bool)
        for col, v in zip(by, key, strict=True):
            sel &= (x[col] == v).to_numpy()
        a, b = sel & (x["why"] == "size"), sel & (x["why"] == "nothing")
        x.loc[a, "cost"] = x.loc[a, "small"] + p75
        x.loc[b, "cost"] = p90
    rate, cut = ("top_rate", 0.0001) if opt["fee_top_rate"] else ("mid_rate", 0.0003)
    tier = np.where(x[rate] < cut, 0.00009, 0.0009)
    unknown = x[rate].isna()
    if opt["fee_if_unmeasured"]:
        unknown = unknown | ~x["measured"]
    x["fee"] = np.where(unknown, 0.0009, tier)
    x["cost50"] = np.where(x["measured"], x["cost"], 0.005)
    return x


def mean_over_weekends(t: pd.DataFrame, col: str) -> tuple[float, pd.Series]:
    by = t.groupby("w")[col].mean()
    return float(by.mean()), by


def round_trips(x: pd.DataFrame) -> pd.DataFrame:
    """Sum of the two windows per contract and reading, in per cent."""
    x = x.assign(trip=(x["cost"] + x["fee"]) * 100, trip50=(x["cost50"] + x["fee"]) * 100,
                 dear=(x["cost"] + 0.0009) * 100, dear50=(x["cost50"] + 0.0009) * 100)
    cols = ["trip", "trip50", "dear", "dear50"]
    return x.groupby(["reading", "w", "name", "n_trades"])[cols].sum().reset_index()


def evaluate(win: pd.DataFrame, lst: pd.DataFrame, stake: int, floor: bool, opt: dict) -> dict:
    keep = lst[lst["n_trades"] >= 50] if floor else lst
    keys = set(zip(keep["w"], keep["name"], strict=True))
    if opt["pool_all"]:
        x = fill_in(win, stake, opt)
    x_all = x if opt["pool_all"] else win
    x = x_all[[k in keys for k in zip(x_all["w"], x_all["name"], strict=True)]]
    if not opt["pool_all"]:
        x = fill_in(x, stake, opt)
    t = round_trips(x)
    res = {"windows": x, "trips": t, "n": len(keys)}
    for rd in ("line", "last"):
        sub, xs = t[t["reading"] == rd], x[x["reading"] == rd]
        share = 1 - xs["measured"].mean()
        use = "trip50" if share > 1 / 3 else "trip"
        res[rd] = {
            "share": share,
            "nothing": (xs["why"] == "nothing").mean(),
            "plain": mean_over_weekends(sub, "trip")[0],
            "with50": mean_over_weekends(sub, "trip50")[0],
            "decides": mean_over_weekends(sub, use)[0],
            "dear": mean_over_weekends(sub, "dear50" if share > 1 / 3 else "dear")[0],
            "by": mean_over_weekends(sub, use)[1],
            "col": use,
        }
    res["final"] = max(("line", "last"), key=lambda r: res[r]["decides"])
    return res


def report(tag: str, res: dict) -> None:
    print(f"\n== {tag}: {res['n']} contract-weekends; larger reading: {res['final']} "
          f"= {res[res['final']]['decides']:.4f}%")
    for rd in ("line", "last"):
        r = res[rd]
        print(f"  {rd:4s} decides {r['decides']:.4f}  plain {r['plain']:.4f}  "
              f"with 0.50 {r['with50']:.4f}  dear fee {r['dear']:.4f}  "
              f"not measured {r['share']:.3f} (nothing {r['nothing']:.3f})")


def reconcile(lst: pd.DataFrame) -> None:
    """Switch to the quant's choices one after the other and compare window by window."""
    theirs = pd.read_csv(STORE / "ext/ca_nonstock_perps/notes/cross_asset-r03_cost.csv")
    theirs = theirs[theirs["listed"]]
    opt = dict(MAIN)
    print("\n== from my readings to the quant's (2500, floor 50), cumulative: line / last")
    steps = [("my readings", None, None), *RECONCILE]
    for label, key, value in steps:
        if key:
            opt[key] = value
        r = evaluate(all_windows(lst, opt), lst, 2500, True, opt)
        print(f"  {label:58s} {r['line']['decides']:.4f} / {r['last']['decides']:.4f}  "
              f"not measured {r['line']['share']:.4f} / {r['last']['share']:.4f}")
    compare(r, theirs, "all of the quant's choices")
    for label, opt2 in (("my readings", MAIN), ("quant's measure, fee 0.090 if unmeasured",
                                               dict(opt, fee_if_unmeasured=True))):
        r = evaluate(all_windows(lst, opt2), lst, 2500, True, opt2)
        print(f"\n  {label}: {r['line']['decides']:.4f} / {r['last']['decides']:.4f}")
        compare(r, theirs, label)


def compare(res: dict, theirs: pd.DataFrame, label: str) -> None:
    for rd, qr in (("line", "line"), ("last", "before")):
        x = res["windows"]
        x = x[x["reading"] == rd].copy()
        x["weekend"], x["contract"] = x["sunday"], "xyz:" + x["name"]
        x["window"] = x["kind"].map({"sun": "sunday", "open": "opening"})
        m = x.merge(theirs, on=["weekend", "contract", "window"], validate="1:1")
        assert len(m) == len(x) == len(theirs)
        state = m["why"].replace("size", "size_missing")
        q_fee = np.where(m["fee_mode"] == "low", 0.00009, 0.0009)
        cost = (m["cost50"] - m[f"stress2500_{qr}"]).abs() * 100
        charged = (m["cost50"] + m["fee"] - m[f"stress2500_{qr}"] - q_fee).abs() * 100
        plain = (m["cost"] - m[f"cost2500_{qr}"]).abs() * 100
        by = res[rd]["by"]
        trip = (m[f"stress2500_{qr}"] + q_fee) * 100
        qby = trip.groupby([m["w"], m["name"]]).sum().groupby(level=0).mean()
        print(f"    {label} | {rd}: state differs {int((state != m[f'state2500_{qr}']).sum())}, "
              f"orders differ {int((m['n_orders'] != m['orders']).sum())}; windows off by >0.05%: "
              f"deciding cost {int((cost > 0.05).sum())}, cost+fee {int((charged > 0.05).sum())}, "
              f"plan's charge {int((plain > 0.05).sum())}; largest cost gap {cost.max():.4f}; "
              f"fee differs {int((np.abs(m['fee'] - q_fee) > 1e-9).sum())}; by weekend corr "
              f"{np.corrcoef(by, qby)[0, 1]:.4f}, largest gap {(by - qby).abs().max():.4f}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--sensitivity", action="store_true")
    ap.add_argument("--reconcile", action="store_true")
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    lst = contract_list()
    counts = lst.groupby("sunday").agg(all_both=("name", "size"),
                                       floor50=("n_trades", lambda s: int((s >= 50).sum())))
    print(counts.to_string())
    win = all_windows(lst, MAIN)
    results = {}
    for floor in (True, False):
        for stake in (2500, 1000):
            tag = f"{stake}{'' if floor else '_nofloor'}"
            results[tag] = evaluate(win, lst, stake, floor, MAIN)
            report(tag, results[tag])
            results[tag]["windows"].to_csv(OUT / f"windows_{tag}.csv", index=False)
            results[tag]["trips"].to_csv(OUT / f"trips_{tag}.csv", index=False)
    for stake in (2500, 1000):
        r = results[str(stake)]
        by = pd.DataFrame({rd: r[rd]["by"] for rd in ("line", "last")})
        by.index = [WEEKENDS[i][0] for i in by.index]
        by["n"] = lst[lst["n_trades"] >= 50].groupby("sunday").size()
        print(f"\nby weekend, {stake} (deciding column of each reading)\n{by.round(4)}")
        by.to_csv(OUT / f"by_weekend_{stake}.csv")
        for rd in ("line", "last"):
            t = r["trips"][r["trips"]["reading"] == rd]
            col = r[rd]["col"]
            last6 = t[t["w"] >= 6].groupby("w")[col].mean().mean()
            third = pd.qcut(t["n_trades"].rank(method="first"), 3, labels=["few", "mid", "many"])
            thirds = {k: round(float(g.groupby("w")[col].mean().mean()), 4)
                      for k, g in t.groupby(third, observed=True)}
            print(f"  {rd}: last six {last6:.4f}; thirds by trades {thirds}")
    lst.to_csv(OUT / "list.csv", index=False)
    if args.reconcile:
        reconcile(lst)
    if not args.sensitivity:
        return
    print("\n== sensitivity (2500, floor 50): one reading switched at a time")
    for key in list(MAIN)[:5]:
        opt = dict(MAIN, **{key: not MAIN[key]})
        w = win if key in ("fee_if_unmeasured", "pool_by_weekend") else all_windows(lst, opt)
        r = evaluate(w, lst, 2500, True, opt)
        print(f"  {key}={opt[key]}: line {r['line']['decides']:.4f} last "
              f"{r['last']['decides']:.4f}; not measured {r['line']['share']:.3f} / "
              f"{r['last']['share']:.3f}")


if __name__ == "__main__":
    main()
