"""What stands beside the tests, without verdicts (plan, section 8), and what follows a pass."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import World

from . import books, calibrate, middle_long, pairs, short, trend
from .middle_long import Bench
from .settings import CONFIG, C, Cell, bars

STATES = CONFIG["states"]
PATH_HOURS = (1, 4, 12, 24, 72, 168, 336, 672)
AFTER = ("B3", "B5", "K2", "K3", "K5", "P1", "P2")


def _leave(w: World, names):
    codes = [w.code(x) for x in names]
    return lambda b: ~np.isin(b.asset, codes)


def variants(w: World, cells: list[Cell], found: dict, say=None) -> pd.DataFrame:
    """The estimate of every cell read another way. No p-values: nothing is chosen from this."""
    price = [c for c in cells if c.control == "price"]
    forms = {"headline": {}, "early_fill_upper_bound": {"early": True},
             "half_lost": {"end": "half_lost"}, "with_flagged_coins": {"flagged": True},
             "other_market": {"other": True}, "calm_after_standstill": {"calm": True},
             "without_bitcoin_ether": {"only": _leave(w, [BASE["bitcoin"], BASE["ether"]])},
             "without_coins_seen": {"only": _leave(w, BASE["seen_coins"])}}
    out = {c.name: {"cell": c.name} for c in price}
    for name, more in forms.items():
        got = middle_long.run(w, price, found.get("middle"), **more) if w.spot is not None else {}
        if w.spot is not None and "other" not in more:
            got |= pairs.run(w, price, runs=1, **more)
        for k, r in got.items():
            out[k][name] = r.samples[0].estimate()
        if say:
            say(f"  read again: {name}")
    if w.spot is not None:
        for c in (c for c in price if c.family == "T1"):
            for name, leave in (("headline", ("bitcoin", "ether")), ("with_bitcoin_ether", ()),
                                ("without_coins_seen", tuple(BASE["seen_coins"]))):
                out[c.name][name] = trend.own_trend(w, c, leave).samples[0].estimate()
            out[c.name]["other_market"] = trend.own_trend(w, c, market="um").samples[0].estimate(
            ) if w.um is not None else np.nan
    if w.short is not None:
        for name, more in (("headline", {}), ("early_fill_upper_bound", {"early": True}),
                           ("with_flagged_coins", {"flagged": True}),
                           ("calm_after_standstill", {"calm": True}),
                           ("half_lost", {"end": "half_lost"})):
            for k, r in short.run(w, price, found.get("short"), **more).items():
                out[k][name] = r.samples[0].estimate()
    return pd.DataFrame(out.values())


def five_minutes(w: World, found: dict) -> pd.DataFrame:
    """Holding for five minutes, before costs only: strength and balance of the short level."""
    if w.short is None:
        return pd.DataFrame()
    cells = [Cell(f"{f}_S_n{n}_H5m", f, "short", 1, ("e1", "eb") if f == "T4" else ("eb", "e2"),
                  of={"n": bars(n, "short")}) for f in ("T4", "B1") for n in C[f]["short"]["n"]]
    return pd.DataFrame([{"cell": k, **{f"mean_{n}": s.estimate() for n, s in zip(
        r.cell.readings, r.samples, strict=True)}}
        for k, r in short.run(w, cells, found.get("short")).items()])


def market_states(w: World, results: dict) -> pd.DataFrame:
    """Every estimate by Bitcoin's 90-day return at the start of the unit."""
    b = w.days_of(w.spot if w.spot is not None else w.um)
    past = b.past(STATES["days"])[:, b.col(w.code(BASE["bitcoin"]))]
    month = (b.times.year * 12 + b.times.month - 1).to_numpy()
    first = pd.Series(past, index=month).groupby(level=0).first()
    out = []
    for name, r in results.items():
        s = r.samples[0]
        x = first.reindex(s.month).to_numpy() if s.month is not None else np.full(s.size, np.nan)
        out.append({"cell": name, "rising": s.estimate(x > STATES["up"]),
                    "falling": s.estimate(x < STATES["down"]),
                    "between": s.estimate((x <= STATES["up"]) & (x >= STATES["down"]))})
    return pd.DataFrame(out)


def fees(results: dict) -> pd.DataFrame:
    """Short level: the group held at every fee scenario (tested at 5 bp a side)."""
    base, out = rd.fee(BASE["short_fee"]), []
    for name, r in results.items():
        if r.net is not None:
            for side, s in r.net.items():
                e = s[0].estimate()
                out.append({"cell": name, "held": "first" if side == 1 else "second",
                            "before_costs": r.samples[0].estimate(),
                            **{k: e - 2 * (rd.fee(k) - base) for k in BASE["fees_bps"]}})
    return pd.DataFrame(out)


def after_events(results: dict) -> pd.DataFrame:
    """After X, on average Y: mean and quartiles from one hour to 28 days after every event."""
    out = []
    for name, r in results.items():
        if r.cell.family not in AFTER or 1 not in r.held:
            continue
        b, rows, mask = r.held[1]
        t, i = np.nonzero(mask)
        per = b.b.minutes // 60
        for h in PATH_HOURS:
            if h % per:
                continue
            v = b.view(rows)
            f, e = v.f(h // per)[t, i], v.eb(h // per)[t, i]
            ok = np.isfinite(e)
            if ok.sum() < 30:
                continue
            q = np.quantile(f[ok], [0.25, 0.5, 0.75])
            out.append({"cell": name, "hours": h, "events": int(ok.sum()),
                        "mean": float(f[ok].mean()), "lower_quarter": float(q[0]),
                        "median": float(q[1]), "upper_quarter": float(q[2]),
                        "net_of_market": float(e[ok].mean())})
    return pd.DataFrame(out)


def chosen_again(w: World, draws: int) -> dict:
    """n and H of the long cells of T2 chosen every month on all earlier, finished months, against
    28 days and 7 days fixed. Reading: e1 a day of holding."""
    a, b = CONFIG["adapt"], Bench(w, "spot", "long")
    grid = C["T2"]["long"]
    keys = [(n, h) for n in grid["n"] for h in grid["h"]]
    month = (b.b.times[b.rows].year * 12 + b.b.times[b.rows].month - 1).to_numpy()
    values, done = {}, {}
    for n, h in keys:
        top, bottom = rd.outer(b.v.at(b.b.past(bars(n, "long"))), b.v.use)
        hh = bars(h, "long")
        e = b.v.e1(hh)

        def mean(k, e=e):
            k = k & np.isfinite(e)
            m = k.sum(axis=1)
            return np.where(m > 0, np.where(k, e, 0).sum(axis=1) / np.maximum(m, 1), np.nan)
        x = pd.Series((mean(top) - mean(bottom)) / hh, index=month)
        values[n, h] = x.groupby(level=0).mean()
        done[n, h] = pd.Series(b.rows + 1 + hh, index=month).groupby(level=0).max()
    x, ready = pd.DataFrame(values), pd.DataFrame(done).max(axis=1)
    first_row = pd.Series(b.rows, index=month).groupby(level=0).min()
    start = pd.Timestamp(a["start"])
    fixed, gaps, picks = (a["fixed"]["n"], a["fixed"]["h"]), [], []
    for m in x.index[x.index >= start.year * 12 + start.month - 1]:
        past = x[(ready < first_row[m]) & x.notna().all(axis=1)]
        if len(past) < 6 or not np.isfinite(x.loc[m]).all():
            continue
        best = past.mean().idxmax()
        gaps.append(x.loc[m, best] - x.loc[m, fixed])
        picks.append(best)
    got = stats.interval(np.array(gaps), 3, draws, 1)
    return {**got, "months": len(gaps),
            "changes": int(sum(p != q for p, q in zip(picks, picks[1:], strict=False)))}


# -------------------------------------------------------------------------------- the passes
def passing(w: World, t: pd.DataFrame, results: dict, run, draws: int, panel=None, team=None,
            register=False, say=None, every: bool = False, shelf: Path | None = None
            ) -> pd.DataFrame:
    """Points 4 and 5 for every cell that holds points 1 to 3 (``every``: for all, on made-up
    data), its book through the bench, both order forms and the owner's measure. ``shelf``: finished
    books are kept there, so that a run that goes on registers none of them twice."""
    ok = (t["control"] == "price") & t["cell"].isin(results) & ((t["in_set"] & t["steady"]) | every)
    four: dict = {}
    done = json.loads(shelf.read_text()) if shelf is not None and shelf.exists() else {}

    class Kept(list):
        def append(self, row):
            done[row["cell"]] = calibrate.plain(row)
            if shelf is not None:
                shelf.write_text(json.dumps(done))
            super().append(row)
    out = Kept()
    for one in t[ok].itertuples():
        if one.cell in done:
            list.append(out, done[one.cell])
            continue
        r, side = results[one.cell], int(one.direction)
        c = r.cell
        if c.family == "D" or c.family == "T1":
            out.append(_trend_book(w, one, r, draws, panel, team, register))
            continue
        if side not in r.held and not (r.net is not None and run is not None):
            out.append({"cell": c.name, "note": "nothing to hold long: a warning"})
            continue
        if r.net is None:
            b, rows, mask = r.held[side]
            path = books.bench_path(b, rows, mask, c.h, c.family in books.EVENTS)
            market, at, k = b.market, *np.nonzero(mask)
            base = (rows[at] + 1) * (b.b.minutes // 5) - 1
            fine = w.short if market == "um" else w.fine_spot
            wait = books.waiting(fine, b.hourly, b.u, c.level, base, k, c.h * b.b.minutes)
            harsh = books.bench_path(b, rows, mask, c.h, c.family in books.EVENTS, "half_lost")
            more = {"half_lost_a_year": float(harsh.net().mean() * 365),
                    "extra_cost_5000_usd": books.larger_orders(b, rows, mask)}
        else:
            if not run.picks.get(c.name) and c.family not in ("K1", "K4"):
                out.append({"cell": c.name, "note": "no picks"})
                continue
            path, market = _short_book(run, c, side), "um"
            at, k = _short_picks(run, c, side)
            run.end = "half_lost"
            harsh = _short_book(run, c, side)
            run.end = "last_close"
            more = {"half_lost_a_year": float(harsh.net().mean() * 365),
                    "extra_cost_5000_usd": books.extra_cost(run.u, wd.day_of(at, 5), k)}
            wait = books.waiting(w.short, w.um, run.u, "short", at, k, c.h * 5)
        if (market, c.level) not in four:
            four[market, c.level] = books.four_books(w, market, c.level)
        hold = four[market, c.level]
        row = {"cell": c.name, "held": "first group" if side == 1 else "second group"}
        row |= books.judge(c, path, hold, draws) | more | {f"waiting_{k}": v
                                                           for k, v in wait.items()}
        whole = pd.Series(hold["all_coins"].net(), index=hold["all_coins"].days).reindex(
            path.days).fillna(0.0).to_numpy()
        own = books.owner_measure(path.net(), whole, draws)
        row |= {f"owner_{k}": v for k, v in own.items()}
        row |= _in_dollars(w, path)
        row |= _booked(path, c, panel, team, register, w)
        row["passes"] = bool(row["pays"] and row["adds"] and not row["ruin"])
        row |= _enough_chances(row)
        out.append(row)
        if say:
            say(f"  book of {c.name}: pays {row['pays']}, adds {row['adds']}")
    return pd.DataFrame(out)


def _booked(path, c: Cell, panel, team, register, w: World) -> dict:
    """The register row of a book. The bench stops at an account that is lost (a book of a few
    minutes can pay half its value a day in costs; the row is written then too): that fails the
    book, not the run."""
    from bench.engine import Ruin

    try:
        books.through_bench(path, c.name, c.level, panel, team, register, w.usdt)
    except Ruin as e:
        return {"ruin": str(e)}
    return {"ruin": ""}


def _enough_chances(row: dict) -> dict:
    """The owner's condition for a proposal (plan, section 9). It decides no verdict."""
    o = CONFIG["owner"]
    return {"often_enough": bool(row["round_trips_a_year"] >= o["round_trips"]),
            "never_long_flat": bool(row["longest_flat_days"] <= o["flat_days"])}


def _in_dollars(w: World, path) -> dict:
    """The book with USDT turned into dollars, and without the days on which it was off par."""
    if w.usdt is None:
        return {}
    u = w.usdt.reindex(path.days).ffill()
    par = (u - 1).abs() <= BASE["quote_usd"]["off_par"]
    change = u.pct_change().fillna(0.0).to_numpy()
    net = path.net()
    return {"net_in_dollars_a_year": float((net + change).mean() * 365),
            "net_without_days_off_par_a_year": float(net[par.to_numpy()].mean() * 365)}


def _short_picks(run, c: Cell, side: int, most: int = 20000) -> tuple[np.ndarray, np.ndarray]:
    """(5-minute rows, hourly columns) of what a short book buys; a random part of very many."""
    rows, cols, n = [], [], len(run.cols)
    for part in run.picks[c.name]:
        if c.family in books.EVENTS:
            keep = part[2] == (0 if side == 1 else 1)
            rows.append(part[0][keep])
            cols.append(part[1][keep])
        else:
            bits = np.unpackbits(part[1 if side == 1 else 2], axis=1, count=n)
            t, i = np.nonzero(bits)
            rows.append(part[0][t])
            cols.append(i)
    if not rows:
        return np.zeros(0, int), np.zeros(0, int)
    r, k = np.concatenate(rows), np.concatenate(cols)
    if len(r) > most:
        at = np.sort(np.random.default_rng(BASE["seed"]).choice(len(r), most, replace=False))
        r, k = r[at], k[at]
    return r, run.cols[k]


def _short_book(run, c: Cell, side: int):
    if c.family in ("K1", "K4"):
        t = np.concatenate(run.series["K4" if c.family == "K4" else c.name])
        rows = t[:, 0].astype(int)
        on = t[:, 4 if side == 1 else 5] == 1 if c.family == "K1" else (
            (run.src.times[rows].hour // 4 == c.of["block"]) == (side == 1))
        run.picks[c.name] = _basket_picks(run, rows[on])
    return books.short_path(run, c, side)


def _basket_picks(run, rows: np.ndarray) -> list:
    """The whole small class at the given moments, month by month."""
    out, u = [], run.u
    for first, stop in run.edges:
        r = rows[(rows >= first) & (rows < stop)]
        if len(r):
            day = np.clip(wd.day_of(r, 5), 0, len(u.eligible) - 1)
            m = (u.eligible & (u.cls == wd.SMALL))[day][:, run.cols]
            bits = np.packbits(m, axis=1)
            out.append((r, bits, bits))
    return out


def _trend_book(w: World, one, r, draws, panel, team, register) -> dict:
    c = r.cell
    if c.family == "D":
        return {"cell": c.name, "note": "a warning by its nature: no book"}
    got = trend.own_trend(w, c, keep=True).held
    b = Bench(w, "spot", "long", start=BASE["levels"]["long"]["start"])
    d, days = b.b, pd.DatetimeIndex(got["times"])
    hs, ret = np.nan_to_num(d.hs), trend.daily_returns(d)
    at = np.arange(len(d.times) - len(days), len(d.times))

    def path(weights):
        drift = np.vstack([np.zeros((1, d.n)), weights[:-1] * (1 + ret[1:])])
        trade = np.abs(weights - drift)
        turn, spread = trade.sum(axis=1), (trade * hs).sum(axis=1)
        k = trend.LAG - 1                                  # filled a day after the decision
        return books.Path(days, trend.earned(weights, ret)[at], turn[at - k], spread[at - k],
                          np.zeros(len(at)), weights.sum(axis=1)[at - trend.LAG],
                          int(((weights > 0) & (drift <= 0)).sum()),
                          round_trips=int(((weights <= 0) & (drift > 0)).sum()))
    rule, whole = path(got["weights"]), path(got["full"])
    share = rule.exposure.mean() / whole.exposure.mean()
    rule.compare = whole.net() * share                       # the same coins, same exposure
    four = books.four_books(w, "spot", "long")
    if c.of["n"] == 28:
        four.pop("trend_28")                                 # it is this cell
    row = {"cell": c.name, "held": "the rule"} | books.judge(c, rule, four, draws)
    row |= {f"owner_{k}": v for k, v in books.owner_measure(rule.net(), whole.net(),
                                                            draws).items()}
    row |= _in_dollars(w, rule)
    row |= _booked(rule, c, panel, team, register, w)
    return row | {"passes": bool(row["pays"] and row["adds"] and not row["ruin"])} \
        | _enough_chances(row)


def verdict_words(t: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    """passes, pattern without a tradable gain, warning, open, too few (counted at p = 1)."""
    t = t.copy()
    good = set(held.loc[held["passes"].fillna(False).astype(bool), "cell"]) \
        if "passes" in held else set()
    warn = set(held.loc[held["note"].notna(), "cell"]) if "note" in held else set()

    def word(r):
        if r.control != "price":
            return ""
        if not r.enough:
            return "too few"
        if not (r.in_set and r.steady):
            return "open"
        return "passes" if r.cell in good else "warning" if r.cell in warn else \
            "pattern without a tradable gain"
    t["verdict"] = [word(r) for r in t.itertuples()]
    return t


def yardstick(w: World, risk: dict) -> list[dict]:
    """The overlay that the others are measured by, after costs: its own p, return and largest loss
    against holding and against holding at the same average exposure, and the owner's measure."""
    out, d = [], w.days_of(w.spot)
    crowd, fee = trend.crowding(w), rd.HEADLINE
    for name in CONFIG["overlays"]["bases"]:
        base = trend.make_base(w, name)
        days = np.arange(base.first, len(d.times))
        for o in CONFIG["yardstick"]:
            g = risk.get(f"R_{o}_{name}")
            if g is None or not len(days):
                continue
            e = trend._shift(trend.exposures(w, base, crowd)[o])[days]
            keep = base.turnover[days] * (fee + base.spread[days])
            hold = base.ret[days] - keep
            paths = {"rule": e * hold - np.abs(np.diff(e, prepend=1.0)) * (fee + base.spread[days]),
                     "holding": hold, "same_exposure": e.mean() * hold}
            row = {"cell": f"R_{o}_{name}", "p_beside": g["p"], "exposure": float(e.mean())}
            for k, x in paths.items():
                row |= {f"return_{k}": float(np.prod(1 + x) ** (365 / len(x)) - 1),
                        f"largest_loss_{k}": float(trend.drawdown(x))}
            share = g.get("owner", {}).get("share", np.nan)
            out.append(row | {"owner_share": share, "reaches_the_owners_measure": bool(
                share >= CONFIG["owner"]["falsifier"])})
    return out


def falsifiers(t: pd.DataFrame, risk_pass: pd.DataFrame, risk: dict, again: dict) -> dict:
    """True: not shown with these data and tools."""
    ok = t[t["verdict"] == "passes"]

    def none(*families, level=None):
        k = ok[ok["family"].isin(families)]
        return bool(k.empty if level is None else k[k["level"] == level].empty)
    owner = [g.get("owner", {}).get("share") or 0 for g in risk.values()]
    price = t["control"] == "price"
    d = t[(t["family"] == "D") & t["in_set"] & t["steady"]]
    p3 = t[(t["family"] == "P3")]
    b = [f for f in t["family"].unique() if f.startswith("B")]
    return {"momentum_in_coins": none("T1", "T2", "T3", "T4"),
            "like_holding_with_less_loss": not (
                (len(risk_pass) and risk_pass["passes"].any())
                or max(owner, default=0) >= CONFIG["owner"]["falsifier"]),
            "crowding_warns": bool(d.empty), "balance_says_something": none(*b),
            "levels_matter": none("B5"),
            "small_coins_of_their_own": none("K1", "K1b", "K2", "K3", "K4", "K5", "K6"),
            "pairs_come_back": none("P1", "P2", "P3"),
            "quiet_markets_matter": not bool((p3["in_set"] & p3["steady"]).any()),
            "short_holding_pays": bool(ok[price.reindex(ok.index) & (ok["level"] == "short")
                                          ].empty),
            "choosing_again_helps": not (again.get("low") or -1) > 0}


__all__ = ["after_events", "chosen_again", "falsifiers", "fees", "five_minutes", "market_states",
           "passing", "variants", "verdict_words"]
