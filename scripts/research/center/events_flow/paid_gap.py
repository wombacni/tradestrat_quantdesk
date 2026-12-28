# ruff: noqa: E501
"""The account of `ef_gap_auction` fully paid (section 6, the head's line of 29 December 2026): every place a twentieth of the account instead of a
tenth, ten places a side as before, so both sides together need no more than the money there is. Arithmetic on the cases of the one frozen run; no
order, case or verdict changes. Called paid_gap.py and not gap_paid.py, because the frozen program stops when a gap_*.py exists that was not frozen.

Reads the market table the run left in the store, checks that it gives the run's figures, writes the case table and the daily series for the strategy
record to the store and account_fully_paid.csv to the result folder."""

import json

import gap_account as acc
import gap_common as g
import gap_controls as gc
import gap_load as gl
import gap_run as gr
import numpy as np
import pandas as pd


def fully_paid(c: pd.DataFrame, days, calendar, size: float) -> pd.DataFrame:
    """The frozen account with the same ten stocks a side and a place of a twentieth; whole shares and the cost by q follow the smaller place."""
    a = g.CFG["account"]
    n = a["places_a_side"]
    a["places_a_side"] = 2 * n                       # in memory only: the size of a place; the cut to ten stays
    try:
        return acc.on_calendar(acc.run(c, days, size, orders_a_side=n), calendar, size)
    finally:
        a["places_a_side"] = n


def main() -> None:
    row = g.require_freeze()
    t = gc.test(pd.read_parquet(g.out() / "market.parquet"))
    j = json.loads((gr.RESULT / "result.json").read_text())
    size, cal = g.CFG["account"]["sizes_usd"][0], t["calendar"]
    plan = acc.on_calendar(acc.run(t["cases"], t["days"], size), cal, size)
    same = {"net lead": (gc.judge(t)["legs"]["both legs"]["net"]["mean"], j["legs"]["both legs"]["net"]["mean"]), "account": (plan.account.iloc[-1] / size - 1, j["account"]["sum"])}
    for k, (now, then) in same.items():
        assert abs(now - then) < 1e-5, (k, now, then)
    paid, rf = fully_paid(t["cases"], t["days"], cal, size), gl.tbills(cal)
    half = plan[["net", "net_2x", "gross", "long", "short"]] / 2
    half["n_pos"] = plan.n_pos
    rows = []
    for name, a in (("fully paid: a place is a twentieth", paid), ("the plan's form: a place is a tenth", plan), ("the plan's daily returns halved, for comparison", half)):
        for col, cost in (("net", "once"), ("net_2x", "twice"), ("gross", "none")):
            f = acc.describe(a, col, rf)
            rows.append({"form": name, "cost": cost, **{k: v for k, v in f.items() if k != "by year"}, **{str(k): v for k, v in f["by year"].items()}, "days without a position": int((a.n_pos == 0).sum()),
                         "largest exposure of a day": float((a.long + a.short).max()), "mean exposure": float((a.long + a.short).mean())})
    pd.DataFrame(rows).round(5).to_csv(gr.RESULT / "account_fully_paid.csv", index=False)
    t["cases"].to_parquet(g.out() / "cases.parquet", compression="zstd", index=False)
    for name, a in (("daily_fully_paid", paid), ("daily_plan", plan)):
        pd.DataFrame({"date": cal, "ret": a.net.to_numpy(), "ret_2x": a.net_2x.to_numpy(), "ret_gross": a.gross.to_numpy(), "exposure": (a.long + a.short).to_numpy(), "net_exposure": (a.long - a.short).to_numpy(),
                      "n_pos": a.n_pos.to_numpy(int), "rf": np.asarray(rf)}).to_csv(g.out() / f"{name}.csv", index=False)
    f = rows[0]
    g.log([("account fully paid, 25000 dollars, cost once and twice", f"return a year {f['return a year']:.4f} and {rows[1]['return a year']:.4f}, volatility {f['volatility']:.4f}, largest loss {f['largest loss']:.4f}",
            "arithmetic on the cases of the frozen run; section 6")], "development, frozen plan")
    print("frozen at", row["commit"][:10], "| the run's figures found again:", same)
    print(pd.DataFrame(rows).T.to_string())
    print("days in the series", len(cal), "sent orders a side at most", int(t["cases"]["rank"][t["cases"].sent].max()))


if __name__ == "__main__":
    main()
