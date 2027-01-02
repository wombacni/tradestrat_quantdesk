# ruff: noqa: E501
"""Round masters-r13: the signs as formulas. What one person did, or did not do, seen on the evening of decision day t.

Fixed on 2 January 2027 from sources and reason, before any return after a sign was looked at; mended the same day after the
skeptic (habits filed late, gifts, early sales), still before any return. All days of knowing are the
minute the form was accepted, never the day of trade. A line counts only if it was filed within ten business days of the trade
(gifts sixty: the law let them wait). m is the month of t, k = m - 1 the month just ended. Officers and directors only.

sign            direction  rule
buy             +1   open purchase (code P) of 10,000 dollars or more in the month, price within 20% of that day's close, no plan
                     named, and no habit: he did not trade here in the same calendar month of each of the three years before
buy_fall        (+1) the same when the share stands 20% or more under its price of half a year ago (part of buy, looked at inside it)
silent          +1   he sold here in calendar month k of each of the two years before, and not this year; he still files here (a form
                     since that sale of last year) and still holds shares
kept            +1   exercises options (code M or X, strike above 0, so no vesting shares) that had more than a year to run, pays 10,000
                     dollars or more, and sells, hands back or gives nothing from that day to ten days after; known 14 days after
free_sale       -1   sells (code S) a fifth or more of all he is known to hold, 100,000 dollars or more, outside any plan, habit, tax
                     sale and exercise
sold_early      -1   exercises options that had more than six years to run (the source's "early" group) and sells 90% or more of them within
                     ten days, no plan named
silent_buyer    -1   bought here in calendar month k of each of the two years before, and not this year; still files here
gift            -1   gives shares away (code G) worth 100,000 dollars or more, not inside the family or to his own trust by the footnote, and
                     tells it later than two business days after (the source: no fall after gifts told at once)
short_plan      -1   sells under a plan that the footnote dates less than 60 days before the sale
other_buy       +1   buys (as in buy) at another company where he is an officer or director, and files for this one too, no trade here
sells_here      -1   sells here, outside plan and habit, in the month in which he buys at another company of his
other_buy and sells_here fell at the counts and are kept only for them; buy_fall is a part of buy.
quiet           -1   nobody of the company has bought or sold for six months though somebody filed in the last twelve (company, not person)
habit_sale       0   the two years of silent, and he sells again. No direction: if this one "works", the machine is wrong

TWO FAULTS FOUND BY THE RECOUNT, left as they ran (looks 1 to 38): `prices` keeps empty cells when stacking, so 1% of purchases are lost
at companies with two symbols (add .dropna()); the exercises that excuse a free sale are not asked whether they were on file by t.
Mend both, build the tables anew and change the stamp before anything else is opened.

    python r13_signs.py check                       invented persons, one for each sign, and the traps
    python r13_signs.py build <scratch>/build       writes signs.parquet (person, company, month) there
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

GOOD = ["buy", "silent", "kept"]
BAD = ["free_sale", "sold_early", "silent_buyer", "gift", "short_plan", "quiet"]
OUT = ["buy_fall", "other_buy", "sells_here"]
LATE, LATE_GIFT, WAIT, KNOWN = 10, 60, 10, 14
P = ["person", "cik"]


def month(x: pd.Series) -> pd.Series:
    return x.dt.year * 12 + x.dt.month - 1


def decision(x: pd.Series, c: pd.DataFrame) -> np.ndarray:
    """First decision month whose evening t is not before x. -1 if none."""
    edge = (c.t + pd.Timedelta(days=1)).to_numpy()
    i = np.searchsorted(edge, x.to_numpy(), side="right")
    return np.where(i < len(c), c.m.to_numpy()[np.minimum(i, len(c) - 1)], -1)


def holdings(f: pd.DataFrame) -> pd.Series:
    """All shares a person is known to hold here after each line: the last count of each of his pots (direct, each trust), summed."""
    w = f[~f.is_derivative & f.shares_owned_after.notna()].sort_values("known", kind="stable")
    pot = w.ownership_type.fillna("") + "|" + w.indirect_ownership_nature.fillna("").str.lower().str[:20]
    step = w.shares_owned_after - w.groupby([w.person, w.cik, pot]).shares_owned_after.shift(1).fillna(0)
    return step.groupby([w.person, w.cik]).cumsum().reindex(f.index)


def habit(f: pd.DataFrame, codes: list[str], years: int) -> pd.DataFrame:
    """(person, company, month) in which he had traded in this calendar month of each of so many years before, and `known`: the
    minute by which all of these older trades were on file."""
    t = f[f.transaction_code.isin(codes) & ~f.is_derivative]
    have = pd.DataFrame({"person": t.person, "cik": t.cik, "k": month(t.when), "known": t.known}).groupby([*P, "k"], as_index=False).known.min()
    due = have.assign(k=have.k + 12)
    for y in range(2, years + 1):
        due = due.merge(have.assign(k=have.k + 12 * y), on=[*P, "k"], suffixes=("", "_o"))
        due["known"] = due[["known", "known_o"]].max(axis=1)
        due = due.drop(columns="known_o")
    return due


def exercises(f: pd.DataFrame, c: pd.DataFrame) -> pd.DataFrame:
    """One row for a person, company and day of exercise of options that had more than a year to run."""
    x = f[f.is_derivative & f.transaction_code.isin(["M", "X"]) & (f.conversion_or_exercise_price.fillna(0) > 0) & (f.lag <= LATE)].copy()
    x["n"] = x.underlying_shares.fillna(x.shares)
    x["left"] = (x.expiry - x.when).dt.days.fillna(0)
    x["paid"] = x.n * x.conversion_or_exercise_price
    e = x.groupby(P + ["when"]).agg(n=("n", "sum"), paid=("paid", "sum"), left=("left", "min"), known=("known", "max"), lines=("n", "size")).reset_index()
    out = f[~f.is_derivative & f.transaction_code.isin(["S", "F", "D", "G"]) & (f.acquired_disposed == "D")][P + ["when", "known", "shares", "transaction_code", "plan"]]
    j = e.reset_index(names="e")[["e", *P, "when"]].merge(out, on=P, suffixes=("", "_o"))
    sure = np.maximum(e.known, e.when + pd.Timedelta(days=KNOWN))
    e["m"] = decision(pd.Series(sure), c)
    eve = e.m.map(c.set_index("m").t) + pd.Timedelta(days=1)
    gap = (j.when_o - j.when).dt.days
    j = j[gap.between(0, WAIT) & (j.known < j.e.map(eve))]
    sale = j[j.transaction_code == "S"]
    e["gone"] = j.groupby("e").shares.sum().reindex(e.index).fillna(0)
    e["sold"] = sale.groupby("e").shares.sum().reindex(e.index).fillna(0)
    e["plan"] = sale.groupby("e").plan.max().reindex(e.index).eq(True)
    return e


def signs(f: pd.DataFrame, c: pd.DataFrame, close: pd.Series | None, ground: pd.DataFrame | None) -> pd.DataFrame:
    """Long table: person, cik, m, sign. `close` is the price as traded, indexed by (cik, day); `ground` gives the half-year move."""
    f = f.reset_index(drop=True)
    f["m"] = decision(f.known, c)
    f["hold"] = holdings(f)
    f["value"] = f.shares * f.price
    f["k"] = month(f.when)
    three = habit(f, ["P", "S"], 3).set_index([*P, "k"]).known
    routine = (three.reindex(pd.MultiIndex.from_frame(f[[*P, "k"]])).to_numpy() <= f.known.to_numpy())
    lines = f[~f.is_derivative & (f.lag <= LATE) & (f.m >= 0)]
    r = routine[lines.index]
    out = {}

    def put(name: str, t: pd.DataFrame) -> None:
        t = t[t.m >= 0]
        out[name] = t[[*P, "m"]].drop_duplicates()

    b = lines[(lines.transaction_code == "P") & (lines.acquired_disposed == "A") & ~lines.plan & ~r & (lines.price.fillna(0) > 0)]
    if close is not None:
        was = close.reindex(pd.MultiIndex.from_arrays([b.cik, b.when])).to_numpy()
        b = b[np.abs(b.price.to_numpy() / was - 1) <= .2]
    b = b.groupby([*P, "m"], as_index=False).value.sum()
    put("buy", b[b.value >= 1e4])
    if ground is not None:
        g = ground.set_index(["cik", "m"]).half
        x = out["buy"]
        out["buy_fall"] = x[g.reindex(pd.MultiIndex.from_frame(x[["cik", "m"]])).to_numpy() <= -.2]

    e = exercises(f, c)
    put("kept", e[(e.left > 365) & (e.gone == 0) & (e.paid >= 1e4)])
    put("sold_early", e[(e.left > 6 * 365) & (e.sold >= .9 * e.n) & ~e.plan])

    s = lines[(lines.transaction_code == "S") & ~lines.plan & ~lines.tax & ~r]
    near = s.reset_index(names="i")[["i", *P, "when"]].merge(f[f.transaction_code.isin(["M", "X"])][[*P, "when"]].drop_duplicates(), on=P, suffixes=("", "_e"))
    near = near[(near.when - near.when_e).dt.days.between(0, WAIT)].i.unique()
    s = s[~s.index.isin(near)]
    q = s.groupby([*P, "m"], as_index=False).agg(shares=("shares", "sum"), value=("value", "sum"), hold=("hold", "last"))
    put("free_sale", q[(q.value >= 1e5) & (q.shares >= .2 * (q.shares + q.hold.fillna(0).clip(lower=0)))])

    z = f[~f.is_derivative & (f.transaction_code == "G") & (f.acquired_disposed == "D") & f.lag.between(3, LATE_GIFT) & (f.m >= 0) & ~(f.family & ~f.charity)]
    z = z.groupby([*P, "m"], as_index=False).shares.sum()
    if ground is not None:
        z["value"] = z.shares * ground.set_index(["cik", "m"]).price.reindex(pd.MultiIndex.from_frame(z[["cik", "m"]])).to_numpy()
        z = z[z.value >= 1e5]
    put("gift", z)

    a = lines[(lines.transaction_code == "S") & lines.plan & lines.adopted.notna()]
    put("short_plan", a[(a.when - a.adopted).dt.days.between(0, 59)])

    # two boards: he filed as officer or director for the other company within the last twelve months
    seats = f[f.m >= 0][[*P, "m"]].drop_duplicates()
    seats = pd.concat([seats.assign(m=seats.m + h) for h in range(12)]).drop_duplicates()
    two = out["buy"].merge(seats, on=["person", "m"], suffixes=("_bought", ""))
    two = two[two.cik != two.cik_bought]
    traded = pd.MultiIndex.from_frame(lines[lines.transaction_code.isin(["P", "S"])][[*P, "m"]])
    put("other_buy", two[~pd.MultiIndex.from_frame(two[[*P, "m"]]).isin(traded)])
    sold = s[[*P, "m"]].drop_duplicates().merge(out["buy"], on=["person", "m"], suffixes=("", "_bought"))
    put("sells_here", sold[sold.cik != sold.cik_bought])

    # habits of two years and what came of them, month k ended just before t
    for code, silent, again in (("S", "silent", "habit_sale"), ("P", "silent_buyer", None)):
        t = f[~f.is_derivative & (f.transaction_code == code)]
        had = t.groupby([*P, "k"]).known.min().reset_index()
        due = habit(f, [code], 2).rename(columns={"known": "habit_known"})
        due["m"] = due.k + 1
        due = due.merge(c[["m", "t"]], on="m")
        due = due[due.habit_known < due.t + pd.Timedelta(days=1)]
        now = had.rename(columns={"known": "now"})
        due = due.merge(now, on=[*P, "k"], how="left")
        due["did"] = due.now < due.t + pd.Timedelta(days=1)
        seen = f[[*P, "known"]].sort_values("known", kind="stable").rename(columns={"known": "seen"})
        due = pd.merge_asof(due.sort_values("t", kind="stable"), seen, left_on="t", right_on="seen", by=P)
        # a form accepted after the month of last year's sale was over and reported (the tenth of the next month)
        since = pd.to_datetime({"year": (due.k - 11) // 12, "month": (due.k - 11) % 12 + 1, "day": 10})
        left = f[f.hold.notna()][[*P, "known", "hold"]].sort_values("known", kind="stable").rename(columns={"known": "at"})
        due = pd.merge_asof(due, left, left_on="t", right_on="at", by=P)
        there = due.seen > since
        put(silent, due[~due.did & there & ((due.hold > 0) | (code == "P"))])
        if again:
            put(again, due[due.did])

    # the company where nobody traded
    any_form = f[f.m >= 0][["cik", "m"]].drop_duplicates()
    trade = f[(f.m >= 0) & f.transaction_code.isin(["P", "S"]) & ~f.is_derivative][["cik", "m"]].drop_duplicates()
    year = pd.concat([any_form.assign(m=any_form.m + h) for h in range(12)]).drop_duplicates()
    half = pd.MultiIndex.from_frame(pd.concat([trade.assign(m=trade.m + h) for h in range(6)]).drop_duplicates())
    still = year[~pd.MultiIndex.from_frame(year[["cik", "m"]]).isin(half) & year.m.isin(c.m)]
    out["quiet"] = still.assign(person=-1)[[*P, "m"]]
    return pd.concat([v.assign(sign=k) for k, v in out.items()], ignore_index=True)


def example() -> None:
    """Invented persons at invented companies, 2014 to 2016. Every one must get just what the docstring promises."""
    d = pd.bdate_range("2012-01-02", "2017-06-30")
    at = pd.Series(np.arange(len(d)), index=d).groupby(d.year * 12 + d.month - 1).nth(2)
    c = pd.DataFrame({"m": at.index.year * 12 + at.index.month - 1, "t": at.index}).reset_index(drop=True)
    rows = []

    def form(person, cik, when, code, shares, price, after=1e5, lag=2, ad=None, **k):
        when = pd.Timestamp(when)
        base = dict(person=person, cik=cik, when=when, known=when + pd.offsets.BDay(lag) + pd.Timedelta(hours=18), lag=lag, transaction_code=code, shares=float(shares),
                    price=float(price), shares_owned_after=float(after), acquired_disposed=ad or ("A" if code in "PMAX" else "D"), ownership_type="D", indirect_ownership_nature="",
                    is_derivative=False, conversion_or_exercise_price=np.nan, underlying_shares=np.nan, expiry=pd.NaT, plan=False, adopted=pd.NaT, tax=False, family=False, charity=False)
        rows.append(base | k)

    def option(person, cik, when, n, strike, expiry, **k):
        form(person, cik, when, "M", n, 0, ad="D", is_derivative=True, conversion_or_exercise_price=strike, underlying_shares=float(n), expiry=pd.Timestamp(expiry), **k)
        form(person, cik, when, "M", n, strike, **k)

    form(1, 10, "2015-06-10", "P", 1000, 20)                                     # buy: 20,000 dollars, no habit
    form(2, 10, "2015-06-10", "P", 100, 20)                                      # too small
    for y in (2012, 2013, 2014, 2015):
        form(3, 10, f"{y}-06-10", "P", 1000, 20)                                 # buys every June: habit, no sign in 2015
    for y in (2013, 2014):
        form(4, 10, f"{y}-03-10", "S", 500, 20)                                  # sold in March twice
        form(5, 10, f"{y}-03-10", "S", 500, 20)
        form(6, 10, f"{y}-03-10", "S", 500, 20)
    form(4, 10, "2014-11-03", "A", 100, 0)                                       # still there: silent in April 2015
    form(5, 10, "2015-03-30", "S", 500, 20)                                      # sells again, on file 1 April: habit_sale
    #                                                                              6 never files again: neither
    option(7, 10, "2015-05-04", 5000, 10, "2019-05-04")                          # pays 50,000, keeps all: kept
    option(8, 10, "2015-05-04", 5000, 10, "2015-08-01")                          # the option was about to end: nothing
    option(21, 10, "2015-05-04", 5000, 10, "2019-05-04")
    form(21, 10, "2015-05-05", "S", 5000, 20)                                    # sells all, but only four years were left: nothing
    option(9, 10, "2015-05-04", 5000, 10, "2022-05-04")
    form(9, 10, "2015-05-05", "S", 5000, 20)                                     # sells all of it: sold_early, and no free sale
    form(11, 10, "2015-07-07", "S", 40000, 20, after=60000)                      # two fifths of what he holds, 800,000: free_sale
    form(12, 10, "2015-07-07", "S", 40000, 20, after=960000)                     # a twenty-fifth: nothing
    form(13, 10, "2015-07-07", "S", 40000, 20, after=60000, tax=True)            # for tax at vesting: nothing
    form(14, 10, "2015-09-09", "G", 20000, 0, charity=True, lag=5)               # gift to a foundation, 400,000
    form(15, 10, "2015-09-09", "G", 20000, 0, family=True, lag=5)                # to his own trust: nothing
    form(20, 10, "2015-09-09", "G", 20000, 0, charity=True)                      # told within two days: nothing
    form(16, 10, "2015-07-07", "S", 1000, 20, plan=True, adopted=pd.Timestamp("2015-06-01"))  # plan 36 days old: short_plan
    form(1, 20, "2015-01-15", "A", 100, 0)                                       # person 1 sits at company 20 too: other_buy there in July
    form(17, 20, "2015-06-08", "S", 100, 20, after=1e6)
    form(17, 10, "2015-06-10", "P", 1000, 20)                                    # sells at 20, buys at 10: sells_here at 20
    for y in (2013, 2014):
        form(18, 30, f"{y}-10-06", "P", 1000, 20)                                # bought each October, not in 2015: silent_buyer in November
    form(18, 30, "2015-08-03", "A", 100, 0)
    form(22, 30, "2013-10-07", "P", 1000, 20)                                    # bought two Octobers, but the second is filed in 2016:
    form(22, 30, "2014-10-06", "P", 1000, 20, lag=330)                           # in November 2015 nobody could know his habit: nothing
    form(22, 30, "2015-08-03", "A", 100, 0)
    form(19, 10, "2015-06-10", "P", 1000, 20, lag=60)                            # reported three months late: nothing
    f = pd.DataFrame(rows).sort_values("known")
    g = pd.DataFrame([(k, m, 20., -.3 if m < 2015 * 12 + 7 else 0.) for k in (10, 20, 30) for m in c.m], columns=["cik", "m", "price", "half"])
    close = pd.Series(20., index=pd.MultiIndex.from_product([[10, 20, 30], d]))
    s = signs(f, c, close, g)
    s = s[s.m.between(2015 * 12 + 2, 2015 * 12 + 11) & (s.sign != "quiet")]
    got = {(r.person, r.cik, r.m - 2015 * 12 + 1, r.sign) for r in s.itertuples()}
    want = {(1, 10, 7, "buy"), (1, 10, 7, "buy_fall"), (17, 10, 7, "buy"), (17, 10, 7, "buy_fall"), (4, 10, 4, "silent"), (5, 10, 4, "habit_sale"), (7, 10, 6, "kept"), (9, 10, 6, "sold_early"),
            (11, 10, 8, "free_sale"), (14, 10, 10, "gift"), (16, 10, 8, "short_plan"), (1, 20, 7, "other_buy"), (17, 20, 7, "sells_here"), (18, 30, 11, "silent_buyer")}
    if got != want:
        raise SystemExit(f"missing {sorted(want - got)}\nnot wanted {sorted(got - want)}")
    # nothing known later may change an earlier month
    cut = pd.Timestamp("2015-06-30")
    early = signs(f[f.known <= cut], c[c.t <= cut], close, g)
    whole = signs(f, c, close, g)
    key = ["person", "cik", "m", "sign"]
    last = c[c.t <= cut].m.max()
    a, b = (set(map(tuple, x[x.m <= last][key].to_numpy())) for x in (early, whole))
    if a != b:
        raise SystemExit(f"a later form changed the past: {a ^ b}")
    print("all invented persons get the sign they should; cutting the later forms away changes no earlier month")


def prices(path: Path, ground: pd.DataFrame) -> pd.Series:
    """Price as traded by company and day, for the check of a reported price only."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("ma_r13_ground", Path(__file__).with_name("r13_ground.py"))
    G = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(G)
    line = ground.drop_duplicates(["cik", "ticker"])[["cik", "ticker"]]
    w = G.wide("closeunadj", line.ticker.unique().tolist(), G.days())
    p = w.stack().rename("p").reset_index()
    p.columns = ["when", "ticker", "p"]
    return p.merge(line, on="ticker").drop_duplicates(["cik", "when"]).set_index(["cik", "when"]).p


def main() -> None:
    if sys.argv[1] == "check":
        return example()
    out = Path(sys.argv[2])
    f = pd.read_parquet(out / "forms.parquet")
    c, g = pd.read_parquet(out / "days.parquet"), pd.read_parquet(out / "ground.parquet")
    # months before 2009 get a calendar too (third weekday), or every form of 2006 to 2008 would fall on the first decision of 2009
    b = pd.bdate_range("2006-01-03", "2008-12-31")
    old = pd.DataFrame({"t": pd.Series(b, index=b).groupby(b.year * 12 + b.month - 1).nth(2).to_numpy()})
    c = pd.concat([old.assign(m=month(old.t)), c[["m", "t"]]], ignore_index=True)
    s = signs(f, c, prices(out, g), g)
    s = s[s.m.isin(g.m)]
    s.to_parquet(out / "signs.parquet")
    print(s.groupby("sign").agg(person_months=("m", "size"), company_months=("cik", lambda x: len(set(zip(x, s.m[x.index], strict=True)))), companies=("cik", "nunique")).to_string())


if __name__ == "__main__":
    main()
