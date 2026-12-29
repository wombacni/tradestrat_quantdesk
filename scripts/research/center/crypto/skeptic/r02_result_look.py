# ruff: noqa: E501
"""Skeptic, crypto-r02, result of step 1: the extreme cases against raw files and spot, what carries the figure, how often a rule without effect passes, what the read can say.

    python r02_result_look.py <scratch folder with own.pkl of r02_result_raw.py>
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r02_result_raw as raw
from scipy.stats import t as student

T = pd.read_csv(raw.STORE / "nl_results/center/crypto/newperp/step1_cases.csv", parse_dates=["decision", "week"])
own, later = pickle.load(open(Path(sys.argv[1]) / "own.pkl", "rb"))
D, H = raw.D, raw.H
spot = raw.spot

print("FORCED CLOSINGS: level / entry; high of the bar / level; close of the bar / level; bars whose high (close) lies at or above the level in the week; largest move of a 5-minute close in the hour before and after; spot's top until then / level")
for x in own:
    if x["forced"] is None:
        continue
    a, b, e = x["day"] + H, x["day"] + 7 * D + H, x["entry"]
    f = raw.span(x["sym"], "5m", a, b)
    near = f.close[(f.index > x["forced"] - H) & (f.index <= x["forced"] + H)].pct_change().abs().max()
    s = spot(x["sym"], a, b)
    top = "no spot" if s is None else f"{s.high[s.index <= x['forced'] + pd.Timedelta(minutes=5)].max() / x['level']:.3f} (week {s.high.max() / x['level']:.3f}, spot/perp at entry {s.close.asof(a) / e:.3f})"
    print(f"  {x['sym']:14s} {x['day']:%Y-%m-%d} {x['forced']:%m-%d %H:%M} level {x['level'] / e:.4f}, funding so far {x['so far']:+.3f}, high {x['high'] / x['level']:.4f}, close {x['bar_close'] / x['level']:.4f}, bars {x['bars above']} ({x['closes above']}), step {near:.1%}, ten {x['long']:+.1%}, spot {top}")
print("\nTEN LARGEST GAINS: price at entry and exit, the same on spot, largest hourly move, silent hours, the ten")
for i in T.sort_values("net", ascending=False).index[:10]:
    x = own[i]
    a, b = x["day"] + H, x["day"] + 7 * D + H
    h = raw.span(x["sym"], "1h", a - H, b)
    s = spot(x["sym"], a - H, b)
    sp = "no spot" if s is None else f"spot {1 - s.close.asof(b) / s.close.asof(a):+.3f}"
    best = sorted(x["legs"].items(), key=lambda z: -z[1])[:2]
    print(f"  {x['sym']:14s} {x['day']:%Y-%m-%d} {x['entry']:.6g} -> {h.close.asof(b):.6g} short {x['short']:+.3f} ({sp}), step {h.close.pct_change().abs().max():.1%}, hours {len(h) - 1}, funding {x['funding']:+.4f}, ten {x['long']:+.3f}, best {[(k, round(v, 2)) for k, v in best]}")
x = next(x for x in own if x["sym"] == "BTCSTUSDT")
h = raw.span("BTCSTUSDT", "1h", x["day"], x["day"] + 60 * D)
print("\nBTCST: last hours with a trade in the week", [(str(i)[5:16], float(v)) for i, v in h.close[h.index <= x["day"] + 7 * D + H].tail(3).items()], "| first trades after it", [(str(i), float(v)) for i, v in h.close[h.index > x["day"] + 7 * D + H].head(2).items()], "| entry", x["entry"])

print("\nALL PRICES: hourly moves beyond 50% in a held short:", [(x["sym"], f"{x['day']:%Y-%m-%d}", round(float(m), 2)) for x in own if (m := raw.span(x["sym"], "1h", x["day"], x["day"] + 7 * D + H).close.pct_change().abs().max()) > .5])
legs = pd.DataFrame([{"case": i, "coin": k, "w": v / 10, "y": x["day"].year} for i, x in enumerate(own) for k, v in x["legs"].items()])
g = legs.groupby("coin").agg(points=("w", lambda z: 100 * z.sum() / len(own)), cases=("w", "size")).sort_values("points", ascending=False)
print("\nTHE TEN: points of the mean by coin (sum", round(g.points.sum(), 2), ")\n", g.head(8).round(2).to_string(), "\n", g.tail(4).round(2).to_string())
wk = T.groupby("week").agg(n=("net", "size"), net=("net", "sum"), ten=("price of the ten", "sum"), short=("price of the short", "sum"))
print("\nWEEKS: points of the mean\n", (wk[["net", "ten", "short"]] / 2.82).join(wk.n).sort_values("net", ascending=False).iloc[[0, 1, 2, -3, -2, -1]].round(2).to_string())
nov = (T.decision >= "2024-11-01") & (T.decision < "2024-12-01")
print("cases decided in November 2024", int(nov.sum()), "points of the mean: net", round(T.net[nov].sum() / 2.82, 2), "ten", round(T["price of the ten"][nov].sum() / 2.82, 2), "short", round(T["price of the short"][nov].sum() / 2.82, 2))
lead = T["before costs"] - T["four weeks later, before costs"]
last = np.array([v == "2024-11-04" for v in T.week.dt.strftime("%Y-%m-%d")])
print("without the week of 4 November 2024: net", f"{T.net[~last].mean():+.2%}", "lead", f"{lead[~last].mean():+.2%}")
T["y"] = T.decision.dt.year
print("\nBY YEAR AND KIND: cases, price of the short, of the ten, net\n", T.groupby(["kind", "y"]).agg(n=("net", "size"), short=("price of the short", "mean"), ten=("price of the ten", "mean"), net=("net", "mean")).mul([1, 100, 100, 100]).round(1).to_string())
print("correlation of the two legs' prices", round(T["price of the short"].corr(T["price of the ten"]), 2), "| median of the coin's own price after a week (not forced)", f"{-T['price of the short'][T['ended by'] != 'forced'].median():+.1%}")


def err(x, w):
    x = np.asarray(x)
    z = np.bincount(np.unique(w, return_inverse=True)[1], x - x.mean())
    return float(np.sqrt((z**2).sum() * len(z) / (len(z) - 1)) / len(x))


k = T.kind == "known"
dif = T.net[~k].mean() - T.net[k].mean()
z = T.net - T.groupby("kind").net.transform("mean")
c = np.where(k, -1 / k.sum(), 1 / (~k).sum())
s = pd.Series(z * c).groupby(T.week.to_numpy()).sum()
e = float(np.sqrt((s**2).sum() * len(s) / (len(s) - 1)))
print(f"\nnew less known {dif:+.2%}, error {e:.2%}, t {dif / e:.2f}")
print("price of the ten: mean", f"{T['price of the ten'].mean():+.2%} error {err(T['price of the ten'], T.week):.2%}", "| price of the short error", f"{err(T['price of the short'], T.week):.2%}")

no = T["no funding file"]
print("\nNO FUNDING FILE:", T[no][["contract", "decision", "net", "four weeks later, before costs", "ended by"]].to_string(index=False))
print("to turn D1 their funding together must be", f"{-T.net.sum():+.2f}", "stakes; to turn D2", f"{-lead.sum():+.2f}", "; greatest funding of a short in any other case", f"{min(x['short funding'] for x in own):+.3f} to {max(x['short funding'] for x in own):+.3f}")
known_forced = [float(raw.paid(x["sym"], x["day"] + H, x["day"] + 7 * D + H, x["entry"], raw.span(x["sym"], "1h", x["day"] - D, x["day"] + 7 * D + H).close).sum()) for x in own if x["forced"] is not None]
print("funding of the whole week in the forced cases (not booked)", np.round(sorted(known_forced), 3).tolist())

# --- a rule without effect, and the read
rng = np.random.default_rng(20261231)
T["lead"] = lead
T["x"], T["l"] = T.net - T.groupby(["y", "kind"]).net.transform("mean"), T.lead - T.groupby(["y", "kind"]).lead.transform("mean")
T["x0"], T["l0"] = T.net - T.net.mean(), T.lead - T.lead.mean()


def weeks(d, cols):
    return [v[cols].to_numpy() for _, v in d.groupby("week")]


def draw(p, n):
    out, size, i = [], 0, 0
    while (size < n) if n else (i < len(p)):
        v = p[rng.integers(len(p))]
        out.append(np.c_[v, np.full(len(v), i)])
        size, i = size + len(v), i + 1
    return np.concatenate(out)


print("\nHOW OFTEN BOTH CONDITIONS HOLD, whole weeks drawn, true net and true lead as given")
cost = -T.costs.mean()
for nm, cols in (("centred by year and kind", ["x", "l"]), ("centred once", ["x0", "l0"])):
    p = weeks(T, cols)
    for net, ld, say in ((-cost, 0, "no effect at all"), (0, 0, "just the costs, no lead"), (.0170 - cost, .0131, "as seen")):
        r = np.array([(v[:, 0].mean() + net > 0, np.nanmean(v[:, 1]) + ld > 0) for v in (draw(p, 0) for _ in range(6000))])
        print(f"  {nm:25s} {say:24s} D1 {r[:, 0].mean():.0%} D2 {r[:, 1].mean():.0%} both {r.all(axis=1).mean():.0%}")


def word(v):
    x, g = v[:, 0], v[:, -1]
    e, n = err(x, g), len(np.unique(g))
    pv = student.sf(x.mean() / e, n - 1)
    return "AGAINST" if x.mean() <= 0 else "CONFIRMED" if pv <= .05 else "WORTH WATCHING" if pv <= .10 and np.sort(x)[:-3].mean() > 0 else "NOT SHOWN"


print("\nTHE READ, 265 cases drawn in whole weeks from the new coins of 2023 and 2024, centred; with forced closings as they were")
d = T[(T.kind == "new") & (T.y >= 2023)]
for f in (1.0, 1.25):
    for gross in (0, .0170, .0195, .039, .0507):
        q = pd.Series([word(np.c_[f * v[:, 0] + gross - .0038, v[:, -1]]) for v in (draw(weeks(d, ["x"]), 265) for _ in range(3000))]).value_counts(normalize=True)
        print(f"  scatter x{f:<4} before costs {gross:.2%}: " + ", ".join(f"{w} {100 * q.get(w, 0):.0f}" for w in ("CONFIRMED", "WORTH WATCHING", "NOT SHOWN", "AGAINST")))

A = pd.read_csv(raw.STORE / "nl_results/center/crypto/newperp/step1_daily.csv", parse_dates=["date"]).set_index("date")
eq = 25000 * (1 + A.gain.cumsum())
top = np.maximum(eq.cummax(), 25000)
t = T["in the account"]
print("\nTHE ACCOUNT: cases taken x 2,500", round(2500 * T.net[t].sum()), "| end", round(eq.iloc[-1]), "| at the end of each year", eq.groupby(eq.index.year).last().round().astype(int).to_dict(), "| lowest", round(eq.min()), str(eq.idxmin())[:10], "| deepest, daily", f"{(eq / top - 1).min():.1%}", str((eq / top - 1).idxmin())[:10],
      "| days from the top before it to a new top", str(eq[: (eq / top - 1).idxmin()].idxmax())[:10], "| gain without November and December 2024", round(25000 * A.gain[A.index < "2024-11-01"].sum()), "| skipped cases, mean net", f"{T.net[~t].mean():+.2%}")
print("longest time below an old high, days:", int((eq < top).astype(int).groupby((eq >= top).cumsum()).sum().max()), "| mean exposure", f"{A.exposure.mean():.0%}")
