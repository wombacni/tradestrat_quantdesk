"""The skeptic on the result of step A of `ma_gmx_follow` (development to 2024 only).

Step A alone, as frozen: no book, no other rule. Prints statistics over many accounts.
`result <markets.json>`: is there an error, what does the figure say.
`made <worlds> <kind>`: the same mean leads for made-up accounts without skill on real prices.
"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE), str(HERE / "follow")]
import load  # noqa: E402
import rules  # noqa: E402
import slow  # noqa: E402
import study  # noqa: E402
import world  # noqa: E402
from rules import DAY, STEP, ZERO  # noqa: E402
from scipy.stats import rankdata  # noqa: E402
from scipy.stats import t as student  # noqa: E402

RNG = np.random.default_rng(20261229)
BEST = 50


def interval(v, name):
    v = np.asarray(v) * 100
    n = len(v)
    e = v.std(ddof=1) / n**0.5
    c = v - v.mean()
    first = (c[1:] * c[:-1]).sum() / (c**2).sum()
    drawn = np.sort(v[RNG.integers(n, size=(20000, n))].mean(axis=1))
    w = student.ppf(0.975, n - 1) * e
    print(
        f"{name:42s} {v.mean():+.2f} error {e:.2f}, 95% {v.mean() - w:+.2f} to {v.mean() + w:+.2f},"
        f" months drawn {drawn[500]:+.2f} to {drawn[19500]:+.2f}, above zero {(v > 0).sum()},"
        f" month to month {first:+.2f}"
    )
    return v.mean() / 100, e / 100


def below(mean, error, true):
    return student.cdf((mean - true) / error, 14)


def tables(s):
    out = []
    for m in s.cal.judged:
        e = s.eligible[m]
        score, y = s.values(m)
        _, gross = s.values(m, "gross")
        best = np.isin(e, s.chosen()[m])
        out.append(
            pd.DataFrame({"m": m, "a": e, "score": score, "y": y, "gross": gross, "best": best})
        )
    return out


def gap(ts, keep=None):
    v = []
    for t in ts:
        u = t if keep is None else t[keep(t)]
        v.append(u.y[u.best].mean() - u.y[~u.best].mean())
    return np.array(v)


def raw_rows(cal):
    t = pd.concat([pd.read_parquet(p) for p in load.change_files(cal)], ignore_index=True)
    return t


def result(markets_file):
    cal = rules.dev()
    ch = load.load_changes(cal)
    ids = ch.ids.copy()
    full = load.changes_from(  # the same rows again, kept for the slow program
        pd.read_parquet(p, columns=load.COLUMNS) for p in load.change_files(cal)
    )
    first = np.full(len(ids), 2**62)
    np.minimum.at(first, full.account, full.time)
    mk = load.load_market(cal)
    s = study.Study(study.Accounts(ch, cal), mk)
    ts = tables(s)
    g = gap(ts)
    print("== the figure again", g.mean().round(6), "eligible", [len(t) for t in ts])

    print("== prices against a second loader (the count's)")
    import r02_follow_count as count

    close, paid = count.prices(mk.names)
    both = np.isfinite(close) & np.isfinite(mk.close)
    print(" holes only in one", int((np.isfinite(close) != np.isfinite(mk.close)).sum()),
          "largest difference", float(np.abs(close[both] / mk.close[both] - 1).max()))  # fmt: skip
    mine = np.cumsum(paid * np.nan_to_num(close), axis=0)
    size = np.nan_to_num(mk.close).max(axis=0)
    size[size == 0] = 1.0  # a contract without a bar to 2024
    print(
        " funding, largest difference to the coin's price",
        float(np.max(np.abs(mine - mk.paid) / size)),
    )
    r = np.abs(np.diff(np.log(mk.close), axis=0))
    print(
        " 5-minute moves above 15%",
        int((r > 0.15).sum()),
        "largest",
        float(np.nanmax(r)).__round__(3),
    )
    del close, paid, mine, r

    print("== the slow program on real rows")
    share = {}
    for t in ts:
        for a, v in zip(t.a[t.best], (t.y - t.y.mean())[t.best], strict=True):
            share[a] = share.get(a, 0) + abs(v)
    heavy = sorted(share, key=share.get)[-60:]
    ever = np.unique(np.concatenate([t.a for t in ts]))
    some = np.unique(np.r_[heavy, RNG.choice(ever, 120, replace=False)])
    worst, odd = 0.0, 0
    for a in some:
        f = slow.list_of(slow.follower(full, a, s.coin_of, mk), mk)
        _, lead, _ = slow.replay(f, mk, 1.0, 1.0, 0.0, False)  # stake and account of one dollar
        d = np.abs(lead - s.leads.net[s.leads.rows([a])[0]]).max()
        worst, odd = max(worst, d), odd + (d > 1e-9)
    print(f" {len(some)} accounts, day by day: largest difference {worst:.1e}, accounts off {odd}")

    print("== what is special in the real rows (choice unchanged, accounts of a kind left out)")
    raw = raw_rows(cal)
    raw = raw[raw.sizeDeltaUsd > 0].sort_values("block", kind="stable")
    raw["n"] = np.searchsorted(ids, raw.account.to_numpy())
    raw = raw[np.isin(raw.n, ever)]
    group = [raw.n, raw.market, raw.isLong]
    up = raw.type == "increase"
    total = (raw.sizeDeltaUsd * np.where(up, 1, -1)).groupby(group).cumsum()
    before = raw.sizeInUsd - raw.sizeDeltaUsd * np.where(up, 1, -1)
    last = raw.sizeInUsd.groupby(group).shift(1).fillna(0)
    broken = (before - last).abs() > np.maximum(1, 0.01 * last)
    ghost = (raw.sizeInUsd == 0) & (total > np.maximum(1, 0.01 * total.groupby(group).cummax()))
    twice = raw.duplicated(["n", "market", "isLong", "block"], keep=False)
    kinds = {
        "two positions in a group or a break": raw.n[broken].unique(),
        "sum not zero at a full close": raw.n[ghost].unique(),
        "several changes in one block": raw.n[twice].unique(),
    }
    followed = s.list
    leader = raw[up].drop_duplicates(["n", "market", "isLong", "block"])
    table = rules.markets()
    number = {x: i for i, x in enumerate(table.market)}
    leader = leader.assign(
        account=leader.n, market=leader.market.map(number), side=np.where(leader.isLong, 1, -1)
    )
    j = followed.merge(
        leader[["account", "market", "side", "block", "executionPrice"]],
        on=["account", "market", "side", "block"], how="left",
    )  # fmt: skip
    print(
        " followed positions",
        len(j),
        "with the account's own price",
        int(j.executionPrice.notna().sum()),
    )
    ratio = np.log10(j.executionPrice / j.price)
    power = ratio.groupby(j.market).transform("median").round()
    off = 10 ** (ratio - power) - 1
    # kXXX markets and contracts of 1000 coins differ by powers of ten only
    late = np.sign(j.side) * -off  # above zero: the follower paid more than the account
    print(
        f" price against the account's: middle {np.nanmedian(np.abs(off)) * 1e4:.0f} bp,"
        f" 2% off {np.nanmean(np.abs(off) > 0.02):.4f} 10% off {int((np.abs(off) > 0.1).sum())}"
    )
    by = off.abs().groupby(j.market).median()
    print(
        " markets followed",
        len(by),
        "largest middle gap of a market",
        round(float(by.max()) * 1e4),
        "bp",
    )
    print(f" follower worse than the account by, middle {np.nanmedian(late) * 1e4:+.1f} bp")
    kinds["an entry 2% or more off the account's price"] = j.account[off.abs() > 0.02].unique()
    for name, who in kinds.items():
        x = gap(ts, lambda t, who=who: ~t.a.isin(who))
        part = np.mean([t.a.isin(who).mean() for t in ts])
        print(f" {name:46s} {part:5.1%} of accounts, gap without them {x.mean() * 100:+.2f}")
    age = {t.m.iloc[0]: ZERO + cal.first_day(t.m.iloc[0]) * 86400 for t in ts}
    x = gap(ts, lambda t: (age[t.m.iloc[0]] - first[t.a]) / 86400 >= 28)
    print(f" younger than 28 days: gap without them {x.mean() * 100:+.2f}")
    fresh = [(age[t.m.iloc[0]] - first[t.a]) / 86400 < 28 for t in ts]
    parts = list(zip(fresh, ts, strict=True))
    print(
        "  share of the fifty",
        np.mean([f[t.best].mean() for f, t in parts]).round(3),
        "of the rest",
        np.mean([f[~t.best].mean() for f, t in parts]).round(3),
    )
    interval(x, "gap without the young")
    old = [~f for f in fresh]
    interval(
        [t.y[t.best & o].mean() for t, o in zip(ts, old, strict=True)],
        "older of the fifty, net",
    )
    interval(
        [t.y[~t.best & o].mean() for t, o in zip(ts, old, strict=True)],
        "older of the rest, net",
    )
    x = gap(ts, lambda t: np.abs(t.y - t.y.median()) < 0.5)
    print(f" lead beyond half the stake: {sum(int((t.y.abs() > 0.5).sum()) for t in ts)}")
    held = followed[followed.exit - followed.entry >= 30 * DAY]
    print(
        f" 30 days {len(held) / len(followed):.3f}, open at end {followed.open.mean():.4f}"
    )
    wait = ZERO + followed.entry * STEP
    print(" entries before the account's block", int((wait < 0).sum()))

    print("== intervals, points a month, over 15 months")
    mean, error = interval(g, "fifty less the rest, net")
    fifty = [t.y[t.best].mean() for t in ts]
    b, be = interval(fifty, "the fifty, net")
    interval([t.gross[t.best].mean() for t in ts], "the fifty, before costs")
    interval([t.y[~t.best].mean() for t in ts], "the rest, net")
    interval([t.gross[~t.best].mean() for t in ts], "the rest, before costs")
    interval([t.gross.mean() for t in ts], "all, before costs")
    interval([t.gross[t.best].mean() - t.gross[~t.best].mean() for t in ts], "gap before costs")
    for i, name in enumerate(study.FIFTHS):
        for kind in ("y", "gross"):
            v = []
            for t in ts:
                order = np.lexsort((-t.a, t.score))
                v.append(np.array_split(t[kind].to_numpy()[order], 5)[i].mean())
            interval(v, f"{name}, {'net' if kind == 'y' else 'before costs'}")
    for year in (0.0, 0.10, 0.20):
        need = year / 30
        print(
            f" fifty truly at {need * 100:+.2f} a month ({year:.0%} a year): chance of so low"
            f" {below(b, be, need):.3f}"
        )
        need = (year + 0.157) / 30
        print(
            f" gap truly {need * 100:.2f}: chance of so low a figure {below(mean, error, need):.3f}"
        )
    r = np.array([study.rank_correlation(t.score, t.y) for t in ts])
    rm, re = r.mean(), r.std(ddof=1) / 15**0.5
    w = student.ppf(0.975, 14) * re
    print(f"ranks {rm:+.4f} error {re:.4f}, 95% {rm - w:+.3f} to {rm + w:+.3f}")
    for true in (0.03, 0.05):
        print(f" truly {true}: chance of so low a figure {below(rm, re, true):.3f}")

    print("== chance and shape")
    deal = np.zeros(20000)
    for t in ts:
        y = t.y.to_numpy()
        k = np.argpartition(RNG.random((20000, len(y))), BEST, axis=1)[:, :BEST]
        top = y[k].sum(axis=1)
        deal += (top / BEST - (y.sum() - top) / (len(y) - BEST)) / 15
    print(
        f" fifty dealt at random within the month: scatter {deal.std() * 100:.2f},"
        f" pass 0.5 in {(deal >= 0.005).mean():.3f}, reach it in {(deal >= g.mean()).mean():.3f}"
    )
    order = np.sort(g)
    print(
        " without the best month",
        (order[:-1].mean() * 100).round(2),
        "without the worst",
        (order[1:].mean() * 100).round(2),
        "middle month",
        (np.median(g) * 100).round(2),
    )
    print(
        " months whose removal ends the pass",
        int(sum((g.sum() - x) / 14 < 0.005 for x in g)),
        "of 15; halves",
        (g[:7].mean() * 100).round(2),
        (g[7:].mean() * 100).round(2),
    )
    edge = [cal.first_day(m) for m in [*cal.judged, cal.judged[-1] + 1]]
    btc = np.array(
        [mk.move[a:b, mk.bitcoin].sum() for a, b in zip(edge[:-1], edge[1:], strict=True)]
    )
    print(
        " gap against bitcoin's month, rank correlation",
        np.corrcoef(rankdata(g), rankdata(btc))[0, 1].round(2),
    )
    n = [len(s.eligible[m]) for m in cal.judged]
    print(
        " gap against the number eligible, rank correlation",
        np.corrcoef(rankdata(g), rankdata(n))[0, 1].round(2),
    )
    again = [
        len(np.intersect1d(ts[i].a[ts[i].best], ts[i + 1].a[ts[i + 1].best])) for i in range(14)
    ]
    print(" of the fifty chosen again next month, mean", np.mean(again).round(1))
    print(" different accounts chosen", len(np.unique(np.concatenate([t.a[t.best] for t in ts]))))


def made(worlds, kind):
    cal = rules.dev()
    mk = load.load_market(cal)
    out = []
    for i in range(worlds):
        t = world.rows(cal, world.Plan(slow=1800), 700 + i, mk)
        if kind == "own side":
            t["isLong"] = (t.account.to_numpy() // 1_000_003) % 3 > 0
        s = study.Study(
            study.Accounts(load.changes_from(x for _, x in world.by_month(t, cal)), cal), mk
        )
        ts = tables(s)
        out.append(
            [
                np.mean([t.gross.mean() for t in ts]),
                np.mean([t.gross[t.best].mean() for t in ts]),
                np.mean([t.gross[~t.best].mean() for t in ts]),
                np.mean([(t.gross - t.y).mean() for t in ts]),
                gap(ts).mean(),
            ]
        )
    v = np.array(out) * 100
    for name, x in zip(("all gross", "fifty gross", "rest gross", "cost", "gap"), v.T, strict=True):
        print(f"{kind} {name:12s} {x.mean():+.2f} error {x.std(ddof=1) / worlds**0.5:.2f}"
              f" scatter {x.std(ddof=1):.2f}")  # fmt: skip


if __name__ == "__main__":
    if sys.argv[1] == "result":
        result(sys.argv[2])
    else:
        made(int(sys.argv[2]), sys.argv[3])
