# ruff: noqa: E501
"""Screen `cr_america_market_filter`: the book `America` with fewer longs in a falling and fewer shorts in a rising market.

``python market_filter.py decide`` prints the states and the smallest visible lead, then April 2021 to 2024 with its verdict (data cut at the end of 2024 on loading).
``python market_filter.py seen`` prints the same table for 2025 and 2026; it refuses to run before the first output is saved. Neither writes a price.
Days are decision days (00:00 UTC); a return runs from the fill at 01:00 to the fill of the next day. Sharpe ratios as on record: nothing earned on idle money, nothing taken off.
"""

from __future__ import annotations

import gzip
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/coin_premia"), str(ROOT / "scripts/research/neutral"), str(ROOT / "scripts/data")]
import regions_screen as reg  # noqa: E402
from crypto_books import scaled  # noqa: E402
from crypto_signals import banded, book, load, returns, signals, sr, weights  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/cr_america_market_filter.yaml").read_text())
STORE = Path(os.environ["QUANTDESK_STORE"])
NOTES = ROOT / "docs/research/center/departments/crypto/notes"
OUT = {"decide": NOTES / "crypto-r01_market_filter_2021_24.txt", "seen": NOTES / "crypto-r01_market_filter_seen_2025_26.txt"}
RECORD = {"decide": {5: 1.69, 10: 1.48}, "seen": {5: 1.07, 10: 0.81}}            # the parent without a filter
LOAD_TO = {"decide": "2024-12-31", "seen": "2026-12-24"}
BOOT, YEAR = CFG["bootstrap"], 365
TWO = ["2 mean coin", "2 Bitcoin"]
SHORTEST = CFG["shortest_phase_days"]                                            # a shorter phase belongs to the one before it
WIDEN = {"noise": 0.17, "phase_drift": 0.20, "series": 400, "draws": 400, "holds": 0.90}      # made-up series for the interval: deviation a year, drift a year of a phase


def name(kind: str, band: float, inside: str) -> str:
    return f"{kind} {band:.0%} {inside}"


def forms() -> dict[str, tuple[str, float]]:
    """The 36 forms: label -> (state with its band, strength m). At band 0 KEEP and NEUTRAL are the same, so it stands once."""
    out = {}
    for kinds, v in CFG["variants"].items():
        for kind in kinds.split("_"):
            for b in v["bands"]:
                for inside in v["inside"] if b else ["keep"]:
                    out |= {f"{name(kind, b, inside)}, m {m}": (name(kind, b, inside), m) for m in v["strength_m"]}
    return out


FORMS = forms()
KEYS = list(dict.fromkeys(k for k, _ in FORMS.values()))
MAIN = (name(CFG["main"]["state"], CFG["main"]["band"], CFG["main"]["inside"]), CFG["main"]["m"])
PLAIN = name(CFG["main"]["state"], 0.0, "keep")                                  # the owner's pair without a band


# ------------------------------------------------------------------ data

def bitcoin(end: str) -> pd.Series:
    """Daily closes of Bitcoin spot on Binance, dated by the moment they are known (00:00 UTC after the day)."""
    import crypto_archive as ca
    base = STORE / "ext/crypto_archive"
    with gzip.open(base / "plan/files_A.csv.gz", "rt") as f:
        files = pd.read_csv(f)
    f = files[(files.market == "spot") & (files.kind == "klines") & (files.symbol == "BTCUSDT") & (files.interval == "1d")]
    keys = [k for k in f.key if k.rsplit("-1d-", 1)[1][:7] <= end[:7]]          # later files are not opened
    d = pd.concat([ca.read_klines((base / "raw" / k).read_bytes(), "1d") for k in sorted(keys)])
    s = d.drop_duplicates("bar_end").set_index("bar_end")["close"].sort_index()
    if s.index.tz is not None:
        s.index = s.index.tz_convert("UTC").tz_localize(None)
    return s.loc[:end].astype(float)


def bitstamp(end: str) -> pd.Series:
    d = pd.read_parquet(STORE / "ext/crypto/clean/bitstamp_daily.parquet", columns=["coin", "bar_end", "close"])
    s = d[d.coin == "BTC"].set_index("bar_end")["close"].sort_index()
    s.index = s.index.tz_convert("UTC").tz_localize(None)
    return s.loc[:end].asfreq("D").ffill()                                      # 33 days without a trade: the last close stands


def parent(P: dict, folder: str = "daily_full") -> pd.DataFrame:
    """Finished positions of `America`, built as in `regions` of coin_premia/read.py."""
    _, ok, vol, beta, _ = signals(P)
    _, Z = reg.four(P, ok, folder)
    s = (Z["us_premium"].fillna(0) + Z["us_share"].fillna(0)).where(Z["us_premium"].notna())
    F = reg.CFG["final"]["regions"]
    return banded(scaled(weights(s, vol, beta, ok & s.notna()), P, returns(P)), ok, F["rate"], F["band"])


# ------------------------------------------------------------------ the rule

def ema(x: pd.Series, n) -> pd.Series:
    return x if n == "close" else x.ewm(span=n, adjust=False).mean()


def hold(gap: pd.Series, band: float = 0.0, inside: str = "keep") -> pd.Series:
    """1 rising, 0 falling from fast / slow - 1. Inside the band: `keep` the last state (before the first exit the sign of the gap), `neutral` missing."""
    s = pd.Series(np.where(gap > band, 1.0, np.where(gap < -band, 0.0, np.nan)), gap.index)
    return s if inside == "neutral" else s.ffill().fillna((gap > 0).astype(float))


def rising(x: pd.Series, key: str) -> pd.Series:
    """Share of the pairs of a state that say rising, from closes up to and with each day; missing means no filter that day."""
    kind, band, inside = key.split()
    c, b = CFG["state"][kind], float(band[:-1]) / 100
    pairs = [(f, s) for f in np.atleast_1d(np.array(c["fast"], dtype=object)) for s in np.atleast_1d(c["slow"])]
    return sum(hold(ema(x, f) / ema(x, int(s)) - 1, b, inside) for f, s in pairs) / len(pairs)


def mean_coin_index(P: dict, ok: pd.DataFrame) -> pd.Series:
    """Level of the mean coin at 00:00 UTC: equal parts each day of the coins that were in the universe the day before."""
    r = P["close"].pct_change(fill_method=None).where(ok.shift(1, fill_value=False)).mean(axis=1)
    first = r.first_valid_index()
    return (1 + r.loc[first:].fillna(0)).cumprod()


def states(P: dict, ok: pd.DataFrame, btc: pd.Series) -> pd.DataFrame:
    """Share rising for each state on the days of the panel; a missing close keeps the last state."""
    coin = mean_coin_index(P, ok)
    x = {k: coin if k[0] == "E" else btc for k in KEYS}
    return pd.DataFrame({k: rising(v, k).reindex(P["close"].index, method="ffill") for k, v in x.items()})


def cut(h: pd.DataFrame, up: pd.Series, m: float) -> pd.DataFrame:
    """Longs times 1 - (1 - m) x share falling, shorts times 1 - (1 - m) x share rising. Without a state (NEUTRAL inside the band) nothing is cut."""
    up = up.reindex(h.index)
    longs, shorts = 1 - (1 - m) * (1 - up).fillna(0), 1 - (1 - m) * up.fillna(0)
    return h.clip(lower=0).mul(longs, axis=0) + h.clip(upper=0).mul(shorts, axis=0)


def with_bet(h: pd.DataFrame, f: pd.DataFrame, ok: pd.DataFrame, where: str) -> pd.DataFrame:
    """The parent plus the net money the filter adds to it each day, in the mean coin or in Bitcoin's perpetual; one account."""
    net = f.sum(axis=1) - h.sum(axis=1)
    if where == "2 Bitcoin":
        out = h.copy()
        out["BTCUSDT"] = out["BTCUSDT"] + net
        return out
    n = ok.sum(axis=1)
    return h + ok.astype(float).div(n.where(n > 0), axis=0).fillna(0).mul(net, axis=0)


# ------------------------------------------------------------------ figures

def loss(x: pd.Series) -> float:
    c = x.cumsum()
    return float((c - c.cummax().clip(lower=0)).min())


def figures(b: pd.DataFrame, vol: float) -> dict:
    n = b["net"]
    k = vol / n.std()
    return {"return": n.mean() * YEAR, "vol": n.std() * YEAR**0.5, "Sharpe": sr(n), "loss": loss(n), "turnover": b["turn"].mean() * YEAR,
            "return, vol 1": n.mean() * YEAR * k, "loss, vol 1": loss(n * k)}


def draws(n: int) -> np.ndarray:
    """Days of the paired draws: stationary blocks, one row a draw."""
    rng, out = np.random.default_rng(BOOT["seed"]), np.empty((BOOT["draws"], n), dtype=np.int32)
    for i in range(BOOT["draws"]):
        st, new = rng.integers(0, n, n), rng.random(n) < 1 / BOOT["mean_block_days"]
        new[0] = True
        s = np.maximum.accumulate(np.where(new, np.arange(n), 0))
        out[i] = (st[s] + np.arange(n) - s) % n
    return out


def lead(x: pd.Series, y: pd.Series, D: np.ndarray, wide: float = 1.0) -> tuple[float, float, float]:
    """Difference of the Sharpe ratios on the same days with its interval, both arms times `wide`."""
    a, b = x.to_numpy()[D], y.to_numpy()[D]
    d = (a.mean(axis=1) / a.std(axis=1, ddof=1) - b.mean(axis=1) / b.std(axis=1, ddof=1)) * YEAR**0.5
    lo, hi = np.quantile(d, BOOT["interval"])
    got = float(sr(x) - sr(y))
    return got, got - wide * (got - float(lo)), got + wide * (float(hi) - got)


def visible(x: pd.Series, y: pd.Series, lags: int = 60) -> tuple[float, float]:
    """Smallest lead seen in 80% of cases at one-sided 5%: Sharpe ratio, and points a year. Uses the demeaned difference only."""
    out = []
    for d, unit in ((x / x.std() - y / y.std(), YEAR**0.5), (x - y, YEAR * 100)):
        u = (d - d.mean()).to_numpy()
        s = u @ u + sum(2 * (1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
        out.append((1.6449 + 0.8416) * s**0.5 / len(u) * unit)
    return out[0], out[1]


def phases(up: pd.Series, shortest: int = 1) -> pd.Series:
    """Number of the phase each day belongs to; a phase ends when the state changes, and one shorter than `shortest` days belongs to the one before it."""
    g = up.ne(up.shift()).cumsum()
    size, state = g.map(g.value_counts()), up
    if shortest > 1:
        state = up.where((size >= shortest) | (g == 1)).ffill()
    return state.ne(state.shift()).cumsum()


def widening(g: pd.Series) -> float:
    """Factor on both arms of the interval: on made-up differences with these phases, each with its own drift and a true lead of zero,
    the widened interval holds the truth in 90 of 100 cases. No figure of the book enters."""
    rng, who, n = np.random.default_rng(BOOT["seed"]), g.to_numpy() - g.iloc[0], len(g)
    need = []
    for _ in range(WIDEN["series"]):
        v = rng.normal(0, WIDEN["phase_drift"], who.max() + 1)[who] / YEAR + rng.normal(0, WIDEN["noise"] / YEAR**0.5, n)
        new = rng.random((WIDEN["draws"], n)) < 1 / BOOT["mean_block_days"]
        new[:, 0] = True
        k = np.maximum.accumulate(np.where(new, np.arange(n), 0), axis=1)
        x = v[(np.take_along_axis(rng.integers(0, n, new.shape), k, 1) + np.arange(n) - k) % n].mean(axis=1)
        lo, hi = np.quantile(x, BOOT["interval"])
        need.append(v.mean() / (v.mean() - lo) if v.mean() > 0 else v.mean() / (v.mean() - hi))
    return max(1.0, float(np.quantile(need, WIDEN["holds"])))


class World:
    """Everything one period needs: parent, states, filtered books and their comparisons."""

    def __init__(self, P: dict, ok: pd.DataFrame, h: pd.DataFrame, btc: pd.Series, trend: pd.Series, a: str, e: str):
        self.P, self.ok, self.h, self.btc, self.a, self.e = P, ok, h, btc, a, e
        self.R = returns(P)
        self.up = states(P, ok, btc)
        self.mean = self.R.where(ok).mean(axis=1).loc[a:e]
        self.trend = trend.loc[a:e]

    def run(self, h: pd.DataFrame, fee: float = 5) -> pd.DataFrame:
        b = book(h, self.P, self.R, fee=fee)
        b["net money"], b["gross"] = h.sum(axis=1), h.abs().sum(axis=1)
        return b.loc[self.a : self.e]

    def compare(self, key: str, m: float, fee: float = 5, late: int = 0) -> dict[str, pd.DataFrame]:
        """The filtered book, and what it is compared with; `late`: the state of so many days before."""
        f = cut(self.h, self.up[key].shift(late), m)
        out = {"filter": self.run(f, fee), "1 parent": self.run(self.h, fee)}
        out |= {k: self.run(with_bet(self.h, f, self.ok, k), fee) for k in TWO}
        k = out["filter"]["gross"].mean() / out["1 parent"]["gross"].mean()
        out["3 smaller"] = out["1 parent"] * k
        if fee == 5:                                                            # the coin trend is on record at 5 bp only
            t = self.trend.reindex(out["filter"].index)
            half = out["1 parent"] * 0.5
            half[["price", "funding", "cost"]] = np.nan                         # the trend's parts are not on record
            half["net"] = half["net"] + 0.5 * t
            half["turn"] = np.nan                                               # the turnover of the trend is not on record
            out["4 half trend"] = half
        return out


def points(main: dict, k: str, costs: bool = True) -> float:
    """What the filter makes a year beyond a comparison, plain size, in points; without costs funding stays in."""
    d = main["filter"] - main[k]
    return float((d["net"] if costs else d["price"] + d["funding"]).mean() * YEAR * 100)


def table(w: World) -> tuple[pd.DataFrame, dict]:
    """All forms with their leads (point estimates), and the books of the main form."""
    rows, main = {}, {}
    for label, (key, m) in FORMS.items():
        c = w.compare(key, m)
        n = {k: v["net"] for k, v in c.items()}
        rows[label] = figures(c["filter"], n["1 parent"].std()) | {f"over {k}": sr(n["filter"]) - sr(n[k]) for k in ["1 parent", *TWO, "4 half trend"]}
        rows[label] |= {f"points less {k}": points(c, k) for k in ["1 parent", *TWO]}
        if (key, m) == MAIN:
            main = c
    return pd.DataFrame(rows).T, main


def by_phase(main: dict, up: pd.Series) -> pd.DataFrame:
    """Points (sum of daily returns, percent) of the main form less 1 and less 2 in each market phase, plain and at the parent's volatility."""
    n = {k: v["net"] for k, v in main.items()}
    up = up.reindex(n["filter"].index)
    g = phases(up, SHORTEST)
    vol = n["1 parent"].std()
    d = {f"less {k}": n["filter"] - n[k] for k in ["1 parent", *TWO]}
    d |= {f"less {k}, vol 1": n["filter"] * vol / n["filter"].std() - n[k] * vol / n[k].std() for k in ["1 parent", *TWO]}
    x = pd.DataFrame(d).groupby(g).sum() * 100
    days = pd.Series(up.index, index=up.index).groupby(g)
    x.insert(0, "days", days.size())
    x.insert(0, "state", up.groupby(g).first().map({1.0: "rising", 0.0: "falling"}))
    x.insert(0, "to", days.last().dt.date)
    x.insert(0, "from", days.first().dt.date)
    return x


def before_costs(main: dict, k: str) -> float:
    """Lead of the main form over a comparison before fees and spread; funding stays in."""
    x, y = (main[i]["price"] + main[i]["funding"] for i in ("filter", k))
    return sr(x) - sr(y)


def verdict(T: pd.DataFrame, L: dict, ph: pd.DataFrame, main: dict) -> tuple[str, dict]:
    """The reading of the plan, first match counts."""
    vol = main["1 parent"]["net"].std()
    k = "less 1 parent"
    test = {"lead of the main form over 1": L["1 parent"][0], f"middle lead over 1 of the {len(T)}": T["over 1 parent"].median(),
            "lower end over 1": L["1 parent"][1], "lower end over 2, mean coin": L[TWO[0]][1], "lower end over 2, Bitcoin": L[TWO[1]][1],
            "middle lead over its own 2 (the smaller of mean coin and Bitcoin)": min(T[f"over {i}"].median() for i in TWO),
            "points over 1 without the best phase, plain size": ph[k].sum() - ph[k].max(), "lead over 4": L["4 half trend"][0],
            "smaller lead over 2 before costs": min(before_costs(main, i) for i in TWO),
            "largest loss at the parent's volatility less the parent's (not below zero)": loss(main["filter"]["net"] * vol / main["filter"]["net"].std()) - loss(main["1 parent"]["net"])}
    v = list(test.values())
    if v[0] <= 0 or v[1] <= 0:
        return "NO USE", test
    if min(v[2:9]) > 0 and v[9] >= 0:
        return "BETTER", test
    if min(L[i][0] for i in TWO) <= 0:
        return "A TREND BET WITH ANOTHER NAME" + (", and whether even the bet helps is open" if v[2] <= 0 else ""), test
    return "NOT DECIDED", test


def turns(x: pd.Series, key: str, a: str, e: str) -> pd.DataFrame:
    """For each change of the state: days since, and distance from, the highest (lowest) close since the change before."""
    up = rising(x, key)
    at = list(up.index[up.ne(up.shift())][1:])
    rows = []
    for before, now in zip([x.index[0], *at[:-1]], at, strict=True):
        if pd.Timestamp(a) <= now <= pd.Timestamp(e):
            y = x.loc[before:now]
            t = y.idxmin() if up[now] else y.idxmax()
            rows.append({"day": now.date(), "to": "rising" if up[now] else "falling", "days since the turn": (now - t).days, "distance": x[now] / x[t] - 1})
    return pd.DataFrame(rows)


def alone(x: pd.Series, key: str, a: str, e: str, days: int = 28) -> pd.DataFrame:
    """Bitcoin alone: the next 28 days after a day in each state. The windows overlap; the phases are what counts."""
    up, nxt = rising(x, key).loc[a:e], (x.shift(-days) / x - 1).loc[a:e]
    d = pd.DataFrame({"up": up, "next": nxt, "phase": phases(up)}).dropna()
    rows = {}
    for s, name in ((1.0, "rising"), (0.0, "falling")):
        y = d[d.up == s]
        rows[name] = {"days": len(y), "phases": y.phase.nunique(), "share of days that went the state's way": (y.next > 0).mean() if s else (y.next < 0).mean(),
                      "mean next 28 days": y.next.mean(), "middle next 28 days": y.next.median()}
    rows["all"] = {"days": len(d), "phases": d.phase.nunique(), "share of days that went the state's way": ((d.next > 0) == (d.up == 1)).mean(), "mean next 28 days": d.next.mean(), "middle next 28 days": d.next.median()}
    return pd.DataFrame(rows).T


def crossings(old: pd.Series, new: pd.Series, seam: str = "2018-03-01", start: str = "2017-01-01") -> pd.DataFrame:
    """Every crossing of EMA 20 and EMA 200: did the pair turn back within 30 days, and what did each band (KEEP) make of it.

    Avoided: the band's state did not move between the crossing and the next one. Otherwise days later and price against the crossing's close when the
    band went over; `there already`: the band never left that side, so there was nothing to see; `never`: not before the next crossing."""
    c = CFG["state"]["A"]
    gap, px = (pd.concat([f(old).loc[: pd.Timestamp(seam) - pd.Timedelta(days=1)], f(new).loc[seam:]]) for f in (lambda x: ema(x, c["fast"]) / ema(x, c["slow"]) - 1, lambda x: x))
    up = hold(gap)
    at = [t for t in up.index[up.ne(up.shift())][1:] if t >= pd.Timestamp(start)]
    rows = []
    for t, nxt in zip(at, [*at[1:], None][: len(at)], strict=True):
        stop = nxt if nxt is not None else gap.index[-1] + pd.Timedelta(days=1)
        back = nxt is not None and (nxt - t).days <= 30
        row = {"day": t.date(), "to": "rising" if up[t] else "falling", "days to the next": (stop - t).days if nxt is not None else np.nan,
               "turned back in 30 days": "yes" if back else "open" if nxt is None and (gap.index[-1] - t).days < 30 else "no"}
        for b in CFG["variants"]["A"]["bands"]:
            if b:
                h = hold(gap, b)
                seen = h.loc[t : stop - pd.Timedelta(days=1)]
                hit = seen.index[seen == up[t]]
                if h.shift()[t] == up[t]:
                    what, late, far = "avoided" if back else "there already", np.nan, np.nan
                elif len(hit):
                    what, late, far = "seen", (hit[0] - t).days, (px[hit[0]] / px[t] - 1) * 100
                else:
                    what, late, far = "avoided" if back else "never", np.nan, np.nan
                row |= {f"{b:.0%}": what, f"{b:.0%} days later": late, f"{b:.0%} price, %": far}
        rows.append(row)
    return pd.DataFrame(rows)


def crossing_summary(x: pd.DataFrame) -> None:
    back, real = x[x["turned back in 30 days"] == "yes"], x[x["turned back in 30 days"] == "no"]
    print(f"{len(x)} crossings, {len(back)} turned back within 30 days, {len(real)} did not" + (f", {len(x) - len(back) - len(real)} still open" if len(x) > len(back) + len(real) else ""))
    for b in (k for k in x if k.endswith("%") and " " not in k):
        s = real[real[b] == "seen"]
        print(f"   band {b}: avoided {(back[b] == 'avoided').sum()} of {len(back)}; of the {len(real)} real turns seen later {len(s)}, there already {(real[b] == 'there already').sum()}, never {(real[b] == 'never').sum()}; "
              f"middle delay {s[f'{b} days later'].median():.0f} days, middle price {s[f'{b} price, %'].abs().median():.1f}% away from the crossing (either way)")


# ------------------------------------------------------------------ printing

def show(title: str, d: pd.DataFrame, r: int = 2) -> None:
    print(f"\n{title}\n{d.round(r).to_string()}")


def pct(d: pd.DataFrame) -> pd.DataFrame:
    """Returns, deviations and losses in percent; the rest as it is."""
    d = d.copy()
    for c in ("return", "vol", "loss", "return, vol 1", "loss, vol 1"):
        d[c] = d[c] * 100
    return d


def counts(up: pd.DataFrame) -> None:
    print("Changes of each state by year, and phases 2021 to 2026 (D: any move of the share; neutral: a change into or out of the band counts)")
    u = up.loc["2021-01-01":].fillna(0.5)
    ch = u.ne(u.shift()).iloc[1:]
    t = ch.groupby(ch.index.year).sum().T
    for title, p in (("April 2021 to 2024", "decide"), ("2025 and 2026", "seen")):
        x = u.loc[slice(*CFG["periods"][p])]
        t[f"phases {title}"] = [phases(x[k]).nunique() for k in x]
        t[f"joined under {SHORTEST} days, {title}"] = [phases(x[k], SHORTEST).nunique() for k in x]
        t[f"days rising, {title}, %"] = ((x == 1).mean() * 100).round(0)
        t[f"days falling, {title}, %"] = ((x == 0).mean() * 100).round(0)
    print(t.to_string(float_format=lambda v: f"{v:.0f}"))


def power(w: World) -> None:
    c = w.compare(*MAIN)
    for k in ["1 parent", *TWO]:
        s, p = visible(c["filter"]["net"], c[k]["net"])
        print(f"smallest visible lead of the main form over {k}: Sharpe ratio {s:.2f} (both at the same volatility), plain size {p:.1f} points a year")


def report(w: World, judge: bool, stamp: pd.Series) -> dict:
    T, main = table(w)
    n = {k: v["net"] for k, v in main.items()}
    vol = n["1 parent"].std()
    names = {"filter": f"main form {MAIN[0]}, m {MAIN[1]}"}
    show(f"The {len(T)} forms: percent a year; 'vol 1' = scaled to the parent's volatility; leads are differences of Sharpe ratios (over 3 the same as over 1, a smaller book has the same ratio); points a year less 1 and less 2 in plain size", pct(T))
    mid, best = T.median(), T["Sharpe"].idxmax()
    show(f"Middle of the {len(T)} (each column by itself) and the best by Sharpe ratio ({best})", pct(pd.DataFrame({"middle": mid, "best": T.loc[best]}).T))
    X = pd.DataFrame({names.get(k, k): figures(v, vol) for k, v in main.items()}).T
    X.loc["3 smaller", ["return, vol 1", "loss, vol 1"]] = np.nan                # at equal volatility it is the parent
    show("Main form and its comparisons", pct(X))
    wide = widening(phases(w.up[MAIN[0]].reindex(n["filter"].index), SHORTEST))
    D = draws(len(n["filter"]))
    L = {k: lead(n["filter"], n[k], D, wide) for k in main if k != "filter"}
    d = pd.DataFrame(L, index=["lead", "low", "high"]).T
    d["before costs"] = {k: before_costs(main, k) for k in ("1 parent", *TWO)}
    d["points a year"] = {k: points(main, k) for k in main if k != "filter"}
    d["points before costs"] = {k: points(main, k, False) for k in ("1 parent", *TWO)}
    show(f"Leads of the main form in Sharpe ratio, with 90% interval (both arms times {wide:.2f}, from made-up series with these phases, {WIDEN['noise']:.0%} noise and {WIDEN['phase_drift']:.0%} drift of a phase a year); before costs: without fees and spread", d)
    ph = by_phase(main, w.up[MAIN[0]])
    show("Main form by market phase, points", ph)
    P = ph.iloc[:, 4:]
    order = {c: P[c].sort_values(ascending=False) for c in P}
    show("All phases; without the best; without the two best", pd.DataFrame({c: {"all": v.sum(), "without the best": v.iloc[1:].sum(), "without the two best": v.iloc[2:].sum()} for c, v in order.items()}).T)
    N = pd.DataFrame(n).rename(columns=names)
    show("By year, points", N.groupby(N.index.year).sum() * 100, 1)
    mm = (w.mean.fillna(0)).resample("ME").sum()
    M = N.resample("ME").sum() * 100
    g = np.where(mm.reindex(M.index) > 0, "mean coin rose", "mean coin fell")
    show("Points a month in rising and falling months of the mean coin", M.groupby(g).mean().assign(months=pd.Series(g).value_counts()))
    rows = {}
    for fee in CFG["fees_bp_side"]:
        c = w.compare(*MAIN, fee=fee)
        for k, v in c.items():
            rows[(f"{fee} bp", names.get(k, k))] = {"return %": v["net"].mean() * YEAR * 100, "Sharpe": sr(v["net"]), "main form ahead by": sr(c["filter"]["net"]) - sr(v["net"])}
    show("Fees a side (the half-spread comes on top; the coin trend is on record at 5 bp only)", pd.DataFrame(rows).T)
    show("Average net and gross money, share of the money", pd.DataFrame({names.get(k, k): {"net": v["net money"].mean(), "net, rising": v["net money"][w.up[MAIN[0]].reindex(v.index) == 1].mean(),
         "net, falling": v["net money"][w.up[MAIN[0]].reindex(v.index) == 0].mean(), "gross": v["gross"].mean()} for k, v in main.items() if k != "4 half trend"}).T)
    late = {k: v["net"] for k, v in w.compare(*MAIN, late=1).items()}
    print(f"\nState a day later: Sharpe {sr(late['filter']):.2f}; ahead of " + ", ".join(f"{k} {sr(late['filter']) - sr(late[k]):+.2f}" for k in late if k != "filter"))
    for key in (PLAIN, MAIN[0]):
        tr = turns(w.btc, key, w.a, w.e)
        tr["distance"] = (tr["distance"] * 100).round(0)
        show(f"Turns of state {key}: days since, and percent from, the highest or lowest close since the change before", tr)
        print("middle:", tr.groupby("to")[["days since the turn", "distance"]].median().to_dict("index"))
        show(f"Bitcoin alone (Bitstamp), state {key}: the 28 days after a day in each state; overlapping windows", alone(stamp, key, *(("2012-01-01", w.e) if judge else (w.a, w.e))), 3)
    x = crossings(stamp, w.btc)
    show(f"Every crossing of EMA 20 and EMA 200 on Bitcoin, 2017 to {w.btc.index[-1].date()} (Bitstamp to February 2018, then Binance); bands with KEEP", x, 1)
    crossing_summary(x)
    if judge:
        v, test = verdict(T, L, ph, main)
        print("\nVerdict by the plan's reading")
        for k, x in test.items():
            print(f"   {k}: {x:+.3f}")
        print("VERDICT:", v)
    return {"T": T, "main": main, "L": L, "phases": ph}


class Tee:
    def __init__(self, path: Path):
        self.f, self.out = path.open("w"), sys.stdout

    def write(self, s: str) -> None:
        self.f.write(s)
        self.out.write(s)

    def flush(self) -> None:
        self.f.flush()
        self.out.flush()


def real(period: str) -> tuple[World, pd.Series]:
    end = LOAD_TO[period]
    P = load(STORE / "nl_results/coin_neutral/panel/h00", end)
    _, ok, _, _, _ = signals(P)
    trend = pd.read_parquet(STORE / "nl_results/coin_neutral/books.parquet", columns=["trend"])["trend"].loc[:end]
    btc, a, e = bitcoin(end), *CFG["periods"][period]
    assert max(P["close"].index.max(), btc.index.max(), trend.index.max()) <= pd.Timestamp(end)
    w = World(P, ok, parent(P), btc, trend, str(a), str(e))
    for fee, on_record in RECORD[period].items():
        got = sr(w.run(w.h, fee)["net"])
        print(f"parent without a filter at {fee} bp: Sharpe {got:.2f}, on record {on_record}")
        if abs(got - on_record) > 0.0051:
            raise SystemExit("the parent does not give the figures on record: stop")
    same = cut(w.h, w.up[MAIN[0]], 1.0)
    assert np.allclose(same, w.h, atol=1e-15), "m = 1 must be the parent"
    gap = btc.index.to_series().diff().dt.days.max()
    print(f"Bitcoin on Binance from {btc.index[0].date()} to {btc.index[-1].date()}, longest hole {gap - 1:.0f} days; universe {ok.loc[a:e].sum(axis=1).mean():.0f} coins a day")
    return w, bitstamp(end)


def main() -> None:
    period = sys.argv[1]
    if period not in OUT:
        raise SystemExit("decide or seen")
    if period == "seen" and "VERDICT:" not in (OUT["decide"].read_text() if OUT["decide"].exists() else ""):
        raise SystemExit("2021 to 2024 first, with its verdict saved")
    pd.set_option("display.width", 320, "display.max_columns", 60)
    sys.stdout = Tee(OUT[period])
    print(f"cr_america_market_filter, {' to '.join(map(str, CFG['periods'][period]))}" + ("" if period == "decide" else ": SEEN DATA, DECIDES NOTHING"))
    if period == "decide":
        F = {k: v for k, v in load(STORE / "nl_results/coin_neutral/panel/h00", LOAD_TO["seen"]).items()}
        counts(states(F, signals(F)[1], bitcoin(LOAD_TO["seen"])))              # states only, no return of any book
        del F
    w, stamp = real(period)
    if period == "decide":
        power(w)
    report(w, period == "decide", stamp)


if __name__ == "__main__":
    main()
