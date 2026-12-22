"""Mechanical checks of ``mom_div`` on the development data. No return of any strategy, book or
benchmark is computed here: counts, coverage and weight changes only.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_mom_div/data_checks.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import books  # noqa: E402
import loaders_store_audit as audit  # noqa: E402
import mom_signal  # noqa: E402
import stockpanel  # noqa: E402
from bench import guard, validate  # noqa: E402

RULE = mom_signal.RULE


def universe(panel, m) -> pd.DataFrame:
    """Per fill day from 2004: members, and why they are not eligible (first reason)."""
    rows = []
    longest = max(RULE["lookbacks"])
    for i, _ in mom_signal.fill_schedule(m.days):
        member = m.member[i]
        points = [i - back for back in (0, RULE["skip"], *RULE["lookbacks"])]
        no_price = member & ~np.isfinite(m.close[i])
        short = member & ~no_price & (m.count[i] < RULE["min_closes"])
        gap = member & ~no_price & ~short & ~np.isfinite(m.close[points]).all(axis=0)
        left = member & ~no_price & ~short & ~gap
        with np.errstate(invalid="ignore"):
            cheap = left & ~(m.raw[i] > RULE["min_close_raw"])
        eligible = mom_signal.eligible(m, i)
        thin = int((left & ~cheap).sum() - len(eligible))
        residual = mom_signal.residual_momentum(m, i, eligible)
        all_closes = 0
        need = RULE["block_days"] * RULE["blocks"] + 1
        if i + 1 >= need and len(eligible):
            all_closes = int(np.isfinite(m.close[i - need + 1 : i + 1][:, eligible])
                             .all(axis=0).sum())
        day = m.days[i]
        truth = len(audit.clean_members_on(day, "sp500", recover=True,
                                           store_root=stockpanel.store_root()))
        rows.append({
            "date": day, "members_table": truth, "members_with_file": int(member.sum()),
            "no_price": int(no_price.sum()), "short_history": int(short.sum()),
            "gap_at_point": int(gap.sum()), "raw_price": int(cheap.sum()), "thin": thin,
            "eligible": int(len(eligible)), "residual": int(np.isfinite(residual).sum()),
            "residual_all_closes": all_closes, "history_rows": i + 1, "i0": longest,
        })
    return pd.DataFrame(rows).set_index("date").drop(columns="i0")


def lists(m, signal: str, n: int) -> dict:
    """Sizes of the lists, names in the book, held names without a price at F-1."""
    sizes, names, stale, ties = [], [], 0, 0
    for i, which, cols, held in mom_signal.walk(m, signal, n):
        sizes.append(len(held[which]))
        together = [c for one in held for c in one]
        names.append(len(set(together)))
        stale += sum(not np.isfinite(m.close[i, c]) for c in together)
        score = mom_signal.scores(m, i, cols, signal)
        ties += len(score) - len(np.unique(score))
    return {"list_min": min(sizes), "list_max": max(sizes),
            "names_mean": float(np.mean(names[3:])), "names_min": min(names[3:]),
            "names_max": max(names), "held_without_price_at_F1": stale,
            "tied_scores_total": ties}


def target_turnover(weights: pd.DataFrame) -> pd.Series:
    """Sum of |change of the target| per year (buys plus sells; drift not included)."""
    change = weights.diff().abs().sum(axis=1).iloc[4:]
    return change.groupby(change.index.year).sum()


def main() -> None:
    pd.set_option("display.width", 200)
    t0 = time.time()
    panel = guard.dev_panel("mom_div", stockpanel.fetch)
    print(f"dev panel {panel.prices.shape}, {panel.prices.index[0].date()} to "
          f"{panel.prices.index[-1].date()}, loaded in {time.time() - t0:.1f} s")
    m = mom_signal.market_of(panel)

    have = panel.prices[list(m.names)].notna()
    first, last = have.idxmax(), have[::-1].idxmax()
    inside = have.cummax() & have[::-1].cummax()[::-1]
    holes = (inside & ~have).sum()
    print(f"files used {have.shape[1]}; start after 2000-01-03: "
          f"{int((first > panel.prices.index[0]).sum())}; end before 2021-12-31: "
          f"{int((last < panel.prices.index[-1]).sum())}; with holes: {int((holes > 0).sum())} "
          f"({int(holes.sum())} days; largest {holes.sort_values().tail(5).to_dict()})")
    print(f"files with fewer than 60 closes: {sorted(have.columns[have.sum() < 60])}")

    u = universe(panel, m)
    yearly = u.groupby(u.index.year).mean().round(1)
    print("\nmeans over the fill days of each year")
    print(yearly.to_string())
    print("\neligible: min", int(u["eligible"].min()), "max", int(u["eligible"].max()))

    print("\nlists")
    for cell in validate.grid_cells({"signal": list(mom_signal.SIGNALS), "n": [30, 50, 100]}):
        t0 = time.time()
        info = lists(m, **cell)
        t1 = time.time()
        weights = mom_signal.mom_weights(panel, **cell)
        t2 = time.time()
        turn = target_turnover(weights)
        gross = weights.sum(axis=1)
        print(cell, info, f"gross min {gross.iloc[3:].min():.6f} max {gross.max():.6f}",
              f"largest weight {weights.to_numpy().max():.5f}",
              f"target change per year 2005-2021 mean {turn.loc[2005:].mean():.2f} "
              f"(min {turn.loc[2005:].min():.2f}, max {turn.loc[2005:].max():.2f})",
              f"| weights in {t2 - t1:.1f} s, list stats in {t1 - t0:.1f} s")

    t0 = time.time()
    five = books.five_name_weights(panel)
    t1 = time.time()
    ew = books.ew_weights(panel)
    t2 = time.time()
    count = (five > 0).sum(axis=1).loc["2004":]
    print(f"\nfive-name book: {len(five)} decisions, names per decision 2004 on min "
          f"{count.min()} max {count.max()}, gross max {five.sum(axis=1).max():.6f}, "
          f"target change per year {target_turnover(five).loc[2005:].mean():.2f}, "
          f"{t1 - t0:.1f} s")
    print(f"equal weight: {len(ew)} rows, names min {int((ew > 0).sum(axis=1).min())} max "
          f"{int((ew > 0).sum(axis=1).max())}, target change per year "
          f"{target_turnover(ew).loc[2005:].mean():.2f}, {t2 - t1:.1f} s")

    names = list(m.names)
    traded = panel.extra["close_raw"].reindex(index=panel.prices.index, columns=names)
    t0 = time.time()
    dividends, splits = books.derive_actions(panel.prices[names], traded)
    from bench import shares

    total = shares.total_return_prices(traded.to_numpy(float), dividends.to_numpy(float),
                                       splits.to_numpy(float))
    total = pd.DataFrame(total, index=traded.index, columns=names)

    def ratios(x):
        return (x / x.ffill().shift(1)).where(x.notna())

    gap = (ratios(total) - ratios(panel.prices[names])).abs().stack().dropna()
    standard = splits.to_numpy() != 1
    print(f"\nderived actions ({time.time() - t0:.1f} s): {int((dividends > 0).sum().sum())} "
          f"dividend days, {int(standard.sum())} split days "
          f"({int((standard & ~np.isin(splits.to_numpy(), books.SPLIT_RATIOS)).sum())} with a "
          f"ratio that is not a common one); {len(gap)} daily ratios reproduced, largest "
          f"difference {gap.max():.2e}")


if __name__ == "__main__":
    main()
