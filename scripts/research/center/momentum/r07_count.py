# ruff: noqa: E501
"""momentum-r07: counts for two pairs of data sets. No mean return is computed, stored or printed.

Every outcome is multiplied by a random sign, one sign for all outcomes of the same week, month or quarter, BEFORE the first
statistic is taken. So the swing and the error (with the links inside a cluster) are those of the rule's own cases, and the
direction of the gain cannot be read from anything here. Nothing after 2021 is loaded (the panel's reader refuses it).

A  insiders x prices with the dead: three officers or directors buy within 30 days (`ev02` B), the share is down 20% over
   126 sessions; bought at the close after the evening of the filing, held 60 sessions; against shares of like trading that fell as far.
B  fear x prices with the dead: on days with the VIX at 25 or more the S&P 500 members that fell most over five sessions
   against those that rose most; bought at the next close, held four sessions.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research_center.py run -- python scripts/research/center/momentum/r07_count.py
"""
from __future__ import annotations

import importlib.util
import os
from math import sqrt
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
spec = importlib.util.spec_from_file_location("shpanel", ROOT / "scripts/research/sharadar/panel.py")
panel = importlib.util.module_from_spec(spec)
spec.loader.exec_module(panel)
CDF = NormalDist().cdf
rng = np.random.default_rng(7)


def chance(gain: float, error: float) -> int:
    return round(100 * CDF(gain / error - 1.645))


def world(start: str, floor: float) -> dict:
    parts = []
    for y in range(int(start[:4]), 2022):
        x = panel.load(["ret", "price", "usd", "mark", "member", "primary"], f"{y}-01-01", f"{y}-12-31")
        parts.append(x[x.primary].drop(columns="primary"))
    x = pd.concat(parts, ignore_index=True)
    keep = x.groupby("sec").usd.max()
    x = x[x.sec.isin(keep[keep >= floor].index)]
    cal, secs = np.sort(x.date.unique()), np.sort(x.sec.unique())
    i, j = np.searchsorted(cal, x.date.to_numpy()), np.searchsorted(secs, x.sec.to_numpy())
    shape = (len(cal), len(secs))
    w = {"cal": pd.DatetimeIndex(cal), "secs": secs}
    for k, fill, kind in (("ret", np.nan, "float32"), ("price", np.nan, "float32"), ("usd", np.nan, "float32"), ("member", False, bool), ("mark", 0, "uint8")):
        a = np.full(shape, fill, dtype=kind)
        a[i, j] = x[k].to_numpy()
        w[k] = a
    ends = pd.read_parquet(EXT / "sharadar/panel/ends.parquet", columns=["sec", "sharadar_reason_v1"]).set_index("sec").sharadar_reason_v1
    w["end"] = ends.reindex(secs).fillna(0.0).to_numpy()
    w["lines"] = pd.read_parquet(EXT / "sharadar/panel/lines.parquet")
    print("world", start, shape, "last day", w["cal"][-1].date())
    return w


def forward(w: dict, hold: int) -> np.ndarray:
    """Return of a purchase at the close of row t held `hold` sessions; a line that ends is booked by its reason."""
    r = w["ret"].astype("float64")
    alive = np.isfinite(w["price"])
    last = np.where(alive.any(0), len(alive) - 1 - alive[::-1].argmax(0), -1)
    with np.errstate(all="ignore"):
        g = np.log1p(np.clip(np.nan_to_num(r), -0.99, None))
        for c, e in enumerate(last):
            if 0 <= e < len(alive) - 1:
                g[e + 1, c] = np.log1p(max(w["end"][c], -0.99))
    s = np.vstack([np.zeros((1, g.shape[1])), np.cumsum(g, 0)])
    out = np.full(r.shape, np.nan)
    n = len(r) - hold
    out[:n] = np.expm1(s[hold + 1:hold + 1 + n] - s[1:1 + n])
    out[~alive] = np.nan
    return out


def flipped_error(x: pd.Series, key: pd.Series) -> tuple[float, float, int]:
    """Swing of a case and error of the average case; one random sign a cluster first."""
    codes = key.astype("category").cat.codes.to_numpy()
    y = x.to_numpy() * rng.choice([-1.0, 1.0], codes.max() + 1)[codes]
    sums = np.bincount(codes, y)
    return float(np.sqrt((y**2).mean())), float(np.sqrt((sums**2).sum()) / len(y)), len(sums)


def insiders() -> None:
    w = world("2005-06-01", 1e6)
    cal = w["cal"]
    usd = pd.DataFrame(w["usd"]).rolling(63, min_periods=40).median().to_numpy()
    lr = np.log1p(np.clip(np.nan_to_num(w["ret"]).astype("float64"), -0.99, None))
    cs = np.cumsum(lr, 0)
    past = np.full(cs.shape, np.nan)
    past[126:] = np.expm1(cs[126:] - cs[:-126])
    tier = np.digitize(np.nan_to_num(usd), [3e6, 1e7, 5e7])           # 0: under 3 million, not traded here
    fit = (tier > 0) & (w["price"] >= 5) & (w["mark"] == 0)
    fell = fit & (past <= -0.20)
    t = pd.read_parquet(EXT / "sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["knowledge_date", "issuer_cik", "insider_cik", "is_director", "is_officer", "transaction_code", "transaction_value", "is_10b5_1", "quality_flags", "form_type"],
                        filters=[("transaction_code", "==", "P")])
    t["knowledge_date"] = pd.to_datetime(t.knowledge_date, utc=True)
    t = t[(t.knowledge_date >= "2006-01-01") & (t.knowledge_date < "2021-12-31") & (t.form_type == "4")]
    t = t[t.is_officer.astype(str).eq("True") | t.is_director.astype(str).eq("True")]
    t = t[(t.quality_flags.map(len) == 0) & (t.is_10b5_1.astype(str) != "True")]
    t["cik"] = pd.to_numeric(t.issuer_cik, errors="coerce")
    t = t.dropna(subset=["cik"]).groupby(["cik", "insider_cik", "knowledge_date"], as_index=False).transaction_value.sum()
    t = t[t.transaction_value >= 10_000].sort_values("knowledge_date")
    ny = t.knowledge_date.dt.tz_convert("America/New_York")
    day = ny.dt.tz_localize(None).dt.normalize() + pd.to_timedelta(((ny.dt.hour * 60 + ny.dt.minute) >= 950).astype(int), unit="D")
    t["i"] = cal.searchsorted(day.to_numpy())
    line = w["lines"].copy()
    line["cik"] = pd.to_numeric(line.company.where(line.company.str.startswith("c")).str[1:], errors="coerce")
    line = line[line.sec.isin(w["secs"]) & line.cik.notna()]
    owner: dict[int, list[int]] = {}
    for s, c in zip(line.sec, line.cik, strict=True):
        owner.setdefault(int(c), []).append(int(np.searchsorted(w["secs"], s)))
    f = forward(w, 60)
    rows, clusters = [], np.zeros(fit.shape, bool)
    for cik, q in t.groupby("cik"):
        cols = owner.get(int(cik))
        if not cols:
            continue
        d, who, at, free = q.knowledge_date.to_numpy(), q.insider_cik.to_numpy(), q.i.to_numpy(), -1
        for k in range(len(q)):
            i = at[k]
            if i + 1 >= len(cal):
                continue
            near = (d[:k + 1] >= d[k] - np.timedelta64(30, "D"))
            if len(set(who[:k + 1][near])) < 3:
                continue
            c = max(cols, key=lambda z: np.nan_to_num(usd[i, z]))
            clusters[i, c] = True
            if i > free and fell[i, c]:
                rows.append((i, c))
                free = i + 60
    print(f"\nA. three insiders in 30 days after a fall of 20%: {len(rows)} cases, {len({c for _, c in rows})} companies")
    e = pd.DataFrame(rows, columns=["i", "c"])
    e["day"] = cal[e.i]
    print("   by year", e.day.dt.year.value_counts().sort_index().to_dict())
    print("   by trading a day", {k: int((tier[e.i, e.c] == n).sum()) for n, k in ((1, "3-10m"), (2, "10-50m"), (3, "over 50m"))})
    held = np.zeros(len(cal))
    for i in e.i:
        held[i + 1:i + 61] += 1
    h = held[cal >= "2006-01-01"]
    print(f"   held at the same time: middle day {np.median(h):.0f}, one day in ten over {np.quantile(h, .9):.0f}, most {h.max():.0f}; days with none {np.mean(h == 0):.0%}")
    print("   money in use with a fixed stake of 1/N, further cases left out:", {n: f"{np.minimum(h, n).mean() / n:.0%}" for n in (10, 20, 40, 60)})
    x = np.full(len(e), np.nan)
    for n, (i, c) in enumerate(zip(e.i, e.c, strict=True)):
        like = fell[i] & (tier[i] == tier[i, c]) & ~clusters[max(i - 30, 0):i + 1].any(0)
        if i + 61 < len(cal) and like.sum() >= 5:
            x[n] = f[i + 1, c] - np.nanmean(f[i + 1, like])
    e["x"] = x
    e = e.dropna(subset=["x"])
    big = e.day.dt.year.isin([2008, 2009, 2020])
    for name, z in (("all", e), ("2006 to 2015, unread for this", e[e.day < "2016-01-01"]), ("without 2008, 2009, 2020", e[~big])):
        for kind, key in (("month", z.day.dt.strftime("%Y-%m")), ("quarter", z.day.dt.to_period("Q").astype(str))):
            sd, er, k = flipped_error(z.x, key)
            print(f"   {name}, clusters by {kind}: {len(z)} cases in {k}; swing of a case {sd:.0%}, error of the average {er:.2%} | seen at 2.94% less 0.2 cost {chance(.0274, er)}, at half {chance(.0127, er)}; 80 of 100 from {2.487 * er:.1%}")


def fear() -> None:
    w = world("1998-06-01", 5e6)
    cal = w["cal"]
    v = pd.read_parquet(EXT / "cboe_indices/clean/indices.parquet")
    v = v.reset_index() if "date" not in v.columns else v
    v["date"] = pd.to_datetime(v["date"]).dt.tz_localize(None) if getattr(v["date"].dtype, "tz", None) else pd.to_datetime(v["date"])
    vix = v[v.symbol.isin(["VIX", "^VIX"])].drop_duplicates("date").set_index("date").close.reindex(cal).ffill().to_numpy()
    r = w["ret"].astype("float64")
    cs = np.cumsum(np.log1p(np.clip(np.nan_to_num(r), -0.99, None)), 0)
    five = np.full(cs.shape, np.nan)
    five[5:] = cs[5:] - cs[:-5]
    ok = w["member"] & (w["price"] >= 5) & (w["mark"] == 0) & np.isfinite(r)
    for line in (25, 30):
        on = (vix >= line) & (cal >= "1999-01-01")
        d = pd.Series(on, cal)
        years = d.groupby(d.index.year).sum()
        starts = np.flatnonzero(on)
        spells = 1 + int((np.diff(starts) > 21).sum())
        print(f"\nB. VIX at {line} or more: {on.sum()} days, {spells} spells more than a month apart; by year {years[years > 0].to_dict()}")
        books = []
        for t in starts:
            if t + 5 >= len(cal):
                continue
            z = np.where(ok[t], five[t], np.nan)
            n = int(np.isfinite(z).sum())
            if n < 300:
                continue
            order = np.argsort(np.where(np.isfinite(z), z, np.inf))[:n]
            lose, win, every = order[:25], order[-25:], order
            m = np.nan_to_num(z - z[every].mean())                       # the source's weights: against the move, one dollar a side
            q = -m / (np.abs(m).sum() / 2)
            for k in range(2, 6):
                a = np.nan_to_num(r[t + k])
                books.append((t + k, a[lose].mean() - a[win].mean(), a[lose].mean() - a[every].mean(), float(q @ a), vix[t]))
        b = pd.DataFrame(books, columns=["i", "both", "long", "source", "vix"])
        n, fear_then = b.groupby("i").size(), b.vix.mean()
        by = b.groupby(cal[b.i].year < 2010).vix.mean()
        print(f"   average VIX of a stake {fear_then:.1f}; 1999 to 2009 {by[True]:.1f}, 2010 to 2021 {by[False]:.1f}")
        b = b.groupby("i")[["both", "long", "source"]].sum() / 4           # four slices, an empty slice earns nothing
        b["day"], b["part"] = cal[b.index], n / 4
        b["week"] = b.day.dt.strftime("%G-%V")
        span = 23.0
        print(f"   {len(b)} days with a stake, {len(b) / span:.0f} a year, on average {b.part.mean():.0%} of the money in use on them; {int(b.day.dt.year.nunique())} years")
        for name, col, scale in (("both sides, fully paid (half long, half short)", "both", .5), ("all members weighted as in the source, both sides, fully paid", "source", .5), ("losers alone beside all members", "long", 1.0)):
            for part, z in (("1999 to 2009", b[b.day < "2010-01-01"]), ("2010 to 2021", b[b.day >= "2010-01-01"]), ("all", b)):
                yrs = {"1999 to 2009": 11, "2010 to 2021": 12, "all": 23}[part]
                sd, er, k = flipped_error(z[col] * scale, z.week)
                print(f"   {name}, {part}: {len(z) / yrs:.0f} days a year, {z.part.mean():.0%} in use; swing {sd:.2%} a day, {sd * sqrt(len(z) / yrs):.1%} a year; error of a year's gain {er * len(z) / yrs:.1%}")


if __name__ == "__main__":
    insiders()
    fear()
