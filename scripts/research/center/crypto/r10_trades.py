# ruff: noqa: E501, B905
"""crypto-r10, point 5 of the order: was the resting bid served, and what did sale and purchase really bring?

    python r10_trades.py run <commit>     once; notes/crypto-r10_trades.txt

Judges by the lines (a), (b), (c) of docs/research/center/data_requests/cr_low_bid_trades.yaml, fixed in commit 8531b550
before a trade file was opened. `buyer_is_maker` true: the buyer's order was resting, a seller hit it."""
import json
import sys

import numpy as np
import pandas as pd
import r10_load as l
import r10_look as r

LATE = 5_000                       # ms after the set moment at which our order reaches the exchange
NEED, SHOWN = 10_000.0, (1_000.0, 100_000.0)
WINDOW, PAUSE = 60_000, 30_000
HOUR_MS = 3_600_000
FROZEN = ["docs/research/center/data_requests/cr_low_bid_trades.yaml", "docs/research/center/departments/crypto/notes/crypto-r10_draw.csv", "config/research/cr_low_bid.yaml"] + [
    f"scripts/research/center/crypto/{x}.py" for x in ("r10_trades", "test_r10_trades", "r10_load", "r10_look")]


# ------------------------------------------------------------------ one order
def tick(price: np.ndarray) -> float:
    """Price step: the largest step of which every traded price is a multiple."""
    return float(np.gcd.reduce(np.rint(np.unique(price) * 1e8).astype(np.int64)) / 1e8) if len(price) else 0.0


def order_price(bid: float, step: float) -> float:
    """The order can only stand on the grid: the step at or under the bid (a hundredth of a step is rounding of the table)."""
    return bid if step <= 0 else float(np.floor(bid / step + 0.01) * step)


def moment(t: pd.DataFrame, price: float, start: int, end: int, need: float) -> int | None:
    """When the order has been served: the trade with which the dollars sold by hurried sellers to buyers BELOW our price,
    since the order came, reach `need`. Trades at our price count nothing."""
    x = t[(t.time >= start) & (t.time < end) & t.buyer_is_maker & (t.price < price * (1 - 1e-9))]
    s = (x.price * x.quantity).cumsum().to_numpy()
    k = np.searchsorted(s, need * (1 - 1e-12))
    return int(x.time.iloc[k]) if k < len(s) else None


def served(t: pd.DataFrame, bid: float, hour: int, fill_end: int) -> dict:
    """`t`: trades of the hour of the bid. `fill_end`: end of the five-minute bar that filled it in the look."""
    price = order_price(bid, tick(t.price.to_numpy()) if len(t) else 0.0)
    start, end = hour + LATE, hour + HOUR_MS
    out = {f"at_{int(n)}": moment(t, price, start, end, n) for n in (NEED, *SHOWN)}
    x = t[(t.time >= start) & (t.time < end)]
    below = x[x.price < price * (1 - 1e-9)]
    before = t[t.time < start]
    m = out[f"at_{int(NEED)}"]
    first = int(below.time.iloc[0]) if len(below) else None
    back = x[(x.time > first) & (x.price >= price)] if first is not None else x[:0]
    return out | {
        "real": m is not None and m < fill_end, "real_1000": _in(out["at_1000"], fill_end), "real_100000": _in(out["at_100000"], fill_end),
        "later": m is not None and m >= fill_end,
        "below_on_arrival": bool(len(before) and before.price.iloc[-1] < price),
        "arrival": float(before.price.iloc[-1] / price - 1) if len(before) else np.nan,
        "minute": m is not None and m < start + WINDOW, "early": m is not None and m < fill_end - l.BAR_MS,
        "to_served": np.nan if m is None else (m - first) / 1000,
        "stayed_below": np.nan if first is None else ((int(back.time.iloc[0]) if len(back) else end) - first) / 1000,
        "dollars_below": float((below.price * below.quantity)[below.buyer_is_maker].sum())}


def _in(m: int | None, end: int) -> bool:
    return m is not None and m < end


def hurried(t: pd.DataFrame, start: int, sell: bool) -> float:
    """Mean price by dollars of what hurried sellers got (sell) or hurried buyers paid from `start` on, until 10,000 dollars
    are through, at most 60 seconds; without such a trade the first one after."""
    x = t[(t.time >= start) & (t.buyer_is_maker == sell)]
    y = x[x.time < start + WINDOW]
    if not len(y):
        return float(x.price.iloc[0]) if len(x) else np.nan
    usd = (y.price * y.quantity).to_numpy()
    part = np.clip(NEED - (np.cumsum(usd) - usd), 0, usd)
    return float(part.sum() / (part / y.price.to_numpy()).sum())


def longest_pause(times: np.ndarray, a: int, b: int) -> int:
    x = np.sort(times[(times >= a) & (times < b)])
    return int(np.diff(np.r_[a, x, b]).max())


# ------------------------------------------------------------------ all drawn fills
def measure(x: pd.DataFrame, trades) -> pd.DataFrame:
    """`x`: drawn fills (symbol, hour, bar, due, bid, gross, net, next_open, ended); `trades(symbol, a, b)` in ms."""
    rows, times = [], {}
    for q in x.itertuples():
        h = l.ms(q.hour)
        t = trades(q.symbol, h - 10 * l.MINUTE, h + 65 * l.MINUTE)
        times.setdefault(q.hour, []).append(t.time.to_numpy())
        o = served(t[t.time < h + HOUR_MS], q.bid, h, l.ms(q.bar + 1))
        o["buy"] = hurried(t, l.ms(q.bar + 1) + LATE, False) / q.next_open - 1
        o["sale_gap"] = np.nan if q.ended else hurried(trades(q.symbol, l.ms(q.due) - l.MINUTE, l.ms(q.due) + 15 * l.MINUTE), l.ms(q.due) + LATE, True) / ((1 + q.gross) * q.bid) - 1
        rows.append(o)
    out = pd.concat([x.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    pause = {h: longest_pause(np.concatenate(v), l.ms(h), l.ms(h) + HOUR_MS) for h, v in times.items()}
    out["pause"] = out.hour.map(pause)
    return out


def share(d: pd.DataFrame, what: str = "real") -> tuple[float, float, float]:
    """Share of fills with `what`, and 5 to 95% with whole hours drawn again."""
    if not len(d):
        return np.nan, np.nan, np.nan
    g = d.groupby("hour")[what].agg(["sum", "size"]).to_numpy(float)
    m = np.random.default_rng(r.CFG["seed"]).multinomial(len(g), np.full(len(g), 1 / len(g)), 5000) @ g
    m = m[m[:, 1] > 0]
    s = m[:, 0] / m[:, 1]
    return float(g[:, 0].sum() / g[:, 1].sum()), float(np.quantile(s, 0.05)), float(np.quantile(s, 0.95))


def redone(f: pd.DataFrame, picks: list, win: float, lose: float, gap: float) -> dict:
    """The look with served shares for winners and losers and the sale gap taken off (never added): per event with every
    fill of every lot kept or lost by chance (judged; an event in which nothing is served drops out), per event with
    shares as weights inside the event (beside), per fill, dollars in the half."""
    net = ((1 + f.gross) * (1 + min(gap, 0.0)) - 1 - f.cost).to_numpy()
    s = np.where(f.net.to_numpy() < 0, lose, win)                      # winner or loser by the look itself
    ev, n = f.event.to_numpy(), int(f.event.max()) + 1
    rng = np.random.default_rng(r.CFG["seed"])
    thin = [p[rng.random(len(p)) < s[p]] for p in picks]                # each fill of each lot is served by chance
    a, b = r.per_event(net, ev, thin, n)
    count = np.bincount(np.concatenate(picks), minlength=len(f)) / len(picks)
    q = r.per_event(net, ev, picks, n)[1]
    top, bot = np.bincount(ev, count * s * net, n), np.bincount(ev, count * s, n)
    m = np.divide(top, bot, out=np.zeros(n), where=bot > 0)
    q = np.where(bot > 0, q, 0)
    return {"event": r.figure(a, b), "weighted": float((m * q).sum() / q.sum()) if q.sum() else np.nan, "fill": float(top.sum() / bot.sum()) if bot.sum() else np.nan, "dollars": float(r.CFG["stake"] * top.sum())}


def lines(d: pd.DataFrame, looks: dict) -> tuple[dict, dict]:
    """`d`: judged fills (faulty pieces out). `looks`: half -> (fills of the look, lots)."""
    crowd, judged = d[d.group == "crowd"], d[d.group.isin(["crowd", "lone"])]
    win, lose = crowd[crowd.net >= 0], crowd[crowd.net < 0]
    f = {"crowd": share(crowd), "judged": share(judged), "winners": share(win), "losers": share(lose), "gap": float(crowd[crowd.sale_agrees].sale_gap.mean())}
    f["redone"] = {h: redone(a, p, f["winners"][0], f["losers"][0] if len(lose) else 1.0, f["gap"]) for h, (a, p) in looks.items()}
    ok = {"a": f["crowd"][0] >= 0.5 and f["judged"][0] >= 0.5, "b": f["winners"][1] >= 1 / 3,
          "c": all(v["event"] >= r.CFG["drop"]["event_mean"] for v in f["redone"].values())}
    return f, ok


def report(d: pd.DataFrame, looks: dict, say) -> dict:
    good = d[d.hour_agrees]
    f, ok = lines(good, looks)
    def pc(x):
        return f"{x[0]:.0%} ({x[1]:.0%} to {x[2]:.0%})"

    say("=== " + ("ALIVE by all three lines: trades went through the price; whether the exchange took the orders stays open" if all(ok.values()) else "DEAD by line " + ", ".join(k for k, v in ok.items() if not v)))
    say(f"(a) five-minute fills with 10,000 dollars sold below our price (the bars come from the same trades, so this line fails hardly ever): crowd {pc(f['crowd'])}, crowd and lone {pc(f['judged'])}; needed 50%: {'held' if ok['a'] else 'MISSED'}")
    say(f"(b) winners served {pc(f['winners'])}, losers {pc(f['losers'])}; lower end needed 33%: {'held' if ok['b'] else 'MISSED'}")
    say("(c) the look redone with these shares and the sale from trades: " + "; ".join(f"half {h} {v['event']:.2%} an event ({v['weighted']:.2%} with shares as weights), {v['fill']:.2%} a fill, {v['dollars'] / 2:.0f} dollars a year" for h, v in f["redone"].items()) + f"; needed 1% in both: {'held' if ok['c'] else 'MISSED'}")
    def names(x):
        return "" if not len(x) else " (" + "; ".join(f"{q.symbol} {r.when(q.hour)}" for q in x.itertuples()) + ")"

    say(f"left out because trades and bars differ: {int((~d.hour_agrees).sum())} of {len(d)}{names(d[~d.hour_agrees])}; left out of the sale gap: {int((~d.sale_agrees).sum())}{names(d[~d.sale_agrees])}")
    none = d[d.sale_gap.isna()]
    say(f"no buyer hit within 15 minutes of the sale: {int((~none.ended).sum())}{names(none[~none.ended])}; contract ended before the sale {int(none.ended.sum())}")
    say("\nshown, decides nothing:")
    for g in ("crowd", "lone", "fault_may", "fault_feb"):
        x = good[good.group == g]
        if not len(x):
            continue
        say(f"{g}: fills {len(x)} in {x.hour.nunique()} hours, winners {int((x.net >= 0).sum())}; served {pc(share(x))}; needing 1,000 dollars {pc(share(x, 'real_1000'))}, 100,000 {pc(share(x, 'real_100000'))}; served only after the fill bar {int(x.later.sum())}; price already below on arrival {int(x.below_on_arrival.sum())}")
        far = x[x.arrival < 1 / 1.15 - 1]
        say(f"   served within a minute of arrival {int(x.minute.sum())}, before the fill bar (the sale would come earlier) {int((x.real & x.early).sum())}; price on arrival against ours: lowest {x.arrival.min():.0%}, our bid over 1.15 times the price (the exchange may refuse it) {len(far)}")
        say(f"   seconds from the first trade below to served: middle {x.to_served.median():.1f}, 9 of 10 under {x.to_served.quantile(.9):.0f}; price stayed below: middle {x.stayed_below.median():.0f} s, shortest tenth {x.stayed_below.quantile(.1):.1f}; dollars sold below: middle {x.dollars_below.median():.0f}, lowest tenth {x.dollars_below.quantile(.1):.0f}")
        gap = x.sale_gap[x.sale_agrees]
        say(f"   sale from trades against the opening price: mean {gap.mean():.2%}, middle {gap.median():.2%}, worst {gap.min():.2%}; purchase, no resting order, 5 seconds after the fill bar against the opening price: mean {x.buy.mean():+.2%}, middle {x.buy.median():+.2%}, worst {x.buy.max():+.2%}")
        long = x[x.pause >= PAUSE]
        say(f"   hours with a standstill of 30 seconds and more: {long.hour.nunique()}" + ("" if not len(long) else " (" + ", ".join(f"{r.when(h)} {int(p / 1000)} s" for h, p in long.groupby("hour").pause.first().items()) + f"); served without them {pc(share(x[x.pause < PAUSE]))}"))
    say("crowd, by hour, served of drawn: " + "; ".join(f"{r.when(h)} {int(v.real.sum())}/{len(v)}" for h, v in good[good.group == "crowd"].groupby("hour")))
    no = good[~good.real & good.group.isin(["crowd", "lone"])]
    say("not served: " + ("none" if not len(no) else "; ".join(f"{q.symbol} {r.when(q.hour)} result {q.net:.0%}, {q.dollars_below:.0f} dollars below" for q in no.itertuples())))
    return {"alive": all(ok.values()), "lines": {k: bool(v) for k, v in ok.items()}, "winners": f["winners"], "losers": f["losers"], "crowd": f["crowd"], "judged": f["judged"], "gap": f["gap"], "redone": f["redone"]}


# ------------------------------------------------------------------ the store
def next_opens(x: pd.DataFrame) -> np.ndarray:
    out = np.full(len(x), np.nan)
    for h in (1, 2):
        stop = r.at(r.CFG["halves"][h][1])
        w = r.world(stop)
        at = {n: i for i, n in enumerate(w["names"])}
        for k in np.flatnonzero(x.half.to_numpy() == h):
            c, b = w["bars"](at[x.name.iloc[k]])[0], int(x.bar.iloc[k]) + 1
            live = np.nan_to_num(c["quote"][b : b + 288]) > 0
            out[k] = c["open"][b + live.argmax()] if live.any() else np.nan
    return out


def look_of(h: int) -> tuple[pd.DataFrame, list]:
    """The fills of the look and the same 2,000 lots."""
    start, stop = (r.at(x) for x in r.CFG["halves"][h])
    w = r.world(stop)
    g, _, may, _ = r.gather(w, start, stop)
    g = r.add_sales(g, w, stop)
    f = pd.read_parquet(r.OUT / f"look{h}.parquet")
    if not (f[["hour", "bar", "coin"]].to_numpy() == g[["hour", "bar", "coin"]].to_numpy()).all():
        raise SystemExit("not the fills of the look")
    return f, r.lots(g, may, start, r.CFG["draws"], r.CFG["seed"] + h)


def main() -> None:
    if len(sys.argv) != 3 or sys.argv[1] != "run":
        raise SystemExit(__doc__)
    note, saved = r.NOTES / "crypto-r10_trades.txt", r.OUT / "trades.json"
    if note.exists() or saved.exists():
        raise SystemExit("this has been run: it runs once")
    r.FROZEN = FROZEN
    commit = r.frozen(sys.argv[2])
    x = l.fills()
    gone = [f for f in l.files(x) if not l.cut_path(*f).exists()]
    if gone:
        raise SystemExit(f"{len(gone)} files are not there: {gone[:3]}")
    x = pd.concat([x, l.agreement(x)], axis=1)
    x["next_open"] = next_opens(x)
    d = measure(x, l.trades)
    out: list[str] = [f"crypto-r10, single trades of {len(d)} drawn fills, released commit {commit}"]
    result = report(d, {h: look_of(h) for h in (1, 2)}, out.append)
    d.drop(columns=["bid", "ref", "next_open"]).to_parquet(r.OUT / "trades.parquet", index=False)
    note.write_text("\n".join(out) + "\n")
    saved.write_text(json.dumps(result | {"commit": commit}))
    print("\n".join(out))


if __name__ == "__main__":
    main()
