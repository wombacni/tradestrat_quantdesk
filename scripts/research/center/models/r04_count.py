# ruff: noqa: E501
"""models-r04: how many coins have a perpetual elsewhere and none at Binance that day? A COUNT: no return, no price of 2025 or later.

    python r04_count.py binance    days with trades of every USD-margined perpetual (times and dollars of the daily bars, nothing else)
    python r04_count.py venues     Hyperliquid (state to 2024, 100 Mondays after), Bybit (turnover only), into one table each
    python r04_count.py spot       coins eligible on Binance spot by the rule's own conditions, 2021 to 2024
    python r04_count.py names      names without a partner, prices of the same day compared to 2024 (are two tickers one coin?)
    python r04_count.py count      tables A to E of the note
    python r04_count.py cost       table F
$R04 = scratch folder."""
from __future__ import annotations

import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(Path(__file__).parent), str(ROOT / "scripts/nl"), str(ROOT / "scripts")]
from r04_names import NO_COIN, alive, base, canon_all  # noqa: E402

S = Path(os.environ["QUANTDESK_STORE"])
OUT = Path(os.environ["R04"])
UM = S / "ext/crypto_archive/raw/data/futures/um"
DEV = S / "nl_results/crypto_base/dev"
HL = S / "ext/cr_hl_state"
FLOORS = (5e6, 2e6, 1e6, 5e5)
LAST = pd.Timestamp("2024-12-31")
DAY = pd.Timedelta(days=1)


def binance() -> None:
    rows = []
    for folder in sorted((UM / "monthly/klines").iterdir()):
        files = sorted((folder / "1d").glob("*.zip")) + sorted((UM / "daily/klines" / folder.name / "1d").glob("*.zip"))
        for f in files:
            z = zipfile.ZipFile(f)
            d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), usecols=[0, 7], header=None, dtype=str)     # opening time and dollars, no price
            d = d[d[0].str.isdigit()]
            rows.append(pd.DataFrame({"symbol": folder.name, "day": pd.to_datetime(d[0].astype("int64"), unit="ms").dt.normalize(), "usd": d[7].astype(float)}))
    x = pd.concat(rows).drop_duplicates(["symbol", "day"])
    x.to_parquet(OUT / "bn_days.parquet", index=False)
    print("Binance perpetuals", x.symbol.nunique(), "contract-days", len(x), x.day.min().date(), x.day.max().date())


def venues() -> None:
    keep = []
    for f in sorted((HL / "state").glob("*.parquet")):
        h = pd.read_parquet(f, columns=["coin", "hour", "day_ntl_vlm", "open_interest"])
        h["day"] = (h.hour - pd.Timedelta(seconds=1)).dt.normalize()
        keep.append(h.sort_values("hour").groupby(["coin", "day"], as_index=False).last())
    d = pd.concat(keep).sort_values("hour").groupby(["coin", "day"], as_index=False).last()
    d = d[d.day <= LAST].rename(columns={"day_ntl_vlm": "usd"})
    d["live"] = d.open_interest > 0
    d[["coin", "day", "usd", "live"]].to_parquet(OUT / "hl_days.parquet", index=False)
    print("Hyperliquid days", d.day.nunique(), "of", (d.day.max() - d.day.min()).days + 1, "coins", d.coin.nunique())
    m = pd.concat([pd.read_parquet(f, columns=["coin", "hour", "usd_day", "day"]) for f in sorted((HL / "look").glob("hl_*.parquet"))])
    m = m.sort_values("hour").groupby(["coin", "day"], as_index=False).last().rename(columns={"usd_day": "usd"})
    m["live"] = m.usd > 0                                                      # no open interest was kept for these days
    m[["coin", "day", "usd", "live"]].to_parquet(OUT / "hl_mondays.parquet", index=False)
    print("Mondays", m.day.nunique(), "coins", m.coin.nunique())
    b = []
    for f in sorted((S / "ext/bybit_perps").glob("*_day.parquet")):
        x = pd.read_parquet(f, columns=["ms", "turnover"]) if "ms" in pd.read_parquet(f, columns=["turnover"]).columns else pd.read_parquet(f, columns=["turnover"])
        b.append(pd.DataFrame({"coin": f.name[:-12], "day": pd.DatetimeIndex(x.index) - DAY, "usd": x.turnover.to_numpy()}))   # labelled by the end of the day
    b = pd.concat(b)
    b["live"] = b.usd > 0
    b.to_parquet(OUT / "bybit_days.parquet", index=False)
    print("Bybit coins", b.coin.nunique(), b.day.min().date(), b.day.max().date())


def spot() -> None:
    from crypto_base import tables, world
    w = tables.load(pd.Timestamp("2024-12-31"), fine=False)
    u = world.universe(w)
    for m, b in (("spot", w.spot), ("um", w.um)):
        d = w.days_of(b)
        t = pd.DataFrame(u[m].eligible if m == "spot" else d.traded, index=pd.DatetimeIndex(d.times).normalize() - DAY, columns=b.names)
        t.to_parquet(OUT / f"{m}_{'eligible' if m == 'spot' else 'traded'}.parquet")
        print(m, t.shape, t.index[0], t.index[-1], int(t.to_numpy().sum()))


def names() -> None:
    """Which names find a partner, and are equal tickers the same coin? Prices of one day beside each other, to 2024 only."""
    bn = pd.read_parquet(OUT / "bn_days.parquet")
    bn["name"] = canon_all("binance", bn.symbol, bn.day)
    span = bn.groupby("name").day.agg(["min", "max"])
    print("tickers in front of which a multiplier was cut:", sorted({s for s in bn.symbol.unique() if base("binance", s) + "USDT" != s and "SETTLED" not in s}))
    for f, v in (("hl_days", "hyperliquid"), ("hl_mondays", "hyperliquid"), ("bybit_days", "bybit")):
        x = pd.read_parquet(OUT / f"{f}.parquet").query("live")
        x["name"] = canon_all(v, x.coin, x.day)
        lone = x[~x.name.isin(span.index)].groupby("coin").agg(first=("day", "min"), last=("day", "max"), days=("day", "size"), usd=("usd", "median"))
        print(f"\n{f}: names never at Binance\n" + lone.round(0).to_string())
    c = pd.read_csv(DEV / "coins.csv")
    grid = pd.date_range("2020-01-01", LAST)
    um, sp = c[c.market == "um"].reset_index(drop=True), c[c.market == "spot"].reset_index(drop=True)
    cl = np.load(DEV / "um_60/close.npy", mmap_mode="r")
    at = np.load(DEV / "spot_60/close.npy", mmap_mode="r")
    U = pd.DataFrame(np.asarray(cl[:, 23::24]).T, index=grid, columns=um.symbol + "|" + um.coin)
    P = pd.DataFrame(np.asarray(at[:, 23::24]).T, columns=sp.symbol + "|" + sp.coin)
    P.index = pd.date_range(end=LAST, periods=len(P))
    P = P.reindex(grid)
    mult = lambda s: float(m[0].replace("1M", "1000000")) if (m := re.match(r"^(1000000|1000|1M)(?=[^0-9])", s)) else 1.0  # noqa: E731
    U = U / [mult(s) for s in U.columns]
    P = P / [mult(s) for s in P.columns]
    h = pd.concat([pd.read_parquet(f, columns=["coin", "hour", "mid_px", "open_interest"]) for f in sorted((HL / "state").glob("*.parquet"))])
    h = h[(h.hour.dt.hour == 0) & (h.open_interest > 0) & (h.mid_px > 0)]
    H = h.pivot(index="hour", columns="coin", values="mid_px")
    H.index = H.index - DAY
    H = H.reindex(grid)
    H = H / [1000.0 if re.match(r"^k[A-Z]", s) else 1.0 for s in H]
    B = {}
    for f in sorted((S / "ext/bybit_perps").glob("*_day.parquet")):
        x = pd.read_parquet(f, columns=["close"]).close
        x.index = x.index - DAY
        B[f.name[:-12]] = x / mult(f.name)
    B = pd.DataFrame(B).reindex(grid)

    def tell(X, v, Y, w, what):
        cx = {a: canon_all(v, pd.Series([a.split("|")[0]] * len(grid)), pd.Series(grid)).to_numpy() for a in X}
        cy = {b: canon_all(w, pd.Series([b.split("|")[0]] * len(grid)), pd.Series(grid)).to_numpy() for b in Y}
        same, other, pairs = [], [], 0
        ly = np.log(Y.to_numpy(dtype=float))
        for a in X:
            r = np.log(X[a].to_numpy(dtype=float))[:, None] - ly
            n = np.isfinite(r).sum(axis=0)
            for j in np.flatnonzero(n >= 5):
                b = Y.columns[j]
                k = np.isfinite(r[:, j])
                mid, off = np.median(r[k, j]), np.median(np.abs(r[k, j] - np.median(r[k, j])))
                is_same = (cx[a][k] == cy[b][k]).mean() > .5
                pairs += is_same
                if is_same and (abs(mid) > .02):
                    same.append((a, b, int(n[j]), f"price ratio {np.exp(mid):.4g}"))
                if not is_same and abs(mid) < .01 and off < .004 and n[j] >= 20:
                    other.append((a, b, int(n[j]), f"ratio {np.exp(mid):.4f}"))
        print(f"\n{what}: pairs held for one coin {pairs}; of these with other prices: {same}\n   not held for one coin although prices are equal: {other}")
    tell(H, "hyperliquid", U, "binance", "Hyperliquid and Binance")
    tell(B, "bybit", U, "binance", "Bybit and Binance")
    tell(H, "hyperliquid", B, "bybit", "Hyperliquid and Bybit")
    tell(P, "spot", U, "binance", "Binance spot and Binance perpetuals")


def matrix(x: pd.DataFrame, value: str, index: pd.DatetimeIndex) -> pd.DataFrame:
    return x.groupby(["day", "name"])[value].sum().unstack().reindex(index)


def panel(file: str, venue: str) -> dict:
    """live, dollars (middle of the last 30 days on which the contract lived), age in days, for one venue; by day of trading."""
    x = pd.read_parquet(OUT / f"{file}.parquet")
    x["name"] = canon_all(venue, x.coin, x.day)
    x = x[~x.name.isin(NO_COIN)]
    index = pd.date_range(x.day.min(), x.day.max())
    live = matrix(x[x.live], "live", index).fillna(0) > 0
    usd = matrix(x, "usd", index).reindex(columns=live.columns).where(live)
    med = usd.rolling(30, min_periods=1).median().where(live)
    first = live.idxmax()
    old = first == index[0]                                             # there on the first day of the data: age unknown, taken as old
    days = (index.to_numpy()[:, None] - first.to_numpy()[None, :]) / np.timedelta64(1, "D")
    age = pd.DataFrame(np.where(old.to_numpy(), 9999, days), index=index, columns=live.columns)
    return {"live": live, "usd": usd, "med": med, "age": age}


def mondays(dev: dict) -> dict:
    """The same for the 100 Mondays; the middle of five Mondays (four at least), the first ones reach back into December 2024."""
    x = pd.read_parquet(OUT / "hl_mondays.parquet")
    x["name"] = canon_all("hyperliquid", x.coin, x.day)
    x = x[~x.name.isin(NO_COIN)]
    index = pd.DatetimeIndex(sorted(x.day.unique()))
    live = matrix(x[x.live], "live", index).fillna(0) > 0
    usd = matrix(x, "usd", index).reindex(columns=live.columns).where(live)
    before = dev["usd"].loc[pd.date_range(end=index[0] - 7 * DAY, periods=4, freq="7D")]
    names = live.columns.union(before.columns)
    both = pd.concat([before.reindex(columns=names), usd.reindex(columns=names)])
    med = both.rolling(5, min_periods=1).median().where(both.rolling(5).count() >= 4).reindex(index)[live.columns].where(live)
    med1 = both.rolling(5, min_periods=1).median().reindex(index)[live.columns].where(live)
    first = live.idxmax()
    for n in live.columns.intersection(dev["live"].columns):
        if dev["live"][n].any():
            first[n] = dev["live"][n].idxmax()
    days = (index.to_numpy()[:, None] - first.to_numpy()[None, :]) / np.timedelta64(1, "D")
    age = pd.DataFrame(days, index=index, columns=live.columns)
    for n in age.columns.intersection(dev["age"].columns):
        if dev["age"][n].max() >= 9999:
            age[n] = 9999
    return {"live": live, "usd": usd, "med": med, "med1": med1, "age": age}


def binance_live(index: pd.DatetimeIndex) -> pd.DataFrame:
    x = pd.read_parquet(OUT / "bn_days.parquet")
    x = x[x.usd > 0]
    x["name"] = canon_all("binance", x.symbol, x.day)
    x["on"] = 1
    full = pd.date_range("2020-01-01", x.day.max())
    return alive(matrix(x, "on", full).fillna(0) > 0).reindex(index, fill_value=False)


def lone(live: pd.DataFrame, bn: pd.DataFrame) -> pd.DataFrame:
    """Live there and without a live perpetual at Binance on the same day."""
    b = bn.reindex(index=live.index, columns=live.columns, fill_value=False)
    return live & ~b


def describe(m: pd.DataFrame, label: str, spell_step: int = 1) -> dict:
    """Counts of one table of True and False: by quarter and over all days."""
    n = m.sum(axis=1)
    tot = m.sum().sort_values(ascending=False)
    share = tot / len(m)
    steady = tot[share >= .9].index
    spells = []
    for c in m.columns[m.any()]:
        v = m[c].to_numpy().astype(int)
        e = np.diff(np.r_[0, v, 0])
        spells += list((np.flatnonzero(e == -1) - np.flatnonzero(e == 1)) * spell_step)
    q = n.groupby(n.index.to_period("Q")).agg(["median", "min", "max"])
    return {"label": label, "median": n.median(), "low": n.min(), "high": n.max(), "days20": (n >= 20).mean(), "days": len(n), "coins": int((tot > 0).sum()), "coin_days": int(n.sum()),
            "top3": tot.iloc[:3].sum() / max(tot.sum(), 1), "top3_names": list(tot[tot > 0].index[:3]), "steady": list(steady), "stay_coin": float(tot[tot > 0].median() * spell_step) if tot.any() else 0,
            "spell": float(np.median(spells)) if spells else 0, "q": q, "n": n}


def table(rows: list[dict]) -> pd.DataFrame:
    return pd.DataFrame([{"set": r["label"], "median a day": r["median"], "lowest": r["low"], "highest": r["high"], "share of days with 20": f"{r['days20']:.0%}", "days": r["days"], "coins": r["coins"], "coin-days": r["coin_days"],
                          "share of the three most frequent": f"{r['top3']:.0%}", "three": ", ".join(r["top3_names"]), "on 90% of days": ", ".join(r["steady"]) or "none", "days a coin counts, middle": r["stay_coin"], "one stay, middle": r["spell"]} for r in rows]).set_index("set")


def sets() -> dict:
    hl, by = panel("hl_days", "hyperliquid"), panel("bybit_days", "bybit")
    mo = mondays(hl)
    spot_ok = pd.read_parquet(OUT / "spot_eligible.parquet").loc["2021-01-01":]
    x = spot_ok.stack()
    x = x[x].reset_index()
    x.columns = ["day", "coin", "on"]
    x["symbol"] = x.coin.str.split("/").str[0]
    x["name"] = canon_all("spot", x.symbol, x.day)
    sp = matrix(x[~x.name.isin(NO_COIN)], "on", spot_ok.index).fillna(0) > 0
    return {"hl": hl, "by": by, "mo": mo, "spot": sp, "bn": binance_live(pd.date_range("2020-01-01", "2026-12-24"))}


def count() -> None:
    pd.set_option("display.width", 260, "display.max_columns", 60, "display.max_rows", 400, "display.max_colwidth", 70)
    P = sets()
    bn, out, daily = P["bn"], [], {}
    keep = {}
    print("== live at the venue, and of these without a live Binance perpetual (any volume, any age), by quarter: median a day")
    for k, name in (("hl", "Hyperliquid 2023-24"), ("mo", "Hyperliquid Mondays 2025-26"), ("by", "Bybit 2021-24")):
        p = P[k]
        a, b = p["live"].sum(axis=1), lone(p["live"], bn).sum(axis=1)
        per = a.index.to_period("Q")
        print(name, "\n", pd.DataFrame({"live": a.groupby(per).median(), "without Binance": b.groupby(per).median()}).T.to_string())
        daily[f"{k}_live"], daily[f"{k}_lone"] = a, b
    for k, name, step in (("hl", "A Hyperliquid 2023-24", 1), ("mo", "A Hyperliquid Mondays 2025-26", 7), ("by", "B Bybit 2021-24", 1)):
        p = P[k]
        free = lone(p["live"], bn)
        for age in (30, 60):
            for f in FLOORS:
                m = free & (p["med"] >= f) & (p["age"] >= age)
                keep[k, age, f] = m
                out.append(describe(m, f"{name}, {f / 1e6:g} million, {age} days old", step))
                daily[f"{k}_{age}_{f / 1e6:g}"] = m.sum(axis=1)
        med = p.get("med1", p["med"])
        young = {f / 1e6: free & (med >= f) for f in FLOORS}
        print(name, "| of the coin-days without any demand on age, share in the first 60 days of the contract:", {f: f"{(m & (p['age'] < 60)).to_numpy().sum() / max(m.to_numpy().sum(), 1):.0%} of {m.to_numpy().sum()}" for f, m in young.items()})
    sp = P["spot"]
    has = bn.reindex(index=sp.index, columns=sp.columns, fill_value=False)
    C = sp & ~has
    other = P["by"]["live"].reindex(index=sp.index, columns=sp.columns, fill_value=False) | P["hl"]["live"].reindex(index=sp.index, columns=sp.columns, fill_value=False)
    Cs = C & other
    keep["C"], keep["Cs"] = C, Cs
    print("\nCheck: eligible on Binance spot WITH a live perpetual there, median a day by year:", (sp & has).sum(axis=1).groupby(sp.index.year).median().to_dict(), "(the confirmed rule's pages say 99, 67, 124 for 2022 to 2024)")
    print("   all eligible on spot, with or without a perpetual:", sp.sum(axis=1).groupby(sp.index.year).median().to_dict())
    print("   highest number of coins a day over the sets of A and B with 5 / 2 / 1 / 0.5 million and 30 days:", {k: [int(keep[k, 30, f].sum(axis=1).max()) for f in FLOORS] for k in ("hl", "mo", "by")})
    out += [describe(C, "C eligible on Binance spot, no Binance perpetual"), describe(Cs, "C and a perpetual at Bybit or Hyperliquid that day")]
    daily["C"], daily["C_short"] = C.sum(axis=1), Cs.sum(axis=1)
    ever = set(bn.columns[bn.any()])
    print("C: share of coin-days of coins that never had a Binance perpetual (Bybit was never asked for them):", round(C.loc[:, [c for c in C if c not in ever]].to_numpy().sum() / C.to_numpy().sum(), 2),
          "| coins:", sum(1 for c in C.columns[C.any()] if c not in ever), "of", int(C.any().sum()))
    days = pd.date_range("2021-01-01", LAST)
    names = sorted(set(sp) | set(P["by"]["live"]) | set(P["hl"]["live"]))
    full = lambda m: m.reindex(index=days, columns=names, fill_value=False)  # noqa: E731
    for age in (30, 60):
        for f in FLOORS:
            m = full(keep["hl", age, f]) | full(keep["by", age, f]) | full(Cs)
            keep["D", age, f] = m
            out.append(describe(m, f"D union 2021-24, {f / 1e6:g} million, {age} days old"))
            daily[f"D_{age}_{f / 1e6:g}"] = m.sum(axis=1)
            recent = m.loc["2023-05-20":]
            if f == 1e6:
                out.append(describe(recent, f"D from 20 May 2023, {f / 1e6:g} million, {age} days old"))
    t = table(out)
    print("\n== all sets\n" + t.to_string())
    t.to_csv(OUT / "sets.csv")
    q = pd.concat({r["label"]: r["q"].astype(int).astype(str).agg(lambda v: f"{v['median']} ({v['min']}-{v['max']})", axis=1) for r in out}, axis=1).T
    q.columns = q.columns.astype(str)
    print("\n== by quarter: median (lowest-highest)\n" + q.fillna("").to_string())
    q.to_csv(OUT / "quarters.csv")
    month = pd.DataFrame(daily)
    month.to_csv(OUT / "daily_counts.csv")
    month.groupby(month.index.to_period("M")).median().to_csv(OUT / "monthly_counts.csv")

    print("\n== later at Binance, or before")
    for k in (("hl", 30, 1e6), ("mo", 30, 1e6), ("by", 30, 1e6), "Cs", ("D", 30, 1e6), ("hl", 30, 5e5), ("mo", 30, 5e5)):
        m = keep[k]
        rows = []
        for c in m.columns[m.any()]:
            d = m.index[m[c]]
            b = bn.index[bn[c]] if c in bn else pd.DatetimeIndex([])
            rows.append((c, len(d), d[0].date(), d[-1].date(), bool((b > d[-1]).any()), bool((b < d[0]).any())))
        r = pd.DataFrame(rows, columns=["coin", "days", "first", "last", "later", "earlier"])
        never = ~r.later & ~r.earlier
        print(k, "coins", len(r), "| later at Binance", int(r.later.sum()), f"with {r.days[r.later].sum() / r.days.sum():.0%} of the coin-days", "| only earlier", int((r.earlier & ~r.later).sum()), "| never", int(never.sum()), f"with {r.days[never].sum() / r.days.sum():.0%}")
        if len(r) < 45:
            print(r.sort_values("days", ascending=False).to_string(index=False))
    pd.to_pickle(keep, OUT / "keep.pkl")


def signals() -> None:
    """Table E: are the inputs of the eight signals there? Presence of values only; the windows are those of crypto_signals.signals."""
    keep = pd.read_pickle(OUT / "keep.pkl")
    index = pd.date_range("2021-01-01", LAST)
    h = pd.concat([pd.read_parquet(f, columns=["coin", "hour", "mid_px", "funding", "open_interest"]) for f in sorted((HL / "state").glob("*.parquet"))])
    h["day"] = (h.hour - pd.Timedelta(seconds=1)).dt.normalize()
    h = h[h.day <= LAST]
    h["name"] = canon_all("hyperliquid", h.coin, h.day)
    h["price"], h["rate"], h["interest"] = h.mid_px > 0, h.funding.notna(), h.open_interest > 0
    g = h.groupby(["day", "name"])[["price", "rate", "interest"]].any()
    there = {"hl": {k: g[k].unstack().reindex(index).fillna(0).astype(float) > 0 for k in g}}
    price, rate = [], []
    for f in sorted((S / "ext/bybit_perps").glob("*_day.parquet")):
        c = f.name[:-12]
        x = pd.read_parquet(f, columns=["close"]).close.notna()
        price.append(pd.DataFrame({"coin": c, "day": pd.DatetimeIndex(x.index) - DAY, "on": x.to_numpy()}))
        y = pd.DatetimeIndex(pd.read_parquet(f.with_name(f"{c}_funding.parquet"), columns=["rate"]).index)
        rate.append(pd.DataFrame({"coin": c, "day": (y - pd.Timedelta(seconds=1)).normalize().unique(), "on": True}))
    there["by"] = {}
    for k, x in (("price", pd.concat(price)), ("rate", pd.concat(rate))):
        x["name"] = canon_all("bybit", x.coin, x.day)
        there["by"][k] = x.groupby(["day", "name"])["on"].any().unstack().reindex(index).fillna(0).astype(float) > 0
    rows = {}
    for k, label in (("hl", "Hyperliquid to 2024"), ("by", "Bybit to 2024")):
        T = there[k]
        num = {a: b.astype(float) for a, b in T.items()}
        p = num["price"]
        ret = p * p.shift(1)
        ok = {"funding": num["rate"].rolling(7, min_periods=7).sum() == 7, "mom": (p.shift(1) > 0) & (p.shift(29) > 0) & (ret.rolling(30, min_periods=1).sum() >= 25), "lowvol": ret.rolling(30, min_periods=1).sum() >= 25, "max": ret.rolling(28, min_periods=1).sum() >= 25}
        if "interest" in num:
            ok["oi"] = (num["interest"] > 0) & (num["interest"].shift(7) > 0)
        for age in (30, 60):
            m = keep[k, age, 1e6]
            n = m.to_numpy().sum()
            rows[f"{label}, {age} days old"] = {"coin-days": int(n), **{a: f"{(b.reindex(index=m.index, columns=m.columns, fill_value=False) & m).to_numpy().sum() / max(n, 1):.0%}" for a, b in ok.items()}}
        if k == "by":
            fund = ok["funding"]
    m = keep["Cs"]
    f = fund.reindex(index=m.index, columns=m.columns, fill_value=False)
    rows["C with a perpetual elsewhere"] = {"coin-days": int(m.to_numpy().sum()), "funding": f"{(f & m).to_numpy().sum() / m.to_numpy().sum():.0%} (Bybit)", "mom": "100% (spot)", "lowvol": "100% (spot)", "max": "100% (spot)", "flow": "100% (spot)"}
    print(pd.DataFrame(rows).T.reindex(columns=["coin-days", "funding", "mom", "lowvol", "max", "oi", "crowd", "top", "flow"]).astype(object).fillna("not there").to_string())


def cost() -> None:
    """Table F: half the gap between the two impact prices over the middle, 6,000 dollars; one figure a coin and day (its middle hour), to 2024."""
    P = sets()
    hl, bn = P["hl"], P["bn"]
    rows = []
    for f in sorted((HL / "state").glob("*.parquet")):
        h = pd.read_parquet(f, columns=["coin", "hour", "mid_px", "impact_bid_px", "impact_ask_px", "open_interest"])
        h = h[(h.open_interest > 0) & (h.mid_px > 0) & h.impact_bid_px.gt(0) & h.impact_ask_px.gt(0)]
        h["day"] = (h.hour - pd.Timedelta(seconds=1)).dt.normalize()
        h["name"] = canon_all("hyperliquid", h.coin, h.day)
        h["half"] = (h.impact_ask_px - h.impact_bid_px) / h.mid_px / 2 * 1e4
        rows.append(h.groupby(["day", "name"]).half.median())
    x = pd.concat(rows).groupby(level=[0, 1]).median().rename("half").reset_index()
    x = x[(x.day <= LAST) & x.name.isin(hl["live"].columns) & ~x.name.isin(["BTC", "ETH"])]
    look = lambda m: m.stack().rename_axis(["day", "name"])  # noqa: E731
    x = x.set_index(["day", "name"]).join(look(hl["med"]).rename("usd")).join(look(lone(hl["live"], bn)).rename("alone")).join(look(hl["age"]).rename("age")).dropna(subset=["usd"]).reset_index()
    assert not x.duplicated(["day", "name"]).any()
    x["side"] = np.where(x.alone.astype(bool), "without Binance", "on both")
    x["class"] = pd.cut(x.usd, [0, 5e5, 1e6, 2e6, 5e6, np.inf], labels=["below 0.5", "0.5 to 1", "1 to 2", "2 to 5", "5 and more"], right=False)
    x["quarter"] = x.day.dt.to_period("Q")
    q = lambda v: pd.Series({"coin-days": len(v), "coins": np.nan, "middle": v.median(), "nine tenths below": v.quantile(.9)})  # noqa: E731
    pd.set_option("display.width", 200)
    for by in ("quarter", "class"):
        t = x.groupby([by, "side"], observed=True).half.apply(q).unstack([1, 2]).drop(columns="coins", level=1)
        print(f"\nhalf-spread of 6,000 dollars in bp, by {by}\n" + t.round(1).to_string())
    y = x[(x.age >= 30) & (x.usd >= 5e5)]
    print("\nat least 0.5 million and 30 days\n" + y.groupby(["side"]).half.apply(q).unstack().drop(columns="coins").round(1).to_string())
    y = x[(x.age >= 30) & (x.usd >= 1e6)]
    print("\nat least 1 million and 30 days\n" + y.groupby(["side"]).half.apply(q).unstack().drop(columns="coins").round(1).to_string())


if __name__ == "__main__":
    globals()[sys.argv[1]](*sys.argv[2:])
