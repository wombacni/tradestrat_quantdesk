"""events_flow-r08, checker's count of trading pauses seen in minute bars, 2016-2021.

Counts only. No price later than the open of the first bar after a hole is used, and no year
from 2022 on is read. Modes: ``count`` (slow, one process), ``report``, ``feed``, ``trace``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk.store import ticker_to_file

STORE = Path(os.environ["QUANTDESK_STORE"])
BARS = STORE / "ext/alpaca_minutes/bars"
SCRATCH = Path("/private/tmp/claude-501/s/873273256953/scratchpad/events_flow/checker")
END = pd.Timestamp("2022-01-01")
YEARS = range(2016, 2022)
# market-wide halts: day -> first minute after 9:30 of the halt
HALTS = {"2020-03-09": 4, "2020-03-12": 5, "2020-03-16": 0, "2020-03-18": 206}
SPRING = (pd.Timestamp("2020-02-01"), pd.Timestamp("2020-04-30"))


def members() -> pd.DataFrame:
    m = pd.read_parquet(STORE / "nl_results/center/ef_r01/member_days.parquet")
    s = pd.read_parquet(STORE / "ext/alpaca_minutes/sessions.parquet", filters=[("date", "<", END)])
    early = set(s.loc[s["early_close"], "date"])
    return m[(m["date"] < END) & ~m["date"].isin(early)]


def read_year(label: str, year: int, days: np.ndarray) -> pd.DataFrame | None:
    path = BARS / ticker_to_file(label) / f"{year}.parquet"
    if not path.exists():
        return None
    b = pd.read_parquet(path, columns=["ts", "open", "high", "low", "close", "vwap"])
    ts = b["ts"].to_numpy().astype("datetime64[m]")
    day = ts.astype("datetime64[D]")
    minute = (ts - day).astype(np.int64) - 570
    keep = (minute >= 0) & (minute < 390) & np.isin(day, days)
    b = b.loc[keep].assign(day=day[keep].astype(np.int64), m=minute[keep])
    return b.sort_values(["day", "m"], kind="stable") if len(b) else None


def holes(b: pd.DataFrame) -> pd.DataFrame | None:
    """All holes of 1 to 29 minutes whose move reaches 3.5% (the least that can pass)."""
    day, m = b["day"].to_numpy(), b["m"].to_numpy()
    o, h, lo_, c = (b[k].to_numpy(float) for k in ("open", "high", "low", "close"))
    vw = b["vwap"].to_numpy(float)
    n = len(b)
    key = day * 1000 + m
    assert (np.diff(key) > 0).all(), "duplicate minute"
    same = np.r_[day[1:] == day[:-1], False]  # next bar on the same day
    gap = np.where(same, np.r_[m[1:], 0] - m - 1, 0)

    first = np.r_[True, day[1:] != day[:-1]]
    dayno = np.cumsum(first) - 1
    big = gap >= 4
    nbars = np.bincount(dayno)
    holemin = np.bincount(dayno, weights=np.where(big, gap, 0))
    lively = (nbars / (390 - holemin))[dayno]

    # first bar of the stretch: first of the day or first after a hole of 4+
    start = first | np.r_[False, big[:-1]]
    seg = np.maximum.accumulate(np.where(start, np.arange(n), 0))

    i = np.flatnonzero((gap >= 1) & (gap <= 29))
    if not len(i):
        return None
    p = m[i]
    low2 = lo_[i].copy()
    high2 = h[i].copy()
    prev = (i > 0) & (key[i - 1] == key[i] - 1)
    low2[prev] = np.minimum(low2[prev], lo_[i[prev] - 1])
    high2[prev] = np.maximum(high2[prev], h[i[prev] - 1])

    a = np.maximum(np.searchsorted(key, day[i] * 1000 + np.maximum(p - 5, 0)), seg[i])
    cum = np.r_[0.0, np.cumsum(np.nan_to_num(vw))]
    cnt = i - a
    ref = np.where(cnt > 0, (cum[i] - cum[a]) / np.maximum(cnt, 1), o[i])
    down, up = (ref - low2) / ref, (high2 - ref) / ref
    move = np.maximum(down, up)
    ok = move >= 0.035 - 1e-12
    if not ok.any():
        return None

    w0 = np.maximum(p - 9, 0)
    inwin = i - np.searchsorted(key, day[i] * 1000 + w0) + 1
    empty10 = (p - w0 + 1) - inwin
    # second reading: the minutes of an earlier pause are not counted as quiet ones
    w1 = np.maximum(w0, m[seg[i]] * ~first[seg[i]])
    since = i - np.searchsorted(key, day[i] * 1000 + w1) + 1
    empty_since = (p - w1 + 1) - since
    # liveliness from what is known at the last bar only (not part of the written rule)
    cumhole = np.cumsum(np.where(big, gap, 0))
    dstart = np.flatnonzero(first)[dayno]
    before = np.r_[0, cumhole][i] - np.r_[0, cumhole][dstart[i]]
    lively_past = (i - dstart[i] + 1) / (p + 1 - before)

    out = pd.DataFrame(
        {
            "day": day[i],
            "p": p,
            "gap": gap[i],
            "down": down,
            "up": up,
            "price": c[i],
            "reopen": o[i + 1],
            "lively": lively[i],
            "lively_past": lively_past,
            "empty10": empty10,
            "empty_since": empty_since,
            "noref": cnt == 0,
        }
    )
    return out[ok]


def count() -> None:
    mem = members()
    parts, have, total = [], 0, 0
    grouped = mem.groupby("label", sort=True)
    for k, (label, g) in enumerate(grouped):
        for year, gy in g.groupby(g["date"].dt.year):
            total += len(gy)
            days = gy["date"].to_numpy().astype("datetime64[D]")
            b = read_year(label, int(year), days)
            if b is None:
                continue
            have += b["day"].nunique()
            x = holes(b)
            if x is None:
                continue
            x["label"] = label
            x = x.assign(date=pd.to_datetime(x["day"].to_numpy().astype("datetime64[D]")))
            parts.append(x.merge(gy[["date", "grp"]], on="date", how="left"))
        if k % 100 == 0:
            print(k, grouped.ngroups, flush=True)
    out = pd.concat(parts, ignore_index=True).drop(columns="day")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    out.to_parquet(SCRATCH / "holes.parquet")
    print("member days (full sessions)", total, "with bars", have, "rows", len(out))


def apply_rule(
    x: pd.DataFrame, lively="lively", band_all=0.05, price=5.0, quiet="empty10"
) -> pd.DataFrame:
    p, d = x["p"].to_numpy(), x["date"]
    wide = (p >= 365) | ((p < 15) & (d <= pd.Timestamp("2020-02-21")).to_numpy())
    band = band_all * np.where(wide, 2, 1)
    move = np.maximum(x["down"], x["up"]).to_numpy()
    halt = np.zeros(len(x), bool)
    for day, s in HALTS.items():
        q = p + x["gap"].to_numpy() + 1
        halt |= (d == pd.Timestamp(day)).to_numpy() & (p + 1 < s + 15) & (q > s)
    q = p + x["gap"].to_numpy() + 1
    ok = (
        (move >= 0.7 * band - 1e-12)
        & (x[lively].to_numpy() >= 0.9 - 1e-12)
        & (x[quiet].to_numpy() <= 1)
        & (q < 380)
        & ~halt
        & (x["price"].to_numpy() >= price)
    )
    y = x[ok].copy()
    y["side"] = np.where(y["down"] >= y["up"], "fall", "rise")
    y["q"] = y["p"] + y["gap"] + 1
    y["spring"] = y["date"].between(*SPRING)
    return y


def pauses(x: pd.DataFrame, **kw) -> pd.DataFrame:
    y = apply_rule(x, **kw)
    return y[y["gap"] >= 4]


def cell(y: pd.DataFrame) -> str:
    return "  ".join(
        f"{s} {len(y[y.side == s])}/{y[y.side == s].date.nunique()}d" for s in ("fall", "rise")
    )


def table(name: str, y: pd.DataFrame) -> None:
    print(f"\n== {name}: cases/days")
    for tag, z in (("all", y), ("outside spring 2020", y[~y.spring]), ("spring", y[y.spring])):
        print(f"{tag:22s} {cell(z)}  both {len(z)}/{z.date.nunique()}d")
        for g in (1, 2, 3):
            print(f"   list {g}             {cell(z[z.grp == g])}")
        for yr in YEARS:
            print(f"   {yr}               {cell(z[z.date.dt.year == yr])}")


def report() -> None:
    x = pd.read_parquet(SCRATCH / "holes.parquet")
    y = pauses(x)
    table("pauses", y)
    all_ = apply_rule(x)
    print("\n== holes by number of empty minutes")
    for tag, z in (
        ("outside spring", all_[~all_.spring]),
        ("all", all_),
    ):
        for s in ("fall", "rise"):
            w = z[z.side == s]
            print(
                tag,
                s,
                {g: int((w.gap == g).sum()) for g in range(1, 11)},
                "4-29:",
                int((w.gap >= 4).sum()),
            )
    print("\n== variants (counts only)")
    for name, kw in (
        ("lively known at the pause", {"lively": "lively_past"}),
        ("price from 3", {"price": 3.0}),
        ("earlier pause not counted as quiet (the lead's reading)", {"quiet": "empty_since"}),
    ):
        v = pauses(x, **kw)
        print(name, "all:", cell(v), "| outside:", cell(v[~v.spring]))
    v = y[~((y.grp > 1) & (np.maximum(y.down, y.up) < 0.7 * 0.10))]
    print("10% band for 400/600 (no doubling re-applied) outside:", cell(v[~v.spring]))
    past = pauses(x, lively="lively_past")
    k = ["date", "label", "p"]
    m = y[k + ["side", "spring"]].merge(past[k], on=k, how="outer", indicator=True)
    print("lively whole day vs known:", m["_merge"].value_counts().to_dict())
    o = y[~y.spring & (y.side == "fall")]
    print(
        "outside-spring falls: no bar in the 5 min before (ref = open)",
        int(o.noref.sum()),
        "| last bar in 9:30-9:45",
        int((o.p < 15).sum()),
        "| 15:35 on",
        int((o.p >= 365).sum()),
    )
    print("ties of up and down move", int((y.down == y.up).sum()))


def feed() -> None:
    sys.path.insert(0, "scripts/data")
    from databento_prepare import read_raw_stat

    x = pd.read_parquet(SCRATCH / "holes.parquet")
    y = pauses(x)
    mem = members()
    mem = mem[mem.date >= "2018-05-01"]
    raw = STORE / "ext/databento/raw/ndx_stat"
    files = {f.name.split(".")[-3]: f for f in raw.glob("*.csv.zst")}
    res, auc = [], []
    for sym, f in sorted(files.items()):
        a = read_raw_stat(f)
        a = a[(a.ts < END) & (a.stat_type == 16)]
        a = a.assign(label=sym, date=a.ts.dt.normalize(), minute=a.ts.dt.floor("min"))
        a["q"] = (a.ts.dt.hour * 60 + a.ts.dt.minute - 570).astype(int)
        auc.append(a[["label", "date", "minute", "q", "price"]])
    auc = pd.concat(auc, ignore_index=True)
    print("feed files", len(files), "auction rows 2018-05..2021", len(auc))
    mine = y[(y.date >= "2018-05-01") & y.label.isin(files)]
    print("labels with a pause but no feed file are left out; pauses in feed shares", len(mine))
    for r in mine.itertuples():
        a = auc[(auc.label == r.label) & (auc.date == r.date)]
        same = a[a.q == r.q]
        near = a[(a.q > r.p) & (a.q <= r.q + 1)]
        res.append(
            dict(
                side=r.side,
                spring=r.spring,
                year=r.date.year,
                gap=r.gap,
                same=len(same) > 0,
                nsame=len(same),
                near=len(near) > 0,
                anyday=len(a) > 0,
                equal=bool(len(same)) and bool((abs(same.price - r.reopen) < 0.005).any()),
                off=None if not len(near) or len(same) else int(near.q.iloc[0] - r.q),
            )
        )
    res = pd.DataFrame(res)
    res.to_parquet(SCRATCH / "feed.parquet")
    for tag, z in (("all", res), ("outside spring", res[~res.spring])):
        for s in ("fall", "rise"):
            w = z[z.side == s]
            print(
                tag,
                s,
                "pauses",
                len(w),
                "auction same minute",
                int(w.same.sum()),
                "open equals auction",
                int(w.equal.sum()),
                "no same minute but one inside hole..q+1",
                int((~w.same & w.near).sum()),
                "no auction that day",
                int((~w.anyday).sum()),
                "other auction that day only",
                int((~w.same & ~w.near & w.anyday).sum()),
            )
    print("offsets (auction minute - reopening bar):", res.off.value_counts().to_dict())
    # the other way round: auctions of member days, and whether the bars show them
    am = auc.merge(mem, on=["date", "label"], how="inner")
    am = am[(am.q > 0) & (am.q < 380)]
    hit = am.merge(y[["label", "date", "q"]], on=["label", "date", "q"], how="left", indicator=True)
    halts = am.date.astype(str).str[:10].isin(HALTS)
    print(
        "member-day auctions 9:31-15:49:",
        len(am),
        "on the 4 halt days",
        int(halts.sum()),
        "| found as a pause (same minute)",
        int((hit["_merge"] == "both").sum()),
    )


def trace() -> None:
    x = pd.read_parquet(SCRATCH / "holes.parquet")
    y = pauses(x)
    y = y[~y.spring & (y.side == "fall")].sort_values(["date", "label"]).reset_index(drop=True)
    for k in (len(y) // 6, len(y) // 2, 5 * len(y) // 6):
        r = y.iloc[k]
        b = read_year(r.label, r.date.year, np.array([r.date], dtype="datetime64[D]"))
        print(
            f"\n{r.label} {r.date.date()} list {r.grp} hole {r.gap} min; fall {r.down:.4f} "
            f"rise {r.up:.4f} lively {r.lively:.3f} empty of last ten {r.empty10}"
        )
        before = b[(b.m >= r.p - 9) & (b.m <= r.p)]
        print(before[["ts", "open", "high", "low", "close", "vwap"]].to_string(index=False))
        nxt = b[b.m > r.p].iloc[0]
        print("reopening bar", nxt.ts, "open", nxt.open, "(nothing later read)")
        ref = before[(before.m >= r.p - 5) & (before.m < r.p)].vwap.astype(float).mean()
        low = before[before.m >= r.p - 1].low.min()
        print(f"by hand: reference {ref:.4f} low {low} fall {(ref - low) / ref:.4f}")


if __name__ == "__main__":
    {"count": count, "report": report, "feed": feed, "trace": trace}[sys.argv[1]]()
