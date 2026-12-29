"""Checks (protocol section 7), ticker map and vintage comparison for the Coin Metrics load of r04_cm_load.py.

Prints finished statistics only; writes ticker_map.csv into the store folder. No return of any coin is
computed. No Binance file dated after December 2024 is opened.
"""
# ruff: noqa: E501
import json
import os
import re
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = STORE / "ext" / "cr_coinmetrics"
BARS = STORE / "ext" / "crypto_archive" / "raw" / "data" / "futures" / "um" / "monthly" / "klines"
END = pd.Timestamp("2024-12-31")
# Names that do not follow the ticker (changed names, other ids). The price check below still decides.
BY_HAND = {"IOTA": ["miota"], "RONIN": ["ron"], "DODOX": ["dodo"], "LUNA": ["luna"], "LUNA2": ["luna2", "luna"],
           "LUNC": ["luna", "lunc"], "MATIC": ["matic", "pol"], "POL": ["pol", "matic"], "FTM": ["ftm"],
           "RNDR": ["rndr", "render"], "RENDER": ["render", "rndr"], "NEIRO": ["neirocto"], "RAYSOL": ["ray"],
           "VELODROME": ["velo_velodromefinance"], "BANANAS31": ["bananas31"]}


def head(t):
    print(f"\n=== {t}")


def binance():
    out = {}
    for p in sorted(BARS.iterdir()):
        files = [f for f in sorted((p / "1d").glob("*.zip")) if f.stem.split("-1d-")[1] <= "2024-12"]
        if not files:
            continue
        frames = []
        for f in files:
            with zipfile.ZipFile(f) as z:
                raw = pd.read_csv(z.open(z.namelist()[0]), header=None, usecols=[0, 4, 5], dtype=str)
            raw = raw[raw[0].str.isdigit()]
            frames.append(raw.astype(float))
        b = pd.concat(frames)
        b.columns = ["ms", "close", "volume"]
        b["day"] = pd.to_datetime(b.ms, unit="ms").dt.normalize()
        b = b[(b.volume > 0) & (b.day <= END)].drop_duplicates("day").set_index("day")
        if len(b):
            out[p.name] = b.close
    return out


def ticker_map(d, bn):
    price = {a: g.set_index("day").PriceUSD.dropna() for a, g in d.groupby("asset")}
    price = {a: s for a, s in price.items() if len(s)}
    capdays = d.groupby("asset").CapMrktEstUSD.count()
    rows = []
    for sym, close in bn.items():
        stem = re.sub(r"(USDT|BUSD|USDC)(SETTLED)?$", "", sym)
        m = re.match(r"^(1000000|1000|1M)(?=[A-Z])", stem)
        mult = {"1000000": 1e6, "1M": 1e6, "1000": 1e3}[m.group(1)] if m else 1.0
        base = stem[m.end():] if m else stem
        cands = BY_HAND.get(base) or [a for a in price if a == base.lower() or a.split("_")[0] == base.lower()]
        best = None
        for a in cands:
            if a not in price:
                continue
            j = pd.concat([close, price[a]], axis=1, join="inner").dropna()
            if not len(j):
                continue
            r = float(np.median(j.close / mult / j.PriceUSD))
            key = (not 0.97 <= r <= 1.03, -len(j) if 0.97 <= r <= 1.03 else abs(np.log(r)), a != base.lower())
            if best is None or key < best[0]:
                best = (key, a, r, len(j))
        a, r, n = (best[1], best[2], best[3]) if best else ("", np.nan, 0)
        flag = ("no asset with a price" if not best else "ratio outside 0.97-1.03" if not 0.97 <= r <= 1.03
                else "fewer than 30 shared days" if n < 30 else "")
        years = sorted(set(close.index.year))
        rows.append({"symbol": sym, "asset": a, "multiplier": int(mult), "by_hand": base in BY_HAND,
                     "median_ratio": r, "shared_days": n, "flag": flag, "first_bar": close.index.min().date(),
                     "last_bar": close.index.max().date(), "dead_by_2024": close.index.max() < END,
                     "years": " ".join(map(str, years)), "capmrktest_days": int(capdays.get(a, 0)) if a else 0})
    t = pd.DataFrame(rows)
    t.to_csv(OUT / "ticker_map.csv", index=False)
    return t


def matched_counts(t, d):
    head("perpetuals traded in the year: all / matched and price-checked / of these with CapMrktEstUSD that year")
    cap = d.dropna(subset=["CapMrktEstUSD"])
    have = set(zip(cap.asset, cap.day.dt.year, strict=True))
    for y in range(2020, 2025):
        x = t[t.years.str.contains(str(y))]
        for name, g in (("alive at end 2024", x[~x.dead_by_2024]), ("ended before end 2024", x[x.dead_by_2024])):
            ok = g[g.flag == ""]
            print(y, f"{name:22s}", len(g), len(ok), sum((a, y) in have for a in ok.asset))
    head("flags")
    print(t.flag.replace("", "ok").value_counts().to_string())
    for f in sorted(set(t.flag) - {""}):
        x = t[t.flag == f]
        print(f, "->", ", ".join(f"{s}{'+' if dd else ''}({a} {r:.2f} {n})" if a else f"{s}{'+' if dd else ''}"
                               for s, a, r, n, dd in zip(x.symbol, x.asset, x.median_ratio, x.shared_days, x.dead_by_2024,
                                                         strict=True)))
    print("matched by hand:", ", ".join(f"{s}->{a}" for s, a in zip(t.symbol, t.asset, strict=True) if a and
                                        re.sub(r"^(1000000|1000|1M)", "", s).split("USDT")[0].lower() != a))


def second_source(t, d, bn):
    head("second source: Binance perpetual daily close against PriceUSD")
    price = d.dropna(subset=["PriceUSD"]).set_index(["asset", "day"]).PriceUSD
    for shift in (-1, 0, 1):
        diffs = []
        for s, a, m, f in zip(t.symbol, t.asset, t.multiplier, t.flag, strict=True):
            if f:
                continue
            c = bn[s] / m
            p = price.loc[a].copy()
            p.index = p.index + pd.Timedelta(days=shift)
            j = pd.concat([c, p], axis=1, join="inner").dropna()
            diffs.append(pd.Series(np.abs(np.log(j.close / j.PriceUSD)).values,
                                   index=pd.MultiIndex.from_product([[s], j.index])))
        x = pd.concat(diffs)
        print(f"PriceUSD of day d{-shift:+d} against close of day d: {len(x)} coin-days, median abs gap "
              f"{x.median():.5f}, over 1% {np.mean(x > .01):.4f}, over 5% {np.mean(x > .05):.4f}")
        if shift == 0:
            per = x.groupby(level=0).apply(lambda v: np.mean(v > .05))
            print("  coins with more than 5% of days over 5% apart:", {k: round(v, 3) for k, v in per[per > .05].items()})


def basics(d):
    head("shape, double rows, late rows")
    print(len(d), "rows", d.asset.nunique(), "assets", d.day.min().date(), d.day.max().date(),
          "double", int(d.duplicated(["asset", "day"]).sum()), "after end", int((d.day > END).sum()))
    head("per metric: assets, coin-days, gaps (missing days inside first..last), assets with gaps, zero, negative")
    for c in ["CapMrktEstUSD", "CapMrktCurUSD", "PriceUSD", "SplyCur", "AssetEODCompletionTime", "AdrActCnt",
              "AdrBalCnt", "TxCnt", "TxTfrCnt", "IssTotNtv", "FeeTotNtv", "FlowInExNtv", "SplyExNtv",
              "CapMVRVCur", "volume_reported_spot_usd_1d"]:
        x = d.dropna(subset=[c])
        g = x.groupby("asset").day.agg(["min", "max", "count"])
        gap = (g["max"] - g["min"]).dt.days + 1 - g["count"]
        print(f"{c:28s} {len(g):5d} {len(x):8d} gaps {int(gap.sum()):6d} in {int((gap > 0).sum()):3d} "
              f"zero {int((x[c] == 0).sum()):6d} neg {int((x[c] < 0).sum()):3d} "
              f"first {x.day.min().date()} last {x.day.max().date()}")
    head("CapMrktEstUSD without a price, and price without CapMrktEstUSD (coin-days, inside the span of both)")
    cap, pr = d.CapMrktEstUSD.notna(), d.PriceUSD.notna()
    print(int((cap & ~pr).sum()), int((pr & ~cap & d.asset.isin(d[cap].asset) & (d.day >= d[cap].day.min())).sum()))


def implied(d):
    x = d[(d.CapMrktEstUSD > 0) & (d.PriceUSD > 0)][["asset", "day", "CapMrktEstUSD", "PriceUSD", "SplyCur"]].copy()
    x["S"] = x.CapMrktEstUSD / x.PriceUSD
    g = x.groupby("asset")
    one = g.day.diff().dt.days == 1
    for c in ("S", "PriceUSD", "CapMrktEstUSD"):
        x["d_" + c] = np.log(x[c]).groupby(x.asset).diff().where(one)
    return x


def behaviour(x):
    head("implied supply S = CapMrktEstUSD / PriceUSD: daily log changes, by year")
    x = x.dropna(subset=["d_S"])
    for y, g in x.groupby(x.day.dt.year):
        a = g.d_S.abs()
        print(y, f"assets {g.asset.nunique():4d} days {len(g):7d} exactly flat(<1e-9) {np.mean(a < 1e-9):.3f} "
                 f"<0.01% {np.mean(a < 1e-4):.3f} 0.01-1% {np.mean((a >= 1e-4) & (a < .01)):.3f} "
                 f"1-5% {np.mean((a >= .01) & (a < .05)):.4f} 5-20% {np.mean((a >= .05) & (a < .2)):.4f} "
                 f">20% {np.mean(a >= .2):.4f}")


def stale_and_jumps(x):
    head("stale runs of S (constant to 1e-6) and what ends them, by year of the run's end")
    runs = []
    for a, g in x.groupby("asset"):
        v, day, pr = np.log(g.S.values), g.day.values, g.PriceUSD.values
        start = 0
        for i in range(1, len(v) + 1):
            if i == len(v) or abs(v[i] - v[start]) > 1e-6:
                step = v[i] - v[i - 1] if i < len(v) else np.nan
                runs.append((a, pd.Timestamp(day[i - 1]).year, i - start, step, len(np.unique(pr[start:i])) == 1))
                start = i
    r = pd.DataFrame(runs, columns=["asset", "year", "n", "step", "price_flat"])
    for y, g in r.groupby("year"):
        long = g[g.n >= 28]
        st = long.step.abs().dropna()
        print(y, f"share of coin-days in runs of 28+ days {long.n.sum() / g.n.sum():.3f}, of 7+ {g[g.n >= 7].n.sum() / g.n.sum():.3f}; "
                 f"runs {len(long)} in {long.asset.nunique()} coins; step after: median {st.median():.4f}, "
                 f"90th {st.quantile(.9) if len(st) else np.nan:.4f}")
    share = r[r.n >= 28].groupby("asset").n.sum() / r.groupby("asset").n.sum()
    share = share.reindex(r.asset.unique()).fillna(0)
    print("assets by share of days in 28+ day runs: none", int((share == 0).sum()), "under half",
          int(((share > 0) & (share < .5)).sum()), "half or more", int((share >= .5).sum()))
    head("jumps in S beyond 20% in a day")
    j = x[x.d_S.abs() > np.log(1.2)]
    kind = np.where(j.d_PriceUSD.abs() < j.d_S.abs() / 5, "supply figure moved (price did not)",
                    np.where(j.d_CapMrktEstUSD.abs() < j.d_S.abs() / 5, "price moved, market value did not",
                             "both moved"))
    print(len(j), "jumps in", j.asset.nunique(), "coins")
    print(pd.Series(kind).value_counts().to_string())
    back = 0
    s = {a: g.set_index("day").S for a, g in x.groupby("asset")}
    for a, day, d_s, now in zip(j.asset, j.day, j.d_S, j.S, strict=True):
        later = s[a][day + pd.Timedelta(days=1):day + pd.Timedelta(days=7)]
        before = np.log(now) - d_s
        back += bool((np.abs(np.log(later) - before) < abs(d_s) / 5).any())
    print("undone within 7 days:", back)
    print("most jumps:", j.asset.value_counts().head(15).to_dict())
    big = x[x.d_S.abs() > np.log(2)]
    print("beyond twofold:", len(big), "in", big.asset.nunique(), "coins")
    print("price alone beyond threefold in a day:", int((x.d_PriceUSD.abs() > np.log(3)).sum()), "coin-days in",
          x[x.d_PriceUSD.abs() > np.log(3)].asset.nunique(), "coins")


def against_splycur(x):
    head("S against SplyCur, coin by coin")
    y = x.dropna(subset=["SplyCur"])
    y = y[y.SplyCur > 0]
    rows = []
    for a, g in y.groupby("asset"):
        g = g.set_index("day")
        full = g.reindex(pd.date_range(g.index.min(), g.index.max()))
        d28 = np.log(full[["S", "SplyCur"]]).diff(28).dropna().iloc[::28]
        ok = len(d28) >= 6 and d28.S.std() > 0 and d28.SplyCur.std() > 0
        rows.append((a, len(g), float(np.median(g.S / g.SplyCur)),
                     d28.S.corr(d28.SplyCur) if ok else np.nan, d28.S.corr(d28.SplyCur, method="spearman") if ok else np.nan,
                     float(np.median(np.abs(d28.S - d28.SplyCur))) if len(d28) else np.nan,
                     float(np.mean(np.abs(d28.S - d28.SplyCur) > .05)) if len(d28) else np.nan))
    r = pd.DataFrame(rows, columns=["asset", "days", "ratio", "corr", "rank_corr", "med_gap", "gap5"])
    print(len(r), "coins with both,", len(y), "coin-days")
    for lo, hi in ((0, .5), (.5, .8), (.8, .97), (.97, 1.03), (1.03, 1.25), (1.25, 2), (2, 1e9)):
        print(f"  median ratio S/SplyCur {lo}-{hi}: {int(((r.ratio >= lo) & (r.ratio < hi)).sum())}")
    print("correlation of 28-day changes (non-overlapping), coins with 6+:", int(r["corr"].notna().sum()),
          "median", round(r["corr"].median(), 3), "quartiles", r["corr"].quantile([.25, .75]).round(3).tolist(),
          "rank median", round(r.rank_corr.median(), 3))
    print("median over coins of the median gap in 28-day supply change:", round(r.med_gap.median(), 5),
          " share of 28-day steps over 5 points apart:", round(np.average(r.gap5.dropna(), weights=r.days[r.gap5.notna()]), 4))


def completion(d):
    head("AssetEODCompletionTime minus the end of the day, hours, by year of the day")
    x = d.dropna(subset=["AssetEODCompletionTime"])
    h = (x.AssetEODCompletionTime - (x.day + pd.Timedelta(days=1) - pd.Timestamp("1970-01-01")).dt.total_seconds()) / 3600
    for y, g in h.groupby(x.day.dt.year):
        print(y, f"n {len(g):6d} median {g.median():9.1f} 10th {g.quantile(.1):9.1f} 90th {g.quantile(.9):9.1f} "
                 f"over 24h {np.mean(g > 24):.3f}")
    cap = d.dropna(subset=["CapMrktEstUSD"])
    print("CapMrktEstUSD coin-days that carry a completion time:", round(cap.AssetEODCompletionTime.notna().mean(), 3))


def delisting(d, t):
    head("delisting coverage")
    cap = d.dropna(subset=["CapMrktEstUSD"]).groupby("asset").day.max()
    pr = d.dropna(subset=["PriceUSD"]).groupby("asset").day.max()
    print("assets with CapMrktEstUSD", len(cap), "ending before 2024-12-31:", int((cap < END).sum()),
          "| with PriceUSD", len(pr), "ending before:", int((pr < END).sum()))
    dead = t[t.dead_by_2024]
    print("perpetuals ended before end 2024:", len(dead), "matched:", int((dead.flag == "").sum()),
          "with CapMrktEstUSD:", int(((dead.flag == "") & (dead.capmrktest_days > 0)).sum()))
    for s, a, last, f in zip(dead.symbol, dead.asset, dead.last_bar, dead.flag, strict=True):
        if not f:
            c = cap.get(a)
            print(f"  {s} ends {last}; CM value to {c.date() if c is not None else '-'}")


def published(d):
    head("published numbers: Bitcoin's supply")
    s = d[d.asset == "btc"].set_index("day").SplyCur
    over = s[s >= 19_000_000].index.min()
    print("first day with 19,000,000 or more:", over.date(), "(widely reported: mined on 1 April 2022)")
    at = s[pd.Timestamp("2024-04-19")]
    print("end of 19 April 2024, coins short of 19,687,500 (the schedule's supply at the halving a few minutes later):",
          round(19_687_500 - at, 1))


def with_price(v):
    """A vintage file without PriceUSD carries ReferenceRateUSD, stamped at the START of the day (= close of the day before)."""
    if "ReferenceRateUSD" not in v:
        return v
    ref = v.ReferenceRateUSD.dropna().reset_index()
    ref["day"] = ref.day - pd.Timedelta(days=1)
    v = v.copy()
    v["PriceUSD"] = v.PriceUSD.fillna(ref.set_index(["asset", "day"]).ReferenceRateUSD.reindex(v.index))
    return v


def reference_shift(d):
    head("ReferenceRateUSD in the 2024-12-31 files against PriceUSD today, by shift of the date")
    v = pd.read_parquet(OUT / "vintages" / "2024-12-31.parquet").dropna(subset=["ReferenceRateUSD"])
    p = d.dropna(subset=["PriceUSD"]).set_index(["asset", "day"]).PriceUSD
    for shift in (-1, 0, 1):
        a = v.assign(day=v.day + pd.Timedelta(days=shift)).set_index(["asset", "day"])[["ReferenceRateUSD"]]
        j = a.join(p, how="inner")
        r = (j.PriceUSD / j.ReferenceRateUSD - 1).abs()
        print(f"rate of day d against PriceUSD of day d{shift:+d}: {len(j)} coin-days, median gap {r.median():.5f}, over 1% {np.mean(r > .01):.3f}")


def growth_and_noise(x, t):
    ok = set(t.asset[t.flag == ""])
    head("small daily moves of S (0.01% to 1%): emission or price noise?")
    y = x[x.d_S.abs().between(1e-4, .01)]
    print(len(y), "coin-days, upward", round(float((y.d_S > 0).mean()), 3), "rank correlation with the price change",
          round(y.d_S.corr(y.d_PriceUSD, method="spearman"), 3))
    head("28-day growth of S at month ends, matched perpetuals: n, exactly 0, within 0.1%, below -1%, above 1%, 5%, 20%")
    g = []
    for _, q in x[x.asset.isin(ok)].groupby("asset"):
        s = np.log(q.set_index("day").S)
        s = s.reindex(pd.date_range(s.index.min(), s.index.max())).diff(28)
        g += [(day.year, v) for day, v in s[s.index.is_month_end].dropna().items()]
    g = pd.DataFrame(g, columns=["y", "g"])
    for y, q in g[g.y >= 2020].groupby("y"):
        print(y, len(q), *[round(float(v), 3) for v in ((q.g.abs() < 1e-9).mean(), (q.g.abs() < 1e-3).mean(), (q.g < -.01).mean(),
                                                       (q.g > .01).mean(), (q.g > .05).mean(), (q.g > .2).mean())])
    head("matched perpetuals: share of coin-days in runs of 28+ flat days of S, and coins flat the whole year")
    for y in (2021, 2022, 2023, 2024):
        q = x[x.asset.isin(ok) & (x.day.dt.year == y)]
        run = (q.d_S.abs() > 1e-6).groupby(q.asset).cumsum()
        n = q.groupby([q.asset, run]).size()
        flat = q.groupby("asset").d_S.apply(lambda v: (v.abs().fillna(0) < 1e-6).all())
        print(y, f"share {n[n >= 28].sum() / n.sum():.3f} coins {len(flat)} flat all year {int(flat.sum())}")


def zeros(d, t):
    head("CapMrktEstUSD equal to zero")
    z = d[d.CapMrktEstUSD == 0]
    print(len(z), "coin-days,", z.asset.nunique(), "assets; by year", z.day.dt.year.value_counts().sort_index().to_dict())
    ok = set(t.asset[t.flag == ""])
    print("in matched perpetuals:", int(z.asset.isin(ok).sum()), "coin-days,", sorted(set(z.asset) & ok))


def dropped(d, t):
    head("assets in the vintages with no price today (vintages/dropped.parquet)")
    x = pd.read_parquet(OUT / "vintages" / "dropped.parquet")
    n = x.groupby("asset")[["ReferenceRateUSD", "PriceUSD", "CapMrktEstUSD", "SplyCur"]].count()
    print(len(n), "assets; more than 30 days of: price or reference rate", int(((n.ReferenceRateUSD > 30) | (n.PriceUSD > 30)).sum()),
          "| market value", int((n.CapMrktEstUSD > 30).sum()), "| SplyCur", int((n.SplyCur > 30).sum()))
    syms = t[t.flag == "no asset with a price"].symbol
    base = {s: re.sub(r"^(1000000|1000|1M)(?=[A-Z])", "", re.sub(r"USDT(SETTLED)?$", "", s)).lower() for s in syms}
    got = {s: b for s, b in base.items() if b in n.index and max(n.loc[b].ReferenceRateUSD, n.loc[b].PriceUSD) > 30}
    print("unmatched perpetuals whose ticker has an old price there (not price-checked):", sorted(got))


def freshness_and_backfill(d):
    head("vintage files: days from a coin's last value to the file's date (how late a value arrived)")
    for p in sorted((OUT / "vintages").glob("20*.parquet")):
        v = pd.read_parquet(p)
        for c in ("CapMrktEstUSD", "SplyCur"):
            if c in v:
                last = v.dropna(subset=[c]).groupby("asset").day.max()
                late = (pd.Timestamp(p.stem) - last).dt.days
                print(p.stem, f"{c:14s} coins {len(late):3d}, last value of the day before: {int((late == 1).sum())}")
    head("CapMrktEstUSD shown today but absent from the files of the date (written later), 2022-12 and 2024-12")
    for day in ("2022-12-31", "2024-12-31"):
        v = pd.read_parquet(OUT / "vintages" / f"{day}.parquet").dropna(subset=["CapMrktEstUSD"])
        n = d.dropna(subset=["CapMrktEstUSD"])
        n = n[n.asset.isin(v.asset) & (n.day <= v.day.max())]
        a, b = (z.set_index(["asset", "day"]).index for z in (v, n))
        new, lost = b.difference(a), a.difference(b)
        print(day, "new", len(new), pd.Series(new.get_level_values(0)).value_counts().head(6).to_dict(),
              "| withdrawn", len(lost), pd.Series(lost.get_level_values(0)).value_counts().head(4).to_dict())


def vintages(d):
    heads = json.loads((OUT / "vintages" / "commits.json").read_text())
    head("vintages: assets in the repository, gone at the next vintage")
    names = [set(h["names"]) for h in heads]
    for i, h in enumerate(heads):
        gone = sorted(names[i] - names[i + 1]) if i + 1 < len(names) else []
        print(h["vintage"], len(names[i]), "gone by next:", len(gone), gone[:20])
    print("in any vintage, no longer in today's catalogue:",
          sorted(set().union(*names) - set(pd.read_csv(OUT / "catalog_1d_community.csv.gz", keep_default_na=False).asset)))
    now = d.copy()
    now["S"] = now.CapMrktEstUSD / now.PriceUSD
    now = now.set_index(["asset", "day"])
    for h in heads:
        v = pd.read_parquet(OUT / "vintages" / f"{h['vintage']}.parquet").set_index(["asset", "day"])
        v = with_price(v)
        if "CapMrktEstUSD" in v:
            v["S"] = v.CapMrktEstUSD / v.PriceUSD
        head(f"vintage {h['vintage']} (committed {h['committed'][:10]}, {v.index.get_level_values(0).nunique()} files) against today")
        coins = v.index.get_level_values(0).unique()
        n = now[now.index.get_level_values(0).isin(coins) & (now.index.get_level_values(1) <= v.index.get_level_values(1).max())]
        for c in ["CapMrktEstUSD", "PriceUSD", "SplyCur", "CapMrktCurUSD", "S"]:
            if c not in v:
                print(f"{c}: not in the files of this date")
                continue
            a, b = v[c].where(v[c] > 0).dropna(), n[c].where(n[c] > 0).dropna()
            j = pd.concat([a.rename("then"), b.rename("now")], axis=1, join="inner")
            if not len(j):
                continue
            r = (j.now / j.then - 1).abs()
            print(f"{c:14s} both {len(j):6d} >1% {np.mean(r > .01):.4f} >5% {np.mean(r > .05):.4f} >20% {np.mean(r > .2):.4f} "
                  f"| only then {len(a) - len(j)} ({a.index.difference(b.index).get_level_values(0).nunique()} coins), "
                  f"only now {len(b) - len(j)} ({b.index.difference(a.index).get_level_values(0).nunique()} coins)")
            if c in ("CapMrktEstUSD", "SplyCur", "PriceUSD"):
                w = (r > .05).groupby(level=0).agg(["sum", "mean"]).sort_values("sum", ascending=False)
                w = w[w["sum"] > 0]
                print(f"    coins with any day >5%: {len(w)}; most: " +
                      ", ".join(f"{k} {int(x['sum'])}d/{x['mean']:.2f}" for k, x in w.head(10).iterrows()))
        if "CapMrktEstUSD" not in v:
            continue
        j = v[["CapMrktEstUSD", "PriceUSD", "S"]].join(n[["CapMrktEstUSD", "PriceUSD", "S"]].add_suffix("_now"), how="inner").dropna()
        diff = (j.CapMrktEstUSD_now / j.CapMrktEstUSD - 1).abs() > .05
        ps = (j.PriceUSD_now / j.PriceUSD - 1).abs() > .01
        ss = (j.S_now / j.S - 1).abs() > .01
        print(f"  days with market value >5% off: {int(diff.sum())}; supply only {int((diff & ss & ~ps).sum())}, "
              f"price only {int((diff & ps & ~ss).sum())}, both {int((diff & ps & ss).sum())}, neither >1% {int((diff & ~ps & ~ss).sum())}")
        recent = j[j.index.get_level_values(1) > j.index.get_level_values(1).max() - pd.Timedelta(days=30)]
        r = (recent.S_now / recent.S - 1).abs()
        print(f"  last 30 days before the vintage: {len(r)} coin-days, S >1% {np.mean(r > .01):.3f} >5% {np.mean(r > .05):.3f} >20% {np.mean(r > .2):.3f}")
        # 28-day supply growth as seen then and as seen now, at month ends
        then, new = (np.log(j[k]).unstack(0) for k in ("S", "S_now"))
        then, new = (z.reindex(pd.date_range(z.index.min(), z.index.max())).diff(28) for z in (then, new))
        ends = then.index[then.index.is_month_end]
        a, b = then.loc[ends].stack(), new.loc[ends].stack()
        a, b = a.align(b, join="inner")
        rc = [then.loc[e].corr(new.loc[e], method="spearman") for e in ends if (then.loc[e].notna() & new.loc[e].notna()).sum() >= 15]
        print(f"  28-day growth of S at month ends: {len(a)} coin-months, over 2 points apart {np.mean((a - b).abs() > .02):.3f}, "
              f"over 5 points {np.mean((a - b).abs() > .05):.3f}; rank correlation across coins, median of {len(rc)} months "
              f"{np.median(rc) if rc else np.nan:.3f}, lowest {np.min(rc) if rc else np.nan:.3f}")


if __name__ == "__main__":
    d = pd.read_parquet(OUT / "daily.parquet")
    basics(d)
    x = implied(d)
    behaviour(x)
    stale_and_jumps(x)
    against_splycur(x)
    completion(d)
    published(d)
    reference_shift(d)
    bn = binance()
    t = ticker_map(d, bn)
    matched_counts(t, d)
    growth_and_noise(x, t)
    zeros(d, t)
    dropped(d, t)
    second_source(t, d, bn)
    delisting(d, t)
    vintages(d)
    freshness_and_backfill(d)
