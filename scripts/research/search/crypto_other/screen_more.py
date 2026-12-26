# ruff: noqa: E501, E731, E402, I001, B008, B023, B007
"""Second round: co05 control, co09 c, co15 (when to trade), co16 (Fed days), co17 (mix)."""
import sys

import numpy as np
import pandas as pd

import base as b
import screen_timing as s
from base import GRID, H

P, RF = s.P, s.RF
LOG = "--log" in sys.argv


def say(i, v, per, text):
    print(i, v, per, text)
    if LOG:
        b.log(i, v, per, text)


def fridays():
    hit = s.expiry(0, 72)
    out = pd.Series(0.0, GRID)
    for f in GRID[(GRID.day_of_week == 4) & (GRID.hour == 8)]:
        if hit[f] == 0:
            out.loc[f: f + 71 * H] = 1.0
    return out


def windows(mask):
    """Mean gross return in bp a window (days with it) by period."""
    x = np.log(P).diff().mean(axis=1).shift(-1)[mask]
    d = x.groupby(x.index.normalize()).sum()
    return " ".join(f"{k}: {d.loc[a:z].mean() * 1e4:.1f} bp (t {d.loc[a:z].mean() / d.loc[a:z].std() * len(d.loc[a:z]) ** .5:.1f})"
                    for k, (a, z) in b.PERIODS.items())


def judge(name, w, idea, var, **kw):
    known = b.daily(b.account(P.loc[b.START:], s.trend28().loc[b.START:], 26)[0])
    k = b.judge(name, P, w, RF, known, **kw)
    say(idea, var, f"{k['from']}..{k['to']}",
        f"net {k['ret']:.1%} S {k['sharpe']:.2f} dd {k['maxdd']:.0%} expo {k['expo']:.0%} | gross {k['gross_y']:.1%} | hold {k['hold_ret']:.1%} S {k['hold_sharpe']:.2f} dd {k['hold_dd']:.0%} | same exposure "
        f"{k['same_expo_ret']:.1%} dd {k['same_expo_dd']:.0%} | alpha {k['alpha']:.1%} t {k['alpha_t']:.1f}, on trend too t {k['alpha_known_t']:.1f} | shift p {k['shift_p']:.2f} | "
        + " ".join(f"{q}: S {k['S ' + q]:.2f}/{k['hold S ' + q]:.2f}" for q in b.PERIODS if 'S ' + q in k) + f" | best year {k['best_year']} {k['best_share']:.0%}")


def mix_c():
    """Half coins, half cash, reset when off by five points; against the same start left alone; no forecast."""
    d = P[P.index.hour == 0].loc[b.START:]
    r = d.pct_change().dropna().mean(axis=1).to_numpy()
    for tag, start in (("2016-04", "2016-04-01"), ("2018-01", "2018-01-01"), ("2020-01", "2020-01-01"), ("2021-11", "2021-11-01")):
        q = r[(d.index[1:] >= start)]
        for band in (0.05,):
            c, m, path, n = 0.5, 0.5, [], 0
            for i, x in enumerate(q):
                c *= 1 + x
                v = c + m
                if abs(c / v - 0.5) > band:
                    cost = abs(c - v / 2) * 26e-4
                    c = m = (v - cost) / 2
                    n += 1
                path.append(c + m)
            a = np.array(path)
            alone = 0.5 + 0.5 * np.cumprod(1 + q)
            y = len(q) / 365.25
            dd = lambda z: (z / np.maximum.accumulate(z) - 1).min()
            say("co09", f"c from {tag}", "to 2024", f"reset {a[-1] ** (1 / y) - 1:.1%} dd {dd(a):.0%}, {n / y:.0f} resets a year | left alone {alone[-1] ** (1 / y) - 1:.1%} dd {dd(alone):.0%} | holding {np.prod(1 + q) ** (1 / y) - 1:.1%}")


def when():
    h = GRID.hour
    say("co15", "a", "2016-04..2024", "21 to 23 UTC, half BTC half ETH: " + windows((h >= 21) & (h < 23) & (GRID >= b.START)))
    print("     BTC and ETH by three-hour block:")
    for k in range(0, 24, 3):
        print(f"      {k:2d}-{k + 3:2d}", windows((h >= k) & (h < k + 3) & (GRID >= b.START)))
    e = s.protect(True)
    vals = {}
    for tag, up, down in (("00 UTC", 0, 0), ("buys 21, sales 23 UTC", -3, -1)):
        w = pd.Series(np.nan, GRID)
        prev = 1.0
        for t, x in e.items():
            if x != prev:
                w[t + (up if x > prev else down) * H] = x
                prev = x
        w[b.START] = 1.0
        t = s.both(w.loc[b.START:].ffill().reindex(GRID))
        vals[tag] = b.stats(b.account(P.loc[b.START:], t.loc[b.START:], 26)[0])
    say("co15", "a", "2016-04..2024", " | ".join(f"{k}: {v['ret']:.1%} dd {v['maxdd']:.0%}" for k, v in vals.items()) + " (decision then known 21 h before a buy, 23 h before a sale)")


def main():
    judge("control", s.both(fridays()), "co05", "c")
    mix_c()
    when()
    e = s.both(s.protect(True).reindex(GRID, method="ffill"))
    judge("mix", (e + s.trend28()) / 2, "co17", "a")
    ev = pd.read_parquet(b.STORE / "ext/calendars/clean/events.parquet", columns=["event", "date"])
    ev = ev[(ev["event"] == "FOMC_SCHEDULED") & (ev["date"] >= b.START) & (ev["date"] < b.COIN_END)]
    d = pd.DatetimeIndex(ev["date"])
    at = (d.normalize() + pd.Timedelta(hours=14)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None)
    for v, a, z in (("a", -24, 0), ("b", 0, 24)):
        w = pd.Series(0.0, GRID)
        for t in at:
            w.loc[t + a * H: t + (z - 1) * H] = 1.0
        judge("fed", s.both(w), "co16", v)


if __name__ == "__main__":
    main()
