# ruff: noqa: E501, B905
"""crypto-r10, after the look, on the head's order of 31 December 2026: the saved fills taken apart. Shown beside,
changes no line, no other depth, time or stake. python r10_after.py > notes/crypto-r10_after.txt

1 the money by crowd event; 2 the other contracts that could be drawn and were not at their bid; 3 the same coins bought
at the open of the bar after the fill bar; 4 which fills must be served; 5 the largest loss."""
import numpy as np
import pandas as pd
import r10_look as r

STAKE, C = r.CFG["stake"], r.CFG["crowd"]


def first_open(c: dict, b: int, stop: int) -> float:
    live = np.nan_to_num(c["quote"][b:stop]) > 0
    return float(c["open"][b + live.argmax()]) if live.any() else np.nan


def others(w: dict, f: pd.DataFrame, may: np.ndarray, hours: np.ndarray, start: int) -> pd.DataFrame:
    """For each fill bar the mean over all contracts that may be drawn in the hour and had not traded at their bid by the
    end of the bar: from the close of the bar, and from the open of the next, to the sale of the fill."""
    key = f[["hour", "bar", "sale"]].drop_duplicates().reset_index(drop=True)
    s, t, n = np.zeros(len(key)), np.zeros(len(key)), np.zeros(len(key))
    for i in range(len(w["names"])):
        ok = may[i, (key.hour.to_numpy() - start) // r.HOUR]
        if not ok.any():
            continue
        c = w["bars"](i)[0]
        live = np.nan_to_num(c["quote"]) > 0
        low, close = np.where(live, c["low"], np.inf), pd.Series(np.where(live, c["close"], np.nan)).ffill().to_numpy()
        k = key[ok]
        ref = c["close"][k.hour.to_numpy() - 2] * (1 - r.CFG["depth"])
        for j, h, b, e, lim in zip(k.index, k.hour, k.bar, k.sale, ref):
            if low[h : b + 1].min() <= lim:
                continue
            out = first_open(c, e, len(close))
            out = 0.0 if np.isnan(out) else out
            s[j] += out / close[b] - 1
            t[j] += out / first_open(c, b + 1, len(close)) - 1
            n[j] += 1
    key["other_close"], key["other_next"], key["others"] = s / np.maximum(n, 1), t / np.maximum(n, 1), n
    return f.merge(key, on=["hour", "bar", "sale"], how="left", validate="m:1")


def half(h: int) -> None:
    start, stop = (r.at(x) for x in r.CFG["halves"][h])
    w = r.world(stop)
    g, _, may, hours = r.gather(w, start, stop)
    g = r.add_sales(g, w, stop)
    picks = r.lots(g, may, start, r.CFG["draws"], r.CFG["seed"] + h)
    f = pd.read_parquet(r.OUT / f"look{h}.parquet")
    if not (f[["hour", "bar", "coin"]].to_numpy() == g[["hour", "bar", "coin"]].to_numpy()).all():
        raise SystemExit("not the fills of the look")
    f = others(w, f, may, hours, start)
    ev, n, yrs, D = f.event.to_numpy(), int(f.event.max()) + 1, (stop - start) / 288 / 365.25, len(picks)
    count, net = np.bincount(np.concatenate(picks), minlength=len(f)) / D, f.net.to_numpy()
    size = np.bincount(ev, minlength=n)
    crowd = pd.Series(f.in_hour.to_numpy() > C).groupby(ev).any().to_numpy()
    groups = {"all": np.ones(len(f), bool), "events with a crowd hour": crowd[ev], "events without": ~crowd[ev]}
    seen = {"1 to 3 at their bid": (f.crowd_seen < 4).to_numpy(), "4 to 50": f.crowd_seen.between(4, 50).to_numpy(), "over 50": (f.crowd_seen > 50).to_numpy()}

    def fig(x: np.ndarray, k: np.ndarray) -> str:
        a, q = r.per_event(x, ev, [p[k[p]] for p in picks], n)
        z = q > 0
        lo, hi = r.drawn_range(a[z], q[z], r.CFG["seed"])
        cnt = np.bincount(ev, count * k, n)
        sm = np.bincount(ev, count * k * x, n)
        m = np.random.default_rng(1).multinomial(z.sum(), np.full(z.sum(), 1 / z.sum()), 5000)
        y = (m @ sm[z]) / (m @ cnt[z])
        return f"{r.figure(a, q):6.2%} ({lo:.1%} to {hi:.1%}) an event, {sm.sum() / cnt.sum():6.2%} ({np.quantile(y, .05):.1%} to {np.quantile(y, .95):.1%}) a fill"

    print(f"\n######## half {h}")
    money = STAKE * np.bincount(ev, count * net, n) / yrs
    first = f.groupby("event").hour.min()
    print(f"1. dollars a year {money.sum():.0f}; crowd events (an hour with over {C} fills) {crowd.sum()} of {n}, their dollars {money[crowd].sum():.0f}, their share of a lot's fills {np.bincount(ev, count, n)[crowd].sum() / count.sum():.0%}")
    order = [i for i in np.argsort(-money) if crowd[i]]
    for i in sorted(order):
        k = ev == i
        print(f"   {r.when(first[i])}  market fills {size[i]:4d}, a lot's {count[k].sum():5.1f}, mean a fill {(count[k] * net[k]).sum() / max(count[k].sum(), 1e-9):7.2%}, dollars in the half {money[i] * yrs:6.0f}")
    print("   without the best crowd event, two, three: " + ", ".join(f"{money.sum() - money[order[:k]].sum():.0f}" for k in (1, 2, 3)) + " dollars a year")
    rng = np.random.default_rng(2)
    cm = money[crowd]
    draw = rng.multinomial(len(cm), np.full(len(cm), 1 / len(cm)), 5000) @ cm
    print(f"   only crowd events drawn again (others kept): {np.quantile(draw, .05) + money[~crowd].sum():.0f} to {np.quantile(draw, .95) + money[~crowd].sum():.0f} dollars a year; crowd events alone {fig(net, groups['events with a crowd hour'])}")
    cost, live = f.cost.to_numpy(), f.others.to_numpy() >= 5
    price = np.array([first_open(w["bars"](i)[0], b + 1, stop) for i, b in zip(f.coin, f.bar)])
    nxt = (1 + f.gross.to_numpy()) * f.bid.to_numpy() / price - 1
    print(f"2. from the close of the fill bar to the sale, before cost (fills with at least 5 others: {(count * live).sum() / count.sum():.0%})")
    after, oth = f.after_close.to_numpy(), f.other_close.to_numpy()
    for lab, k in groups.items():
        k = k & live
        print(f"   {lab:26s} filled {fig(after, k)}\n   {'':26s} others {fig(oth, k)}\n   {'':26s} difference {fig(after - oth, k)}")
    print("3. bought at the open of the NEXT bar, same sale, after cost (0.15%, 1% more in crowded hours); no resting order")
    for lab, k in (groups | seen | {str(y): r.years(f.bar) == y for y in np.unique(r.years(f.bar))}).items():
        print(f"   {lab:26s} {fig(nxt - cost, k)}")
    print(f"   others, next open, after the same cost {fig(f.other_next.to_numpy() - cost, live)}")
    print(f"   dollars a year with the same places {STAKE * (count * (nxt - cost)).sum() / yrs:.0f}; the bid is {np.average(price / f.bid.to_numpy() - 1, weights=count):.2%} a fill under the next open")
    print(f"   without the five best events {r.without_best(*r.per_event(nxt - cost, ev, picks, n), 5):.2%} an event")
    lose = net < 0
    print(f"4. fills that lost {(count * lose).sum() / count.sum():.0%} of a lot's; only these served: {fig(net, lose)}, dollars a year {STAKE * (count * net * lose).sum() / yrs:.0f}")
    for s in (0.9, 0.7, 0.5, 0.4, 0.3, 0.25, 0.2, 0.15, 0.1):
        wgt = np.where(lose, 1.0, s)
        top, bot = np.bincount(ev, count * wgt * net, n), np.bincount(ev, count * wgt, n)
        q = r.per_event(net, ev, picks, n)[1]
        m = np.divide(top, bot, out=np.zeros(n), where=bot > 0)
        rng = np.random.default_rng(r.CFG["seed"])
        thin = r.figure(*r.per_event(net, ev, [p[rng.random(len(p)) < wgt[p]] for p in picks], n))
        print(f"   losers all served, winners {s:4.0%}: {(m * q).sum() / q.sum():6.2%} an event with shares as weights, {thin:6.2%} with fills lost by chance (the right one, added after the skeptic's note), {top.sum() / bot.sum():6.2%} a fill, {STAKE * top.sum() / yrs:6.0f} dollars a year")
    f, paths = r.results(g, w)
    grid = np.zeros(stop - start)
    for i, p in enumerate(paths):
        if count[i]:
            grid[f.bar[i] - start : f.bar[i] - start + len(p)] += count[i] * p
            grid[f.bar[i] - start + len(p) :] += count[i] * p[-1]
    eq = r.CFG["account"] + STAKE * grid
    top = np.maximum.accumulate(eq)
    b = int(np.argmin(eq / top))
    at = b + start
    held = [(count[i], w["names"][f.coin[i]].split("/")[0], paths[i][at - f.bar[i]], r.when(f.bar[i])) for i in range(len(f)) if f.bar[i] <= at < f.bar[i] + len(paths[i]) - 1 and count[i] > 0]
    held.sort(key=lambda x: x[0] * x[2])
    print(f"5. mean account of the lots: deepest at {r.when(at)}, {eq[b] / top[b] - 1:.1%} from the peak of {top[b]:.0f}, {(eq[b] - top[b]) / r.CFG['account']:.1%} of the {r.CFG['account']} dollars; places held {sum(x[0] for x in held):.1f}, their mean {sum(x[0] * x[2] for x in held) / sum(x[0] for x in held):.1%}")
    print("   most of it: " + ", ".join(f"{c} {v:.0%} (in {q:.0%} of the lots, filled {t[11:]})" for q, c, v, t in held[:12]))


if __name__ == "__main__":
    for k in (1, 2):
        half(k)
