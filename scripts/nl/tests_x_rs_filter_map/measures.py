"""Every measure of the plan as a day x stock table, causal: row t uses rows up to t (sections 3, 6
and 7). ``answers`` turns them into the yes/no answers at the base events.

Readings of points the plan leaves open, fixed before any real result:

* SMOOTH as a filter: the five largest daily gains of M over its L-day gain.
* A median split leaves out events with fewer than 100 earlier events of the base (60 for the
  intraday filters); ties are "no".
* EARN needs a results day in the last 280 sessions, otherwise the company's filings are not found
  and the event has no answer.
* The minute-bar measures need values on 95% of the sessions they cover.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.signal import lfilter
from tests_x_rs_onset_map import core
from tests_x_rs_onset_map.core import lag, rolling_sum

from .panel import CONFIG, Events, Panel

SPEC = CONFIG["filters"]
DAILY = ("VOLUME", "UPVOL", "SMOOTH", "POSDAYS", "OWNVOL", "MAXDAY", "EARN", "EARNSIZE", "HIGH52",
         "ALLHIGH", "SECTOR", "MARKET", "SMALL", "OLDMOM", "SALES", "INSIDER", "BREADTH")
INTRADAY = ("NIGHT", "LAST30", "TRENDDAY", "OPENVOL", "CLOSEVOL")
MEDIAN = {"VOLUME": 1, "UPVOL": 1, "SMOOTH": -1, "POSDAYS": 1, "OWNVOL": -1, "MAXDAY": -1,
          "HIGH52": 1, "OLDMOM": 1, **dict.fromkeys(INTRADAY, 1)}     # 1: "yes" is the high side


def mean_of(a: np.ndarray, n: int, least: float = 0.95) -> np.ndarray:
    """Mean of the last n rows over the values present; NaN with fewer than ``least`` x n."""
    good = np.isfinite(a)
    count = rolling_sum(good, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(count >= least * n - 0.5, rolling_sum(np.where(good, a, 0.0), n) / count,
                        np.nan)


def regression(r: np.ndarray, s: np.ndarray, n: int, seen: np.ndarray, least: int):
    """(beta, residual standard deviation with n - 2) of r on s over the last n rows."""
    s = s[:, None]
    count = rolling_sum(seen, n)
    r0, s0 = np.where(seen, r, 0.0), np.where(seen, s, 0.0)
    with np.errstate(invalid="ignore", divide="ignore"):
        mr, ms = rolling_sum(r0, n) / count, rolling_sum(s0, n) / count
        cov = rolling_sum(r0 * s0, n) / count - mr * ms
        var = rolling_sum(s0 * s0, n) / count - ms * ms
        beta = cov / var
        rest = rolling_sum(r0 * r0, n) / count - mr * mr - beta * cov
        sd = np.sqrt(np.maximum(rest, 0.0) * count / (count - 2))
    bad = (count < least - 0.5) | ~(sd > 1e-9)
    return np.where(bad, np.nan, beta), np.where(bad, np.nan, sd)


class Measures:
    def __init__(self, panel: Panel, f: core.Features):
        self.panel, self.f = panel, f
        self.seen = np.isfinite(f.r)
        self.cache: dict = {}

    def _keep(self, key, make):
        if key not in self.cache:
            self.cache[key] = make()
        return self.cache[key]

    # -------------------------------------------------------------------------- price and volume
    def beta(self):
        n = SPEC["own_vol"]
        return self._keep("beta", lambda: regression(self.f.r, self.f.r_spy, n, self.seen,
                                                     int(0.95 * n)))

    def volume_ratio(self):
        if self.panel.dv is None:
            return None
        c = SPEC["ratio"]
        dv = np.where(self.panel.dv > 0, self.panel.dv, np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            return mean_of(dv, c["short"], 0.7) / mean_of(dv, c["long"], 0.9)

    def up_volume(self):
        if self.panel.dv is None:
            return None
        n = SPEC["up_volume"]
        dv = np.where(self.panel.dv > 0, self.panel.dv, np.nan)
        with np.errstate(invalid="ignore"):
            up = np.where(self.f.r > 0, dv, np.where(np.isfinite(dv), 0.0, np.nan))
        with np.errstate(invalid="ignore", divide="ignore"):
            return mean_of(up, n, 0.9) / mean_of(dv, n, 0.9)

    def median_dv(self):
        if self.panel.dv is None:
            return None
        n = SPEC["size"]
        return self._keep("median_dv", lambda: pd.DataFrame(
            np.where(self.panel.dv > 0, self.panel.dv, np.nan)).rolling(
                n, min_periods=int(0.9 * n)).median().to_numpy())

    def positive_days(self, n: int):
        return np.where(self.f.obs >= n, rolling_sum(self.f.d["M"] > 0, n) / n, np.nan)

    def windows(self, t, i, n: int) -> np.ndarray:
        """events x n: the last n daily steps of line M."""
        rows = t[:, None] - np.arange(n)[None, :]
        return self.f.d["M"][rows, i[:, None]]

    def smooth_at(self, t, i, n: int, absolute: bool) -> np.ndarray:
        out = np.full(len(t), np.nan)
        k = SPEC["best_days"]
        for lo in range(0, len(t), 20000):
            part = slice(lo, lo + 20000)
            w = self.windows(t[part], i[part], n)
            if absolute:
                w = np.abs(w)
            top = np.partition(w, n - k, axis=1)[:, n - k:].sum(axis=1)
            total = w.sum(axis=1)
            with np.errstate(invalid="ignore", divide="ignore"):
                out[part] = np.where(total > 0, top / total, np.nan)
        out[self.f.obs[t, i] < n] = np.nan
        return out

    def max_day(self):
        n = SPEC["max_day"]
        return pd.DataFrame(self.f.r).rolling(n, min_periods=n - 2).max().to_numpy()

    def high(self):
        n = SPEC["high"]
        top = pd.DataFrame(self.f.level).rolling(n, min_periods=n - 5).max().to_numpy()
        return self.f.level / top

    def new_high(self):
        """True on a day whose close is the highest of the series so far."""
        level = np.where(np.isfinite(self.f.level), self.f.level, -np.inf)
        before = lag(np.maximum.accumulate(level, axis=0), 1, -np.inf)
        return (level > before) & (self.f.obs >= 1)

    def excess(self, start: int, stop: int):
        """Return from t - start to t - stop minus SPY's."""
        a, b = lag(self.f.level, start), lag(self.f.level, stop)
        spy = self.f.data.spy[:, None]
        return b / a - lag(spy, stop) / lag(spy, start)

    # ----------------------------------------------------------------------------- sector, market
    def sector_line(self):
        """Running log line of the stock's sector (the stock left out) over SPY."""
        def make():
            step = np.log1p(self.f.m) - np.log1p(self.f.r_spy)[:, None]
            return np.cumsum(np.where(np.isfinite(step), step, 0.0), axis=0)
        return self._keep("sector", make)

    def slope(self, x: np.ndarray, w: int) -> np.ndarray:
        u = np.arange(w, dtype=float)[::-1]
        return np.where(self.f.obs >= w - 1, lfilter(u - u.mean(), [1.0], x, axis=0), np.nan)

    def market_distance(self) -> np.ndarray:
        spy, n = self.f.data.spy, SPEC["market_mean"]
        mean = rolling_sum(spy, n) / n
        return np.where(np.arange(len(spy)) >= n - 1, spy / mean - 1.0, np.nan)

    # ----------------------------------------------------------------------------------- results
    def since(self, mask: np.ndarray, cap: int) -> np.ndarray:
        """Sessions since the last True (0 on the day), at most ``cap``; NaN if never."""
        at = np.arange(len(mask))[:, None]
        last = np.maximum.accumulate(np.where(mask, at, -1), axis=0)
        return np.where(last >= 0, np.minimum(at - last, cap), np.nan)

    def since_results(self, cap: int = 10 ** 6):
        return None if self.panel.results is None else self.since(self.panel.results, cap)

    def reaction(self):
        """z of the latest results day (whatever its age; combine with ``since_results``)."""
        def make():
            c = SPEC["results"]
            n = c["first"] - c["last"] + 1
            beta, sd = regression(self.f.r, self.f.r_spy, n, self.seen, c["least"])
            beta, sd = lag(beta, c["last"]), lag(sd, c["last"])
            z = (self.f.r - beta * self.f.r_spy[:, None]) / sd
            on = self.panel.results
            at = np.arange(len(z))[:, None]
            last = np.maximum.accumulate(np.where(on, at, -1), axis=0)
            return np.where(last >= 0, np.take_along_axis(z, np.maximum(last, 0), axis=0), np.nan)
        return None if self.panel.results is None else self._keep("reaction", make)

    # ------------------------------------------------------------------------------- minute bars
    def session_step(self) -> np.ndarray:
        """Log move of M from the first to the last regular trade of the day."""
        m = self.panel.minutes
        with np.errstate(invalid="ignore", divide="ignore"):
            step = np.log(m["last"] / m["first"])
        return step[:, :-1] - step[:, -1:]

    def intraday(self, name: str, frame: int) -> np.ndarray | None:
        m, c = self.panel.minutes, CONFIG["intraday"]
        if m is None:
            return None
        least = c["least_share"]
        with np.errstate(invalid="ignore", divide="ignore"):
            if name == "NIGHT":
                day = self.session_step()
                night = np.where(np.isfinite(day), self.f.d["M"] - day, np.nan)
                gain = self.f.x["M"] - lag(self.f.x["M"], frame)
                return mean_of(night, frame, least) * frame / gain
            if name == "LAST30":
                close = m["last"].copy()
                raw = self.panel.close_raw
                if raw is not None:      # the official close where it is on the bars' price scale
                    good = np.abs(np.log(raw / close[:, :-1])) < c["scale_guard"]
                    close[:, :-1] = np.where(good, raw, close[:, :-1])
                step = np.where(m["half_day"] > 0, np.nan, np.log(close / m["at1530"]))
                # half days are skipped, so fewer sessions may count
                return mean_of(step[:, :-1] - step[:, -1:], c["last30"], 0.85)
            if name == "TRENDDAY":
                step = np.log(m["last"] / m["first"])[:, :-1] ** 2
                n = c["trend_day"]
                return mean_of(step, n, least) / mean_of(m["rv5"][:, :-1], n, least)
            part = m["early_volume" if name == "OPENVOL" else "late_volume"] / m["volume"]
            part = np.where(m["half_day"] > 0, np.nan, part)[:, :-1]
            v = c["volume"]
            return (mean_of(part, v["short"], 0.85)
                    / lag(mean_of(part, v["before"], 0.9), v["short"]))

    # ------------------------------------------------------------------------- filter measures
    def filter_value(self, name: str, e: Events) -> np.ndarray | None:
        """The measure at the events; for sign and yes/no filters 1 or 0; None without the data."""
        t, i, f = e.t, e.i, self.f

        def pick(table):
            return None if table is None else table[t, i].astype(float)

        if name in INTRADAY:
            return pick(self.intraday(name, e.frame))
        if name == "VOLUME":
            return pick(self._keep("volume", self.volume_ratio))
        if name == "UPVOL":
            return pick(self._keep("upvol", self.up_volume))
        if name == "SMOOTH":
            rows = np.maximum(t - e.frame, 0)
            gain = f.x["M"][t, i] - f.x["M"][rows, i]
            w = self.windows(t, i, e.frame)
            k = SPEC["best_days"]
            return np.partition(w, e.frame - k, axis=1)[:, e.frame - k:].sum(axis=1) / gain
        if name == "POSDAYS":
            return pick(self.positive_days(e.frame))
        if name == "OWNVOL":
            return pick(self.beta()[1])
        if name == "MAXDAY":
            return pick(self._keep("maxday", self.max_day))
        if name == "HIGH52":
            return pick(self._keep("high", self.high))
        if name == "OLDMOM":
            return pick(self._keep("old", lambda: self.excess(*SPEC["old"])))
        if name in ("EARN", "EARNSIZE"):
            since = pick(self.since_results())
            if since is None:
                return None
            c = SPEC["results"]
            with np.errstate(invalid="ignore"):
                if name == "EARN":
                    return np.where(since < c["known"], since < c["recent"], np.nan)
                z = pick(self.reaction())
                return np.where((since < c["size_window"]) & np.isfinite(z), z >= c["z"], np.nan)
        if name == "ALLHIGH":
            c = SPEC["all_time"]
            hit = rolling_sum(self._keep("newhigh", self.new_high), c["recent"])[t, i] > 0.5
            return np.where(f.obs[t, i] >= c["closes"] - 1, hit, np.nan)
        if name == "SECTOR":
            return (self.slope(self.sector_line(), SPEC["sector_slope"])[t, i] > 0).astype(float)
        if name == "MARKET":
            v = self.market_distance()[t]
            return np.where(np.isfinite(v), v > 0, np.nan)
        if name == "SMALL":
            size = self.median_dv()
            if size is None:
                return None
            middle = self._keep("size_middle", lambda: _day_median(size, f.eligible))
            return np.where(np.isfinite(size[t, i]), size[t, i] < middle[t], np.nan)
        if name == "SALES":
            v = pick(self.panel.sales_change)
            return None if v is None else np.where(np.isfinite(v), v > 0, np.nan)
        if name == "INSIDER":
            v = pick(self.panel.insider)
            return None if v is None else np.where(np.isfinite(v), v > 0, np.nan)
        if name == "BREADTH":
            if self.panel.breadth is None:
                return None
            middle = self._keep("breadth_middle",
                                lambda: _day_median(self.panel.breadth, f.eligible))
            v = pick(self.panel.breadth)
            return np.where(np.isfinite(v), v > middle[t], np.nan)
        raise KeyError(name)


def _day_median(table: np.ndarray, eligible: np.ndarray) -> np.ndarray:
    out = np.full(len(table), np.nan)
    x = np.where(eligible, table, np.nan)
    rows = np.flatnonzero(np.isfinite(x).any(axis=1))
    out[rows] = np.nanmedian(x[rows], axis=1)
    return out


def earlier_median(value: np.ndarray, t: np.ndarray, sessions: int, least: int,
                   first: int = 0) -> np.ndarray:
    """Per event the median of ``value`` over the events of the ``sessions`` rows before its day
    (its own day left out, none before row ``first``); NaN with fewer than ``least``."""
    out = np.full(len(t), np.nan)
    good = np.isfinite(value) & (t >= first)
    order = np.argsort(t[good], kind="stable")
    at, v = t[good][order], value[good][order]
    for day in np.unique(t):
        a, b = np.searchsorted(at, day - sessions), np.searchsorted(at, day)
        if b - a >= least:
            out[t == day] = np.median(v[a:b])
    return out


def answers(m: Measures, e: Events, names=DAILY) -> dict[str, np.ndarray]:
    """filter -> 1 (yes), 0 (no) or NaN (no answer) per event; filters without data are left out."""
    out, c = {}, CONFIG["median"]
    days = m.f.data.days
    for name in names:
        v = m.filter_value(name, e)
        if v is None:
            continue
        if name in MEDIAN:
            inside = name in INTRADAY
            first = days.searchsorted(pd.Timestamp(CONFIG["intraday"]["medians_from"])) \
                if inside else 0
            middle = earlier_median(v, e.t, c["sessions"],
                                    c["least_intraday" if inside else "least"], int(first))
            with np.errstate(invalid="ignore"):
                yes = v > middle if MEDIAN[name] > 0 else v < middle
            v = np.where(np.isfinite(v) & np.isfinite(middle), yes, np.nan)
        out[name] = v
    return out
