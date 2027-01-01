# ruff: noqa: E501
"""events_flow-r12: from a score to money. Four times a day (00, 06, 12, 18 UTC) the coins are ranked, the highest fifth is
bought and the lowest sold, each such part held for `hold` days; filled ONE HOUR after the ranking. Fully paid: half the
account long, half short, no leverage, a fixed stake (gains are not put back). Equal scores share the stake.
Cost: 5 bp fee and the coin's own half-spread for every dollar traded; funding as paid. Each learning quarter starts and
ends empty. Money is a per cent of the account a year of 365 days of the quarters that count."""
from dataclasses import dataclass

import numpy as np
import pandas as pd
import r12_door as door
import r12_lab as lab

HOUR, DAY = lab.HOUR, lab.DAY
FEE = 5e-4


def scores(bars: pd.DataFrame, make, window: int = 24, only_mapped: bool = True, older: int = 0) -> dict[pd.Timestamp, pd.Series]:
    """make(W, u, names, t, r) -> score of each name. u: move of the window freed of mean and beta; r: the raw move. older: days the map is older than it need be."""
    full = pd.date_range(bars.index.min(), bars.index.max(), freq="h")
    P = np.log(bars.reindex(full).to_numpy(float))
    col = {c: i for i, c in enumerate(bars.columns)}
    listed, out = door.listed(), {}
    there = np.isfinite(P).sum(axis=1) >= lab.LEAST
    for i in np.flatnonzero(there & (full.hour.to_numpy() % 6 == 0)):
        t = full[i]
        last, day = lab.known_before(t) - older * DAY, (t - HOUR).normalize() - DAY
        if i < window or not there[i - window] or last < pd.Timestamp("2021-01-25") or day not in listed.index:
            continue
        W, ok = lab.ties(last), listed.loc[day]
        names = [c for c in (W["owners"] if only_mapped else W["price"]).index if c in W["price"].index and c in col and ok.get(c, False) and np.isfinite(P[i, col[c]]) and np.isfinite(P[i - window, col[c]])]
        if len(names) < lab.LEAST:
            continue
        c = np.array([col[x] for x in names])
        r = P[i, c] - P[i - window, c]
        q, _ = np.linalg.qr(np.column_stack([np.ones(len(c)), door.beta(last).reindex(names).to_numpy()]))
        u = r - q @ (q.T @ r)
        edge = 5 * 1.48 * np.median(np.abs(u))
        out[t] = pd.Series(make(W, np.clip(u, -edge, edge), names, t, r), names)
    return out


def tie(kind: str, turn=None, lot: int | None = None):
    def make(W, u, names, t, r):
        M = W[kind].reindex(index=names, columns=names).fillna(0).to_numpy()
        if lot is not None:
            M = lab.twin(M, names, door.usual().loc[(t - HOUR).normalize() - DAY].reindex(names).to_numpy(), lot)
        s = lab.rows_to_one(M) @ (u if turn is None else turn(u, names, t))
        return np.where(M.sum(axis=1) > 0, s, np.nan)
    return make


def own(W, u, names, t, r):
    return u


def fifths(s: pd.Series, part: float = .2) -> pd.Series:
    """+1 over the highest fifth, -1 over the lowest, in equal stakes that add to one a side; ties share."""
    s = s.dropna().round(12)
    k = part * len(s)
    out = pd.Series(0.0, s.index)
    for sign, v in ((1, -s), (-1, s)):
        lo, n = v.rank(method="min") - 1, v.groupby(v).transform("size")
        out += sign * ((k - lo) / n).clip(0, 1) / k
    return out


@dataclass
class Book:
    gross: pd.Series
    cost: pd.Series
    funding: pd.Series
    traded: pd.Series
    sides: pd.DataFrame

    @property
    def net(self) -> pd.Series:
        return self.gross - self.cost + self.funding

    def line(self, times: float = 1.0) -> dict:
        x = self.net - (times - 1) * self.cost
        d = x.groupby(x.index.normalize()).sum()
        wk = d.groupby(d.index.to_period("W-SUN")).sum()
        m, e = wk.mean(), wk.std(ddof=1) / np.sqrt(len(wk))
        curve = d.cumsum()
        fall = float((curve.cummax().clip(lower=0) - curve).max())
        y = 365 * d.mean()
        return {"year %": 100 * y, "ratio": d.mean() / d.std() * np.sqrt(365), "t": m / e, "largest loss %": 100 * fall}

    def show(self, name: str) -> dict:
        n = self.net.index.normalize().nunique()
        a = lambda s: round(36500 * s.sum() / n, 1)  # noqa: E731
        one, two = self.line(), self.line(2)
        q = (self.net.groupby(self.net.index.to_period("Q")).sum() * 100).round(1)
        row = {"book": name, "before cost": a(self.gross), "cost": a(self.cost), "funding": a(self.funding), "after": round(one["year %"], 1), "ratio": round(one["ratio"], 2), "t": round(one["t"], 1), "loss": round(one["largest loss %"], 1),
               "at twice": round(two["year %"], 1), "long": a(self.sides["long"]), "short": a(self.sides["short"]), "traded a day": round(self.traded.sum() / n, 2)}
        return row | {str(k): v for k, v in q.items()}


def book(bars: pd.DataFrame, s: dict[pd.Timestamp, pd.Series], hold: int, part: float = .2, hs: pd.DataFrame | None = None, pay: pd.DataFrame | None = None, side: int = 0) -> Book:
    """side 1: long only, -1: short only (half of the account), 0: both."""
    hs = door.hours("hs") if hs is None else hs
    pay = door.hours("funding") if pay is None else pay
    when = pd.DatetimeIndex(sorted(s))
    parts = pd.DataFrame({t: fifths(s[t], part) for t in when}).T.reindex(columns=bars.columns).fillna(0.0) / 2
    if side:
        parts = parts.clip(lower=0) if side > 0 else parts.clip(upper=0)
    grid = pd.date_range(when.min(), bars.index.max(), freq="6h")
    n = hold * 4
    out = []
    for q in door.LEARN:
        g = grid[(grid - HOUR).to_period("Q") == q]
        g = g[g + HOUR <= bars.index[(bars.index - pd.Timedelta(seconds=1)).to_period("Q") == q].max()]
        if len(g) < 2:
            continue
        w = parts.reindex(g).fillna(0.0).rolling(n, min_periods=1).sum() / n
        w.iloc[-1] = 0.0  # empty at the end of the quarter
        p = bars.reindex(g + HOUR).ffill()
        move = (p.shift(-1) / p - 1).fillna(0.0).to_numpy()
        cum = pay.fillna(0).cumsum()
        fund = cum.reindex(g + HOUR).ffill()
        fund = (fund.shift(-1) - fund).fillna(0.0).to_numpy()
        v = w.to_numpy()
        step = np.abs(np.diff(v, axis=0, prepend=np.zeros((1, v.shape[1]))))
        price = hs.reindex(g + HOUR).ffill().fillna(2e-3).to_numpy() + FEE
        out.append(pd.DataFrame({"gross": (v * move).sum(1), "cost": (step * price).sum(1), "funding": -(v * fund).sum(1), "traded": step.sum(1), "long": (np.maximum(v, 0) * move).sum(1), "short": (np.minimum(v, 0) * move).sum(1)}, g + HOUR))
    d = pd.concat(out)
    d.index = d.index - pd.Timedelta(seconds=1)
    return Book(d.gross, d.cost, d.funding, d.traded, d[["long", "short"]])


def table(rows: list[dict]) -> None:
    print(pd.DataFrame(rows).to_string(index=False), flush=True)
