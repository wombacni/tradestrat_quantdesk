"""The extra depot's first tables, from the laptop's store, and the proof against the research code.

``python scripts/coin_demand_seed.py build OUT``     day files and state.json, laid out
                                                  as ``coin_demand/`` of the private repository
``python scripts/coin_demand_seed.py compare OUT``   the depot's positions against the research

OUT must lie outside this repository. Prints counts, correlations and differences of weights only.
The panel of plan `coin_neutral` and the candles of plan `coin_premia` are the ones already read.
"""

from __future__ import annotations

import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts/research/coin_premia"),
                str(ROOT / "scripts/research/neutral")]
from quantdesk.coin_demand import fetch, rule, run, tables  # noqa: E402

FIRST, LAST = pd.Timestamp("2026-07-15"), pd.Timestamp("2026-12-23")   # the days read before
SEED = pd.Timestamp("2026-11-30")        # the depot's path is worked out from the decision after it
STORE = Path(os.environ["QUANTDESK_STORE"])
ARCH = STORE / "ext/crypto_archive"
PANEL = STORE / "nl_results/coin_neutral/panel"
CFG = yaml.safe_load((ROOT / "config/coin_demand.yaml").read_text())
DAYS = pd.date_range(FIRST, LAST, freq="D")


def bodies(kind: str, symbol: str, every: str) -> list[bytes]:
    um = ARCH / "raw/data/futures/um"
    names = [um / f"monthly/{kind}/{symbol}/{every}/{symbol}-{every}-{m}.zip"
             for m in pd.period_range(FIRST, LAST, freq="M")]
    names += [um / f"daily/{kind}/{symbol}/{every}/{symbol}-{every}-{d:%Y-%m-%d}.zip" for d in DAYS]
    return [n.read_bytes() for n in names if n.exists()]


def bars(symbol: str, every: str, minutes: int) -> pd.DataFrame:
    got = [fetch.bars(b, minutes) for b in bodies("klines", symbol, every)]
    f = pd.concat(got).sort_index() if got else fetch.NONE
    f = f[~f.index.duplicated()]
    return f[(f.index > FIRST) & (f.index <= LAST + tables.DAY)]


def one(job) -> tuple[str, list, dict]:
    symbol, known = job
    rows, after = tables.rows_of(symbol, bars(symbol, "1h", 60), known, DAYS, CFG["tables"])
    return symbol, rows, after


def five(job) -> tuple[str, dict]:
    symbol, days = job
    f, out = bars(symbol, "5m", 5), {}
    for d in days:
        grid = pd.date_range(d + pd.Timedelta(minutes=5), d + tables.DAY, freq="5min")
        out[d] = tables.spreads(f.reindex(grid), CFG["tables"]["spread_floor_bp"])
    return symbol, out


def research(end: str) -> dict[str, pd.DataFrame]:
    """The research's own arithmetic on its own panel: the book `America` as in read.regions()."""
    import regions_screen as reg
    from crypto_books import scaled
    from crypto_signals import banded, load, returns, signals, weights
    P = load(PANEL / "h00", end)
    _, ok, vol, beta, _ = signals(P)
    R, F = returns(P), reg.CFG["final"]["regions"]
    _, Z = reg.four(P, ok, "daily_full")
    s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
    raw = weights(s, vol, beta, ok & s.notna())
    w = scaled(raw, P, R)
    own = (raw * R.fillna(0)).sum(axis=1).where(raw.abs().sum(axis=1) > 0)
    return {"target": w, "held": banded(w, ok, F["rate"], F["band"]), "own": own}


def build(out: Path) -> None:
    uni = pd.read_csv(ARCH / "plan/universe.csv")
    uni = uni[(uni.market == "um") & ~uni.symbol.str.endswith("SETTLED")]
    no = CFG["tables"]["not_coins"]
    symbols = {r.symbol: {"left_out": r.excluded if isinstance(r.excluded, str) else "not_coins"}
               if isinstance(r.excluded, str) or r.symbol.removesuffix("USDT") in no else {}
               for r in uni.itertuples()}
    names = pd.read_parquet(PANEL / "h00/close.parquet").loc[:FIRST]
    for n in names.columns[names.notna().any()]:                     # which coin of its name
        s, _, k = n.partition("#")
        if k:
            symbols[s]["seg"] = max(int(k), symbols[s].get("seg", 1))
    by_day = {d: [] for d in DAYS}
    with ProcessPoolExecutor(4) as pool:
        todo = [(s, k) for s, k in symbols.items() if not k.get("left_out")]
        for s, rows, after in pool.map(one, todo, chunksize=8):
            symbols[s] = after
            for d, r in rows:
                by_day[d].append(r)
        dollars = pd.DataFrame({d: {r["coin"]: r["usd"] for r in rows}
                                for d, rows in by_day.items()}).T
        large: dict[str, list] = {}
        for i, d in enumerate(DAYS):
            w = tables.wide(dollars.iloc[max(0, i - 40):i + 1], CFG["tables"])
            here = {r["coin"] for r in by_day[d]}
            for c in w.index[w]:
                if c in here:
                    large.setdefault(tables.plain(c), []).append(d)
        spread = dict(pool.map(five, large.items(), chunksize=2))
    us, months = {}, {}
    folder = STORE / "ext/coinbase_daily_full"
    for f in folder.glob("*.parquet"):
        us[f.stem] = pd.read_parquet(f).rename(columns={"money": "usd"})
    # the store has the coins that were ever among the 65 most traded; the others are fetched
    coinbase = fetch.Coinbase(CFG["fetch"])
    more = {tables.unit(r["coin"])[0] for r in by_day[LAST]} & coinbase.coins - set(us)
    for c in sorted(more):
        f = coinbase.candles(c, FIRST, LAST)
        us[c] = f.set_axis(f.index + tables.DAY, axis=0)
    for d in DAYS:
        extra = {s: v[d] for s, v in spread.items() if d in v}
        here = {c: {"close": f.close[d + tables.DAY], "usd": f.usd[d + tables.DAY]}
                for c, f in us.items() if d + tables.DAY in f.index}
        tables.write_day(out / "days", d, fetch.finish(by_day[d], extra, here))
    for m in pd.period_range(FIRST, "2026-11", freq="M"):
        got = {}
        for s in large:
            f = ARCH / f"raw/data/futures/um/monthly/fundingRate/{s}/{s}-fundingRate-{m}.zip"
            if f.exists():
                got[s] = fetch.funding(f.read_bytes())
        months[str(m)] = len(got)
        for s, (every, _) in got.items():
            if every:
                symbols[s]["every"] = every
    r = research("2026-12-24")
    held, own = r["held"].loc[SEED], r["own"].loc[:SEED].tail(800)
    run.jdump(out / "state.json", {
        "through": f"{LAST:%Y-%m-%d}", "symbols": symbols, "seed": {
            "day": f"{SEED:%Y-%m-%d}", "held": {s: float(w) for s, w in held[held != 0].items()},
            "own": [[f"{t:%Y-%m-%d}", None if np.isnan(x) else float(x)] for t, x in own.items()]}})
    print("days", len(DAYS), "coins", len(symbols), "fetched from Coinbase", len(more),
          "large at some time", len(large), "coins with a known funding interval by month", months)


def against(name: str, mine: pd.DataFrame, theirs: pd.DataFrame) -> None:
    c = mine.columns.union(theirs.columns)
    a, b = (x.reindex(columns=c).fillna(0) for x in (mine, theirs.reindex(mine.index)))
    d, both = (a - b).abs(), ((a != 0) | (b != 0)).to_numpy()
    r = np.corrcoef(a.to_numpy()[both], b.to_numpy()[both])[0, 1]
    one = d.columns[(((a != 0) != (b != 0)) & (d > 1e-9)).any()]
    print(f"{name}: {len(a)} days, correlation {r:.8f}, largest difference {d.max().max():.2e} "
          f"(mean position {b.abs().to_numpy()[both].mean():.4f}), "
          f"coins held by one side only: {len(one)}")


def compare(out: Path) -> None:
    r, state = research("2026-12-24"), run.load(out / "state.json")
    T = tables.Tables(tables.read_days(out / "days"), CFG["tables"])
    own = pd.Series(dict(state["seed"]["own"]), dtype=float)
    own.index = pd.to_datetime(own.index)
    days = pd.date_range("2026-12-01", "2026-12-24")
    # the research panel kept prices as float32, the tables have all digits:
    # two coins whose gap to Coinbase is the same to the eighth digit can change places
    for name, kind in (("prices with all digits", "float64"),
                       ("rounded as in the panel", "float32")):
        T.close, T.prices = (x.astype(kind).astype(float) for x in (T.close, T.prices))
        target, ok, _ = rule.targets(T, CFG["rule"], own)
        held = rule.path(target, ok, CFG["rule"], state["seed"]["held"], SEED)
        against(f"before slowing, {name}", target.loc[days], r["target"])
        against(f"held, {name}", held.loc[days], r["held"])


if __name__ == "__main__":
    what, where = sys.argv[1], Path(sys.argv[2]).resolve()
    if where.is_relative_to(ROOT):
        raise SystemExit("the tables may not lie in this repository")
    {"build": build, "compare": compare}[what](where)
