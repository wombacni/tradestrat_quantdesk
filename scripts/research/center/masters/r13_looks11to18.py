# ruff: noqa: E501
"""Round masters-r13, looks 11 to 18: what makes a sign say more? Learning half, three months held in thirds, before cost, lag 1.

Signs, directions, fill and book are those fixed before the lot. Each look is ONE number: the lead of a first group less the lead of a
second, each over its own like shares, counted so that plus means "as the chain says".

11 kept        the companies of `kept` against twenty of the same industry where an officer exercised too, but did not keep all
12 sold_early  the same for `sold_early` (how far it falls behind other exercisers)
13 buy         bought after a fall of 20% in half a year, less bought otherwise: a choice against one's comfort says more
14 silent      no plan named in the two sales that made the habit, less a plan named: an ended plan is no choice
15 person, +   a new good sign of somebody whose twelve months add up to two or more, less exactly one (good less bad sign-months)
16 person, -   the same for bad signs
17 board       a new sign where two or more persons chose the same way in three months and nobody the other, less one person alone;
               mean of the good and of the bad side
18 for and     companies where in three months one person shows a good sign and another a bad one, over like shares without any
   against     sign. Adding up signs is right if this is near zero. It has no direction

`quiet` belongs to no person and is in none of 15 to 18.

LINE for 11 to 17: a link STANDS at 1 point a year and two errors, is a HINT at one error, else NOT SHOWN. 18: the sum rule is IN DOUBT
if it lies two errors from zero.

    python r13_looks11to18.py check                          invented persons for the sums of 15 to 18
    python r13_looks11to18.py count <scratch>/build          cases; no return
    python r13_looks11to18.py trial <scratch>/build          invented returns: what difference can be seen
    python r13_looks11to18.py run <scratch>/build <commit>   once, all eight
"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402
import r13_looks3to10 as E  # noqa: E402
import r13_signs as S  # noqa: E402

BAD = [k for k in S.BAD if k != "quiet"]
FORMS = "4dd4afab"                      # stamp of the table of forms at the commit
FILES = [*E.FILES, "r13_looks11to18.py"]
NAME = {11: "kept, over other exercisers", 12: "sold_early, over other exercisers", 13: "buy: after a fall less otherwise", 14: "silent: no plan less a plan",
        15: "person, good: two and more less one", 16: "person, bad: two and more less one", 17: "board: several less one", 18: "for and against at once"}


def stamp(out: Path) -> str:
    x = pd.read_parquet(out / "forms.parquet")
    return hashlib.sha256(pd.util.hash_pandas_object(x, index=False).to_numpy().tobytes()).hexdigest()[:8]


def key(x: pd.DataFrame) -> pd.MultiIndex:
    return pd.MultiIndex.from_frame(x[["cik", "m"]].drop_duplicates())


def spread(x: pd.DataFrame, months: int) -> pd.DataFrame:
    return pd.concat([x.assign(m=x.m + j) for j in range(months)], ignore_index=True)


def person(signs: pd.DataFrame, side: int) -> tuple[pd.MultiIndex, pd.MultiIndex]:
    """Companies with a new sign of this side: the person's twelve months add up to two or more in its direction; to exactly one."""
    p = signs[signs.sign.isin(S.GOOD + BAD)].assign(v=lambda x: np.where(x.sign.isin(S.GOOD), 1, -1))
    net = spread(p, 12).groupby(["person", "cik", "m"]).v.sum()
    new = p[p.v == side][["person", "cik", "m"]].drop_duplicates()
    new["net"] = net.reindex(pd.MultiIndex.from_frame(new)).to_numpy() * side
    top = new.groupby(["cik", "m"]).net.max()
    return top[top >= 2].index, top[top == 1].index


def board(signs: pd.DataFrame, side: int) -> tuple[pd.MultiIndex, pd.MultiIndex, pd.MultiIndex]:
    """Companies with a new sign of this side: two or more persons this way in three months and none the other; one alone; both ways."""
    p = signs[signs.sign.isin(S.GOOD + BAD)].assign(good=lambda x: x.sign.isin(S.GOOD))
    w = spread(p[["person", "cik", "m", "good"]].drop_duplicates(), 3).drop_duplicates()
    n = w.groupby(["cik", "m", "good"]).person.nunique().unstack(fill_value=0).reindex(columns=[True, False], fill_value=0)
    new = key(p[p.good == (side > 0)])
    n = n.reindex(new)
    this, other = n[side > 0], n[side < 0]
    return n.index[(this >= 2) & (other == 0)], n.index[(this == 1) & (other == 0)], n.index[(this > 0) & (other > 0)]


def groups(out: Path, g: pd.DataFrame, s: pd.DataFrame) -> dict[int, list[tuple[int, dict, dict | None]]]:
    """Per look: parts of (sign of the lead, pairs of the first group, pairs of the second)."""
    f, c = pd.read_parquet(out / "forms.parquet"), pd.read_parquet(out / "days.parquet")
    b = pd.bdate_range("2006-01-03", "2008-12-31")
    old = pd.DataFrame({"t": pd.Series(b, index=b).groupby(b.year * 12 + b.month - 1).nth(2).to_numpy()})
    c = pd.concat([old.assign(m=S.month(old.t)), c[["m", "t"]]], ignore_index=True)
    i = pd.MultiIndex.from_frame(g[g.full][["cik", "m"]])
    e = S.exercises(f, c)
    did = key(spread(e[(e.left > 365) & e.m.isin(g.m)], L.HOLD))

    def over(cases: pd.MultiIndex, carry: pd.MultiIndex) -> dict:
        return L.like(g, cases, carry)

    res = {}
    for n, k, way in ((11, "kept", 1), (12, "sold_early", -1)):
        res[n] = [(way, over(L.state(s, k, 1), i.difference(did).union(L.state(s, k))), None)]
    fall, buy = L.state(s, "buy_fall", 1), L.state(s, "buy", 1)
    res[13] = [(1, over(fall, L.state(s, "buy")), over(buy.difference(fall), L.state(s, "buy")))]
    t = f[~f.is_derivative & (f.transaction_code == "S")].assign(k=S.month(f.when))
    plan = t.groupby(["person", "cik", "k"]).plan.max()
    x = s[s.sign == "silent"]
    named = np.any([plan.reindex(pd.MultiIndex.from_arrays([x.person, x.cik, x.m - 1 - back])).eq(True).to_numpy() for back in (12, 24)], axis=0)
    with_, without = key(x[named]), key(x[~named])
    res[14] = [(1, over(without.difference(with_), L.state(s, "silent")), over(with_.difference(without), L.state(s, "silent")))]
    both = []
    for n, side, kinds in ((15, 1, S.GOOD), (16, -1, BAD)):
        two, one = person(s, side)
        res[n] = [(side, over(two, L.state(s, kinds)), over(one, L.state(s, kinds)))]
        many, alone, mixed = board(s, side)
        both.append((side, over(many, L.state(s, kinds)), over(alone, L.state(s, kinds))))
        res.setdefault(18, []).append(mixed)
    res[17] = both
    res[18] = [(1, over(res[18][0].union(res[18][1]), L.state(s, S.GOOD + S.BAD)), None)]
    return {n: res[n] for n in sorted(res)}


def number(parts: list, ret: pd.DataFrame) -> pd.Series:
    x = []
    for way, a, b in parts:
        d = L.book(a, ret).lead
        x.append(way * (d if b is None else d - L.book(b, ret).lead))
    return pd.concat(x, axis=1).dropna().mean(axis=1)


def word(n: int, x: pd.Series) -> str:
    lead, e = 1200 * x.mean(), 1200 * L.error(x)
    if n == 18:
        return "SUM RULE IN DOUBT" if abs(lead) >= 2 * e else "SUM RULE NOT CONTRADICTED"
    return "STANDS" if lead >= 1 and lead >= 2 * e else "HINT" if lead >= e else "NOT SHOWN"


def check() -> None:
    """Person 1: bought in months 100 and 105. 2: bought in 105 only. 3: bought in 105, sold freely in 99 and 100. Companies 1, 2, 3.
    Company 4: persons 4 and 5 bought in 103 and 105. Company 5: person 6 bought, person 7 sold in 105."""
    rows = [(1, 1, 100, "buy"), (1, 1, 105, "buy"), (2, 2, 105, "buy"), (3, 3, 105, "buy"), (3, 3, 99, "free_sale"), (3, 3, 100, "free_sale"),
            (4, 4, 103, "buy"), (5, 4, 105, "buy"), (6, 5, 105, "buy"), (7, 5, 105, "free_sale"), (-1, 1, 105, "quiet")]
    s = pd.DataFrame(rows, columns=["person", "cik", "m", "sign"])
    two, one = person(s, 1)
    at = lambda i: {c for c, m in i if m == 105}  # noqa: E731
    many, alone, mixed = board(s, 1)
    got = (at(two), at(one), at(many), at(alone), at(mixed))
    want = ({1}, {2, 4, 5}, {4}, {1, 2, 3}, {5})
    if got != want:
        raise SystemExit(f"got {got}, want {want}")
    print("sums over the person and the board come out as they should")


def main() -> None:
    what = sys.argv[1]
    if what == "check":
        return check()
    out = Path(sys.argv[2])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    if K.stamp(out) != K.TABLES or stamp(out) != FORMS:
        raise SystemExit(f"the tables are not those of the plan: forms {stamp(out)}")
    months = H.months("learning")
    here = Path(__file__).resolve().parent
    done = out / "looks11to18.parquet"
    if what == "run":
        if len(sys.argv) < 4 or not all(H.committed(sys.argv[3], here / f) for f in FILES):
            raise SystemExit("run <build> <commit that holds all programs and the lot>")
        if done.exists():
            raise SystemExit("looks 11 to 18 have been taken")
    elif what not in ("count", "trial"):
        raise SystemExit("check, count, trial or run")
    w = groups(out, g, s)
    if what == "count":
        for n, parts in w.items():
            for way, a, b in parts:
                t = []
                for q in (a, b):
                    if q is not None:
                        k = pd.Series({m: len(x) for m, (x, _) in q.items()})
                        tr = pd.DataFrame({j: k.reindex([m - j for m in months]).fillna(0).to_numpy() for j in range(L.HOLD)})
                        t.append(f"{tr.sum(axis=1).median():.0f} ({'under 5' if tr.sum(axis=1).min() < 5 else int(tr.sum(axis=1).min())})")
                print(f"{n} {NAME[n]}{'' if len(parts) == 1 else ', good side' if way > 0 else ', bad side'}: positions, middle month (fewest): {' against '.join(t)}")
        return
    if what == "trial":
        tick = np.array(sorted(g.ticker.unique()))
        ind = g.drop_duplicates("ticker").set_index("ticker").industry.reindex(tick).astype("category").cat.codes.to_numpy()
        rng, rows = np.random.default_rng(11), []
        for v in range(150):
            r = rng.normal(0, .09, (len(months), len(tick))) + rng.normal(0, .03, (len(months), 12))[:, ind] + rng.normal(.01, .05, (len(months), 1))
            ret = pd.DataFrame(r, index=months, columns=tick)
            for n, parts in w.items():
                x = number(parts, ret)
                rows += [(v, n, t, word(n, x + t / 1200), 1200 * x.mean(), 1200 * L.error(x)) for t in (0, 2, 4, 6)]
        d = pd.DataFrame(rows, columns=["world", "look", "true", "word", "lead", "error"])
        z = d[d.true == 0].groupby("look")
        t = pd.DataFrame({"scatter": z.lead.std(), "error named": z.error.mean()}).round(1)
        for a in (0, 2, 4, 6):
            t[f"true {a}: stands"] = (100 * d[d.true == a].word.isin(["STANDS", "SUM RULE IN DOUBT"]).groupby(d.look).mean()).round(0).astype(int)
        t["true 0: hint"] = (100 * (d[d.true == 0].word == "HINT").groupby(d.look).mean()).round(0).astype(int)
        print("150 invented worlds, in 100 (18: how often the sum rule would be doubted)\n" + t.to_string())
        o = d[(d.true == 0) & (d.look < 18)].groupby("world").word.agg(list)
        print("looks 11 to 17 all worthless: at least one link 'stands' in", round(100 * o.map(lambda x: "STANDS" in x).mean()), "of 100 worlds, at least one hint or better in", round(100 * o.map(lambda x: any(i != "NOT SHOWN" for i in x)).mean()))
        return
    ret = H.returns(out, "learning")
    res = {n: number(parts, ret) for n, parts in w.items()}
    pd.concat(res).to_frame("lead").to_parquet(done)
    print("LOOKS 11 TO 18. Learning half, three months held, before cost; programs of commit", sys.argv[3])
    for n, x in res.items():
        side = ", ".join(f"{1200 * way * L.book(a, ret).lead.mean():+.1f}" + ("" if b is None else f" and {1200 * way * L.book(b, ret).lead.mean():+.1f}") for way, a, b in w[n])
        half = x.groupby(x.index // 6).mean()
        print(f"{n} {NAME[n]:38s} {1200 * x.mean():+5.1f} points a year, error {1200 * L.error(x):.1f}; half years above zero {(half > 0).sum()} of {len(half)}; the groups {side}; months {len(x)}   {word(n, x)}")


if __name__ == "__main__":
    main()
