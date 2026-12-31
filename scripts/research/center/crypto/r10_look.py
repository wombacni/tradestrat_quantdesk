# ruff: noqa: E501, B905
"""crypto-r10: a fully paid buy order resting 15% under the price on 25 coin perpetuals drawn by lot, filled only in
a crash, sold four hours later.

    python r10_look.py extra            five-minute bars of contracts that the desk's table leaves out (reads no result)
    python r10_look.py count <1|2>      fills, events, places by lot, faults; no price after a fill
    python r10_look.py sums             checksums of the input files
    python r10_look.py run <1|2> <commit>    the look on one half, once; refuses unless plan, settings, program and
                                             tests are byte for byte those of the released commit; half 2 only after half 1 passed

Plan: docs/research/center/departments/crypto/rounds/crypto-r10.md. Bars are counted from 2020-01-01 00:00 UTC; bar i
starts at i x 5 minutes, bar 12 k is the first of a full hour.
"""
import hashlib
import io
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/cr_low_bid.yaml").read_text())
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data/store"))
DEV, OUT = STORE / "nl_results/crypto_base/dev", STORE / "nl_results/center/crypto/r10"
RAW = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/klines"
NOTES = ROOT / "docs/research/center/departments/crypto/notes"
ZERO, BAR = pd.Timestamp("2020-01-01"), pd.Timedelta("5min")
SPOT_ZERO = pd.Timestamp("2017-08-01")
FIELDS = ("open", "high", "low", "close", "quote")
HOUR = 12
FROZEN = ["config/research/cr_low_bid.yaml", "docs/research/center/departments/crypto/rounds/crypto-r10.md",
          "scripts/research/center/crypto/r10_look.py", "scripts/research/center/crypto/test_r10_look.py"]


def at(t) -> int:
    return int((pd.Timestamp(t) - ZERO) / BAR)


def years(bar) -> np.ndarray:
    return (ZERO + pd.to_timedelta(np.asarray(bar, dtype=np.int64) * 5, unit="min")).year.to_numpy()


# ------------------------------------------------------------------ fills: nothing after the fill bar is used
def bids(close: np.ndarray, quote: np.ndarray, hours: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For one contract: reference price and whether it may be drawn, at each full hour (first bar index)."""
    k = CFG["reference_bars_before_hour"]
    q = np.r_[0.0, np.cumsum(np.nan_to_num(quote, nan=0.0).astype(float))]
    last = hours - k                                   # the reference bar; the day before it includes it
    day = q[last + 1] - q[np.maximum(last + 1 - 288, 0)]
    ref = close[last].astype(float)
    return ref, (day >= CFG["dollars_day"]) & (np.nan_to_num(quote[last]) > 0) & np.isfinite(ref)


def fills_of(c: dict, still: np.ndarray, hours: np.ndarray, ref: np.ndarray, may: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    """Fills of one contract, and the first bar (0 to 11, 12 = none) in which it traded at its bid (for the crowd)."""
    bid = ref * (1 - CFG["depth"])
    low = np.where(np.nan_to_num(c["quote"]) > 0, c["low"], np.inf)
    low = np.where(np.isfinite(low), low, np.inf)
    w = low[hours[:, None] + np.arange(HOUR)]
    touch = (w <= bid[:, None]) & may[:, None]
    first = np.where(touch.any(1), touch.argmax(1), HOUR)
    through = (w <= bid[:, None] * (1 - CFG["through"])) & may[:, None]
    rows = []
    for j in np.flatnonzero(touch.any(1)):
        h, why, b = hours[j], "touch", -1
        for m in np.flatnonzero(through[j]):
            x = h + m
            seen = slice(h - CFG["reference_bars_before_hour"], x + 1)
            if still[seen].any():
                why = "standstill"
            elif not (np.nan_to_num(c["quote"][seen]) > 0).all():
                why = "contract stood still"
            elif c["quote"][x] < CFG["bar_dollars"]:
                why = "thin bar"
            else:
                why, b = "fill", x
                break
        rows.append((h, b, why, ref[j], bid[j], h + (through[j].argmax() if through[j].any() else first[j])))
    f = pd.DataFrame(rows, columns=["hour", "bar", "why", "ref", "bid", "first_hit"])
    return f.astype({"hour": int, "bar": int, "ref": float, "bid": float, "first_hit": int}), first


def out_of_step(c: dict, spot: dict | None, f: pd.DataFrame) -> np.ndarray:
    """Low of the fill bar against the lowest spot price of that bar and the one before, after the usual ratio."""
    if spot is None or not len(f):
        return np.full(len(f), np.nan)
    with np.errstate(all="ignore"):
        ratio = pd.Series(c["close"].astype(float) / spot["close"])
        usual = np.fmin(ratio.shift(2), ratio.rolling(72, min_periods=36).median().shift(2)).to_numpy()
        b = f.bar.to_numpy()
        s = np.fmin(spot["low"][b], spot["low"][b - 1])
        return c["low"][b] / (s * usual[b]) - 1


def events(hour: np.ndarray) -> np.ndarray:
    """Number of the event of each fill: a new one begins when no fill lay in the 24 hours before."""
    u = np.unique(hour)
    n = np.r_[0, np.cumsum(np.diff(u) > CFG["event_hours"] * HOUR)] if len(u) else u
    return n[np.searchsorted(u, hour)]


def gather(world: dict, start: int, stop: int) -> tuple[pd.DataFrame, pd.DataFrame, np.ndarray, np.ndarray]:
    """All fills of the half, what was no fill, the table (contract x hour) of who may be drawn, the hours."""
    last = stop - 1 - HOUR - CFG["hold_bars"]          # the sale of the last possible fill still lies in the half
    hours = np.arange(start, last + 1, HOUR)
    hours = hours[hours <= last]
    may, first, rows = np.zeros((len(world["names"]), len(hours)), bool), np.full((len(world["names"]), len(hours)), HOUR, np.int8), []
    for i in range(len(world["names"])):
        c, spot = world["bars"](i)
        ref, may[i] = bids(c["close"], c["quote"], hours)
        f, first[i] = fills_of(c, world["still"], hours, ref, may[i])
        f["coin"] = i
        good = f.why == "fill"
        f["gap"], f["fall"], f["bar_dollars"] = np.nan, np.nan, np.nan
        f.loc[good, "gap"] = out_of_step(c, spot, f[good])
        b = f.bar[good].to_numpy()
        f.loc[good, "fall"], f.loc[good, "bar_dollars"] = c["close"][b] / f.ref[good] - 1, c["quote"][b]
        rows.append(f)
    f = pd.concat(rows, ignore_index=True)
    no, f = f[f.why != "fill"].reset_index(drop=True), f[f.why == "fill"].sort_values(["bar", "coin"]).reset_index(drop=True)
    j = (f.hour.to_numpy() - start) // HOUR
    m = (f.bar - f.hour).to_numpy()
    f["crowd_seen"] = [(first[:, a] <= b).sum() for a, b in zip(j, m)]
    f["in_hour"] = f.groupby("hour").coin.transform("size")
    f["event"] = events(f.hour.to_numpy())
    return f, no, may, hours


# ------------------------------------------------------------------ the lot
def lots(f: pd.DataFrame, may: np.ndarray, start: int, draws: int, seed: int) -> list[np.ndarray]:
    """For each draw the rows of `f` that its places caught. Each full hour the free places are drawn without
    replacement among the contracts that may be drawn and are not held; a place is free again at the first full hour
    after its sale. Hours without any fill change nothing and are skipped."""
    coin, sale = f.coin.to_numpy(), f.sale.to_numpy()
    groups = [(h, g.to_numpy()) for h, g in pd.Series(np.arange(len(f))).groupby(f.hour.to_numpy())]
    out = []
    for d in range(draws):
        got, held = [], np.empty(0, int)
        for h, g in groups:
            held = held[sale[held] >= h]
            free = CFG["places"] - len(held)
            if free <= 0:
                continue
            ticket = np.random.default_rng([seed, d, h]).random(len(may))       # one for every contract, whatever happens later
            ticket[~may[:, (h - start) // HOUR]] = np.inf
            ticket[coin[held]] = np.inf
            last = np.partition(ticket, free - 1)[free - 1] if free < len(ticket) else np.inf
            new = g[(ticket[coin[g]] <= last) & np.isfinite(ticket[coin[g]])]
            got.append(new)
            held = np.r_[held, new]
        out.append(np.concatenate(got) if got else np.empty(0, int))
    return out


def per_event(x: np.ndarray, event: np.ndarray, picks: list[np.ndarray], n: int) -> tuple[np.ndarray, np.ndarray]:
    """For each event: sum over the draws of the mean result of the fills the draw caught in it, and the number of
    draws that caught any. The figure is sum(a) / sum(q)."""
    a, q = np.zeros(n), np.zeros(n)
    for p in picks:
        if len(p):
            s, m = np.bincount(event[p], x[p], n), np.bincount(event[p], minlength=n)
            a[m > 0] += s[m > 0] / m[m > 0]
            q += m > 0
    return a, q


def figure(a: np.ndarray, q: np.ndarray) -> float:
    return float(a.sum() / q.sum()) if q.sum() else np.nan


def without_best(a: np.ndarray, q: np.ndarray, k: int) -> float:
    keep = np.argsort(-a, kind="stable")[k:]
    return figure(a[keep], q[keep])


def drawn_range(a: np.ndarray, q: np.ndarray, seed: int, n: int = 5000) -> tuple[float, float]:
    w = np.random.default_rng(seed).multinomial(len(a), np.full(len(a), 1 / len(a)), size=n)
    s = (w @ a) / np.maximum(w @ q, 1e-12)
    return float(np.quantile(s, 0.05)), float(np.quantile(s, 0.95))


# ------------------------------------------------------------------ the sale
def sale_bars(quote: np.ndarray, b: np.ndarray) -> np.ndarray:
    """First bar with a trade that starts four hours or more after the end of the fill bar; -1 if there is none
    (the contract ended, or nothing is left before the half ends)."""
    due = b + 1 + CFG["hold_bars"]
    live = np.flatnonzero(np.nan_to_num(quote) > 0)
    k = np.searchsorted(live, due)
    return np.where(k < len(live), live[np.minimum(k, len(live) - 1)], -1)


def add_sales(f: pd.DataFrame, world: dict, stop: int) -> pd.DataFrame:
    """The bar of the sale (only whether trades exist, no price). An ended contract keeps its place for four hours."""
    f["sale"], f["ended"] = -1, False
    for i, g in f.groupby("coin"):
        f.loc[g.index, "sale"] = sale_bars(world["bars"](i)[0]["quote"], g.bar.to_numpy())
    f["ended"] = f.sale < 0
    f["sale_dollars"] = [np.nan if s < 0 else float(world["bars"](i)[0]["quote"][s]) for i, s in zip(f.coin, f.sale)]
    f["late"] = np.where(f.ended, 0, f.sale - f.bar - 1 - CFG["hold_bars"])
    f.loc[f.ended, "sale"] = f.bar + 1 + CFG["hold_bars"]
    if (f.sale >= stop).any() or (f.bar + 1 + CFG["hold_bars"] >= stop).any():
        raise RuntimeError("a sale lies outside the half")
    return f


def results(f: pd.DataFrame, world: dict) -> tuple[pd.DataFrame, list[np.ndarray]]:
    """THE ONLY PLACE THAT READS PRICES AFTER A FILL. Net result of each fill as a share of the stake, Bitcoin beside
    it, and the path of closes for the largest loss."""
    btc = world["bars"](world["btc"])[0]
    out, paths = f.copy(), [None] * len(f)
    mean = (btc["high"] + btc["low"] + btc["close"]) / 3
    live_btc = np.flatnonzero(np.nan_to_num(btc["quote"]) > 0)
    for i, g in f.groupby("coin"):
        c = world["bars"](i)[0]
        close = pd.Series(np.where(np.nan_to_num(c["quote"]) > 0, c["close"], np.nan)).ffill().to_numpy()
        for r in g.itertuples():
            sold = 0.0 if r.ended else float(c["open"][r.sale])      # an ended contract is a total loss; its last price stands beside
            mark = close[r.bar : r.sale] / r.bid - 1
            out.loc[r.Index, ["gross", "bar_close"]] = sold / r.bid - 1, close[r.bar] / r.bid - 1
            out.loc[r.Index, "after_close"] = sold / close[r.bar] - 1
            out.loc[r.Index, "last_price"] = (close[r.sale] if r.ended else sold) / r.bid - 1
            out.loc[r.Index, "funding"] = -world["funding"](i, r.bar, r.sale)
            s = live_btc[min(np.searchsorted(live_btc, r.sale), len(live_btc) - 1)]
            out.loc[r.Index, "btc"] = float(btc["open"][s]) / mean[r.bar] - 1
            out.loc[r.Index, "btc_low"] = float(btc["open"][s]) / float(btc["low"][r.bar]) - 1
            paths[r.Index] = np.r_[mark, sold / r.bid - 1]
    out["cost"] = CFG["cost"] + CFG["crowd_cost"] * (out.in_hour > CFG["crowd"])
    out["net"], out["btc_net"], out["btc_low_net"] = out.gross - out.cost, out.btc - CFG["cost"], out.btc_low - CFG["cost"]
    return out, paths


def accounts(f: pd.DataFrame, paths: list, picks: list, length: float) -> pd.DataFrame:
    """Each draw as an account of 25,000 dollars with 25 fixed stakes: dollars by year, largest loss marked at the
    close of every five minutes, worst event, most places taken at once."""
    bars = [np.arange(b, b + len(p)) for b, p in zip(f.bar, paths)]
    steps = [np.diff(np.r_[0.0, p]) for p in paths]
    steps = [np.r_[s[:1] - c / 2, s[1:-1], s[-1:] - c / 2] for s, c in zip(steps, f.cost)]
    every = np.unique(np.concatenate(bars))
    bars = [np.searchsorted(every, b) for b in bars]
    net, ev, year = f.net.to_numpy(), f.event.to_numpy(), years(f.bar)
    rows = []
    for p in picks:
        if not len(p):
            rows.append({"dollars": 0.0, "loss": 0.0, "worst_event": 0.0, "fills": 0, "events": 0, "most": 0})
            continue
        path = CFG["account"] + CFG["stake"] * np.cumsum(np.bincount(np.concatenate([bars[i] for i in p]), np.concatenate([steps[i] for i in p]), len(every)))
        top = np.maximum(np.maximum.accumulate(path), CFG["account"])
        hold = np.bincount(np.concatenate([bars[i][:-1] for i in p]), minlength=len(every))
        rows.append({"dollars": CFG["stake"] * net[p].sum() / length, "loss": ((top - path) / top).max(), "worst_event": CFG["stake"] * np.bincount(ev[p], net[p]).min(),
                     "fills": len(p) / length, "events": len(np.unique(ev[p])) / length, "most": hold.max()} | {f"y{y}": CFG["stake"] * net[p][year[p] == y].sum() for y in np.unique(year)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------ words
def verdict(f: pd.DataFrame, picks: list) -> tuple[dict, dict]:
    n, ev = int(f.event.max()) + 1, f.event.to_numpy()
    a, q = per_event(f.net.to_numpy(), ev, picks, n)
    b, _ = per_event(f.btc_net.to_numpy(), ev, picks, n)
    s = {"mean": figure(a, q), "range": drawn_range(a, q, CFG["seed"]), "without_best": without_best(a, q, CFG["drop"]["best_events"]), "btc": figure(b, q),
         "a": a, "q": q, "b": b}
    ok = {1: s["mean"] >= CFG["drop"]["event_mean"], 2: s["without_best"] > 0, 3: s["mean"] > s["btc"]}
    return s, ok


def words(s: dict, ok: dict) -> str:
    lo, hi = s["range"]
    if all(ok.values()):
        return "PASSED this half: " + ("the range reaches below zero, so it is no proof of a gain" if lo <= 0 else "the range lies above zero; still no proof, the fill is untested")
    if not ok[1]:
        return "DEAD by line 1: " + ("under 1% an event, and a mean of 1% lies outside the range" if hi < CFG["drop"]["event_mean"] else f"under 1% an event; up to {hi:.1%} is not excluded, so 'not shown', never 'refuted'")
    why = [w for k, w in ((2, "it hangs on five events (a true gain of 2% often fails here too)"), (3, "Bitcoin did as well")) if not ok[k]]
    return "DEAD by line " + " and ".join(str(k) for k, v in ok.items() if not v) + f": a mean of {s['mean']:.1%} was seen, " + "but " + " and ".join(why)


# ------------------------------------------------------------------ the store
def read_zip(f: Path) -> pd.DataFrame:
    with zipfile.ZipFile(f) as z:
        raw = z.read(z.namelist()[0])
    t = pd.read_csv(io.BytesIO(raw), header=None, skiprows=0 if raw[:1].isdigit() else 1, usecols=[0, 1, 2, 3, 4, 7])
    t.columns = ["start", *FIELDS]
    return t.assign(start=pd.to_datetime(t.start, unit="ms")).drop_duplicates("start")


def left_out() -> pd.DataFrame:
    """Perpetuals with 5 million dollars in some 24 hours of 2021 to 2024 that have no row in the five-minute table
    (it keeps only those whose 30-day median cleared a floor on some day)."""
    c = pd.read_csv(DEV / "coins.csv")
    c = c[c.market == "um"].reset_index(drop=True)
    have = set(json.loads((DEV / "um_5/done.json").read_text())["names"])
    q = np.load(DEV / "um_60/quote.npy", mmap_mode="r")
    s = at("2020-12-31") // HOUR
    keep = [i for i in np.flatnonzero(~c.coin.isin(have)) if (pd.Series(np.nan_to_num(q[i, s:])).rolling(24).sum() >= CFG["dollars_day"]).any()]
    return c.loc[keep]


def build_extra() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    names, size = json.loads((DEV / "um_5/done.json").read_text())["names"], np.load(DEV / "um_5/quote.npy", mmap_mode="r").shape[1]
    todo, got = left_out(), []
    t60 = np.load(DEV / "um_60/trades.npy", mmap_mode="r")
    for i, r in todo.iterrows():
        x = {k: np.full(size, np.nan, np.float32) for k in FIELDS}
        x["quote"][:] = 0
        files = [f for f in sorted((RAW / r.symbol / "5m").glob("*.zip")) if f.stem[-7:] < "2025-01"]
        b = pd.concat([read_zip(f) for f in files])
        p = ((b.start - ZERO) / BAR).astype(int).to_numpy()
        ok = (b.quote.to_numpy() > 0) & (p < size)
        ok[ok] &= np.repeat(np.asarray(t60[i]) > 0, HOUR)[p[ok]]      # its own life by the hourly table (copies and other lives out)
        for k in FIELDS:
            x[k][p[ok]] = b[k].to_numpy()[ok]
        plain = r.symbol.removesuffix("SETTLED")
        for j in [j for j, n in enumerate(names) if plain != r.symbol and n.split("/")[0] == plain]:
            both = np.nan_to_num(np.load(DEV / "um_5/quote.npy", mmap_mode="r")[j]) > 0
            for k in FIELDS:
                x[k][both] = 0 if k == "quote" else np.nan
        got.append(r.coin)
        for k in FIELDS:
            np.save(OUT / f"extra_{len(got) - 1}_{k}.npy", x[k])
    (OUT / "extra.json").write_text(json.dumps(got))
    print(len(got), "contracts added:", ", ".join(got))


def world(stop: int) -> dict:
    """Bars that start before `stop`; later ones are cut off before anything is computed."""
    um = {k: np.load(DEV / f"um_5/{k}.npy", mmap_mode="r") for k in FIELDS}
    sp = {k: np.load(DEV / f"spot_5/{k}.npy", mmap_mode="r") for k in ("low", "close")}
    names = json.loads((DEV / "um_5/done.json").read_text())["names"]
    spot = {n.split("/", 1)[1]: i for i, n in enumerate(json.loads((DEV / "spot_5/done.json").read_text())["names"])}
    extra = json.loads((OUT / "extra.json").read_text())
    off, keep = int((ZERO - SPOT_ZERO) / BAR), {}

    def bars(i: int) -> tuple[dict, dict | None]:
        if i in keep:
            return keep[i]
        if i < len(names):
            c = {k: np.array(um[k][i, :stop]) for k in FIELDS}
        else:
            c = {k: np.load(OUT / f"extra_{i - len(names)}_{k}.npy", mmap_mode="r")[:stop].copy() for k in FIELDS}
        s = spot.get((names + extra)[i].split("/", 1)[1])
        got = c, None if s is None else {k: np.array(sp[k][s, off : off + stop], dtype=float) for k in sp}
        if i == btc:
            keep[i] = got
        return got

    btc, coins = names.index("BTCUSDT/BTC/0"), pd.read_csv(DEV / "coins.csv")
    row = {n: i for i, n in enumerate(coins[coins.market == "um"].coin)}
    rates = np.load(DEV / "um_60/funding.npy", mmap_mode="r")

    def funding(i: int, b: int, sale: int) -> float:
        """Rates of the stamps after the end of the fill bar up to the sale; hourly row k ends at hour k + 1."""
        first, last = b // HOUR, sale // HOUR - 1
        return float(np.nansum(rates[row[(names + extra)[i]], first : last + 1]))

    return {"names": names + extra, "bars": bars, "still": np.load(DEV / "um_5/still.npy", mmap_mode="r")[:stop] > 0, "btc": btc, "funding": funding}


def checksums() -> dict:
    files = [DEV / f"um_5/{k}.npy" for k in (*FIELDS, "still")] + [DEV / f"spot_5/{k}.npy" for k in ("low", "close")] + [DEV / "um_5/done.json", DEV / "spot_5/done.json", DEV / "um_60/funding.npy", DEV / "coins.csv", *sorted(OUT.glob("extra*"))]
    out = {}
    for f in files:
        with f.open("rb") as h:
            out[str(f.relative_to(STORE))] = hashlib.file_digest(h, "sha256").hexdigest()
    return out


def frozen(commit: str) -> str:
    def git(*a: str) -> bytes:
        return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout

    if len(commit) < 8 or set(commit) - set("0123456789abcdef"):
        raise SystemExit("name the released commit by its number, at least eight places")
    try:
        full = git("rev-parse", "--verify", commit + "^{commit}").decode().strip()
        changed = [f for f in FROZEN if git("show", f"{full}:{f}") != (ROOT / f).read_bytes()]
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"the released commit is unknown or lacks a file: {e.stderr.decode().strip()}") from e
    if changed:
        raise SystemExit(f"not as released in {commit}: {changed}")
    return full


def same(first: dict, now: dict) -> None:
    """The second half runs from the same commit (so the same plan, settings, program and tests) on the same files."""
    if any(first.get(k) != now[k] for k in ("commit", "inputs")):
        raise SystemExit("not the commit or not the files of the first half")


def bill_rate(half: int) -> float:
    """Mean yield of three-month bills in the half, per cent a year; the file is read up to the end of the half."""
    t = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"])
    a, b = (pd.Timestamp(x) for x in CFG["halves"][half])
    return float(t[(t.date >= a) & (t.date < b)].dtb3.mean())


def when(bar) -> str:
    return f"{ZERO + int(bar) * BAR:%Y-%m-%d %H:%M}"


def describe(f, no, may, hours, picks, w, say) -> None:
    n = int(f.event.max()) + 1
    _, q = per_event(np.zeros(len(f)), f.event.to_numpy(), picks, n)
    q = q / len(picks)
    year = pd.Series(years(f.bar))
    say(f"contracts {len(w['names'])}, hours {len(hours)}, contract-hours that may be drawn {int(may.sum())}, in an hour on average {may.sum(0).mean():.0f} (least {may.sum(0).min()}, most {may.sum(0).max()})")
    say(f"fills in the whole market {len(f)}, contracts {f.coin.nunique()}, hours {f.hour.nunique()}, events {n}; by year {year.value_counts().sort_index().to_dict()}; largest hour {f.in_hour.max()} at {when(f.hour[f.in_hour.idxmax()])}")
    say(f"no fill: {no.why.value_counts().to_dict()}")
    ev = f.groupby("event").agg(start=("hour", "min"), end=("hour", "max"), n=("coin", "size"))
    say(f"events with 1 to 3 fills {int((ev.n <= 3).sum())}, over 50 {int((ev.n > 50).sum())}; longest {((ev.end - ev.start) / 288).max():.1f} days, from {when(ev.start[(ev.end - ev.start).idxmax()])}")
    size = np.array([len(p) for p in picks])
    say(f"by lot ({len(picks)} draws): fills in the half {size.mean():.0f} ({np.quantile(size, .05):.0f} to {np.quantile(size, .95):.0f}); events met {q.sum():.0f}; events that count as much as {q.sum() ** 2 / (q ** 2).sum():.0f} equal ones; met in 9 of 10 draws {int((q >= .9).sum())}")
    say("events met by year of their start: " + ", ".join(f"{y} {q[years(ev.start) == y].sum():.0f}" for y in sorted(year.unique())))
    say(f"sale later than asked {int((f.late > 0).sum())}, by more than an hour {int((f.late > 12).sum())}; contract without a later trade {int(f.ended.sum())}")
    for lab, x in (("all", f), (f"hours with over {CFG['crowd']} fills", f[f.in_hour > CFG["crowd"]])):
        say(f"dollars traded in the five minutes of the sale, {lab}: middle {x.sale_dollars.median():.0f}, lowest tenth {x.sale_dollars.quantile(.1):.0f}, under {CFG['bar_dollars']}: {(x.sale_dollars < CFG['bar_dollars']).mean():.0%}, under a tenth of that: {(x.sale_dollars < CFG['bar_dollars'] / 10).mean():.1%}")
    g = pd.cut(f.crowd_seen, [0, CFG["split_crowd"][0] - 1, CFG["split_crowd"][1], 10**6], labels=["1 to 3", "4 to 50", "over 50"]).value_counts().sort_index().to_dict()
    say(f"contracts at their bid by the end of the fill bar: {g}; out of step with spot by 3%: {int((f.gap <= CFG['out_of_step']).sum())}, in step {int((f.gap > CFG['out_of_step']).sum())}, no spot price {int(f.gap.isna().sum())}")


def year_figure(f: pd.DataFrame, picks: list, keep: np.ndarray) -> float:
    return figure(*per_event(f.net.to_numpy(), f.event.to_numpy(), [p[keep[p]] for p in picks], int(f.event.max()) + 1))


def report(f, paths, picks, start, stop, bills, say) -> dict:
    s, ok = verdict(f, picks)
    n, ev, D = len(s["a"]), f.event.to_numpy(), len(picks)
    say(f"\n=== {words(s, ok)}")
    say(f"MEAN PER EVENT, after cost: {s['mean']:.2%} (5 to 95%: {s['range'][0]:.2%} to {s['range'][1]:.2%}); without the five best events {s['without_best']:.2%}; Bitcoin at the same minutes {s['btc']:.2%}")
    pooled = np.concatenate(picks)
    a_fill = f.net.to_numpy()[pooled].mean()
    say(f"MEAN PER FILL of one lot, after cost (this is what the money follows): {a_fill:.2%}" + ("; IT HAS THE OTHER SIGN THAN THE FIGURE" if a_fill * s["mean"] < 0 else ""))
    y0 = years(f.bar)
    say("by year, per event: " + ", ".join(f"{v} {year_figure(f, picks, y0 == v):.2%}" for v in np.unique(y0)))
    say("lines held: " + ", ".join(f"{k} {'yes' if v else 'NO'}" for k, v in ok.items()))
    say("\nshown, decides nothing:")

    def fig(x, keep=None):
        k = np.ones(len(f), bool) if keep is None else keep
        p2 = picks if keep is None else [p[k[p]] for p in picks]
        a, q = per_event(x, ev, p2, n)
        z = q > 0
        if not z.any():
            return "none"
        r = drawn_range(a[z], q[z], CFG["seed"])
        return f"{figure(a, q):.2%} ({r[0]:.2%} to {r[1]:.2%}; {q.sum() / D:.0f} events met, {int(k.sum())} fills)"

    net = f.net.to_numpy()
    say(f"  cost twice: {fig(net - f.cost.to_numpy())}; without the extra 1% in crowded hours: {fig(f.gross.to_numpy() - CFG['cost'])}")
    say(f"  Bitcoin bought at the low of the same five minutes: {fig(f.btc_low_net.to_numpy())}")
    say(f"  before cost, the two parts do not add up to the figure: bid to the close of the fill bar {fig(f.bar_close.to_numpy())}; from that close to the sale {fig(f.after_close.to_numpy())}")
    say(f"  ended contracts at their last price instead of zero: {fig((f.last_price - f.cost).to_numpy())}; with the funding paid and received: {fig(net + f.funding.to_numpy())}")
    e = pd.Series(net).groupby(ev).mean()
    say(f"  every event of the whole market with equal weight, all fills: {e.mean():.2%} (middle event {e.median():.2%}, above zero {(e > 0).mean():.0%}); mean of all fills {net.mean():.2%}")
    y = years(f.bar)
    for v in np.unique(y):
        say(f"  {v}: {fig(net, y == v)}")
    for lab, k in (("out of step with spot", (f.gap <= CFG["out_of_step"]).to_numpy()), ("in step with spot", (f.gap > CFG["out_of_step"]).to_numpy()), ("no spot price", f.gap.isna().to_numpy())):
        say(f"  {lab}: {fig(net, k)}; Bitcoin {fig(f.btc_net.to_numpy(), k)}")
    a, b = (at(x) for x in CFG["doubtful_hours"])
    if ((f.hour >= a) & (f.hour < b)).any():
        say(f"  without the bids of {when(a)} to {when(b)} (faults at the exchange by the press): {fig(net, ~f.hour.between(a, b - 1).to_numpy())}")
    lo, hi = CFG["split_crowd"]
    for lab, k in ((f"fewer than {lo} contracts at their bid", (f.crowd_seen < lo).to_numpy()), (f"{lo} to {hi}", f.crowd_seen.between(lo, hi).to_numpy()), (f"more than {hi}", (f.crowd_seen > hi).to_numpy())):
        say(f"  {lab}: {fig(net, k)}; Bitcoin {fig(f.btc_net.to_numpy(), k)}")
    yrs = (stop - start) / 288 / 365.25
    t = accounts(f, paths, picks, yrs)
    pc = CFG["account"] / 100
    say(f"\nMONEY, {CFG['account']} dollars lying ready, {CFG['places']} stakes of {CFG['stake']}: a year {t.dollars.mean():.0f} dollars = {t.dollars.mean() / pc:.1f}% (nine of ten draws {t.dollars.quantile(.05) / pc:.1f} to {t.dollars.quantile(.95) / pc:.1f}%), fills {t.fills.mean():.0f} and events {t.events.mean():.0f} a year; "
        + ", ".join(f"{c[1:]} {t[c].mean() / pc:.1f}%" for c in t if c.startswith("y")))
    say(f"the same money in three-month bills: {bills:.1f}% a year; not added above")
    say(f"largest loss {t.loss.median():.1%} (one draw in twenty over {t.loss.quantile(.95):.1%}, worst {t.loss.max():.1%}); worst event {t.worst_event.median() / pc:.1f}% of the account (one in twenty {t.worst_event.quantile(.05) / pc:.1f}%); most places taken at once {t.most.median():.0f} (in {(t.most >= CFG['places'] / 2).mean():.0%} of the draws at least half)")
    deep = np.array([p.min() for p in paths])
    big = f[f.in_hour >= CFG["places"]].groupby("hour").agg(net=("net", "mean"), n=("net", "size"))
    say(f"a single fill: worst {net.min():.0%}, one in 100 {np.quantile(net, .01):.0%}, deepest close while held {deep.min():.0%}; middle fill {np.median(net):.2%}")
    if len(big):
        w = big.net.idxmin()
        say(f"hours with 25 and more fills in the market {len(big)}, mean of the worst of them {big.net.min():.1%} ({when(w)}, {int(big.n[w])} fills): with half the account in it {big.net.min() * 50:.1f}% of the account, with all 25 places {big.net.min() * 100:.1f}%; another 40% down: -20% and -40%; one coin to zero: -4%")
    top = np.argsort(-s["a"])[:5]
    low = np.argsort(s["a"])[:5]
    ev0 = f.groupby("event").hour.min()
    for lab, k in (("five best", top), ("five worst", low)):
        say(f"  {lab} events: " + "; ".join(f"{when(ev0[i])[:10]} {s['a'][i] / max(s['q'][i], 1):.1%} (met in {s['q'][i] / D:.0%})" for i in k))
    return {"passed": all(ok.values()), "mean": s["mean"], "range": s["range"], "without_best": s["without_best"], "btc": s["btc"], "lines": {str(k): bool(v) for k, v in ok.items()}}


def main() -> None:
    a = sys.argv[1:]
    if a == ["extra"]:
        return build_extra()
    if a == ["sums"]:
        return print("\n".join(f"{v}  {k}" for k, v in checksums().items()))
    if len(a) < 2 or a[0] not in ("count", "run") or a[1] not in ("1", "2") or len(a) != (3 if a[0] == "run" else 2):
        raise SystemExit(__doc__)
    half = int(a[1])
    start, stop = (at(x) for x in CFG["halves"][half])
    lines = [f"crypto-r10, half {half}: {when(start)} to {when(stop)}"]
    note, saved = NOTES / f"crypto-r10_look{half}.txt", OUT / f"look{half}.json"
    if a[0] == "run":
        if note.exists() or saved.exists():
            raise SystemExit("this half has been run: it runs once")
        if half == 2 and not (OUT / "look1.json").exists():
            raise SystemExit("the first half comes first")
        if half == 2 and not json.loads((OUT / "look1.json").read_text())["passed"]:
            raise SystemExit("the first half did not pass: the second stays closed")
        ran = {"commit": frozen(a[2]), "inputs": checksums()}
        if half == 2:
            same(json.loads((OUT / "look1.json").read_text()), ran)
        lines.append(f"released commit {ran['commit']}")
        lines += [f"input {k} sha256 {v}" for k, v in ran["inputs"].items()]
    w = world(stop)
    f, no, may, hours = gather(w, start, stop)
    f = add_sales(f, w, stop)
    picks = lots(f, may, start, CFG["draws"], CFG["seed"] + half)
    describe(f, no, may, hours, picks, w, lines.append)
    if a[0] == "count":
        names = np.array(w["names"])
        deep = f[f.fall <= -CFG["look_at_fall"]]
        lines.append(f"fall of {CFG['look_at_fall']:.0%} and more by the close of the fill bar (hole or unit?): " + "; ".join(f"{names[r.coin].split('/')[0]} {when(r.bar)} {r.fall:.0%}" for r in deep.itertuples()))
        odd = f[(f.late > 12) | f.ended]
        lines.append("sale more than an hour late, or none: " + "; ".join(f"{names[r.coin].split('/')[0]} {when(r.bar)} {'ended' if r.ended else str(r.late) + ' bars'}" for r in odd.itertuples()))
        (NOTES / f"crypto-r10_count{half}.txt").write_text("\n".join(lines) + "\n")
        return print("\n".join(lines))
    f, paths = results(f, w)
    out = report(f, paths, picks, start, stop, bill_rate(half), lines.append)
    f.assign(name=np.array(w["names"])[f.coin]).to_parquet(OUT / f"look{half}.parquet", index=False)
    note.write_text("\n".join(lines) + "\n")
    saved.write_text(json.dumps(out | ran))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
