"""The hours from 2025 on behind the stored tables: holes, jumps, the joined tables, and their
comparison with the panel that ``coin_neutral`` cut with other code.

Order, as the plan has it: the holes of the perpetuals are filled, then the rule for jumps runs on
the filled tables, on spot and on perpetuals. The inputs of the forecasts are built on the tables
without filled holes, as those of the first version were; the book reads the filled ones.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import v2_raw as raw
import v2_settings as v2
import wr_inputs as wi
from crypto_base import tables
from crypto_base.world import Bars, World

HOUR, DAY = raw.HOUR, raw.DAY
RUN_UP = 240                                  # stored hours looked at in front of the new ones
FILLED = (*raw.PRICES, "trades")
MARKETS = ("spot", "um")


def stored_until(market: str, name: str, stop: pd.Timestamp, hours: int | None = None
                 ) -> np.ndarray:
    """A stored table up to ``stop``; the last ``hours`` of it, or all."""
    n = int(tables.grid(market, 60).searchsorted(stop, side="right"))
    return wi.table(market, name)[:, 0 if hours is None else max(n - hours, 0):n]


# ------------------------------------------------------------------------------------- holes
def with_run_up(t: raw.Tables, name: str, fill: float) -> np.ndarray:
    old = stored_until(t.market, name, t.span.since, RUN_UP)
    out = np.full((len(t.coins), RUN_UP), fill, dtype=np.float32)
    out[:len(old), RUN_UP - old.shape[1]:] = old
    return np.hstack([out, t.data[name]])


def find_holes(new: dict[str, raw.Tables], least: int) -> pd.DataFrame:
    """Hours in which at least ``least`` perpetuals have no bar, though each traded before and
    trades again later and its coin trades on spot in that hour. One row for each contract and
    hour: rows of the tables, the spot coin, the ratio of the last common hour before."""
    um, spot = new["um"], new["spot"]
    on, on_spot = (np.nan_to_num(with_run_up(t, "trades", 0.0)) > 0 for t in (um, spot))
    ever = (np.nan_to_num(stored_until("um", "trades", um.span.since)) > 0).any(axis=1)
    before = np.maximum.accumulate(on, axis=1)
    before[:len(ever)] |= ever[:, None]
    later = np.maximum.accumulate(on[:, ::-1], axis=1)[:, ::-1]
    quiet = ~on & before & later
    asset, mates = spot.coins["asset"].to_numpy(), {}
    for i in np.flatnonzero(quiet[:, RUN_UP:].any(axis=1)):
        j = mates[i] = np.flatnonzero(asset == um.coins["asset"][i])
        quiet[i] &= on_spot[j].any(axis=0) if len(j) else False
    hours = np.flatnonzero(quiet.sum(axis=0) >= least)
    hours, out = hours[hours >= RUN_UP], []
    close, close_spot = with_run_up(um, "close", np.nan), with_run_up(spot, "close", np.nan)
    for i in np.flatnonzero(quiet[:, hours].any(axis=1)):
        for h in hours[quiet[i, hours]]:
            j = next(k for k in mates[i] if on_spot[k, h])
            both = np.flatnonzero(on[i, :h] & on_spot[j, :h])
            if len(both):
                k = both[-1]
                out.append((i, h - RUN_UP, j, float(close[i, k]) / float(close_spot[j, k])))
    return pd.DataFrame(out, columns=["contract", "hour", "mate", "ratio"])


def fill(um: dict[str, np.ndarray], spot: dict[str, np.ndarray], holes: pd.DataFrame, first: int = 0
         ) -> dict[str, np.ndarray]:
    """Copies of the prices, the trades and the half-spreads with the holes filled as in step 0 of
    the first plan. ``first``: the column of hour 0 of ``holes``."""
    out = {k: np.array(um[k]) for k in (*FILLED, "hs") if k in um}
    i, h, j = (holes[k].to_numpy(int) for k in ("contract", "hour", "mate"))
    h = h + first
    for k in raw.PRICES:
        out[k][i, h] = spot[k][j, h] * holes["ratio"].to_numpy()
    out["trades"][i, h] = 1
    if "hs" in out:
        for a, b in zip(i, h, strict=True):                  # hour by hour: the last known goes on
            out["hs"][a, b] = out["hs"][a, b - 1]
    return um | out


# ------------------------------------------------------------------------------------- jumps
def jumps_of(t: raw.Tables, bars: dict[str, np.ndarray], times: float, pause: int) -> list[dict]:
    """Every place where the first open after a bar lies more than ``times`` times away from its
    close, either way. After a pause of at least ``pause`` whole hours a new coin starts there."""
    old_on = np.nan_to_num(stored_until(t.market, "trades", t.span.since)) > 0
    old_close, grid, out = stored_until(t.market, "close", t.span.since), t.span.grid(60), []
    for i, name in enumerate(t.coins["coin"]):
        rows = np.flatnonzero(bars["trades"][i] > 0)
        if not len(rows):
            continue
        last, price = np.r_[-10**6, rows[:-1]], np.r_[np.nan, bars["close"][i, rows[:-1]]]
        if i < len(old_on) and old_on[i].any():
            k = int(np.flatnonzero(old_on[i])[-1])
            last[0], price[0] = k - old_on.shape[1], old_close[i, k]
        with np.errstate(invalid="ignore", divide="ignore"):
            ratio = bars["open"][i, rows].astype(float) / price
        far = (ratio > times) | (ratio < 1 / times)
        for k in np.flatnonzero(far):
            out.append({"market": t.market, "symbol": t.coins["symbol"][i], "coin": name,
                        "row": int(i), "hour": int(rows[k]), "back": str(grid[rows[k]]),
                        "hours_without_trade": int(rows[k] - last[k] - 1),
                        "ratio": float(ratio[k]),
                        "new_coin": bool(rows[k] - last[k] - 1 >= pause)})
    return out


def split(t: raw.Tables, jumps: list[dict], holes: pd.DataFrame | None = None) -> None:
    """The coin of a jump after a pause ends there and a new one begins. Its bars, and the holes
    that lie in them, go to a new row at the end of the tables."""
    for j in (j for j in jumps if j["new_coin"]):
        i, h = j["row"], j["hour"]
        taken = [raw.number(n) for n in t.coins["coin"] if n.split("/")[0] == j["symbol"]] or [0]
        asset, k = t.coins["asset"][i], len(t.coins)
        name = f"{j['symbol']}/{asset}/{max(taken) + 1}"
        row = {"market": t.market, "coin": name, "asset": asset, "symbol": j["symbol"],
               "first": j["back"]}
        t.coins.loc[k] = [row[c] for c in t.coins.columns]
        for key, x in t.data.items():
            none = np.nan if key in raw.PRICES else 0.0
            new = np.full((1, x.shape[1]), none, dtype=np.float32)
            new[0, h:] = x[i, h:]
            if key != "funding":
                x[i, h:] = none
            t.data[key] = np.vstack([x, new])
        if holes is not None:
            holes.loc[(holes["contract"] == i) & (holes["hour"] >= h), "contract"] = k
        for other in jumps:                                   # a later jump of the same coin
            if other["row"] == i and other["hour"] > h:
                other["row"], other["coin"] = k, name
        j["into"], j["into_row"] = name, k


def holes_and_jumps(new: dict[str, raw.Tables], cfg: dict, say=print
                    ) -> tuple[pd.DataFrame, list[dict]]:
    """Changes ``new``: holes found, then jumps cut. The holes themselves stay empty here."""
    r = cfg["read"]
    holes = find_holes(new, r["hole"]["least_contracts"])
    um = fill(new["um"].data, new["spot"].data, holes)
    say(f"holes: {holes['hour'].nunique()} hours, {holes['contract'].nunique()} contracts filled")
    found = []
    for market, bars, own in (("spot", new["spot"].data, None), ("um", um, holes)):
        got = jumps_of(new[market], bars, r["jump"]["times"], r["jump"]["pause_hours"])
        split(new[market], got, own)
        say(f"{market}: {len(got)} jumps beyond threefold, {sum(j['new_coin'] for j in got)} of "
            "them a new coin")
        found += got
    for j in found:                                           # a spot coin moved to its new row
        if j["market"] == "spot" and j["new_coin"]:
            on = (holes["mate"] == j["row"]) & (holes["hour"] >= j["hour"])
            holes.loc[on, "mate"] = j["into_row"]
    return holes, found


# ------------------------------------------------------------------------- the joined tables
class Joined:
    """Stored tables from ``start`` to ``split`` and the new hours behind them, coin x hour. The
    stored coins keep their rows."""

    def __init__(self, new: dict, coins: dict[str, pd.DataFrame], split_, limit, start,
                 holes: pd.DataFrame | None = None, jumps: list | None = None):
        self.new, self.coins, self.holes, self.jumps = new, coins, holes, jumps or []
        self.start, self.split, self.limit = (pd.Timestamp(x) for x in (start, split_, limit))
        self.first = {m: int(tables.grid(m, 60).searchsorted(self.start, side="right"))
                      for m in MARKETS}
        self.until = {m: int(tables.grid(m, 60).searchsorted(self.split, side="right"))
                      for m in MARKETS}
        self.times = pd.date_range(self.start + HOUR, self.limit, freq="h")
        self.old_hours = self.until["um"] - self.first["um"]

    def after(self, start) -> Joined:
        """The same from a later start."""
        return Joined(self.new, self.coins, self.split, self.limit, start, self.holes, self.jumps)

    def _stored(self, market: str, name: str) -> np.ndarray:
        a, z = self.first[market], self.until[market]
        if (wi.folder() / f"{market}_60" / f"{name}.npy").exists():
            return wi.table(market, name)[:, a:z]
        return raw.stored_columns(market, a, z, (name,))[name]

    def get(self, market: str, name: str, rows=None) -> np.ndarray:
        """One table; ``rows``: of these coins."""
        old, new = self._stored(market, name), self.new[market][name]
        rows = np.arange(len(self.coins[market])) if rows is None else np.asarray(rows)
        none = np.nan if name in (*raw.PRICES, "hs", *tables.METRICS) else 0.0
        out = np.full((len(rows), len(self.times)), none, dtype=np.float32)
        have = rows < len(old)
        out[have, :self.old_hours] = old[rows[have]]
        out[:, self.old_hours:] = new[rows]
        return out

    def filled(self) -> dict[str, np.ndarray]:
        """Perpetuals for the book: holes of the new hours filled."""
        names = (*FILLED, "hs", "quote", "funding")
        um = {k: self.get("um", k) for k in names}
        if self.holes is None or self.holes.empty:
            return um
        spot = {k: self.get("spot", k) for k in raw.PRICES}
        return fill(um, spot, self.holes, self.old_hours)

    def still(self) -> np.ndarray:
        a, z = self.first["spot"], self.until["spot"]
        return np.r_[raw.stored_columns("spot", a, z, ("still",))["still"],
                     np.asarray(self.new["spot"]["still"], dtype=bool)]

    def first_trade(self, market: str) -> np.ndarray:
        """Row of the first trade of every coin counted from ``start``; below zero if before it."""
        old = np.nan_to_num(stored_until(market, "trades", self.split)) > 0
        out = np.full(len(self.coins[market]), len(self.times))
        new = np.asarray(self.new[market]["trades"]) > 0
        k = np.flatnonzero(new.any(axis=1))
        out[k] = np.argmax(new[k], axis=1) + self.old_hours
        k = np.flatnonzero(old.any(axis=1))
        out[k] = np.argmax(old[k], axis=1) - self.first[market]
        return out


    def begun(self, market: str) -> np.ndarray:
        """Row of the first trade; far beyond the end for a coin that traded before ``start``, whose
        first week is not in these tables."""
        x = self.first_trade(market)
        return np.where(x < 0, 24 * 10**6, x)


class First5:
    """The dollars of the first five minutes of each quarter as a source of 5-minute bars: their sum
    of an hour stands in its first bar, which is all that ``features.quarter_tables`` adds up."""

    def __init__(self, buy: np.ndarray, quote: np.ndarray):
        self.data, self.cols = {"buy": buy, "quote": quote}, np.arange(buy.shape[1])

    def load(self, a: int, b: int) -> dict:
        out = {}
        for k, x in self.data.items():
            y = np.zeros((b - a, x.shape[1]), dtype=np.float32)
            y[::12] = x[a // 12:b // 12]
            out[k] = y
        return out


def world(j: Joined, names: list[str], um_rows: np.ndarray, um: dict | None = None,
          light: bool = False) -> World:
    """Hourly bars of the joined tables. ``um``: tables to take instead (filled holes). ``light``:
    without what only the inputs of the forecasts read (highs, lows, taker volume, positioning)."""
    codes = {a: i for i, a in enumerate(sorted(set(j.coins["spot"]["asset"])
                                               | set(j.coins["um"]["asset"])))}
    at = pd.Series(np.arange(len(j.coins["spot"])), j.coins["spot"]["coin"])
    spot_rows = at[names].to_numpy()
    out = {}
    for market, rows in (("spot", spot_rows), ("um", np.asarray(um_rows))):
        def table(k, market=market, rows=rows):
            x = um[k][rows] if market == "um" and um is not None and k in um else j.get(
                market, k, rows)
            return np.ascontiguousarray(x.T)
        c = j.coins[market].iloc[rows]
        want = ["open", "close", "quote", "trades", "hs"]
        want += [] if light else ["buy"] + (["high", "low"] if market == "spot" else [])
        if market == "um" and not light:
            want.remove("open")                               # of a perpetual only closes are read
        have = {k: table(k) for k in want}
        shape = have["close"].shape
        for k, none in (*((p, np.nan) for p in raw.PRICES), ("buy", 0.0)):
            have.setdefault(k, np.broadcast_to(np.float32(none), shape))
        b = Bars(market, 60, j.times, list(c["coin"]), np.array([codes[a] for a in c["asset"]]),
                 **have, funding=table("funding") if market == "um" else None)
        b._cache["first"] = j.first_trade(market)[rows]
        if market == "spot":
            b.outage = j.still()
        elif not light:
            b.more = {k: table(k) for k in tables.METRICS}
        out[market] = b
    w = World(out["spot"], out["um"], list(codes), made_up=False)
    if not light:
        w.fine_spot = First5(*(np.ascontiguousarray(j.get("spot", k, spot_rows).T)
                               for k in ("first5_buy", "first5_quote")))
    return w


def kept(j: Joined, old_names: list[str]) -> tuple[list[str], np.ndarray]:
    """(spot coins, rows of the perpetuals) of the new forecast file: those of the old one, and
    every asset that clears the floor on either market, by the function that trimmed the stored
    tables."""
    assets = set()
    for m in MARKETS:
        q, t = (np.nan_to_num(j.get(m, k)).T for k in ("quote", "trades"))
        assets |= tables.worth_keeping(q, t, j.coins[m]["asset"].to_numpy(), j.begun(m))
    c, u = j.coins["spot"], j.coins["um"]
    more = [n for n, a in zip(c["coin"], c["asset"], strict=True)
            if a in assets and n not in set(old_names)]
    names = [*old_names, *more]
    own = set(c.set_index("coin").loc[names, "asset"]) | assets
    return names, np.flatnonzero(u["asset"].isin(own))


def wanted(j: Joined) -> dict[str, list[str]]:
    """Coins that get 5-minute values: those that have them in the stored tables, and those that
    ``tables.wanted_coins`` names on the joined hourly bars."""
    w = world(j, list(j.coins["spot"]["coin"]), np.arange(len(j.coins["um"])),
              {k: j.get("um", k) for k in ("open", "close", "quote", "trades")} | {
                  "hs": np.zeros((len(j.coins["um"]), len(j.times)), np.float32)}, light=True)
    w.spot._cache["first"] = j.begun("spot")
    got, out = tables.wanted_coins(w), raw.stored_names(None)
    for m in MARKETS:
        names = j.coins[m]["coin"]
        out[m] = [n for i, n in enumerate(names) if n in set(out[m]) or i in set(got[m])]
    return out


# -------------------------------------------------------------------------------- kept on disk
def cut_new(cfg: dict, split_, limit, folder: Path, processes: int, start, say=print) -> None:
    """Cuts the new hours from the raw files and stores them: nothing here is a return."""
    found = {}

    def between(new):
        found["holes"], found["jumps"] = holes_and_jumps(new, cfg, say)

    def names(new):
        empty = {m: {k: np.zeros_like(t.data["trades"]) for k in ("hs",)} for m, t in new.items()}
        data = {m: t.data | empty[m] for m, t in new.items()}
        data["spot"]["still"] = np.zeros(data["spot"]["trades"].shape[1], dtype=bool)
        return wanted(Joined(data, {m: t.coins for m, t in new.items()}, split_, limit, start))
    new = raw.cut(split_, limit, processes, names, say, between)
    save(new, found["holes"], found["jumps"], split_, limit, folder)


def save(new: dict[str, raw.Tables], holes: pd.DataFrame, jumps: list, split_, limit, folder: Path
         ) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for m, t in new.items():
        for k, x in t.data.items():
            np.save(folder / f"{m}_{k}.npy", x)
        t.coins.to_csv(folder / f"{m}_coins.csv", index=False)
    holes.to_csv(folder / "holes.csv", index=False)
    (folder / "jumps.json").write_text(json.dumps(jumps, indent=1) + "\n")
    (folder / "done.json").write_text(json.dumps({"split": str(split_), "limit": str(limit)}))


def load(folder: Path, start) -> Joined:
    """What ``save`` stored, opened as maps of the files."""
    done = json.loads((folder / "done.json").read_text())
    if pd.Timestamp(done["limit"]) > v2.st.LAST:
        v2.require_read()
    new, coins = {}, {}
    for m in MARKETS:
        coins[m] = pd.read_csv(folder / f"{m}_coins.csv", dtype=str, keep_default_na=False)
        new[m] = {k: np.load(folder / f"{m}_{k}.npy", mmap_mode="r") for k in (
            *raw.KEPT[m], *(("still",) if m == "spot" else ()))}
    return Joined(new, coins, done["split"], done["limit"], start,
                  pd.read_csv(folder / "holes.csv"),
                  json.loads((folder / "jumps.json").read_text()))


def from_stored(split_, limit, start) -> Joined:
    """The stored tables cut in two at ``split_``, as if the hours behind it were new: the proof
    that this way gives what the stored tables gave."""
    new, coins = {}, {}
    for m in MARKETS:
        a, z = (int(tables.grid(m, 60).searchsorted(pd.Timestamp(x), side="right"))
                for x in (split_, limit))
        new[m], coins[m] = raw.stored_columns(m, a, z), wi.coins(m)
    return Joined(new, coins, split_, limit, start)


# --------------------------------------------------------------- against the sister's own panel
def compare_panel(j: Joined, panel: dict[str, pd.DataFrame], cfg: dict) -> dict:
    """Closes at 00:00 and the funding of the day, by symbol and day, against a panel whose columns
    are symbols (later pieces: SYMBOL#2). Equal: closes within 0.01% of each other and funding
    within 0.01%. Days that only one side has are listed apart and do not count."""
    a = cfg["read"]["panel_agreement"]
    ends = np.arange(24, len(j.times) - j.old_hours + 1, 24) - 1
    days = j.times[j.old_hours:][ends]
    c = j.coins["um"]
    on = np.asarray(j.new["um"]["trades"]) > 0
    close, paid = np.asarray(j.new["um"]["close"]), np.asarray(j.new["um"]["funding"])
    out = []
    for symbol, rows in c.groupby("symbol").groups.items():
        theirs = [x for x in panel["close"].columns if x.split("#")[0] == symbol]
        mine = {}
        for i in rows:
            for d, e in enumerate(ends):
                k = np.flatnonzero(on[i, e - 23:e + 1])
                if len(k):                                    # a later piece takes the day
                    at = e - 23 + k[-1]
                    if d not in mine or at > mine[d][0]:
                        mine[d] = at, float(close[i, at]), float(paid[i, e - 23:e + 1].sum())
        x = panel["close"][theirs].reindex(days).ffill(axis=1).iloc[:, -1] if theirs else pd.Series(
            np.nan, days)
        col = panel["close"][theirs].reindex(days).notna().iloc[:, ::-1].idxmax(axis=1) if theirs \
            else pd.Series("", days)
        f = panel["funding_day"].reindex(days)
        for d, day in enumerate(days):
            p = x.iloc[d]
            if d not in mine and not np.isfinite(p):
                continue
            if d in mine and np.isfinite(p):
                near = abs(mine[d][1] / p - 1) <= a["close_relative"]
                same = abs(mine[d][2] - f[col.iloc[d]].iloc[d]) <= a["funding_absolute"]
                word = "equal" if near and same else "close" if not near else "funding"
            else:
                word = "only ours" if d in mine else "only theirs"
            out.append((symbol, day, word))
    t = pd.DataFrame(out, columns=["symbol", "day", "word"])
    n = t["word"].value_counts().to_dict()
    both = sum(n.get(k, 0) for k in ("equal", "close", "funding"))
    share = n.get("equal", 0) / both if both else 0.0
    return {"counts": n, "share": share, "passed": bool(share >= a["share"]),
            "others": t[t["word"] != "equal"]}


# ----------------------------------------------------------- what that comparison does not see
def quality(j: Joined, names: list[str], um_rows: np.ndarray, cfg: dict) -> dict:
    """Counts on the new hours alone, by half-year, for the coins of the forecast file and the kept
    perpetuals: bars whose high and low do not hold open and close, opens more than 2% from the
    close before, days on which perpetual and spot move more than 3 points apart, and perpetual
    hours or days that lack a cost estimate, open interest or funding. Quality of data, no return
    of any rule. A half-year above a limit of the settings: not passed."""
    limits, out = cfg["read"]["quality"], {}
    spot_rows = pd.Series(np.arange(len(j.coins["spot"])), j.coins["spot"]["coin"])[
        names].to_numpy()
    rows = {"spot": spot_rows, "um": np.asarray(um_rows)}
    hours = j.times[j.old_hours:] - HOUR
    half = hours.year * 2 + (hours.month > 6)
    asset = {m: j.coins[m]["asset"].to_numpy()[rows[m]] for m in MARKETS}
    for k in np.unique(half):
        at = np.flatnonzero(half == k)
        s = slice(at[0], at[-1] + 1)
        x = {m: {c: np.asarray(j.new[m][c])[:, s][rows[m]] for c in (
            *raw.PRICES, "trades", *(("hs", "funding", "oi") if m == "um" else ()))}
            for m in MARKETS}
        live = {m: np.nan_to_num(x[m]["trades"]) > 0 for m in MARKETS}
        got = {"bars_that_do_not_hold_open_and_close": [], "opens_far_from_the_last_close": []}
        for m in MARKETS:
            t, on = x[m], live[m]
            bad = (t["high"] < np.fmax(t["open"], t["close"])) | (
                t["low"] > np.fmin(t["open"], t["close"]))
            got["bars_that_do_not_hold_open_and_close"].append(part(on & bad, on))
            both = on[:, 1:] & on[:, :-1]
            far = np.abs(t["open"][:, 1:] / t["close"][:, :-1] - 1) > 0.02
            got["opens_far_from_the_last_close"].append(part(both & far, both))
        t, on = x["um"], live["um"]
        days = on.reshape(len(on), -1, 24)
        full = days.all(axis=2)
        paid = (np.nan_to_num(t["funding"]).reshape(days.shape) != 0).any(axis=2)
        fine = np.isfinite(np.asarray(j.new["um"]["hs"])[rows["um"]]).any(axis=1)[:, None]
        got["perpetual_days_without_funding"] = [part(full & ~paid, full)]
        got["perpetual_hours_without_a_cost_estimate"] = [
            part(on & fine & ~np.isfinite(t["hs"]), on & fine)]
        got["perpetual_hours_without_open_interest"] = [
            part(on & fine & ~np.isfinite(t["oi"]), on & fine)]
        apart = total = 0
        for i, a in enumerate(asset["um"]):
            for h in np.flatnonzero(asset["spot"] == a):
                there = on[i, 23::24] & live["spot"][h, 23::24]
                pair = there[1:] & there[:-1]
                p, q = (np.diff(np.log(x[m]["close"][r, 23::24])) for m, r in (
                    ("um", i), ("spot", h)))
                apart, total = apart + int((np.abs(p - q)[pair] > 0.03).sum()), total + pair.sum()
        got["days_on_which_perpetual_and_spot_part"] = [apart / total if total else 1.0]
        out[f"{k // 2} {'II' if k % 2 else 'I'}"] = {n: float(max(v)) for n, v in got.items()}
    over = [f"{h}: {n}" for h, v in out.items() for n, y in v.items() if not y <= limits[n]]
    return {"by_half_year": out, "limits": limits, "over": over, "passed": not over}


def part(bad: np.ndarray, of: np.ndarray) -> float:
    """Share; 1 where there is nothing to look at, so that an empty table does not pass."""
    return float(bad.sum() / of.sum()) if of.any() else 1.0
