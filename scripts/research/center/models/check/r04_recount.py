# ruff: noqa: E501
"""Checker's own recount of models-r04: days with at least 20 coins that have a living perpetual elsewhere and
none at Binance. Counts only, no price and no return is read.

Usage: python r04_recount.py <scratch folder> [stages: binance hl bybit spot count bitget]
Choices where the question is open (all varied in ``count``):
  size at day d = median of daily dollars over the last 30 living days up to and including d (any number of them);
  holes of up to 5 days count as living on every exchange; age = d - first day >= 30, first day = data start counts old;
  size and age run per coin and exchange, through a renaming (changed after the comparison; per contract is a variant);
  spot eligibility = rules 1-3 of crypto_base ``eligible`` (before_flags), the full ``eligible`` as a variant.
"""

from __future__ import annotations

import csv
import io
import json
import re
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

S = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
CACHE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/festive-montalcini-b576f5/data/desk_account/coins")
ROOT = Path(__file__).resolve().parents[5]
OUT = Path(sys.argv[1])
FLOORS = (5e6, 2e6, 1e6, 5e5)
NOT_COINS = {"PAXG", "NFTI", "USTC"}
ONE = pd.Timedelta(days=1)

# one coin, one name (other exchange's or later name -> the name used here)
RENAMES = {"RNDR": "RENDER", "MATIC": "POL", "FTM": "S", "GAL": "G", "KLAY": "KAIA", "BEAMX": "BEAM", "DODOX": "DODO",
           "RAYSOL": "RAY", "RONIN": "RON", "PUMPFUN": "PUMP", "NEIROCTO": "NEIRO", "EOS": "A", "MKR": "SKY",
           "TOMO": "VIC", "BTTC": "BTT", "TON": "GRAM", "DAR": "D", "BNX": "FORM", "AI16Z": "ELIZAOS",
           "LAUNCHCOIN": "BELIEVE", "SOLAYER": "LAYER", "JELLYJELLY": "JELLY", "LUNA2": "LUNA"}


def coin(symbol: str, exchange: str) -> str:
    s = symbol
    if exchange != "hl":
        while s.endswith("SETTLED"):
            s = s[:-7].rstrip("_")
        s = re.sub(r"(USDT|USDC|BUSD|PERP)$", "", s)
        s = re.sub(r"^(10000000|1000000|100000|10000|1000|1M)(?=[A-Z])", "", s)
        if s == "SHIB1000":
            s = "SHIB"
    elif re.match(r"^k[A-Z]", s):
        s = s[1:]
    return RENAMES.get(s, s)


def split(name: str, day: pd.Series) -> np.ndarray:
    """Tickers that two coins used: LUNA before 28 May 2022 is the old chain (LUNC); LIT from 2025-10 on is Lighter."""
    out = np.full(len(day), name, dtype=object)
    if name == "LUNA":
        out[(day < pd.Timestamp("2022-05-28")).to_numpy()] = "LUNC"
    if name == "LIT":
        out[(day >= pd.Timestamp("2025-10-01")).to_numpy()] = "LIGHTER"
    return out


def named(symbol: str, exchange: str, f: pd.DataFrame) -> pd.DataFrame:
    base = coin(symbol, exchange)
    if exchange != "hl" and symbol.startswith("LUNA2"):
        return f.assign(coin="LUNA")
    return f.assign(coin=split(base, f.day))


# ------------------------------------------------------------------------------------------------ reading
def binance_zip(path: Path) -> list[tuple]:
    out = []
    with zipfile.ZipFile(path) as z:
        for row in csv.reader(io.TextIOWrapper(z.open(z.namelist()[0]), "utf-8")):
            if not row or not row[0][:1].isdigit():
                continue
            t = int(row[0])
            t = t // 1000 if t > 10**14 else t
            out.append((t // 86_400_000, float(row[7])))
    return out


def binance() -> None:
    root = S / "ext/crypto_archive/raw/data/futures/um"
    jobs = [p for k in ("monthly", "daily") for p in root.glob(f"{k}/klines/*/1d/*.zip")]
    with ThreadPoolExecutor(8) as pool:
        got = list(pool.map(binance_zip, jobs, chunksize=50))
    rows = [(p.parts[-3], d, v) for p, r in zip(jobs, got, strict=True) for d, v in r]
    f = pd.DataFrame(rows, columns=["symbol", "d", "usd"]).drop_duplicates(["symbol", "d"])
    f["day"] = pd.to_datetime(f.d, unit="D")
    f[["symbol", "day", "usd"]].to_parquet(OUT / "binance.parquet")
    print("binance", f.symbol.nunique(), "symbols", f.day.min(), f.day.max(), len(f))


def hl() -> None:
    f = pd.concat([pd.read_parquet(p, columns=["coin", "hour", "day_ntl_vlm", "open_interest"])
                   for p in sorted((S / "ext/cr_hl_state/state").glob("*.parquet"))])
    f["day"] = (f.hour - pd.Timedelta(hours=1)).dt.floor("D")
    f = f.sort_values(["coin", "hour"]).groupby(["coin", "day"], as_index=False).tail(1)
    f = f.assign(usd=f.day_ntl_vlm.astype(float), alive=f.open_interest > 0)
    f[["coin", "day", "usd", "alive"]].rename(columns={"coin": "symbol"}).to_parquet(OUT / "hl.parquet")
    m = pd.concat([pd.read_parquet(p, columns=["coin", "hour", "usd_day", "day"])
                   for p in sorted((S / "ext/cr_hl_state/look").glob("hl_*.parquet"))])
    m = m.sort_values(["coin", "hour"]).groupby(["coin", "day"], as_index=False).tail(1)
    m.rename(columns={"coin": "symbol", "usd_day": "usd"})[["symbol", "day", "usd"]].to_parquet(OUT / "hlmon.parquet")
    print("hl", f.coin.nunique(), f.day.min(), f.day.max(), "mondays", m.day.nunique(), m.coin.nunique())


def bybit() -> None:
    out = []
    for p in sorted((S / "ext/bybit_perps").glob("*_day.parquet")):
        x = pd.read_parquet(p, columns=["turnover"])
        out.append(pd.DataFrame({"symbol": p.name[:-12], "day": x.index - ONE, "usd": x.turnover.to_numpy()}))
    f = pd.concat(out)
    f.to_parquet(OUT / "bybit.parquet")
    print("bybit", f.symbol.nunique(), f.day.min(), f.day.max())


def spot() -> None:
    """Coins eligible on Binance spot, day x coin (rule of crypto_base ``eligible``)."""
    sys.path[:0] = [str(ROOT), str(ROOT / "src"), str(ROOT / "scripts/nl")]
    from crypto_base import tables
    from crypto_base import world as wd

    w = tables.load("2024-12-31", fine=False, trim=True)
    u = wd.universe(w)["spot"]
    b = w.spot
    times = w.days_of(b).times
    days = times - ONE if times[0].hour == 0 else times.floor("D")
    names = [w.assets[a] for a in b.asset]
    for key, x in (("before", u.before_flags), ("full", u.eligible)):
        i, j = np.nonzero(x)
        pd.DataFrame({"day": days[i], "asset": [names[k] for k in j]}).drop_duplicates().to_parquet(OUT / f"spot_{key}.parquet")
    print("spot", times[0], times[-1], "eligible coin-days", int(u.before_flags.sum()), int(u.eligible.sum()))


# ------------------------------------------------------------------------------------------------ counting
def contracts(f: pd.DataFrame, exchange: str, hole: int, window: int, least: int, shift: int, bycoin: bool = False) -> pd.DataFrame:
    """One row per (contract, living day): size, age, coin."""
    out, start = [], f.day.min()
    if bycoin and exchange != "binance":          # size and age run on through a renaming: one series a coin
        f = f.assign(symbol=[split(coin(s, exchange), pd.Series([d]))[0] if not s.startswith("LUNA2") else "LUNA"
                             for s, d in zip(f.symbol, f.day, strict=True)])
        keys = {c: "usd" for c in ["usd"]} | ({"alive": "any"} if "alive" in f else {})
        f = f.groupby(["symbol", "day"], as_index=False).agg({k: "sum" if k == "usd" else v for k, v in keys.items()})
    for symbol, g in f.groupby("symbol", sort=False):
        g = g.set_index("day").sort_index()
        alive = g.alive if "alive" in g else g.usd > 0
        on = g.index[alive.to_numpy()]
        if not len(on):
            continue
        first = on[0]
        step = pd.Series(on).diff().dt.days.to_numpy()
        days = list(on)
        for k in np.flatnonzero((step > 1) & (step <= hole + 1)):
            days += list(pd.date_range(on[k - 1] + ONE, on[k] - ONE))
        days = pd.DatetimeIndex(sorted(days))
        usd = g.usd.reindex(days)
        usd = usd.where(days.isin(on))          # a hole has no dollars
        size = usd.rolling(window, min_periods=1).median()
        n = usd.rolling(window, min_periods=1).count()
        size = size.where((n >= least) | (first == start)).shift(shift)
        x = pd.DataFrame({"day": days, "size": size.to_numpy(), "age": (days - first).days, "old": first == start})
        out.append((x.assign(coin=symbol) if bycoin and exchange != "binance" else named(symbol, exchange, x)).assign(symbol=symbol))
    x = pd.concat(out, ignore_index=True)
    return x[~x.coin.isin(NOT_COINS)]


def summary(n: pd.Series) -> dict:
    hit = n[n >= 20]
    months = hit.groupby(hit.index.strftime("%Y-%m")).size()
    return {"days": len(n), "median": float(n.median()), "max": int(n.max()), "days20": len(hit),
            "share": round(len(hit) / len(n), 4), "months": {k: int(v) for k, v in months.items()}}


def count(hole=5, window=30, least=1, shift=0, age=30, spotkey="before", spot_age=False, bybit_on=True, bycoin=True) -> dict:
    bn = pd.read_parquet(OUT / "binance.parquet")
    b = contracts(bn, "binance", hole, window, 1, 0)
    live = b[["day", "coin"]].drop_duplicates().assign(bn=True)
    ex = {"A": contracts(pd.read_parquet(OUT / "hl.parquet"), "hl", hole, window, least, shift, bycoin),
          "B": contracts(pd.read_parquet(OUT / "bybit.parquet"), "bybit", hole, window, least, shift, bycoin)}
    for k, x in ex.items():
        x = x[x.day <= pd.Timestamp("2024-12-31")].merge(live, on=["day", "coin"], how="left")
        ex[k] = x[x.bn.isna()].drop(columns="bn")
    sp = pd.read_parquet(OUT / f"spot_{spotkey}.parquet")
    sp = sp.assign(coin=[coin(a.split("#")[0] + "USDT", "binance") if a.split("#")[0] not in ("LUNA2", "LUNA_CLASSIC") else a
                         for a in sp.asset])
    sp.loc[sp.asset == "LUNA_CLASSIC", "coin"] = "LUNC"
    sp.loc[sp.asset == "LUNA2", "coin"] = "LUNA"
    sp = sp[["day", "coin"]].drop_duplicates()
    spans = {"A": ("2023-05-20", "2024-12-31"), "B": ("2021-01-01", "2024-12-31"), "D": ("2021-01-01", "2024-12-31")}
    res, coins = {}, {}
    for floor in FLOORS:
        pick = {}
        for k, x in ex.items():
            ok = x[(x["size"] >= floor) & ((x.age >= age) | x.old)]
            pick[k] = ok[["day", "coin"]].drop_duplicates()
        anysize = pd.concat([x if not spot_age else x[(x.age >= age) | x.old] for k, x in ex.items() if bybit_on or k == "A"])
        added = sp.merge(anysize[["day", "coin"]].drop_duplicates(), on=["day", "coin"])
        pick["D"] = pd.concat([pick["A"], pick["B"], added]).drop_duplicates()
        for k, p in pick.items():
            idx = pd.date_range(*spans[k])
            n = p.groupby("day").size().reindex(idx, fill_value=0)
            res[f"{k}_{floor/1e6:g}"] = summary(n)
            coins[f"{k}_{floor/1e6:g}"] = p.coin.value_counts().to_dict()
    res["_spot_added_coins"] = added.coin.value_counts().to_dict()
    res["_spot_added_days"] = len(added)
    return res | {"_coins": coins}


def mondays(hole=5, age=30, least=4, prepend=False) -> dict:
    bn = pd.read_parquet(OUT / "binance.parquet")
    live = contracts(bn, "binance", hole, 30, 1, 0)[["day", "coin"]].drop_duplicates()
    live = set(zip(live.day, live.coin, strict=True))
    m = pd.read_parquet(OUT / "hlmon.parquet")
    old = pd.read_parquet(OUT / "hl.parquet")
    first = old[old.alive].groupby("symbol").day.min()
    days = pd.DatetimeIndex(sorted(m.day.unique()))
    if prepend:
        back = old[(old.day >= "2024-12-01") & (old.day.dt.day_of_week == 0)]
        m = pd.concat([back.assign(usd=back.usd.where(back.alive, 0.0))[["symbol", "day", "usd"]], m])
    w = m.pivot(index="day", columns="symbol", values="usd").sort_index()
    alive = w > 0
    size = w.where(alive).rolling(5, min_periods=least).median()
    seen = alive.idxmax()
    res, coins = {}, {}
    for floor in FLOORS:
        n, who = {}, {}
        for d in days:
            got = set()
            for s in w.columns:
                if not alive.at[d, s] or not size.at[d, s] >= floor:
                    continue
                f = first.get(s, seen[s])
                if (d - f).days < age and not (f == pd.Timestamp("2023-05-20") or f == days[0]):
                    continue
                c = split(coin(s, "hl"), pd.Series([d]))[0]
                if c not in NOT_COINS and (d, c) not in live:
                    got.add(c)
            n[d] = len(got)
            for c in got:
                who[c] = who.get(c, 0) + 1
        res[f"{floor/1e6:g}"] = summary(pd.Series(n))
        coins[f"{floor/1e6:g}"] = who
    return res | {"_coins": coins}


def never(exchange: str) -> list[str]:
    bn = pd.read_parquet(OUT / "binance.parquet", columns=["symbol"]).symbol.unique()
    have = {coin(s, "binance") for s in bn} | {"LUNC", "LUNA", "LIGHTER"}
    x = pd.read_parquet(OUT / f"{exchange}.parquet", columns=["symbol"]).symbol.unique()
    return sorted({coin(s, "hl" if exchange.startswith("hl") else exchange) for s in x} - have - NOT_COINS)


def bitget() -> None:
    bn = pd.read_parquet(OUT / "binance.parquet")
    b = contracts(bn, "binance", 5, 30, 1, 0)
    last = b.groupby("coin").day.max()
    end = bn.day.max()
    rows = []
    for p in sorted(CACHE.glob("*.parquet")):
        x = pd.read_parquet(p, columns=["usd"])
        g = x.usd.groupby((x.index - pd.Timedelta(hours=6)).floor("D"))
        d = g.sum()[g.count() == 4]
        tail = d.iloc[-30:]
        c = coin(p.stem, "bybit")
        if p.stem == "LITUSDT":
            c = "LIGHTER"
            b_lit = bn[(bn.symbol == "LITUSDT") & (bn.day >= "2025-10-01") & (bn.usd > 0)].day.max()
            seen = b_lit
        else:
            seen = last.get(c, pd.NaT)
        rows.append({"symbol": p.stem, "coin": c, "size": float(tail.median()) if len(tail) else np.nan, "full_days": len(d),
                     "first": d.index.min(), "last": d.index.max(), "tail_from": tail.index.min(),
                     "binance_last": seen, "binance_living": bool(pd.notna(seen) and seen >= end - pd.Timedelta(days=5))})
    r = pd.DataFrame(rows)
    r.to_csv(OUT / "bitget.csv", index=False)
    print("files", len(r), "end of cache", r["last"].max(), "binance end", end, "short (<30 days)", int((r.full_days < 30).sum()))
    r = r[~r.coin.isin(NOT_COINS)]
    for floor in FLOORS:
        k = r[r["size"] >= floor]
        no = k[~k.binance_living]
        print(f"floor {floor/1e6:g}: coins {len(k)} (of them 30 full days {int((k.full_days >= 30).sum())}), without Binance {len(no)}:",
              " ".join(f"{a}({'ended' if pd.notna(c) else 'never'}{'' if n >= 30 else ',' + str(n) + 'd'})"
                       for a, c, n in zip(no.coin, no.binance_last, no.full_days, strict=True)))


def report() -> None:
    main = count()
    mon = mondays()
    for k, v in main.items():
        if not k.startswith("_"):
            print(k, v)
    print("spot rule adds coin-days", main["_spot_added_days"], main["_spot_added_coins"])
    for k, v in mon.items():
        if k != "_coins":
            print("mondays", k, v)
    print("coins behind D", {k: list(v.items())[:60] for k, v in main["_coins"].items() if k.startswith("D")})
    print("coins behind A", {k: v for k, v in main["_coins"].items() if k.startswith("A")})
    print("mondays coins", mon["_coins"])
    for e in ("hl", "bybit", "hlmon"):
        print("never on the Binance archive:", e, never(e))
    (OUT / "main.json").write_text(json.dumps({"main": main, "mondays": mon}, default=str))
    variants = {"age_and_size_per_contract": dict(bycoin=False), "hole0": dict(hole=0), "size_to_d-1": dict(shift=1), "least15": dict(least=15), "least30": dict(least=30),
                "age0": dict(age=0), "spot_full_eligible": dict(spotkey="full"), "spot_add_needs_age": dict(spot_age=True)}
    for name, kw in variants.items():
        v = count(**kw)
        print("variant", name, {k: (x["median"], x["max"], x["days20"]) for k, x in v.items() if not k.startswith("_")})
    for name, kw in {"prepend_2024": dict(prepend=True), "least1": dict(least=1), "age0": dict(age=0)}.items():
        v = mondays(**kw)
        print("variant mondays", name, {k: (x["median"], x["max"], x["days20"]) for k, x in v.items() if k != "_coins"})


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for stage in sys.argv[2:] or ["binance", "hl", "bybit", "spot", "bitget", "report"]:
        {"binance": binance, "hl": hl, "bybit": bybit, "spot": spot, "bitget": bitget, "report": report}[stage]()
        sys.stdout.flush()
