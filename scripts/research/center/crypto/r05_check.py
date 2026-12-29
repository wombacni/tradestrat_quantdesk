# ruff: noqa: E501
"""crypto-r05, checker: the rank correlations of point 3, recomputed from the round file alone.

Stages (each caches into --work): hl (measure from the holdings), bn (Binance from the raw files), stats (correlations).
No price and no return is read: klines only open_time and quote_volume, metrics only open interest and the ratios."""
from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
import zipfile
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml
from scipy.stats import rankdata

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "scripts/research/center/models"))
from r04_names import canon  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
HOLD = STORE / "ext/ca_hl_accounts/holdings"
UM = STORE / "ext/crypto_archive/raw/data/futures/um"
RANKABLE = STORE / "nl_results/center/ml_coin_week_rank_v2/read/forecasts.npz"

CFG = yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())
NOT_COIN = set(CFG["identity"]["not_a_coin"]) | {"PAXG", "XAUT", "USTC", "USDC", "NFTI"}   # gold, stable
SEEDS = (20261229, 7)


# ---------------------------------------------------------------- Hyperliquid
def half_of(account: np.ndarray, seed: int) -> np.ndarray:
    """splitmix64 of the account number, top bit: the same half for an account on every day."""
    with np.errstate(over="ignore"):
        x = account.astype(np.uint64) + np.uint64(seed) + np.uint64(0x9E3779B97F4A7C15)
        x = (x ^ (x >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        x = (x ^ (x >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
        x = x ^ (x >> np.uint64(31))
    return (x >> np.uint64(63)).astype(np.int8)


def measure(t: pd.DataFrame, median: pd.Series | None = None) -> pd.DataFrame:
    """One picture: rows coin, account, size. Returns per coin crowd, effective votes, heads."""
    n = t.groupby("account").size()
    absz = t["size"].abs()
    med = absz.groupby(t["coin"]).median() if median is None else median
    w = np.minimum(1.0, absz.to_numpy() / med.reindex(t["coin"]).to_numpy()) / n.reindex(t["account"]).to_numpy()
    long = (t["size"] > 0).to_numpy()
    g = pd.DataFrame({"coin": t["coin"].to_numpy(), "wl": w * long, "ws": w * ~long, "w2": w * w,
                      "nl": long.astype(int), "ns": (~long).astype(int)}).groupby("coin").sum()
    tot = g.wl + g.ws
    with np.errstate(divide="ignore", invalid="ignore"):
        heads = np.log(g.nl / g.ns)
    return pd.DataFrame({"crowd": (g.wl - g.ws) / tot, "eff": tot * tot / g.w2,
                         "heads": heads.replace([np.inf, -np.inf], np.nan), "nl": g.nl, "ns": g.ns})


def read_day(path: Path) -> tuple[pd.DataFrame, pd.Series]:
    t = pq.read_table(path, columns=["coin", "account", "size", "funding_rate", "own_vault"]).to_pandas()
    t["coin"] = t["coin"].astype(str)
    t = t[~t.coin.str.contains(":", regex=False)]
    fund = t.groupby("coin")["funding_rate"].first()
    assert (t.groupby("coin")["funding_rate"].nunique() <= 1).all()
    return t[~t.own_vault], fund


def stage_hl(work: Path) -> None:
    out = []
    for path in sorted(HOLD.glob("*.parquet")):
        day = pd.Timestamp(path.stem)
        raw, fund = read_day(path)
        t = raw[~raw.coin.isin(NOT_COIN)]
        m = measure(t)
        m["funding_hl"] = fund.reindex(m.index)
        # reading: gold and stable tokens stay in an account's number of coins
        m["crowd_allmk"] = measure(raw).crowd.reindex(m.index)
        med = t["size"].abs().groupby(t.coin).median()
        for k, seed in enumerate(SEEDS):
            h = half_of(t.account.to_numpy(), seed)
            for j in (0, 1):
                part = t[h == j]
                own = measure(part)
                m[f"c{k}_{j}"] = own.crowd.reindex(m.index)
                m[f"h{k}_{j}"] = own.heads.reindex(m.index)
                m[f"f{k}_{j}"] = measure(part, med).crowd.reindex(m.index)     # reading: medians of all holders
        m["day"] = day
        out.append(m.reset_index())
    pd.concat(out, ignore_index=True).to_parquet(work / "hl.parquet", index=False)
    print("hl done", len(out), "pictures")


# ---------------------------------------------------------------- Binance, raw files
def zcsv(path: Path, **kw) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        data = z.read(z.namelist()[0])
    return pd.read_csv(io.BytesIO(data), **kw)


def symbol_map(coins: list[str]) -> dict[str, list[str]]:
    syms = sorted({p.name for p in (UM / "daily/metrics").iterdir()} | {p.name for p in (UM / "monthly/klines").iterdir()})
    by = defaultdict(set)
    for s in syms:
        for day in ("2025-10-01", "2026-06-01"):
            by[canon("binance", s, day)].add(s)
    return {c: sorted(by.get(canon("hyperliquid", c, "2026-01-01"), [])) for c in coins}


def bars(sym: str) -> pd.DataFrame:
    files = sorted((UM / "monthly/klines" / sym / "1d").glob("*.zip")) + sorted((UM / "daily/klines" / sym / "1d").glob("*.zip"))
    files = [f for f in files if re.search(r"-1d-(\d{4}-\d{2})", f.name).group(1) >= "2025-01"]
    out = []
    for f in files:
        d = zcsv(f, header=None, usecols=[0, 7], dtype=str)
        out.append(d[d[0] != "open_time"])
    if not out:
        return pd.DataFrame(columns=["day", "qv"])
    d = pd.concat(out)
    ms = d[0].astype("int64")
    ms = ms.where(ms < 10**14, ms // 1000)
    return pd.DataFrame({"day": pd.to_datetime(ms, unit="ms").dt.normalize(), "qv": d[7].astype(float)}).drop_duplicates("day").sort_values("day")


MET = ["create_time", "sum_open_interest", "sum_open_interest_value", "count_toptrader_long_short_ratio",
       "sum_toptrader_long_short_ratio", "count_long_short_ratio"]


def snapshot(sym: str, day: pd.Timestamp) -> dict | None:
    """Last value stamped in [day-1h, day-5min], per column, from the file of the day before."""
    f = UM / "daily/metrics" / sym / f"{sym}-metrics-{(day - pd.Timedelta('1D')).date()}.zip"
    if not f.exists():
        return None
    d = zcsv(f, usecols=MET)
    ts = pd.to_datetime(d.create_time)
    d = d.assign(ts=ts)[(ts >= day - pd.Timedelta("1h")) & (ts <= day - pd.Timedelta("5min"))].sort_values("ts")
    if d.empty:
        return None
    out = {c: (d[c].dropna().iloc[-1] if d[c].notna().any() else np.nan) for c in MET[1:]}
    out["age_min"] = (day - d.ts.iloc[-1]).total_seconds() / 60
    return out


def funding(sym: str) -> pd.DataFrame:
    files = [f for f in sorted((UM / "monthly/fundingRate" / sym).glob("*.zip")) if f.stem[-7:] >= "2025-09"]
    if not files:
        return pd.DataFrame({"ts": pd.Series(dtype="datetime64[ns]"), "rate": pd.Series(dtype=float)})
    d = pd.concat([zcsv(f) for f in files])
    ts = pd.to_datetime(d.calc_time.astype("int64"), unit="ms").dt.round("min")
    return pd.DataFrame({"ts": ts, "rate": d.last_funding_rate.astype(float)}).drop_duplicates("ts")


def stage_bn(work: Path) -> None:
    hl = pd.read_parquet(work / "hl.parquet", columns=["coin", "day"])
    coins = sorted(hl.coin.unique())
    smap = symbol_map(coins)
    days = pd.date_range(hl.day.min() - pd.Timedelta("10D"), hl.day.max(), freq="D")
    first_pic = hl.day.min()
    (work / "symbols.json").write_text(json.dumps(smap, indent=1))
    out = []
    for c, syms in smap.items():
        if not syms:
            continue
        key = canon("hyperliquid", c, "2026-01-01")
        per = {}
        for s in syms:
            b = bars(s)
            keep = [canon("binance", s, d) == key for d in b.day]
            per[s] = b[np.array(keep, dtype=bool)].set_index("day").qv
        q = pd.DataFrame(per)
        if q.empty:
            continue
        q = q.reindex(pd.date_range(q.index.min(), days[-1], freq="D"))
        one = q.max(axis=1)                               # two contracts of one name on a day: the busier one
        sym_of = q.fillna(-1.0).idxmax(axis=1).where(one.notna())
        f = pd.DataFrame(index=one.index)
        f["med30"] = one.shift(1).rolling(30, min_periods=1).median()
        f["nbars"] = one.notna().cumsum().shift(1)
        f["traded"] = one.shift(1) > 0
        f["sym"] = sym_of.shift(1)
        f = f.reindex(days)
        fund = {}
        rows = []
        for d, r in f.iterrows():
            row = {"coin": c, "day": d, "med30": r.med30, "nbars": r.nbars, "traded": bool(r.traded) if pd.notna(r.traded) else False,
                   "sym": r["sym"] if isinstance(r["sym"], str) else None}
            s = row["sym"]
            if s:
                snap = snapshot(s, d)
                if snap:
                    row.update(snap)
                if s not in fund:
                    x = funding(s)
                    # reading A (used): a settlement at 00:00 belongs to the day that ends then
                    a = x.groupby((x.ts - pd.Timedelta("1min")).dt.normalize() + pd.Timedelta("1D")).rate.agg(["sum", "mean"])
                    b = x.groupby(x.ts.dt.normalize() + pd.Timedelta("1D")).rate.sum()
                    a["sum_b"] = b.reindex(a.index)
                    fund[s] = a.reindex(days)
            rows.append(row)
        g = pd.DataFrame(rows).set_index("day")
        for s, a in fund.items():
            hit = g.sym == s
            seven = a.rolling(7, min_periods=7).mean()
            for name, ser in (("fund1", a["sum"]), ("fund7", seven["sum"]), ("fund1_per", a["mean"]), ("fund7_per", seven["mean"]),
                              ("fund1_b", a["sum_b"]), ("fund7_b", seven["sum_b"])):
                g.loc[hit, name] = ser[hit]
        out.append(g.reset_index())
        print(c, syms, len(g), flush=True)
    bn = pd.concat(out, ignore_index=True)
    dec = bn.day > pd.Timestamp("2026-11-30")              # December funding is missing, not zero
    bn.loc[dec, [x for x in bn.columns if x.startswith("fund")]] = np.nan
    bn.to_parquet(work / "bn.parquet", index=False)
    assert first_pic is not None
    print("bn done")


# ---------------------------------------------------------------- correlations
def wide(df: pd.DataFrame, col: str, days, coins) -> pd.DataFrame:
    return df.pivot(index="day", columns="coin", values=col).reindex(index=days, columns=coins).astype(float)


def mean3(x: pd.DataFrame) -> pd.DataFrame:
    return (x + x.shift(1) + x.shift(2)) / 3


def spear(x: np.ndarray, y: np.ndarray, mask: np.ndarray, least: int = 5) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for t in range(len(x)):
        k = mask[t] & np.isfinite(x[t]) & np.isfinite(y[t])
        if k.sum() < least:
            continue
        a, b = rankdata(x[t, k]), rankdata(y[t, k])
        if a.std() > 0 and b.std() > 0:
            out[t] = np.corrcoef(a, b)[0, 1]
    return out


def summary(r: np.ndarray, days: pd.DatetimeIndex) -> dict:
    s = pd.Series(r, index=days).dropna()
    if s.empty:
        return {"days": 0}
    q = s.index.to_period("Q").astype(str)
    return {"days": len(s), "mid_abs": float(s.abs().median()), "mid": float(s.median()), "mean": float(s.mean()),
            "p10": float(s.quantile(0.1)), "p90": float(s.quantile(0.9)),
            "by_q": {k: round(float(v), 3) for k, v in s.groupby(q).median().items()}}


def stage_stats(work: Path) -> None:
    hl = pd.read_parquet(work / "hl.parquet")
    bn = pd.read_parquet(work / "bn.parquet")
    days = pd.date_range(hl.day.min(), hl.day.max(), freq="D")
    coins = sorted(hl.coin.unique())
    H = {c: wide(hl, c, days, coins) for c in hl.columns if c not in ("coin", "day")}
    bdays = pd.date_range(bn.day.min(), days[-1], freq="D")
    num = [c for c in bn.columns if c not in ("coin", "day", "sym", "traded")]
    Bf = {c: wide(bn, c, bdays, coins) for c in num}
    traded = bn.pivot(index="day", columns="coin", values="traded").reindex(index=days, columns=coins).astype("boolean").fillna(False).astype(bool)

    def on(x):
        return x.reindex(days)

    def lg(x):
        return np.log(x.where(x > 0))

    a = lg(Bf["count_long_short_ratio"])
    top = lg(Bf["count_toptrader_long_short_ratio"])
    money = lg(Bf["sum_toptrader_long_short_ratio"])
    oi = lg(Bf["sum_open_interest"])
    oiv = lg(Bf["sum_open_interest_value"])
    V = {"a": on(mean3(a)), "b": on(mean3(top - a)), "c": on(Bf["fund7"]), "d": on(Bf["fund1"]), "e": H["funding_hl"],
         "f": on(oi - oi.shift(7)), "g": on(oiv), "h": on(oiv - lg(Bf["med30"])), "i": on(mean3(money))}
    ALT = {"a_lastday": on(a), "b_lastday": on(top - a), "i_lastday": on(money), "c_per_settlement": on(Bf["fund7_per"]),
           "d_per_settlement": on(Bf["fund1_per"]), "c_window_from_0000": on(Bf["fund7_b"]), "d_window_from_0000": on(Bf["fund1_b"])}

    main = mean3(H["crowd"])
    second = mean3(H["heads"])
    main_allmk = mean3(H["crowd_allmk"])
    med30, nbars, eff = on(Bf["med30"]), on(Bf["nbars"]), H["eff"]

    def liquid(line):
        return (med30 >= line) & (nbars >= 60) & traded

    have = main.notna()
    sets = {f"{int(line / 1e6)}m_{votes}": (liquid(line) & (eff >= votes) & have).to_numpy()
            for line in (10e6, 5e6) for votes in (50, 100, 200)}
    base = sets["10m_100"]
    sets["votes_all3"] = (liquid(10e6) & (eff >= 100) & (eff.shift(1) >= 100) & (eff.shift(2) >= 100) & have).to_numpy()

    z = np.load(RANKABLE, allow_pickle=True)
    zt, names, zm, zi = pd.DatetimeIndex(z["times"]), z["names"], z["m"], z["i"]
    rank_keys = defaultdict(set)
    at = {k: t for k, t in enumerate(zt) if t.hour == 0 and t >= days[0]}
    for mm, ii in zip(zm, zi, strict=True):
        if mm in at:
            sym = str(names[ii]).split("/")[0]
            rank_keys[at[mm]].add(canon("binance", sym, at[mm]))
    ck = [canon("hyperliquid", c, "2026-01-01") for c in coins]
    rankable = np.array([[k in rank_keys.get(d, ()) for k in ck] for d in days])
    sets["rankable_100"] = rankable & (eff >= 100).to_numpy() & have.to_numpy()

    # five largest of the set, by median dollars traded (reading: by open interest in dollars)
    def without5(size):
        s = size.where(pd.DataFrame(base, index=days, columns=coins))
        return base & ~(s.rank(axis=1, ascending=False, method="first") <= 5).to_numpy()

    no5, no5_oi = without5(med30), without5(V["g"])

    end = (main.notna() & pd.DataFrame(liquid(10e6), index=days, columns=coins)).any(axis=1)
    use = days[(days >= days[2]) & (days <= pd.Timestamp("2026-12-25"))]
    live = np.array([d in use for d in days])
    for k in sets:
        sets[k] = sets[k] & live[:, None]
    base, no5, no5_oi = sets["10m_100"], no5 & live[:, None], no5_oi & live[:, None]

    R = {"first_day": str(use[0].date()), "last_day": str(use[-1].date()), "last_day_with_binance": str(end[end].index[-1].date())}
    daily = {}

    def corr(tag, x, y, mask):
        r = spear(x.to_numpy(), y.to_numpy(), mask)
        daily[tag] = r
        R[tag] = summary(r, days)

    for k, v in V.items():
        corr(f"main_{k}", main, v, base)
        corr(f"no5_{k}", main, v, no5)
        corr(f"no5oi_{k}", main, v, no5_oi)
    for k, v in ALT.items():
        corr(f"alt_{k}", main, v, base)
    for k in "abcd":
        corr(f"second_{k}", second, V[k], base)
        corr(f"second_no5_{k}", second, V[k], no5)
    corr("main_second", main, second, base)
    for k in "abcde":
        for s in ("5m_100", "10m_50", "10m_200", "rankable_100", "votes_all3"):
            corr(f"{s}_{k}", main, V[k], sets[s])
        corr(f"allmk_{k}", main_allmk, V[k], base)

    for k in range(len(SEEDS)):
        corr(f"split{k}_main", mean3(H[f"c{k}_0"]), mean3(H[f"c{k}_1"]), base)
        corr(f"split{k}_second", mean3(H[f"h{k}_0"]), mean3(H[f"h{k}_1"]), base)
        corr(f"split{k}_fullmedian", mean3(H[f"f{k}_0"]), mean3(H[f"f{k}_1"]), base)

    # cleaned figure: middle |rho| / root of the reliability
    rel_half = R["split0_main"]["mid"]
    rel_sb = 2 * rel_half / (1 + rel_half)
    r_h = daily["split0_main"]
    rel_day = np.where(2 * r_h / (1 + r_h) > 0, 2 * r_h / (1 + r_h), np.nan)
    R["reliability"] = {"half_vs_half_middle": rel_half, "spearman_brown": rel_sb}
    R["cleaned"] = {k: {"by_spearman_brown": R[f"main_{k}"]["mid_abs"] / np.sqrt(rel_sb),
                        "by_raw_half": R[f"main_{k}"]["mid_abs"] / np.sqrt(rel_half),
                        "day_by_day": float(np.nanmedian(np.abs(daily[f"main_{k}"]) / np.sqrt(rel_day)))} for k in V}

    cnt = {}
    for s, m in sets.items():
        n = pd.Series(m.sum(axis=1), index=days)[live]
        if s == "rankable_100":
            n = n[n.index <= pd.Timestamp("2026-11-30")]
        by_m = n.groupby(n.index.to_period("M").astype(str))
        cnt[s] = {"days": len(n), "min": int(n.min()), "min_day": str(n.idxmin().date()), "middle": float(n.median()), "max": int(n.max()),
                  "days_under_20": int((n < 20).sum()), "first_under_20": str(n[n < 20].index[0].date()) if (n < 20).any() else None,
                  "last_under_20": str(n[n < 20].index[-1].date()) if (n < 20).any() else None,
                  "month": {k: [int(v.min()), float(v.median())] for k, v in by_m}}
    R["counts"] = cnt
    ms = pd.DataFrame(base, index=days, columns=coins)
    R["coins_ever_in_set"] = int(ms.any().sum())
    for k, v in V.items():
        R[f"cover_{k}"] = float(np.isfinite(v.to_numpy())[base].mean())
    age = on(Bf["age_min"]).to_numpy()[base]
    R["share_snapshot_exactly_5min"] = float(np.mean(age[np.isfinite(age)] == 5))
    R["snapshot_age_max_min"] = float(np.nanmax(age))
    (work / "figures.json").write_text(json.dumps(R, indent=1))
    d = pd.DataFrame(daily, index=days)
    d["coins"] = base.sum(axis=1)
    d.to_csv(work / "daily.csv")
    np.save(work / "set.npy", base)
    print(json.dumps(R, indent=1))


# ---------------------------------------------------------------- hand check: plain loops, no names of accounts
def stage_hand(work: Path, coin: str, day: str) -> None:
    D = pd.Timestamp(day)
    three = []
    for d in (D - pd.Timedelta("2D"), D - pd.Timedelta("1D"), D):
        t = pq.read_table(HOLD / f"{d.date()}.parquet", columns=["coin", "account", "size", "own_vault"]).to_pylist()
        held = defaultdict(int)
        here = []
        for r in t:
            if ":" in r["coin"] or r["own_vault"] or r["coin"] in NOT_COIN:
                continue
            held[r["account"]] += 1
            if r["coin"] == coin:
                here.append((r["account"], r["size"]))
        a = sorted(abs(s) for _, s in here)
        n = len(a)
        med = a[n // 2] if n % 2 else (a[n // 2 - 1] + a[n // 2]) / 2
        g = {k: [0, 0.0] for k in ("long full", "long part", "short full", "short part")}
        sq = 0.0
        for acc, s in here:
            w = min(1.0, abs(s) / med) / held[acc]
            k = ("long " if s > 0 else "short ") + ("full" if abs(s) >= med else "part")
            g[k][0] += 1
            g[k][1] += w
            sq += w * w
        wl = g["long full"][1] + g["long part"][1]
        ws = g["short full"][1] + g["short part"][1]
        rec = {"day": str(d.date()), "holders": n, "middle_holding": med, "groups": {k: [v[0], round(v[1], 4)] for k, v in g.items()},
               "weights_long": wl, "weights_short": ws, "crowd": (wl - ws) / (wl + ws), "effective": (wl + ws) ** 2 / sq,
               "heads_long": g["long full"][0] + g["long part"][0], "heads_short": g["short full"][0] + g["short part"][0]}
        three.append(rec)
        print(json.dumps(rec))
    hl = pd.read_parquet(work / "hl.parquet")
    mine = hl[(hl.coin == coin) & hl.day.isin([pd.Timestamp(r["day"]) for r in three])].sort_values("day")
    print("by loop   ", [r["crowd"] for r in three], np.mean([r["crowd"] for r in three]))
    print("vectorised", mine.crowd.tolist(), mine.crowd.mean())
    bn = pd.read_parquet(work / "bn.parquet")
    row = bn[(bn.coin == coin) & (bn.day == D)]
    print(row.T.to_string())
    # raw lines of the source for the ratio of (a)
    sym = row["sym"].iloc[0]
    for k in (2, 1, 0):
        dd = D - pd.Timedelta(days=k)
        f = UM / "daily/metrics" / sym / f"{sym}-metrics-{(dd - pd.Timedelta('1D')).date()}.zip"
        with zipfile.ZipFile(f) as z:
            lines = z.read(z.namelist()[0]).decode().splitlines()
        hit = [x for x in lines if x.startswith(f"{(dd - pd.Timedelta('1D')).date()} 23:55")]
        print(dd.date(), lines[0], "|", hit)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", default="/private/tmp/claude-501/s/348917095205/scratchpad/crypto-r05/check")
    ap.add_argument("--stage", default="all", choices=["all", "hl", "bn", "stats", "hand"])
    ap.add_argument("--coin")
    ap.add_argument("--day")
    args = ap.parse_args()
    w = Path(args.work)
    w.mkdir(parents=True, exist_ok=True)
    if args.stage in ("all", "hl"):
        stage_hl(w)
    if args.stage in ("all", "bn"):
        stage_bn(w)
    if args.stage in ("all", "stats"):
        stage_stats(w)
    if args.stage == "hand":
        stage_hand(w, args.coin, args.day)
