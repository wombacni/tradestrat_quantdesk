# ruff: noqa: E501
"""Steps 2 to 4 of p2_plan.yaml: the rule against its comparisons, spells, the owner's measure, the pair, luck checks."""

import numpy as np
import p2_lib as p
import pandas as pd

A = "2006-08-01"
SUB = {
    "2006-10": (A, "2010-12-31"),
    "2011-16": ("2011-01-01", "2016-12-31"),
    "2017-21": ("2017-01-01", "2021-12-31"),
}
ONE = pd.Series(1.0, p.DAYS)
on = p.signal()
g = p.gate()


def b(stock, cover, **k):
    return p.book(stock, cover, k.pop("start", A), **k)[0]


def same_vol(r):
    m, f = p.SPY.loc[r.index], p.RF.loc[r.index]
    k = (r - f).std() / (m - f).std()
    return f + k * (m - f), k


def fmt(x):
    return (
        f"growth {x['growth']:.1%} vol {x['vol']:.1%} sharpe {x['sharpe']:.2f} loss {x['loss']:.1%} "
        f"({x['loss_from']} to {x['loss_to']}) worst month {x['worst_month']:.1%} {x['worst_month_date']}"
    )


def build(mult=1.0, start=A):
    k = 0.9 / g.shift().loc[start:].mean()
    k90 = {"mult": mult, "start": start}
    out = {
        "held": p.SPY.loc[start:],
        "less 90/10": b(0.9 * ONE, 0 * ONE, **k90),
        "RULE": b(0.9 * ONE, 0.1 * on, **k90),
        "permanent": b(0.9 * ONE, 0.1 * ONE, **k90),
        "gate at 90%": b(k * g, 0 * ONE, **k90),
        "gate alone, 90% x gate": b(0.9 * g, 0 * ONE, **k90),
        "gate alone, full": b(g, 0 * ONE, **k90),
        "PAIR": b(0.9 * g, 0.1 * on, **k90),
    }
    out["less, rule's volatility"], share = same_vol(out["RULE"])
    print(
        "gate average share",
        round(g.shift().loc[start:].mean(), 3),
        "scale",
        round(k, 3),
        "| same-volatility share",
        round(share, 3),
    )
    return out


if __name__ == "__main__":
    pd.set_option("display.width", 250)
    B = build()
    rows = []
    for n, r in B.items():
        x = p.line(r)
        rows.append({"book": n, "period": "2006-21", **x})
        for s, (a, z) in SUB.items():
            rows.append({"book": n, "period": s, **p.line(r.loc[a:z])})
        p.log(n, "2006-08 to 2021-12", fmt(x))
    t = pd.DataFrame(rows)
    t.round(4).to_csv(p.HERE / "p2_books.csv", index=False)
    print(t[t.period == "2006-21"].round(3).to_string(index=False))
    q = t.assign(
        s=t.growth.map("{:.1%}".format)
        + " "
        + t.sharpe.map("{:.2f}".format)
        + " "
        + t.loss.map("{:.0%}".format)
    )
    print(q.pivot(index="book", columns="period", values="s").loc[list(B)].to_string())

    print("\npaired differences, log growth a year")
    for x, y in (
        ("RULE", "less 90/10"),
        ("RULE", "less, rule's volatility"),
        ("RULE", "permanent"),
        ("RULE", "gate at 90%"),
        ("RULE", "held"),
        ("PAIR", "gate alone, 90% x gate"),
        ("PAIR", "gate alone, full"),
        ("PAIR", "RULE"),
        ("PAIR", "held"),
    ):
        for s, (a, z) in {"all": (A, "2021-12-31"), **SUB}.items():
            m = p.month_boot(B[x].loc[a:z], B[y].loc[a:z])
            fig = f"{m['diff']:+.2%} a year [{m['lo']:+.2%}, {m['hi']:+.2%}] t {m['t']:.2f} share<=0 {m['p0']:.3f}"
            print(f"{x} less {y} {s}: {fig}")
            if s == "all":
                p.log(f"{x} less {y}", "2006-08 to 2021-12", fig)
    f = p.RF.loc[A:]
    for n in ("RULE", "PAIR"):
        al, be, tt = p.v.nw_alpha(B[n] - f, B["held"] - f)
        print(n, f"alpha {al:.2%} beta {be:.2f} t {tt:.2f}")

    print("\nowner's measure against SPY")
    h = p.line(B["held"])
    for n in B:
        if n == "held":
            continue
        x = p.line(B[n])
        o = p.owner(B[n], B["held"])
        fig = f"growth {x['growth'] - h['growth']:+.2%}, loss ratio {x['loss'] / h['loss']:.2f}; resamples both {o[0]:.0%}, growth {o[1]:.0%}, loss {o[2]:.0%}"
        print(n, fig)
        p.log(f"owner's measure, {n}", "2006-08 to 2021-12", fig)

    print("\ncosts")
    for m in (0, 2):
        z = b(0.9 * ONE, 0.1 * on, mult=m)
        l0 = b(0.9 * ONE, 0 * ONE, mult=m)
        z2 = b(0.9 * g, 0.1 * on, mult=m)
        fig = f"rule {fmt(p.line(z))}; diff to less {p.month_boot(z, l0)['diff']:+.2%}; pair {p.line(z2)['growth']:.1%} {p.line(z2)['loss']:.1%}"
        print(m, fig)
        p.log(f"cost x{m}", "2006-08 to 2021-12", fig)

    # ---------------------------------------------------------------- spells
    held = on.shift().loc[A:].fillna(0)
    d = np.log1p(B["RULE"]) - np.log1p(B["less 90/10"])
    part = p.book(0.9 * ONE, 0.1 * on, A)[1]
    spy = p.SPY.loc[A:]
    print(
        "\nheld days",
        int(held.sum()),
        f"{held.mean():.1%}",
        "missing cover while held",
        int(p.COVER.loc[A:][held > 0].isna().sum()),
    )
    for gap, tag in ((1, "spells"), (21, "episodes")):
        S = p.spells(held, gap)
        z = []
        for a, e in S:
            i, j = d.index.get_loc(a), d.index.get_loc(e)
            i0 = max(i - 1, 0)  # the entry cost falls on the day before
            z.append(
                {
                    "from": a.date(),
                    "to": e.date(),
                    "held": int(held.iloc[i : j + 1].sum()),
                    "gain": d.iloc[i0 : j + 1].sum(),
                    "worst_run": p.dd(part.iloc[i0 : j + 1]).min(),
                    "spy": (1 + spy.iloc[i : j + 1]).prod() - 1,
                }
            )
        z = pd.DataFrame(z)
        z.round(4).to_csv(p.HERE / f"p2_{tag}.csv", index=False)
        tot = z.gain.sum()
        pos = z.gain.clip(lower=0)
        fig = f"{len(z)} {tag}, {int((z.gain > 0).sum())} gained, median {z.gain.median():+.2%}, sum {tot:+.1%} (log), gains {pos.sum():+.1%}, losses {z.gain.clip(upper=0).sum():+.1%}, effective number {pos.sum() ** 2 / (pos**2).sum():.1f}"
        print(fig)
        p.log(tag, "2006-08 to 2021-12", fig)
        if gap == 21:
            print(z.sort_values("gain", ascending=False).round(4).to_string(index=False))
        else:
            print(z.sort_values("gain").head(6).round(4).to_string(index=False))
            print(z.sort_values("gain").tail(8).round(4).to_string(index=False))
            print(
                "length of spells",
                z.held.describe().round(1).to_dict(),
                "| up to 5 days",
                int((z.held <= 5).sum()),
                round(z.gain[z.held <= 5].sum(), 4),
            )
        best = z.sort_values("gain", ascending=False)
        for n in (1, 2, 3):
            o2 = on.copy()
            for _, x in best.head(n).iterrows():
                i = p.DAYS.get_loc(pd.Timestamp(x["from"])) - 1
                j = p.DAYS.get_loc(pd.Timestamp(x["to"]))
                o2.iloc[i:j] = 0.0
            y = b(0.9 * ONE, 0.1 * o2)
            m = p.month_boot(y, B["less 90/10"])
            y2 = b(0.9 * g, 0.1 * o2)
            x = p.line(y)
            fig = f"growth {x['growth']:.1%} loss {x['loss']:.1%}, against less {m['diff']:+.2%} [{m['lo']:+.2%}, {m['hi']:+.2%}] t {m['t']:.2f}; pair {p.line(y2)['growth']:.1%} {p.line(y2)['loss']:.1%}"
            print(
                f"without the best {n} {tag} ({', '.join(str(q) for q in best['from'].head(n))}): {fig}"
            )
            p.log(f"without the best {n} {tag}", "2006-08 to 2021-12", fig)
    yr = d.groupby(d.index.year).sum()
    print("by year, rule less 90/10", yr.map("{:+.1%}".format).to_dict())
    c = d.cumsum()
    under = c - c.cummax()
    print(
        "longest bleed",
        f"{under.min():.1%}",
        c.loc[: under.idxmin()].idxmax().date(),
        under.idxmin().date(),
    )
    calm = d[d.index.year.isin([2012, 2013, 2014, 2016, 2017, 2019, 2021])]
    print("calm years 2012-14, 16, 17, 19, 21 a year", f"{calm.mean() * 252:+.2%}")
    print("worst days of the cover's part", part.nsmallest(5).round(4).to_dict())
