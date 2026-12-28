# ruff: noqa: E501
"""Part 6: the account. Ten places a side, whole shares, not hedged, nothing held over night (section 6 of the plan)."""

import gap_common as g
import gap_stats as st
import numpy as np
import pandas as pd


def whole_shares(money, price):
    """Shares for a quarter of a place. The size is fixed before the auction, so it is counted at the limit."""
    return np.floor(np.asarray(money, float) / np.asarray(price, float) + 1e-9)


def run(c: pd.DataFrame, days: pd.DatetimeIndex, size: float, orders_a_side: int | None = None, hedge: np.ndarray | None = None) -> pd.DataFrame:
    """Daily path from the filled cases of the first `orders_a_side` stocks of each side. Returns are fractions of the account of the evening before.

    net and net_2x are the same positions at once and twice the charged cost; hedge = SPY from open to close (SPY against the net exposure)."""
    n = orders_a_side or g.CFG["account"]["places_a_side"]
    c = c[(c["rank"] <= n) & (c["rank"] > 0)].sort_values("di", kind="stable")
    di, s, lim, px, ret, turn = (c[k].to_numpy(float) for k in ("di", "side", "limit", "px", "ret", "turn"))
    li = pd.factorize(c.label.astype(str))[0] if len(c) else np.array([], int)
    edge = np.searchsorted(di, np.arange(len(days) + 1))
    cols = {k: np.zeros(len(days)) for k in ("net", "net_2x", "gross", "long", "short", "n_pos", "account")}
    eq, places = float(size), g.CFG["account"]["places_a_side"]
    for d in range(len(days)):
        a, b = edge[d], edge[d + 1]
        if b > a and eq > 0:
            base = eq if g.BLD["account"]["compounding"] else size
            place = base / places
            usd = whole_shares(place / len(g.RUNGS), lim[a:b]) * px[a:b]
            sg = s[a:b]
            gross = usd @ ret[a:b]
            cost = usd @ g.cost_bp(place, turn[a:b]) / g.BP
            cols["long"][d], cols["short"][d] = usd[sg > 0].sum() / eq, usd[sg < 0].sum() / eq
            if hedge is not None:
                x = -(usd @ sg)
                gross += x * hedge[d]
                cost += abs(x) * g.BLD["account"]["spy_hedge_cost_bp"] / g.BP
            cols["gross"][d], cols["net"][d], cols["net_2x"][d] = gross / eq, (gross - cost) / eq, (gross - 2 * cost) / eq
            cols["n_pos"][d] = len(set(zip(li[a:b][usd > 0], sg[usd > 0], strict=True)))
            eq += gross - cost
        cols["account"][d] = eq
    return pd.DataFrame(cols, index=days)


def on_calendar(a: pd.DataFrame, calendar: pd.DatetimeIndex, size: float) -> pd.DataFrame:
    """All sessions: on early closes the account rests (return 0)."""
    r = a.drop(columns="account").reindex(calendar).fillna(0.)
    return r.assign(account=a.account.reindex(calendar).ffill().fillna(size))


def path(r) -> np.ndarray:
    return np.cumprod(1 + np.asarray(r, float))


def describe(a: pd.DataFrame, column: str = "net", rf: np.ndarray | None = None) -> dict:
    r = a[column].to_numpy(float)
    w = path(r)
    yrs = len(r) / 252
    top = np.maximum.accumulate(np.r_[1, w])[1:]
    x = r - (0 if rf is None else rf)
    sd = r.std(ddof=1)
    worst = int(np.argmin(r))
    sharpe = float(x.mean() / x.std(ddof=1) * np.sqrt(252)) if sd > 0 else np.nan
    return {"return a year": float(w[-1] ** (1 / yrs) - 1) if w[-1] > 0 else -1.0, "sum": float(w[-1] - 1), "volatility": float(sd * np.sqrt(252)),
            "largest loss": float((w / top - 1).min()), "sharpe above T-bills": sharpe, "error of the yearly mean": float(st.newey_west(r) * 252),
            "worst day": str(a.index[worst].date()), "worst day return": float(r[worst]), "positions on it": int(a.n_pos.iloc[worst]),
            "by year": {int(y): float(np.prod(1 + v) - 1) for y, v in pd.Series(r, a.index).groupby(a.index.year)}}


def turnover(a: pd.DataFrame, orders: pd.DataFrame, size: float) -> dict:
    """Times the account is turned, exposure, days without order or fill, and the share of the money that finds whole shares (at the first size)."""
    yrs = len(a) / 252
    sent = orders[orders["rank"] <= g.CFG["account"]["places_a_side"]]
    q = size / g.CFG["account"]["places_a_side"] / len(g.RUNGS)
    lim = sent[[f"lim{k}" for k in range(len(g.RUNGS))]].to_numpy(float)
    net = a.long - a.short
    return {"turned long, times a year": float(a.long.sum() / yrs), "turned short": float(a.short.sum() / yrs), "mean net exposure": float(net.abs().mean()),
            "days with net exposure over 40%": float((net.abs() > .4).mean()), "days without an order": int(len(a) - sent.date.nunique()),
            "days without a fill": int((a.n_pos == 0).sum()), "money placed in whole shares": float((whole_shares(q, lim) * lim).sum() / (q * lim.size)) if lim.size else np.nan,
            "orders without a share": float((whole_shares(q, lim) == 0).mean()) if lim.size else np.nan}


def break_even(a: pd.DataFrame, c: pd.DataFrame, days, size: float) -> float:
    """Multiple of the charged cost at which the sum of the daily returns is zero."""
    cost = (a.gross - a.net).sum()
    return float(a.gross.sum() / cost) if cost > 0 else np.nan
