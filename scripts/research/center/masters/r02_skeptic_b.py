"""The skeptic on the result of step B of `ma_gmx_follow` (development to 2024 only).

`check`   the book a second time with the slow program, its rows, its lead over other spans, and
          books of fifty accounts dealt at random (a chance level, no variant of the rule)
`read`    what the one read would buy, by arithmetic: priors, posterior, words. Opens no price.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "follow")]


def check(draws):
    import book as bk
    import load
    import rules
    import slow
    import study

    cal = rules.dev()
    mk = load.load_market(cal)
    s = study.Study(study.Accounts(load.load_changes(cal), cal), mk)
    b = s.book()
    net, over = b.net(), b.lead(mk)
    start, gate = cal.day(rules.JUDGED_FROM.start_time), cal.day(rules.LEAD_FROM)
    print("gate B again", round(over[gate:].mean() * 365, 6))
    for name, d in (("from 1 October 2023", start), ("from 29 October 2023", gate)):
        n, u = net[d:].mean() * 365, b.usual(mk)[d:].mean() * 365
        print(f" {name}: money {n:+.3f}, usual weights {u:+.3f}, lead {n - u:+.3f}")
    w = study.by_weeks(over[gate:], cal.dates[gate:])
    q = student.ppf(0.975, w["weeks"] - 1) * w["error"]
    print(" weeks", w)
    print(" 95%", round(w["year"] - q, 3), round(w["year"] + q, 3))
    gross = over + b.cost.sum(axis=1) / bk.CAPITAL
    w = study.by_weeks(gross[gate:], cal.dates[gate:])
    print(" before costs", {k: round(v, 3) for k, v in w.items()})
    saved = pd.read_csv(rules.series() / "step_b_daily.csv").net.to_numpy()
    print(" saved series, largest difference", np.abs(saved - net[start:]).max())

    t = b.followed
    first = np.array([cal.first_day(m) * rules.DAY for m in t.month])
    picked = {(m, a) for m, r in s.chosen().items() for a in r.tolist()}
    strangers = sum(k not in picked for k in zip(t.month, t.account, strict=True))
    print(
        "positions",
        len(t),
        "entered before the choice",
        int((t.entry < first).sum()),
        "of accounts not chosen",
        strangers,
    )
    again, lead, left = slow_book(s, mk, slow, bk)
    print(
        "slow program, net",
        np.abs(again - net).max(),
        "lead",
        np.abs(lead - over).max(),
        "left out",
        left,
    )
    print("before the first choice", float(np.abs(net[:start]).sum()))
    move = np.abs(np.diff(np.log(mk.close), axis=0))
    e, c = t.entry.to_numpy(), t.coin.to_numpy()
    print("entries on a bar that moved over 5%", int((move[e - 1, c] > 0.05).sum()))
    day = np.sort(over[gate:])[::-1]
    print(
        "lead a year without its best 1, 3, 5 days",
        [round(day[k:].sum() / len(day) * 365, 3) for k in (1, 3, 5)],
        "without its worst",
        [round(day[:-k].sum() / len(day) * 365, 3) for k in (1, 3, 5)],
    )

    rng, out = np.random.default_rng(20261229), []
    ys = {m: s.values(m)[1] for m in cal.judged}
    for _ in range(draws):
        chosen, gaps = {}, []
        for m in cal.judged:
            e = s.eligible[m]
            k = rng.permutation(len(e))
            chosen[m] = e[k[:50]]
            gaps.append(ys[m][k[:50]].mean() - ys[m][k[50:]].mean())
        r = s.book(chosen)
        x = r.lead(mk)[gate:]
        out.append((np.mean(gaps), x.mean() * 365, r.cost[gate:].sum() / bk.CAPITAL * 365 / len(x)))
    g, x, cost = np.array(out).T
    a, up = g >= 0.005, x > 0
    print(
        f"{draws} dealt books: lead {x.mean():+.3f} scatter {x.std(ddof=1):.3f}"
        f" cost {cost.mean():.3f}"
    )
    print(
        f" pass A {a.mean():.3f} B {up.mean():.3f} both {(a & up).mean():.3f}"
        f" correlation {np.corrcoef(g, x)[0, 1]:.2f}"
    )
    both = (g >= 0.00548) & (x >= over[gate:].mean() * 365)
    print(f" both figures reached {both.mean():.3f}, lead alone {(x >= 0.0228).mean():.3f}")


def slow_book(s, mk, slow, bk):
    rows = bk.candidates(s.list, s.chosen())
    rows = rows.assign(exit=np.where(rows.open, None, rows.exit)).to_dict("records")
    for r in rows:
        r["entry"], r["coin"] = int(r["entry"]), int(r["coin"])
    return slow.replay(rows, mk, bk.STAKE, bk.CAPITAL, 100.0, False)


def read():
    rng, n = np.random.default_rng(1), 2_000_000
    seen, error = 0.025, 0.102  # step B, a year; weeks give 0.028 and 0.100
    swing = 0.108  # of the lead a year, from the 61 weeks of the book
    late = swing / (99 / 52.14) ** 0.5
    limit = student.ppf(0.95, 98)

    def some(weight, mean, sd, idle=-0.14):
        skill = rng.random(n) < weight
        return np.where(skill, rng.normal(mean, sd, n), rng.normal(idle, 0.03, n))

    priors = {
        "mine: 3 in 4 no skill (-14%), else 0 +- 10": some(0.25, 0.0, 0.10),
        "the same, no skill at -21%": some(0.25, 0.0, 0.10, -0.21),
        "the plan's: 0 +- 10": rng.normal(0.0, 0.10, n),
        "no opinion: all from -60 to +60 alike": rng.uniform(-0.6, 0.6, n),
    }
    print(f"error of the read {late:.3f}, SHOWN needs a lead of {limit * late:.3f} a year")
    for name, true in priors.items():
        weight = np.exp(-(((seen - true) / error) ** 2) / 2)
        true = rng.choice(true, 400_000, p=weight / weight.sum())
        lo, mid, hi = np.quantile(true, [0.025, 0.5, 0.975])
        print(
            f"{name}: mean {true.mean():+.3f}, middle {mid:+.3f}, 95% {lo:+.3f} to {hi:+.3f},"
            f" above 0 {(true > 0).mean():.2f}, 10% or more {(true >= 0.10).mean():.2f}"
        )
        for wide in (1.0, 1.5):
            lead = true + rng.normal(0, late * wide, len(true))
            for market in (0.0, 0.10):
                money = lead + rng.normal(market, 0.223 / 1.9**0.5, len(true))
                shown = (lead > limit * late * wide) & (money > 0)
                wrong = (shown & (true <= 0)).sum() / max(shown.sum(), 1)
                between = ((lead > 0) & ~shown).mean()
                print(
                    f"   swing x{wide}, usual weights earn {market:.0%}: SHOWN {shown.mean():.3f}"
                    f" with 10% {(shown & (money >= 0.10)).mean():.3f}"
                    f" AGAINST {(lead <= 0).mean():.2f} NOT SHOWN {between:.2f}"
                    f" | of SHOWN truly 0 or less {wrong:.2f}"
                )
    for true in (-0.14, 0.0, 0.05, 0.10, 0.20):
        lead = true + rng.normal(0, late, 400_000)
        up, down = (lead > limit * late).mean(), (lead <= 0).mean()
        print(f"truly {true:+.0%}: SHOWN {up:.2f} AGAINST {down:.2f}")


if __name__ == "__main__":
    check(int(sys.argv[2])) if sys.argv[1] == "check" else read()
