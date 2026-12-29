# ruff: noqa: E501
"""Skeptic, models-r03: the four words as the plan really runs (AGAINST and CONFIRMED at the first look end it), and what each
clause costs in cases of 100. Own draw from the seen days by coin (r03_coins.py): blocks of 28 days, 13 + 13, mean set by an equal
shift of every day of the book, taken from the coins in proportion to their share of the gross swing (the lead scales each mean)."""
import sys

import numpy as np
import pandas as pd

z = np.load(sys.argv[1])
each, turn, split = z["each"], z["turn"], int(z["split"])
net = each.sum(1)
sd = net.std(ddof=1)
part = np.abs(each).sum(0) / np.abs(each).sum()
ok = np.r_[np.arange(0, split - 27), np.arange(split, len(net) - 27)]
C, T = (np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, 0)]) for x in (each, turn[:, None]))


def t_of(x, L=10):
    u = x - x.mean(1, keepdims=True)
    v = (u * u).sum(1) + 2 * sum((1 - j / (L + 1)) * (u[:, j:] * u[:, :-j]).sum(1) for j in range(1, L + 1))
    return x.mean(1) * x.shape[1] / np.sqrt(v * x.shape[1] / (x.shape[1] - 1))


def look(x, coin, traded, c):
    s = x.mean(1) / x.std(1, ddof=1) * 365**.5
    top = np.sort(coin, 1)[:, -3:].sum(1)
    return {"yes": t_of(x) >= c, "bad": x.mean(1) <= 0, "s": s >= .6306, "ten": x.sum(1) > traded * 5e-4, "three": x.sum(1) > top, "ratio": s}


out = {}
for true in (0., .5, 1., 1.6):
    rng, got, n = np.random.default_rng(11), {}, 0
    add = true * sd / 365**.5 - net.mean()
    for _ in range(100):
        k = rng.integers(len(ok), size=(200, 26))
        x = net[(ok[k][:, :, None] + np.arange(28)).reshape(200, -1)] + add
        coin, traded = C[ok[k] + 28] - C[ok[k]], (T[ok[k] + 28] - T[ok[k]])[:, :, 0]
        a = look(x[:, :364], coin[:, :13].sum(1) + 364 * add * part, traded[:, :13].sum(1), 2.373)
        b = look(x, coin.sum(1) + 728 * add * part, traded.sum(1), 1.678)
        on = ~a["yes"] & ~a["bad"]
        w = {k_: v["s"] & v["ten"] & v["three"] & ~v["yes"] & ~v["bad"] for k_, v in (("a", a), ("b", b))}
        rest = on & ~b["yes"] & ~b["bad"]
        one = {"1 CONFIRMED": a["yes"], "1 AGAINST": a["bad"], "1 WORTH WATCHING": w["a"], "1 NOT SHOWN": on & ~w["a"],
               "plan ends CONFIRMED": a["yes"] | (on & b["yes"]), "plan ends WORTH WATCHING": on & w["b"], "plan ends AGAINST": a["bad"] | (on & b["bad"]),
               "plan ends NOT SHOWN": rest & ~w["b"],
               "cost of AGAINST at look 1: CONFIRMED lost": a["bad"] & b["yes"], "  WORTH WATCHING lost": a["bad"] & w["b"],
               "NOT SHOWN at the end by ratio alone": rest & ~b["s"] & b["ten"] & b["three"], "  by three coins alone": rest & b["s"] & b["ten"] & ~b["three"],
               "  by 10 bp alone": rest & b["s"] & ~b["ten"] & b["three"], "  by ratio and three coins": rest & ~b["s"] & ~b["three"],
               "CONFIRMED at the end but not above zero without three coins": (on & b["yes"] & ~b["three"])}
        n += 200
        for q, v in one.items():
            got[q] = got.get(q, 0) + int(v.sum())
    out[true] = {q: round(100 * v / n, 1) for q, v in got.items()}
print(pd.DataFrame(out).to_string())
y = net[split:]
for name, x, c in (("2022-24", net[:split], each[:split]), ("2025-26", y, each[split:])):
    top = np.sort(c.sum(0))[-3:].sum()
    print(name, f"return {x.mean() * 365:.1%}, t {t_of(x[None])[0]:.2f}, without three best {(x.sum() - top) / len(x) * 365:.1%}, fee of 5 bp more {turn[:split].mean() * 365 * 5e-4 if name == '2022-24' else turn[split:].mean() * 365 * 5e-4:.1%}")
