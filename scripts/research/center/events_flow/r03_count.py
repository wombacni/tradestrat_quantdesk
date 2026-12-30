# ruff: noqa: E501
"""events_flow-r03: how many shares look like a takeover target from price and volume alone. COUNT ONLY.

No return after a signal is computed. Two things later than a signal are looked at, 1999 to 2009 only: whether
the line ended by being taken over (the hit rate, allowed by the head) and after how many sessions. Statistics only.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/events_flow/r03_count.py
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location("panel", ROOT / "scripts/research/sharadar/panel.py")
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)

BASE = dict(jump=0.10, vol=3.0, days=10, collapse=0.25, rng=0.03, wait=60, usd=1e6, price=3.0)
BEFORE = 60


def load() -> dict:
    lines = pd.read_parquet(panel.folder() / "lines.parquet").sort_values("sec", ignore_index=True)
    lines = lines[lines.common & ~lines.unit].reset_index(drop=True)
    secs = lines.sec.to_numpy()
    parts = []
    for y in range(1998, 2022):
        x = panel.load(["ret", "usd", "price", "mark", "primary"], f"{y}-01-01", f"{y}-12-31")
        x = x[np.isin(x.sec, secs)]
        dates = np.unique(x.date.to_numpy())
        r, c = np.searchsorted(dates, x.date.to_numpy()), np.searchsorted(secs, x.sec.to_numpy())
        out = {}
        for k, fill, tp in (("ret", np.nan, np.float32), ("usd", np.nan, np.float32), ("price", np.nan, np.float32), ("mark", 8, np.uint8), ("primary", False, bool)):
            a = np.full((len(dates), len(secs)), fill, tp)
            a[r, c] = x[k].to_numpy()
            out[k] = a
        parts.append((dates, out))
    d = {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}
    d["dates"] = np.concatenate([p[0] for p in parts])
    d["lines"] = lines
    return d


def signals(d: dict, s: dict) -> pd.DataFrame:
    """One row a jump: the first close at which the pin is seen, with data up to that close only."""
    ret, usd, price, mark, prim = d["ret"], d["usd"], d["price"], d["mark"], d["primary"]
    n = len(d["dates"])
    ok = prim & ((mark & 16) == 0)
    liquid = np.where(ok & (price >= 1), 1.0, np.nan)
    with np.errstate(all="ignore"):
        market = np.nanmedian(np.clip(ret, -0.5, 0.5) * liquid, axis=1)
    rows = []
    js, cs = np.nonzero(ret - market[:, None] >= s["jump"])
    for j, c in zip(js, cs, strict=True):
        if j < BEFORE + 1 or not ok[j, c]:
            continue
        pre = ret[j - BEFORE:j, c]
        if np.isnan(pre).any():
            continue
        base = float(np.median(usd[j - BEFORE:j, c]))
        if not usd[j, c] >= s["vol"] * base:
            continue
        sd0 = float(pre.std())
        for t in range(j + 1 + s["days"], min(j + 1 + s["wait"], n)):
            w = ret[t - s["days"] + 1:t + 1, c]
            if np.isnan(w).any():
                break
            if (ret[j + 1:t + 1, c] - market[j + 1:t + 1]).max() >= s["jump"]:
                break                               # a new jump starts its own count
            path = np.cumprod(1 + w)
            if path.max() / path.min() - 1 > s["rng"] or w.std() > s["collapse"] * sd0:
                continue
            if not ok[t, c] or (mark[t - s["days"] + 1:t + 1, c] & 8).any() or price[t, c] < s["price"]:
                continue
            med = float(np.median(usd[t - s["days"] + 1:t + 1, c]))
            if med < s["usd"]:
                continue
            m = market[t - s["days"] + 1:t + 1]
            rows.append((c, j, t, float(ret[j, c]), sd0, float(w.std()), med, med / max(base, 1.0), float(m.std()), float(price[t, c])))
            break
    x = pd.DataFrame(rows, columns=["c", "j", "t", "up", "sd0", "sd", "usd", "usd_ratio", "sd_market", "price"])
    x["date"] = d["dates"][x.t.to_numpy()] if len(x) else []
    x["year"] = pd.to_datetime(x.date).dt.year
    # one position a company at a time: a second jump within 250 sessions while still pinned is the same case
    x = x.sort_values(["c", "t"]).reset_index(drop=True)
    x["again"] = (x.c == x.c.shift()) & (x.t - x.t.shift() < 250)
    return x


def outcome(x: pd.DataFrame, d: dict) -> pd.DataFrame:
    """1999 to 2009 only: taken over within 250 sessions, and after how many."""
    ends = pd.read_parquet(panel.folder() / "ends.parquet").set_index("sec")
    lines = d["lines"]
    y = x[(x.year >= 1999) & (x.year <= 2009)].copy()
    sec = lines.sec.to_numpy()[y.c]
    y["reason"] = ends.reason.reindex(sec).to_numpy()
    last = pd.to_datetime(ends["last"].reindex(sec)).to_numpy()
    y["left"] = np.searchsorted(d["dates"], last) - y.t.to_numpy()
    y["deal"] = y.reason.isin(["paid", "deal_terms_unknown", "deal_pattern"]) & (y.left <= 250)
    y["blank"] = lines.blank_cheque.to_numpy()[y.c]
    return y


def main() -> None:
    d = load()
    print("sessions", len(d["dates"]), "lines", d["ret"].shape[1])
    grid = {"base": {}, "jump 15%": {"jump": 0.15}, "volume 5x": {"vol": 5.0}, "15 sessions": {"days": 15}, "swing to 1/3": {"collapse": 0.333},
            "swing to 1/5": {"collapse": 0.20}, "range 5%": {"rng": 0.05}, "range 2%": {"rng": 0.02}, "0.25m dollars": {"usd": 0.25e6}, "5m dollars": {"usd": 5e6}}
    keep = None
    for name, ch in grid.items():
        x = signals(d, BASE | ch)
        x = x[~x.again & (x.year >= 1999)]
        y = outcome(x, d)
        print(f"{name:14s} pins 1999-2021 {len(x):5d}, 1999-2009 {len(y):5d}, taken over within 250 sessions {y.deal.mean():.3f}; blank-cheque code {int(y.blank.sum())}; sessions to the end, middle {y.left[y.deal].median():.0f}")
        if name == "base":
            keep, ky = x, y
    x, y = keep, ky
    out = Path(sys.argv[1])
    x.to_parquet(out / "pins.parquet")
    print("\nby year:", x.groupby("year").size().to_dict())
    print("hit rate by year:", y.groupby("year").deal.mean().round(2).to_dict())
    print("sessions from jump to signal, quartiles:", np.percentile(x.t - x.j, [25, 50, 75]))
    for k in ("up", "sd0", "sd", "usd", "usd_ratio", "price"):
        print(k, "quartiles", np.round(np.percentile(x[k], [25, 50, 75]), 4))
    # what else tells a pin from a false one, 1999 to 2009, by what was known at the signal
    for k in ("up", "sd", "sd0", "usd_ratio", "usd", "price"):
        q = pd.qcut(y[k], 4, labels=False, duplicates="drop")
        print("hit rate by quarter of", k, y.groupby(q).deal.mean().round(2).tolist())
    calm = y.sd / y.sd_market
    print("hit rate by own swing over the market's:", y.groupby(pd.cut(calm, [0, 0.5, 1, 2, 99])).deal.agg(["mean", "size"]).round(2).to_dict("index"))
    print("reasons of the rest:", y[~y.deal].reason.fillna("still there or later").value_counts().to_dict())
    # how many takeovers are seen at all (1999 to 2009, over 1 million dollars a day)
    ends = pd.read_parquet(panel.folder() / "ends.parquet")
    e = ends[ends.reason.isin(["paid", "deal_terms_unknown"]) & (ends["last"] >= "1999-06-01") & (ends["last"] < "2010-01-01")]
    pos = {s: i for i, s in enumerate(d["lines"].sec)}
    big = []
    for s, last in zip(e.sec, e["last"], strict=True):
        if s in pos:
            z = int(np.searchsorted(d["dates"], np.datetime64(last)))
            u = d["usd"][max(0, z - 20):z + 1, pos[s]]
            if len(u) and np.nanmedian(u) >= 1e6:
                big.append(s)
    seen = set(d["lines"].sec.to_numpy()[y.c[y.deal]])
    print(f"takeovers above 1 million dollars a day {len(big)}, of them pinned by the rule {np.mean([s in seen for s in big]):.2f}")


if __name__ == "__main__":
    main()
