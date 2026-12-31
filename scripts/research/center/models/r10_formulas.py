"""models-r10, sheet 4: the published formulas of WorldQuant in one netted book, none seen alone.

    python r10_formulas.py ma_formulas_worldquant --count | --run

The text of the formulas belongs to WorldQuant (Kakushadze 2015, arXiv 1601.00991, appendix A) and
is not in this repository; the program reads it from the store and prints its hash. A small parser
turns each formula into calls of the functions below. Rows are sessions, columns shares.

Readings (the plainest, where sheet or paper leave something open)
- Formula 56 needs market value and is left out: 100 formulas.
- rank, scale and indneutralize work across the shares that are members on that day (S&P 400, 600).
  Positions are taken only in members from 5 dollars and 2 million dollars a day (63 sessions).
- rank = share of the day's members at or below, ties at their mean. ts_rank likewise in the window.
- ts_argmax, ts_argmin: position in the window, 1 the oldest day. decay_linear: today weighs most.
- min, max with a number: over that many days; with a second series: element by element.
- signedpower keeps the sign. `^` of a negative number to a broken power is no value.
- A window with a gap is no value. The correlation of something that does not move in a full window
  is 0 (ranks over three or four days often stand still; else formulas 96 and 97 never speak).
- adv: mean of the shares traded, not dollars, because the formulas compare it with `volume`.
- Prices: the total-return level from the first day's price on, open, high, low and vwap in their
  ratio to the day's close; volume = dollars traded over that level. A later split moves nothing.
- A suspect close is no signal on its day. Sector, two-digit and three-digit SIC of a share are
  those of its first row in the lists.
- A formula in which all shares are alike on a day takes no position that day.
- A share that ends pays what the panel says the day after; one gone before the fill is not bought.
"""

from __future__ import annotations

import hashlib
import re
import sys

import numpy as np
import pandas as pd
import r10_common as c

SIDE, LOAN = 7.8e-4, 0.0029
WITHOUT = {56}
TEXT = "nl_results/center/ml_door_lot/alpha101.txt"


# ---------------------------------------------------------------- the formulas as text
def split_text(raw: str) -> dict[int, str]:
    """Number -> formula from the plain text of the appendix; page marks and page numbers go."""
    a = raw.index("Alpha#1:")
    b = raw.index("A.1. Functions and Operators")
    lines = [x.strip() for x in raw[a:b].splitlines()]
    keep = [x for x in lines if not x.startswith("=== PAGE") and not re.fullmatch(r"\d{1,2}", x)]
    parts = re.split(r"Alpha#(\d+):", " ".join(keep))[1:]
    return {int(n): t.strip() for n, t in zip(parts[::2], parts[1::2], strict=True)}


TOKEN = re.compile(r"\s*(\d+\.?\d*|\.\d+|[A-Za-z_][\w.]*|\|\||==|[-+*/^<>?:(),])")


def parse(text: str):
    """Formula -> nested tuples. Weakest first: ? : , ||, comparison, + -, * /, sign, ^."""
    tokens, at = [], 0
    text = text.strip()
    while at < len(text):
        m = TOKEN.match(text, at)
        if not m:
            raise ValueError(f"cannot read: {text[at : at + 20]!r}")
        tokens.append(m.group(1).lower())
        at = m.end()
    tokens.append("")
    i = 0

    def take(want=None):
        nonlocal i
        t = tokens[i]
        if want is not None and t != want:
            raise ValueError(f"expected {want!r}, found {t!r}")
        i += 1
        return t

    def level(ops, below):
        def read():
            left = below()
            while tokens[i] in ops:
                op = take()
                left = (op, left, below())
            return left

        return read

    def atom():
        t = take()
        if t == "(":
            x = choice()
            take(")")
            return x
        if re.fullmatch(r"[\d.]+", t):
            return float(t)
        if not t or not t[0].isalpha():
            raise ValueError(f"unexpected {t!r}")
        if tokens[i] != "(":
            return ("name", t)
        take("(")
        args = [choice()]
        while tokens[i] == ",":
            take()
            args.append(choice())
        take(")")
        return ("call", t, *args)

    def power():
        x = atom()
        return ("^", x, sign()) if tokens[i] == "^" and take() else x

    def sign():
        if tokens[i] == "-":
            take()
            return ("neg", sign())
        return power()

    either = level(("||",), level(("<", ">", "=="), level(("+", "-"), level(("*", "/"), sign))))

    def choice():
        x = either()
        if tokens[i] != "?":
            return x
        take()
        yes = choice()
        take(":")
        return ("if", x, yes, choice())

    out = choice()
    if tokens[i]:
        raise ValueError(f"left over: {tokens[i:]}")
    return out


# ---------------------------------------------------------------- the functions
def lagged(x: np.ndarray, k: int) -> np.ndarray:
    out = np.full_like(x, np.nan)
    if k < len(x):
        out[k:] = x[: len(x) - k]
    return out


def over(x: np.ndarray, d: int, step, start) -> np.ndarray:
    """Folds the window of d days ending today; a gap in the window stays a gap."""
    out = start(x)
    for k in range(1, d):
        out = step(out, lagged(x, k), k)
    return out


def ts_sum(x, d):
    return over(x, d, lambda a, b, k: a + b, np.copy)


def ts_prod(x, d):
    return over(x, d, lambda a, b, k: a * b, np.copy)


def ts_min(x, d):
    return over(x, d, lambda a, b, k: np.minimum(a, b), np.copy)


def ts_max(x, d):
    return over(x, d, lambda a, b, k: np.maximum(a, b), np.copy)


def whole(x, d):
    """1 where the window has no gap, else no value."""
    return np.where(np.isfinite(ts_sum(x, d)), 1.0, np.nan)


def ts_arg(x, d, best):
    """Position of the window's extreme, the oldest day is 1; of equals the oldest."""
    top, at = x.copy(), np.full(x.shape, float(d))
    for k in range(1, d):
        b = lagged(x, k)
        better = b >= top if best > 0 else b <= top
        top, at = np.where(better, b, top), np.where(better, d - k, at)
    return at * whole(x, d)


def ts_rank(x, d):
    less, same = np.zeros(x.shape), np.ones(x.shape)
    for k in range(1, d):
        b = lagged(x, k)
        less += b < x
        same += b == x
    return (less + (same + 1) / 2) / d * whole(x, d)


def comoment(x, y, d):
    """Sums of squares and products about the window's own means."""
    mx, my = ts_sum(x, d) / d, ts_sum(y, d) / d
    xx, yy, xy = np.zeros(x.shape), np.zeros(x.shape), np.zeros(x.shape)
    for k in range(d):
        a, b = lagged(x, k) - mx, lagged(y, k) - my
        xx += a * a
        yy += b * b
        xy += a * b
    still = (xx <= 1e-18 * (d * mx * mx + 1e-30)) | (yy <= 1e-18 * (d * my * my + 1e-30))
    return xx, yy, xy, still


def correlation(x, y, d):
    xx, yy, xy, still = comoment(x, y, d)
    out = xy / np.sqrt(xx * yy)
    return np.where(np.isnan(xy), np.nan, np.where(still, 0.0, np.clip(out, -1, 1)))


def covariance(x, y, d):
    return comoment(x, y, d)[2] / (d - 1)


def stddev(x, d):
    return np.sqrt(comoment(x, x, d)[0] / (d - 1))


def decay_linear(x, d):
    total = d * (d + 1) / 2
    return over(x, d, lambda a, b, k: a + b * (d - k) / total, lambda z: z * d / total)


def rank(x):
    return pd.DataFrame(x).rank(axis=1, pct=True).to_numpy()


def scale(x):
    total = np.nansum(np.abs(x), axis=1, keepdims=True)
    return x / np.where(total > 0, total, np.nan)


def neutral(x, group):
    """Less the mean of the group on that day; `group` numbers the shares."""
    ok = np.isfinite(x)
    out = np.full(x.shape, np.nan)
    for g in np.unique(group):
        k = np.flatnonzero(group == g)
        n = ok[:, k].sum(axis=1, keepdims=True)
        out[:, k] = x[:, k] - np.nansum(x[:, k], axis=1, keepdims=True) / np.maximum(n, 1)
    return out


SERIES = {
    "sum": ts_sum,
    "product": ts_prod,
    "stddev": stddev,
    "ts_min": ts_min,
    "ts_max": ts_max,
    "ts_rank": ts_rank,
    "ts_argmax": lambda x, d: ts_arg(x, d, 1),
    "ts_argmin": lambda x, d: ts_arg(x, d, -1),
    "delay": lagged,
    "delta": lambda x, d: x - lagged(x, d),
    "decay_linear": decay_linear,
}


class World:
    """The inputs of the formulas; `member` cuts what is compared across shares."""

    def __init__(self, open_, high, low, close, vwap, volume, returns, member, groups: dict):
        self.names = dict(
            open=open_, high=high, low=low, close=close, vwap=vwap, volume=volume, returns=returns
        )
        self.member, self.groups = member, groups

    def name(self, n: str):
        if n not in self.names:
            m = re.fullmatch(r"adv(\d+)", n)
            if not m:
                raise ValueError(f"unknown name {n}")
            d = int(m.group(1))
            self.names[n] = ts_sum(self.names["volume"], d) / d
        return self.names[n]

    def shared(self, x):
        return np.where(self.member, x, np.nan)

    def value(self, e):
        """Value of a parsed formula; what is not a number is no value."""
        if isinstance(e, float):
            return e
        with np.errstate(all="ignore"):
            x = self._value(e)
        if isinstance(x, float):
            return x
        return np.where(np.isfinite(x), x, np.nan)

    def _value(self, e):
        kind = e[0]
        if kind == "name":
            return self.name(e[1])
        if kind == "neg":
            return -self.value(e[1])
        if kind == "call":
            return self.call(e[1], e[2:])
        if kind == "if":
            q, a, b = (self.value(k) for k in e[1:])
            return np.where(np.isnan(q), np.nan, np.where(q > 0, a, b))
        a, b = self.value(e[1]), self.value(e[2])
        if kind in "+-*/^":
            f = {"+": np.add, "-": np.subtract, "*": np.multiply, "/": np.divide, "^": np.power}
            out = f[kind](a, b)
            return float(out) if np.ndim(out) == 0 else out
        gap = np.isnan(a) | np.isnan(b)
        if kind == "||":
            yes = (a > 0) | (b > 0)
        else:
            yes = {"<": np.less, ">": np.greater, "==": np.equal}[kind](a, b)
        return np.where(gap, np.nan, yes.astype(float))

    def call(self, f: str, args):
        if f == "indneutralize":
            group = args[1][1].split(".")[-1]
            return neutral(self.shared(self.value(args[0])), self.groups[group])
        v = [self.value(a) for a in args]
        if f == "rank":
            return rank(self.shared(v[0]))
        if f == "scale":
            return scale(self.shared(v[0])) * (v[1] if len(v) > 1 else 1.0)
        if f in ("abs", "log", "sign"):
            return {"abs": np.abs, "log": np.log, "sign": np.sign}[f](v[0])
        if f == "signedpower":
            return np.sign(v[0]) * np.abs(v[0]) ** v[1]
        if f in ("min", "max"):
            if not isinstance(v[1], float):
                return (np.minimum if f == "min" else np.maximum)(v[0], v[1])
            f = "ts_" + f
        if f in ("correlation", "covariance"):
            return (correlation if f == "correlation" else covariance)(v[0], v[1], int(v[2]))
        return SERIES[f](v[0], int(v[1]))


# ---------------------------------------------------------------- the book
def positions(score: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Rank of the score across the shares that may be held, less the mean, one unit in all."""
    if np.ndim(score) == 0:
        return np.zeros(ok.shape)
    r = pd.DataFrame(np.where(ok, score, np.nan)).rank(axis=1).to_numpy()
    n = np.isfinite(r).sum(axis=1, keepdims=True)
    x = r - np.nansum(r, axis=1, keepdims=True) / np.maximum(n, 1)
    total = np.nansum(np.abs(x), axis=1, keepdims=True)
    return np.nan_to_num(x / np.where(total > 0, total, np.nan))


def unit(total: np.ndarray) -> np.ndarray:
    """Half the money long, half short."""
    gross = np.abs(total).sum(axis=1, keepdims=True)
    return total / np.where(gross > 0, gross, 1.0)


def netted(w: World, parsed: dict, ok: np.ndarray, say=lambda n: None) -> tuple[np.ndarray, dict]:
    """Sum of the positions of all formulas, and the share of member-days each has a value for."""
    total, have = np.zeros(ok.shape), {}
    for n, e in parsed.items():
        score = w.value(e)
        total += positions(score, ok)
        have[n] = float(np.isfinite(np.where(ok, score, np.nan)).sum() / max(ok.sum(), 1))
        say(n)
    return unit(total), have


def run_book(target, ret, there, paid, bill, gaps, side: float):
    """Daily lead of a book set to the target of day t at the close of t+1. `ret`: daily returns
    without gaps, endings booked; `there`: the share can be traded at that close; `paid`: the day an
    ending is paid out, after it nothing is held; `gaps`: calendar days since the session before.
    Returns lead, money sold short and money traded by day."""
    n = len(ret)
    lead, short, traded = np.zeros(n), np.zeros(n), np.zeros(n)
    held = np.zeros(ret.shape[1])
    for d in range(1, n):
        lead[d] = held @ ret[d] - bill[d] * held[held > 0].sum()
        short[d] = -held[held < 0].sum()
        lead[d] -= short[d] * LOAN * gaps[d] / 365
        now = held * (1 + ret[d])
        want = np.where(there[d], target[d - 1], 0.0)
        # what is gone was paid out: no trade; what does not trade today stays as it is
        stay = ~there[d]
        move = np.where(stay, 0.0, want - now)
        traded[d] = np.abs(move).sum()
        lead[d] -= side * traded[d]
        held = np.where(paid[d], 0.0, np.where(stay, now, want))
    return lead, short, traded


def look(
    target, rival, ret, there, paid, days, bill, first="2017-01-01", last="2021-12-31"
) -> dict:
    """The one look: the netted book, and beside it the last five days turned round."""
    keep = days >= pd.Timestamp(first) - pd.Timedelta(days=10)
    gaps = np.r_[0, np.diff(days.to_numpy()) / np.timedelta64(1, "D")][keep]
    ret, there, paid, day = ret[keep], there[keep], paid[keep], days[keep]
    b = np.asarray(bill)[keep]
    a = day.searchsorted(pd.Timestamp(first))  # the first target counted is that of this session

    def book(t, side):
        t = t[keep].copy()
        t[:a] = 0.0
        x, short, traded = run_book(t, ret, there, paid, b, gaps, side)
        return pd.Series(x, day), traded

    lead, traded = book(target, SIDE)
    other = book(rival, SIDE)[0]
    month, second = c.monthly(lead, first, last), c.monthly(other, first, last)
    active = c.monthly(pd.Series(traded, day), first, last).gt(0).sum()
    hurts = float((month - second).mean())
    money = lead.loc[first:last] + pd.Series(b, day).loc[first:last]
    free = c.monthly(book(target, 0.0)[0], first, last)
    return dict(
        kind="N",
        marked=False,
        tested=c.judge(month, None, hurts, int(active)),
        beside={
            "double_cost": c.judge(
                c.monthly(book(target, 2 * SIDE)[0], first, last), None, hurts, int(active)
            ),  # fmt: skip
            "without_best_year": c.without_best_year(month),
            "largest_loss": c.drop(money),
            "money_a_year": float(money.sum() / (len(month) / 12)),
            "lead_by_year": {
                int(y): float(v) for y, v in month.groupby(month.index.year).sum().items()
            },
            "before_trading_cost_a_year": float(free.mean() * 12),
            "traded_a_day": float(traded[a + 1 :].mean()),
            "rival_lead_a_year": float(second.mean() * 12),
        },
    )


# ---------------------------------------------------------------- the store
def load():
    from quantdesk import us_panel

    p = us_panel.load(
        ["sp400", "sp600"], "2017-01-03", "2021-12-31", fields=["open", "high", "low"]
    )
    days, names = p.close.index, list(p.close.columns)
    assert days[-1] <= c.US_END
    first = p.price.bfill().iloc[0] / p.close.bfill().iloc[0]
    k = first.to_numpy(float)
    close = p.close.to_numpy(float) * k
    o, h, lo = (p.more[f].to_numpy(float) * k for f in ("open", "high", "low"))
    ratio = np.full(close.shape, np.nan)
    base = c.store() / "ext/alpaca_daily/bars/raw"
    files = {f.stem for f in base.glob("*.parquet")}
    without = [n for n in names if n not in files]
    for j, n in enumerate(names):
        if n in files:
            x = pd.read_parquet(base / f"{n}.parquet", columns=["ts", "close", "vwap"],
                                filters=[("ts", "<=", c.US_END)])  # fmt: skip
            x = x.set_index(pd.DatetimeIndex(x.ts).tz_localize(None).normalize())
            x = x[~x.index.duplicated(keep="last")]
            ratio[:, j] = (x.vwap / x.close).reindex(days).to_numpy(float)
    dollars = p.dollar_volume.to_numpy(float)
    volume = dollars / close
    suspect = p.suspect.to_numpy(bool)
    good = [np.where(suspect, np.nan, v) for v in (o, h, lo, close, close * ratio, volume)]
    ret = p.close.pct_change(fill_method=None).to_numpy(float)
    m = pd.read_parquet(
        c.store() / "ext/us_smid_universe/clean/membership.parquet",
        columns=["label", "date", "sector", "sic"],
        filters=[("date", "<=", c.US_END)],
    )
    m = m[m.sic.notna()].sort_values("date").drop_duplicates("label").set_index("label")
    m = m.reindex(names)
    sic = pd.to_numeric(m.sic).fillna(-1).astype(int)
    groups = {
        "sector": pd.factorize(m.sector.astype(object).fillna("none"))[0],
        "industry": (sic // 100).to_numpy(),
        "subindustry": (sic // 10).to_numpy(),
    }
    member = p.member.to_numpy(bool)
    middle = pd.DataFrame(dollars).rolling(63, min_periods=40).median().to_numpy()
    with np.errstate(invalid="ignore"):
        ok = member & ~suspect & (p.price.to_numpy(float) >= 5) & (middle >= 2e6)
    w = World(*good, np.where(suspect, np.nan, ret), member, groups)
    # returns for the book: an ending is paid the session after the last price
    full = np.nan_to_num(ret)
    paid = np.zeros(ret.shape, bool)
    there = np.isfinite(p.close.to_numpy(float))
    ends = p.delisting("by_reason_v1")
    at = {n: j for j, n in enumerate(names)}
    gone = 0
    for label, last in zip(p.ends.label, p.ends["last"], strict=True):
        d = days.searchsorted(pd.Timestamp(last), side="right")
        if d < len(days):
            full[d, at[label]], paid[d, at[label]] = ends[label], True
            gone += 1
    note = {
        "shares": len(names),
        "without a vwap file": len(without),
        "without an industry": int((sic < 0).sum()),
        "share of member-days without vwap": float(np.isnan(ratio[member]).mean()),
        "endings booked": gone,
        "suspect member-days": int((suspect & member).sum()),
    }
    assert np.isfinite(full).all(), "an ending without a payment"
    return w, ok, full, there, paid, days, note


def formulas() -> tuple[dict, str]:
    raw = (c.store() / TEXT).read_text()
    text = split_text(raw)
    assert sorted(text) == list(range(1, 102)), "a formula is missing in the text"
    return {n: parse(t) for n, t in text.items() if n not in WITHOUT}, hashlib.sha256(
        raw.encode()
    ).hexdigest()


def reversal(close: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """The plainest rule of the kind: the last five days' return turned round."""
    return unit(positions(-(close / lagged(close, 5) - 1), ok))


def main(argv: list[str]) -> None:
    card, run, further = c.mode(argv, ["ma_formulas_worldquant"])
    commit = c.release(card, __file__, further) if run else ""
    parsed, digest = formulas()
    w, ok, ret, there, paid, days, note = load()
    target, have = netted(w, parsed, ok, lambda n: n % 20 or print("formula", n, flush=True))
    look_days = days >= "2017-01-01"
    if not run:
        held = (np.abs(target) > 0).sum(axis=1)[look_days]
        year = days[look_days].year
        change = np.abs(np.diff(target[look_days], axis=0)).sum(axis=1)
        print("formulas", len(parsed), "sha256 of the text", digest[:16])
        print(note)
        print("may be held a day, by year", pd.Series(ok[look_days].sum(1)).groupby(year).mean()
              .round().to_dict())  # fmt: skip
        print("held a day, by year", pd.Series(held).groupby(year).mean().round().to_dict())
        thin = {n: round(v, 3) for n, v in have.items() if v < 0.8}
        print("formulas with values on under 80% of the share-days since 2016:", thin)
        print("money the target changes a day (1 = the whole book)", round(float(change.mean()), 3))
        print("days without a position", int((held == 0).sum()), "of", len(held))
        return
    rival = reversal(w.names["close"], ok)
    bill = c.bill_days(days).to_numpy()
    out = look(target, rival, ret, there, paid, days, bill)
    out["beside"]["text_sha256"] = digest
    data = "us_panel (S&P 400, 600), alpaca_daily vwap, formulas of arXiv 1601.00991"
    c.record(card, commit, "2017 to 2021", data, out, further)


if __name__ == "__main__":
    main(sys.argv[1:])
