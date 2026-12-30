# ruff: noqa: E501
"""crypto-r07: what an order resting one hour on a Binance perpetual settled in USDC costs, strict reading from single trades.

    python r07_fill.py test      rebuilt against true best prices, 20 coin-days  -> notes/crypto-r07_fill_test.txt
    python r07_fill.py figures   judged figure and all that is shown beside it   -> notes/crypto-r07_fill.txt

Plan: "Plan of the measurement" in rounds/crypto-r07.md. My readings, by number: notes/crypto-r07_fill_build.md. Settings:
config/research/cr_usdc_fill.yaml. Costs are shares of the middle at the moment, dear is positive on both sides.
"""
import contextlib
import io
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NOTES = ROOT / "docs/research/center/departments/crypto/notes"
C = yaml.safe_load((ROOT / "config/research/cr_usdc_fill.yaml").read_text())
BP, FEE = 1e4, C["taker_bp"] / 1e4
SIGN = np.array([1.0, -1.0])                                          # purchase, sale
DAY_MS = 86_400_000


# ------------------------------------------------------------------------------------------------ prices at a time
class Trades:
    """Trades of one contract on one day, published order. `best` is the price rebuilt from them (1 to 3)."""

    def __init__(self, t, price, quantity, sold):
        o = np.argsort(np.asarray(t), kind="stable")
        self.t, self.p = np.asarray(t)[o], np.round(np.asarray(price, float)[o], 10)
        self.v, self.sold = self.p * np.asarray(quantity, float)[o], np.asarray(sold, bool)[o]
        d = np.diff(np.unique(self.p))
        self.step = round(float(d.min()), 10) if len(d) else np.nan
        self.row = [np.flatnonzero(self.sold), np.flatnonzero(~self.sold)]
        self.paid = np.r_[0.0, np.cumsum(self.v)]

    def last(self, at):
        """Row of the last trade a seller forced and of the last a buyer forced, up to and including each time; -1 if none."""
        n = np.searchsorted(self.t, at, "right")
        out = []
        for r in self.row:
            k = np.searchsorted(r, n, "left") - 1                     # rows before n
            out.append(np.where(k >= 0, r[np.maximum(k, 0)], -1) if len(r) else np.full(len(at), -1))
        return out

    def best(self, at):
        b, a = self.last(at)
        ok = (b >= 0) & (a >= 0)
        bid, ask = np.where(ok, self.p[b], np.nan), np.where(ok, self.p[a], np.nan)
        with np.errstate(invalid="ignore"):
            cross = bid >= ask
        new_bid = np.where(cross & (a > b), np.round(ask - self.step, 10), bid)
        new_ask = np.where(cross & (b > a), np.round(bid + self.step, 10), ask)
        return new_bid, new_ask

    def age(self, at):
        """Milliseconds since the older of the two last trades."""
        b, a = self.last(at)
        return np.where((b >= 0) & (a >= 0), at - np.minimum(self.t[b], self.t[a]), np.iinfo(np.int64).max)


class Quotes:
    """True best prices: the last row of the published order up to and including the time (9)."""

    def __init__(self, t, bid, ask):
        o = np.argsort(np.asarray(t), kind="stable")
        self.t, self.b, self.a = np.asarray(t)[o], np.round(np.asarray(bid, float)[o], 10), np.round(np.asarray(ask, float)[o], 10)

    def best(self, at):
        k = np.searchsorted(self.t, at, "right") - 1
        return np.where(k >= 0, self.b[k], np.nan), np.where(k >= 0, self.a[k], np.nan)

    def age(self, at):
        k = np.searchsorted(self.t, at, "right") - 1
        return np.where(k >= 0, at - self.t[k], np.iinfo(np.int64).max)


# ------------------------------------------------------------------------------------------------ the orders
def orders(trades, book, moments):
    """One purchase and one sale at each moment at the best price of `book`; fills always from the trades. Arrays moments x 2."""
    moments = np.asarray(moments, np.int64)
    sent, end = moments + C["delay_ms"], moments + C["wait_ms"]
    now, then, late = (np.stack(book.best(x), 1) for x in (moments, sent, end))
    mid = now.mean(1, keepdims=True)
    ok = np.isfinite(now).all(1) & np.isfinite(then).all(1) & np.isfinite(late).all(1)
    lo, hi = np.searchsorted(trades.t, sent, "right"), np.searchsorted(trades.t, end, "right")
    beyond, touch = np.zeros((len(moments), 2), bool), np.zeros((len(moments), 2), bool)
    for m in np.flatnonzero(ok & (hi > lo)):
        x = trades.p[lo[m]:hi[m]]
        low, high = x.min(), x.max()
        beyond[m] = low < now[m, 0], high > now[m, 1]
        touch[m] = low <= now[m, 0], high >= now[m, 1]
    with np.errstate(invalid="ignore"):
        taken = SIGN * (now - then[:, ::-1]) >= 0                     # purchase at or above the offer on arrival, sale mirrored
        rest = SIGN * (now / mid - 1)                                 # our own price
        run = SIGN * (late[:, ::-1] / mid - 1)                        # the other side at the end of the hour
    def cost(done):
        return np.where(taken, rest + FEE, np.where(done, rest + C["maker_bp"] / BP, run + FEE))
    strict, touched = cost(beyond), cost(touch)
    filled, missed = ~taken & beyond, ~taken & ~beyond
    out = {"cost": strict, "cost_touch": touched, "taken": taken, "filled": filled, "missed": missed, "touched": ~taken & touch,
           "p_fee": np.where(taken | missed, FEE, C["maker_bp"] / BP), "p_filled": np.where(filled, rest, 0), "p_run": np.where(missed, run, 0),
           "p_taken": np.where(taken, rest, 0)}
    out = {k: np.where(ok[:, None], v, np.nan) for k, v in out.items()}
    return out | {"ok": ok, "mid": mid[:, 0], "half": (now[:, 1] - now[:, 0]) / 2, "value": trades.paid[hi] - trades.paid[lo], "end": end}


def fresh(trades, moments):
    return trades.age(moments) <= C["fresh_ms"]


def interval(value, day):
    """The days drawn again, in a drawn day its coin-days drawn again (12)."""
    rng = np.random.default_rng(C["seed"])
    parts = [np.asarray(value)[np.asarray(day) == d] for d in np.unique(day)]
    out = np.empty(C["draws"])
    for i in range(C["draws"]):
        x = [parts[k][rng.integers(0, len(parts[k]), len(parts[k]))] for k in rng.integers(0, len(parts), len(parts))]
        out[i] = np.concatenate(x).mean()
    return np.quantile(out, C["range"])


# ------------------------------------------------------------------------------------------------ files
def path(symbol, kind, day):
    return Path(os.environ["QUANTDESK_STORE"]) / f"ext/cr_usdc_trades/reduced/data/futures/um/daily/{kind}/{symbol}/{symbol}-{kind}-{day}.parquet"


def read(symbol, kind, day, names):
    import pyarrow.parquet as pq
    assert C["first_day"] <= day <= C["last_day"]
    t = pq.read_table(path(symbol, kind, day), columns=names)
    return [t.column(n).to_numpy() for n in names]


def coin_day(symbol, day):
    """Trades, moments and what is odd about the file."""
    t, p, q, sold, ids = read(symbol, "aggTrades", day, ["time", "price", "quantity", "buyer_is_maker", "id"])
    start = pd.Timestamp(day).value // 1_000_000
    assert len(t) and t.min() >= start and t.max() < start + DAY_MS and (p > 0).all() and np.isfinite(p).all(), f"{symbol} {day}"
    odd = {"rows": len(t), "time runs back": int((np.diff(t) < 0).sum()), "numbers missing": int((np.diff(ids) != 1).sum()),
           "ends early": bool(t.max() < start + (C["moments"] - 1) * C["step_ms"] + C["wait_ms"])}
    return Trades(t, p, q, sold), start + np.arange(C["moments"], dtype=np.int64) * C["step_ms"], odd


def files(use):
    x = pd.read_csv(NOTES / "crypto-r07_draw.csv", dtype={"day": str})
    x = x[(x.kind == "aggTrades") & (x.use.eq("trades") == (use == "trades"))].reset_index(drop=True)
    there = [path(a, "aggTrades", b).exists() for a, b in zip(x.symbol, x.day, strict=True)]
    return x, np.array(there)


# ------------------------------------------------------------------------------------------------ the test, 20 coin-days
def compare(trades, quotes, moments):
    """One coin-day: rebuilt less true, and the cost of the same orders with both. Means over fresh and over all moments, bp."""
    A, T = orders(trades, trades, moments), orders(trades, quotes, moments)
    use, young = A["ok"] & T["ok"], fresh(trades, moments)
    gap, half = (A["mid"] - T["mid"]) / T["mid"] * BP, (A["half"] - T["half"]) / T["mid"] * BP
    out = {"moments": int(use.sum()), "fresh": int((use & young).sum()), "left out, no trades": int((~A["ok"]).sum()), "left out, no quote": int((A["ok"] & ~T["ok"]).sum()),
           "quote old": int((quotes.age(moments)[use] > 60_000).sum()), "true crossed": int((T["half"][use] <= 0).sum())}
    for word, k in (("fresh", use & young), ("all", use)):
        n = k.any()
        out |= {f"{word} middle": gap[k].mean() if n else np.nan, f"{word} middle size": np.abs(gap[k]).mean() if n else np.nan,
                f"{word} half": half[k].mean() if n else np.nan, f"{word} half size": np.abs(half[k]).mean() if n else np.nan, f"{word} true half": (T["half"] / T["mid"])[k].mean() * BP if n else np.nan,
                f"{word} cost rebuilt": A["cost"][k].mean() * BP if n else np.nan, f"{word} cost true": T["cost"][k].mean() * BP if n else np.nan}
    return out | {"value": trades.v.sum()}


def test_run():
    x, there = files("test")
    print(f"TEST OF THE REBUILT BEST PRICE. Coin-days in the draw {len(x)}, there {there.sum()}")
    assert there.all(), "files missing"
    rows = []
    for a, b in zip(x.symbol, x.day, strict=True):
        tr, at, odd = coin_day(a, b)
        t, bid, ask = read(a, "bookTicker", b, ["transaction_time", "bid_price", "ask_price"])
        back = int((np.diff(t) < 0).sum())
        assert (bid > 0).all() and (ask > 0).all()
        q = Quotes(t, bid, ask)
        rows.append({"coin": a, "day": b, **compare(tr, q, at), **odd, "quotes run back": back, "quotes end early": bool(q.t[-1] < at[-1] + C["wait_ms"])})
        del t, bid, ask, q
    r = pd.DataFrame(rows)
    print(f"moments used {r.moments.sum()} of {len(r) * C['moments']}; fresh {r.fresh.sum()} ({100 * r.fresh.sum() / r.moments.sum():.1f}%); left out: no trade on both sides yet {r['left out, no trades'].sum()}, no quote {r['left out, no quote'].sum()}")
    print(f"moments whose true quote is older than a minute {r['quote old'].sum()}; true bid at or above offer {r['true crossed'].sum()}; coin-days: trades end before 23:55 {r['ends early'].sum()}, quotes {r['quotes end early'].sum()}; "
          f"rows with time running back: trades {r['time runs back'].sum()}, quotes {r['quotes run back'].sum()}; breaks in the trades' numbers {r['numbers missing'].sum()}\n")
    show = ["coin", "day", "moments", "fresh"] + [f"fresh {k}" for k in ("middle", "middle size", "half", "half size", "true half", "cost rebuilt", "cost true")]
    print("bp, fresh moments\n" + r[show].round(3).to_string(index=False) + "\n")
    order = np.argsort(r.value.to_numpy(), kind="stable")
    diff = {}
    for word in ("fresh", "all"):
        print(f"{word.upper()} MOMENTS, mean of the coin-days, bp (one error over the coin-days)")
        for k in ("middle", "middle size", "half", "half size", "true half", "cost rebuilt", "cost true"):
            v = r[f"{word} {k}"].to_numpy()
            print(f"  {k}: {np.nanmean(v):+.4f} ({np.nanstd(v, ddof=1) / np.sqrt(np.isfinite(v).sum()):.3f}); thirds by value traded, small to large " + " ".join(f"{np.nanmean(v[g]):+.3f}" for g in np.array_split(order, 3)))
        v = (r[f"{word} cost true"] - r[f"{word} cost rebuilt"]).to_numpy()
        diff[word] = float(np.nanmean(v))
        print(f"  cost true less rebuilt: {diff[word]:+.4f} ({np.nanstd(v, ddof=1) / np.sqrt(len(v)):.3f})\n")
    stop = C["stop_bp"]
    m, h = np.nanmean(r["fresh middle"]), np.nanmean(r["fresh half"])
    print(f"LINE 1, middle, fresh: {m:+.4f} bp, stop at {stop} either way: {'STOP' if abs(m) >= stop else 'passed'}")
    print(f"LINE 2, half the spread, fresh: {h:+.4f} bp, stop at {stop} either way: {'STOP' if abs(h) >= stop else 'passed'}")
    add = max(0.0, *diff.values())
    print(f"LINE 3, addition to the judged figure (larger of fresh and all, at least 0): {add!r} bp")
    return add


# ------------------------------------------------------------------------------------------------ the 913 coin-days
def wanted(symbols, days):
    """+1 where the ranking of 00 UTC has the coin in its upper half, -1 in the lower, 0 without a side (15)."""
    sys.path.insert(0, str(HERE))
    import r07_edge as e
    from r02_arithmetic import B, flat, rk
    d = e.load()
    side = np.nan_to_num(np.sign(rk(flat(np.where(d["have"], d["z"], np.nan), d["vol"], d["beta"]))))
    um = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    name = um[um.market == "um"].symbol.to_numpy()
    out = np.zeros(len(symbols))
    for i, (s, day) in enumerate(zip(symbols, days, strict=True)):
        t = d["days"].get_loc(pd.Timestamp(day))
        j = np.flatnonzero(d["have"][t] & (name[np.where(d["have"][t], d["pick"][t], 0)] == s[:-4] + "USDT"))
        out[i] = side[t, j[0]] if len(j) else 0
    return out


def mean(x, k):
    """Mean over the moments in k (both sides) of one coin-day; nan if there is none."""
    return float(np.mean(x[k])) if k.any() else np.nan


def figures():
    add = float(next(line for line in (NOTES / "crypto-r07_fill_test.txt").read_text().splitlines() if line.startswith("LINE 3")).split(": ")[1].split()[0])
    text = (NOTES / "crypto-r07_fill_test.txt").read_text()
    if sum(line.startswith(("LINE 1", "LINE 2")) and line.endswith("passed") for line in text.splitlines()) != 2:
        raise SystemExit("the test of the rebuilt price has not passed: stopped")
    x, there = files("trades")
    print(f"Coin-days in the draw {len(x)}, there {there.sum()}; missing:", ", ".join((x.symbol + " " + x.day)[~there]) or "none")
    x = x[there].reset_index(drop=True)
    side = wanted(x.symbol, x.day)
    clock = np.arange(C["moments"]) * C["step_ms"] / 60_000
    night = (clock >= 30) & (clock <= 150)
    rows = []
    for i, (a, b) in enumerate(zip(x.symbol, x.day, strict=True)):
        tr, at, odd = coin_day(a, b)
        y, young = orders(tr, tr, at), fresh(tr, at)
        r = {"coin": a, "day": b, "value": tr.v.sum(), "moments": int(y["ok"].sum()), "fresh n": int((y["ok"] & young).sum()), "side": side[i], "one price": not np.isfinite(tr.step), **odd}
        r["late old"] = float(np.mean((tr.age(y["end"]) > C["fresh_ms"])[y["ok"]])) if y["ok"].any() else np.nan
        for word, k in (("fresh", y["ok"] & young), ("all", y["ok"])):
            for q in ("cost", "cost_touch", "taken", "filled", "missed", "touched", "p_fee", "p_filled", "p_run", "p_taken"):
                r[f"{word} {q}"] = mean(y[q], k)
            r |= {f"{word} half": mean(y["half"] / y["mid"], k), f"{word} night": mean(y["cost"], k & night), f"{word} rest": mean(y["cost"], k & ~night), f"{word} buy": mean(y["cost"][:, 0], k), f"{word} sell": mean(y["cost"][:, 1], k),
                  f"{word} hour": float(np.median(y["value"][k])) if k.any() else np.nan, f"{word} empty": mean(y["value"] == 0, k)}
        rows.append(r)
    r = pd.DataFrame(rows)
    print(f"moments used {r.moments.sum()} of {len(r) * C['moments']} (the others have no trade on both sides yet); NOT FRESH {100 * (1 - r['fresh n'].sum() / r.moments.sum()):.1f}% of them")
    print(f"coin-days: without any moment {(r.moments == 0).sum()}, without a fresh one {(r['fresh n'] == 0).sum()}, trades end before 23:55 {r['ends early'].sum()}, a single price {r['one price'].sum()}, with a break in the trades' numbers {(r['numbers missing'] > 0).sum()}, time running back {(r['time runs back'] > 0).sum()}")
    print(f"ends of the hour at which a last trade is older than five minutes: {100 * r['late old'].mean():.1f}%\n")
    both = {w: r[f"{w} cost"].mean() * BP for w in ("fresh", "all")}
    w = max(both, key=both.get)
    total = both[w] + add
    r.to_csv(out_dir() / "coin_days.csv", index=False)
    k = r[f"{w} cost"].notna().to_numpy()
    r = r[k].reset_index(drop=True)
    lo, hi = interval(r[f"{w} cost"], r.day) * BP + add
    print("JUDGED FIGURE, bp a trade, all in, strict")
    print(f"  fresh moments {both['fresh']:.4f}; all moments {both['all']:.4f}; the dearer: {w}")
    print(f"  addition from the test {add:.4f}")
    print(f"  JUDGED {total:.4f}; gate {C['gate_bp']}: {'met' if total <= C['gate_bp'] else 'NOT met'}; range 5 to 95% {lo:.2f} to {hi:.2f}; {len(r)} coin-days, {r.day.nunique()} days\n")
    print(f"SHOWN, decides nothing. Moments: {w}; bp, without the addition of {add:.2f}; coin-days alike")
    g = {q: r[f"{w} {q}"].mean() for q in ("p_fee", "p_filled", "p_run", "p_taken", "filled", "taken", "missed", "touched", "cost_touch", "half")}
    print(f"  parts: fee {g['p_fee'] * BP:.2f}, price of the filled {g['p_filled'] * BP:.2f}, run away {g['p_run'] * BP:.2f}, taken at once {g['p_taken'] * BP:.2f}; sum {sum(g[q] for q in ('p_fee', 'p_filled', 'p_run', 'p_taken')) * BP:.2f}; rebuilt half-spread {g['half'] * BP:.2f}")
    print(f"  orders: filled {100 * g['filled']:.1f}%, taken at once {100 * g['taken']:.1f}%, missed {100 * g['missed']:.1f}%")
    print(f"  a touch fills: {g['cost_touch'] * BP:.2f}; filled then {100 * g['touched']:.1f}%")
    cost = r[f"{w} cost"].to_numpy() * BP
    for word, i in zip(("small", "middle", "large"), np.array_split(np.argsort(r.value.to_numpy(), kind="stable"), 3), strict=True):
        print(f"  third by value traded that day, {word}: {cost[i].mean():.2f}; {len(i)} coin-days, USD {r.value[i].min() / 1e6:.2f} to {r.value[i].max() / 1e6:.1f} million; half-spread {r[f'{w} half'][i].mean() * BP:.2f}")
    print(f"  moments 00:30 to 02:30: {r[f'{w} night'].mean() * BP:.2f} ({r[f'{w} night'].notna().sum()} coin-days); others {r[f'{w} rest'].mean() * BP:.2f}")
    s = r.side.to_numpy()
    buy, sell = r[f"{w} buy"].to_numpy() * BP, r[f"{w} sell"].to_numpy() * BP
    n = s != 0
    print(f"  side the ranking wants: {np.where(s > 0, buy, sell)[n].mean():.2f}; the other {np.where(s > 0, sell, buy)[n].mean():.2f}; {n.sum()} coin-days, without a side {(~n).sum()}; (purchases {buy.mean():.2f}, sales {sell.mean():.2f})")
    early = (r.day <= C["free_until"]).to_numpy()
    print(f"  days to 3 July 2024: {cost[early].mean():.2f} ({r.day[early].nunique()} days, {early.sum()} coin-days); later {cost[~early].mean():.2f} ({r.day[~early].nunique()} days, {(~early).sum()})")
    h = r[f"{w} hour"].to_numpy()
    for usd in C["usd"]:
        part = np.where(h > 0, usd / np.maximum(h, 1e-9), np.inf)
        print(f"  USD {usd} of what trades in the hour (middle moment of each coin-day): middle {100 * np.median(part):.2f}%, one in ten above {100 * np.quantile(part, .9, method='lower'):.1f}%")
    print(f"  hours without any trade: {100 * r[f'{w} empty'].mean():.2f}%")
    print("  by contract:", ", ".join(f"{c[:-4]} {v:.1f} ({q})" for c, v, q in r.assign(c=cost).groupby("coin").c.agg(["mean", "size"]).sort_values("mean").itertuples()), "\n")
    funding()


def out_dir():
    d = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/crypto/usdc_fill"
    d.mkdir(parents=True, exist_ok=True)
    return d


# ------------------------------------------------------------------------------------------------ funding
def windows(hours, rate, days):
    """Sum and number of payments in (day 01:00, next day 01:00] and whether one came before; `hours` rounded to the hour (17)."""
    start = days.to_numpy() + np.timedelta64(1, "h")
    h, c = hours.to_numpy(), np.r_[0.0, np.cumsum(rate)]
    a, b = np.searchsorted(h, start, "right"), np.searchsorted(h, start + np.timedelta64(24, "h"), "right")
    return c[b] - c[a], b - a, a > 0


def funding():
    import r07_edge as e
    from r02_arithmetic import B, fifths, flat
    f = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_usdc_trades/funding_2024.parquet")
    f["hour"] = pd.to_datetime(f.calc_time, unit="ms").dt.round("h")
    assert f.hour.max() <= pd.Timestamp("2025-01-01") and not f.duplicated(["symbol", "hour"]).any()
    d = e.load()
    names = pd.read_csv(B / "coins.csv", dtype=str, keep_default_na=False)
    names = names[names.market == "um"].reset_index(drop=True)
    table = np.load(B / "um_60/funding.npy", mmap_mode="r")
    grid = pd.date_range(end="2025-01-01", periods=table.shape[1], freq="h")
    days = d["days"]
    gap, rows = np.full((len(days), len(names)), np.nan), []
    for s, g in f.groupby("symbol"):
        g = g.sort_values("hour")
        a, n, before = windows(g.hour, g.last_funding_rate.to_numpy(float), days)
        for j in np.flatnonzero(names.symbol == s[:-4] + "USDT"):
            u = np.nan_to_num(np.asarray(table[j], float))
            k = u != 0
            b, m, _ = windows(pd.Series(grid[k]), u[k], days)
            ok = (n > 0) & (m > 0) & before & (days < pd.Timestamp("2024-12-31"))
            gap[ok, j] = (a - b)[ok]
            if ok.any():
                rows.append({"coin": s[:-4], "days": int(ok.sum()), "usdc": a[ok].mean() * BP, "usdt": b[ok].mean() * BP, "less": (a - b)[ok].mean() * BP})
    r = pd.DataFrame(rows).sort_values("less")
    print(f"FUNDING of the USDC contract less that of the USDT contract, 2024, bp a day paid by the holder: {r['less'].mean():+.3f} coins alike (USDC {r.usdc.mean():.2f}, USDT {r.usdt.mean():.2f}), {np.nanmean(gap) * BP:+.3f} coin-days alike; {len(r)} coins of {f.symbol.nunique()} contracts, {r.days.sum()} coin-days")
    print("  by coin (days):", ", ".join(f"{x.coin} {x.less:+.2f} ({x.days})" for x in r.itertuples()))
    x = e.on_contracts(fifths(flat(np.where(e.universe(d), d["z"], np.nan), d["vol"], d["beta"])), d["pick"])
    k = (days >= pd.Timestamp("2024-05-01")) & (days < pd.Timestamp("2024-12-31"))
    x, g = x[k], gap[k]
    have = np.isfinite(g) & (x != 0)
    v = -np.where(have, x * np.nan_to_num(g), 0).sum(1) * BP
    print(f"  on the positions of the ranking (35 coins, best and worst fifth), May to 30 December 2024, {k.sum()} days: {have.sum(1).mean():.1f} of {(x != 0).sum(1).mean():.1f} positions have one; the edge changes by {v.mean():+.3f} bp a day (one error {v.std() / np.sqrt(len(v)):.3f}); fully paid book {v.mean() / 2:+.3f}")


def main():
    step = sys.argv[1]
    run, name = {"test": (test_run, "crypto-r07_fill_test.txt"), "figures": (figures, "crypto-r07_fill.txt")}[step]
    text = io.StringIO()
    with contextlib.redirect_stdout(text):
        run()
    (NOTES / name).write_text(text.getvalue())
    print(text.getvalue())


if __name__ == "__main__":
    main()
