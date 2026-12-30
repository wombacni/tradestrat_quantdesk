# ruff: noqa: E501  (tables of figures)
"""masters-r05, point 3: the band's saved gain BEFORE costs by year and before and after publication.

Arithmetic on nl_results/intraday_band (dev, locked). No rule is run. The saved series are
already net of the T-bill (a flat day is zero), so nothing is subtracted; the result page's
1.28, 1.36 and -0.24 are reproduced as a check.
Publication: 10 May 2024 is the date of the paper's first version; the registered side read began
on 1 May 2024 and is kept.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

B = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/intraday_band"
CUT = pd.Timestamp("2024-05-01")


def load() -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(B / f"{p}_daily.parquet") for p in ("dev", "locked")])
    out = pd.DataFrame(index=d.index)
    out["book"] = d.gross
    for f in ("SPY", "QQQ"):                       # cost is linear: base minus double = 1 bp's cost
        cost = d[f"cell_{f}"] - d[f"cell_{f}__2x"]
        out[f] = d[f"cell_{f}"] + cost
        out[f"traded_{f}"] = cost / 1e-4
    out["cost1"] = d.headline - d.headline__2x
    out["held"] = d.buy_and_hold
    out["twin"] = d.twin
    out["long_short"] = 2 * d.long_short - d.long_short__2x
    return out


def sharpe(x):
    return x.mean() / x.std() * 252 ** 0.5


if __name__ == "__main__":
    d = load()
    print(d.index.min().date(), d.index.max().date(), len(d),
          "check: book is half and half:", (d.book - (d.SPY + d.QQQ) / 2).abs().max())
    parts = {str(y): d[d.index.year == y] for y in range(2016, 2027)}
    parts |= {"2016-21": d[:"2021"], "2022-Apr24": d["2022":"2024-04-30"], "all before": d[d.index < CUT],
              "from May 24": d[d.index >= CUT], "all": d}
    rows = []
    for name, x in parts.items():
        t = x.cost1.mean() / 1e-4                  # traded value a day over equity
        rows.append([name, len(x), x.book.mean() * 252e2, sharpe(x.book), sharpe(x.SPY),
                     sharpe(x.QQQ), t * 252, x.book.mean() / t * 1e4, x.twin.mean() * 252e2,
                     sharpe(x.held), sharpe(x.long_short)])
    net = d.book - d.cost1
    print("check at 1 bp:", round(sharpe(net[:"2021"]), 2), round(sharpe(net["2022":]), 2),
          round(sharpe(net[net.index >= CUT]), 2), "| record 0.59, 0.83, -0.24; before cost",
          round(sharpe(d.book[:"2021"]), 2), round(sharpe(d.book["2022":]), 2), "| record 1.28, 1.36")
    print(pd.DataFrame(rows, columns=["years", "days", "gain % a year before cost", "SR", "SR SPY",
                                      "SR QQQ", "turnover", "break-even bp", "twin %", "held SR",
                                      "long-short SR"]).round(2).to_string(index=False))
    pre, post = d[d.index < CUT].book, d[d.index >= CUT].book
    n = len(post)
    rng = np.random.default_rng(0)

    def blocks(x, m, k=10, draws=20000):
        x = x.to_numpy()
        starts = rng.integers(0, len(x) - k + 1, size=(draws, int(np.ceil(m / k))))
        v = x[(starts[..., None] + np.arange(k)).reshape(draws, -1)[:, :m]]
        return v.mean(1) / v.std(1, ddof=1) * 252 ** 0.5

    years = n / 252
    se = ((1 + 0.5 * sharpe(post) ** 2 / 252) / years) ** 0.5
    print(f"\nafter: {n} days, {years:.2f} years, SR {sharpe(post):.2f}, error {se:.2f}")
    for true in (1.0, 1.2, sharpe(pre)):           # mean set to the true ratio, own shape of the days
        y = pre - pre.mean() + true * pre.std() / 252 ** 0.5
        s = blocks(y, n)
        print(f"true {true:.2f}: chance of a stretch this bad {np.mean(s <= sharpe(post)):.3f}")
    s = blocks(post - post.mean(), n)
    print(f"true 0: chance of a stretch this good {np.mean(s >= sharpe(post)):.3f}")
    diff = blocks(pre, len(pre), draws=5000) - blocks(post, n, draws=5000)
    print("before less after, SR:", round(sharpe(pre) - sharpe(post), 2), "95%",
          np.percentile(diff, [2.5, 97.5]).round(2), "share below zero", (diff < 0).mean().round(3))
    r = pd.Series({d.index[i + n - 1]: sharpe(d.book.iloc[i:i + n])
                   for i in range(0, len(d) - n + 1)})
    old = r[r.index < CUT]
    print(f"rolling windows of {n} days wholly before: lowest {old.min():.2f} ending "
          f"{old.idxmin().date()}, median {old.median():.2f}, share at or below after "
          f"{(old <= sharpe(post)).mean():.3f}")
    cuts = np.array_split(np.arange(n), 3)
    print("after, in thirds:", [(str(post.index[c[0]].date()), round(sharpe(post.iloc[c]), 2))
                                for c in cuts])
    best = post.sort_values(ascending=False)
    print("after, sum %:", round(post.sum() * 100, 2), "without best five days",
          round((post.sum() - best.head(5).sum()) * 100, 2), best.head(3).round(4).to_dict())
    for name, x in (("before", d[d.index < CUT]), ("after", d[d.index >= CUT])):
        gap = x.book - x.twin                      # against the same funds held at the same exposure
        one = x.book.drop(x.book.idxmax())
        print(name, "band less held at equal exposure, before cost, % a year:",
              round(gap.mean() * 252e2, 2), "t", round(gap.mean() / gap.std() * len(gap) ** 0.5, 2),
              "| without its best day", x.book.idxmax().date(), "SR", round(sharpe(one), 2),
              "gain % a year", round(one.mean() * 252e2, 2))
