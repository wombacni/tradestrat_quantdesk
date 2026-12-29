"""From the forecasts of the read to its books: steps 1 to 5, the eight signals, the forms, and the
second run in which the jumps that a position was held through are booked."""

from __future__ import annotations

import dataclasses

import numpy as np
import pandas as pd
import v2_engine as ve
import v2_fits as vf
import v2_run as vr
import v2_tables as vt
import v2_verdict as vv
import wr_engine as we
import wr_figures as wf
import wr_inputs as wi
import wr_run as wr
import wr_sister as ws
from crypto_base import tables
from tests_crypto_models import features as ft
from tests_crypto_models.search import correlation

RUN_UP = pd.DateOffset(months=7)             # 90 days of classes, 60 of beta, 30 to be eligible


# -------------------------------------------------------------------------------- steps 1 to 5
def forecasts(path) -> tuple[pd.DatetimeIndex, list[str], dict[str, np.ndarray]]:
    f = np.load(path)
    times, names = pd.DatetimeIndex(f["times"]), [str(x) for x in f["names"]]
    out = {}
    for k in vf.MODELS:
        out[k] = np.full((len(times), len(names)), np.nan, dtype=np.float32)
        out[k][f["m"], f["i"]] = f[k]
    return times, names, out


def steps(j: vt.Joined, um: dict, path) -> wi.Steps:
    """The parent's steps 1, 2 and 4 on the joined tables. ``um``: perpetuals with filled holes."""
    times, names, z = forecasts(path)
    _, um_rows = vt.kept(j, names)
    w = vt.world(j, names, um_rows, um, light=True)
    with vf.unlocked(j.limit):
        g = ft.make_grid(w, start=times[0], end=times[-1].normalize())
    if not g.times.equals(times):
        raise RuntimeError("the decisions of the forecast file are not those of the tables")
    use = np.logical_and.reduce([np.isfinite(v) for v in z.values()])
    if not np.array_equal(use, g.use):
        raise RuntimeError(f"the forecast file has {int(use.sum())} coins, the tables call "
                           f"{int(g.use.sum())} eligible")
    rank = {"yearly": {m: ft.ranks(v, use) for m, v in z.items()}}
    pick = np.where(use, wi.picked(w, g.rows), -1)
    pick = np.where(pick >= 0, um_rows[pick], -1)             # rows of all perpetuals
    spread = wi.at_pick(um["hs"], pick, g.rows)
    step4 = use & (pick >= 0) & np.isfinite(spread)
    volume = wi.at_pick(wi.median_volume(um["quote"], g.rows), pick)
    g.f, g.e1, g.eb, g.e_vol = {}, {}, {}, {}
    return wi.Steps(times, g.rows, names, use, rank, g, pick, step4, g.cls, volume)


def market(j: vt.Joined, um: dict, start) -> we.Market:
    """What the engine reads, from ``start`` on, all perpetuals."""
    a = int(j.times.searchsorted(pd.Timestamp(start)))
    mark = pd.DataFrame(um["close"].T).ffill().to_numpy()[a:].copy()

    def cut(k):
        return np.ascontiguousarray(um[k][:, a:].T)
    return we.Market(j.times[a:], list(j.coins["um"]["coin"]), cut("open"), cut("high"), cut("low"),
                     mark, np.nan_to_num(cut("trades")) > 0, cut("hs"), np.nan_to_num(
                         cut("funding")))


def orders(s: wi.Steps, score: np.ndarray, m: we.Market, cfg: dict, use=None) -> list[we.Order]:
    """Step 5 and one order for each decision."""
    top, low = wi.fifths(score, s.step4 if use is None else use, cfg["first"])
    rows, out = m.times.get_indexer(s.times), []
    if not np.isin(s.times.hour, cfg["first"]["hours"]).all() or (rows < 0).any():
        raise RuntimeError("a decision at another hour or outside the market")
    for d, row in enumerate(rows):
        a, b = s.pick[d, top[d]], s.pick[d, low[d]]
        if len(np.unique(np.r_[a, b])) != len(a) + len(b):
            raise RuntimeError(f"one perpetual twice at {s.times[d]}")
        out.append(we.Order(int(row), a, b))
    return out


class Panels:
    """The daily panel of ``coin_neutral`` at any hour, cut from the joined tables as
    ``crypto_panel.py`` cuts it from the stored ones; the columns that her signals read."""

    def __init__(self, j: vt.Joined, um: dict):
        self.j, self.um = j, um
        self.names = j.coins["um"]["coin"].to_numpy()

    def table(self, name: str) -> np.ndarray:
        return self.um[name] if name in self.um else self.j.get("um", name)

    def get(self, hour: int) -> dict[str, pd.DataFrame]:
        total = len(self.j.times)
        part = slice(hour, total - 24 + hour) if hour else slice(None)
        n = (total - 24 if hour else total) // 24
        days = pd.date_range(self.j.start + vt.DAY, periods=n, freq="D")

        def frame(x):
            return pd.DataFrame(x.T.astype("float64"), index=days, columns=self.names)
        close = pd.DataFrame(self.table("close")[:, part].T).ffill(limit=24).to_numpy().T
        out = {"close": frame(close[:, 23::24]), "hs": frame(self.table("hs")[:, part][:, 23::24])}
        for name, k in (("quote", "quote"), ("buy", "buy"), ("funding_day", "funding")):
            x = self.table(k)[:, part]
            x = np.nan_to_num(x) if k == "funding" else x
            out[name] = frame(x.reshape(len(x), n, 24).sum(axis=2))
        for k in tables.METRICS:
            out[k] = frame(self.table(k)[:, hour:][:, 23::24][:, :n])
        return out


def scores(j: vt.Joined, um: dict, s: wi.Steps, cfg: dict) -> dict[str, np.ndarray]:
    """The final score, the rest book's and the known part's, as in the first version."""
    mix = s.mix("yearly")
    eight = ws.eight(Panels(j, um), s, cfg["first"]["hours"])
    if len(eight) != 8:
        raise RuntimeError(f"{len(eight)} signals")
    ranked = [ft.ranks(x, s.step4) for x in eight.values()]
    known = np.where(s.step4, np.mean([np.nan_to_num(x) for x in ranked], axis=0), np.nan)
    return {"final": s.score(mix), "rest book": s.score(mix, s.step4, ranked),
            "known part": s.score(known, s.step4)}


# ------------------------------------------------------------------------------------- the forms
def run_forms(m: we.Market, s: wi.Steps, score: dict, cfg: dict, say=print) -> dict[str, ve.Book]:
    """Every form of the read, in the order of the settings."""
    out, final = {}, orders(s, score["final"], m, cfg)
    for form in cfg["forms_read"]:
        o = final if form not in ("rest book", "known part", "60 largest") else orders(
            s, score.get(form, score["final"]), m, cfg,
            s.largest(cfg["first"]["largest_perpetuals"]) if form == "60 largest" else None)
        b = out[form] = ve.run(m, o, vr.rules(cfg, form))
        b.times, b.when = m.times, (m.times - wi.HOUR).normalize()
        if form == "leverage shared margin":                  # the first version's own engine
            old = we.run(m, o, wr.rules(cfg["first"])).frame()["net"]
            if not np.abs(old - b.frame()["net"]).max() <= 1e-9:
                raise RuntimeError("the first version's main form does not come out")
        say(form)
    return out


def held_jumps(books: dict[str, ve.Book], jumps: list[dict], follows: dict[int, int]
               ) -> list[dict]:
    """Jumps that the rule called a new coin and through which a form held the old one: the piece
    was closed because its coin never trades again. ``follows``: old rows whose column already
    goes on in another one."""
    ended = set()
    for b in books.values():
        ended |= set(b.deals.loc[b.deals["why"] == "ended", "coin"].astype(int))
    tail = {}
    for i, k in follows.items():
        while k in follows:
            k = follows[k]
        tail[k] = i
    out = []
    for x in jumps:
        if x["market"] == "um" and x["new_coin"] and x["row"] not in follows:
            if x["row"] in ended or tail.get(x["row"], -1) in ended:
                out.append(x)
    return out


def booked(m: we.Market, j: vt.Joined, held: list[dict]) -> we.Market:
    """The market in which the old column of each of these jumps goes on with the bars of the new
    one."""
    out = dataclasses.replace(m, **{k: getattr(m, k).copy() for k in (
        "open", "high", "low", "mark", "traded", "hs", "funding")})
    a = int(j.times.searchsorted(m.times[0]))
    for x in sorted(held, key=lambda x: -x["hour"]):          # the last first: chains go through
        r = x["hour"] + j.old_hours - a
        for k in ("open", "high", "low", "mark", "traded", "hs", "funding"):
            t = getattr(out, k)
            t[r:, x["row"]] = t[r:, x["into_row"]]
    return out


def second_run(m: we.Market, j: vt.Joined, books: dict, again) -> tuple[dict | None, list[dict]]:
    """(the forms once more with all held jumps booked, the jumps). ``again(market)`` runs them.
    A position that now goes on can meet a further jump of its coin: that one is booked too."""
    held = held_jumps(books, j.jumps, {})
    if not held:
        return None, []
    while True:
        new = again(booked(m, j, held))
        more = held_jumps(new, j.jumps, {x["row"]: x["into_row"] for x in held})
        if not more:
            return new, held
        held += more


# ------------------------------------------------------------------------------------- figures
def by_period(net: pd.Series, extra: dict | None = None) -> dict:
    return {str(y): {"days": len(x), "return": float(x.mean() * 365), "sharpe": wf.sharpe(x),
                     "largest_loss": wf.largest_loss(x)} for y, x in net.groupby(net.index.year)}


def figures(b: ve.Book, m: we.Market, start, end) -> dict:
    """Section 6 of the first plan for a form of the read, its years, its sides, its stakes."""
    f, stakes = vr.one_form(b, m, start, end)
    f = {k: v for k, v in f.items() if not k[-4:].isdigit()}
    on = np.asarray((b.days >= pd.Timestamp(start)) & (b.days <= pd.Timestamp(end)))
    side = ((b.price + b.funding)[on].sum(axis=2) / b.equity[:-1][on, None]).sum(axis=0)
    f |= {"years": by_period(b.frame().loc[start:end, "net"]),
          "before_costs_long_parts": float(side[0] * 365 / on.sum()),
          "before_costs_short_parts": float(side[1] * 365 / on.sum()),
          "exposure": float(b.gross[on].mean()), "stakes": stakes}
    if b.cover < np.inf:
        f |= {"least_cover": b.cover, "least_cover_at": str(b.cover_at),
              "account_once_at_its_limit": bool(b.cover <= 0.05)}
    return f


def words(books: dict, assets: np.ndarray, check_sharpe: float, cfg: dict) -> dict:
    """The figures of the verdict and the word of one run."""
    a, z = cfg["read"]["start"], cfg["read"]["end"]
    b, harsh = books["stakes"], books["at 10 bp"].frame().loc[a:z, "net"]
    net = b.frame().loc[a:z, "net"]
    on = np.asarray((b.days >= pd.Timestamp(a)) & (b.days <= pd.Timestamp(z)))
    coin = pd.Series(b.by_coin()[on].sum(axis=0)).groupby(assets).sum()
    f = vv.figures(net, harsh, coin, cfg)
    rest = float(books["rest book"].frame().loc[a:z, "net"].mean() * 365)
    word = vv.verdict(f, check_sharpe, cfg)
    return {"word": word, "said": vv.said(word, f), "figures": f, "rest_book_return": rest,
            "known_signals": vv.known_signals(f["return"], rest, cfg)}


def in_world(pick: np.ndarray, um_rows: np.ndarray, total: int) -> np.ndarray:
    """``pick`` numbers all perpetuals of the tables; the world of the steps holds only those of
    ``um_rows``. The same picks in its numbers."""
    place = np.full(total, -1)
    place[um_rows] = np.arange(len(um_rows))
    out = np.where(pick >= 0, place[pick], -1)
    if ((out < 0) != (pick < 0)).any():
        raise RuntimeError("a picked perpetual is not among those of the forecast file")
    return out


def by_quarter(s: wi.Steps, score: np.ndarray, um_rows: np.ndarray, total: int) -> dict:
    """Rank correlation of the final score with what came after, by quarter of the decision."""
    _, after = wf.week_later(dataclasses.replace(s, pick=in_world(s.pick, um_rows, total)))
    x = pd.Series(correlation(score, after, s.step4), s.times).dropna()
    return {str(q): float(v) for q, v in x.groupby(x.index.to_period("Q")).mean().items()}
