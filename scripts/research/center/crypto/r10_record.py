# ruff: noqa: E501
"""cr_low_bid_later: the daily series for the strategy record (scripts/research_record.py), from ONE account.

    python r10_record.py join     writes <store>/nl_results/center/crypto/r10_later/record.parquet

Order of the head of research, 31 December 2026, before anybody had seen such a curve: for each span (2021 and 2022, 2023
and 2024, 2025 and 2026) the lot whose dollars are the middle ones of the 2,000: rank 1,000 counted from the lowest total,
ties by the lower number. The three are joined. Nobody can hold the mean of 2,000 accounts.

THE READ OF 2025 AND 2026 IS OVER (read.txt, AGAINST). This draws the same lots again on the same saved tables with the
same seed and presents one of them; it is no new look. Printed is only what the record needs: Sharpe ratio, dollars a year,
largest loss by day of each span, and the check that the mean of all lots gives the printed -2,576 dollars again.
Results are booked on the day of the sale; the money that waits earns nothing. `exposure`: share of the 25 places bound,
average over the day, from the account's own fills."""
import json
import sys

import numpy as np
import pandas as pd
import r10_later as x
import r10_look as r
import yaml

OUT = r.STORE / "nl_results/center/crypto/r10_later"
STAKE, ACC, PLACES = r.CFG["stake"], r.CFG["account"], r.CFG["places"]
PRINTED = {1: 8058, 2: 8758, 3: -2576}                # dollars a year in look1 and look2; dollars in all in read.txt


def middle(totals: np.ndarray) -> int:
    """Number of the lot of rank n/2 from the lowest total; ties by the lower number."""
    return int(np.lexsort((np.arange(len(totals)), totals))[len(totals) // 2 - 1])


def by_day(f: pd.DataFrame, p: np.ndarray, start: int, days: int) -> pd.DataFrame:
    """One account: results on the day of the sale, bound places by the bars held."""
    day = (f.sale.to_numpy()[p] - start) // 288
    net, cost = f.net.to_numpy()[p], f.cost.to_numpy()[p]
    bound = np.zeros(days * 288 + 1)
    np.add.at(bound, f.bar.to_numpy()[p] - start, 1)
    np.add.at(bound, f.sale.to_numpy()[p] - start, -1)
    return pd.DataFrame({"net": np.bincount(day, net, days) * STAKE / ACC, "net_2x": np.bincount(day, net - cost, days) * STAKE / ACC,
                         "exposure": np.cumsum(bound)[:-1].reshape(days, 288).mean(1) / PLACES})


def lots_of(span: int) -> tuple[pd.DataFrame, list, int, int, float, str]:
    """The saved fills and the same 2,000 lots of a span."""
    if span < 3:
        a, b = r.CFG["halves"][span]
        start, stop = r.at(a), r.at(b)
        w, saved, bills = r.world(stop), r.OUT / f"look{span}.parquet", r.bill_rate(span)
    else:
        a = x.SET["periods"]["read"][0]
        t = x.build(x.Raw(), "read")                     # the tables are there: no raw file is opened
        x.compare_tables(t, json.loads((x.RESULT / "first_step.json").read_text()))
        cuts = yaml.safe_load((r.ROOT / x.SET["after_first_step"]).read_text())
        w, start, stop = x.world(t, cuts["units"], cuts["not_coins"]), t["start"], t["stop"]
        saved, bills = OUT / "fills.parquet", x.bill_rate("read")
    g, _, may, _ = r.gather(w, start, stop)
    g = r.add_sales(g, w, stop)
    f = pd.read_parquet(saved)
    if not (len(f) == len(g) and (f[["hour", "bar", "coin", "sale"]].to_numpy() == g[["hour", "bar", "coin", "sale"]].to_numpy()).all()):
        raise SystemExit(f"span {span}: not the saved fills")
    return f, r.lots(g, may, start, r.CFG["draws"], r.CFG["seed"] + span), start, (stop - start) // 288, bills / 100 / 365, a


def say(name: str, d: pd.DataFrame) -> float:
    y = d.net - d.rf
    s, path = float(y.mean() / y.std() * 365**0.5), 1 + d.net.cumsum()
    print(f"{name}, {d.index[0]:%Y-%m-%d} to {d.index[-1]:%Y-%m-%d}: Sharpe ratio above bills {s:.2f}, {d.net.sum() * ACC / len(d) * 365.25:.0f} dollars a year, largest loss by day {(np.maximum(path.cummax(), 1) - path).max():.1%} of the starting money")
    return s


def main() -> None:
    if sys.argv[1:] != ["join"]:
        raise SystemExit(__doc__)
    parts = []
    for span, name in ((1, "2021 and 2022"), (2, "2023 and 2024"), (3, "2025 and 2026")):
        f, picks, start, days, bills, first = lots_of(span)
        totals = np.array([STAKE * f.net.to_numpy()[p].sum() for p in picks])
        mean = totals.mean() / (days / 365.25 if span < 3 else 1)
        if abs(mean - PRINTED[span]) > 1:
            raise SystemExit(f"span {span}: the mean of all lots is {mean:.0f} dollars, printed was {PRINTED[span]}")
        k = middle(totals)
        if abs(totals[k] - np.median(totals)) > 25:
            raise SystemExit("the chosen lot does not lie at the median")
        d = by_day(f, picks[k], start, days).assign(rf=bills)
        d.index = pd.date_range(first, periods=days, name="date")
        print(f"{name}: mean of all lots {mean:.0f} dollars as printed; lot {k} chosen")
        say(f"  {name}", d)
        parts.append(d)
    known, later = pd.concat(parts[:2]), parts[2]
    if later.index[0] != known.index[-1] + pd.Timedelta(days=1):
        raise SystemExit("the spans do not meet")
    pd.concat([known, later])[["net", "net_2x", "rf", "exposure"]].to_parquet(OUT / "record.parquet")
    print(f"check: [{say('known years joined', known):.2f}, {say('read', later):.2f}]")


if __name__ == "__main__":
    main()
