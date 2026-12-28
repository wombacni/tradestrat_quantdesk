# ruff: noqa: E501
"""ml_setting_persistence, part 2: the compared books, D, F and K, repetitions, verdicts, and the blocks without a verdict.

Every function carries a leading axis of worlds, so that the real run (one world) and the table of chances (thousands) go
through the same lines. Row m of a series is the holding period from the fill of month m-1 to the fill of month m. The
choice made at the last fill of year y-1 is row "January y"; it sees the periods that ended one fill earlier.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from books import YEAR, Unit

FAMILY_PARTS = ("industries", "countries", "factors", "futures")
ONE_MONTH = "the one-month setting"
AGE = 10                        # years between a fresh and an old choice


# ------------------------------------------------------------------------------- the books of one unit
@dataclass
class Paths:
    """Monthly net returns by book, worlds x months, NaN outside the book's life; "singles" has the settings as third axis.
    window: months of D (from the first full year of the choice on); window_old: months in which the old choice exists too."""

    years: np.ndarray               # calendar year of each month
    window: np.ndarray
    window_old: np.ndarray
    net: dict = field(default_factory=dict)
    turnover: dict = field(default_factory=dict)
    pick: dict = field(default_factory=dict)       # worlds x months, index of the setting held


def choose(net: np.ndarray, year_rows: np.ndarray, length: int | None) -> np.ndarray:
    """Setting with the highest sum of the last `length` months known one fill before each trade; None: of all months.
    argmax takes the first of equals: the shorter look-back."""
    total = np.concatenate([np.zeros_like(net[:, :1]), np.cumsum(net, 1)], 1)
    hi = year_rows - 1
    past = total[:, hi] if length is None else total[:, hi] - total[:, hi - length]
    return past.argmax(2)


def hold_choice(u: Unit, gross, held, first, mult) -> tuple[np.ndarray, np.ndarray]:
    """Net return and turnover of a path that holds setting held[world, month]; bought from cash at month `first`."""
    t = np.arange(first, gross.shape[1])
    turn, earned = np.full(held.shape, np.nan), np.full(held.shape, np.nan)
    turn[:, first] = u.trades.enter[first, held[:, first]]
    turn[:, first + 1:] = u.trades.pair[t[1:], held[:, first:-1], held[:, first + 1:]]
    earned[:, first:] = np.take_along_axis(gross[:, first:], held[:, first:, None], 2)[..., 0]
    return earned - mult * u.bps / 1e4 * turn, turn


def paths(u: Unit, gross: np.ndarray, cfg: dict, mult: float = 1.0, ks: tuple | None = None) -> Paths:
    """Average, yearly choice, old choice, choice made once, choice from all past. gross: worlds x months x settings."""
    ks = tuple(range(gross.shape[2])) if ks is None else tuple(ks)
    rate, length, t = mult * u.bps / 1e4, cfg["choice_months"], gross.shape[1]
    net = gross - rate * u.trades.own
    rows = np.flatnonzero(u.months.month == 1)
    rows = rows[rows - 1 >= length]
    month = np.arange(t)
    p = Paths(np.asarray(u.months.year), month >= rows[0], month >= (rows[AGE] if len(rows) > AGE else t))

    part = np.zeros((t, gross.shape[2]))
    part[:, ks] = 1 / len(ks)                                             # the mean of the positions, netted, not scaled again
    p.turnover["average"] = np.broadcast_to(u.trades.path(part, 0), gross.shape[:2])
    p.net["average"] = gross[:, :, ks].mean(2) - rate * p.turnover["average"]
    p.net["singles"] = net[:, :, ks]

    now = np.searchsorted(rows, month, side="right") - 1                  # number of the choice in force
    yearly, ever = (np.asarray(ks)[choose(net[:, :, ks], rows, n)] for n in (length, None))
    p.pick = {"choice": yearly[:, np.clip(now, 0, None)], "old": yearly[:, np.clip(now - AGE, 0, None)],
              "once": np.repeat(yearly[:, :1], t, 1), "all past": ever[:, np.clip(now, 0, None)]}
    for name, held in p.pick.items():
        window = p.window_old if name == "old" else p.window
        if window.any():
            p.net[name], p.turnover[name] = hold_choice(u, gross, held, int(np.argmax(window)), mult)
    return p


def shrunk(u: Unit, gross: np.ndarray, p: Paths, cfg: dict, mult: float) -> tuple[np.ndarray, np.ndarray]:
    """Position = W x choice + (1 - W) x average, W from the same 120 months as the choice, bought at the first choice."""
    worlds, t, k = gross.shape
    rate, length = mult * u.bps / 1e4, cfg["choice_months"]
    net = gross - rate * u.trades.own
    out, weight = np.full((worlds, t), np.nan), np.full((worlds, t), np.nan)
    first, years = int(np.argmax(p.window)), length // 12
    for r in range(worlds):
        for j in range(first, t, 12):
            x = net[r, j - 1 - length:j - 1].reshape(years, 12, k).sum(1)
            seen = x.mean(0).var(ddof=1)
            noise = (x - x.mean(1, keepdims=True)).var(0, ddof=1).mean() / years
            weight[r, j:j + 12] = max(0.0, 1 - noise / seen) if seen > 0 else 0.0
        w = weight[r, :, None]
        part = np.nan_to_num(w * (np.arange(k) == p.pick["choice"][r][:, None]) + (1 - w) / k)
        out[r, first:] = ((part * gross[r]).sum(1) - rate * u.trades.path(part, first))[first:]
    return out, weight


# ------------------------------------------------------------------------------- differences at volatility one, and their error
def volatility(x: np.ndarray) -> np.ndarray:
    """Yearly, n - 1, over axis 1 (months)."""
    return x.std(1, ddof=1, keepdims=True) * YEAR


def at_volatility_one(x: np.ndarray) -> np.ndarray:
    return x / volatility(x)


def by_year(x: np.ndarray, years: np.ndarray, calendar: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Sum and count of the months of each calendar year, only years in which all twelve months exist."""
    s, n = np.zeros((len(x), len(calendar))), np.zeros((len(x), len(calendar)))
    for i, y in enumerate(calendar):
        z = x[:, years == y]
        if z.shape[1] == 12:
            full = np.isfinite(z).all(1)
            s[:, i], n[:, i] = np.where(full, z.sum(1), 0), np.where(full, 12, 0)
    return s, n


def estimate(sums: np.ndarray, counts: np.ndarray, cfg: dict) -> dict:
    """12 x mean over unit-months; error with a calendar year of all units as one cluster, neighbours at lags 1 and 2.
    sums, counts: worlds x units x calendar years (all years in a row, zero where nothing exists)."""
    n = counts.sum((1, 2))
    with np.errstate(all="ignore"):
        d = 12 * sums.sum((1, 2)) / n
        e = (12 * sums - counts * d[:, None, None]).sum(1)
        v = (e ** 2).sum(1)
        for lag, w in enumerate(cfg["error"]["lag_weights"], 1):
            v = v + 2 * w * (e[:, lag:] * e[:, :-lag]).sum(1)
        se = np.sqrt(np.maximum(v, 0)) / n
    q = cfg["error"]["multiplier"]
    return {"value": d, "se": se, "lo": d - q * se, "hi": d + q * se, "unit_years": n / 12}


class Table:
    """Differences by unit and calendar year; one line per comparison, filled unit after unit."""

    def __init__(self, units: list[Unit], cfg: dict):
        self.units, self.cfg = units, cfg
        self.calendar = np.arange(min(u.months[0].year for u in units), max(u.months[-1].year for u in units) + 1)
        self._cells: dict = {}

    def __contains__(self, name):
        return name in self._cells

    def add(self, name: str, u: int, x: np.ndarray):
        s, n = by_year(x, np.asarray(self.units[u].months.year), self.calendar)
        if name not in self._cells:
            shape = (len(x), len(self.units), len(self.calendar))
            self._cells[name] = (np.zeros(shape), np.zeros(shape))
        self._cells[name][0][:, u], self._cells[name][1][:, u] = s, n

    def compare(self, name: str, u: int, a: np.ndarray, b: np.ndarray, months: np.ndarray):
        """a minus b, each first divided by its own realised volatility over exactly these months. b may be several books
        (worlds x months x books): each at volatility one, then their mean."""
        x = np.full(a.shape, np.nan)
        one, other = at_volatility_one(a[:, months]), at_volatility_one(b[:, months])
        x[:, months] = one - (other.mean(2) if other.ndim == 3 else other)
        self.add(name, u, x)

    def get(self, name: str, units=None, years=None) -> dict:
        s, n = self._cells[name]
        units = np.ones(len(self.units), bool) if units is None else np.asarray(units)
        years = np.ones(len(self.calendar), bool) if years is None else np.asarray(years)
        keep = units[None, :, None] & years[None, None, :]
        return estimate(np.where(keep, s, 0), np.where(keep, n, 0), self.cfg)

    def by_calendar_year(self, name: str) -> tuple[np.ndarray, np.ndarray]:
        s, n = self._cells[name]
        with np.errstate(all="ignore"):
            return 12 * s.sum(1) / n.sum(1), (n > 0).sum(1)


def six(cfg: dict) -> tuple:
    return tuple(i for i, lb in enumerate(cfg["lookbacks"]) if lb != 1)


def primary(units: list[Unit], worlds, cfg: dict, mult: float = 1.0, look=None) -> tuple[Table, list[Paths]]:
    """D, F and K of every unit; D and F also with six settings. `worlds`: gross returns unit by unit.
    look(table, number, paths), if given, is called for each unit instead of keeping its paths (thousands of worlds)."""
    tab, kept = Table(units, cfg), []
    for i, (u, g) in enumerate(zip(units, worlds, strict=True)):
        for ks, tag in ((None, ""), (six(cfg), " six")):
            p = paths(u, g, cfg, mult, ks)
            tab.compare("D" + tag, i, p.net["choice"], p.net["average"], p.window)
            if p.window_old.any():
                tab.compare("F" + tag, i, p.net["choice"], p.net["old"], p.window_old)
            if ks is None:
                tab.compare("K", i, p.net["choice"], p.net["singles"], p.window)
                x = np.full(p.net["average"].shape, np.nan)
                x[:, p.window] = at_volatility_one(p.net["average"][:, p.window])
                tab.add("Sharpe of the average", i, x)
                if look:
                    look(tab, i, p)
                else:
                    kept.append(p)
    return tab, kept


def repetitions(tab: Table, which: str = "D") -> dict:
    """The estimate without each part: four families, then the one-month setting."""
    out = {f: tab.get(which, [u.family != f for u in tab.units]) for f in FAMILY_PARTS}
    out[ONE_MONTH] = tab.get(which + " six")
    return out


# ------------------------------------------------------------------------------- section 4
def verdict(d: dict, k: dict, reps: dict, earned: float, cfg: dict) -> dict:
    """First question, one world. d, k: value/se/lo/hi; reps: part -> the same; earned: Sharpe ratio of the average."""
    above, small, picks = d["lo"] > 0, d["hi"] < cfg["margin"], k["lo"] > 0
    raw = (2 if small else 1) if above and picks else 3 if above else 2 if small else 3
    hangs = []
    if raw == 1:
        hangs = [n for n, r in reps.items() if not r["value"] > cfg["middle"]]
    elif raw == 2:
        hangs = [n for n, r in reps.items() if not r["value"] < cfg["middle"]]
    number = 3 if hangs else raw
    if hangs:
        text = "undecided, hangs on " + ", ".join(hangs)
    elif raw == 1:
        text = "choosing pays: choosing from past data beats the average, and because it picks well"
    elif raw == 2 and above:
        text = "better, but by less than is worth having (counts as 2, take the average)"
    elif raw == 2:
        text = "take the average: on average over these groups and years a gain worth having is ruled out"
        if d["hi"] < 0:
            text += "; choosing is worse"
    elif above:
        text = "undecided: D is above zero, but not because the choice picks well"
    else:
        text = "undecided"
    return {"verdict": number, "before_repetitions": raw, "hangs_on": hangs, "text": text, "sharpe_of_the_average": earned,
            "said": [] if earned > 0 else ["the rules themselves earned nothing after costs"],
            "claims": {"choosing beats the average": "supported" if number == 1 else "not supported",
                       "choosing beats the average by a gain worth having": "refuted" if number == 2 else "not refuted"}}


def second_verdict(f: dict, reps: dict) -> dict:
    """Second question: is a fresh choice worth more than one ten years old? Changes no word of the first."""
    shown = bool(f["lo"] > 0)
    hangs = [n for n, r in reps.items() if not r["value"] > 0] if shown else []
    text = "not shown" if not shown else "a fresh choice is worth more" if not hangs else "shown, but hangs on " + ", ".join(hangs)
    return {"shown": shown, "hangs_on": hangs, "text": text,
            "claims": {"a fresh choice is worth more than an old one": "supported" if shown and not hangs else
                       "supported, but it hangs on one part" if shown else "not supported"}}


def verdict_numbers(tab: Table, cfg: dict) -> dict:
    """The verdicts of many worlds. Same rules as `verdict` and `second_verdict`; `why`: what a repetition withdraws."""
    d, k, f, reps, again = tab.get("D"), tab.get("K"), tab.get("F"), repetitions(tab), repetitions(tab, "F")
    above, small, picks = d["lo"] > 0, d["hi"] < cfg["margin"], k["lo"] > 0
    raw = np.where(above & ~picks, 3, np.where(small, 2, np.where(above, 1, 3)))
    fails = {n: np.where(raw == 1, ~(r["value"] > cfg["middle"]), np.where(raw == 2, ~(r["value"] < cfg["middle"]), False)) for n, r in reps.items()}
    shown = f["lo"] > 0
    return {"raw": raw, "number": np.where(np.any(list(fails.values()), 0), 3, raw), "fails": fails, "above_not_picked": above & ~picks,
            "both": above & picks & small, "earned_nothing": ~(tab.get("Sharpe of the average")["value"] > 0),
            "F_shown": shown, "F_hangs": shown & np.any([~(r["value"] > 0) for r in again.values()], 0)}


# ------------------------------------------------------------------------------- section 5
def one(r: dict, w: int = 0) -> dict:
    return {k: float(v[w]) for k, v in r.items()}


def agreement(units, worlds, cfg, mult, draws=2000, seed=7) -> dict:
    """Do two years agree on the ranking? By distance, after and before costs, with a band from random signs of calendar years."""
    bands = {"1-5": (1, 5), "6-10": (6, 10), "11-20": (11, 20), "over 20": (21, 999)}
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], (draws, 300))
    base = min(u.first_year for u in units)
    out = {}
    for tag, m in (("after costs", mult), ("before costs", 0.0)):
        got = {b: [] for b in bands}
        for u, g in zip(units, worlds, strict=True):
            net = g[0] - m * u.bps / 1e4 * u.trades.own
            net = net[np.asarray(u.months.year) >= u.first_year]
            x = net.reshape(-1, 12, net.shape[1]).sum(1)
            x = x - x.mean(1, keepdims=True)
            both = x @ x.T / (x.shape[1] - 1)
            n = len(x)
            apart = np.subtract.outer(np.arange(n), np.arange(n))
            s = signs[:, u.first_year - base:u.first_year - base + n]
            for b, (lo, hi) in bands.items():
                pair = (apart >= lo) & (apart <= hi)
                if pair.any():
                    q = np.where(pair, both, 0) / pair.sum()
                    got[b].append((n, q.sum(), ((s @ q) * s).sum(1)))
        for b, v in got.items():
            if not v:                                                      # no unit with years that far apart
                continue
            n = np.array([a[0] for a in v], float)
            mean = float((n * [a[1] for a in v]).sum() / n.sum())
            null = (n[:, None] * np.array([a[2] for a in v])).sum(0) / n.sum()
            lo, hi = np.quantile(null, [0.05, 0.95])
            out[f"{tag}, {b} years apart"] = {"agreement": mean, "band_lo": float(lo), "band_hi": float(hi), "units": len(v),
                                              "reading": "the settings differ lastingly" if mean > hi else "not shown"}
    return out


def drawdown(r: np.ndarray) -> float:
    level = np.concatenate([[1.0], np.cumprod(1 + r)])
    return float((level / np.maximum.accumulate(level) - 1).min())


def blocks(units, worlds, tab: Table, kept: list[Paths], cfg: dict, mult: float, long_only=None) -> dict:
    """Everything beside the measures. One world. No setting is named."""
    twelve = cfg["lookbacks"].index(cfg["published"])
    spans = {"to 1962": (0, 1962), "1963 to 1992": (1963, 1992), "1993 to 2021": (1993, 9999)}
    table = []
    pooled = {b: np.full((len(units), len(tab.calendar) * 12), np.nan) for b in ("choice", "average")}
    for i, (u, g, p) in enumerate(zip(units, worlds, kept, strict=True)):
        n, now = p.net, p.window
        tab.compare("average minus mean single", i, n["average"], n["singles"], now)
        tab.compare("all past minus average", i, n["all past"], n["average"], now)
        tab.compare("choice minus choice made once", i, n["choice"], n["once"], now)
        s, w = shrunk(u, g, p, cfg, mult)
        tab.compare("shrunk minus average", i, s, n["average"], now)
        for name, (a, b) in spans.items():
            part = now & (p.years >= a) & (p.years <= b)
            if part.any():
                tab.compare(f"D {name}", i, n["choice"], n["average"], part)
        outside = now & ((p.years < 1985) | (p.years > 2009))
        if u.rule == "TS" and outside.any():
            tab.compare("12 months minus average", i, n["singles"][..., twelve], n["average"], outside)
        k = p.pick["choice"][0, now & (u.months.month == 1)]
        vol = {b: float(volatility(n[b][:, now])[0, 0]) for b in pooled}
        at = (p.years - tab.calendar[0]) * 12 + np.asarray(u.months.month) - 1
        for b in pooled:
            pooled[b][i, at[now]] = n[b][0, now] / vol[b]
        table.append({"unit": u.name, "members": u.members, "bps": u.bps * mult, "history_from": u.first_year, "choice_from": int(p.years[now][0]),
                      **one(tab.get("D", [j == i for j in range(len(units))])), "choices": len(k), "changes": int((k[1:] != k[:-1]).sum()),
                      **{f"turnover_{b}": float(1.2 * p.turnover[b][0, now].mean() / vol[b]) for b in pooled},
                      **{f"volatility_{b}": vol[b] for b in pooled}, "shrink_weight": float(np.nanmean(w[0]))})
    loss = {}
    for b, rows in pooled.items():
        r = np.nanmean(rows[:, np.isfinite(rows).any(0)], 0)
        loss[b] = drawdown(r * 0.10 / float(volatility(r[None])[0, 0]))
    out = {
        "1 smoothing and shrinking": {k: one(tab.get(k)) for k in ("average minus mean single", "shrunk minus average")},
        "2 all past, and once": {k: one(tab.get(k)) for k in ("all past minus average", "choice minus choice made once")},
        "3 does the ranking last": {"agreement": agreement(units, worlds, cfg, mult),
                                    "share_of_time_long": {u.name: dict(zip(map(str, cfg["lookbacks"]), map(float, u.long_share), strict=True))
                                                           for u in units if u.long_share is not None}},
        "4 units, periods, changes": {
            "units": table, "periods": {k: one(tab.get(f"D {k}")) for k in spans if f"D {k}" in tab},
            "share_of_choices_that_change": sum(c["changes"] for c in table) / sum(c["choices"] - 1 for c in table)},
        "6 fixed 12 months, own trend outside 1985 to 2009": one(tab.get("12 months minus average")),
        "7 money": {"points_a_year_at_volatility_10": 10 * float(tab.get("D")["value"][0]),
                    "largest_loss_choice": loss["choice"], "largest_loss_average": loss["average"]},
    }
    if long_only:
        lu, lg = long_only
        lt = Table(lu, cfg)
        for i, (u, g) in enumerate(zip(lu, lg, strict=True)):
            p = paths(u, g, cfg, mult)
            lt.compare("D", i, p.net["choice"], p.net["average"], p.window)
            lt.compare("smoothing", i, p.net["average"], p.net["singles"], p.window)
        out["5 long-only"] = {k: one(lt.get(k)) for k in ("D", "smoothing")}
    return out


def report(units, worlds, cfg: dict, long_only=None) -> dict:
    """One world, from monthly books to the finished result. The same for made-up and for real books."""
    out = {"id": "ml_setting_persistence", "settings": cfg["lookbacks"], "said_beforehand": [
        "if the true gain of choosing lies near zero or a little above, the likeliest outcome is 'undecided'",
        "a choice from ten years of data cannot use rankings that change every five years or faster, so 'take the average' does not speak about quicker ways of adapting",
        "it speaks about an average over all groups and over 1941 to 2021, a single group may differ; about these two rules only; industries and factors make up nearly half of the unit-years"]}
    for tag, mult in (("cost once", 1.0), ("cost twice", float(cfg["costs_bps"]["double"]))):
        tab, kept = primary(units, worlds, cfg, mult)
        d, f, k = (one(tab.get(q)) for q in "DFK")
        rd, rf = ({n: one(v) for n, v in repetitions(tab, q).items()} for q in "DF")
        part = {"D": d, "F": f, "K": k, "D_without": rd, "F_without": rf,
                "verdict": verdict(d, k, rd, float(tab.get("Sharpe of the average")["value"][0]), cfg), "second_question": second_verdict(f, rf),
                "D_by_family": {n: one(tab.get("D", [u.family == n for u in units])) for n in FAMILY_PARTS},
                "beside": blocks(units, worlds, tab, kept, cfg, mult, long_only)}
        if mult == 1.0:
            v, n = tab.by_calendar_year("D")
            part["by_year"] = [{"year": int(y), "D": float(a), "units": int(b)} for y, a, b in zip(tab.calendar, v[0], n[0], strict=True) if b]
        out[tag] = part
    out["verdict"], out["second_question"] = out["cost once"]["verdict"], out["cost once"]["second_question"]
    return out
