# ruff: noqa: E501, B905
"""cr_low_bid_later: the unchanged low bid of crypto-r10 on 2025 and 2026, read from the raw five-minute files.

    python r10_later.py proof     2023 and 2024 again: every fill against the look, figures, whole report
    python r10_later.py first     names, holes, standstills, jumps: names and dates only (needs freeze and read row)
    python r10_later.py read      once (needs both, and the file filled by the head after `first`)

Plan: docs/research/next-level/prereg/cr_low_bid_later.md. A file dated 2025 or later is opened only through `Raw`, and
only after `gate` found the plan frozen, plan, settings, program and tests byte for byte those of the frozen commit, and
the row of the read in locked_reads.csv. Fill, lot, sale and cost are the functions of r10_look.py."""
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import r10_after as after
import r10_look as r
import yaml

ROOT, STORE = r.ROOT, r.STORE
SET_FILE = "config/research/cr_low_bid_later.yaml"
SET = yaml.safe_load((ROOT / SET_FILE).read_text())
ID = "cr_low_bid_later"
PLAN = f"docs/research/next-level/prereg/{ID}.md"
FROZEN = [PLAN, SET_FILE, "config/research/cr_low_bid.yaml", "config/research/crypto_base.yaml"] + [
    f"scripts/research/center/crypto/{x}.py" for x in ("r10_later", "test_r10_later", "r10_look", "r10_after")]
MENDABLE = [f for f in FROZEN if f.endswith("r10_later.py")]                # this program and its tests, see `repair`
LOCKED = "2025-01"
UM = STORE / "ext/crypto_archive/raw/data/futures/um/monthly"
OUT = STORE / "nl_results/center/crypto/r10_later"
RESULT = ROOT / f"docs/research/next-level/results/{ID}"
FIELDS = r.FIELDS
STAKE, ACC, COST = r.CFG["stake"], r.CFG["account"], r.CFG["cost"]
WORDS = ("AGAINST", "NOT SHOWN", "WORTH WATCHING", "CONFIRMED")          # lowest first


class Refused(SystemExit):
    """Nothing was opened."""


# ------------------------------------------------------------------ the door
def gate() -> dict:
    """Frozen plan, equal files, row of the read. Returns the commit and the hash of the plan."""
    sys.path.insert(0, str(ROOT / "scripts"))
    from nl.bench import prereg

    if os.environ.get("QUANTDESK_NL_ROOT"):
        raise Refused("QUANTDESK_NL_ROOT is set: the freeze and the reads must be those of this folder")
    try:
        pre, row = prereg.require_frozen(ID)
    except prereg.PreregError as e:
        raise Refused(f"not frozen: {e}") from e
    mend = repair()
    commit = equal(row["commit"], [f for f in FROZEN if not mend or f not in MENDABLE])
    if mend:
        mend["commit"] = equal(mend["commit"], MENDABLE)
    want = ":".join((SET["periods"]["read"][0], "2026-11-30"))
    rows = [x for x in prereg.locked_reads(ID) if x["hash"] == pre.sha256 and x["period"] == want and x["kind"] == "locked"]
    if not rows:
        raise Refused(f"no row of this read ({want}) in locked_reads.csv")
    return {"commit": commit, "plan": pre.sha256, "ordered": rows[-1]["timestamp"], "reader": rows[-1]["reader"], "repair": mend}


def equal(commit: str, files: list[str]) -> str:
    """`files` are byte for byte those of the commit; else stop."""
    keep, r.FROZEN = r.FROZEN, files
    try:
        return r.frozen(commit)
    finally:
        r.FROZEN = keep


def repair() -> dict | None:
    """A fault that stopped the program before any figure was printed: the head names in results/<id>/repair.yaml the fault, the
    change and the commit of the mended program. Only this program and its tests may differ from the freeze, and only while
    there is no result."""
    p = RESULT / "repair.yaml"
    if not p.exists():
        return None
    x = yaml.safe_load(p.read_text())
    if (RESULT / "read.txt").exists() or (OUT / "read_result.json").exists():
        raise Refused("a figure has been printed: nothing is mended any more")
    if any(not str(x.get(k) or "").strip() for k in ("fault", "change", "commit")):
        raise Refused("repair.yaml must name fault, change and commit")
    if committed(str(p.relative_to(ROOT))) != p.read_bytes():
        raise Refused("repair.yaml is not committed as it lies here")
    return {k: str(x[k]) for k in ("fault", "change", "commit")}


class Raw:
    """The only way to a raw file. `permit` is what `gate` returned; without it files from January 2025 on stay shut."""

    def __init__(self, permit: dict | None = None, root: Path = UM):
        self.permit, self.root = permit, root

    def months(self, symbol: str, kind: str, first: str, last: str) -> list[Path]:
        d = self.root / ("fundingRate" if kind == "funding" else "klines") / symbol / ("" if kind == "funding" else kind)
        got = [(m.group(1), f) for f in sorted(d.glob("*.zip")) if (m := re.search(r"-(\d{4}-\d{2})\.zip$", f.name))]
        return [f for m, f in got if first <= m <= last]

    def read(self, f: Path, use: list[int], names: list[str]) -> pd.DataFrame:
        month = re.search(r"-(\d{4}-\d{2})\.zip$", f.name).group(1)
        if month >= LOCKED and self.permit is None:
            raise Refused(f"{f.name} belongs to a closed year")
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        t = pd.read_csv(io.BytesIO(raw), header=None, skiprows=0 if raw[:1].isdigit() else 1, usecols=use)
        t.columns = names
        for x in ("start", "at"):
            if x in t:
                t[x] = in_month(t[x], month, f.name)
        return t


def in_month(t: pd.Series, month: str, name: str) -> pd.Series:
    """Times in milliseconds; microseconds are turned. A file whose times do not lie in its month stops the program."""
    t = t.astype(np.int64)
    if len(t) and t.min() > 10**14:
        t = t // 1000
    a = pd.Timestamp(month + "-01")
    lo, hi = int(a.value // 10**6), int((a + pd.DateOffset(months=1)).value // 10**6)
    if len(t) and (t.min() < lo or t.max() >= hi + 60_000):
        raise SystemExit(f"{name}: the times do not lie in its month")
    return t


def sha(p: Path) -> str:
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


# ------------------------------------------------------------------ what is a coin
def names(first: str, last: str) -> tuple[list[str], pd.DataFrame]:
    """Symbols kept, and the whole list with the reason for each that is out. By the archive's exclusion list of 25 December
    2026 and the desk's list of products that are no coins; `first`, `last`: months in which the contract must have had a file."""
    u, n = SET["universe"], SET["not_a_coin"]
    if sha(STORE / u["file"]) != u["sha256"] or sha(ROOT / n["file"]) != n["sha256"]:
        raise Refused("an exclusion list is not the one named in the settings")
    t = pd.read_csv(STORE / u["file"], keep_default_na=False)
    no = set(yaml.safe_load((ROOT / n["file"]).read_text())["identity"]["not_a_coin"])
    return listed(t, no, first, last)


def listed(t: pd.DataFrame, no: set, first: str, last: str) -> tuple[list[str], pd.DataFrame]:
    t = t[t.market == "um"]
    there = (t["first"] != "") & (t["first"] <= last) & (t["last"].str[:7] >= first)
    t = t[there | ((t["first"] == "") & (t.excluded != ""))].copy()          # the archive's plan gives no dates for what it excluded
    t["why"] = np.where(t.excluded != "", t.excluded, np.where(t.base.isin(no), "index, basket or stable", ""))
    return sorted(t[t.why == ""].symbol), t[["symbol", "first", "last", "why"]].sort_values("symbol").reset_index(drop=True)


# ------------------------------------------------------------------ tables from raw files
def grid(t: pd.DataFrame, base: pd.Timestamp, size: int) -> dict:
    """One contract on the grid of five minutes that begins at `base`. A bar without dollars is no bar."""
    k = (t.start.to_numpy() - int(base.value // 10**6)) / 300_000
    if (k != np.floor(k)).any():
        raise SystemExit("a bar off the grid of five minutes")
    ok = (k >= 0) & (k < size) & (t.quote.to_numpy() > 0)
    out = {x: np.full(size, np.nan, np.float32) for x in FIELDS}
    out["quote"][:] = 0
    k = k[ok].astype(int)
    for x in FIELDS:
        out[x][k] = t[x].to_numpy()[ok]
    return out


def without_copy(c: dict, plain: dict) -> dict:
    """An ended contract's second file (...SETTLED) holds the bars of the plain one: equal bars are taken out."""
    same = (c["quote"] > 0) & (c["quote"] == plain["quote"])
    for x in FIELDS:
        c[x][same] = 0 if x == "quote" else np.nan
    return c


def pieces(quote: np.ndarray, cuts: list[int], silent: int) -> list[tuple[int, int]]:
    """First and last bar of each contract under one symbol: a silence longer than `silent` bars or a cut starts a new one."""
    live = np.flatnonzero(quote > 0)
    if not len(live):
        return []
    new = np.r_[True, np.diff(live) > silent]
    for x in cuts:
        k = np.searchsorted(live, x)
        if 0 < k < len(live):
            new[k] = True
    at = np.flatnonzero(new)
    return [(int(live[a]), int(live[b - 1])) for a, b in zip(at, np.r_[at[1:], len(live)])]


def build(raw: Raw, tag: str, say=print) -> dict:
    """Tables of all symbols of the period, once, into the store. Returns what `world` needs."""
    a, b = (pd.Timestamp(x) for x in SET["periods"][tag])
    base, where = a - pd.Timedelta(days=SET["warm_days"]), OUT / tag
    size = int((b - base) / r.BAR)
    keep, _ = names(f"{base:%Y-%m}", f"{b - r.BAR:%Y-%m}")
    done = where / "done.json"
    if not done.exists():
        where.mkdir(parents=True, exist_ok=True)
        tab = {x: np.lib.format.open_memmap(where / f"{x}.npy", mode="w+", dtype=np.float32, shape=(len(keep), size)) for x in FIELDS}
        for i, s in enumerate(keep):
            fs = raw.months(s, "5m", f"{base:%Y-%m}", f"{b - r.BAR:%Y-%m}")
            t = pd.concat([raw.read(f, [0, 1, 2, 3, 4, 7], ["start", *FIELDS]) for f in fs]).drop_duplicates("start") if fs else pd.DataFrame(columns=["start", *FIELDS], dtype=float)
            for x, y in grid(t, base, size).items():
                tab[x][i] = y
            if i % 100 == 0:
                say(f"  {i} of {len(keep)} symbols", flush=True)
        for i, s in enumerate(keep):
            plain = re.sub(r"(SETTLED)+$", "", s)
            if plain != s and plain in keep:
                j = keep.index(plain)
                for x, y in without_copy({x: np.array(tab[x][i]) for x in FIELDS}, {"quote": np.array(tab["quote"][j])}).items():
                    tab[x][i] = y
        for x in tab.values():
            x.flush()
        done.write_text(json.dumps(keep))
    if json.loads(done.read_text()) != keep:
        raise SystemExit("the stored tables hold other symbols")
    return {"where": where, "symbols": keep, "base": base, "size": size, "start": int((a - base) / r.BAR), "stop": size}


def standstill(live: np.ndarray) -> np.ndarray:
    """Two or more bars in a row without a Bitcoin trade."""
    off = ~live
    return off & (np.r_[False, off[:-1]] | np.r_[off[1:], False])


def world(t: dict, cuts: list[dict], struck: list[str]) -> dict:
    """What the functions of the look need. From here on bar 0 is `base`."""
    r.ZERO = t["base"]
    tab = {x: np.load(t["where"] / f"{x}.npy", mmap_mode="r") for x in FIELDS}
    rows = []
    for i, s in enumerate(t["symbols"]):
        if s in struck:
            continue
        at = [int((pd.Timestamp(c["back"]) - t["base"]) / r.BAR) for c in cuts if c["symbol"] == s]
        rows += [(f"{s}/{k}", i, a, b) for k, (a, b) in enumerate(pieces(np.array(tab["quote"][i]), at, SET["silent_days"] * 288))]
    return of_rows(rows, tab)


def of_rows(rows: list[tuple], tab: dict) -> dict:
    btc = next(k for k, x in enumerate(rows) if x[0].split("/")[0] == "BTCUSDT")
    keep: dict = {}

    def bars(k: int) -> tuple[dict, None]:
        if k in keep:
            return keep[k]
        _, i, a, b = rows[k]
        c = {}
        for x in FIELDS:
            v = np.array(tab[x][i])
            v[:a], v[b + 1 :] = (0, 0) if x == "quote" else (np.nan, np.nan)
            c[x] = v
        if k == btc:
            keep[k] = (c, None)
        return c, None

    return {"names": [x[0] for x in rows], "bars": bars, "btc": btc, "still": standstill(np.array(tab["quote"][rows[btc][1]]) > 0), "funding": lambda i, b, s: 0.0}


# ------------------------------------------------------------------ first step: names and dates only
def unit_jumps(c: dict, fold: float, pause: int, tens: float) -> list[int]:
    """Bars at which the price may be in a new unit: first price after a pause more than `fold` times away, or a step of a
    power of ten without one. Neither size nor direction leaves this function."""
    live = np.flatnonzero(c["quote"] > 0)
    if len(live) < 2:
        return []
    q = np.abs(np.log10(c["open"][live[1:]].astype(float) / c["close"][live[:-1]].astype(float)))
    gap = np.diff(live) - 1
    near = (q > 0.9) & (np.abs(q - np.rint(q)) < np.log10(1 + tens))
    return [int(x) for x in live[1:][((gap >= pause) & (q > np.log10(fold))) | near]]


def pauses(quote: np.ndarray, least: int, silent: int) -> list[tuple[int, int]]:
    """First bar without and first bar with a trade again, for every silence of `least` bars up to the one that ends a contract."""
    live = np.flatnonzero(quote > 0)
    d = np.diff(live)
    return [(int(live[k] + 1), int(live[k + 1])) for k in np.flatnonzero((d > least) & (d <= silent))]


def hole_days(hourly: np.ndarray, fine: np.ndarray) -> list[int]:
    """Days (24 hours, 288 bars) with an hour that traded in the hourly file and has no five-minute bar with a trade."""
    return sorted(set((np.flatnonzero(hourly & ~fine.reshape(-1, r.HOUR).any(1)) // 24).tolist()))


def runs(x: np.ndarray) -> list[tuple[int, int]]:
    k = np.flatnonzero(np.diff(np.r_[False, x, False].astype(int)))
    return list(zip(k[::2].tolist(), (k[1::2] - 1).tolist()))


def first_step(raw: Raw, tag: str, say) -> dict:
    """Prints names and dates. Returns what the read asks for: names in, places where a cut is allowed, checksums."""
    t = build(raw, tag)
    b = pd.Timestamp(SET["periods"][tag][1])
    _, every = names(f"{t['base']:%Y-%m}", f"{b - r.BAR:%Y-%m}")
    say(f"exclusion list {SET['universe']['file']} sha256 {SET['universe']['sha256']}; products that are no coins: {SET['not_a_coin']['file']} sha256 {SET['not_a_coin']['sha256']}")
    say(f"IN ({(every.why == '').sum()}): " + " ".join(every[every.why == ""].symbol))
    for w, x in every[every.why != ""].groupby("why"):
        say(f"OUT, {w} ({len(x)}): " + " ".join(x.symbol))
    r.ZERO = t["base"]
    tab = {x: np.load(t["where"] / f"{x}.npy", mmap_mode="r") for x in FIELDS}
    btc = np.array(tab["quote"][t["symbols"].index("BTCUSDT")]) > 0
    live = np.zeros(t["size"], int)
    alive = np.zeros(t["size"], int)
    jumps, holes, none, rest = [], [], [], []
    for i, s in enumerate(t["symbols"]):
        c = {x: np.array(tab[x][i]) for x in ("open", "close", "quote")}
        on = c["quote"] > 0
        for p, q in pieces(c["quote"], [], SET["silent_days"] * 288):
            alive[p : q + 1] += 1
        live += on
        cut = [q for q in pieces(c["quote"], [], SET["silent_days"] * 288)]
        starts = {p for p, _ in cut}
        jumps += [f"{s} {r.when(x)}" for x in unit_jumps(c, SET["jump"]["fold"], SET["jump"]["pause_bars"], SET["tens"]) if x not in starts]
        rest += [(s, p, q) for p, q in pauses(c["quote"], SET["jump"]["pause_bars"], SET["silent_days"] * 288) if btc[p:q].any()]
        fs = raw.months(s, "1h", f"{t['base']:%Y-%m}", f"{b - r.BAR:%Y-%m}")
        if fs:
            h = pd.concat([raw.read(f, [0, 7], ["start", "quote"]) for f in fs]).drop_duplicates("start")
            k = ((h.start.to_numpy() - int(t["base"].value // 10**6)) // 3_600_000)[h.quote.to_numpy() > 0]
            hourly = np.zeros(t["size"] // 12, bool)
            hourly[k[(k >= 0) & (k < len(hourly))]] = True
            plain = re.sub(r"(SETTLED)+$", "", s)
            fine = on if plain == s or plain not in t["symbols"] else on | (np.array(tab["quote"][t["symbols"].index(plain)]) > 0)
            d = hole_days(hourly, fine)
            if d:
                holes.append(f"{s}: " + ", ".join(f"{t['base'] + pd.Timedelta(days=x):%Y-%m-%d}" for x in d))
        elif on.any():
            none.append(s)
    say(f"HOLES, hourly bars with trades but no five-minute bar ({len(holes)} contracts): " + ("; ".join(holes) or "none"))
    say(f"no hourly file at all: {' '.join(none) or 'none'}")
    say("STANDSTILL, two bars and more without a Bitcoin trade: " + ("; ".join(f"{r.when(p)} to {r.when(q + 1)}" for p, q in runs(standstill(btc))) or "none"))
    say("more than half of the living contracts without a trade: " + ("; ".join(f"{r.when(p)} to {r.when(q + 1)}" for p, q in runs(live < alive / 2)) or "none"))
    say(f"JUMPS beyond threefold after a pause of an hour, or of a power of ten; contract and first bar after it, not the move ({len(jumps)}): " + ("; ".join(jumps) or "none"))
    say(f"PAUSES of a single contract of more than an hour up to five days while Bitcoin traded, first bar without and first with a trade ({len(rest)}): " + ("; ".join(f"{s} {r.when(p)} to {r.when(q)}" for s, p, q in rest) or "none"))
    return {"in": t["symbols"], "places": sorted({*jumps, *(f"{s} {r.when(q)}" for s, _, q in rest)}), "tables": {x: sha(t["where"] / f"{x}.npy") for x in FIELDS}}


def allowed(x: dict, first: dict) -> None:
    """The head's file may only name what the first step named."""
    odd = [f"{c.get('symbol')} {c.get('back')}" for c in x["units"] if f"{c.get('symbol')} {pd.Timestamp(c['back']):%Y-%m-%d %H:%M}" not in first["places"]]
    odd += [str(n) for n in x["not_coins"] if n not in first["in"]]
    if odd:
        raise Refused(f"not named by the first step: {odd}")


# ------------------------------------------------------------------ the money of a form
def funding_of(raw: Raw, f: pd.DataFrame, w: dict, tag: str) -> tuple[np.ndarray, np.ndarray]:
    """What a long gets (+) or pays (-) at the stamps while it holds, share of the stake: resting bid (stamps from the end of
    the fill bar to the sale) and next open (stamps after its purchase). Rate x last close before the stamp / price paid."""
    a, b = (pd.Timestamp(x) for x in SET["periods"][tag])
    bid, nxt = np.zeros(len(f)), np.zeros(len(f))
    f["funding_file"] = True
    for i, g in f.groupby("coin"):
        s = w["names"][i].split("/")[0]
        fs = raw.months(s, "funding", f"{a:%Y-%m}", f"{b - r.BAR:%Y-%m}")
        have = {x.stem[-7:] for x in fs}
        f.loc[g.index, "funding_file"] = [f"{r.ZERO + int(q) * r.BAR:%Y-%m}" in have for q in g.sale]
        if not fs:
            continue
        t = pd.concat([raw.read(x, [0, 2], ["at", "rate"]) for x in fs])
        k = (np.rint(t["at"].to_numpy() / 3_600_000) * 12 - int(r.ZERO.value // 10**6) // 300_000).astype(int)
        close = after_close(w["bars"](i)[0])
        for q in g.itertuples():
            x, y = held(k, t["rate"].to_numpy(float), close, q.bar, q.sale)
            bid[q.Index], nxt[q.Index] = -x / q.bid, -y / q.next_open
    return bid, nxt


def after_close(c: dict) -> np.ndarray:
    return pd.Series(np.where(c["quote"] > 0, c["close"], np.nan)).ffill().to_numpy(float)


def held(stamp: np.ndarray, rate: np.ndarray, close: np.ndarray, bar: int, sale: int) -> tuple[float, float]:
    """Sum of rate x price at the stamps while held: from the end of the fill bar on, and strictly after it."""
    on = (stamp >= bar + 1) & (stamp <= sale)
    v = rate[on] * close[stamp[on] - 1]
    return float(np.nansum(v)), float(np.nansum(v[stamp[on] > bar + 1]))


def losses(f: pd.DataFrame, w: dict, picks: list, col: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """For each lot: largest loss in dollars at closes, at the lows of the bars, and at closes as a share of the peak."""
    bars, close, low = [], [], []
    paid = (f.bid if col == "net" else f.next_open).to_numpy()
    first = (f.bar if col == "net" else f.bar + 1).to_numpy()
    net = f[col].to_numpy()
    for i, g in f.groupby("coin", sort=False):
        c = w["bars"](i)[0]
        cl = after_close(c)
        lo = np.where(c["quote"] > 0, c["low"], cl)
        for q in g.itertuples():
            if not np.isfinite(paid[q.Index]):                              # nothing could be bought
                bars.append((q.Index, np.array([q.sale])))
                close.append(np.zeros(1))
                low.append(np.zeros(1))
                continue
            k = np.arange(first[q.Index], q.sale)
            bars.append((q.Index, np.r_[k, q.sale]))
            close.append(np.r_[cl[k] / paid[q.Index] - 1 - f.cost[q.Index], net[q.Index]])
            low.append(np.r_[lo[k] / paid[q.Index] - 1 - f.cost[q.Index], net[q.Index]])
    order = np.argsort([x[0] for x in bars])
    bars, close, low = [bars[j][1] for j in order], [close[j] for j in order], [low[j] for j in order]
    every = np.unique(np.concatenate(bars))
    at = [np.searchsorted(every, x) for x in bars]
    out = np.zeros((3, len(picks)))
    for d, p in enumerate(picks):
        if not len(p):
            continue
        idx = np.concatenate([at[i] for i in p])
        step = np.concatenate([np.diff(np.r_[0.0, close[i]]) for i in p])
        path = np.cumsum(np.bincount(idx, step, len(every)))
        deep = path + np.bincount(idx, np.concatenate([low[i] - close[i] for i in p]), len(every))
        top = np.maximum(np.maximum.accumulate(path), 0)
        out[0, d], out[1, d] = STAKE * (top - path).max(), STAKE * (np.maximum(np.r_[0, top[:-1]], 0) - deep).max()
        out[2, d] = (STAKE * (top - path) / (ACC + STAKE * top)).max()
    return out[0], out[1], out[2]


def evaluate(f: pd.DataFrame, may: np.ndarray, start: int, days: int, bills: float, col: str, w: dict, seed: int, lower: float) -> dict:
    """All six lines, both lower ends and the word for one form (`col`: net or next_net). `f`: fills with sale, other_net."""
    f = f.reset_index(drop=True)
    if not len(f):
        return {"word": "NOT SHOWN", "why": "no fill", "n": 0, "crowd": 0, "lines": {}}
    f["event"] = r.events(f.hour.to_numpy())
    picks = r.lots(f, may, start, r.CFG["draws"], seed)
    n, ev = int(f.event.max()) + 1, f.event.to_numpy()
    net, oth = f[col].to_numpy(), f.other_net.to_numpy()
    a, q = r.per_event(net, ev, picks, n)
    o, _ = r.per_event(oth, ev, picks, n)
    b, _ = r.per_event(f.btc_net.to_numpy(), ev, picks, n)
    count = np.bincount(np.concatenate(picks), minlength=len(f)) / len(picks)
    usd, ousd = STAKE * np.bincount(ev, count * net, n), STAKE * np.bincount(ev, count * oth, n)
    crowd = pd.Series(f.in_hour.to_numpy() > r.CFG["crowd"]).groupby(ev).any().to_numpy()
    first, last = f.groupby("event").hour.min().to_numpy(), f.groupby("event").hour.max().to_numpy()
    joined = np.cumsum(np.r_[0, first[1:] - last[:-1] > SET["join_days"] * 288])
    A, Q, U = (np.bincount(joined, x) for x in (a, q, usd))
    m = np.random.default_rng(SET["seed"]).multinomial(len(A), np.full(len(A), 1 / len(A)), 5000)
    lows = float(np.quantile((m @ A) / np.maximum(m @ Q, 1e-12), lower)), float(np.quantile(m @ U, lower))
    ups = float(np.quantile((m @ A) / np.maximum(m @ Q, 1e-12), 1 - lower)), float(np.quantile(m @ U, 1 - lower))
    loss = losses(f, w, picks, col)
    s, L = {"mean": r.figure(a, q), "others": r.figure(o, q), "btc": r.figure(b, q), "dollars": float(usd.sum()), "others_dollars": float(ousd.sum())}, SET["lines"]
    s |= {"crowd_episodes": len(set(joined[crowd].tolist())), "idle": float((count * (f.others < SET["at_least_others"])).sum() / count.sum())}
    s |= {"without_best": r.without_best(a, q, L["best_events"]), "without_crowd": float(usd.sum() - np.sort(usd[crowd])[::-1][: L["best_crowd_events"]].sum()),
          "bills": bills / 100 * ACC * days / 365.25, "loss": float(np.median(loss[0])) / ACC, "low": lows, "up": ups, "crowd": int(crowd.sum()), "events": n, "met": float(q.sum() / len(picks)), "episodes": len(A)}
    ok = {1: s["mean"] >= L["event_mean"], 2: s["without_best"] > 0, 3: s["mean"] > s["others"] and s["dollars"] > s["others_dollars"], 4: s["dollars"] > s["bills"],
          5: s["without_crowd"] > 0, 6: s["loss"] < L["largest_loss"]}
    return s | {"lines": ok, "word": word(s, ok, col), "n": len(f), "fill": float((count * net).sum() / count.sum()), "f": f, "picks": picks, "count": count, "usd": usd, "crowd_mask": crowd, "first": first, "loss_all": loss}


def word(s: dict, ok: dict, col: str) -> str:
    if s["mean"] <= 0 or s["dollars"] <= 0:
        return "AGAINST"
    if not all(ok.values()):
        return "NOT SHOWN"
    if col == "net" and min(s["low"]) > 0 and s["crowd"] >= SET["crowd_events"] and s["crowd_episodes"] >= SET["crowd_episodes"]:
        return "CONFIRMED"
    return "WORTH WATCHING"


def lowest(words: list[str]) -> str:
    return min(words, key=WORDS.index)


def follows(bid: str, nxt: str) -> str:
    """Section 3 of the plan."""
    a, b = (WORDS.index(x) >= WORDS.index("WORTH WATCHING") for x in (bid, nxt))
    return {(True, True): "the headline's word stands; the money does not hang on the queue",
            (True, False): "the money lies in the price inside the bar: no depot and no Passed before single trades of the crowd events of 2025 and 2026",
            (False, True): "not confirmed; the form without a resting order may only be written down, frozen, and watched on days to come; no Passed, no depot",
            (False, False): "closed; nothing else is tried on these years"}[a, b]


def daily(f: pd.DataFrame, picks: list, x: np.ndarray, start: int, days: int) -> np.ndarray:
    """Lot x day: result booked on the day of the sale, share of the 25,000."""
    day = (f.sale.to_numpy() - start) // 288
    return np.stack([np.bincount(day[p], x[p], days) for p in picks]) * STAKE / ACC


def sharpe(x: np.ndarray) -> np.ndarray:
    return x.mean(-1) / x.std(-1, ddof=1) * 365**0.5


def left_over(y: np.ndarray, z: np.ndarray) -> float:
    """Return a year of y beyond its share in z."""
    return float(365 * (y.mean() - np.cov(y, z)[0, 1] / z.var(ddof=1) * z.mean()))


def passed(v: dict, start: int, days: int, bills: float, btc: np.ndarray) -> tuple[list[str], dict]:
    """P2 to P4 of A17 on the middle of the lots; P1, P5 and P6 are not for a program."""
    f, p, day = v["f"], v["picks"], bills / 100 / 365
    net = f["net"].to_numpy()
    x, twice, oth = (daily(f, p, y, start, days) - day for y in (net, net - f.cost.to_numpy(), f.other_net.to_numpy()))
    b = btc - day
    s = {"sharpe": float(np.median(sharpe(x))), "twice": float(np.median(sharpe(twice))), "others": float(np.median(sharpe(oth))), "btc": float(sharpe(b)),
         "left_others": float(np.median([left_over(i, j) for i, j in zip(x, oth)])), "left_btc": float(np.median([left_over(i, b) for i in x]))}
    P, e = SET["passed"], SET["earlier_sharpe"]
    ok = {"P2": e is not None and s["sharpe"] > 0 and s["sharpe"] >= P["share_of_earlier"] * e, "P3": s["sharpe"] >= P["sharpe"] and s["twice"] >= P["sharpe_twice"],
          "P4": min(s["left_others"], s["left_btc"]) > 0 and s["sharpe"] >= max(s["others"], s["btc"])}
    said = [f"P2 Sharpe ratio above bills {s['sharpe']:.2f}, earlier {e}: {'met' if ok['P2'] else 'NOT met'}", f"P3 at least 0.75, at double cost {s['twice']:.2f} at least 0.5: {'met' if ok['P3'] else 'NOT met'}",
            f"P4 left over against the others {s['left_others']:.1%} a year, against Bitcoin held {s['left_btc']:.1%}; Sharpe ratios {s['others']:.2f} and {s['btc']:.2f}: {'met' if ok['P4'] else 'NOT met'}",
            "P1, P5 (no other exchange read) and P6 are judged by people"]
    return said, s | {"ok": ok, "series": x.mean(0) + day, "twice_series": twice.mean(0) + day}


# ------------------------------------------------------------------ one period from fills to words
def fills(t: dict, w: dict, raw: Raw, tag: str) -> tuple[pd.DataFrame, np.ndarray]:
    f, _, may, hours = r.gather(w, t["start"], t["stop"])
    if not len(f):
        return f, may
    f = r.add_sales(f, w, t["stop"])
    f, _ = r.results(f, w)
    f = after.others(w, f, may, hours, t["start"])
    f["next_open"] = [after.first_open(w["bars"](i)[0], b + 1, t["stop"]) for i, b in zip(f.coin, f.bar)]
    f["next_net"] = ((1 + f.gross) * f.bid / f.next_open - 1 - f.cost).fillna(0.0)      # no later trade: nothing to buy
    f["other_net"] = np.where(f.others >= SET["at_least_others"], f.other_close - f.cost, 0.0)
    f["arrival"] = [float(w["bars"](i)[0]["open"][h]) for i, h in zip(f.coin, f.hour)] / f.bid - 1
    f["name"] = np.array(w["names"])[f.coin]
    f["funding"], f["next_funding"] = funding_of(raw, f, w, tag)
    return f, may


def variants(f: pd.DataFrame) -> dict[str, np.ndarray]:
    """The fills that are left: all; without the crash of October 2025; without orders the exchange may have refused."""
    a, b = (int((pd.Timestamp(x) - r.ZERO) / r.BAR) for x in SET["crash"])
    return {"all": np.ones(len(f), bool), "without 10 and 11 October 2025": ~f.bar.between(a, b - 1).to_numpy(), "without orders whose price stood over 5% under the bid": ~(f.arrival < -SET["refused_under"]).to_numpy()}


def bill_rate(tag: str) -> float:
    t = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"])
    a, b = (pd.Timestamp(x) for x in SET["periods"][tag])
    x = t[(t.date >= a) & (t.date < b)].dropna(subset=["dtb3"])
    if len(x) < 200 or b - x.date.max() > pd.Timedelta(days=10):
        raise SystemExit("the yields of the bills do not reach to the end of the period")
    return float(x.dtb3.mean())


def judge(f: pd.DataFrame, may: np.ndarray, t: dict, w: dict, bills: float, say, seed: int) -> dict:
    """Everything that is printed after the fills are known."""
    start, days = t["start"], (t["stop"] - t["start"]) // 288
    yrs, got = days / 365.25, {}
    if not len(f):
        say("=== NOT SHOWN: the period holds no fill; the read has decided nothing")
        return {"words": {"bid": "NOT SHOWN", "next open": "NOT SHOWN"}, "lowest": "NOT SHOWN"}
    for form, col in (("bid", "net"), ("next open", "next_net")):
        for lab, k in variants(f).items():
            got[form, lab] = evaluate(f[k], may, start, days, bills, col, w, seed, SET["lower_end"]["bid" if col == "net" else "next_open"])
    v, low = got["bid", "all"], {form: lowest([got[form, x]["word"] for x in variants(f)]) for form in ("bid", "next open")}
    changed = [f"{x}: {got['bid', x]['word']}" for x in variants(f) if got["bid", x]["word"] != v["word"]]
    say(f"=== {v['word']}" + (f", BUT {'; '.join(changed)}: for whatever follows {low['bid']} counts" if changed else " (the same without 10 and 11 October 2025 and without orders the exchange may have refused)"))
    if v["crowd"] < SET["crowd_events"] or v["crowd_episodes"] < SET["crowd_episodes"]:
        say(f"too few crashes to judge: {v['crowd']} crowd events in {v['crowd_episodes']} separate episodes, {SET['crowd_events']} in {SET['crowd_episodes']} asked")
    say(f"second look, bought at the next bar: {got['next open', 'all']['word']}, lowest {low['next open']}; what follows: {follows(low['bid'], low['next open'])}")
    for (form, lab), x in got.items():
        if not x["n"]:
            say(f"\n{form}, {lab}: no fill")
            continue
        say(f"\n{form}, {lab}: {x['word']}; fills {x['n']}, events {x['events']} (one lot meets {x['met']:.0f}), crowd events {x['crowd']} in {x['crowd_episodes']} episodes; no yardstick for {x['idle']:.0%} of a lot's fills")
        say(f"  1 mean per event {x['mean']:.2%} (range {x['low'][0]:.2%} to {x['up'][0]:.2%}, events joined within seven days: {x['episodes']}); 2 without the five best {x['without_best']:.2%}; 3 the others {x['others']:.2%}, their dollars {x['others_dollars']:.0f}; Bitcoin {x['btc']:.2%}; per fill {x['fill']:.2%}")
        say(f"  4 dollars {x['dollars']:.0f} (range {x['low'][1]:.0f} to {x['up'][1]:.0f}) against bills {x['bills']:.0f}; 5 without the two best crowd events {x['without_crowd']:.0f}; 6 largest loss {x['loss']:.1%} of the starting money; lines held: " + ", ".join(f"{k} {'yes' if y else 'NO'}" for k, y in x["lines"].items()))
    f, picks, count = v["f"], v["picks"], v["count"]
    net = f.net.to_numpy()
    year, ev = r.years(f.bar), f.event.to_numpy()

    def fig(x: np.ndarray, k: np.ndarray) -> str:
        a, q = r.per_event(x, ev, [p[k[p]] for p in picks], len(v["usd"]))
        return "none" if not q.sum() else f"{r.figure(a, q):.2%} an event, {(count * x * k).sum() / (count * k).sum():.2%} a fill"

    every = np.ones(len(f), bool)
    say(f"\nMONEY, resting bid: {v['dollars'] / yrs:.0f} dollars a year = {v['dollars'] / yrs / ACC:.1%} of {ACC}; three-month bills {bills:.1f}%")
    lots = np.array([STAKE * net[p].sum() / yrs for p in picks])
    say(f"  nine of ten lots {np.quantile(lots, .05):.0f} to {np.quantile(lots, .95):.0f}; " + "; ".join(f"{y}: {fig(net, year == y)}, {STAKE * (count * net * (year == y)).sum():.0f} dollars" for y in np.unique(year)))
    say(f"  cost twice {fig(net - f.cost.to_numpy(), every)}; WITH FUNDING paid and received {fig(net + f.funding.to_numpy(), every)}, {STAKE * (count * (net + f.funding)).sum() / yrs:.0f} dollars a year; funding alone {STAKE * (count * f.funding).sum() / yrs:.0f}; fills in a month without a funding file {int((~f.funding_file).sum()) if 'funding_file' in f else 0}")
    n2 = f.next_net.to_numpy()
    say(f"  bought at the next bar {STAKE * (count * n2).sum() / yrs:.0f} dollars a year, cost twice {fig(n2 - f.cost.to_numpy(), every)}; with funding {fig(n2 + f.next_funding.to_numpy(), every)}, {STAKE * (count * (n2 + f.next_funding)).sum() / yrs:.0f}; 0.12% dearer, as in the single trades {fig(n2 - 0.0012, every)}")
    k = (f.others >= SET["at_least_others"]).to_numpy()
    say(f"  only fills that have a yardstick: rule {fig(net, k)}, next bar {fig(n2, k)}, the others {fig(f.other_net.to_numpy(), k)}")
    say(f"  before cost: bid to the close of the fill bar {fig(f.bar_close.to_numpy(), every)}; from there to the sale {fig(f.after_close.to_numpy(), every)}")
    for form in ("bid", "next open"):
        L = got[form, "all"]["loss_all"]
        say(f"LARGEST LOSS, {form}, per cent of the starting money: at closes {np.median(L[0]) / ACC:.1%} (one lot in twenty {np.quantile(L[0], .95) / ACC:.1%}, worst {L[0].max() / ACC:.1%}); at the lows of the bars {np.median(L[1]) / ACC:.1%} (worst {L[1].max() / ACC:.1%}); from the peak at closes {np.median(L[2]):.1%}")
    most = pd.Series(count * net, index=f.name).groupby(level=0).sum()
    times = pd.Series(count, index=f.name).groupby(level=0).sum()
    say(f"  a single contract: worst {most.idxmin().split('/')[0]} {STAKE * most.min():.0f} dollars on average, filled {times[most.idxmin()]:.1f} times a lot; ended contracts {int(f.ended.sum())} fills; sold later than asked {int((f.late > 0).sum())}, by more than an hour {int((f.late > 12).sum())}; most places at once {max_held(f, picks):.0f}")
    say(f"  price under the bid on arrival {int((f.arrival < 0).sum())} fills, over 5% {int((f.arrival < -SET['refused_under']).sum())} ({STAKE * (count * net * (f.arrival < -SET['refused_under'])).sum():.0f} dollars)")
    say("CROWD EVENTS (first bid, fills in the market, a lot's, mean a fill, dollars): " + "; ".join(f"{r.when(v['first'][i])} {int((ev == i).sum())} {count[ev == i].sum():.1f} {v['usd'][i] / STAKE / max(count[ev == i].sum(), 1e-9):.1%} {v['usd'][i]:.0f}" for i in np.flatnonzero(v["crowd_mask"])))
    top = np.sort(v["usd"][v["crowd_mask"]])[::-1]
    say("  dollars a year without the best, two, three: " + ", ".join(f"{(v['dollars'] - top[:k].sum()) / yrs:.0f}" for k in (1, 2, 3)))
    b = w["bars"](w["btc"])[0]
    c = after_close(b)[start - 1 : t["stop"] : 288]
    said, p = passed(v, start, days, bills, c[1:] / c[:-1] - 1)
    say("PASSED, conditions of A17: " + "; ".join(said))
    return {"words": {k[0] + ", " + k[1]: x["word"] for k, x in got.items()}, "lowest": low["bid"], "lowest_next": low["next open"], "lines": {str(k): bool(x) for k, x in v["lines"].items()},
            "mean": v["mean"], "low": v["low"], "dollars_a_year": v["dollars"] / yrs, "loss": v["loss"], "crowd": v["crowd"], "next_mean": got["next open", "all"]["mean"], "others": v["others"], "passed": {k: bool(x) for k, x in p["ok"].items()},
            "sharpe": p["sharpe"], "_series": (p["series"], p["twice_series"], bills / 100 / 365), "_f": f}


def max_held(f: pd.DataFrame, picks: list) -> float:
    b, s, out = f.bar.to_numpy(), f.sale.to_numpy(), []
    for p in picks:
        d = np.bincount(b[p], minlength=s.max() + 1) - np.bincount(s[p], minlength=s.max() + 1) if len(p) else np.zeros(1)
        out.append(np.cumsum(d).max())
    return float(np.median(out))


def proof() -> None:
    raw, lines = Raw(), []
    t = build(raw, "proof")
    w = world(t, [], [])
    f, may = fills(t, w, raw, "proof")
    old = pd.read_parquet(r.OUT / "look2.parquet")
    shift = int((t["base"] - pd.Timestamp("2020-01-01")) / r.BAR)
    mine = f.assign(symbol=f.name.str.split("/").str[0], bar=f.bar + shift, sale=f.sale + shift).set_index(["symbol", "bar"]).sort_index()
    his = old.assign(symbol=old.name.str.split("/").str[0]).set_index(["symbol", "bar"]).sort_index()
    lines.append(f"PROOF on 2023 and 2024 from the raw files: {len(mine)} fills, the look had {len(his)}; the same contracts and bars: {mine.index.equals(his.index)}")
    if mine.index.equals(his.index):
        lines.append("largest difference fill by fill: " + ", ".join(f"{c} {(mine[c] - his[c]).abs().max():.1e}" for c in ("net", "btc_net", "bid", "sale", "in_hour", "event", "cost")))
        a = yearly_funding(mine, his)
        lines.append(f"funding, sum of a fill here (rate x price at the stamp) against the sum of rates in the look: largest difference {a:.2%}")
    judge(f, may, t, w, bill_rate("proof"), lines.append, r.CFG["seed"] + 2)
    lines.append("\nTHE FIRST STEP, on 2023 and 2024:")
    first_step(raw, "proof", lines.append)
    (r.NOTES / "crypto-r10_later_proof.txt").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def yearly_funding(mine: pd.DataFrame, his: pd.DataFrame) -> float:
    return float((mine.funding - his.funding).abs().max())


def compare_tables(t: dict, first: dict) -> None:
    now = {x: sha(t["where"] / f"{x}.npy") for x in FIELDS}
    if now != first["tables"]:
        raise Refused("the stored tables are not those of the first step")


def committed(path: str) -> bytes:
    return subprocess.run(["git", "-C", str(ROOT), "show", f"HEAD:{path}"], check=True, capture_output=True).stdout


def head_filled() -> dict:
    """The one file that is filled after the first step; it must say who checked, and be committed as it lies here."""
    p = SET["after_first_step"]
    x = yaml.safe_load((ROOT / p).read_text())
    if not x.get("checked"):
        raise Refused(f"{p} is not filled: the first step comes first, then the head")
    if committed(p) != (ROOT / p).read_bytes():
        raise Refused(f"{p} is not committed as it lies here")
    return x


def main() -> None:
    what = sys.argv[1] if len(sys.argv) == 2 else ""
    if what == "proof":
        return proof()
    if what not in ("first", "read"):
        raise SystemExit(__doc__)
    permit = gate()
    raw = Raw(permit)
    lines = [f"{ID}, {what}: plan sha256 {permit['plan']}, commit {permit['commit']}, ordered {permit['ordered']}, reader: {permit['reader']}" + (f"; MENDED before any figure: {permit['repair']}" if permit["repair"] else "")]
    RESULT.mkdir(parents=True, exist_ok=True)
    note = RESULT / ("first_step.txt" if what == "first" else "read.txt")
    if note.exists() or (what == "read" and (OUT / "read_result.json").exists()):
        raise Refused(f"{note.name} is there: each step runs once")
    if what == "first":
        kept = first_step(raw, "read", lines.append)
        note.write_text("\n".join(lines) + "\n")
        (RESULT / "first_step.json").write_text(json.dumps(kept, indent=1))
        return print("\n".join(lines))
    if not (RESULT / "first_step.json").exists():
        raise Refused("the first step comes first")
    first = json.loads((RESULT / "first_step.json").read_text())
    x = head_filled()
    allowed(x, first)
    lines.append(f"{SET['after_first_step']} sha256 {sha(ROOT / SET['after_first_step'])}: checked {x['checked']}, units {x['units']}, struck {x['not_coins']}")
    t = build(raw, "read")
    compare_tables(t, first)
    lines += [f"table {k}.npy sha256 {v}" for k, v in first["tables"].items()]
    w = world(t, x["units"], x["not_coins"])
    lines.append(f"bills: meta/rates.csv sha256 {sha(STORE / 'meta/rates.csv')}")
    f, may = fills(t, w, raw, "read")
    out = judge(f, may, t, w, bill_rate("read"), lines.append, r.CFG["seed"] + 3)
    s = out.pop("_series", None)
    g = out.pop("_f", None)
    if s is not None:
        pd.DataFrame({"date": pd.date_range(SET["periods"]["read"][0], periods=len(s[0])), "net": s[0], "net_twice": s[1], "bills": s[2]}).to_parquet(OUT / "daily.parquet", index=False)
        g.to_parquet(OUT / "fills.parquet", index=False)
    note.write_text("\n".join(lines) + "\n")
    (OUT / "read_result.json").write_text(json.dumps(out | permit))
    print("\n".join(lines))


if __name__ == "__main__":
    main()
