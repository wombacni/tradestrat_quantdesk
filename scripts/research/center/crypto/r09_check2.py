# ruff: noqa: E501, B905
"""Second checker of crypto-r09: rebuilt funding rate, bill by the minute, half spread.

Written from the round page alone. Premium bars are used only if they end at or before the stamp
(minus the lead). Price moves are multiplied by one random sign a day as soon as they are formed;
no mean, median or sign of a move is computed or stored. Nothing of 2025 or later is opened.

Choices where the page is open:
  interest 0.01% (both versions), clamp +-0.05%, no cap or floor of the contract
  minute premium = (open + high + low + close) / 4; weights 1..n over the bars present
  at least 95% of the minutes from the interval start to stamp minus lead
  fit sample: every funding stamp 2021-2024 whose interval is covered by the drawn days
  24 h dollars: 288 five-minute store bars ending at the stamp
  spread: each quote holds from its transaction_time to the next one
"""

import io
import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r09_check as first  # stamps and five-minute bars (earlier checker)

STORE = os.environ["QUANTDESK_STORE"]
MIN = f"{STORE}/ext/cr_funding_minutes"
DAILY = f"{MIN}/raw/data/futures/um/daily"
OUT = Path(
    os.environ.get("CHECK_OUT", "/private/tmp/claude-501/s/873273256953/scratchpad/crypto/checker2")
)
M, H = 60_000, 3_600_000
T0 = first.T0
END = 1735689600000  # 2025-01-01
NMIN = (END - T0) // M
LEADS = (60, 15, 5, 1, 0)
LINE = -0.003


def read_days(kind, sym, cols):
    """Dense minute arrays 2020-2024 from the daily zips of one symbol; later files are not opened."""  # noqa: E501
    out = {c: np.full(NMIN, np.nan) for c in cols}
    folder = Path(DAILY) / kind / sym / "1m"
    for p in sorted(folder.glob("*.zip")):
        date = re.search(r"(\d{4}-\d{2}-\d{2})\.zip$", p.name).group(1)
        if date >= "2025":
            continue
        with zipfile.ZipFile(p) as z:
            raw = z.read(z.namelist()[0])
        skip = 0 if raw[:1].isdigit() else 1
        d = pd.read_csv(io.BytesIO(raw), header=None, skiprows=skip)
        t = d[0].to_numpy(dtype=np.int64)
        i = (t - T0) // M
        ok = (i >= 0) & (i < NMIN)
        for c, col in cols.items():
            out[c][i[ok]] = d[col].to_numpy(dtype=float)[ok]
    return out


def funding():
    out = []
    for sym in sorted(os.listdir(first.FUND)):
        for path in sorted(Path(first.FUND, sym).glob("*.zip")):
            if re.search(r"(\d{4}-\d{2})\.zip$", path.name).group(1) >= "2025":
                continue
            with zipfile.ZipFile(path) as z:
                d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
            d["sym"] = sym
            out.append(d)
    df = pd.concat(out, ignore_index=True)
    df["hour"] = (df.calc_time + H // 2) // H * H
    df["sym"] = df.sym.str.replace(r"[_-]?SETTLED$", "", regex=True)
    df = df[df.sym.str.endswith("USDT")]
    df["a"] = df.last_funding_rate.abs()
    df = df.sort_values(["sym", "hour", "a"]).drop_duplicates(["sym", "hour"], keep="last")
    df = df[(df.hour >= first_ms(2021)) & (df.hour < END)]
    df["year"] = pd.to_datetime(df.hour, unit="ms").dt.year
    df = df.rename(columns={"last_funding_rate": "paid", "funding_interval_hours": "iv"})
    return df[["sym", "hour", "year", "iv", "paid"]].reset_index(drop=True)


def first_ms(year):
    return int(pd.Timestamp(f"{year}-01-01").value // 1_000_000)


def rebuild(df):
    """Premium average P at each lead, only bars that end at or before stamp - lead."""
    res = {a: np.full(len(df), np.nan) for a in LEADS}
    have = set(os.listdir(f"{DAILY}/premiumIndexKlines"))
    for sym, g in df.groupby("sym"):
        if sym not in have:
            continue
        v = read_days("premiumIndexKlines", sym, {"o": 1, "h": 2, "l": 3, "c": 4})
        p = (v["o"] + v["h"] + v["l"] + v["c"]) / 4
        for ix, hour, iv in zip(g.index, g.hour, g.iv, strict=False):
            s = (hour - T0) // M
            start = s - int(iv) * 60
            if start < 0:
                continue
            for a in LEADS:
                seg = p[start : s - a]  # bar i ends at minute i+1 <= s-a
                seg = seg[np.isfinite(seg)]
                if len(seg) >= 0.95 * (int(iv) * 60 - a):
                    w = np.arange(1, len(seg) + 1)
                    res[a][ix] = (w * seg).sum() / w.sum()
    for a in LEADS:
        prem = res[a]
        raw = prem + np.clip(0.0001 - prem, -0.0005, 0.0005)
        df[f"flat{a}"] = raw
        df[f"scaled{a}"] = raw * df.iv / 8
    return df


def part_a(df):
    print("== A fit at 0 minutes: median |exp-paid| (bp) and share within 0.1 bp")
    version = {}
    for (iv, year), g in df.dropna(subset=["flat0"]).groupby(["iv", "year"]):
        stat = {}
        for v in ("flat", "scaled"):
            e = (g[f"{v}0"] - g.paid).abs()
            stat[v] = (e.median() * 1e4, (e <= 1e-5).mean())
        best = min(stat, key=lambda v: (stat[v][0], -stat[v][1]))
        version[(iv, year)] = best
        print(
            f"  iv {iv} {year} n {len(g):6d} | flat {stat['flat'][0]:7.3f} {stat['flat'][1]:.3f}"
            f" | scaled {stat['scaled'][0]:7.3f} {stat['scaled'][1]:.3f} -> "
            f"{'same' if iv == 8 else best}"
        )
    key = list(zip(df.iv, df.year, strict=False))
    scaled = np.array([version.get(k, "scaled") == "scaled" for k in key])
    for a in LEADS:
        df[f"exp{a}"] = np.where(scaled, df[f"scaled{a}"], df[f"flat{a}"])
    print("stamps paid <= -0.3%: lead, n, median and 90% of |exp-paid| (%)")
    big = df[df.paid <= LINE + 1e-12]
    print("  (stamps paid <= -0.3% with any file)", len(big))
    for a in LEADS:
        e = (big[f"exp{a}"] - big.paid).abs().dropna() * 100
        print(f"  {a:2d}: n {len(e):5d} median {e.median():.4f} p90 {e.quantile(0.9):.4f}")
    print("stamps expected <= -0.3%: lead, n, share paid <= -0.3%, <= -0.2%, large paid missed")
    for a in LEADS:
        x = df[df[f"exp{a}"] <= LINE + 1e-12]
        lg = df[(df.paid <= LINE + 1e-12) & df[f"exp{a}"].notna()]
        print(
            f"  {a:2d}: n {len(x):5d} {(x.paid <= LINE + 1e-12).mean():.4f}"
            f" {(x.paid <= -0.002 + 1e-12).mean():.4f} missed {(lg[f'exp{a}'] > LINE + 1e-12).sum()}"  # noqa: E501
        )
    return df


def dollars24(df):
    meta = __import__("json").load(open(f"{first.BARS}/done.json"))
    rows = {}
    for i, n in enumerate(meta["names"]):
        rows.setdefault(n.split("/")[0], []).append(i)
    qu = np.load(f"{first.BARS}/quote.npy", mmap_mode="r")
    out = np.zeros(len(df))
    for sym, g in df.groupby("sym"):
        if sym not in rows:
            continue
        q = np.zeros(qu.shape[1])
        for j in rows[sym]:
            q += np.nan_to_num(np.asarray(qu[j], dtype=float))
        cum = np.concatenate([[0.0], np.cumsum(q)])
        k = (g.hour.to_numpy() - T0) // 300_000 - 1
        ok = (k >= 0) & (k < len(q))
        out[g.index.to_numpy()[ok]] = cum[k[ok] + 1] - cum[np.maximum(k[ok] - 287, 0)]
    return out


def part_b(df):
    df["q24"] = dollars24(df)
    cand = df[(df.exp15 <= LINE + 1e-12) & (df.hour <= first_ms(2025) - 4 * H)].copy()
    cand["q5"] = np.nan
    moves = {f: np.full(len(cand), np.nan) for f in (1, 2)}
    rng = np.random.default_rng(20261231)
    days = np.sort(df.hour.unique() // (24 * H))
    days = np.unique(days)
    sign = pd.Series(rng.choice([-1.0, 1.0], len(days)), index=days)
    cand["day"] = cand.hour // (24 * H)
    cand = cand.reset_index(drop=True)
    have = set(os.listdir(f"{DAILY}/klines"))
    for sym, g in cand.groupby("sym"):
        if sym not in have:
            continue
        v = read_days("klines", sym, {"o": 1, "qv": 7, "n": 8})
        price = np.where(v["n"] > 0, v["o"], np.nan)  # first price needs a trade in the bar
        for ix, hour, day in zip(g.index, g.hour, g.day, strict=False):
            s = (hour - T0) // M
            five = v["qv"][s - 20 : s - 15]  # bars starting 20..16 before
            cand.loc[ix, "q5"] = np.nansum(five) if np.isfinite(five).any() else np.nan
            z = sign.loc[day]
            if s + 15 < NMIN:
                moves[1][ix] = z * (price[s + 1] / price[s - 5] - 1)
                moves[2][ix] = z * (price[s + 15] / price[s + 1] - 1)
    cand["m1"], cand["m2"] = moves[1], moves[2]
    print(
        "\n== B candidates expected <= -0.3% at 15 min:",
        len(cand),
        "| with q24>=1e6:",
        int((cand.q24 >= 1e6).sum()),
        "| and q5>=1e5:",
        int(((cand.q24 >= 1e6) & (cand.q5 >= 1e5)).sum()),
    )
    sel = cand[(cand.q24 >= 1e6) & (cand.q5 >= 1e5)]
    cases = sel.sort_values(["hour", "exp15", "sym"]).groupby("hour").head(5)
    cases[["sym", "hour", "iv", "exp15", "paid"]].to_csv(OUT / "cases.csv", index=False)
    for label, ys in (
        ("2021-23", (2021, 2022, 2023)),
        ("2024", (2024,)),
        ("all", (2021, 2022, 2023, 2024)),
    ):
        c = cases[cases.year.isin(ys)]
        print(
            f" {label}: cases {len(c)} days {c.day.nunique()} contracts {c.sym.nunique()}"
            f" mean expected {c.exp15.mean() * 100:.4f}% mean paid {c.paid.mean() * 100:.4f}%"
        )
        for f, name in ((1, "-5..+1"), (2, "+1..+15")):
            z = c.dropna(subset=[f"m{f}"])
            x = z[f"m{f}"].to_numpy()
            err = np.sqrt((pd.Series(x).groupby(z.day.to_numpy()).sum() ** 2).sum()) / len(x)
            print(
                f"    {name:8s} n {len(x):5d} days {z.day.nunique():4d} sd {100 * x.std(ddof=1):.4f}%"  # noqa: E501
                f" rms {100 * np.sqrt((x**2).mean()):.4f}% err {100 * err:.4f}%"
            )
    return cases


# ---------------------------------------------------------------- after my figures were saved
def loss(cases, col, net, per_year):
    """Largest fall from a peak in a year of drawn days, fixed fifth of the account a case."""
    rng = np.random.default_rng(1)
    z = cases.dropna(subset=[col])
    d = ((z[col] + net / 1e4) * 0.2).groupby(z.day).sum().to_numpy()
    pool = np.r_[d, np.zeros(1461 - len(d))]
    n = int(round(365 * per_year / (len(z) / 4)))  # days of the 2021-24 mix for this count
    path = 1 + rng.choice(pool, (2000, n)).cumsum(axis=1)
    top = np.maximum(np.maximum.accumulate(path, axis=1), 1)
    dd = 1 - (path / top).min(axis=1)
    return np.median(dd), np.quantile(dd, 0.9)


def compare():
    lead = Path(f"{STORE}/nl_results/center/crypto/r09")
    d = pd.read_pickle(OUT / "stamps.pkl")
    d["stamp"] = pd.to_datetime(d.hour, unit="ms")
    k = pd.read_parquet(lead / "known.parquet").rename(columns={"plain": "sym"})
    j = d.merge(k, on=["sym", "stamp"], how="inner")
    print("lead rows", len(k), "| mine with exp0", int(d.exp0.notna().sum()), "| joined", len(j))
    for a in LEADS:
        z = j.dropna(subset=[f"exp{a}", f"e{a}"])
        gap = (z[f"exp{a}"] - z[f"e{a}"]).abs()
        print(
            f"  exp{a}: n {len(z)} corr {np.corrcoef(z[f'exp{a}'], z[f'e{a}'])[0, 1]:.6f}"
            f" max gap bp {gap.max() * 1e4:.3f} share >0.01 bp {(gap > 1e-6).mean():.4f}"
        )
    print("fit at 0 min, |paid| >= 0.1% only: n, flat median/90%, scaled median/90% (bp)")
    big = d[(d.paid.abs() >= 0.001)].dropna(subset=["flat0"])
    for (iv, year), g in big.groupby(["iv", "year"]):
        a, b = ((g[f"{v}0"] - g.paid).abs() * 1e4 for v in ("flat", "scaled"))
        print(
            f"  {iv} h {year}: n {len(g):5d} | {a.median():7.2f} {a.quantile(0.9):8.2f}"
            f" | {b.median():7.2f} {b.quantile(0.9):8.2f}"
        )
    two = d[(d.iv == 2) & (d.year == 2021)].dropna(subset=["flat0"])
    print("2 h 2021:", two[["sym", "stamp", "paid", "flat0"]].to_string(index=False), sep="\n")

    cases = part_b(d.drop(columns="stamp"))
    cases["stamp"] = pd.to_datetime(cases.hour, unit="ms")
    lc = pd.read_csv(lead / "cases.csv", parse_dates=["stamp"]).rename(columns={"plain": "sym"})
    m = cases.merge(lc, on=["sym", "stamp"], how="outer", indicator=True, suffixes=("", "_l"))
    print("cases mine", len(cases), "lead", len(lc), "|", m._merge.value_counts().to_dict())
    print(
        m[m._merge != "both"][["sym", "stamp", "_merge", "exp15", "paid", "q24", "q5"]].to_string(
            index=False
        )
    )
    b = m[m._merge == "both"]
    print(
        " corr exp15", np.corrcoef(b.exp15, b.e15)[0, 1], "max gap usd5", (b.q5 - b.usd).abs().max()
    )

    print(
        "\nselection: files were drawn on the PAID rate (|paid|>=0.1% and 100k in the last 5 min)"
    )
    meta = __import__("json").load(open(f"{first.BARS}/done.json"))
    row = {n.split("/")[0]: i for i, n in enumerate(meta["names"])}
    qu = np.load(f"{first.BARS}/quote.npy", mmap_mode="r")
    q5 = np.array(
        [
            np.nan_to_num(qu[row[s], (h - T0) // 300_000 - 1]) if s in row else 0
            for s, h in zip(cases.sym, cases.hour, strict=False)
        ]
    )
    own = (cases.paid.abs() >= 0.001) & (q5 >= 1e5)
    print(
        f"  cases whose own stamp would not have drawn its day: {(~own).sum()} of {len(cases)}"
        f" (|paid|<0.1%: {(cases.paid.abs() < 0.001).sum()}, dry last 5 min: {(q5 < 1e5).sum()})"
    )
    # check of the store's five-minute dollars against the raw minute files
    diff = []
    for r in cases.iloc[::150].itertuples():
        v = read_days("klines", r.sym, {"qv": 7})["qv"]
        s = (r.hour - T0) // M
        raw = v[s - 5 : s].sum()
        diff.append(abs(raw / qu[row[r.sym], (r.hour - T0) // 300_000 - 1] - 1))
    print(
        f"  store 5 min dollars vs raw minutes, {len(diff)} stamps: max rel. gap {np.nanmax(diff):.2e}"  # noqa: E501
    )

    print("\nlargest loss (my scrambled moves): net bp, cases a year -> middle, 1 in 10")
    for f in (1, 2):
        for net in (0, 5):
            for n in (688, 7552):
                mid, ten = loss(cases, f"m{f}", net, n)
                print(f"  form {f} net {net} cases {n}: {mid:.0%} {ten:.0%}")

    print("\ncarried round trip, mean bp: with the level quotes/table and without")
    st = pd.read_csv(lead / "quote_stamps.csv", parse_dates=["stamp"])
    mine = pd.read_csv(OUT / "spread_by_stamp.csv")
    coins = pd.read_csv(f"{STORE}/nl_results/crypto_base/dev/coins.csv")
    coins = coins[coins.market == "um"].reset_index(drop=True)
    at = {}
    for i, c in enumerate(coins.coin):
        at.setdefault(c.split("/")[0], []).append(i)
    hs = np.load(f"{STORE}/nl_results/crypto_base/dev/um_60/hs.npy", mmap_mode="r")

    def table(sym, stamps, back):
        out = []
        for s, t in zip(sym, stamps, strict=False):
            i = int((t - pd.Timestamp("2020-01-01")) / pd.Timedelta("1h")) - back
            v = [hs[r, i] for r in at.get(s, []) if np.isfinite(hs[r, i])]
            out.append(v[0] * 1e4 if v else np.nan)
        return np.array(out)

    ref = mine["ref -60..-30"].to_numpy()
    meta_b = d[(d.paid <= LINE + 1e-12)].copy()
    meta_b["q24"] = dollars24(d)[meta_b.index]
    meta_b["q5"] = [
        np.nan_to_num(qu[row[s], (h - T0) // 300_000 - 1]) if s in row else 0
        for s, h in zip(meta_b.sym, meta_b.hour, strict=False)
    ]
    meta_b = meta_b[
        (meta_b.q24 >= 1e6) & (meta_b.q5 >= 1e5) & (meta_b.hour <= first_ms(2025) - 4 * H)
    ]
    f1 = (mine["-6..-5"].mean() + mine["1..2"].mean()) / ref.mean()
    f2 = (mine["1..2"].mean() + mine["10..15"].mean()) / ref.mean()
    for back, name in ((2, "bar ended 1 h before"), (1, "bar ending at stamp")):
        tab = table(st.plain, st.stamp, back)
        ok = np.isfinite(tab)
        level = ref[ok].sum() / tab[ok].sum()
        v = table(meta_b.sym, meta_b.stamp, back)
        for label, sel in (("2021-23", meta_b.year < 2024), ("2024", meta_b.year == 2024)):
            x = v[sel.to_numpy()]
            x = x[np.isfinite(x)]
            print(
                f"  {name:20s} <=-0.3% {label} n {len(x)} level {level:.2f} | form1 {10 + x.mean() * level * f1:.1f}"  # noqa: E501
                f" (no level {10 + x.mean() * f1:.1f}) form2 {10 + x.mean() * level * f2:.1f}"
                f" (no level {10 + x.mean() * f2:.1f})"
            )


# ---------------------------------------------------------------- C, D
WIN = {  # seconds relative to the stamp
    "ref -60..-30": (-3600, -1800),
    "-6..-5": (-360, -300),
    "-5..-4": (-300, -240),
    "-1..0": (-60, 0),
    "0..15s": (0, 15),
    "15..60s": (15, 60),
    "1..2": (60, 120),
    "5..6": (300, 360),
    "10..15": (600, 900),
    "15..16": (900, 960),
    "30..60": (1800, 3600),
}


def weighted(t, val, a, b):
    """Time-weighted mean of the step function val (set at times t) on [a, b)."""
    i = max(np.searchsorted(t, a, side="right") - 1, 0)
    j = np.searchsorted(t, b, side="left")
    if j <= i:
        return np.nan
    edges = np.clip(np.append(t[i:j], b), a, b)
    dt = np.diff(edges)
    return (dt * val[i:j]).sum() / dt.sum() if dt.sum() > 0 else np.nan


def sampled(t, val, a, b):
    """Other method: the last quote at each full second."""
    grid = np.arange(a, b, 1000) + 500
    i = np.searchsorted(t, grid, side="right") - 1
    return val[i[i >= 0]].mean() if (i >= 0).any() else np.nan


def quotes(sym, day):
    d = pd.read_parquet(f"{MIN}/quotes/{sym}-{day}.parquet")
    d = d.sort_values(["transaction_time", "update_id"])
    bid, ask = d.best_bid_price.to_numpy(), d.best_ask_price.to_numpy()
    mid = (bid + ask) / 2
    hs = (ask - bid) / 2 / mid * 1e4
    usd = (d.best_bid_qty.to_numpy() * bid + d.best_ask_qty.to_numpy() * ask) / 2
    return d.transaction_time.to_numpy(), hs, usd


def part_c():
    st = pd.read_csv(
        f"{STORE}/nl_results/center/crypto/r09/quote_stamps.csv", parse_dates=["stamp"]
    )
    assert (st.stamp.dt.year <= 2024).all()
    rows, usd_rows, alt = [], [], []
    for r in st.itertuples():
        ms = int(r.stamp.value // 1_000_000)
        # a stamp at 00:00 may have its quotes in two day files
        days = sorted(
            {(r.stamp + pd.Timedelta(minutes=m)).strftime("%Y-%m-%d") for m in (-65, 0, 60)}
        )
        parts = [
            quotes(r.plain, d)
            for d in days
            if os.path.exists(f"{MIN}/quotes/{r.plain}-{d}.parquet")
        ]
        t = np.concatenate([p[0] for p in parts])
        o = np.argsort(t, kind="stable")
        t, hs, usd = (np.concatenate([p[k] for p in parts])[o] for k in (0, 1, 2))
        keep = (t >= ms - 66 * M) & (t <= ms + 61 * M)
        t, hs, usd = t[keep], hs[keep], usd[keep]
        rows.append({w: weighted(t, hs, ms + a * 1000, ms + b * 1000) for w, (a, b) in WIN.items()})
        usd_rows.append(
            {w: weighted(t, usd, ms + a * 1000, ms + b * 1000) for w, (a, b) in WIN.items()}
        )
        alt.append({w: sampled(t, hs, ms + a * 1000, ms + b * 1000) for w, (a, b) in WIN.items()})
    hs, usd, alt = pd.DataFrame(rows), pd.DataFrame(usd_rows), pd.DataFrame(alt)
    pd.concat([st, hs], axis=1).to_csv(OUT / "spread_by_stamp.csv", index=False)
    ref = "ref -60..-30"
    print(
        "\n== C half spread bp over",
        len(st),
        "stamps: n, middle, mean, ratio of means, "
        "1s sample mean, max |diff| per stamp, middle USD at best",
    )
    for w in WIN:
        print(
            f"  {w:13s} n {hs[w].notna().sum():2d} mid {hs[w].median():6.2f} mean {hs[w].mean():6.2f}"  # noqa: E501
            f" ratio {hs[w].mean() / hs[ref].mean():5.2f} | 1s {alt[w].mean():6.2f}"
            f" {np.nanmax(np.abs(alt[w] - hs[w])):5.2f} | usd {usd[w].median():8.0f}"
        )
    print("\n== D round trip bp (10 fee + half spread in + out) on the stamps: middle, mean")
    for label, a, b in (
        ("form1 (-6..-5, 1..2)", "-6..-5", "1..2"),
        ("form2 (1..2, 10..15)", "1..2", "10..15"),
        ("form1 alt (-5..-4, 1..2)", "-5..-4", "1..2"),
        ("form2 alt (1..2, 15..16)", "1..2", "15..16"),
    ):
        x = 10 + hs[a] + hs[b]
        print(f"  {label:26s} n {x.notna().sum()} middle {x.median():6.2f} mean {x.mean():6.2f}")
    return st, hs


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "ab"):
        d = part_a(rebuild(funding()))
        d.to_pickle(OUT / "stamps.pkl")
        part_b(d)
    if what in ("all", "c"):
        part_c()
    if what == "compare":
        compare()
