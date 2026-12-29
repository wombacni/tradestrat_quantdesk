# ruff: noqa: E501
"""The skeptic on the one read of `ma_gmx_follow` (January 2025 to November 2026).

Only after the read has run, on the lead's word for this attack. The rule as frozen, no variant:
is the loss an error, where does it lie, how would fifty accounts dealt at random have done.
Statistics over many accounts only. `faults` and `parts`, `chance <books>`.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "follow")]
import book as bk  # noqa: E402
import load  # noqa: E402
import rules  # noqa: E402
import slow  # noqa: E402
import study  # noqa: E402
from rules import DAY, STEP, ZERO  # noqa: E402

CAL = rules.read()
START = CAL.day(rules.READ_FROM)
YEARS = (CAL.days - START) / 365
CAP = bk.CAPITAL


def loaded():
    mk = load.load_market(CAL)
    s = study.Study(study.Accounts(load.load_changes(CAL), CAL), mk)
    return s, mk, s.book(close_at_end=True)


def weeks(x):
    return study.by_weeks(x[START:], CAL.dates[START:])


def told(name, x):
    w = weeks(x)
    q = student.ppf(0.975, w["weeks"] - 1) * w["error"]
    print(
        f"{name}: {w['year']:+.3f} a year, error {w['error']:.3f}, t {w['t']:.2f},"
        f" 95% {w['year'] - q:+.3f} to {w['year'] + q:+.3f}"
    )
    return w


def date(k):
    return str(pd.Timestamp(ZERO + int(k) * STEP, unit="s"))[:16]


def faults(s, mk, b):
    told("lead", b.lead(mk))
    t = b.followed
    a, e, c = t.entry.to_numpy(), t.exit.to_numpy(), t.coin.to_numpy()
    pnl = bk.by_position(b, mk, START, CAL.days - START, True).to_numpy() / CAP
    print(
        "positions",
        len(t),
        "in the read",
        int((e > START * DAY).sum()),
        "sum",
        pnl.sum().round(4),
        "book",
        b.net()[START:].sum().round(4),
    )
    rows = bk.candidates(s.list, s.chosen())
    rows = rows.assign(exit=np.where(rows.open, None, rows.exit)).to_dict("records")
    for r in rows:
        r["entry"], r["coin"] = int(r["entry"]), int(r["coin"])
    net, lead, left = slow.replay(rows, mk, bk.STAKE, CAP, 100.0, True)
    print(
        "slow program: net",
        np.abs(net - b.net()).max(),
        "lead",
        np.abs(lead - b.lead(mk)).max(),
        left,
    )
    print("== holes")
    stop = START * DAY
    for j, name in enumerate(mk.names):
        on = mk.bar[:, j]
        known = np.flatnonzero(on)
        if not len(known):
            print(name, "never a bar")
            continue
        jump = np.diff(known)
        for i in np.flatnonzero(jump > 12):
            lo, hi = known[i], known[i + 1]
            held = (c == j) & (a < hi) & (e > lo)
            print(
                f" {name} {date(lo)} to {date(hi)} price x{mk.close[hi, j] / mk.close[lo, j]:.3f}"
                f" positions across {held.sum()} result {pnl[held].sum():+.4f}"
            )
    same = np.zeros(len(t), bool)
    for i in range(len(t)):
        p = mk.close[max(a[i] - 12, 0) : a[i] + 13, c[i]]
        same[i] = np.ptp(p) == 0
    print(
        "entries at a price that did not move for an hour before and after",
        same.sum(),
        "result",
        pnl[same].sum().round(4),
    )
    short = t.side.to_numpy() < 0
    hit = short & (mk.close[e, c] >= 1.9 * t.price.to_numpy())
    print("shorts closed at 1.9", hit.sum(), "result", pnl[hit].sum().round(4))
    move = np.abs(mk.close[a, c] / mk.close[np.maximum(a - 1, 0), c] - 1)
    print(
        "entries on a bar that moved over 5%", (move > 0.05).sum(), pnl[move > 0.05].sum().round(4)
    )
    held = np.array(
        [
            mk.paid[y, k] - mk.paid[x, k]
            for x, y, k in zip(np.maximum(a, stop), np.maximum(e, stop), c, strict=True)
        ]
    )
    fund = -(t.side * t.usd / t.price).to_numpy() * held / CAP
    print(
        "funding a year",
        (fund.sum() / YEARS).round(4),
        "largest rate at one stamp",
        float(np.nanmax(np.abs(np.diff(mk.paid[stop:], axis=0)) / mk.close[stop + 1 :])).__round__(
            4
        ),
    )
    print("== the account's own price")
    raw = pd.concat(
        [
            pd.read_parquet(
                p,
                columns=[
                    "account",
                    "block",
                    "market",
                    "isLong",
                    "type",
                    "executionPrice",
                    "sizeDeltaUsd",
                ],
            )
            for p in load.change_files(CAL)
        ],
        ignore_index=True,
    )
    raw = raw[(raw.type == "increase") & (raw.sizeDeltaUsd > 0)]
    ids = np.unique(
        np.concatenate(
            [
                pd.read_parquet(p, columns=["account", "sizeDeltaUsd"])
                .query("sizeDeltaUsd > 0")
                .account.unique()
                for p in load.change_files(CAL)
            ]
        )
    )
    number = {x: i for i, x in enumerate(rules.markets().market)}
    raw = raw.assign(
        account=np.searchsorted(ids, raw.account),
        market=raw.market.map(number),
        side=np.where(raw.isLong, 1, -1),
    ).drop_duplicates(["account", "market", "side", "block"])
    j = t.merge(
        raw[["account", "market", "side", "block", "executionPrice"]],
        on=["account", "market", "side", "block"],
        how="left",
    )
    ratio = np.log10(j.executionPrice.astype(float) / j.price)
    off = (10 ** (ratio - ratio.groupby(j.market).transform("median").round()) - 1).to_numpy()
    print(
        "matched",
        int(np.isfinite(off).sum()),
        "of",
        len(j),
        "middle gap bp",
        np.nanmedian(np.abs(off)) * 1e4,
    )
    for x in (0.02, 0.05, 0.2):
        far = np.abs(off) > x
        print(f" more than {x:.0%} off: {far.sum()} positions, result {pnl[far].sum():+.4f}")
    by = (
        pd.DataFrame({"m": mk_names(j, mk), "off": np.abs(off)})
        .groupby("m")
        .off.agg(["median", "size"])
    )
    print(by.sort_values("median").tail(5))
    late = off * -t.side.to_numpy()
    print(
        "follower's price worse than the account's, mean bp",
        np.nanmean(late[np.abs(off) < 0.02]) * 1e4,
    )
    rng = np.random.default_rng(3)
    worst = 0
    full = load.load_changes(CAL)
    who = pd.Series(np.abs(pnl)).groupby(t.account.to_numpy()).sum().sort_values().index
    some = np.unique(np.r_[who[-25:], rng.choice(who, 40, replace=False)])
    for q in some:
        f = slow.list_of(slow.follower(full, q, s.coin_of, mk), mk)
        _, x, _ = slow.replay(f, mk, 1.0, 1.0, 0.0, False)
        worst = max(worst, np.abs(x - s.leads.net[s.leads.rows([q])[0]]).max())
    print("slow program account by account", len(some), "largest difference", worst)


def mk_names(j, mk):
    return np.array(mk.names)[j.coin.to_numpy()]


def parts(s, mk, b):
    t = b.followed
    pnl = bk.by_position(b, mk, START, CAL.days - START, True).to_numpy() / CAP / YEARS
    live = t.exit.to_numpy() > START * DAY
    cost = b.cost / CAP
    use = bk.usual(b.weight.T).T / CAP * mk.move
    each = (b.gain / CAP - cost - use)[START:]
    told("lead before costs", b.lead(mk) + cost.sum(axis=1))
    told("lead", b.lead(mk))
    for name, d in (("money before costs", b.net() + cost.sum(axis=1)), ("usual", b.usual(mk))):
        told(name, d)
    coin = (
        pd.DataFrame({"lead": each.sum(axis=0), "cost": cost[START:].sum(axis=0)}, index=mk.names)
        / YEARS
    )
    coin = coin.sort_values("lead")
    coin["before costs"] = coin.lead + coin.cost
    print("coins below zero", (coin.lead < 0).sum(), "above", (coin.lead > 0).sum())
    print(coin.head(6).round(3), "\n", coin.tail(4).round(3))
    print(
        "BTC ETH SOL together",
        coin.loc[["BTCUSDT", "ETHUSDT", "SOLUSDT"]].sum().round(3).to_dict(),
        "others",
        coin.drop(["BTCUSDT", "ETHUSDT", "SOLUSDT"]).sum().round(3).to_dict(),
    )
    print("without the three worst coins", (coin.lead.iloc[3:].sum()).round(3))
    for side, name in ((1, "long"), (-1, "short")):
        x = bk.run(t[t.side == side], mk, room=np.inf, close_at_end=True)
        told(f"{name} alone, lead before costs", x.lead(mk) + x.cost.sum(axis=1) / CAP)
        print("  cost", (x.cost[START:].sum() / CAP / YEARS).round(3))
    over = b.lead(mk)[START:]
    gross = over + cost[START:].sum(axis=1)
    half = CAL.dates[START:]
    key = half.year.astype(str) + np.where(half.month <= 6, " I", " II")
    print(
        "by half-year, before costs, net\n",
        pd.DataFrame({"g": gross, "n": over}).groupby(key).sum().round(3),
    )
    month = pd.Series(over).groupby(half.to_period("M")).sum()
    before = pd.Series(gross).groupby(half.to_period("M")).sum()
    print(
        "months below zero", (month < 0).sum(), "of", len(month), "before costs", (before < 0).sum()
    )
    for n in (1, 3, 5, 10):
        print(
            f" without the worst {n} days {np.sort(over)[n:].sum() / YEARS:+.3f}, the best {np.sort(over)[:-n].sum() / YEARS:+.3f}"
        )
    f = CAL.day("2025-01-06")
    w = b.lead(mk)[f : f + 693].reshape(-1, 7).sum(axis=1)
    print(
        "weeks below zero",
        (w < 0).sum(),
        "of 99; without the worst 1, 3, 5",
        [round(np.sort(w)[n:].sum() / 99 * 365 / 7, 3) for n in (1, 3, 5)],
    )
    for lo in (0, 33, 66):
        print(" third of the weeks", round(w[lo : lo + 33].mean() * 365 / 7, 3))
    hours = (t.exit - t.entry).to_numpy() / 12
    fee = 2 * (t.usd / CAP * (bk.FEE + mk.rate[t.coin])).to_numpy() / YEARS
    cut = pd.cut(hours, [0, 1, 6, 24, 72, 168, 719, 721])
    q = pd.DataFrame(
        {"cut": cut, "side": t.side.to_numpy(), "before costs": pnl + fee, "net": pnl}
    )[live]
    print(
        q.groupby("cut", observed=True)[["before costs", "net"]]
        .agg(["sum"])
        .assign(n=q.groupby("cut", observed=True).size())
        .round(3)
    )
    print("sum by position, whole", pnl.sum().round(3), "wins", (pnl[live] > 0).mean().round(3))
    who = pd.Series(pnl[live]).groupby(t.account.to_numpy()[live]).sum().sort_values()
    print(
        "accounts followed",
        len(who),
        "below zero",
        (who < 0).mean().round(3),
        "worst 1, 5, 10",
        [who.iloc[:n].sum().round(3) for n in (1, 5, 10)],
        "best 1, 5, 10",
        [who.iloc[-n:].sum().round(3) for n in (1, 5, 10)],
    )


def chance(s, mk, b, books):
    rng, out = np.random.default_rng(20261229), []
    months = [m for m in CAL.judged if m >= CAL.month(rules.READ_FROM)]
    dev = [m for m in CAL.judged if m not in months]
    for span, some in (("development", dev), ("the read", months), ("both", [*dev, *months])):
        got, deal = [], np.zeros(20000)
        for m in some:
            e = np.isin(s.eligible[m], s.chosen()[m])
            y, y0 = s.values(m)[1], s.values(m, "gross")[1]
            got.append((y[e].mean(), y[~e].mean(), y0[e].mean(), y0[~e].mean()))
            k = np.argpartition(rng.random((20000, len(y))), 50, axis=1)[:, :50]
            top = y[k].sum(axis=1)
            deal += (top / 50 - (y.sum() - top) / (len(y) - 50)) / len(some)
        g = np.array(got) * 100
        for name, x in (
            ("the fifty, net", g[:, 0]),
            ("the fifty, before costs", g[:, 2]),
            ("the rest, before costs", g[:, 3]),
            ("gap, net", g[:, 0] - g[:, 1]),
            ("gap, before costs", g[:, 2] - g[:, 3]),
        ):
            err = x.std(ddof=1) / len(x) ** 0.5
            q = student.ppf(0.975, len(x) - 1) * err
            print(
                f"{span}, {len(x)} months, {name}: {x.mean():+.2f} points a month,"
                f" 95% {x.mean() - q:+.2f} to {x.mean() + q:+.2f}, t {x.mean() / err:.2f}"
            )
        mine = (g[:, 0] - g[:, 1]).mean() / 100
        print(f"  fifty dealt in the month: gap this low {(deal <= mine).mean():.4f}")
    print("eligible", [len(s.eligible[m]) for m in months])
    f = CAL.day("2025-01-06")
    for _ in range(books):
        r = s.book({m: rng.permutation(s.eligible[m])[:50] for m in CAL.judged}, close_at_end=True)
        x = r.lead(mk)
        cost = r.cost[START:].sum() / CAP / YEARS
        half = [
            x[CAL.day(lo) : CAL.day(hi)].sum()
            for lo, hi in (("2025-01-01", "2026-01-01"), ("2026-01-01", "2026-11-30"))
        ]
        out.append((x[f : f + 693].mean() * 365, cost, r.net()[START:].sum() / YEARS, *half))
    v = np.array(out)
    mine = weeks(b.lead(mk))["year"]
    print(
        f"{books} dealt: lead {v[:, 0].mean():+.3f} scatter {v[:, 0].std(ddof=1):.3f} cost {v[:, 1].mean():.3f}"
        f" money {v[:, 2].mean():+.3f}; 2025 {v[:, 3].mean():+.3f} ({v[:, 3].std():.3f})"
        f" 2026 {v[:, 4].mean():+.3f} ({v[:, 4].std():.3f})"
    )
    print(
        f"dealt books worse than the chosen {(v[:, 0] < mine).mean():.3f}; leads 5, 50, 95%",
        np.quantile(v[:, 0], [0.05, 0.5, 0.95]).round(3),
    )


if __name__ == "__main__":
    s, mk, b = loaded()
    if sys.argv[1] == "chance":
        chance(s, mk, b, int(sys.argv[2]))
    else:
        {"faults": faults, "parts": parts}[sys.argv[1]](s, mk, b)
