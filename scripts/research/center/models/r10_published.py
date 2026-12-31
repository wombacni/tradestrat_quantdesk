"""models-r10, sheets 8 and 11: looks on the published portfolios of Kenneth French, by month.

    python r10_published.py mo_gap_dial --count | --run
    python r10_published.py ma_calm_profit_loan --count | --run

Signals and gains are pure functions on monthly series; only the loader reads the store.

Readings (the plainest, where a sheet leaves something open)
- The published past return dated month m belongs to the portfolio held in m and covers months -12
  to -2 (`--count` shows that it fits the market's return over just these months best).
- mo_gap_dial: "widest fifth of its own history" = at least 80% of the months from January 1927 to
  m-1 have a smaller gap. The yardstick mix is set back to its share every month and pays for it.
  Winners cost 35% of the money sold and bought again each month in which they are held.
- ma_calm_profit_loan: the bill is the published one (`rf`). The book is set back to half and half
  and to 1.5 dollars every month and pays for that. "Hurts": the market at the slope of the book,
  what lies above one dollar borrowed at the same point over the bill.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import r10_common as c

SIDE_LARGE = 2.6e-4
RENEWED = 0.35
SIZES = ["SMALL", "ME2", "ME3", "ME4", "BIG"]


def result(kind, marked, lead, yard, hurts, own, bill, double, extra) -> dict:
    """`lead`: what is tested; `own`: the account's lead over the bill after costs."""
    daily = own.copy()
    daily.index = own.index.to_timestamp("M")
    tested = c.judge(lead, yard, hurts, len(lead))
    return dict(
        kind=kind,
        marked=marked,
        tested=tested,
        beside={
            "double_cost": c.judge(double, yard, hurts, len(lead)),
            "without_best_year": c.without_best_year(lead, yard),
            "largest_loss": c.drop(daily + bill.to_numpy()),
            "money_a_year": float((own + bill).mean() * 12),
            "lead_by_year": {
                int(y): float(v) for y, v in lead.groupby(lead.index.year).sum().items()
            },
            **extra,
        },
    )


# ---------------------------------------------------------------- card 8: the gap as a dial
def gap(prior: pd.DataFrame) -> pd.Series:
    """Past return of the highest less the lowest strength fifth, mean over the five sizes."""
    high = [f"{s} HiPRIOR" if s in ("SMALL", "BIG") else f"{s} PRIOR5" for s in SIZES]
    low = [f"{s} LoPRIOR" if s in ("SMALL", "BIG") else f"{s} PRIOR1" for s in SIZES]
    return prior[high].mean(axis=1) - prior[low].mean(axis=1)


def wide(g: pd.Series) -> pd.Series:
    """True where the gap lies in the widest fifth of all months before."""
    x = g.to_numpy()
    out = [i > 0 and (x[:i] < x[i]).mean() >= 0.8 for i in range(len(x))]
    return pd.Series(out, g.index)


def dial(win: pd.Series, mkt: pd.Series, off: pd.Series, side: float) -> tuple:
    """(rule, yardstick) by month after cost: winners unless `off`, against the same average share
    of winners held all the time."""
    in_win = ~off.to_numpy(bool)
    w, m = win.to_numpy(float), mkt.to_numpy(float)
    switch = np.r_[False, in_win[1:] != in_win[:-1]]
    rule = np.where(in_win, w, m) - 2 * side * (RENEWED * in_win + switch * (1 - RENEWED * in_win))
    s = in_win.mean()
    drift = 2 * s * (1 - s) * np.abs(w - m)  # sold and bought to set the mix back
    yard = s * w + (1 - s) * m - side * (2 * RENEWED * s + drift)
    return pd.Series(rule, win.index), pd.Series(yard, win.index)


def look_gap(prior, win, mkt, bill, first="2013-01", last="2021-12") -> dict:
    off = wide(gap(prior)).loc[first:last]
    w, m, b = (x.loc[first:last] for x in (win, mkt, bill))
    rule, yard = dial(w, m, off, SIDE_LARGE)
    twice, yard2 = dial(w, m, off, 2 * SIDE_LARGE)
    own, market = rule - b, m - b
    over_market = c.intercept(own.to_numpy(), market.to_numpy(), 0)[0]
    extra = {
        "months_in_index": int(off.sum()),
        "share_of_winners": float(1 - off.mean()),
        "hurts_is": "monthly lead over the index at the same exposure",
        "yardstick_money_a_year": float(yard.mean() * 12),
        "index_money_a_year": float(m.mean() * 12),
    }
    return result("D", False, rule - yard, None, over_market, own, b, twice - yard2, extra)


# ---------------------------------------------------------------- card 11: calm and borrowed
LEVEL, OVER_BILL = 1.5, 0.01 / 12


def calm_lead(profit, calm, rf, side: float) -> pd.Series:
    """Monthly lead over the bill of 1.5 dollars in half and half, the half dollar borrowed."""
    p, q, r = (x.to_numpy(float) for x in (profit, calm, rf))
    book = (p + q) / 2
    renewed = 2 * (0.5 * 0.05 + 0.5 * 0.25)  # sold and bought inside the two halves
    halves = np.abs(p - q) / 2  # sold and bought to be half and half again
    loan = (LEVEL - 1) * np.abs(book)  # shares sold or bought to be at 1.5 again
    cost = side * (LEVEL * (renewed + halves) + loan)
    return pd.Series(LEVEL * (book - r) - (LEVEL - 1) * OVER_BILL - cost, profit.index)


def look_calm(profit, calm, mkt, rf, first="1963-07", last="1975-12") -> dict:
    p, q, m, r = (x.loc[first:last] for x in (profit, calm, mkt, rf))
    lead, twice = calm_lead(p, q, r, SIDE_LARGE), calm_lead(p, q, r, 2 * SIDE_LARGE)
    dear = calm_lead(p, q, r, 10 * SIDE_LARGE)
    yard = m - r
    slope = c.intercept(lead.to_numpy(), yard.to_numpy(), 0)[2]
    same = slope * yard - max(slope - 1, 0) * OVER_BILL
    hurts = float((lead - same).mean())
    extra = {
        "ten_times_the_cost": c.judge(dear, yard, hurts, len(lead)),
        "index_money_a_year": float(m.mean() * 12),
        "same_exposure_borrowed_money_a_year": float((same + r).mean() * 12),
    }
    return result("L", True, lead, yard, hurts, lead, r, twice, extra)


# ---------------------------------------------------------------- loader and command line
def table(name: str, series: list[str] | None = None) -> pd.DataFrame:
    f = c.store() / f"ext/french/clean/{name}.parquet"
    x = pd.read_parquet(f, filters=[("date", "<=", c.US_END)]).reset_index()
    out = x.pivot(index="date", columns="series", values="value")
    assert out.index.max() <= c.US_END
    out.index = out.index.to_period("M")
    return out if series is None else out[series]


def factors() -> tuple[pd.Series, pd.Series]:
    f = table("f-f_research_data_factors__factors_monthly")
    f.columns = [str(k).strip().lower().replace("-", "_") for k in f.columns]
    return f.mkt_rf + f.rf, f.rf


def month_bill(first: str, last: str) -> pd.Series:
    """The desk's bill, summed over the days of each month."""
    days = pd.date_range(pd.Period(first, "M").start_time - pd.Timedelta(days=5),
                         pd.Period(last, "M").end_time.normalize(), freq="D")  # fmt: skip
    b = c.bill_days(days)
    return b.groupby(b.index.to_period("M")).sum().loc[first:last]


def count_gap(prior: pd.DataFrame, mkt: pd.Series, first="2013-01", last="2021-12") -> dict:
    g = gap(prior)
    off = wide(g).loc[first:last]
    level = np.log1p(mkt).cumsum()
    mean = prior.mean(axis=1)
    fit = {
        f"to m-{k}": round(float(mean.corr(level.shift(k) - level.shift(k + 11))), 4)
        for k in (0, 1, 2, 3)
    }
    return {
        "months": len(off),
        "months in the widest fifth by year": off.groupby(off.index.year).sum().to_dict(),
        "switches": int((off.astype(int).diff().abs() > 0).sum()),
        "first month of the gap": str(g.index[0]),
        "months without a gap figure": int(g.isna().sum()),
        "mean published past return against the market's 11 months": fit,
    }


CARDS = ["mo_gap_dial", "ma_calm_profit_loan"]


def main(argv: list[str]) -> None:
    card, run, further = c.mode(argv, CARDS)
    commit = c.release(card, __file__, further) if run else ""
    mkt, rf = factors()
    if card == "mo_gap_dial":
        prior = table("25_portfolios_me_prior_12_2__vwavg_prior_returns_monthly")
        win = table("10_portfolios_prior_12_2__vw_returns_monthly")["Hi PRIOR"]
        if not run:
            print(count_gap(prior, mkt), "winners missing:", int(win["2013":].isna().sum()))
            return
        bill = month_bill("2013-01", "2021-12")
        out, years = look_gap(prior, win, mkt, bill), "2013 to 2021"
    else:
        profit = table("portfolios_formed_on_op__vw_returns_monthly")["Hi 20"]
        calm = table("portfolios_formed_on_var__vw_returns_monthly")["Lo 20"]
        x = pd.concat([profit, calm, mkt, rf], axis=1).loc["1963-07":"1975-12"]
        if not run:
            print({"months": len(x), "missing": int(x.isna().sum().sum()), "first": x.index[0]})
            return
        out, years = look_calm(profit, calm, mkt, rf), "1963-07 to 1975"
    c.record(card, commit, years, "french, published portfolios", out, further)


if __name__ == "__main__":
    main(sys.argv[1:])
