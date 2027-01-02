# ruff: noqa: E501
"""Round masters-r13, the joint book: all nine signs, equal weight, no choice by results. Learning half, before cost, lag 1.

Score, sides, weights and like shares as written in r13_like.py before the lot: good signs less bad signs of three months; every score
above zero bought, every one below zero sold, money in proportion to the score, renewed each month; like shares have a score of zero.

Looks
19 to 21  lead of the bought; how far the sold fall behind; both together
37        both together, FREED: the monthly lead less its own share of (a) the mean of all companies above the line and (b) the wildest
          fifth less the calmest fifth of them by daily swing on t. Fitted on the same months, error widened for the fit. Why this way
          and not closer matching: what is feared is that the cases MOVE more, and that is taken out here whatever their place; the book
          and its like shares stay the same, so raw and freed can be set side by side
26, 38    the same machine on price alone: as many bought and sold with the same weights, chosen by place in the past year less place
          in last month (winners of the year that fell last month; the sold the other way round). Since like shares are matched on
          these very things, both books are set here over like shares matched on industry, dollars traded and swing only: 26 is the
          price book, 38 the joint book over the same yardstick
29        the same scores dealt by lot among like companies: each year the twelve months of scores of one company go to another of the
          same industry, size half and swing half that was above the line as long, so that a score lasts as a true one does; 200 deals

HEADLINE: look 37, both sides together, freed. Settled before any figure:
  ACCOUNT POSSIBLE   headline at 6.4 points a year or the bought side, freed, at 4.7
  REAL BLOCK         headline two errors above zero, above 95 of 100 deals of the lot, and 38 above 26
  ENDS THE ROUND     else
Beside it: half years, turnover, both cost lines taken off.

    python r13_joint.py count <scratch>/build          cases, turnover and cost, how much can be sold short; no return
    python r13_joint.py trial <scratch>/build          invented returns with a premium for calm shares: is it taken off?
    python r13_joint.py run <scratch>/build <commit>   once
"""
from __future__ import annotations

import sys
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402
import r13_signs as S  # noqa: E402

FILES = [*K.FILES, "r13_joint.py"]
LONG, BOTH, DEALS = 4.7, 6.4, 200


@contextmanager
def loose():
    """Like shares by industry, dollars traded and swing only."""
    old = L.WEIGHT
    L.WEIGHT = np.array([2., 0., 0., 0., 1.])
    try:
        yield
    finally:
        L.WEIGHT = old


def sides(g: pd.DataFrame, score: pd.Series) -> dict[int, dict]:
    return {d: L.joint(g, score, d) for d in (1, -1)}


def leads(p: dict[int, dict], ret: pd.DataFrame) -> pd.DataFrame:
    """Lead of the bought, lag of the sold, both, by month."""
    a, b = (L.book(p[d], ret, hold=1).lead for d in (1, -1))
    return pd.DataFrame({"bought": a, "sold": -b, "both": a - b}).dropna()


def price_score(g: pd.DataFrame, score: pd.Series) -> pd.Series:
    """Price alone, with the same number of companies and the same weights on each side, month by month."""
    u = g[g.full].set_index(["cik", "m"])
    q = (u.p_year - u.p_month).reindex(score.index)
    out = pd.Series(0, index=score.index)
    for m, x in score.groupby(level="m"):
        o = q.loc[x.index].sort_values(ascending=False, kind="stable").index
        v = x.sort_values(ascending=False).to_numpy()
        out.loc[o] = v                                    # highest place gets the highest score, and so on down
        assert len(o) == len(v), m
    return out


def moves(g: pd.DataFrame, ret: pd.DataFrame) -> pd.DataFrame:
    """All companies above the line; the wildest fifth less the calmest fifth."""
    rows = {}
    for m in ret.index:
        x = g[g.full & (g.m == m)]
        r = ret.loc[m].reindex(x.ticker).to_numpy(dtype=float)
        rows[m] = (np.nanmean(r), np.nanmean(r[x.p_swing > .8]) - np.nanmean(r[x.p_swing <= .2]))
    return pd.DataFrame(rows, index=["all", "wild less calm"]).T


def freed(x: pd.Series, f: pd.DataFrame) -> tuple[pd.Series, float, np.ndarray]:
    """Lead without its share in the two moves, by month; its error, widened because the shares were fitted; the shares."""
    f = f.loc[x.index]
    A = np.column_stack([np.ones(len(f)), f])
    b = np.linalg.lstsq(A, x.to_numpy(), rcond=None)[0][1:]
    y = x - f.to_numpy() @ b
    z = f.mean().to_numpy()
    return y, L.error(y) * np.sqrt((1 + z @ np.linalg.solve(np.cov(f.to_numpy().T), z)) * len(f) / (len(f) - 3)), b


def dealer(g: pd.DataFrame, score: pd.Series):
    """Each calendar year whole rows of twelve months of scores change hands among companies of the same industry, size half and swing
    half that stood above the line in the same number of months (all twelve, or fewer). So a score lasts as long as a true one does,
    but for the turn of the year, and the dealt book is as large as the true one."""
    t = score.unstack("m")
    full, v = t.notna().to_numpy(), t.fillna(0).to_numpy()
    u = g[g.full].assign(y=lambda x: x.m // 12)
    year = t.columns.to_numpy() // 12
    cells = []
    for y, x in u.groupby("y"):
        a = x.groupby("cik").agg(ind=("industry", "first"), d=("p_dollars", "mean"), w=("p_swing", "mean"), n=("m", "size"))
        cell = a.ind + (a.d > .5).astype(str) + (a.w > .5).astype(str) + (a.n == a.n.max()).astype(str)
        row = t.index.get_indexer(a.index)
        cells += [(np.flatnonzero(year == y), row[(cell == c).to_numpy()]) for c in cell.unique()]

    def deal(rng: np.random.Generator) -> pd.Series:
        z = v.copy()
        for cols, rows in cells:
            z[np.ix_(rows, cols)] = v[np.ix_(rng.permutation(rows), cols)]
        x = pd.DataFrame(np.where(full, z, np.nan), index=t.index, columns=t.columns).stack()
        return x.reindex(score.index).astype(int)          # only months in which the company itself stands above the line
    return deal


def turnover(g: pd.DataFrame, p: dict) -> dict:
    """What is traded in a month as a share of one side, and cost a year on both lines; weights drift is left out."""
    u = g[g.full].set_index(["ticker", "m"])[["place", "dollars"]]
    half = {"usual": lambda x: np.select([x.place <= a for a, _ in L.HALF_SPREAD], [b for _, b in L.HALF_SPREAD], .002),
            "hard": lambda x: np.select([x.dollars <= a for a, _ in L.HARD], [b for _, b in L.HARD], .0003)}
    w = pd.DataFrame({m: pd.Series(x[2] / x[2].sum(), index=x[0]) for m, x in p.items()}).fillna(0)
    d = w.diff(axis=1).iloc[:, 1:].abs()
    out = {"traded a month, one way": float(d.sum().mean() / 2)}
    for k, f in half.items():
        c = []
        for m in d:
            t = d[m][d[m] > 0]
            x = u.reindex(pd.MultiIndex.from_product([t.index, [m]]))
            y = u.reindex(pd.MultiIndex.from_product([t.index, [m - 1]]))
            x = x.where(x.place.notna(), y.to_numpy())           # who left the list is sold at what he cost the month before
            c.append((t.to_numpy() * np.nan_to_num(f(x), nan=.002)).sum())
        out[k] = 12 * float(np.mean(c))
    return out


def verdict(head: float, err: float, bought: float, lots: float, sign: float, price: float) -> str:
    if head >= BOTH or bought >= LONG:
        return "ACCOUNT POSSIBLE"
    return "REAL BLOCK" if head >= 2 * err and lots >= .95 and sign > price else "ENDS THE ROUND"


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    if K.stamp(out) != K.TABLES:
        raise SystemExit("the tables are not those of the plan")
    months = H.months("learning")
    score = L.scores(g, s, S.GOOD, S.BAD)
    here, done = Path(__file__).resolve().parent, out / "joint.parquet"
    if what == "run":
        if len(sys.argv) < 4 or not all(H.committed(sys.argv[3], here / f) for f in FILES):
            raise SystemExit("run <build> <commit that holds all programs and the lot>")
        if done.exists():
            raise SystemExit("the joint book has been opened")
    elif what not in ("count", "trial"):
        raise SystemExit("count, trial or run")
    p = sides(g, score)
    t = {d: turnover(g, p[d]) for d in (1, -1)}
    cost = {k: 100 * (t[1][k] + t[-1][k]) for k in ("usual", "hard")}
    if what == "count":
        for d, lab in ((1, "bought"), (-1, "sold")):
            n = pd.Series({m: len(x[0]) for m, x in p[d].items()}).reindex(months)
            print(f"{lab}: companies in the middle month {n.median():.0f}, fewest {n.min():.0f}; traded a month {100 * t[d]['traded a month, one way']:.0f}% of the side; cost a year {100 * t[d]['usual']:.2f} usual, {100 * t[d]['hard']:.2f} hard")
        print(f"both sides: cost a year {cost['usual']:.2f} usual, {cost['hard']:.2f} hard")
        u = g[g.full].set_index(["ticker", "m"])
        q = price_score(g, score)
        j = pd.crosstab(np.sign(score), np.sign(q), normalize="index").round(2)
        print("how the price book cuts across the joint book (rows: joint sold, zero, bought; columns: price sold, zero, bought)\n" + j.to_string())
        print("\nTHE SOLD SIDE, who can be sold short")
        x = pd.concat([pd.DataFrame({"ticker": a, "m": m, "w": w / w.sum()}) for m, (a, _, w) in p[-1].items()])
        x["dollars"] = u.dollars.reindex(pd.MultiIndex.from_frame(x[["ticker", "m"]])).to_numpy()
        n = x.m.nunique()
        for a in (1e6, 1e7, 5e7):
            v = x[x.dollars > a]
            print(f"   above {a / 1e6:.0f}m dollars a day: {len(v) / n:.0f} companies a month, {100 * v.w.sum() / n:.0f}% of the money of the sold side")
        cik = u.reset_index().set_index(["ticker", "m"]).cik
        x["cik"] = cik.reindex(pd.MultiIndex.from_frame(x[["ticker", "m"]])).to_numpy()
        for k in S.BAD:
            v = x[pd.MultiIndex.from_frame(x[["cik", "m"]]).isin(L.state(s, k))]
            print(f"   {k:13s} {len(v) / n:4.0f} sold companies a month, above 10m dollars a day {100 * (v.dollars > 1e7).mean():.0f}%")
        big = {m: (a[i], b[i], w[i]) for m, (a, b, w) in p[-1].items() if (i := u.dollars.reindex(pd.MultiIndex.from_product([a, [m]])).to_numpy() > 1e7).any()}
        c = turnover(g, big)
        print(f"   only those above 10m: cost a year {100 * c['usual']:.2f} usual, {100 * c['hard']:.2f} hard")
        return
    rng = np.random.default_rng(1919)
    with loose():
        pl, pp = sides(g, score), sides(g, price_score(g, score))
    if what == "trial":
        tick = np.array(sorted(g.ticker.unique()))
        ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
        sw = g[g.full].pivot_table(index="m", columns="ticker", values="p_swing").reindex(index=months, columns=tick).fillna(.5).to_numpy() - .5
        rows = []
        for _ in range(150):
            f = rng.normal(-.20 / 12, .09, (len(months), 1))                  # the wildest share 20 points a year behind the calmest
            r = rng.normal(0, .09, sw.shape) + rng.normal(0, .03, (len(months), 12))[:, ind] + rng.normal(.01, .05, (len(months), 1)) * (1 + sw) + sw * f
            ret = pd.DataFrame(r, index=months, columns=tick)
            x = leads(p, ret)
            y, e, _ = freed(x.both, moves(g, ret))
            b, eb, _ = freed(x.bought, moves(g, ret))
            rows.append([1200 * v for v in (x.bought.mean(), x.sold.mean(), x.both.mean(), L.error(x.both), y.mean(), e, b.mean(), eb)])
        d = pd.DataFrame(rows, columns=["bought", "sold", "both", "error both", "freed", "error freed", "bought freed", "error bought freed"])
        print("150 invented worlds without any lead, wild shares 20 points a year behind calm ones\nmean  ", d.mean().round(2).to_dict(), "\nscatter", d.std().round(2).to_dict())
        for a in (0, 1, 2, 3, 4, 6.4):
            z = d.freed + a
            print(f"   true {a}: two errors above zero in {100 * (z >= 2 * d['error freed']).mean():.0f} of 100, headline at 6.4 or more in {100 * (z >= BOTH).mean():.0f}")
        return
    ret = H.returns(out, "learning")
    f = moves(g, ret)
    x = leads(p, ret)
    y, e, share = freed(x.both, f)
    yb, eb, _ = freed(x.bought, f)
    ys, es, _ = freed(x.sold, f)
    x.assign(freed=y).to_parquet(done)
    lj, lp = leads(pl, ret), leads(pp, ret)
    print("THE JOINT BOOK. Learning half, before cost; programs of commit", sys.argv[3])
    for n, k, v, err in ((19, "bought over like shares", x.bought, L.error(x.bought)), (20, "sold behind like shares", x.sold, L.error(x.sold)), (21, "both sides", x.both, L.error(x.both)), (37, "HEADLINE, both, freed", y, e)):
        print(f"{n}  {k:26s} {1200 * v.mean():+5.1f} points a year, error {1200 * err:.1f}, {len(v)} months, {(v > 0).mean():.0%} above zero; swing {100 * v.std() * np.sqrt(12):.1f}% a year, lead for each point of swing {12 * v.mean() / (v.std() * np.sqrt(12)):.2f}")
    print(f"    shares in the two moves: all {share[0]:+.3f}, wild less calm {share[1]:+.3f}; freed by side: bought {1200 * yb.mean():+.1f} (error {1200 * eb:.1f}), sold {1200 * ys.mean():+.1f} ({1200 * es:.1f})")
    for n, k, v in ((26, "price alone, loose yardstick", lp.both), (38, "joint, loose yardstick", lj.both)):
        print(f"{n}  {k:30s} {1200 * v.mean():+5.1f} points a year, error {1200 * L.error(v):.1f}")
    d = (lj.both - lp.both).dropna()
    print(f"    joint less price {1200 * d.mean():+.1f}, error {1200 * L.error(d):.1f}")
    deal, lots = dealer(g, score), []
    for _ in range(DEALS):
        lots.append(1200 * freed(leads(sides(g, deal(rng)), ret).both, f)[0].mean())
    lots = np.array(lots)
    above = float((lots < 1200 * y.mean()).mean())
    print(f"29  dealt by lot {DEALS} times, both, freed: mean {lots.mean():+.1f}, scatter {lots.std():.1f}, highest {lots.max():+.1f}; the headline stands above {100 * above:.0f} of 100")
    half = y.groupby(y.index // 6).mean() * 1200
    print("beside it: headline by half year", {f"{k // 2}-{'01' if k % 2 == 0 else '07'}": round(v, 1) for k, v in half.items()}, f"; above zero {(half > 0).sum()} of {len(half)}, without the best {1200 * y[y.index // 6 != half.idxmax()].mean():+.1f}")
    print(f"    traded a month {100 * t[1]['traded a month, one way']:.0f}% and {100 * t[-1]['traded a month, one way']:.0f}%; after trading, before any fee and interest: {1200 * y.mean() - cost['usual']:+.1f} on the usual line, {1200 * y.mean() - cost['hard']:+.1f} on the hard one")
    print("SETTLED WORD:", verdict(1200 * y.mean(), 1200 * e, 1200 * yb.mean(), above, lj.both.mean(), lp.both.mean()))


if __name__ == "__main__":
    main()
