"""models-r10: how the twelve looks hang together. No new look: the same programs, the same leads.

Runs each look again without `release` and `record`, takes the monthly lead behind the recorded t
and prints the correlations. The series stay in the store. Also the largest fall in units of the
fixed stake, which the looks gave as a share of the money at the top (the checker's trap).

    python r10_relation.py collect <card> | python r10_relation.py show
"""

import json
import sys

import numpy as np
import pandas as pd
import r10_common as c

OUT = "nl_results/center/ml_door_lot"
WHERE = {
    "ml_us_thin_shares": ("r10_shares", "2012-01"),
    "ca_korea_arrival": ("r10_coins", "2021-01"),
    "ma_formulas_worldquant": ("r10_formulas", "2017-01"),
    "mo_industry_companies": ("r10_shares", "1999-01"),
    "ca_short_ban": ("r10_minutes", "2017-01"),
    "ma_offering_short": ("r10_shares", "2005-01"),
    "mo_gap_dial": ("r10_published", "2013-01"),
    "ma_sold_breakouts": ("r10_shares", "2000-06"),
    "ma_calm_profit_loan": ("r10_published", "1963-07"),
    "ca_home_market_closed": ("r10_minutes", "2017-01"),
}
NOT_MONTHLY = {"ef_deposit_rank": "r10_coins", "ma_cheap_winners_fund": "r10_shares"}


def collect(card: str) -> None:
    """Saves the tested lead by month, for a long book what is left after the yardstick."""
    looks = [json.loads(x) for x in (c.SHEETS.parent / "models-r10_looks.jsonl").open()]
    right = next(x["tested"]["t"] for x in looks if x["card"] == card)
    name, first = WHERE.get(card) or (NOT_MONTHLY[card], None)
    found, falls, judge, drop = [], [], c.judge, c.drop

    def listen(lead, yard=None, *a, **k):
        out = judge(lead, yard, *a, **k)
        if abs(out["t"] - right) < 1e-6 and not found:
            y = np.asarray(lead, float)
            rest = y if yard is None else y - out["slope"] * np.asarray(yard, float)
            found.append(rest)
        return out

    def fall(daily):
        level = daily.cumsum()
        falls.append(float((np.maximum(level.cummax(), 0) - level).max()))
        return drop(daily)

    c.judge, c.drop = listen, fall
    c.release, c.record = lambda *a: "", lambda *a: None
    __import__(name).main([card, "--run"])
    assert found, f"{card}: the recorded t did not come back"
    print(card, "largest fall in points of the fixed stake:", round(100 * falls[0], 1))
    if first is None:
        return
    x = pd.Series(found[0], pd.period_range(first, periods=len(found[0]), freq="M"))
    f = c.store() / OUT / f"{card}.csv"
    x.to_csv(f, header=["lead"])
    print(card, len(x), "months, t as recorded")


def show() -> None:
    s = {k: pd.read_csv(c.store() / OUT / f"{k}.csv", index_col=0).lead for k in WHERE}
    x = pd.DataFrame(s)
    x.index = pd.PeriodIndex(x.index, freq="M")
    r = x.sort_index().corr(min_periods=36)
    r.columns = [k.split("_", 1)[1][:9] for k in r]
    print(r.round(2).to_string(na_rep="."))
    up = r.to_numpy()[np.triu_indices(len(r), 1)]
    up = up[np.isfinite(up)]
    print(f"pairs with 36 common months: {len(up)}, mean {up.mean():.3f}, largest {up.max():.2f}")
    p = x[["mo_industry_companies", "ca_home_market_closed"]].dropna()
    print("the two passes:", len(p), "common months, correlation", round(p.corr().iloc[0, 1], 2))


if __name__ == "__main__":
    collect(sys.argv[2]) if sys.argv[1] == "collect" else show()
