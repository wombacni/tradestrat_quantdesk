# ruff: noqa: E501
"""Attack on the screen of `ca_club_coins` (round cross_asset-r02). Descriptions of a finished rule, never a new version of it.

    QUANTDESK_STORE=... python skeptic_club.py

Opens Binance spot files up to 2024-12 only (the year is in the file name). Each printed block carries its number of looks.
"""

import os
import re
import zipfile
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"], "ext")
BASE = STORE / "crypto_archive/raw/data/spot/monthly/klines"
GRID = pd.date_range("2020-12-01", "2024-12-31 23:55", freq="5min")
CLUBS = ["ACM", "ASR", "ATM", "BAR", "CITY", "JUV", "LAZIO", "PORTO", "PSG", "SANTOS"]
DAY = 288  # five-minute bars in a day
RNG = np.random.default_rng(20261229)
LOOKS = 0


def look(n, title):
    global LOOKS
    LOOKS += n
    print(f"\n== {title} [looks {n}, sum {LOOKS}]")


def load(coin):
    out = []
    for f in sorted((BASE / f"{coin}USDT" / "5m").glob("*.zip")):
        year = int(re.search(r"-5m-(\d{4})-", f.name)[1])
        if year > 2024:
            continue  # locked
        with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
            out.append(pd.read_csv(h, header=None, usecols=[0, 5, 7], dtype=float))
    x = pd.concat(out)
    x.index = pd.to_datetime(x[0], unit="ms")
    x = x[~x.index.duplicated()].reindex(GRID)
    usd, vol = (np.append(0, x[c].fillna(0).cumsum().to_numpy()) for c in (7, 5))
    n = len(GRID)
    hi = np.minimum(np.arange(n) + 12, n)
    u, v = usd[hi] - usd[:n], vol[hi] - vol[:n]
    p = np.where(v > 1e-9, u / np.where(v > 1e-9, v, 1), np.nan)
    first = int(np.flatnonzero(x[5].notna())[0])
    return p, u, first


def pos(t):
    return ((pd.DatetimeIndex(t) - GRID[0]) // pd.Timedelta(minutes=5)).to_numpy()


def ret(p, i, hold=47 * 12):
    """Return of the rule for windows that begin at bars `i`; NaN outside the data."""
    i = np.asarray(i)
    ok = (i >= 0) & (i + hold < len(p))
    a = np.where(ok, i, 0)
    return np.where(ok, p[np.where(ok, i + hold, 0)] / p[a] - 1, np.nan)


def lump(x, week):
    x = pd.Series(np.asarray(x, dtype=float), index=np.asarray(week)).dropna()
    k = (x - x.mean()).groupby(level=0).sum()
    se = sqrt((k**2).sum() * len(k) / (len(k) - 1)) / len(x)
    return x.mean(), se, 0.5 * erfc(x.mean() / se / sqrt(2)), len(x)


def line(name, x, week):
    m, se, p, n = lump(x, week)
    print(f"{name:62s} n {n:5d} | mean {m * 100:+.2f}% | error {se * 100:.2f} | p {p:.3f} | median {np.nanmedian(x) * 100:+.2f}%")


def main():
    e = pd.read_parquet(STORE / "ca_football/clean/club_screen_cases.parquet")
    m = pd.read_csv(STORE / "ca_football/clean/matches.csv", parse_dates=["utc"])
    m["utc"] = m.utc.dt.tz_localize(None)
    m = m[~m.off]
    week, month = e.kick.dt.strftime("%G-%V").to_numpy(), e.kick.dt.strftime("%Y-%m").to_numpy()
    year = e.kick.dt.year.to_numpy()
    cost = (e.gross - e.net).to_numpy()
    px = {c: load(c) for c in [*CLUBS, "BTC", "CHZ", "OG", "ALPINE"]}
    first = {c: v[2] for c, v in px.items()}
    i = pos(e.entry)
    coin = e.coin.to_numpy()
    kick = {c: np.sort(pos(m[m.coin == c].utc)) for c in CLUBS}

    def quiet(c, s):
        """No match of the club from 24 hours before to 72 hours after the start `s` (as in the screen)."""
        k = kick[c]
        return np.searchsorted(k, np.asarray(s) - DAY, "left") == np.searchsorted(k, np.asarray(s) + 3 * DAY, "right")

    def rule(start, coins=coin):
        out = np.full(len(e), np.nan)
        for c in CLUBS:
            w = coins == c
            s = np.asarray(start)[w]
            r = ret(px[c][0], s)
            out[w] = np.where(s >= first[c] + 7 * DAY, r, np.nan)
        return out

    look(0, "0. Same figures from my own code")
    g = rule(i)
    print("cases", len(e), "| largest difference to the stored gross", np.nanmax(np.abs(g - e.gross)), "| exits moved later", int((e.exit != e.kick - pd.Timedelta(hours=1)).sum()), "| NaN here", int(np.isnan(g).sum()))
    one = e[(e.coin == "PSG") & (e.kick.dt.strftime("%Y-%m-%d") == "2021-03-10")].iloc[0]
    print("one trade:", one[["match", "entry", "exit", "kick", "p0", "p1", "gross", "spread", "net", "before", "out"]].to_dict())
    print("weekday of kick-off", e.kick.dt.day_name().value_counts().to_dict(), "| clubs a week, mean", round(len(e) / len(set(week)), 1))

    look(9, "1. Is it the match? Same coin, same weekday and hour, no match; other coins in the same hours")
    net, gross = e.net.to_numpy(), e.gross.to_numpy()
    same, cnt = np.full(len(e), np.nan), np.zeros(len(e), int)
    every = np.full(len(e), np.nan)
    for j in range(len(e)):
        c = coin[j]
        k = np.array([k for k in range(-8, 9) if k])
        s = i[j] + k * 7 * DAY
        r = np.where((s >= first[c]) & quiet(c, s), ret(px[c][0], s), np.nan)
        cnt[j] = np.isfinite(r).sum()
        if cnt[j]:
            same[j] = np.nanmean(r)
        s = i[j] + np.arange(-60, 61) * DAY
        every[j] = np.nanmean(np.where(s >= first[c], ret(px[c][0], s), np.nan))
    line("match, before costs", gross, week)
    line("same coin, same weekday, +-8 weeks, no match", same, week)
    print("   cases with such a window", int((cnt > 0).sum()), "windows a case", round(cnt[cnt > 0].mean(), 1))
    line("   match minus it", gross - same, week)
    line("same coin, every day within 60 days, match or not", every, week)
    line("   match minus it", gross - every, week)
    others = {}
    for name, only_quiet in (("other clubs WITHOUT a match, same hours", True), ("all other clubs, same hours", False)):
        o = np.full((len(e), len(CLUBS)), np.nan)
        for q, c in enumerate(CLUBS):
            r = np.where((i >= first[c] + 7 * DAY) & (coin != c), ret(px[c][0], i), np.nan)
            o[:, q] = np.where(quiet(c, i), r, np.nan) if only_quiet else r
        have = np.isfinite(o).any(axis=1)
        a = np.full(len(e), np.nan)
        a[have] = np.nanmean(o[have], axis=1)
        others[name] = a
        line(name, a, week)
        line("   match minus them", gross - a, week)
    for c in ("BTC", "CHZ", "OG", "ALPINE"):
        r = np.where(i >= first[c] + 7 * DAY, ret(px[c][0], i), np.nan)
        others[c] = r
        line(f"{c}, same hours", r, week)
        line(f"   match minus {c}", gross - r, week)
    print("-- by year: match before costs | minus same coin | minus same weekday | minus idle clubs | minus all clubs | minus CHZ")
    idle, allc = others["other clubs WITHOUT a match, same hours"], others["all other clubs, same hours"]
    for y in (2021, 2022, 2023, 2024):
        w = year == y
        print(y, " | ".join("{:+.2f} ({:.2f}, n {})".format(*(lambda t: (t[0] * 100, t[1] * 100, t[3]))(lump(x[w], week[w]))) for x in (gross, e.lead.to_numpy(), gross - same, gross - idle, gross - allc, gross - others["CHZ"])))
    w = np.isfinite(others["BTC"]) & np.isfinite(others["CHZ"])
    X = np.column_stack([np.ones(w.sum()), others["BTC"][w], others["CHZ"][w]])
    b = np.linalg.lstsq(X, net[w], rcond=None)[0]
    line(f"net after taking out BTC x {b[1]:.2f} and CHZ x {b[2]:.2f}", net[w] - X[:, 1:] @ b[1:], week[w])

    look(14, "2. The same calendar moved by whole days: where does the rise sit? (mean before costs, windows of the same length)")
    prof = {d: lump(rule(i + d * DAY), week) for d in range(-7, 8)}
    print(" ".join(f"{d:+d}d {v[0] * 100:+.2f}({v[1] * 100:.2f})" for d, v in prof.items()))

    look(4, "3. Placebo draws, mean before costs; pass = the plan's own two conditions met by a made-up calendar")
    N = 2000
    real, lead_real = gross.mean(), e.lead.mean()
    quiet_mean = e.quiet.to_numpy()
    wk_id = np.unique(week, return_inverse=True)[1]
    block = ((e.kick - pd.Timestamp("2021-01-04")).dt.days // 28).to_numpy() + 1
    lists = [[k for k in range(-60, 61) if k and i[j] + k * DAY >= first[coin[j]] and i[j] + k * DAY + 47 * 12 < len(GRID) and quiet(coin[j], i[j] + k * DAY)] for j in range(len(e))]
    table = np.column_stack([rule(i + k * DAY) for k in range(-60, 61)])
    isq = np.zeros((len(e), 121), bool)
    for j, q in enumerate(lists):
        isq[j, np.array(q, int) + 60] = True
    rows = np.arange(len(e))

    def draw(kind):
        if kind == "weeks":  # blocks of four weeks move together by 1 to 8 whole weeks, all clubs alike
            s = RNG.choice([k for k in range(-8, 9) if k], block.max() + 1)[block] * 7
            return table[rows, s + 60]
        if kind == "any day":  # all matches of one calendar week move together by 1 to 60 days, a match there or not
            s = RNG.choice([k for k in range(-60, 61) if k], wk_id.max() + 1)[wk_id]
            return table[rows, s + 60]
        if kind == "idle":  # as before, but only onto days without a match of the club
            s = RNG.integers(-60, 61, wk_id.max() + 1)[wk_id]
            bad = ~isq[rows, s + 60]
            for _ in range(60):
                if not bad.any():
                    break
                s = np.where(bad, RNG.integers(-60, 61, wk_id.max() + 1)[wk_id], s)
                bad = ~isq[rows, s + 60]
            return np.where(bad, np.nan, table[rows, s + 60])
        perm = dict(zip(CLUBS, RNG.permutation(CLUBS), strict=True))  # calendars dealt to other clubs' coins
        while any(a == b for a, b in perm.items()):
            perm = dict(zip(CLUBS, RNG.permutation(CLUBS), strict=True))
        return rule(i, np.array([perm[c] for c in coin]))

    for kind, text in (("weeks", "moved by 1 to 8 whole weeks (four weeks together)"), ("any day", "moved by 1 to 60 days (each week together)"), ("idle", "moved onto days without a match"), ("dealt", "calendars dealt to other clubs' coins")):
        res, ok, late = [], 0, []
        for _ in range(N):
            r = draw(kind)
            mean, _, p, _ = lump(r - cost, week)
            res.append(np.nanmean(r))
            late.append(np.nanmean(r[year >= 2023]))
            ok += p <= 0.05 and np.nanmean(r - quiet_mean) > 0
        res, late = np.array(res), np.array(late)
        print(f"{text:52s} mean {res.mean() * 100:+.2f} sd {res.std() * 100:.2f} 95th {np.quantile(res, 0.95) * 100:+.2f} | as high as {real * 100:.2f}: {(1 + (res >= real).sum()) / (N + 1):.3f} | 2023-24 as high as {gross[year >= 2023].mean() * 100:.2f}: {(1 + (late >= gross[year >= 2023].mean()).sum()) / (N + 1):.3f} | made-up calendars that pass: {ok / N:.3f}")

    look(17, "4. Few cases: years without their best weeks; trimmed on both sides")
    for y in (2021, 2022, 2023, 2024):
        w = year == y
        tot = pd.Series(net[w]).groupby(week[w]).sum().sort_values(ascending=False)
        txt = []
        for n in (0, 1, 2, 3):
            keep = w & ~np.isin(week, tot.index[:n])
            t = lump(net[keep], week[keep])
            txt.append(f"-{n}: {t[0] * 100:+.2f} (p {t[2]:.2f})")
        print(y, "weeks", len(tot), "| without the best weeks", "; ".join(txt), "| best", tot.index[0], f"{tot.iloc[0] * 100:+.0f} points in {int((week == tot.index[0]).sum())} cases")
    for a in (2023,):
        w = year >= a
        line("2023 and 2024 together, net", net[w], week[w])
        tot = pd.Series(net[w]).groupby(week[w]).sum().sort_values(ascending=False)
        for n in (1, 3):
            keep = w & ~np.isin(week, tot.index[:n])
            line(f"   without the best {n} weeks", net[keep], week[keep])
        line("   minus same coin without a match", e.lead[w], week[w])
    line("2022 to 2024, net", net[year >= 2022], week[year >= 2022])
    o = np.argsort(net)
    line("without the ten largest AND the ten smallest", net[o[10:-10]], week[o[10:-10]])
    line("log return, net", np.log1p(net), week)
    for y in (2021, 2022, 2023, 2024):
        t = pd.Series(net[year == y]).groupby(month[year == y]).agg(["sum", "size"])
        print(y, "sum of points by month", (t["sum"] * 100).round().astype(int).to_dict())

    look(4, "5. Error")
    line("net, lumps of months", net, month)
    wm = pd.Series(net).groupby(week).mean()
    line("each week the same weight", wm.to_numpy(), wm.index.to_numpy())
    b = pd.Series(net).groupby(week).agg(["sum", "size"]).to_numpy()
    d = np.array([(lambda z: z[:, 0].sum() / z[:, 1].sum())(b[RNG.integers(0, len(b), len(b))]) for _ in range(5000)])
    print(f"weeks drawn again 5,000 times: 90% range {np.quantile(d, 0.05) * 100:+.2f} to {np.quantile(d, 0.95) * 100:+.2f}, at or below zero {np.mean(d <= 0):.3f}")
    b = pd.Series(net).groupby(month).agg(["sum", "size"]).to_numpy()
    d = np.array([(lambda z: z[:, 0].sum() / z[:, 1].sum())(b[RNG.integers(0, len(b), len(b))]) for _ in range(5000)])
    print(f"months drawn again 5,000 times: at or below zero {np.mean(d <= 0):.3f}")

    look(9, "6. Trading")
    line("spread and fee twice (fee 10 bp a side, spread twice)", gross - 2 * e.spread - 0.002, week)
    line("bought an hour later", np.where(np.isfinite(g), np.array([ret(px[c][0], k + 12, 46 * 12) for c, k in zip(coin, i, strict=True)]), np.nan) - cost, week)
    line("sold an hour earlier", np.array([ret(px[c][0], k, 46 * 12) for c, k in zip(coin, i, strict=True)]) - cost, week)
    thick = e.before.to_numpy() >= 50000
    line("hour before buying traded 50,000 dollars or more (full stake)", net[thick], week[thick])
    line("   thinner", net[~thick], week[~thick])
    print("full stake possible by year", {y: round(thick[year == y].mean(), 2) for y in (2021, 2022, 2023, 2024)}, "| median stake", {y: int(np.median(np.minimum(5000, e.before[year == y] / 10))) for y in (2021, 2022, 2023, 2024)})

    def money(order, fee=0.0, skip=()):
        busy, took = [], []
        for j in order:
            if j in skip:
                continue
            busy = [t for t in busy if t > e.entry.iloc[j]]
            if len(busy) < 5:
                busy.append(e.exit.iloc[j] + pd.Timedelta(hours=1))
                took.append(j)
        took = np.array(took)
        return pd.Series(np.minimum(5000, 0.1 * e.before.to_numpy()[took]) * (net[took] - fee)).groupby(year[took]).sum().reindex([2021, 2022, 2023, 2024]), took

    base, took = money(range(len(e)))
    print("money line, dollars", base.round().to_dict(), "| at 10 bp a side", money(range(len(e)), 0.001)[0].round().to_dict())
    runs = []
    for _ in range(300):
        runs.append(money(np.lexsort((RNG.random(len(e)), e.entry.to_numpy())))[0])
    runs = pd.DataFrame(runs)
    print("ties by lot instead of the alphabet, 300 draws: sum, median and 90% range", runs.sum(axis=1).quantile([0.5, 0.05, 0.95]).round().to_list(), "| years, median", runs.median().round().to_dict())
    gain = pd.Series(np.minimum(5000, 0.1 * e.before.to_numpy()[took]) * net[took], index=took).sort_values(ascending=False)
    print("the ten best trades of the money line bring", round(gain.iloc[:10].sum()), "of", round(gain.sum()), "| without them by year", gain.iloc[10:].groupby(year[gain.index[10:]]).sum().round().to_dict())
    print("cases alone in 48 hours", int((np.diff(np.sort(i)) > 2 * DAY).sum()), "| most open at once without a limit", max(int(((i <= k) & (i + 2 * DAY > k)).sum()) for k in i))

    look(0, "7. Calendar")
    n26 = m[(m.utc >= "2025-01-01") & (m.utc < "2026-12-01")]
    print("matches 2025-01 to 2026-11 in the calendar", len(n26), "in weeks", n26.utc.dt.strftime("%G-%V").nunique(), "| by year", n26.groupby(n26.utc.dt.year).size().to_dict())
    w = year >= 2023
    _, se, _, n = lump(net[w], week[w])
    _, se24, _, _ = lump(net[year == 2024], week[year == 2024])
    for label, s in (("scatter of 2023-24", se * sqrt(n / len(n26))), ("scatter of 2024", se24 * sqrt((year == 2024).sum() / len(n26)))):
        z = [1 - 0.5 * erfc((t / s - 1.645) / sqrt(2)) for t in (0.0075, 0.00375, 0.0)]
        print(f"{label}: error {s * 100:.2f}; chance of p <= 0.05 at 0.75% {z[0]:.2f}, at 0.375% {z[1]:.2f}, at 0 {z[2]:.2f}; lowest mean that passes {1.645 * s * 100:.2f}%")
    print("lead of the case over its comparison, all years", round(lead_real * 100, 2))
    look(26, "8. All ten coins at the start of every case: about to play, in or after a match, idle (same hours, so the market is out)")
    starts = np.unique(i)
    ws = pd.Series(GRID[starts] + pd.Timedelta(hours=48)).dt.strftime("%G-%V").to_numpy()
    ys = GRID[starts].year.to_numpy()
    R = np.column_stack([np.where(starts >= first[c] + 7 * DAY, ret(px[c][0], starts), np.nan) for c in CLUBS])
    S = np.empty(R.shape, dtype=object)
    for q, c in enumerate(CLUBS):
        k = kick[c]
        inside = np.searchsorted(k, starts + 47 * 12, "left") > np.searchsorted(k, starts - DAY, "left")
        ahead = np.searchsorted(k, starts + 3 * DAY, "right") > np.searchsorted(k, starts + 47 * 12, "left")
        S[:, q] = np.where(inside, "after", np.where(ahead, "before", "idle"))

    def panel(name, keep, cols, clip=None):
        r = R[keep][:, cols]
        r = np.clip(r, -clip, clip) if clip else r
        s, w = S[keep][:, cols], np.repeat(ws[keep], len(cols)).reshape(r.shape)
        ok = np.isfinite(r)
        n = ok.sum(axis=1, keepdims=True)
        x = np.stack([(s == "before") * 1.0, (s == "after") * 1.0], axis=2)
        dm = lambda a: a - np.where(ok, a, 0).sum(axis=1, keepdims=True) / np.maximum(n, 1)  # noqa: E731
        y = dm(np.where(ok, r, 0))[ok]
        X = np.column_stack([dm(x[:, :, z])[ok] for z in (0, 1)])
        inv = np.linalg.inv(X.T @ X)
        b = inv @ X.T @ y
        u = pd.DataFrame(X * (y - X @ b)[:, None]).groupby(w[ok]).sum().to_numpy()
        se = np.sqrt(np.diag(inv @ (u.T @ u) @ inv))
        raw = {z: round(float(r[ok & (s == z)].mean()) * 100, 2) for z in ("before", "after", "idle")}
        print(f"{name:34s} before minus idle {b[0] * 100:+.2f} ({se[0] * 100:.2f}) | after minus idle {b[1] * 100:+.2f} ({se[1] * 100:.2f}) | plain means {raw} | n {[int((ok & (s == z)).sum()) for z in ('before', 'after', 'idle')]}")

    al = list(range(10))
    nos = [q for q, c in enumerate(CLUBS) if c not in ("SANTOS",)]
    panel("all", ys > 0, al)
    panel("all, returns cut at +-20%", ys > 0, al, 0.2)
    panel("without SANTOS", ys > 0, nos)
    for y in (2021, 2022, 2023, 2024):
        panel(str(y), ys == y, al)
    panel("2023 and 2024", ys >= 2023, al)
    panel("2023 and 2024 without SANTOS", ys >= 2023, nos)

    # strict: "before" only if the kick-off is the case's own hour (within an hour of start + 48 hours); later ones are left out
    for q, c in enumerate(CLUBS):
        k = kick[c]
        exact = np.searchsorted(k, starts + 49 * 12, "right") > np.searchsorted(k, starts + 47 * 12, "left")
        R[(S[:, q] == "before") & ~exact, q] = np.nan
    panel("strict, all", ys > 0, al)
    panel("strict, 2023 and 2024", ys >= 2023, al)
    for q, c in enumerate(CLUBS):  # clubs with cups missing in the calendar may play on "idle" days: not used as idle
        if c in ("SANTOS", "PSG", "PORTO"):
            R[S[:, q] == "idle", q] = np.nan
    panel("strict, idle from complete clubs", ys > 0, al)
    panel("the same, 2023 and 2024", ys >= 2023, al)

    look(2, "9. Price push of one's own order, rule of thumb (hourly scatter x root of stake over dollars traded), NOT measured")
    push = np.full(len(e), np.nan)
    stake = np.minimum(5000, 0.1 * e.before.to_numpy())
    for j in range(len(e)):
        p, u, _ = px[coin[j]]
        h = p[i[j] - 48 * 12 : i[j] + 48 * 12 + 1 : 12] if i[j] >= 48 * 12 else p[i[j] : i[j] + 48 * 12 + 1 : 12]
        sig = np.nanstd(np.diff(np.log(h)))
        push[j] = sig * (np.sqrt(stake[j] / max(u[i[j]], stake[j])) + np.sqrt(stake[j] / max(e.out.iloc[j], stake[j])))
    print("both sides together, mean %", round(np.nanmean(push) * 100, 2), "median", round(np.nanmedian(push) * 100, 2), "| by year", {y: round(np.nanmean(push[year == y]) * 100, 2) for y in (2021, 2022, 2023, 2024)})
    line("net after half of the rule of thumb", net - push / 2, week)
    line("net after the whole of it", net - push, week)

    print("\nlooks in all", LOOKS)


if __name__ == "__main__":
    main()
