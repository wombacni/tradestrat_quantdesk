# ruff: noqa: E501
"""Third pass, part 1: simple loss limiters against holding coins. In-sample, not blind. Writes p3_limiters.csv."""
import sys

import numpy as np
import p3_lib as p
import pandas as pd

BTC, ETH = p.BTC, p.ETH
up, sig30, sig90 = p.past(28) > 0, p.vol(30), p.vol(90)
DOM = p.T.day.to_numpy()


def size(target, s):
    with np.errstate(divide="ignore", invalid="ignore"):
        return np.nan_to_num(np.minimum(1, target / s))


def chosen(n: int, day: int, hour: int, age: int = 0, without=()) -> np.ndarray:
    """The n most traded eligible coins, chosen at ``hour`` on day ``day`` of each month and kept to the next choice."""
    ok = p.ELIG & (p.AGE >= age)
    if age:
        ok[:, [BTC, ETH]] = p.ELIG[:, [BTC, ETH]]                    # their older history is known from other venues
    ok[:, list(without)] = False
    out, now = np.zeros(p.P.shape, bool), None
    for i in range(len(p.T)):
        if now is None or ((DOM[i] == day) and p.T[i].hour == hour):
            v = np.where(ok[i], np.nan_to_num(p.VOL[i]), -1)
            top = np.argsort(-v, kind="stable")[:n]
            now = np.zeros(len(v), bool)
            now[top[v[top] > 0]] = True
            if not now.any():
                now = None
        if now is not None:
            out[i] = now
    return out & ~p.DEAD


def nine(cols=None) -> np.ndarray:
    """Mean state of the nine breakout speeds, for each of the four decision hours on its own daily closes."""
    x = p.X if cols is None else p.X[:, cols]
    total = np.zeros(x.shape)
    for h in range(4):
        rows = np.arange((h - (p.PRE % 4)) % 4, len(x), 4)
        c = pd.DataFrame(x[rows])
        for n in (5, 10, 20, 30, 60, 90, 150, 250, 360):
            hi, lo = c.rolling(n).max().to_numpy(), c.rolling(n).min().to_numpy()
            mid, y = (hi + lo) / 2, c.to_numpy()
            inside, stop = np.zeros(y.shape[1], bool), np.full(y.shape[1], -np.inf)
            state = np.zeros(y.shape)
            for i in range(len(y)):
                known = np.isfinite(mid[i])
                stop = np.where(inside & known, np.fmax(stop, mid[i]), stop)
                leave = inside & (y[i] < stop)
                enter = ~inside & known & (y[i] >= hi[i])
                inside = (inside & ~leave) | enter
                stop = np.where(enter, mid[i], np.where(inside, stop, -np.inf))
                state[i] = inside
            total[rows] += state
    return (total / 9)[p.PRE:]


def weekly_sort():
    r = np.where(p.ELIG, p.past(14), np.nan)
    rank = pd.DataFrame(r).rank(axis=1, pct=True).to_numpy()
    return p.equal(rank > 0.4), p.equal(rank > 0.8)


def rules() -> dict:
    """name -> (target, books of the headline schedule, extra arguments)."""
    btc = p.single(BTC, np.ones(len(p.T)))
    eth = p.single(ETH, np.ones(len(p.T)))
    half = (btc + eth) / 2
    five = [chosen(5, 1 + 7 * k, 6 * (k + 1) % 24) for k in range(4)]
    ew5 = [p.equal(m) for m in five]
    twenty = [chosen(20, 1 + 7 * k, 6 * (k + 1) % 24, age=365) for k in range(4)]
    ew20 = [p.equal(m) for m in twenty]
    nines = nine()
    day_basket = []
    for w in ew5:                                                    # daily return of the basket for its volatility
        r = np.nan_to_num(np.vstack([np.zeros((4, p.P.shape[1])), w[:-4]]) * np.nan_to_num(p.past(1))).sum(axis=1)
        day_basket.append(p.vol(30, r[:, None])[:, 0])
    no_losers, best = weekly_sort()
    t = {
        "hold BTC": (btc, p.D[:1], {"band": 9}), "hold ETH": (eth, p.D[:1], {"band": 9}),
        "hold basket of all eligible": (p.equal(p.ELIG), p.W, {"band": 0}), "hold the five largest": (ew5, p.D, {}),
        "a BTC, 28-day trend": (btc * up, p.D, {}),
        "a' 21 days": (btc * (p.past(21) > 0), p.D, {}), "a' 35 days": (btc * (p.past(35) > 0), p.D, {}),
        "b co09 on BTC and ETH": (half, p.D, {"limiter": True}),
        "b' co09 on BTC": (btc, p.D, {"limiter": True}), "b' co09 on ETH": (eth, p.D, {"limiter": True}),
        "c LT36, 20 coins, sized": ([w * nines * size(0.25, sig90) for w in ew20], p.D, {}),
        "c' LT36 without sizing": ([w * nines for w in ew20], p.D, {}), "c' nine speeds on BTC": (btc * nines, p.D, {}),
        "d LT37, without the losers": (no_losers, p.W, {}), "d' LT37, best fifth": (best, p.W, {}),
        "e BTC, volatility 60%": (btc * size(0.6, sig30), p.D, {}),
        "e' volatility 40%": (btc * size(0.4, sig30), p.D, {}), "e' volatility 80%": (btc * size(0.8, sig30), p.D, {}),
        "f BTC, trend and volatility 60%": (btc * up * size(0.6, sig30), p.D, {}),
        "f' 40%": (btc * up * size(0.4, sig30), p.D, {}), "f' 80%": (btc * up * size(0.8, sig30), p.D, {}),
        "g five, own trend": ([w * up for w in ew5], p.D, {}),
        "g five, co09": (ew5, p.D, {"limiter": True}),
        "g five, volatility 60%": ([w * size(0.6, s)[:, None] for w, s in zip(ew5, day_basket, strict=True)], p.D, {}),
        "g five, trend and volatility": ([w * up * size(0.6, sig30) for w in ew5], p.D, {}),
    }
    return t


def judge(name, b, holds, draws1, draws3, trend) -> dict:
    r = b["r"].to_numpy()
    ret, dd = p.figures(r)
    hb = holds["btc"].to_numpy()
    row = {"rule": name, "ret": ret, "dd": dd, "sharpe": p.ratio(r), "expo": b["expo"].mean(), "trips": b["trips"], "sales": b["sales"],
           "order_days": b["order_days"], "turn": b["turn"], "flat_days": p.flat_days(b["expo"])}
    each = np.array([p.figures(x) for x in b["parts"]])
    row |= {"ret_lo": each[:, 0].min(), "ret_hi": each[:, 0].max(), "dd_worst": each[:, 1].min(), "dd_best": each[:, 1].max()}
    c, t = p.nw(r, hb[:, None])
    row |= {"alpha_btc": c[0] * 365, "t_btc": t[0], "beta_btc": c[1]}
    if trend is not None and name != "a BTC, 28-day trend":
        c, t = p.nw(r, np.column_stack([hb, trend]))
        row |= {"alpha_btc_trend": c[0] * 365, "t_btc_trend": t[0]}
    same = p.figures(hb * b["expo"].mean())
    row |= {"btc_same_expo_ret": same[0], "btc_same_expo_dd": same[1]}
    for k, h in holds.items():
        hr, hd = p.figures(h.to_numpy())
        row[f"money_{k}"] = bool(ret >= hr and dd >= hd * 2 / 3)
    often = b["trips"] >= 24 and row["flat_days"] <= 60
    row["often"] = bool(often)
    for tag, draws in (("1m", draws1), ("3m", draws3)):
        z = p.resampled(r, {k: h.to_numpy() for k, h in holds.items()}, draws)
        for k, (both, a, d) in z.items():
            row |= {f"boot{tag}_{k}": both, f"boot{tag}_{k}_ret": a, f"boot{tag}_{k}_dd": d}
    for y, g in b["r"].groupby(b["r"].index.year):
        row[f"y{y}"] = float((1 + g).prod() - 1)
    return row


def main():
    t = rules()
    done = {k: p.book(x, bk, **kw) for k, (x, bk, kw) in t.items()}
    holds = {"btc": done["hold BTC"]["r"], "eth": done["hold ETH"]["r"], "basket": done["hold basket of all eligible"]["r"]}
    idx = holds["btc"].index
    d1, d3 = p.months(idx, 1), p.months(idx, 3)
    trend = done["a BTC, 28-day trend"]["r"].to_numpy()
    rows = []
    for k, (x, bk, kw) in t.items():
        row = judge(k, done[k], holds, d1, d3, trend)
        for tag, extra in (("double", {"times": 2.0}), ("retail", {"fee": p.RETAIL})):
            row[f"ret_{tag}"], row[f"dd_{tag}"] = p.figures(p.book(x, bk, **kw, **extra)["r"].to_numpy())
        if bk is p.D:                                                # the other schedule: one decision a week
            xx = (x + x[:3]) if isinstance(x, list) else x
            w = p.book(xx, p.W, **kw)
            each = np.array([p.figures(q) for q in w["parts"]])
            row["weekly_ret"], row["weekly_dd"] = p.figures(w["r"].to_numpy())
            row |= {"weekly_ret_lo": each[:, 0].min(), "weekly_ret_hi": each[:, 0].max(), "weekly_dd_worst": each[:, 1].min(), "weekly_trips": w["trips"]}
        rows.append(row)
    f = pd.DataFrame(rows).set_index("rule")
    f.round(4).to_csv(p.tables.Path(__file__).with_name("p3_limiters.csv"))
    pd.to_pickle({k: v["r"] for k, v in done.items()}, p.SCRATCH / "p3_daily.pkl")
    pd.set_option("display.width", 250, "display.max_columns", 60)
    c1 = ["ret", "dd", "sharpe", "expo", "trips", "sales", "order_days", "turn", "flat_days", "ret_lo", "ret_hi", "dd_worst", "ret_double", "dd_double", "ret_retail", "dd_retail", "weekly_ret", "weekly_dd", "weekly_ret_lo", "weekly_ret_hi", "weekly_dd_worst", "weekly_trips"]
    print(f[c1].round(2).to_string())
    print(f[[c for c in f if c.startswith(("money", "often", "alpha", "t_", "beta", "btc_same"))]].round(2).to_string())
    print(f[[c for c in f if c.startswith("boot")]].round(2).to_string())
    print(f[[c for c in f if c.startswith("y2")]].round(2).to_string())
    if "--log" in sys.argv:
        for k, x in f.iterrows():
            if not k.startswith("hold"):
                p.log(f"p3-{k[0]}", k, "2018-01-03..2024-12-31", f"net {x.ret:.1%} dd {x.dd:.0%} trips {x.trips:.0f} t on BTC {x.t_btc:.1f}; weekly {x.get('weekly_ret', float('nan')):.1%} dd {x.get('weekly_dd', float('nan')):.0%}")


if __name__ == "__main__":
    main()
