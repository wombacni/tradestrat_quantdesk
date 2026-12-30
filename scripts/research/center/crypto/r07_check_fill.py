"""rc-checker, crypto-r07: the strict cost of a resting order, rebuilt from the plan alone.

The readings are listed in docs/research/center/departments/crypto/notes/crypto-r07_fill_checker.md.
Stages: ``selftest`` (made-up trades), ``test`` (20 coin-days with true best prices), ``main``
(the drawn coin-days of April to December 2024).
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[4]
NOTES = ROOT / "docs/research/center/departments/crypto/notes"
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_usdc_trades/reduced/data/futures/um/daily"

SCALE = 10**8  # prices as whole numbers
FEE_BP = 4.0
ARRIVE_MS = 1_000
REST_MS = 3_600_000
FRESH_MS = 300_000
MOMENTS = [i * 300_000 for i in range(23 * 12)]  # 00:00 .. 22:55, ms after midnight
NIGHT = (30 * 60_000, 150 * 60_000)  # 00:30 .. 02:30, both included


def whole(x: np.ndarray) -> np.ndarray:
    y = np.rint(x * SCALE).astype(np.int64)
    assert np.all(np.abs(y / SCALE - x) <= 1e-9 * np.maximum(np.abs(x), 1e-3)), (
        "price lost in rounding"
    )
    return y


class Trades:
    """The trades of one coin-day, times in ms after midnight."""

    def __init__(self, time, price, seller_forced):
        self.t = np.asarray(time, np.int64)
        self.p = np.asarray(price, np.int64)
        assert np.all(np.diff(self.t) >= 0), "trades out of order"
        row = np.arange(len(self.t))
        s = np.asarray(seller_forced, bool)
        self.last_sell = np.maximum.accumulate(np.where(s, row, -1))
        self.last_buy = np.maximum.accumulate(np.where(~s, row, -1))
        gaps = np.diff(np.unique(self.p))
        self.step = int(gaps.min()) if len(gaps) else 0

    def _rows(self, when):
        k = int(np.searchsorted(self.t, when, side="right")) - 1
        if k < 0:
            return None
        i, j = int(self.last_sell[k]), int(self.last_buy[k])
        return None if i < 0 or j < 0 else (i, j)

    def quote(self, when):
        """(bid, offer) rebuilt from the last trade of each side, or None."""
        rows = self._rows(when)
        if rows is None:
            return None
        i, j = rows
        bid, offer = int(self.p[i]), int(self.p[j])
        if bid >= offer:
            if i > j:  # the bid is the newer one
                offer = bid + self.step
            else:
                bid = offer - self.step
        return bid, offer

    def fresh(self, when):
        i, j = self._rows(when)
        return when - self.t[i] <= FRESH_MS and when - self.t[j] <= FRESH_MS

    def beyond(self, after, before, price, side):
        """A trade strictly between the two times at a price beyond ours."""
        lo = int(np.searchsorted(self.t, after, side="right"))
        hi = int(np.searchsorted(self.t, before, side="left"))
        if hi <= lo:
            return False
        window = self.p[lo:hi]
        return bool(window.min() < price) if side > 0 else bool(window.max() > price)


class Book:
    """True best prices: the last row up to and including the millisecond."""

    def __init__(self, time, bid, offer):
        self.t = np.asarray(time, np.int64)
        assert np.all(np.diff(self.t) >= 0), "quotes out of order"
        self.bid = np.asarray(bid, np.int64)
        self.offer = np.asarray(offer, np.int64)

    def quote(self, when):
        k = int(np.searchsorted(self.t, when, side="right")) - 1
        return None if k < 0 else (int(self.bid[k]), int(self.offer[k]))


def one_order(trades, quote, moment, side):
    """side +1 purchase, -1 sale. Returns (state, price part in bp, fee in bp)."""
    bid, offer = quote(moment)
    middle = (bid + offer) / 2
    own = bid if side > 0 else offer
    at_arrival = quote(moment + ARRIVE_MS)
    other = at_arrival[1] if side > 0 else at_arrival[0]
    end = moment + REST_MS
    if side * (own - other) >= 0:
        state, paid, fee = "taken", own, FEE_BP
    elif trades.beyond(moment + ARRIVE_MS, end, own, side):
        state, paid, fee = "filled", own, 0.0
    else:
        at_end = quote(end)
        state, paid, fee = "missed", at_end[1] if side > 0 else at_end[0], FEE_BP
    return state, side * (paid - middle) / middle * 1e4, fee


def orders_of_day(trades, quote, moments):
    """One row per order for the moments at which `quote` exists."""
    out = []
    for m in moments:
        if quote(m) is None:
            continue
        fresh = bool(trades.fresh(m))
        for side in (1, -1):
            state, price_bp, fee = one_order(trades, quote, m, side)
            out.append((m, side, fresh, state, price_bp, fee))
    return pd.DataFrame(out, columns=["moment", "side", "fresh", "state", "price_bp", "fee"])


def summary(o: pd.DataFrame) -> dict:
    """Means over the orders of one coin-day."""
    d = {"orders": len(o)}
    if not len(o):
        return d
    d["cost"] = float((o.price_bp + o.fee).mean())
    d["fee"] = float(o.fee.mean())
    for s in ("filled", "taken", "missed"):
        is_s = (o.state == s).to_numpy()
        d[f"share_{s}"] = float(is_s.mean())
        d[f"price_{s}"] = float(np.where(is_s, o.price_bp, 0.0).mean())
    return d


def load_trades(symbol, day):
    path = STORE / f"aggTrades/{symbol}/{symbol}-aggTrades-{day}.parquet"
    x = pq.read_table(
        path, columns=["time", "price", "quantity", "buyer_is_maker", "id"]
    ).to_pandas()
    start = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)
    assert day < "2025-01-01"
    time = x.time.to_numpy() - start
    assert time.min() >= 0 and time.max() < 86_400_000, f"outside the day: {path.name}"
    assert np.all(np.diff(x.id.to_numpy()) > 0), f"id not rising: {path.name}"
    trades = Trades(time, whole(x.price.to_numpy()), x.buyer_is_maker.to_numpy())
    return trades, float((x.price * x.quantity).sum()), x


def load_book(symbol, day):
    path = STORE / f"bookTicker/{symbol}/{symbol}-bookTicker-{day}.parquet"
    x = pq.read_table(path, columns=["transaction_time", "bid_price", "ask_price"]).to_pandas()
    start = int(pd.Timestamp(day, tz="UTC").timestamp() * 1000)
    return Book(
        x.transaction_time.to_numpy() - start,
        whole(x.bid_price.to_numpy()),
        whole(x.ask_price.to_numpy()),
    )


def draw(use):
    d = pd.read_csv(NOTES / "crypto-r07_draw.csv")
    d = d[(d.use == use) & (d.kind == "aggTrades")]
    return d[["symbol", "day"]].sort_values(["day", "symbol"]).reset_index(drop=True)


def thirds(value: pd.Series) -> pd.Series:
    order = value.rank(method="first").to_numpy().astype(int) - 1
    cut = np.empty(len(value), int)
    for k, part in enumerate(np.array_split(np.arange(len(value)), 3)):
        cut[np.isin(order, part)] = k
    return pd.Series(np.array(["small", "middle", "large"])[cut], index=value.index)


# ---------------------------------------------------------------- the test of the rebuilt price


def run_test(scratch: Path):
    days = draw("test of the rebuilt best price")
    assert len(days) == 20
    mid_rows, cost_rows = [], []
    for sym, day in days.itertuples(index=False):
        trades, value, _ = load_trades(sym, day)
        book = load_book(sym, day)
        both = [m for m in MOMENTS if trades.quote(m) is not None and book.quote(m) is not None]
        rec = []
        for m in both:
            rb, ro = trades.quote(m)
            tb, to = book.quote(m)
            true_mid = (tb + to) / 2
            rec.append(
                (
                    bool(trades.fresh(m)),
                    ((rb + ro) / 2 - true_mid) / true_mid * 1e4,
                    ((ro - rb) - (to - tb)) / 2 / true_mid * 1e4,
                    (to - tb) / 2 / true_mid * 1e4,
                )
            )
        r = pd.DataFrame(rec, columns=["fresh", "mid", "half", "true_half"])
        row = {
            "symbol": sym,
            "day": day,
            "value": value,
            "moments": len(r),
            "fresh_moments": int(r.fresh.sum()),
            "after_last_quote": int(sum(m > book.t[-1] for m in both)),
            "quote_ends_in_hour": int(sum(m + REST_MS > book.t[-1] for m in both)),
            "trades_end_in_hour": int(sum(m + REST_MS > trades.t[-1] for m in both)),
            "no_true_quote": int(sum(book.quote(m) is None for m in MOMENTS)),
            "no_rebuilt": int(sum(trades.quote(m) is None for m in MOMENTS)),
        }
        for name, sub in (("fresh", r[r.fresh]), ("all", r)):
            for col in ("mid", "half"):
                row[f"{col}_{name}"] = float(sub[col].mean())
                row[f"abs_{col}_{name}"] = float(sub[col].abs().mean())
            row[f"true_half_{name}"] = float(sub.true_half.mean())
        mid_rows.append(row)
        for price, quote in (("rebuilt", trades.quote), ("true", book.quote)):
            o = orders_of_day(trades, quote, both)
            for name, sub in (("fresh", o[o.fresh]), ("all", o)):
                cost_rows.append(
                    {"symbol": sym, "day": day, "prices": price, "set": name, **summary(sub)}
                )
    a = pd.DataFrame(mid_rows)
    a["third"] = thirds(a.value)
    c = pd.DataFrame(cost_rows)
    a.to_csv(scratch / "test_prices.csv", index=False)
    c.to_csv(scratch / "test_cost.csv", index=False)

    print(
        f"coin-days {len(a)}, moments {a.moments.sum()}, fresh {a.fresh_moments.sum()} "
        f"(not fresh {100 * (1 - a.fresh_moments.sum() / a.moments.sum()):.2f}%)"
    )
    for col in (
        "no_rebuilt",
        "no_true_quote",
        "after_last_quote",
        "quote_ends_in_hour",
        "trades_end_in_hour",
    ):
        print(f"  {col}: {a[col].sum()}")
    for name in ("fresh", "all"):
        print(
            f"{name}: middle {a[f'mid_{name}'].mean():+.4f} bp "
            f"(without sign {a[f'abs_mid_{name}'].mean():.4f}); "
            f"half spread {a[f'half_{name}'].mean():+.4f} bp "
            f"(without sign {a[f'abs_half_{name}'].mean():.4f}); "
            f"true half spread {a[f'true_half_{name}'].mean():.4f}"
        )
    cols = ["mid_fresh", "half_fresh", "abs_mid_fresh", "abs_half_fresh", "true_half_fresh"]
    print(a.groupby("third")[cols].mean().loc[["small", "middle", "large"]].round(4).to_string())
    g = c.groupby(["set", "prices"])[
        [k for k in c.columns if k.startswith(("cost", "fee", "share", "price_"))]
    ].mean()
    print(g.T.round(4).to_string())
    add = {}
    for name in ("fresh", "all"):
        w = c[c.set == name].pivot_table(index=["symbol", "day"], columns="prices", values="cost")
        diff = w["true"] - w["rebuilt"]
        add[name] = float(diff.mean())
        print(
            f"{name}: true less rebuilt {diff.mean():+.4f} bp (coin-days {diff.count()}, "
            f"one error {diff.std() / np.sqrt(diff.count()):.4f})"
        )
    addition = max(0.0, *add.values())
    print(f"addition {addition:.4f} bp")
    (scratch / "addition.txt").write_text(f"{addition!r}\n")
    print(
        a[["symbol", "day", "third", "moments", "fresh_moments", "mid_fresh", "half_fresh"]]
        .round(3)
        .to_string()
    )


# ---------------------------------------------------------------- the judged figure


def run_main(scratch: Path):
    days = draw("trades")
    assert len(days) == 913
    missing = [
        (s, d)
        for s, d in days.itertuples(index=False)
        if not (STORE / f"aggTrades/{s}/{s}-aggTrades-{d}.parquet").exists()
    ]
    assert not missing, f"{len(missing)} coin-days not loaded, e.g. {missing[:3]}"
    addition = float((scratch / "addition.txt").read_text())
    rows = []
    for n, (sym, day) in enumerate(days.itertuples(index=False)):
        trades, value, _ = load_trades(sym, day)
        o = orders_of_day(trades, trades.quote, MOMENTS)
        night = o.moment.between(*NIGHT)
        counts = {
            "value": value,
            "moments": len(o) // 2,
            "fresh_moments": int(o.fresh.sum()) // 2,
            "trades_end_in_hour": int((o.moment + REST_MS > trades.t[-1]).sum()) // 2,
        }
        for hours, mask in (("day", slice(None)), ("night", night), ("other", ~night)):
            part = o if isinstance(mask, slice) else o[mask]
            for name, sub in (("fresh", part[part.fresh]), ("all", part)):
                rows.append(
                    {
                        "symbol": sym,
                        "day": day,
                        "set": name,
                        "hours": hours,
                        **counts,
                        **summary(sub),
                    }
                )
        if n % 100 == 0:
            print(f"{n} of {len(days)}", flush=True)
    c = pd.DataFrame(rows)
    c.to_csv(scratch / "main_coindays.csv", index=False)
    report(c, addition)


def interval(table: pd.DataFrame, reps: int = 5_000, seed: int = 7) -> tuple[float, float]:
    """Days drawn with replacement, within each its coin-days; 5 and 95%."""
    groups = [g.cost.dropna().to_numpy() for _, g in table.groupby("day")]
    rng = np.random.default_rng(seed)
    means = np.empty(reps)
    for r in range(reps):
        picked = [groups[i] for i in rng.integers(0, len(groups), len(groups))]
        draws = [g[rng.integers(0, len(g), len(g))] for g in picked]
        means[r] = np.concatenate(draws).mean()
    return tuple(np.percentile(means, [5, 95]))


def report(c: pd.DataFrame, addition: float):
    cols = [
        "cost",
        "fee",
        "price_filled",
        "price_taken",
        "price_missed",
        "share_filled",
        "share_taken",
        "share_missed",
    ]
    base = c[c.hours == "day"]
    one = base[base["set"] == "all"]
    print(
        f"coin-days {len(one)}, days {one.day.nunique()}, moments {one.moments.sum()}, "
        f"fresh {one.fresh_moments.sum()} "
        f"(not fresh {100 * (1 - one.fresh_moments.sum() / one.moments.sum()):.2f}%)"
    )
    print(
        f"coin-days without a fresh moment: {(one.fresh_moments == 0).sum()}, without any moment: "
        f"{(one.moments == 0).sum()}; "
        f"moments whose hour is not reached by the trades: {one.trades_end_in_hour.sum()}"
    )
    figure = {}
    for name in ("fresh", "all"):
        t = base[base["set"] == name]
        figure[name] = t.cost.mean()
        print(f"\n{name}: coin-days with a figure {t.cost.count()}")
        print(t[cols].mean().round(4).to_string())
    worse = max(figure, key=figure.get)
    total = figure[worse] + addition
    lo, hi = interval(base[base["set"] == worse])
    print(
        f"\nfresh {figure['fresh']:.4f}  all {figure['all']:.4f}  dearer: {worse}  "
        f"addition {addition:.4f}  "
        f"JUDGED {total:.4f} bp  against 3.80: {'passes' if total <= 3.80 else 'fails'}"
    )
    print(
        f"interval 5 to 95%: {lo + addition:.4f} to {hi + addition:.4f} "
        f"(without the addition {lo:.4f} to {hi:.4f})"
    )
    for name in ("fresh", "all"):
        for hours in ("night", "other"):
            t = c[(c["set"] == name) & (c.hours == hours)]
            print(f"{name} {hours}: {t.cost.mean():.4f} (coin-days {t.cost.count()})")
        t = base[base["set"] == name]
        for label, m in (("to 3 July", t.day <= "2024-07-03"), ("later", t.day > "2024-07-03")):
            print(
                f"{name} {label}: {t[m].cost.mean():.4f} "
                f"(coin-days {t[m].cost.count()}, days {t[m].day.nunique()})"
            )


# ---------------------------------------------------------------- made-up trades


def slow_order(t, p, s, step, moment, side):
    """The same order written the long way, over a plain list of trades."""

    def quote(when):
        bid = offer = None
        for i, (ti, pi, si) in enumerate(zip(t, p, s, strict=True)):
            if ti > when:
                break
            if si:
                bid = (i, pi)
            else:
                offer = (i, pi)
        if bid is None or offer is None:
            return None
        if bid[1] < offer[1]:
            return bid[1], offer[1]
        return (bid[1], bid[1] + step) if bid[0] > offer[0] else (offer[1] - step, offer[1])

    q = quote(moment)
    mid = sum(q) / 2
    own = q[0] if side > 0 else q[1]
    a = quote(moment + ARRIVE_MS)
    end = moment + REST_MS
    if (side > 0 and own >= a[1]) or (side < 0 and own <= a[0]):
        return "taken", side * (own - mid) / mid * 1e4, FEE_BP
    for ti, pi in zip(t, p, strict=True):
        if moment + ARRIVE_MS < ti < end and ((side > 0 and pi < own) or (side < 0 and pi > own)):
            return "filled", side * (own - mid) / mid * 1e4, 0.0
    e = quote(end)
    return "missed", side * ((e[1] if side > 0 else e[0]) - mid) / mid * 1e4, FEE_BP


def selftest():
    # bid 100, offer 101; a purchase filled by 99, a sale not filled by a trade AT 101
    m = 300_000
    t = Trades([10, 20, m + 5_000, m + 6_000], [100, 101, 99, 101], [True, False, True, False])
    assert t.quote(0) is None and t.quote(m) == (100, 101) and t.step == 1
    state, price, fee = one_order(t, t.quote, m, 1)
    assert (state, fee) == ("filled", 0.0) and abs(price - (-0.5 / 100.5 * 1e4)) < 1e-9
    state, price, fee = one_order(t, t.quote, m, -1)
    assert (state, fee) == ("missed", FEE_BP)  # at the end the bid is 99: sold 1.5 under the middle
    assert abs(price - (1.5 / 100.5 * 1e4)) < 1e-9
    # a trade in the millisecond of the arrival does not fill
    t = Trades([10, 20, m + 1_000], [100, 101, 99], [True, False, True])
    assert one_order(t, t.quote, m, 1)[0] == "missed"
    # crossed: a newer purchase trade at 100 moves the bid down; our purchase at 100 meets the offer
    t = Trades([10, 20, m + 500], [100, 101, 100], [True, False, False])
    assert t.quote(m + 1_000) == (99, 100)
    assert one_order(t, t.quote, m, 1)[0] == "taken"
    # the newer bid stands, the offer lies one step above
    t = Trades([10, 20, 30], [101, 100, 103], [False, True, True])
    assert t.quote(30) == (103, 104)
    assert t.fresh(30) and not t.fresh(10 + FRESH_MS + 100)
    # random days: the fast way against the long way
    rng = np.random.default_rng(1)
    seen = {"filled": 0, "taken": 0, "missed": 0}
    for _ in range(300):
        n = int(rng.integers(3, 60))
        times = rng.integers(0, 2 * REST_MS // 1000, n) * 1000
        # some trades in the second between a moment and the arrival
        early = rng.choice([300_000, 1_800_000, 3_600_000], n) + 500
        times = np.sort(np.where(rng.random(n) < 0.2, early, times))
        prices = 1000 + np.cumsum(rng.integers(-3, 4, n))
        forced = rng.random(n) < 0.5
        forced[:2] = [True, False]
        times[:2] = 0
        fast = Trades(times, prices, forced)
        if not fast.step:
            continue
        for moment in (300_000, 1_800_000, 3_600_000):
            for side in (1, -1):
                got = one_order(fast, fast.quote, moment, side)
                want = slow_order(
                    times.tolist(), prices.tolist(), forced.tolist(), fast.step, moment, side
                )
                assert got[0] == want[0] and abs(got[1] - want[1]) < 1e-9 and got[2] == want[2], (
                    got,
                    want,
                )
                seen[got[0]] += 1
    assert min(seen.values()) > 50, seen
    print("made-up trades: all right", seen)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=["selftest", "test", "main"])
    ap.add_argument("--scratch", type=Path, required=True)
    a = ap.parse_args()
    a.scratch.mkdir(parents=True, exist_ok=True)
    if a.stage == "selftest":
        selftest()
    elif a.stage == "test":
        run_test(a.scratch)
    else:
        run_main(a.scratch)
