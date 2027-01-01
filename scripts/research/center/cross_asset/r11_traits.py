"""cross_asset-r11, step 2: the trait table, from the hidden files and the hand readings only.

Reads the files written by r11_hide.py and r11_readings.csv; opens no record itself.
One scale for every row:
- cost a year = (ratio at no cost less ratio at normal cost) x swing; where only the ratio at double
  cost is printed
  the line through the two points gives the ratio at no cost. Share = that step over the ratio at no
  cost, at most 2;
  2 where nothing was earned before cost. Gain = above T-bills, the book's own.
- turnover counts buys and sales; a position is held 365 x 2 x money at work / turnover days and
  opened
  breadth x 365 / holding time times a year, unless trades are printed.
- cases = the smaller of bets and decision days a year, times the years.
- best year = its return over the sum of the yearly returns.
- yardstick = the first one of the plan that is an index, like shares or a like mix (a rival rule is
  none); where the plan counts the weaker of two, that one; books long and short at once: T-bills,
  also where the plan adds an alpha against SPY.
- t, in this order: printed regression, printed t of the lead, ratio x root of years, range.
- best year is empty where nothing was earned above T-bills.
- links = 1 if a step was measured apart from the profit: rank correlation, the payer's trading, the
  path of the price, or the same trades with the reason absent (other names, other or random days).
- ratio_first = t over the root of the years. Neutral = long and short at the same time.
- years_published may fall below zero: the source is younger than the first later year.
- looks = rows of the register before the read; older records: the trials they print.
- a tie among joined members takes the class of the first member named.

    python r11_traits.py <folder of files> <traits.csv>
"""

import csv
import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROWS = ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r11_rows.csv"
FIGURES = [
    "holding_days",
    "bets_a_year",
    "breadth",
    "cost_share",
    "cases",
    "t_first",
    "ratio_first",
    "years_first",
    "best_year",
    "years_published",
    "first_odds",
    "forms_tried",
    "days_worked",
]
CLASSES = ["forced_payer", "wall", "neutral", "foundation", "links", "long_search"]
COLUMNS = [
    "row",
    "family",
    "market",
    "holding_days",
    "bets_a_year",
    "breadth",
    "cost_share",
    "cases",
    "t_first",
    "ratio_first",
    "years_first",
    "best_year",
    "years_published",
    "forced_payer",
    "wall",
    "neutral",
    "first_odds",
    "foundation",
    "links",
    "forms_tried",
    "long_search",
    "days_worked",
    "form_t_first",
    "basis",
]
YEARS = {
    "ndx_leaders": ("years", "headline"),
    "state_switch": ("years", "cells"),
    "season_sectors": ("years", "rule_average"),
    "same_month_stocks": ("years", "rule_a"),
    "ndx_gold_mix": ("years", "mix_1x"),
    "tech_energy_barbell": ("years", "pair_average"),
    "ath_trend": ("years.rule", "excess"),
    "trend_factor": ("books.year_table", "return"),
    "learned_weights_v2": ("books.year_table", "return"),
    "path_shape": ("books.year_table", "return"),
}


def sections(folder, row):
    """{member: {section head: text}} of one hidden file."""
    text = (Path(folder) / f"{row}.txt").read_text()
    out = {}
    for part in text.split("\n\n## member ")[1:]:
        name = part.split(";")[0]
        out[name] = dict(s.partition("\n")[::2] for s in part.split("\n\n### ")[1:])
    return out


def block(secs, head):
    for k, v in secs.items():
        if k.startswith(head):
            return json.loads(v)
    return {}


def dig(data, path):
    for key in path.split("."):
        data = (data or {}).get(key)
    return data


def t_from_ratio(ratio, years):
    return ratio * years**0.5


def t_from_range(lead, lo, hi):
    return lead / ((hi - lo) / 4)


def cost_step(summary, sheet, costs):
    """Ratio at no cost and the step one cost takes."""
    levels = {
        c["cost_mult"]: c["sharpe"]
        for c in costs or (sheet.get("costs") or {}).get("levels") or []
        if "cost_mult" in c
    }
    if 0 in levels and 1 in levels:
        return levels[0], levels[0] - levels[1]
    one, two = summary.get("point"), summary.get("double_cost")
    if one is None or two is None or summary.get("metric") != "sharpe":
        return None, None
    return 2 * one - two, one - two


def share_of_cost(free, step):
    if free is None:
        return None
    return 2.0 if free <= 0 else min(2.0, step / free)


def best_year(member, sheet, dev):
    table = [
        y["strategy"] for y in sheet.get("calendar_years") or [] if y.get("strategy") is not None
    ]
    if not table and member in YEARS:
        path, key = YEARS[member]
        found = dig(dev, path) or {}
        table = [
            v[key] for y, v in found.items() if re.fullmatch(r"\d{4}", y) and v.get(key) is not None
        ]
    return max(table) / sum(table) if table and sum(table) > 0 else None


def number(text):
    return float(text) if text not in (None, "") else None


def member_traits(read, secs):
    member = read["member"].split(":")[0]
    summary, sheet = block(secs, "record summary"), block(secs, "record tearsheet")
    costs, dev = block(secs, "record costs"), block(secs, "development result")
    meta = (block(secs, "record meta").get("statistics") or {}).get("headline") or {}
    register = block(secs, "register")
    strategy = (sheet.get("first_years") or {}).get("strategy") or {}
    out = {c: read[c] for c in CLASSES}
    years = number(read["years_first"])
    if years is None:
        a, b = (int(x[:4]) + (int(x[5:7]) - 1) / 12 + int(x[8:10]) / 365 for x in summary["period"])
        years = b - a
    out["years_first"] = years
    if read["t_first"] == "snap":
        out["t_first"] = summary["alpha_t"]
    elif read["t_first"] == "ratio":
        out["t_first"] = t_from_ratio(summary["excess_sharpe"], years)
    elif read["t_first"].startswith("D."):
        out["t_first"] = dig(dev, read["t_first"][2:])
    else:
        out["t_first"] = float(read["t_first"])
    out["ratio_first"] = out["t_first"] / years**0.5
    free, step = cost_step(summary, sheet, costs)
    out["cost_share"] = (
        number(read["cost_share"]) if read["cost_share"] else share_of_cost(free, step)
    )
    swing = (
        meta.get("vol_ann")
        or strategy.get("vol_ann")
        or dig(dev, "headline_grid_average.volatility")
        or dig(dev, "headline.volatility")
    )
    turnover, bps = number(read["turnover"]), number(read["bps"])
    if turnover is None and bps:
        paid = meta.get("cost_per_year") or (step * swing if step is not None and swing else None)
        if read["cost_share"] and member.startswith("coin_"):
            paid = COIN_COST[read["member"]]
        turnover = paid / (bps / 1e4) if paid else None
    breadth, exposure = number(read["breadth"]), number(read["exposure"])
    hold = number(read["holding_days"])
    if hold is None and turnover:
        hold = 365 * 2 * exposure / turnover
    bets = number(read["bets_a_year"])
    if bets is None and hold and breadth:
        bets = breadth * 365 / hold
    out.update(holding_days=hold, bets_a_year=bets, breadth=breadth)
    days = number(read["decision_days"])
    out["cases"] = number(read["cases"]) or (min(bets, days) if bets else days) * years
    out["best_year"] = number(read["best_year"]) or best_year(member, sheet, dev)
    if (summary.get("excess_sharpe") or 1) <= 0:  # nothing earned above T-bills: no share of it
        out["best_year"] = None
    start, source = number(read["later_start"]), number(read["oldest_source"])
    out["years_published"] = None if start is None else (start - source if source else 0)
    out["first_odds"] = number(read["first_odds"])
    forms = read["forms_tried"]
    if forms == "register":
        out["forms_tried"] = register["looks_before"]
    elif forms == "ntrials":
        out["forms_tried"] = summary["n_trials"]
    elif forms == "offlocked":
        out["forms_tried"] = OFF_LOCKED[member]
    else:
        out["forms_tried"] = float(forms)
    worked = read["days_worked"]
    if worked == "register":
        from datetime import datetime

        first, last = (
            datetime.fromisoformat(register[k].replace("Z", "+00:00"))
            for k in ("first_look", "later_years_opened")
        )
        worked = (last - first).total_seconds() / 86400
    out["days_worked"] = float(worked)
    return out


# cost a year as the frozen plans print it: (ratio before cost less after) x swing
COIN_COST = {
    "coin_neutral:trend book": 0.15 * 0.14,
    "coin_neutral:signal book": 0.73 * 0.12,
    "coin_premia:American demand": 0.27 * 0.12,
    "coin_premia:Korean demand": 0.17 * 0.14,
    "coin_premia:spot against perpetual": 1.85 * 0.017,
}
# registered in one batch after the read: rows of the first years and checks, without the rows of
# the read
OFF_LOCKED = {
    "best_stock": 106,
    "coin_neutral": 81,
    "coin_premia": 51,
    "x_futures_eight_signals": 54,
}


def joined(parts):
    """Plain mean for figures; the most common class, at a tie the one of the first member named."""
    out, apart = {}, []
    for c in FIGURES:
        have = [float(p[c]) for p in parts if p[c] is not None]
        out[c] = statistics.fmean(have) if have else None
    for c in CLASSES:
        have = [p[c] for p in parts if p[c] != ""]
        count = Counter(have)
        out[c] = next(x for x in have if count[x] == max(count.values())) if have else None
        if len(count) > 1:
            apart.append(f"{c} {'/'.join(have)}")
    return out, apart


def tidy(v):
    if v is None or v == "":
        return ""
    return f"{float(v):.4g}" if abs(float(v)) < 1000 else f"{float(v):.0f}"


def main(folder, target):
    reads = {r["member"]: r for r in csv.DictReader((HERE / "r11_readings.csv").open())}
    with Path(target).open("w", newline="") as f:
        w = csv.DictWriter(f, COLUMNS, lineterminator="\n")
        w.writeheader()
        for row in csv.DictReader(ROWS.open()):
            secs = sections(folder, row["row"])
            names = row["joined"].split(";")
            parts = [member_traits(reads[n], secs[n.split(":")[0]]) for n in names]
            out, apart = joined(parts)
            forms = list(dict.fromkeys(reads[n]["form"] for n in names))
            notes = list(
                dict.fromkeys(
                    f"{n.split(':')[0]}: {reads[n]['basis']}"
                    if len(names) > 1
                    else reads[n]["basis"]
                    for n in names
                )
            )
            basis = "; ".join(notes) + (f"; members differ: {', '.join(apart)}" if apart else "")
            w.writerow(
                {
                    "row": row["row"],
                    "family": row["family"],
                    "market": row["market"],
                    **{c: tidy(out[c]) for c in FIGURES + CLASSES},
                    "form_t_first": " / ".join(forms),
                    "basis": basis,
                }
            )


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
