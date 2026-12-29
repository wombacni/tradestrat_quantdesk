"""Made-up markets for the whole path. Nothing real is read.

``small``       a market in memory: perpetuals below the size of the sister's list, some above it,
                and a parent whose step 1 is written down by hand. Fast enough for many seeds.
``write``       the parent's made-up store (``wr_madeup.write``) with further perpetuals that her
                spot rule does not rank: with and without a spot pair, some of them large, two that
                go to and come from her list, a second contract of a coin, a coin that ends, coins
                listed late (so that the first weeks have fewer than 20)
``write_read``  the same market from 2025 on, in the form of the parent's read: joined tables with a
                jump after a pause, forecasts, daily series

The edge sits in one of the eight signals: a hidden score, drawn anew every four weeks, is worth
``edge`` a day, and the ratio of long to short accounts shows it.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import ur_books as ub
import ur_list as ul
import ur_settings as ur
import v2_books as vb
import v2_engine as ve
import v2_raw as raw
import v2_run as vr
import v2_tables as vt
import wr_inputs as wi
import wr_madeup as mu
import wr_settings as st
from crypto_base import readings as rd
from crypto_base import tables
from crypto_base import world as wd
from crypto_base.world import Bars, World
from tests_crypto_models import features as ft

HOUR, DAY = vt.HOUR, vt.DAY
BLOCK = mu.BLOCK
METRICS = ("oi", "ls_all", "ls_top")


def paths(rng, hours: int, n: int, edge: float, start: np.ndarray, hidden=None) -> dict:
    """Prices whose expected change is ``edge`` a day times the hidden score, else none. All tables
    hours x coins."""
    own, beta = rng.uniform(0.02, 0.05, n) / 24**0.5, rng.uniform(0.7, 1.4, n)
    if hidden is None:
        hidden = rng.normal(size=(hours // BLOCK + 1, n)).clip(-2, 2)
    score = np.repeat(hidden, BLOCK, axis=0)[:hours]
    common, z = rng.normal(0, 0.02 / 24**0.5, hours)[:, None], rng.normal(size=(hours, n))
    var = own**2 + (beta * 0.02 / 24**0.5) ** 2
    r = z * own + common * beta - var / 2 + edge * score / 24
    close = start * np.exp(np.cumsum(r, axis=0))
    open_ = np.vstack([start, close[:-1]])
    wide = np.exp(0.5 * own * np.abs(rng.normal(size=(2, hours, n))))
    volume = (1 + (np.abs(r) / var**0.5) ** 1.5) / 1.9
    return {"open": open_, "close": close, "high": np.maximum(open_, close) * wide[0],
            "low": np.minimum(open_, close) / wide[1], "score": score, "volume": volume,
            "buy": 0.5 * (1 + 0.1 * np.tanh(z))}


# ------------------------------------------------------------------------------ in memory
@dataclass
class Small:
    """``um``: tables coin x hour, as the joined tables. ``s``: what the list asks of the parent's
    steps. ``use``: her step 1 by hand, decisions x spot coins (``names``)."""

    times: pd.DatetimeIndex
    coins: pd.DataFrame
    um: dict
    score: np.ndarray
    first: pd.Timestamp
    names: list
    use: np.ndarray
    decisions: pd.DatetimeIndex
    limit: pd.Timestamp

    @property
    def j(self):
        """The joined tables, as far as the parent's panels and market read them."""
        return SimpleNamespace(times=self.times, start=self.times[0] - HOUR, coins={
            "um": self.coins}, get=lambda _, k: self.um[k])


def small(seed: int, days: int = 692, coins: int = 60, edge: float = 0.0, large: int = 4,
          first="2022-06-01") -> Small:
    """``coins`` perpetuals of 6 to 9 million dollars a day, ``large`` ones that are the sister's,
    and two spot coins that the parent ranks always and never."""
    rng, first = np.random.default_rng(seed), pd.Timestamp(first)
    start, n = first - 100 * DAY, coins + large + 1
    times = pd.date_range(start + HOUR, first + (days + 8) * DAY, freq="h")
    p, hours = paths(rng, len(times), n, edge, np.full(n, 10.0)), len(times)
    asset = [*(f"X{i:02d}" for i in range(coins)), *(f"L{i}" for i in range(large)), "P0"]
    base = np.r_[rng.uniform(6e6, 9e6, coins), np.full(large + 1, 5e7)]
    quote = base / 24 * p["volume"]
    um = {k: p[k].T.astype(np.float32) for k in raw.PRICES}
    um |= {"quote": quote.T.astype(np.float32), "buy": (quote * p["buy"]).T.astype(np.float32),
           "trades": np.ceil(quote / 200).T.astype(np.float32),
           "hs": np.broadcast_to(np.float32(3e-4), (n, hours)).copy(),
           "funding": np.zeros((n, hours), np.float32),
           "oi": rng.uniform(50, 60, (n, hours)).astype(np.float32),
           "ls_all": np.exp(-0.3 * p["score"]).T.astype(np.float32),
           "ls_top": np.exp(rng.normal(0, 0.1, (n, hours))).astype(np.float32)}
    table = pd.DataFrame({"market": "um", "coin": [f"{a}USDT/{a}/0" for a in asset], "asset": asset,
                          "symbol": [f"{a}USDT" for a in asset], "first": str(times[0])})
    at = pd.date_range(first, times[-1] - 4 * HOUR, freq="4h")
    names = ["P0USDT/P0/0", "X00USDT/X00/0", "X01USDT/X01/0"]
    use = np.zeros((len(at), len(names)), dtype=bool)
    use[:, 0] = True
    return Small(times, table, um, p["score"], first, names, use, at, times[-1])


def world(x: Small) -> World:
    codes = {a: i for i, a in enumerate(sorted(set(x.coins["asset"])))}
    at = {a: i for i, a in enumerate(x.coins["asset"])}
    rows = [at[n.split("/")[1]] for n in x.names]

    def bars(market, k, more):
        own = {c: np.ascontiguousarray(x.um[c][k].T) for c in (*raw.PRICES, "quote", "buy",
                                                               "trades", "hs")}
        return Bars(market, 60, x.times, list(x.coins["coin"].iloc[k]), np.array(
            [codes[a] for a in x.coins["asset"].iloc[k]]), **own, **more)
    w = World(bars("spot", rows, {"outage": np.zeros(len(x.times), dtype=bool)}), bars(
        "um", list(range(len(x.coins))), {"funding": np.ascontiguousarray(x.um["funding"].T)}),
        list(codes))
    wd.universe(w)
    return w


def walk(x: Small, cfg: dict, before=None) -> tuple[ul.Listed, np.ndarray, vb.we.Market, list]:
    """The path of the read behind its files: signals, list, score, market, orders."""
    w, hours = world(x), cfg["v2"]["first"]["hours"]
    rows = rd.signal_rows(w.spot, "middle", start=x.decisions[0])
    rows = rows[: len(x.decisions)]
    s = SimpleNamespace(times=x.times[rows], rows=rows, names=x.names, use=x.use,
                        grid=SimpleNamespace(w=w))
    um_rows = np.arange(len(x.coins))
    eight, hers = ul.signals(vb.Panels(x.j, x.um), s.times, um_rows, hours)
    ranked = ul.ranked([*(before or []), (s.times, x.names, x.use)], w.assets)
    got = ul.the_list(s, um_rows, ranked, eight, hers, cfg, x.limit)
    score = ul.score(got)
    m = vb.market(x.j, x.um, x.first - DAY + HOUR)
    return got, score, m, vb.orders(got.steps, score, m, cfg["v2"])


def book(m, orders, cfg: dict, form: str = "stakes", **more) -> ve.Book:
    b = ve.run(m, orders, ub.dataclasses.replace(ub.rules(cfg, form), **more))
    b.times, b.when = m.times, (m.times - HOUR).normalize()
    return b


def expected(b: ve.Book, x: Small, m, edge: float) -> float:
    """What the planted drift alone should give a year over all days of the book: units held times
    price times drift."""
    a, d = int(x.times.searchsorted(m.times[0])), b.deals
    level = np.cumsum(m.mark * edge * x.score[a:] / 24, axis=0)
    level = np.vstack([np.zeros((1, level.shape[1])), level])
    e, z, c = (d[k].to_numpy(int) for k in ("entry", "exit", "coin"))
    gain = d["units"].to_numpy(float) * (level[z, c] - level[e, c])
    day = ((b.when[e] - b.days[0]) // DAY).to_numpy()
    return float((gain / b.equity[day]).sum() * 365 / len(b.days))


def many(seeds: range, edge: float, cfg: dict, to: Path) -> pd.DataFrame:
    """The path in memory for many seeds: free of costs, where nothing there must give a p of 0.05
    or less in about 5 of 100, and with the costs of the plan. One row a seed."""
    out, lags = [], cfg["read"]["newey_west_days"]
    for seed in seeds:
        x = small(seed, edge=edge)
        _, _, m, orders = walk(x, cfg)
        row = {"seed": seed, "edge": edge}
        for name, more in (("free", {"fee": 0.0, "spread_times": 0.0, "no_spread": 0.0}),
                           ("paid", {})):
            b = book(m, orders, cfg, **more)
            net = b.frame()["net"]
            row |= {f"{name}_return": net.iloc[7:].mean() * 365, f"{name}_whole": net.mean() * 365,
                    f"{name}_p": ub.vv.one_sided(net.iloc[7:], lags),
                    f"{name}_expected": expected(b, x, m, edge), f"{name}_lost": len(b.forced)}
        out.append(row)
        if len(out) % 10 == 0:
            pd.DataFrame(out).to_csv(to, index=False)
            print(seed, flush=True)
    out = pd.DataFrame(out)
    out.to_csv(to, index=False)
    return out


# -------------------------------------------------------------------------- a store, 2020 to 2024
ORDINARY, LARGE = 34, 3
SWITCH = ("GOES", "COMES")                   # to the parent's list, from the parent's list
TURN = {"GOES": pd.Timestamp("2023-06-05"), "COMES": pd.Timestamp("2023-02-06")}


def further(ordinary: int = ORDINARY) -> pd.DataFrame:
    """The perpetuals behind the parent's: coin, dollars a day, spot pair, first and last hour."""
    rows = []
    for i in range(ordinary):
        rows.append({"asset": f"X{i:02d}", "usd": 6e6 + 1e5 * (i % 34), "spot": i % 2 == 0,
                     "born": "2021-05-01" if i < 15 else "2022-02-01" if i < 30 else "2023-03-01",
                     "dead": "2023-09-12 07:00" if i == 7 else "2030-01-01"})
    rows += [{"asset": f"L{i}", "usd": 6e7, "spot": False, "born": "2021-05-01",
              "dead": "2030-01-01"} for i in range(LARGE)]
    rows += [{"asset": a, "usd": 8e6, "spot": True, "born": "2021-05-01", "dead": "2030-01-01"}
             for a in SWITCH]
    rows.append({"asset": "X05", "usd": 7e6, "spot": False, "born": "2024-02-01",
                 "dead": "2030-01-01"})                       # a second contract of a coin
    return pd.DataFrame(rows)


def forecasts(g: ft.Grid, names: list, rng, columns: list, wide: int = 1) -> dict:
    """A row for exactly the coins that the tables call eligible; the values are noise."""
    m, i = np.nonzero(g.use)
    out = {"times": g.times.to_numpy(), "names": np.array(names), "m": m, "i": i}
    for c in columns:
        x = rng.normal(size=len(m)).astype(np.float32)
        out[c] = np.repeat(x[:, None], wide, axis=1) if wide > 1 else x
    return out


def write(where: Path, edge: float = 0.0, seed: int = 1, ordinary: int = ORDINARY) -> None:
    """The store of step 1 and the series of the parent's check; ``QUANTDESK_STORE`` points to it.
    ``ordinary``: number of perpetuals between 5 and 10 million dollars a day; more of them to
    measure time and memory."""
    mu.write(where, seed=seed)
    cfg, rng = ur.config(), np.random.default_rng(1000 + seed)
    first, dev, t = cfg["v2"]["first"], wi.folder(), tables.grid("um", 60)
    lead, f = len(tables.grid("spot", 60)) - len(t), further(ordinary)
    n = len(f)
    p = paths(rng, len(t), n, edge, np.full(n, 10.0))
    on = np.stack([(t > pd.Timestamp(a)) & (t <= pd.Timestamp(z)) for a, z in zip(
        f["born"], f["dead"], strict=True)], axis=1)
    q = np.where(on, f["usd"].to_numpy() / 24 * p["volume"], 0.0)
    held = np.flatnonzero(f["spot"])
    # spot trades a tenth of it, but in the switchers' months a multiple: then the parent ranks them
    part = np.full((len(t), n), 0.1)
    for a in SWITCH:
        k = f.index[f["asset"] == a][0]
        part[(t >= TURN[a]) if a == "GOES" else (t < TURN[a]), k] = 3.0
    q_spot = q * part

    def add(market, name, x):
        path = dev / f"{market}_60" / f"{name}.npy"
        np.save(path, np.vstack([np.load(path), x.T.astype(np.float32)]))
    for name in raw.PRICES:
        x = np.where(on, p[name], np.nan)
        add("um", name, x)
        add("spot", name, np.vstack([np.full((lead, len(held)), np.nan), x[:, held]]))
    for name, own in (("quote", 1.0), ("buy", p["buy"])):
        add("um", name, q * own)
        add("spot", name, np.vstack([np.zeros((lead, len(held))), (q_spot * own)[:, held]]))
    add("um", "trades", np.ceil(q / 200))
    add("spot", "trades", np.vstack([np.zeros((lead, len(held))), np.ceil(q_spot / 200)[:, held]]))
    born = np.argmax(on, axis=0)
    hs = np.where(np.arange(len(t))[:, None] >= born + 24, rng.uniform(2e-4, 8e-4, n), np.nan)
    add("um", "hs", hs)
    add("spot", "hs", np.vstack([np.full((lead, len(held)), np.nan), hs[:, held]]))
    stamp = np.asarray(t.hour % 8 == 0)[:, None]
    add("um", "funding", np.where(stamp & on, 1e-4 * rng.normal(0, 1, on.shape), 0.0))

    c = pd.read_csv(dev / "coins.csv", dtype=str, keep_default_na=False)
    names = [f"{a}USDT/{a}/0" if not f["asset"].iloc[:i].eq(a).any() else f"{a}USDT1/{a}/1"
             for i, a in enumerate(f["asset"])]
    own = pd.DataFrame({"coin": names, "asset": f["asset"], "symbol": [x.split("/")[0]
                                                                       for x in names],
                        "first": [str(t[k]) for k in born]})
    c = pd.concat([c, own.iloc[held].assign(market="spot"), own.assign(market="um")])[list(c)]
    c.to_csv(dev / "coins.csv", index=False)
    (dev / "um_5" / "done.json").write_text(json.dumps({"names": list(
        c.loc[c["market"] == "um", "coin"])}))
    for name in METRICS:
        x = np.zeros((n, 12 * len(t)), dtype=np.int8)
        k = p["score"][3::4] if name == "ls_all" else None    # one value every four hours
        x[:, 47::48] = rng.integers(40, 60, (n, len(t) // 4)) if k is None else np.round(
            50 * np.exp(-0.3 * k)).T
        path = dev / "um_5" / f"{name}.npy"
        np.save(path, np.vstack([np.load(path), x]))

    # ---- the forecasts once more: rows for the coins that the tables now call eligible
    spot = list(wi.coins("spot")["coin"])
    g = ft.make_grid(wi.world(spot, wi.filled(first)), start="2021-12-15", end="2024-12-31")
    np.savez(where / first["forecasts"], **forecasts(g, spot, rng, [
        f"{a} {b}" for a in first["fits"].values() for b in first["models"]], 3))
    # ---- the parent's stakes book of 2022 to 2024
    um = wi.filled(first)
    s, m = wi.steps(first, um), wi.market(um, "2021-12-31 01:00")
    top, low = wi.fifths(s.score(s.mix("yearly")), s.step4, first)
    b = ve.run(m, wi.orders(s, top, low, m, first["hours"]), vr.rules(cfg["v2"], "stakes"))
    series(b, where / vr.STORE / "check", "2022-01-08", "2024-12-31")


def series(b: ve.Book, folder: Path, start, end) -> None:
    folder.mkdir(parents=True)
    f = b.frame().loc[start:end]
    pd.DataFrame({"date": f.index, "run": "main", "form": "stakes", "net": f["net"].to_numpy()}
                 ).to_parquet(folder / "daily.parquet", index=False)


# -------------------------------------------------------------------------- the read, from 2025 on
JUMP = "X03"                                 # stops for three hours and comes back at five times
JUMPS_AT = pd.Timestamp("2025-04-15 10:00")
NEW = 6                                      # perpetuals first listed in 2025, without a spot pair


def write_read(cfg: dict, edge: float = 0.0, seed: int = 1, folder: Path | None = None,
               ordinary: int = ORDINARY, listed: int = NEW) -> Path:
    """Tables, forecasts and series of the parent's read behind the store of :func:`write`.
    ``listed``: number of perpetuals first listed in 2025."""
    rng, split = np.random.default_rng(2000 + seed), st.LAST
    folder = folder or st.store() / ur.READ
    limit = pd.Timestamp(cfg["read"]["end"]) + DAY
    span = raw.Span(split, limit)
    t, dev = span.grid(60), wi.folder()
    c = {m: wi.coins(m) for m in vt.MARKETS}
    (dev / "spot_5" / "done.json").write_text(json.dumps({"names": list(c["spot"]["coin"])}))
    n5 = 12 * len(tables.grid("spot", 60))
    for k in ("buy", "quote"):
        np.save(dev / "spot_5" / f"{k}.npy", np.zeros((len(c["spot"]), n5), np.int8))
    fresh = [f"N{i}" for i in range(listed)]
    c["um"] = pd.concat([c["um"], pd.DataFrame({
        "market": "um", "coin": [f"{a}USDT/{a}/0" for a in fresh], "asset": fresh,
        "symbol": [f"{a}USDT" for a in fresh], "first": "2025-03-01 01:00:00"})], ignore_index=True)
    # one path for each coin; both markets and both contracts of a coin follow it
    assets = sorted({*c["spot"]["asset"], *c["um"]["asset"]})
    p = paths(rng, len(t), len(assets), edge, np.full(len(assets), 10.0))
    f = further(ordinary).drop_duplicates("asset").set_index("asset")["usd"].to_dict()
    usd = np.array([f.get(a, 7e6 if a in fresh else 1e8) for a in assets])
    at, j = {a: i for i, a in enumerate(assets)}, t.searchsorted(JUMPS_AT, side="right")
    new = {}
    for m in vt.MARKETS:
        k, n = np.array([at[a] for a in c[m]["asset"]]), len(c[m])
        old = {x: wi.table(m, x)[:, -1] for x in ("trades", "close", "hs")}
        on = np.ones((len(t), n), dtype=bool)
        on[:, :len(old["trades"])] = np.nan_to_num(old["trades"]) > 0        # the dead stay dead
        on[t <= pd.Timestamp("2025-03-01"), len(old["trades"]):] = False
        scale = np.r_[np.nan_to_num(old["close"], nan=10.0), np.full(n - len(old["close"]), 10.0)
                      ] / 10
        times = np.ones((len(t), n))
        jumps = np.flatnonzero(c[m]["asset"] == JUMP)
        on[j - 3:j, jumps] = False
        times[j:, jumps] = 5
        small_ = np.array([a in f and a not in SWITCH for a in c[m]["asset"]])
        q = np.where(on, usd[k] / 24 * p["volume"][:, k], 0.0) * np.where(
            small_ & (m == "spot"), 0.1, 1.0)
        data = {x: np.where(on, p[x][:, k] * scale * times, np.nan) for x in raw.PRICES}
        data |= {"quote": q, "buy": q * p["buy"][:, k], "trades": np.ceil(q / 200),
                 "hs": np.where(on, 4e-4, np.nan)}
        if m == "um":
            stamp = np.asarray(t.hour % 8 == 0)[:, None]
            data |= {"funding": np.where(stamp & on, 1e-4 * rng.normal(0.1, 1, on.shape), 0.0),
                     "oi": rng.uniform(40, 60, on.shape), "ls_top": rng.uniform(40, 60, on.shape),
                     "ls_all": 50 * np.exp(-0.3 * p["score"][:, k])}
        else:
            data |= {"first5_buy": q * 0, "first5_quote": q * 0}
        new[m] = raw.Tables(span, m, c[m], {x: v.T.astype(np.float32) for x, v in data.items()})
    holes, found = vt.holes_and_jumps(new, cfg["v2"], lambda _: None)
    new["spot"].data["still"] = np.zeros(len(t), dtype=bool)
    vt.save(new, holes, found, split, limit, folder / "tables")

    old = [str(x) for x in np.load(st.store() / cfg["v2"]["first"]["forecasts"])["names"]]
    x = vt.load(folder / "tables", split - vb.RUN_UP)
    um, (names, um_rows) = x.filled(), vt.kept(x, old)
    with ul.vf.unlocked(limit):
        g = ft.make_grid(vt.world(x, names, um_rows, um, light=True), start=split, end=limit - DAY)
    np.savez(folder / "forecasts.npz", **forecasts(g, names, rng, list(ul.vf.MODELS)))
    s = vb.steps(x, um, folder / "forecasts.npz")
    m = vb.market(x, um, split - DAY + HOUR)
    b = ve.run(m, vb.orders(s, s.score(s.mix("yearly")), m, cfg["v2"]), vr.rules(
        cfg["v2"], "stakes"))
    series(b, folder / "series", cfg["read"]["start"], cfg["read"]["end"])
    return folder


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="many seeds of the market in memory")
    ap.add_argument("first", type=int)
    ap.add_argument("last", type=int)
    ap.add_argument("to", type=Path)
    ap.add_argument("--edge", type=float, default=0.0)
    a_ = ap.parse_args()
    st.quiet()
    many(range(a_.first, a_.last + 1), a_.edge, ur.config(), a_.to)
