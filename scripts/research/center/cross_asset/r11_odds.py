"""cross_asset-r11, after the judgement: the chance a plan wrote down first, against the later lead.

Not one of the round's three questions. Reads the judged table, which holds both readings.
    python r11_odds.py <judged table.csv>
"""
import sys

import numpy as np
import pandas as pd
from r11_judge import band, chance


def show(name, table, column, rng):
    part = table[table[column].notna()]
    family = pd.factorize(part["family"])[0]
    x, y = part[column].to_numpy(float), part["t_later"].to_numpy(float)
    real, place = chance(x, y, family, rng, 5000)
    lo, hi = band(x, y, family, rng)
    print(f"{name}: {len(part)} rows, link {real:.2f} (90 of 100: {lo:.2f} to {hi:.2f}), "
          f"above {place:.1f} of 100 shuffles")


def beyond_first_figure(table):
    """Rank link of odds and later lead once the first figure's rank is taken out of both."""
    r = table.loc[table["first_odds"].notna(), ["first_odds", "t_first", "t_later"]].rank()

    def rest(x):
        return x - np.polyval(np.polyfit(r["t_first"], x, 1), r["t_first"])

    return float(np.corrcoef(rest(r["first_odds"]), rest(r["t_later"]))[0, 1])


def main(path):
    table, rng = pd.read_csv(path), np.random.default_rng(7)
    show("first reader", table, "first_odds", rng)
    show("second reader", table, "odds_second", rng)
    plain = table[table["family"] != "mixes"]
    show("second reader, without mixes", plain, "odds_second", rng)
    show("second reader, US shares", table[table["market"] == "US shares"], "odds_second", rng)
    print(f"first reader, first figure taken out: {beyond_first_figure(table):.2f}")
    for lo, hi in ((0, 0.2), (0.2, 0.4), (0.4, 0.5), (0.5, 1.01)):
        x = table[(table["first_odds"] >= lo) & (table["first_odds"] < hi)]
        print(f"odds {lo} to {min(hi, 1)}: {len(x)} rows, promised {x['first_odds'].mean():.2f}, "
              f"ahead later {int((x['t_later'] > 0).sum())}, held {int((x['t_later'] >= 1).sum())}")
    said = table["not_blind"]
    print(f"writer had seen or read later results: yes {int((said == 1).sum())}, "
          f"no {int((said == 0).sum())}, not said {int(said.isna().sum())}")


if __name__ == "__main__":
    main(sys.argv[1])
