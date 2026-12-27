# ruff: noqa: E501
"""Second agent's own panel, book and comparisons (US23 rebuild), independent of ``engine.py``.

Everything ends on 2021-12-31: the panel is loaded with that end. Signal on the last session of a month,
fill at the close of the next session, first return the session after.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import universes, us_panel

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks/v2")
END = "2021-12-31"
SETS = {"S": ["sp400", "sp600"], "M": ["sp400"], "C": ["sp600"], "R": ["r2000"]}
NOT = {"Financials", "Real Estate", "Funds & Trusts", "Shell & Blank Check"}


class Panel:
    def __init__(self, tag: str, table: str = "by_reason_v1"):
        p = us_panel.load(SETS[tag], start="2017-01-03", end=END, lookback=252, extra=["SPY"])
        assert p.close.index[-1] <= pd.Timestamp(END)
        self.tag, self.days = tag, p.close.index
        self.spy = p.close["SPY"].pct_change().fillna(0.0)
        names = [c for c in p.close.columns if c != "SPY"]
        self.names = pd.Index(names)
        close = p.close[names]
        member = p.member[names].to_numpy().copy()
        if tag == "R":  # outside the S&P 1500 on the day
            o = us_panel.load(["sp400", "sp600"], start="2017-01-03", end=END, lookback=252)
            both = [c for c in names if c in o.member.columns]
            member[:, self.names.get_indexer(both)] &= ~o.member[both].to_numpy()
            big = universes.interval_mask(universes.intervals("sp500", STORE), self.days)
            both = [c for c in names if c in big.columns]
            member[:, self.names.get_indexer(both)] &= ~big[both].to_numpy(bool)
        self.member = member
        self.price = p.price[names].to_numpy()
        self.suspect = p.suspect[names].to_numpy()
        ret = close.ffill().pct_change(fill_method=None).to_numpy().copy()
        have = close.notna().to_numpy()
        ret[~have] = 0.0  # a day without a bar inside the series
        pay = p.delisting(table)
        self.gone = np.zeros(len(names), int) + len(self.days)
        for j, n in enumerate(names):
            if n in pay:
                k = np.flatnonzero(have[:, j])[-1] + 1
                if k < len(self.days):
                    ret[k, j] = pay[n]
                    self.gone[j] = k  # worth cash from the evening of day k
        self.ret = np.nan_to_num(ret)
        r = close.pct_change(fill_method=None)
        self.vol = r.rolling(252, min_periods=200).std().to_numpy()
        self.mom = (close.shift(21) / close.shift(252) - 1).to_numpy()
        self.r1y = (close / close.shift(251) - 1).to_numpy()
        self.adv = p.dollar_volume[names].rolling(63, min_periods=40).median().to_numpy()
        self.close = close.to_numpy()
        rf = pd.read_csv(STORE / "meta/rates.csv", parse_dates=[0], index_col=0).loc[:END]
        self.rf = rf["dtb3"].reindex(self.days, method="ffill") / 100 / 252
        # company number and sector of the day the list was public
        m = pd.read_parquet(
            STORE / "ext/us_smid_universe/clean/membership.parquet",
            columns=["label", "date", "known_from", "cik", "sector", "industry", "sic"],
            filters=[("date", "<=", pd.Timestamp(END))],
        )
        m = m[m["label"].isin(names) & (m["known_from"] <= pd.Timestamp(END))]
        self.info = m.sort_values("known_from")
        d = pd.Series(self.days)
        last = d.groupby(d.dt.to_period("M")).last()
        first = self.days.get_loc(d[d >= "2016-12-30"].iloc[0])
        self.signals = [self.days.get_loc(x) for x in last if self.days.get_loc(x) >= first]
        if self.signals[-1] >= len(self.days) - 2:
            self.signals = self.signals[:-1]
        f = pd.read_parquet(OUT / "filings.parquet")
        self.f = f
        self._cache = {}

    def at(self, t: int, max_age: int = 300) -> pd.DataFrame:
        """All members on session ``t`` with what was public at 16:00 New York."""
        if t in self._cache:
            return self._cache[t]
        day = self.days[t]
        cut = (day + pd.Timedelta(hours=16)).tz_localize("America/New_York").tz_convert("UTC")
        j = np.flatnonzero(self.member[t])
        x = pd.DataFrame(
            {
                "j": j,
                "label": self.names[j],
                "price": self.price[t, j],
                "adv": self.adv[t, j],
                "vol": self.vol[t, j],
                "mom": self.mom[t, j],
                "r1y": self.r1y[t, j],
                "suspect": self.suspect[t, j],
            }
        )
        i = self.info[self.info["known_from"] <= day].drop_duplicates("label", keep="last")
        x = x.merge(i[["label", "cik", "sector", "industry", "sic"]], on="label", how="left")
        f = self.f[(self.f["accepted"] < cut)].drop_duplicates("cik", keep="last")
        f = f[(day - f["period"]).dt.days <= max_age]
        x = x.merge(f, on="cik", how="left").set_index("j", drop=False)
        ok = (
            (x["price"] >= 5)
            & (x["adv"] >= 3e6)
            & x["vol"].notna()
            & ~x["suspect"]
            & x["sector"].notna()
        )
        self._cache[t] = x[ok]
        return self._cache[t]


def cost(adv):
    return np.where(adv >= 100e6, 5e-4, np.where(adv >= 15e6, 15e-4, 20e-4))


def run(p: Panel, books: dict[int, dict], times: float = 1.0, lag: int = 1):
    """``books``: signal session -> {column: weight}. Returns daily net returns and turnover a year (one way)."""
    n = len(p.days)
    w = np.zeros(len(p.names))
    cash = 1.0
    out, traded = np.zeros(n), 0.0
    todo = {t + lag: b for t, b in books.items()}
    start = min(todo)
    for t in range(start, n):
        if t > start or w.any():
            g = 1 + p.ret[t]
            v = float((w * g).sum() + cash)
            out[t] = v - 1
            w = w * g / v
            cash /= v
            gone = (p.gone == t) & (w > 0)
            cash += w[gone].sum()
            w[gone] = 0.0
        if t in todo:
            new = np.zeros_like(w)
            for j, x in todo[t].items():
                if p.gone[j] > t:  # still trades at the fill
                    new[j] = x
            move = np.abs(new - w)
            c = float((move * cost(np.nan_to_num(p.adv[t], nan=0.0))).sum()) * times
            traded += move.sum() / 2
            out[t] = (1 + out[t]) * (1 - c) - 1
            w, cash = new, 1 - new.sum()
    s = pd.Series(out[start + 1 :], index=p.days[start + 1 :])
    s.attrs["turn"] = traded / (len(s) / 252)
    return s


def pick(score: pd.Series, held: set, n=40, keep=80) -> list:
    """The best n, a holding stays while it ranks in the best ``keep``."""
    order = list(score.sort_values(ascending=False, kind="stable").index)
    stay = [j for j in order[:keep] if j in held][:n]
    new = [j for j in order if j not in held][: n - len(stay)]
    return stay + new


def nw(y, x=None, lags=21):
    """Yearly intercept (alpha), its t with Newey-West errors, and beta."""
    y = np.asarray(y, float)
    X = (
        np.ones((len(y), 1))
        if x is None
        else np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    )
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    u = X * (y - X @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ s @ inv))
    return b[0] * 252, b[0] / se[0], se[0] * 252, b[1:]


def line(s):
    c = (1 + s).cumprod()
    return dict(
        ret=c.iloc[-1] ** (252 / len(s)) - 1,
        vol=s.std() * 252**0.5,
        loss=(c / c.cummax().clip(lower=1) - 1).min(),
    )
