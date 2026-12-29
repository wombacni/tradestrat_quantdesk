"""Plan `ma_gmx_follow`: writing out. Pages, json, daily series and rows of the register.

Takes finished figures and decides nothing: gates and words are made in `study` and `report`. With
`load.py` the only file that may be mended after a crash (section 6), so no rule may stand here.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import lock
import numpy as np
import pandas as pd
from rules import DEV_END, JUDGED_FROM, LEAD_FROM, PLAN, READ_END, READ_FROM, results, series

SAYS = {
    "step_a": "Step A: do accounts whose follower led in the past go on leading? No money is "
    "earned or lost here; it only decides whether the book is looked at.",
    "step_b": "Step B: the book in the same months. A pass is no evidence.",
    "read": "The one read of 1 January 2025 to 30 November 2026.",
}


# ------------------------------------------------------------------ pages


def pct(x, n: int = 1) -> str:
    return "-" if x is None or not np.isfinite(x) else f"{100 * x:+.{n}f}%"


def grid(head: list[str], rows: list[list]) -> str:
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    return "\n".join(out + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]) + "\n"


def page_a(v: dict) -> str:
    f, r = v["figures"], v["figures"]["mean rank correlation"]
    goes = "goes on to step B" if v["passed"] else "stops here"
    beside = "is" if f["best fifth above the middle three"] else "is not"
    fifths = f["lead of a month by fifths of the score"]
    return "\n".join(
        [
            f"**The test {goes}: the {f['best']} best by score lead the other eligible accounts "
            f"by {pct(f['best less the rest'], 2)} a month of the stake, "
            f"asked {pct(f['gate'], 2)}.**\n",
            f"Error over the {len(f['months'])} months {pct(f['error of the gap'], 2)[1:]}. "
            f"Lead of the best {pct(f['lead of the best'], 2)}, of the rest "
            f"{pct(f['lead of the rest'], 2)} a month. Without the account that adds most the gap "
            f"is {pct(f['the same without the account that adds most'], 2)}.\n",
            f"Without a gate: mean monthly rank correlation of score and later lead {r:+.3f}, "
            f"error {f['error of the rank correlation']:.3f}. "
            "Accounts without any skill give -0.003 to -0.017 here, not zero.",
            "Without the costs of both sides (score and lead before fee and spread, funding kept): "
            f"{f['without the costs of both sides']:+.3f}.\n",
            f"The best fifth {beside} above the middle three: "
            f"{pct(f['best fifth less middle three'], 2)} a month of the stake, "
            f"error {pct(f['error of that'], 2)[1:]}. No gate.\n",
            "Lead of a month by fifths of the score, share of the account's stake, mean of the "
            "months:\n",
            grid(
                ["", *next(iter(fifths.values()))],
                [[k, *(pct(x, 2) for x in d.values())] for k, d in fifths.items()],
            ),
            grid(
                ["Month", "Accounts", "Best less the rest", "Rank correlation", "Without costs"],
                [
                    [
                        m["month"],
                        m["accounts"],
                        pct(m["best less the rest"], 2),
                        f"{m['rank correlation']:+.3f}",
                        f"{m['without the costs of both sides']:+.3f}",
                    ]
                    for m in f["months"]
                ],
            ),
        ]
    )


def first_sentence(step: str, v: dict) -> str:
    main = v["figures"]["forms"]["main"]
    lead, year = main["lead"], main["a year"]
    figures = (
        f"money {pct(year)} a year, largest loss {pct(main['largest loss'])}, lead over the usual "
        f"weights {pct(lead['year'])} a year (t {lead['t']:.2f}, p {lead['p']:.3f}, "
        f"{lead['weeks']} weeks)"
    )
    if step == "step_b":
        goes = "goes on to the read" if v["passed"] else "stops here"
        return (
            f"The test {goes}: mean daily lead from {LEAD_FROM:%d %B %Y} on, brought to a year, "
            f"{pct(v['gate'])}; {figures}."
        )
    text = f"{v['word']}: {figures}."
    if v["gone after an hour"]:
        text = "The lead is gone when the follower trades an hour later. " + text
    if v["word"] == "SHOWN":
        end = "It goes before the owner." if v["before the owner"] else "Real, but too little."
        text += f" {end}"
    return text


def page_book(step: str, v: dict) -> str:
    f = v["figures"]
    s = f["sharpe above T-bills"]
    ratio = "-" if s["sharpe"] is None else f"{s['sharpe']:.2f} ({s['lo']:.2f} to {s['hi']:.2f})"
    rows = []
    for name, x in f["forms"].items():
        w = x["lead"]
        more = f", {x['which']}" if "which" in x else ""
        rows.append(
            [
                name + more,
                pct(x["a year"]),
                pct(x["largest loss"]),
                f"{pct(w['year'])} (t {w['t']:.2f})",
                pct(x["swing"])[1:],
                f"{x['money at work']:.0%}",
                f"{x['orders a day']:.1f}",
                pct(x["cost a year"])[1:],
                x["left out for lack of room"],
            ]
        )
    stretch = [
        [
            k,
            pct(x["money"]),
            pct(x["largest loss"]),
            pct(x["lead"]),
            pct(x["usual weights"]),
            pct(x["bitcoin"]),
            f"{x['money at work']:.0%}",
        ]
        for k, x in f["stretches"].items()
    ]
    other = [
        [k, pct(x["a year"]), pct(x["largest loss"]), pct(x["swing"])[1:]]
        for k, x in f["beside"].items()
    ]
    over = f["beside"]["simple trend book, no costs"]["lead of the book over it"]
    loan = f["forms"]["with a loan, stakes doubled"]["closed by force"]
    main = f["forms"]["main"]
    least, most = f["chosen a month, least and most"]
    text = [
        f"**{first_sentence(step, v)}**\n",
        f"{f['from']} to {f['to']}, {f['days']} days. Shares of 25,000 dollars, fully paid, "
        "nothing staked again; idle money earns nothing.\n",
        grid(
            [
                "Form",
                "Money a year",
                "Largest loss",
                "Lead a year",
                "Swing",
                "Money at work",
                "Orders a day",
                "Cost a year",
                "Left out, no room",
            ],
            rows,
        ),
        f"Sharpe ratio above T-bills, main form: {ratio} (interval of 95%). Days with a position "
        f"{main['days invested']:.0%}, turnover {main['turnover a year']:.0f} times a year, most "
        f"money at work on a day {main['most money at work']:.0%}.",
        f"With a loan: closed by force: {loan}.",
        f"Lead over a simple trend book (sign of the past 28 days): {pct(over['year'])} a year, "
        f"t {over['t']:.2f}.",
        f"Followed accounts a month {least} to {most}. Chosen accounts that look like one above "
        f"them: {f['chosen accounts that look like one above them, all months']} in all months "
        "(counted, no rule).\n",
        grid(["Beside it", "Money a year", "Largest loss", "Swing"], other),
        "By year and half-year, sums of the days, not brought to a year:\n",
        grid(
            ["", "Money", "Largest loss", "Lead", "Usual weights", "Bitcoin", "Money at work"],
            stretch,
        ),
    ]
    if same := f.get("development days as in step b"):
        text.append(f"Development days against step B: {same}.")
    return "\n".join(text)


def page(step: str, v: dict) -> str:
    body = page_a(v) if step == "step_a" else page_book(step, v)
    return f"# {PLAN}, {step.replace('_', ' ')}\n\n{SAYS[step]}\n\n{body}"


# ------------------------------------------------------------------ register


def rows_of(step: str, v: dict, span: tuple, dataset: str) -> list[tuple]:
    """One row for every form looked at, as the bench wants it."""
    kind = "locked" if step == "read" else "dev"
    f, out = v["figures"], []

    def add(form, ratio, note, purpose):
        info = SimpleNamespace(
            team=lock.TEAM,
            candidate=PLAN,
            hypothesis_id=PLAN,
            params={"form": form},
            purpose=purpose,
            note=f"{step}; {note}",
        )
        out.append((info, dataset, span, ratio))

    if step == "step_a":
        r, r0 = f["mean rank correlation"], f["without the costs of both sides"]
        gap = f["best less the rest"]
        add("fifty best less the rest", None, f"mean monthly gap {gap:+.5f} of the stake", kind)
        add("ranks", None, f"mean monthly rank correlation {r:+.4f}", "robustness")
        add("ranks without costs", None, f"mean monthly rank correlation {r0:+.4f}", "robustness")
        return out
    for name, x in f["forms"].items():
        w = x["lead"]
        note = f"money {x['a year']:+.4f} a year, lead {w['year']:+.4f} a year, p {w['p']:.3f}"
        ratio = f["sharpe above T-bills"]["sharpe"] if name == "main" else None
        add(name, ratio, note, kind if name == "main" else "robustness")
    for name, x in f["beside"].items():
        add(name, None, f"money {x['a year']:+.4f} a year", "robustness")
    return out


# ------------------------------------------------------------------ files


def save(name: str, v: dict, daily: pd.DataFrame | None) -> None:
    """Page, json, series and register. The page is printed last."""
    prereg, registry, _ = lock.bench()
    text = page(name, v)
    for path, total in v["mended"].items():
        text += f"\n{path} was mended after the freeze, sum {total}: {lock.REPAIR}\n"
    first = JUDGED_FROM.start_time if name != "read" else READ_FROM
    last = READ_END if name == "read" else DEV_END
    record = json.dumps(finite(v), indent=1, allow_nan=False, default=plain)
    rows = rows_of(name, v, (first, last), prereg.load(PLAN).dataset)
    for folder in (series(), results()):
        folder.mkdir(parents=True, exist_ok=True)
    registry.record_many(rows)  # everything is ready: from here on the step counts as run
    if daily is not None:
        daily.to_csv(series() / f"{name}_daily.csv")
    (results() / f"{name}.md").write_text(text)
    (results() / f"{name}.json").write_text(record)
    print(text)


def finite(x):
    """The same with None for what is no number, so that the json can be read anywhere."""
    if isinstance(x, dict):
        return {k: finite(y) for k, y in x.items()}
    if isinstance(x, list | tuple):
        return [finite(y) for y in x]
    return None if isinstance(x, float) and not np.isfinite(x) else x


def plain(x):
    return x.item() if hasattr(x, "item") else str(x)
