"""events_flow-r11: the one look at payment days and the Tokyo fixing, June 2000 to 2014.

Written and tried on invented prices before the head's approval. Without ``--approved`` it runs
nothing on real prices. Years after 2014 are refused here.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import bars
from r11_calendar import calendar
from r11_cases import reading

YEN_SALE_A = pd.Timestamp("2011-03-18")
YEN_SALE_C = pd.Timestamp("2010-09-15")


def extra(move: pd.Series, pay: pd.Series) -> dict[str, float]:
    """Payment less other days inside year and weekday, weighted by the number of payment days."""
    table = pd.DataFrame({"move": move, "pay": pay.reindex(move.index)}).dropna(subset=["move"])
    key = [table.index.year, table.index.day_of_week]
    stats = (
        table.groupby([*key, table.pay.astype(bool)]).move.agg(["count", "mean", "var"]).unstack()
    )
    usable = (stats["count"].reindex(columns=[True, False]).fillna(0) >= 2).all(axis=1)
    stats = stats[usable]
    n_pay, n_other = stats["count"][True], stats["count"][False]
    weight = n_pay / n_pay.sum()
    value = float((weight * (stats["mean"][True] - stats["mean"][False])).sum())
    error = float(
        np.sqrt((weight**2 * (stats["var"][True] / n_pay + stats["var"][False] / n_other)).sum())
    )
    paid = table.move[table.pay.astype(bool)]
    return {
        "payment days": len(paid),
        "left out": int(len(table) - stats["count"].to_numpy().sum()),
        "extra": value,
        "error": error,
        "t": value / error,
        "payment mean": float(paid.mean()),
        "payment error": float(paid.std() / len(paid) ** 0.5),
    }


def lines(move: pd.Series, pay: pd.Series) -> dict[str, bool]:
    whole = extra(move, pay)
    early, late = (
        extra(move[pick], pay) for pick in (move.index.year <= 2007, move.index.year > 2007)
    )
    return {
        "1": whole["t"] >= 2.0,
        "2": whole["extra"] >= 3.0,
        "3": whole["payment mean"] > 2.0,
        "4": early["extra"] > 0 and late["extra"] > 0,
    }


def moves(prices: dict[str, pd.Series], cal: pd.DataFrame, window: str) -> pd.DataFrame:
    days = cal.index[cal.index.day_of_week > 0] if window == "A" else cal.index
    return pd.DataFrame(
        {pair: pd.Series(reading(s, days, window), index=days) for pair, s in prices.items()}
    )


def judge(prices: dict[str, pd.Series], cal: pd.DataFrame) -> dict:
    """The six lines of the plan on window A."""
    table = moves(prices, cal, "A")
    yen = table["USDJPY"].dropna()
    first = lines(yen, cal.pay)
    without = lines(yen.drop(YEN_SALE_A, errors="ignore"), cal.pay)
    same = table.dropna()
    yen_extra = extra(same["USDJPY"], cal.pay)["extra"]
    others = [extra(-same[p], cal.pay)["extra"] for p in ("EURUSD", "GBPUSD")]
    verdict = first | {"5": all(without.values()), "6": yen_extra > float(np.mean(others))}
    return {
        "A": extra(yen, cal.pay),
        "A without 18 March 2011": extra(yen.drop(YEN_SALE_A, errors="ignore"), cal.pay),
        "yen, euro, pound on common days": [yen_extra, *others],
        "lines": verdict,
        "holds": all(verdict.values()),
    }


def beside(prices: dict[str, pd.Series], cal: pd.DataFrame) -> dict:
    """What the plan shows without a line."""
    out = {}
    for w in "ABC":
        out[w] = extra(moves({"USDJPY": prices["USDJPY"]}, cal, w)["USDJPY"].dropna(), cal.pay)
    back = moves({"USDJPY": prices["USDJPY"]}, cal, "C")["USDJPY"].dropna()
    out["C without 15 September 2010"] = extra(back.drop(YEN_SALE_C, errors="ignore"), cal.pay)
    yen = moves({"USDJPY": prices["USDJPY"]}, cal, "A")["USDJPY"].dropna()
    near = cal.pay | cal.next_to_pay
    out["A, neighbour days only"] = extra(yen[near.reindex(yen.index)], cal.pay)
    out["A, month ends (not payment days) against other days"] = extra(
        yen[~cal.pay.reindex(yen.index)], cal.month_end
    )
    friday = yen.index.day_of_week == 4
    out["A, Fridays"], out["A, Tuesday to Thursday"] = (
        extra(yen[friday], cal.pay),
        extra(yen[~friday], cal.pay),
    )
    moved = cal.moved.reindex(yen.index)
    out["A, without moved dates"] = extra(yen[~moved], cal.pay)
    out["A, June 2000 to July 2010"] = extra(yen[:"2010-07-31"], cal.pay)
    out["A, without 2008"] = extra(yen[yen.index.year != 2008], cal.pay)
    rank = yen.rank()
    out["A, without the five largest of either sign"] = extra(
        yen[(rank > 5) & (rank <= len(yen) - 5)], cal.pay
    )
    paid = yen[cal.pay.reindex(yen.index)]
    net = paid - 1.0
    path = net.cumsum()
    years = net.groupby(net.index.year).sum() / 100
    out["money, one round trip at 1.0"] = {
        "per cent a year": float(years[years.index > 2000].mean()),
        "largest loss per cent": float((path.cummax().clip(lower=0) - path).max() / 100),
        "by year": years.round(2).to_dict(),
    }
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved", action="store_true")
    if not parser.parse_args().approved:
        sys.exit("no look before the head's approval")
    prices = {pair: bars(pair, 2000, 2014) for pair in ("USDJPY", "EURUSD", "GBPUSD")}
    cal = calendar(2000, 2014)
    cal = cal[cal.index > prices["USDJPY"].index[0]]
    for part in (judge(prices, cal), beside(prices, cal)):
        for name, value in part.items():
            shown = (
                {k: round(v, 2) if isinstance(v, float) else v for k, v in value.items()}
                if isinstance(value, dict)
                else value
            )
            print(f"{name}: {shown}")


if __name__ == "__main__":
    main()
