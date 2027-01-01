# ruff: noqa: E501
"""events_flow-r12, second build: "circle's rises less own move", written again from the words alone.

    r12_second.py <scratch> probe       look-ahead: prices after a moment are spoilt, scores before it must stand
    r12_second.py <scratch> invented    random walks with the same holes: without an effect, and with one put in
    r12_second.py <scratch> main        the rule, the own move turned round alone, 20 twins, the other readings
    r12_second.py <scratch> looks       the four looks named in the notes

A position is a number of coins bought at the fill and left alone until the part ends, so what a
part earns is stake x (price out / price in - 1). Everything is in per cent of a fixed stake.
"""

from __future__ import annotations

import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm, rankdata

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_door as door  # noqa: E402
import r12_maps as maps  # noqa: E402

DAY, HOUR, SEC = pd.Timedelta(days=1), pd.Timedelta(hours=1), pd.Timedelta(seconds=1)
CLOCK, BACK, HELD, PARTS, WAIT = (0, 6, 12, 18), 24, 72, 12, 1
SHARE, FEE, LEAST, CUT, TWINS = 0.2, 5e-4, 20, 5 * 1.48, 20
FIRST_MAP = pd.Timestamp("2021-01-25")


# ------------------------------------------------------------------ who stands, and what moved
def last_of(t: pd.Timestamp) -> pd.Timestamp:
    day = (t - SEC).normalize()
    return day - pd.Timedelta(days=day.weekday()) - 8 * DAY


@cache
def moments() -> list[tuple]:
    """(t, last, names) for every ranking; who stands needs the holes of the table, not its prices."""
    here = door.hours("close").notna()
    listed, out = door.listed(), []
    for t in here.index[here.index.hour.isin(CLOCK)]:
        last = last_of(t)
        if last < FIRST_MAP or t - DAY not in here.index:
            continue
        row = listed.loc[(t - SEC).normalize() - DAY]
        names = maps.owners(maps.known(last)[-1]["end"])[0].index
        names = names.intersection(door.likeness(last).index).intersection(row.index[row])
        names = names[(here.loc[t, names] & here.loc[t - DAY, names]).to_numpy()]
        if len(names) >= LEAST:
            out.append((t, last, list(names)))
    return out


def swap(links: pd.DataFrame, last: pd.Timestamp, lot: pd.Series) -> pd.DataFrame:
    """Names exchanged inside thirds of usual trade: a coin takes the links of the next coin by lot."""
    c = links.index
    size = door.usual().loc[last].reindex(c).fillna(0).to_numpy()
    third = np.ceil(rankdata(size, "ordinal") / len(c) * 3).astype(int)
    take = np.arange(len(c))
    for k in (1, 2, 3):
        i = np.flatnonzero(third == k)
        i = i[np.argsort(lot.loc[c[i]].to_numpy())]
        take[i] = np.roll(i, -1)
    return pd.DataFrame(links.to_numpy()[np.ix_(take, take)], c, c)


def place(x: np.ndarray) -> np.ndarray:
    return norm.ppf((rankdata(x) - 0.5) / len(x))


def zed(x: np.ndarray) -> np.ndarray:
    return (x - x.mean()) / x.std()


def own_move(move: np.ndarray, beta: np.ndarray, plain: bool) -> np.ndarray:
    if plain:
        return move - move.mean()
    a = np.column_stack([np.ones(len(move)), beta])
    e = move - a @ np.linalg.lstsq(a, move, rcond=None)[0]
    lim = CUT * np.median(np.abs(e))
    return np.clip(e, -lim, lim)


def scores(close: pd.DataFrame, kind: str = "rule", lot: pd.Series | None = None) -> dict:
    """t -> score by coin. kind: rule, own (own move turned round alone), plain (look 4)."""
    at = {n: k for k, n in enumerate(close.columns)}
    px = close.to_numpy()
    row = {t: k for k, t in enumerate(close.index)}
    links, out = {}, {}
    for t, last, names in moments():
        j = [at[n] for n in names]
        move = np.log(px[row[t], j] / px[row[t - DAY], j])
        own = own_move(move, door.beta(last).loc[names].to_numpy(), kind == "plain")
        if kind == "own":
            out[t] = pd.Series(-place(own), names)
            continue
        if last not in links:
            r = maps.owners(maps.known(last)[-1]["end"])[0]
            links[last] = (r if lot is None else swap(r, last, lot)).clip(lower=0)
        w = links[last].loc[names, names].to_numpy(copy=True)
        np.fill_diagonal(w, 0)
        total = w.sum(axis=1)
        ok = total > 0
        rises = (w[ok] @ np.maximum(own, 0)) / total[ok]
        f = zed if kind == "plain" else place
        out[t] = pd.Series(f(rises) - f(own[ok]), np.array(names)[ok])
    return out


# ------------------------------------------------------------------------------------ the book
def top(x: np.ndarray, share: float) -> np.ndarray:
    """Stakes that add to one on the highest share x n values; the broken coin partly, ties shared."""
    n = len(x)
    order = np.argsort(-x, kind="stable")
    got = np.empty(n)
    got[order] = np.clip(share * n - np.arange(n), 0, 1)
    return pd.Series(got).groupby(x).transform("mean").to_numpy() / (share * n)


@cache
def fixed(field: str) -> np.ndarray:
    return door.hours(field).to_numpy()


def carried(close: pd.DataFrame, quarter: np.ndarray) -> np.ndarray:
    return close.groupby(quarter).ffill().to_numpy()


def book(close, score, wait=WAIT, share=SHARE, clock=CLOCK, steady=False) -> pd.DataFrame:
    """Hourly result of the summed book. steady: stakes put back to their size every hour for nothing."""
    quarter = (close.index - SEC).to_period("Q").asi8
    px, full, n = close.to_numpy(), carried(close, quarter), close.shape[1]
    at = {c: k for k, c in enumerate(close.columns)}
    row = {t: k for k, t in enumerate(close.index)}
    end = {q: np.flatnonzero(quarter == q)[-1] for q in np.unique(quarter)}
    step = {s: np.zeros((len(close) + 1, n)) for s in (1, -1)}  # change of the coins held, by side
    parts = PARTS * len(clock) / len(CLOCK)
    lost = 0
    for t, s in score.items():
        if t.hour not in clock:
            continue
        h = row[t] + wait
        q = quarter[row[t]]
        if h >= end[q]:
            continue
        j = np.array([at[c] for c in s.index])
        for side in (1, -1):
            stake = top(side * s.to_numpy(), share) * 0.5 / parts
            lost += int((np.isnan(px[h, j]) & (stake > 0)).sum())
            unit = np.nan_to_num(stake / (1.0 if steady else px[h, j]))
            unit = np.where(np.isnan(px[h, j]), 0, unit)
            np.add.at(step[side], (h, j), side * unit)
            np.add.at(step[side], (min(h + HELD, end[q]), j), -side * unit)
    hold = {}
    for side in (1, -1):
        u = np.cumsum(step[side][:-1], axis=0)
        u[np.abs(u) < 1e-15] = 0
        want = pd.DataFrame(np.where(np.isnan(px), np.nan, u))  # no bar, no trade: wait for one
        want.iloc[list(end.values())] = 0.0
        hold[side] = want.ffill().fillna(0).to_numpy()
    first = np.r_[True, np.diff(quarter) != 0]
    before = np.where(first[:, None], np.nan, np.vstack([np.full(n, np.nan), full[:-1]]))
    gain = np.nan_to_num(full / before - 1 if steady else full - before)
    worth = np.ones_like(full) if steady else np.nan_to_num(full)
    was = {s: np.vstack([np.zeros(n), u[:-1]]) for s, u in hold.items()}
    net, net_was = hold[1] + hold[-1], was[1] + was[-1]
    trade = np.abs(net - net_was) * worth
    half = np.nan_to_num(fixed("hs"), nan=door.hours("hs").stack().quantile(0.99))
    d = {"long": (was[1] * gain).sum(1), "short": (was[-1] * gain).sum(1)}
    for s, k in ((1, "fund long"), (-1, "fund short")):
        d[k] = -(was[s] * worth * fixed("funding")).sum(1)
    d["traded"], d["cost"] = trade.sum(1), (trade * (FEE + half)).sum(1)
    d["gross"] = (np.abs(net) * worth).sum(1)
    out = pd.DataFrame(d, close.index)
    out["gain"], out["funding"] = out.long + out.short, out["fund long"] + out["fund short"]
    out["after"] = out.gain - out.cost + out.funding
    out["twice"] = out.after - out.cost
    out.attrs["unfilled"] = lost
    out.attrs["by coin"] = pd.Series(
        (net_was * (gain - worth * fixed("funding")) - trade * (FEE + half)).sum(0), close.columns
    )
    return out


def counted(b: pd.DataFrame) -> pd.DataFrame:
    """Quarters with at least one position, with all their days."""
    q = (b.index - SEC).to_period("Q")
    out = b[pd.Series(b.gross.to_numpy()).groupby(q.asi8).transform("max").to_numpy() > 0].copy()
    out.attrs = {}
    return out


def figures(b: pd.DataFrame) -> dict:
    b = counted(b)
    day = b.groupby((b.index - SEC).normalize()).sum()
    week = day.after.groupby(day.index.to_period("W")).sum()
    year = 365 / len(day) * 100
    curve = b.after.cumsum() * 100
    out = {k: b[k].sum() * year for k in ("gain", "cost", "funding", "after", "twice")}
    out |= {
        "ratio": day.after.mean() / day.after.std() * 365**0.5,
        "t week": week.mean() / week.std() * len(week) ** 0.5,
        "swing": day.after.std() * 365**0.5 * 100,
        "worst": (curve - curve.cummax().clip(lower=0)).min(),
        "long": (b.long + b["fund long"]).sum() * year,
        "short": (b.short + b["fund short"]).sum() * year,
        "a day": b.traded.sum() / len(day) * 100,
        "days": len(day),
    }
    return out


def quarters(b: pd.DataFrame) -> pd.Series:
    b = counted(b)
    return b.after.groupby((b.index - SEC).to_period("Q")).sum() * 100


def show(rows: dict[str, pd.DataFrame]) -> None:
    print(pd.DataFrame({k: figures(b) for k, b in rows.items()}).T.round(2).to_string())
    print("\nper cent of the stake in each quarter, after all:")
    print(pd.DataFrame({k: quarters(b) for k, b in rows.items()}).T.round(1).to_string())


def lots(k: int) -> pd.Series:
    c = list(door.hours("close").columns)
    return pd.Series(np.random.default_rng(1000 + k).random(len(c)), c)


# ------------------------------------------------------------------------------------- the steps
def probe() -> None:
    c = door.hours("close")
    good = scores(c)
    rng = np.random.default_rng(5)
    t0s = [t for t, _, _ in moments()][200::700]
    for t0 in t0s:
        bad = c.copy()
        later = bad.index > t0
        bad.loc[later] *= np.exp(rng.normal(0, 0.3, (later.sum(), c.shape[1])))
        new = scores(bad)
        same = all(np.allclose(good[t], new[t]) for t in good if t <= t0)
        moved = np.mean([not np.allclose(good[t], new[t]) for t in good if t > t0])
        print(f"{t0}: scores up to it unchanged {same}; later ones changed {moved:.0%}")


def invented(runs: int = 12) -> None:
    real = door.hours("close")
    holes = real.isna().to_numpy()
    quarter = (real.index - SEC).to_period("Q").asi8
    ends = {q: maps.known(pd.Period(ordinal=q, freq="Q").end_time.normalize())[-1]["end"] for q in np.unique(quarter)}
    for strength in (0.0, 0.03):
        rows = {}
        for k in range(runs):
            rng = np.random.default_rng(k)
            e = rng.normal(0, 0.009, real.shape) + rng.normal(0, 0.006, (len(real), 1))
            if strength:  # every hour takes a part of what the circle rose over the day before
                for q, end in ends.items():
                    i = np.flatnonzero(quarter == q)
                    w = maps.owners(end)[0].clip(lower=0)
                    w = w.div(w.sum(axis=1).clip(lower=1e-9), axis=0)
                    j = [real.columns.get_loc(n) for n in w.index]
                    x = e[np.ix_(i, j)]
                    for h in range(24, len(i)):
                        m = x[h - 24 : h].sum(0)
                        pull = w.to_numpy() @ np.maximum(m - m.mean(), 0)
                        x[h] += strength * (pull - pull.mean())
                    e[np.ix_(i, j)] = x
            fake = pd.DataFrame(np.where(holes, np.nan, 100 * np.exp(np.cumsum(e, axis=0))), real.index, real.columns)
            rows[k] = figures(book(fake, scores(fake)))
        d = pd.DataFrame(rows).T[["gain", "cost", "funding", "after", "ratio", "a day"]]
        print(f"\nstrength {strength}: mean and standard error of {runs} walks")
        print(pd.DataFrame({"mean": d.mean(), "error": d.std() / runs**0.5}).T.round(2).to_string())


def main() -> None:
    c = door.hours("close")
    good = scores(c)
    n = pd.Series({t: len(s) for t, s in good.items()})
    q = (n.index - SEC).to_period("Q")
    print("rankings and coins with a score by quarter")
    print(pd.DataFrame({"rankings": n.groupby(q).size(), "first": n.index.to_series().groupby(q).min(), "coins": n.groupby(q).mean().round(1)}).to_string())
    b = book(c, good)
    rows = {"rule": b, "own alone": book(c, scores(c, "own")), "rule, steady stakes": book(c, good, steady=True)}
    show(rows)
    print("\nunfilled orders:", b.attrs["unfilled"], " most held gross:", round(b.gross.max(), 3))
    who = b.attrs["by coin"].sort_values() * 365 / figures(b)["days"] * 100
    print("best names, points a year:\n", who.tail(6).round(2).to_string(), "\nworst:\n", who.head(4).round(2).to_string())
    x = counted(b)
    month = x.after.groupby((x.index - SEC).to_period("M")).sum() * 100
    year = 365 / figures(b)["days"]
    print("months above zero:", (month > 0).mean().round(2), "of", len(month), "; without the two best:", round((month.sum() - month.nlargest(2).sum()) * year, 2))
    print("without the five best names:", round(who.sort_values()[:-5].sum(), 2))
    alive = x[x.gross > 0]
    print("only days from the first to the last position of a quarter:", round(x.after.sum() * 365 / (len(alive) / 24) * 100, 2))
    tw = pd.DataFrame({k: figures(book(c, scores(c, lot=lots(k)))) for k in range(TWINS)}).T
    print("\n20 twins:\n" + tw.describe().loc[["mean", "std", "min", "50%", "max"]].round(2).to_string())
    print("twins at or above the rule, after cost:", int((tw.after >= figures(b)["after"]).sum()))


def looks() -> None:
    c = door.hours("close")
    good = scores(c)
    rows = {"look 1: filled 6 h later": book(c, good, wait=6)}
    rows |= {f"look 2: only {h:02d} UTC": book(c, good, clock=(h,)) for h in CLOCK}
    rows["look 3: thirds"] = book(c, good, share=1 / 3)
    rows["look 4: plain writing"] = book(c, scores(c, "plain"))
    show(rows)


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1]) / "map"
    {"probe": probe, "invented": invented, "main": main, "looks": looks}[sys.argv[2]]()
