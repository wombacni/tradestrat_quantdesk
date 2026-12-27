"""Development tables, cut once from the raw files of the Binance archive, and their loader.

The archive names every file by month or day. ``read_bytes`` and ``read_reduced`` are the only
functions here that open one, and they refuse a file dated 2025 or later before opening it. So the
tables under ``nl_results/crypto_base/dev`` hold nothing of the locked period, and ``load`` reads
those tables only. The files that ``crypto_archive.py prepare`` writes are NOT used: each holds the
whole life of a coin in one file, locked years included.

    build("bars")      hourly bars and funding of both markets             (tier A, klines, funding)
    build("fine")      5-minute bars, half-spreads, standstills            (tier B)
    build("metrics")   open interest and long/short ratios                 (tier A, metrics)
    build("drawn")     trades by size, depth                               (tier C)

Tables are stored coin x bar (float32, .npy) and turned on loading. Every step can be stopped and
started again.
"""

from __future__ import annotations

import csv
import hashlib
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import store as quant_store

from . import costs
from .settings import CONFIG, DAY, DEV_END, LOCKED_FROM, ROOT, LockedDates, refuse_locked
from .world import Bars, World, day_of, forward_fill, universe

sys.path.insert(0, str(ROOT / "scripts" / "data"))
import crypto_archive as ca  # noqa: E402
import crypto_swaps as swaps  # noqa: E402

START = {"spot": pd.Timestamp("2017-08-01"), "um": pd.Timestamp("2020-01-01")}
FIELDS = ("open", "high", "low", "close", "quote", "buy", "trades")
SIGNED = ("net", "vol", "net10", "vol10", "net100", "vol100")
DELAY = pd.Timedelta(minutes=CONFIG["table_delay_minutes"])
NOT_COINS = frozenset(CONFIG["identity"]["not_a_coin"])
REQUIRE_ALL = True                        # run_map.py --allow-missing turns it off


# --------------------------------------------------------------------------- the date lock
def file_day(name: str) -> pd.Timestamp:
    """First day of the month or day in a file's name."""
    text = ca.file_date(str(name).replace(".parquet", ".zip"))
    if not text:
        raise LockedDates(f"{name} carries no date in its name: not opened")
    return pd.Timestamp(text + "-01" if len(text) == 7 else text)


def check_name(path) -> Path:
    if file_day(Path(path).name) >= LOCKED_FROM:
        raise LockedDates(f"{Path(path).name} belongs to the locked period: not opened")
    return Path(path)


def read_bytes(path) -> bytes:
    return check_name(path).read_bytes()


def read_reduced(path) -> pd.DataFrame:
    return pd.read_parquet(check_name(path))


# --------------------------------------------------------------------------- archive files
def archive() -> Path:
    return quant_store.root() / CONFIG["archive"]


def folder() -> Path:
    return quant_store.root() / CONFIG["tables"]


def planned(tier: str, kind: str, interval: str = "") -> dict[tuple[str, str], list[dict]]:
    """(market, symbol) -> the development files of one kind, oldest first."""
    out: dict = {}
    for f in ca.read_files(archive(), tier, [kind]):
        if f["interval"] == interval and f["date"][:4] < str(LOCKED_FROM.year):
            out.setdefault((f["market"], f["symbol"]), []).append(f)
    return {k: sorted(v, key=lambda r: r["date"]) for k, v in sorted(out.items())}


def raw(item: dict) -> Path:
    return archive() / "raw" / item["key"]


def missing(files: dict) -> list[str]:
    """Planned development files that are not on the disk."""
    return [f["key"] for v in files.values() for f in v
            if not raw(f).exists() and not ca.reduced_path(archive(), f["key"]).exists()]


def complete(files: dict, what: str) -> dict:
    """``files``; refuses while the download has not brought all of them. A file that failed for
    good must be looked at by the lead first: a hole would silently end a coin."""
    absent = missing(files) if REQUIRE_ALL else []
    if absent or not files:
        raise SystemExit(f"{what}: {len(absent)} planned files are not on the disk, first "
                         f"{absent[:3]}; wait for the download, or pass --allow-missing")
    return files


def joined(asset: str, cfg: dict) -> bool:
    """A rename is bridged only if every link of the asset was checked against an announcement."""
    links = [r for r in cfg.get("renames", []) if r["asset"] == asset]
    return len({r["symbol"] for r in links}) > 1 and all(r.get("verified") for r in links)


def coin_name(symbol: str, asset: str, segment: int, cfg: dict) -> str:
    base = asset.split("#")[0]
    return base if joined(base, cfg) and not segment else f"{symbol}/{base}/{segment}"


def at_swap(name: str, g: pd.DataFrame, cases: list[dict]) -> list[tuple[str, pd.DataFrame]]:
    """A listed token swap (``config/token_swaps.yaml``) changed the unit of the price after a halt
    too short to start a new coin: the coin ends there and a new one (segment + 1) starts, as after
    a longer hole. Refuses bars that cover the halt and do not show it as listed."""
    for c in (c for c in cases if c["coin"] == name):
        last, back = pd.Timestamp(c["last"]), pd.Timestamp(c["back"])
        on = g[g["trades"] > 0]
        old, new = on[on["bar_end"] < back], on[on["bar_end"] >= back]
        if old.empty or new.empty:                 # the files end before it, or start after it
            return [(name, g)]
        ratio = float(new["open"].iloc[0]) / float(old["close"].iloc[-1])
        if (old["bar_end"].iloc[-1], new["bar_end"].iloc[0]) != (last, back) or abs(
                ratio / c["factor"] - 1) > 0.01:
            raise SystemExit(f"{name}: the files do not show the swap of {back} as it is listed in "
                             f"{swaps.CONFIG.name}")
        return [(name, g[g["bar_end"] < back]), (swaps.next_name(name), g[g["bar_end"] >= back])]
    return [(name, g)]


def split_coins(f: pd.DataFrame, cfg: dict, cases: list[dict] = ()
                ) -> list[tuple[str, str, pd.DataFrame]]:
    """(coin, asset, bars) for each identity in a prepared series: no return ever crosses two, nor a
    token swap of ``cases``."""
    out = []
    for (asset, segment), g in f.groupby(["asset", "segment"], sort=False):
        name = coin_name(str(g["symbol"].iloc[0]), asset, int(segment), cfg)
        if "/" not in name:                                   # a checked join: one unit throughout
            g = g.assign(**{c: g[c] / g["units_per_asset"] for c in ("open", "high", "low",
                                                                     "close")})
        out += [(n, asset.split("#")[0], part) for n, part in at_swap(name, g, cases)]
    names = [n for n, _, _ in out]
    if len(set(names)) < len(names):
        raise SystemExit(f"two pieces of one symbol have the same name: {names}")
    return out


# --------------------------------------------------------------------------------- writing
def grid(market: str, minutes: int) -> pd.DatetimeIndex:
    """Bar ends from the first day to the end of the development period (31 Dec 2024, 24:00)."""
    return pd.date_range(START[market] + pd.Timedelta(minutes=minutes), DEV_END + DAY,
                         freq=f"{minutes}min")


def place(times: pd.DatetimeIndex, stamps: pd.Series, values: np.ndarray, fill: float
          ) -> np.ndarray:
    out = np.full(len(times), fill, dtype=np.float32)
    at = times.get_indexer(pd.DatetimeIndex(stamps))
    ok = at >= 0
    out[at[ok]] = np.asarray(values, dtype=np.float32)[ok]
    return out


def bar_rows(g: pd.DataFrame, times: pd.DatetimeIndex) -> dict[str, np.ndarray]:
    t = g[g["trades"] > 0]
    s = t["bar_end"]
    out = {k: place(times, s, t[k], np.nan) for k in ("open", "high", "low", "close")}
    return out | {"quote": place(times, s, t["quote_volume"], 0.0),
                  "buy": place(times, s, t["taker_buy_quote"], 0.0),
                  "trades": place(times, s, t["trades"], 0.0)}


def _hourly(job) -> list[tuple]:
    market, symbol, items, cfg, cases = job
    f = ca.build_series([read_bytes(raw(i)) for i in items if raw(i).exists()], market, symbol,
                        "1h", cfg) if any(raw(i).exists() for i in items) else pd.DataFrame()
    if f.empty:
        return []
    times = grid(market, 60)
    return [(name, asset, symbol, str(g["bar_end"].iloc[0]), str(g["bar_end"].iloc[-1]),
             bar_rows(g, times)) for name, asset, g in split_coins(f, cfg, cases)]


def save(name: str, table: np.ndarray) -> None:
    path = folder() / f"{name}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(".part.npy")
    np.save(part, table.astype(np.float32))
    part.replace(path)


def without_copies(rows: dict) -> dict:
    """The archive holds some ended perpetuals twice, under the symbol and under the symbol plus
    SETTLED, with the same bars (BNX and TLM in 2022). Bars that the plain symbol has as well are
    taken out of the copy, so that no coin counts twice. ``rows``: coin -> (asset, symbol, first
    bar, tables)."""
    out = dict(rows)
    for name, (_, symbol, _, t) in rows.items():
        plain = symbol
        while plain.endswith("SETTLED"):
            plain = plain[: -len("SETTLED")]
        if plain == symbol:
            continue
        for _, s, _, other in rows.values():
            if s == plain:
                both = (t["trades"] > 0) & (t["trades"] == other["trades"])
                for k, x in t.items():
                    x[both] = np.nan if k in ("open", "high", "low", "close") else 0.0
        if not (t["trades"] > 0).any():
            del out[name]
    return out


def build_bars(say=print, processes: int = 2) -> dict:
    cfg = ca.load_config()
    files = complete(planned("A", "klines", "1h"), "hourly bars")
    absent = missing(files)
    coins = []
    for market in ("spot", "um"):
        cases = [c for c in swaps.config()["cases"] if c["market"] == market]
        jobs = [(market, s, v, cfg, cases) for (m, s), v in files.items() if m == market]
        rows: dict = {}
        with ProcessPoolExecutor(processes) as pool:
            for n, got in enumerate(pool.map(_hourly, jobs, chunksize=4), 1):
                for name, asset, symbol, first, _, tables in got:
                    if name in rows:                          # the later piece of a checked join
                        old = rows[name][3]
                        for k, v in tables.items():
                            live = tables["trades"] > 0
                            old[k][live] = v[live]
                    else:
                        rows[name] = (asset, symbol, first, tables)
                if n % 100 == 0:
                    say(f"  {market}: {n}/{len(jobs)} symbols")
        rows = {k: v for k, v in without_copies(rows).items() if v[0] not in NOT_COINS}
        names = sorted(rows)
        for k in FIELDS:
            save(f"{market}_60/{k}", np.stack([rows[n][3][k] for n in names]))
        coins += [{"market": market, "coin": n, "asset": rows[n][0], "symbol": rows[n][1],
                   "first": rows[n][2]} for n in names]
    c = pd.DataFrame(coins)
    c.to_csv(folder() / "coins.csv", index=False)
    build_funding(c, say)
    return {"coins": c.groupby("market").size().to_dict(), "files_missing": len(absent)}


def build_funding(coins: pd.DataFrame, say=print) -> None:
    files, times = complete(planned("A", "fundingRate"), "funding"), grid("um", 60)
    mine = coins[coins["market"] == "um"]
    out = np.zeros((len(mine), len(times)), dtype=np.float32)
    for i, r in enumerate(mine.itertuples()):
        items = [f for f in files.get(("um", r.symbol), []) if raw(f).exists()]
        if items:
            t = pd.concat([ca.read_zip_csv(read_bytes(raw(f))) for f in items], ignore_index=True)
            stamp = ca.to_utc(t["calc_time"]).dt.round("1h")
            rate = t["last_funding_rate"].groupby(stamp.to_numpy()).last()
            out[i] = place(times, rate.index, rate.to_numpy(), 0.0)
    traded = np.load(folder() / "um_60" / "trades.npy", mmap_mode="r")
    first = np.argmax(np.asarray(traded) > 0, axis=1)
    out[np.arange(len(times))[None, :] < first[:, None]] = 0.0
    save("um_60/funding", out)
    say(f"  funding of {len(mine)} coins")


# ------------------------------------------------------------------------------ 5 minutes
def _fine(job) -> list[tuple]:
    market, symbol, items, wanted, cfg = job
    have = [i for i in items if raw(i).exists()]
    if not have:
        return []
    f = ca.build_series([read_bytes(raw(i)) for i in have], market, symbol, "5m", cfg)
    times, out = grid(market, 5), []
    for name, first, last in wanted:     # the identity, swaps included, comes from the hourly bars
        g = f[(f["bar_end"] > pd.Timestamp(first)) & (f["bar_end"] <= pd.Timestamp(last))]
        t = bar_rows(g, times)
        live = g[g["trades"] > 0]
        gap = costs.bar_gap(live["volume"].to_numpy(), live["quote_volume"].to_numpy(),
                            live["taker_buy_base"].to_numpy(), live["taker_buy_quote"].to_numpy(),
                            live["close"].to_numpy())
        t["gap"] = place(times, live["bar_end"], gap, np.nan)
        day = costs.day_values(t["gap"], t["open"], t["high"], t["low"], t["close"])
        out.append((name, t, day))
    return out


def wanted_coins(w: World) -> dict[str, list[int]]:
    """Coins that clear the floor on some day (before the volume filters), and spot coins that did
    so in their first week: K3 buys those, and without 5-minute bars they would have no spread."""
    universe(w)
    out = {b.market: w.universe[b.market].before_flags.any(axis=0) for b in w.markets()}
    if w.spot is not None:
        b = w.spot
        out["spot"] = out["spot"] | loud_start(by_day(b.quote), b.trades, b.first)
    return {m: np.flatnonzero(k).tolist() for m, k in out.items()}


def build_fine(say=print, processes: int = 2) -> dict:
    cfg, files = ca.load_config(), complete(planned("B", "klines", "5m"), "5-minute bars")
    w = load(DEV_END, fine=False, trim=False)      # every hourly coin: the spreads lie beside them
    coins, out = coin_table(), {}
    for b in w.markets():
        m, cols = b.market, wanted_coins(w)[b.market]
        where, times = folder() / f"{m}_5", grid(m, 5)
        where.mkdir(parents=True, exist_ok=True)
        done_file = where / "done.json"
        names = [b.names[i] for i in cols]
        done = json.loads(done_file.read_text()) if done_file.exists() else {}
        if done.get("names") != names:
            done = {"names": names, "done": [], "from": {}}
            for k in (*FIELDS, "gap"):
                np.lib.format.open_memmap(where / f"{k}.npy", mode="w+", dtype=np.float32,
                                          shape=(len(cols), len(times)))[:] = np.nan
            np.lib.format.open_memmap(where / "hs_day.npy", mode="w+", dtype=np.float32,
                                      shape=(len(cols), len(times) // 288))[:] = np.nan
        done.setdefault("from", {})
        tables = {k: np.load(where / f"{k}.npy", mmap_mode="r+") for k in (*FIELDS, "gap",
                                                                            "hs_day")}
        at, by = {n: i for i, n in enumerate(names)}, {}
        table = coins[coins["market"] == m].set_index("coin")
        for i in cols:
            life = b.times[[b.first[i], b.last[i]]]
            by.setdefault(table.at[b.names[i], "symbol"], []).append(
                (b.names[i], str(life[0] - pd.Timedelta(hours=1)), str(life[1])))
        # what a coin was cut from: files that came later, or another life, cut it again
        now = {s: [sum(raw(f).exists() for f in files.get((m, s), [])), [list(x) for x in v]]
               for s, v in by.items()}
        jobs = [(m, s, files.get((m, s), []), v, cfg) for s, v in sorted(by.items())
                if not all(x[0] in done["done"] for x in v) or done["from"].get(s) != now[s]]
        with ProcessPoolExecutor(processes) as pool:
            for n, got in enumerate(pool.map(_fine, jobs), 1):
                for name, t, day in got:
                    for k in (*FIELDS, "gap"):
                        tables[k][at[name]] = t[k]
                    tables["hs_day"][at[name]] = day
                    done["done"].append(name)
                done["from"][jobs[n - 1][1]] = now[jobs[n - 1][1]]
                part = done_file.with_suffix(".part")
                part.write_text(json.dumps(done))
                part.replace(done_file)
                if n % 25 == 0:
                    say(f"  {m} 5 minutes: {n}/{len(jobs)} symbols")
        btc = at.get(b.names[b.col(w.code(CONFIG["bitcoin"]))])
        still = np.zeros(len(times), dtype=np.float32) if btc is None else standstill(
            np.asarray(tables["trades"][btc]) > 0)
        save(f"{m}_5/still", still)
        hourly_spreads(b, cols, tables, where)
        out[m] = {"coins": len(cols), "without_files": len(names) - len(set(done["done"]))}
    return out


def standstill(traded: np.ndarray) -> np.ndarray:
    """Two or more bars in a row without a Bitcoin trade, after its first one."""
    off = ~traded
    off[: int(np.argmax(traded))] = False
    pair = off & (np.r_[False, off[:-1]] | np.r_[off[1:], False])
    return pair.astype(np.float32)


def hourly_spreads(b: Bars, cols: list, tables: dict, where: Path) -> None:
    out = np.full((b.n, len(b.times)), np.nan, dtype=np.float32)
    rows = np.arange(len(b.times))
    for k, i in enumerate(cols):
        recent = costs.last_bars(np.asarray(tables["gap"][k])[:, None])[11::12]
        out[i] = costs.charged(np.asarray(tables["hs_day"][k])[:, None], recent,
                               day_of(rows, 60))[:, 0]
    save(f"{b.market}_60/hs", out)


# ------------------------------------------------------------------- tables beside the bars
def held(times: pd.DatetimeIndex, stamps: pd.Series, values: np.ndarray, most: int = 12
         ) -> np.ndarray:
    """On each bar end the last value whose stamp is at least the delay old, for ``most`` bars."""
    at = np.searchsorted(times.to_numpy(), (stamps + DELAY).to_numpy())
    out = np.full(len(times), np.nan, dtype=np.float32)
    ok = at < len(times)
    out[at[ok]] = np.asarray(values, dtype=np.float32)[ok]
    return forward_fill(out[:, None], most)[:, 0]


METRICS = {"oi": "sum_open_interest", "ls_all": "count_long_short_ratio",
           "ls_top": CONFIG.get("top_ratio", "count_toptrader_long_short_ratio")}


def _metrics(job) -> tuple:
    k, items = job
    parts = [ca.read_zip_csv(read_bytes(raw(i))) for i in items if raw(i).exists()]
    if not parts:
        return k, None
    t = pd.concat(parts, ignore_index=True)
    stamp = pd.to_datetime(t["create_time"])
    t = t.assign(stamp=stamp).drop_duplicates("stamp").sort_values("stamp")
    times = grid("um", 5)
    return k, {n: held(times, t["stamp"], pd.to_numeric(t[c], errors="coerce").to_numpy())
               for n, c in METRICS.items()}


def fine_coins(market: str) -> list[str]:
    return json.loads((folder() / f"{market}_5" / "done.json").read_text())["names"]


def _stack(name: str, shape: tuple) -> np.ndarray:
    return np.lib.format.open_memmap(folder() / f"{name}.npy", mode="w+", dtype=np.float32,
                                     shape=shape)


def build_metrics(say=print, processes: int = 2) -> dict:
    files, coins = complete(planned("A", "metrics"), "open interest"), coin_table()
    symbol = coins[coins["market"] == "um"].set_index("coin")["symbol"]
    names, times = fine_coins("um"), grid("um", 5)
    out = {k: _stack(f"um_5/{k}", (len(names), len(times))) for k in METRICS}
    jobs = [(i, files.get(("um", symbol[n]), [])) for i, n in enumerate(names)]
    empty = 0
    with ProcessPoolExecutor(processes) as pool:
        for n, (i, got) in enumerate(pool.map(_metrics, jobs), 1):
            empty += got is None
            for k in METRICS:
                out[k][i] = np.nan if got is None else got[k]
            if n % 25 == 0:
                say(f"  open interest: {n}/{len(jobs)} coins")
    return {"coins": len(names), "without_files": empty}


def _drawn(job) -> tuple:
    kind, market, i, items = job
    paths = [p for p in (ca.reduced_path(archive(), f["key"]) for f in items) if p.exists()]
    if not paths:
        return kind, i, None
    t = pd.concat([read_reduced(p) for p in paths], ignore_index=True)
    if kind == "bookDepth":
        # the archive holds the bands from 1% to 5% of the price; nothing closer to it
        b = t[t["percentage"].abs() == 1.0]
        side = b.pivot_table(index="bar_end", columns=b["percentage"] > 0, values="notional",
                             aggfunc="last")
        if side.shape[1] < 2:
            return kind, i, None
        bid, ask = side[False], side[True]
        x = (bid - ask) / (bid + ask)
        return kind, i, {"depth": held(grid("um", 5), x.index.to_series(), x.to_numpy(), 3)}
    # sums of five one-minute bars, usable one more bar (5 minutes) after they ended
    end = t["bar_end"].dt.ceil("5min") + DELAY
    d = {"net": t["buy_quote"] - t["sell_quote"], "vol": t["buy_quote"] + t["sell_quote"]}
    for cut, tag in ((10000, "10"), (100000, "100")):
        b, s = t[f"buy_quote_ge_{cut}"], t[f"sell_quote_ge_{cut}"]
        d |= {f"net{tag}": b - s, f"vol{tag}": b + s}
    g = pd.DataFrame(d).groupby(end.to_numpy()).sum()
    times = grid(market, 5)
    return kind, i, {k: place(times, g.index.to_series(), g[k].to_numpy(), 0.0) for k in SIGNED}


def beyond_swap(market: str) -> dict[str, slice]:
    """Coin -> the 5-minute rows that belong to the other side of its token swap. The files beside
    the bars go by symbol, so both coins would get all of them."""
    out, times = {}, grid(market, 5)
    for c in (c for c in swaps.config()["cases"] if c["market"] == market):
        at = int(times.searchsorted(pd.Timestamp(c["back"]) - pd.Timedelta(hours=1), side="right"))
        out |= {c["coin"]: slice(at, None), swaps.next_name(c["coin"]): slice(0, at)}
    return out


def build_drawn(say=print, processes: int = 2) -> dict:
    """Depth of the perpetuals; trades by size of each market whose trades were downloaded (spot;
    a cell never mixes the trades of one market with the prices of the other)."""
    ca.check_tier_c(archive(), ca.load_config())       # a list of an older rule is not used
    members = pd.read_csv(archive() / "plan" / "tierC_members.csv")
    members[members["year"] < LOCKED_FROM.year].to_csv(folder() / "drawn.csv", index=False)
    coins, out = coin_table(), {}
    for market, kind, fields in (("um", "bookDepth", ("depth",)),
                                 ("spot", "aggTrades", SIGNED), ("um", "aggTrades", SIGNED)):
        files = {k: v for k, v in planned("C", kind).items() if k[0] == market}
        if not files and (market, kind) == ("um", "aggTrades"):
            continue
        complete(files, f"{market} {kind}")
        symbol = coins[coins["market"] == market].set_index("coin")["symbol"]
        names, times, not_its = fine_coins(market), grid(market, 5), beyond_swap(market)
        tables = {k: _stack(f"{market}_5/{k}", (len(names), len(times))) for k in fields}
        jobs = [(kind, market, i, files.get((market, symbol[n]), [])) for i, n in enumerate(names)]
        with ProcessPoolExecutor(processes) as pool:
            for n, (_, i, got) in enumerate(pool.map(_drawn, jobs), 1):
                for k in fields:
                    none = np.nan if kind == "bookDepth" else 0.0
                    tables[k][i] = none if got is None else got[k]
                    if names[i] in not_its:
                        tables[k][i, not_its[names[i]]] = none
                if n % 25 == 0:
                    say(f"  {kind}: {n}/{len(jobs)} coins")
        out[f"{market} {kind}"] = {"coins": sum(bool(j[3]) for j in jobs)}
    return out


STEPS = {"bars": build_bars, "fine": build_fine, "metrics": build_metrics, "drawn": build_drawn}


# --------------------------------------------------------------------------------- loading
def coin_table() -> pd.DataFrame:
    return pd.read_csv(folder() / "coins.csv", dtype=str, keep_default_na=False)


def version() -> str:
    """Code of the development tables: a hash over every file."""
    h, base = hashlib.sha256(), folder()
    lists = [p for p in (base / "coins.csv", base / "drawn.csv") if p.exists()]
    for p in sorted(base.rglob("*.npy")) + lists:
        with p.open("rb") as f:
            h.update(f"{p.relative_to(base)}\0{hashlib.file_digest(f, 'sha256').hexdigest()}\n"
                     .encode())
    return f"crypto_archive@{h.hexdigest()[:8]}"


def bills(end) -> pd.Series:
    """T-bill return per calendar day, by day. The file is read line by line up to ``end``."""
    from quantdesk.strategies.momentum_rotation import tbill_daily

    end, rows = refuse_locked(end), {}
    with (quant_store.root() / "meta" / "rates.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if pd.Timestamp(r["date"]) > end:
                break
            if r["dtb3"]:
                rows[pd.Timestamp(r["date"])] = float(r["dtb3"])
    return tbill_daily(pd.Series(rows), pd.date_range(START["spot"], end))


def tether(end) -> pd.Series:
    """Dollars per USDT at Kraken's daily close, by day; days without a trade carry the last."""
    end, c = refuse_locked(end), CONFIG["quote_usd"]
    t = pd.read_parquet(quant_store.root() / c["file"], columns=["date", "close"],
                        filters=[("coin", "==", c["coin"]), ("date", "<=", end.to_pydatetime())])
    s = t.set_index(pd.DatetimeIndex(t["date"]))["close"].sort_index()
    return s[~s.index.duplicated()].reindex(pd.date_range(START["spot"], end)).ffill().bfill()


class Fine:
    """5-minute tables of one market, read in pieces. ``cols``: their columns in the hourly one."""

    def __init__(self, b: Bars):
        self.market, self.names = b.market, fine_coins(b.market)
        at = {n: i for i, n in enumerate(b.names)}
        self.at = np.array([i for i, n in enumerate(self.names) if n in at], dtype=int)
        self.names = [self.names[i] for i in self.at]
        self.cols = np.array([at[n] for n in self.names], dtype=int)
        self.times = grid(b.market, 5)
        where = folder() / f"{b.market}_5"
        self.tables = {p.stem: np.load(p, mmap_mode="r") for p in sorted(where.glob("*.npy"))}

    def load(self, first: int, stop: int) -> dict[str, np.ndarray]:
        out = {k: np.array(v[self.at, first:stop]).T for k, v in self.tables.items()
               if k not in ("hs_day", "still")}
        out["still"] = np.array(self.tables["still"][first:stop])
        return out

    @property
    def hs_day(self) -> np.ndarray:
        return np.array(self.tables["hs_day"][self.at]).T


def only(b: Bars, keep: np.ndarray) -> Bars:
    """The bars of some coins."""
    out = {k: getattr(b, k)[:, keep].copy() for k in (*FIELDS, "hs")}
    return Bars(b.market, b.minutes, b.times, [n for n, k in zip(b.names, keep, strict=True) if k],
                b.asset[keep], **out, funding=None if b.funding is None else b.funding[:, keep],
                continued=b.continued[keep], outage=b.outage)


def drawn_assets(assets: list) -> dict[int, np.ndarray]:
    """Year -> assets whose trades by size and depth were drawn for it: the list the tables were
    cut from (part of the data version), nothing before they are."""
    cfg, out, path = ca.load_config(), {}, folder() / "drawn.csv"
    if not path.exists():
        return out
    for y, g in pd.read_csv(path).groupby("year"):
        if y < LOCKED_FROM.year:
            names = [ca.identity(s, "spot", pd.Timestamp(year=int(y), month=1, day=1).date(),
                                 cfg)[0] for s in g["symbol"]]
            out[int(y)] = np.isin(assets, names)
    return out


def by_day(quote: np.ndarray) -> np.ndarray:
    """Hourly dollar volume summed by UTC day."""
    days = quote.shape[0] // 24
    return quote[: days * 24].reshape(days, 24, -1).sum(axis=1)


def loud_start(daily: np.ndarray, trades: np.ndarray, first: np.ndarray) -> np.ndarray:
    """Coins whose median daily volume of their first day, or first week, lay above the floor."""
    out = np.zeros(daily.shape[1], dtype=bool)
    for i in np.flatnonzero((trades > 0).any(axis=0)):
        d = first[i] // 24
        out[i] = any(np.median(daily[d: d + k, i]) >= CONFIG["eligible"]["dollar_volume"]
                     for k in (1, 7))
    return out


def worth_keeping(quote: np.ndarray, trades: np.ndarray, asset: np.ndarray, first: np.ndarray
                  ) -> set:
    """Assets that clear the floor on some day, or did so in their first week (new listings)."""
    e, daily = CONFIG["eligible"], by_day(quote)
    ever = (pd.DataFrame(daily).rolling(e["days"]).median() >= e["dollar_volume"]).any().to_numpy()
    return set(asset[ever | loud_start(daily, trades, first)].tolist())


def refuse_jumps(fine: bool) -> None:
    """A price that moves beyond ``fold`` times between two traded bars is a change of its unit
    until somebody has looked at it: the tables are refused, unless it is listed as a real move."""
    cfg = swaps.config()
    found = swaps.scan(folder(), cfg["fold"], (60, 5) if fine else (60,))
    real = {(c["market"], c["coin"], pd.Timestamp(c["back"])) for c in cfg.get("moves") or []}
    left = [(m, c, str(back)) for m, c, back in zip(found["market"], found["coin"], found["back"],
                                                    strict=True)
            if (m, c, back.ceil("1h")) not in real]                   # listed by the hourly bar
    if left:
        raise SystemExit(f"the tables hold {len(left)} price jump(s) between two bars, first "
                         f"{left[:3]}: a token swap? List it in {swaps.CONFIG.name} and cut the "
                         "tables again (scripts/data/crypto_swaps.py --scan)")


def load(end, fine: bool = True, trim: bool = True) -> World:
    """The development tables as a :class:`World`. ``fine``: with the 5-minute perpetuals.
    ``trim``: without the coins that never clear the floor on either market."""
    refuse_locked(end)
    refuse_jumps(fine)
    coins = coin_table()
    if NOT_COINS & set(coins["asset"]):
        raise SystemExit(f"the tables hold {sorted(NOT_COINS & set(coins['asset']))}, which are no "
                         "coins: cut them again (--stage tables)")
    assets = sorted(coins["asset"].unique())
    seen, bars = {}, {}
    for m in ("spot", "um"):
        where, mine = folder() / f"{m}_60", coins[coins["market"] == m]
        t = {k: np.load(where / f"{k}.npy").T for k in FIELDS}
        hs = np.load(where / "hs.npy").T if (where / "hs.npy").exists() else np.full(
            t["close"].shape, np.nan, dtype=np.float32)
        asset = np.array([assets.index(a) for a in mine["asset"]])
        first = pd.to_datetime(mine["first"]).to_numpy()
        old = np.zeros(len(mine), dtype=bool)          # a later piece of an asset seen before
        for i in np.argsort(first, kind="stable"):
            old[i] = asset[i] in seen.setdefault(m, set())
            seen[m].add(asset[i])
        funding = np.load(where / "funding.npy").T if m == "um" else None
        bars[m] = Bars(m, 60, grid(m, 60), list(mine["coin"]), asset, **t, hs=hs, funding=funding,
                       continued=old)
    if trim:
        keep = set().union(*(worth_keeping(b.quote, b.trades, b.asset, b.first)
                             for b in bars.values()))
        bars = {m: only(b, np.isin(b.asset, list(keep))) for m, b in bars.items()}
    w = World(bars["spot"], bars["um"], assets, bills(end), tether(end), made_up=False)
    if not fine:
        return w
    w.drawn = drawn_assets(assets)
    for m in ("spot", "um"):
        f = Fine(bars[m])
        still = np.array(f.tables["still"])
        bars[m].outage = still.reshape(-1, 12).any(axis=1)
        for k in ("oi", "ls_all", "ls_top", "depth"):
            if k in f.tables:
                x = np.full(bars[m].close.shape, np.nan, dtype=np.float32)
                x[:, f.cols] = np.array(f.tables[k][:, 11::12])[f.at].T
                bars[m].more[k] = x
        for k in SIGNED if m == "spot" else ():
            if k in f.tables:
                x = np.zeros(bars[m].close.shape, dtype=np.float32)
                x[:, f.cols] = np.stack([np.array(f.tables[k][i]).reshape(-1, 12).sum(axis=1)
                                          for i in f.at], axis=1)
                bars[m].more[k] = x
        if m == "um":
            w.short = f
        else:
            w.fine_spot = f
    return w
