"""Mechanical checks of ``loser_eom`` on the development panel: window dates, number of names,
weights and turnover. No performance of any book is computed and no registry row is written.

The one screen that looks at single price moves is a DATA check: daily moves beyond -40 % inside
the formation window of a selected loser (a spin-off adjusted wrongly would put a stock into the
loser book).

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_mechanics.py
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import loser_data  # noqa: E402
import loser_eval  # noqa: E402
import loser_rule as rule  # noqa: E402
import mom_signal  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import guard, validate  # noqa: E402

JUMP = -0.40


def window_dates(days: pd.DatetimeIndex, first: str, last: str) -> dict:
    rows, odd = {}, []
    for month in pd.period_range(first, last, freq="M"):
        for window in rule.WINDOWS:
            w = rule.month_window(month, window)
            dates = {"entry_row": w.entry_decision, "entry_fill": w.entry_fill,
                     "first_earning": w.earning[0], "last_earning": w.earning[-1],
                     "exit_row": w.exit_decision, "exit_fill": w.exit_fill, "tau": w.tau}
            rows[f"{month} {window}"] = {k: str(v.date()) for k, v in dates.items()}
            for key in ("entry_row", "entry_fill", "exit_row", "exit_fill"):
                if dates[key] not in days:
                    odd.append(f"{month} {window} {key} {dates[key].date()}")
            absent = [str(d.date()) for d in w.earning if d not in days]
            if absent:
                odd.append(f"{month} {window} earning days not in data {absent}")
    return {"by_month": rows, "planned_days_not_in_data": odd}


def month_counts(panel, window: str, volume: str) -> pd.DataFrame:
    """One row per month and bucket: names and weights, nothing about what they returned."""
    m = rule.market_of(panel, volume)
    first = panel.eval_start.to_period("M")
    out, previous = [], {}
    for bucket in rule.BUCKETS:
        for book in rule.month_books(m, bucket, "dollar_volume", window, first=first):
            month = book.window.month
            fill = rule.row_of(m.days, book.window.entry_fill)
            out_fill = rule.row_of(m.days, book.window.exit_fill)
            held = book.held
            names = set(m.names[held])
            before = previous.get(bucket)
            previous[bucket] = names
            holding = m.close[fill : out_fill + 1][:, held]
            out.append({
                "month": str(month), "bucket": bucket, "eligible": len(book.eligible),
                "losers": len(book.bucket), "held": len(held),
                "no_close_at_decision": len(book.bucket) - len(held),
                "no_close_at_fill": int((~np.isfinite(m.close[fill, held])).sum()),
                "gap_or_end_in_window": int((~np.isfinite(holding)).any(axis=0).sum()),
                "names_new": np.nan if before is None or not names
                else len(names - before) / len(names),
                "max_weight_dollar_volume": float(book.weights.max()) if len(held) else np.nan,
                "effective_names_dollar_volume":
                    float(1.0 / np.square(book.weights).sum()) if len(held) else np.nan,
                "largest": str(m.names[held][np.argmax(book.weights)]) if len(held) else "",
            })
    return pd.DataFrame(out)


def against_mom_filters(panel, volume: str) -> dict:
    """The eligible names at every S against ``mom_signal.eligible`` (which also asks for closes
    63 and 126 sessions back, which this rule does not read)."""
    m = rule.market_of(panel, volume)
    other = mom_signal.Market(days=m.days, names=m.names, close=m.close, raw=m.raw,
                              dollar={volume: m.dollar}, member=m.member, count=m.count,
                              factors=np.zeros((len(m.days), 4)), bills=np.ones(len(m.days)))
    months = pd.period_range(panel.eval_start.to_period("M"), panel.eval_end.to_period("M"),
                             freq="M")
    different = {}
    for month in months:
        s = rule.formation_row(m.days, month)
        a = set(m.names[rule.eligible(m, s)])
        b = set(m.names[mom_signal.eligible(other, s, volume)])
        if a != b:
            different[str(month)] = {"only_here": sorted(a - b), "only_mom": sorted(b - a)}
    return {"months": len(months), "months_that_differ": different}


def volume_versions(panel) -> dict:
    """Eligible names per year under the two dollar volumes (C11)."""
    counts = {}
    for volume in rule.VOLUME_EXTRA:
        m = rule.market_of(panel, volume)
        for month in pd.period_range(panel.eval_start.to_period("M"),
                                     panel.eval_end.to_period("M"), freq="M"):
            s = rule.formation_row(m.days, month)
            counts.setdefault(volume, {})[month] = len(rule.eligible(m, s))
    table = pd.DataFrame(counts)
    return {str(y): g.mean().round(1).to_dict() for y, g in table.groupby(table.index.year)}


def formation_screen(panel) -> list[dict]:
    """(month, name) of selected quintile losers with a single daily move beyond JUMP inside the
    formation window S-252 .. S-21."""
    m = rule.market_of(panel)
    ret = loser_eval.stock_returns(m.close)
    f = rule.RULE["formation"]
    found = {}
    for book in rule.month_books(m, "quintile", "equal", "w9_4",
                                 first=panel.eval_start.to_period("M")):
        window = ret[book.s - f["lookback"] + 1 : book.s - f["skip"] + 1][:, book.bucket]
        for row, col in np.argwhere(window < JUMP):
            day = m.days[book.s - f["lookback"] + 1 + row]
            key = (str(m.names[book.bucket[col]]), str(day.date()))
            one = found.setdefault(key, {"name": key[0], "day": key[1],
                                         "move": round(float(window[row, col]), 3),
                                         "months_as_loser": 0})
            one["months_as_loser"] += 1
    return sorted(found.values(), key=lambda x: x["move"])


def turnover_of_targets(panel, pre) -> dict:
    """Sum of |target changes| per cell and year (drift ignored): 4 a month when all is filled."""
    out = {}
    for cell in validate.grid_cells(pre.grid):
        w = rule.weights(panel, **cell)
        change = w.diff().abs().sum(axis=1)
        change.iloc[0] = w.iloc[0].abs().sum()
        days = panel.prices.index
        inside = w.index[(w.index >= panel.eval_start) & (w.index <= days[-1])]
        entries = w.loc[inside][(w.loc[inside] != 0).any(axis=1)]
        short = entries.clip(upper=0).sum(axis=1)
        out[loser_eval.cell_name(cell)] = {
            "rows": int(len(inside)), "turnover_per_year": float(
                change.loc[inside].sum() / ((days[-1] - panel.eval_start).days / 365.25)),
            "short_weight_min_max": [float(short.min()), float(short.max())],
        }
    return out


def main() -> None:
    from bench import prereg

    pre, _ = prereg.require_frozen(loser_eval.CANDIDATE)
    panel = guard.dev_panel(loser_eval.CANDIDATE, loser_data.fetch)
    days = panel.prices.index
    out: dict = {"first": str(panel.eval_start.date()), "last": str(panel.eval_end.date())}
    out["dates"] = window_dates(days, "2005-01", "2018-12")
    print("planned days not in the data:", out["dates"]["planned_days_not_in_data"])
    for key in ("2012-10 w9_4", "2012-10 w8_3"):
        print(key, out["dates"]["by_month"][key])
    for volume in rule.VOLUME_EXTRA:
        for window in rule.WINDOWS:
            table = month_counts(panel, window, volume)
            folder = loser_eval.results_root()
            folder.mkdir(parents=True, exist_ok=True)
            table.to_parquet(folder / f"mechanics_{volume}_{window}.parquet")
            yearly = table.assign(year=table.month.str[:4]).groupby(["bucket", "year"])[
                ["eligible", "losers", "held", "names_new", "max_weight_dollar_volume",
                 "effective_names_dollar_volume"]].mean()
            sums = table[["no_close_at_decision", "no_close_at_fill",
                          "gap_or_end_in_window"]].sum().to_dict()
            print(f"--- {volume} volume, {window}: yearly means\n{yearly.round(3).to_string()}")
            print("totals", sums, "largest weight ever",
                  table.loc[table.max_weight_dollar_volume.idxmax(),
                            ["month", "bucket", "largest", "max_weight_dollar_volume"]].to_dict())
            out[f"{volume}_{window}"] = {"totals": sums,
                                         "months": int(table.month.nunique())}
        out[f"against_mom_filters_{volume}"] = against_mom_filters(panel, volume)
        print(volume, "eligible differs from mom_signal in",
              len(out[f"against_mom_filters_{volume}"]["months_that_differ"]), "months")
    out["eligible_per_year_by_volume"] = volume_versions(panel)
    print("eligible per year:", out["eligible_per_year_by_volume"])
    out["formation_screen"] = formation_screen(panel)
    print(f"formation screen: {len(out['formation_screen'])} moves beyond {JUMP}")
    for one in out["formation_screen"]:
        print("  ", one)
    out["turnover_of_targets"] = turnover_of_targets(panel, pre)
    for name, one in out["turnover_of_targets"].items():
        print(name, one)
    days_in = panel.rf.loc[panel.eval_start:]
    out["tbill_ann_mean"] = float(days_in.mean() * 252)
    print("mean T-bill a year in the period:", round(out["tbill_ann_mean"], 4))
    loser_eval.write_stats(loser_eval.results_root(), out, "mechanics.json")


if __name__ == "__main__":
    main()
