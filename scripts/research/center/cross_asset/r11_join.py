"""cross_asset-r11, step 3: the later figures beside the sealed traits.

The later t has the form of the first one: printed alpha t of the record where nothing else is
named, else the form in
r11_later.csv (hand-read figures with file and line). Joined rows carry the plain mean. Only printed
figures.

    python r11_join.py <traits.csv> <seal.txt> <table.csv>     # stops if the traits do not match
    the seal
    python r11_join.py fit                                     # how well a derived error meets
    printed ones
"""

import csv
import datetime as dt
import hashlib
import json
import statistics
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from r11_hide import NEXT, ROOT, ROWS, newest_record  # noqa: E402
from r11_traits import dig, t_from_range, t_from_ratio, tidy  # noqa: E402

LATER = [
    "t_later",
    "ratio_later",
    "years_later",
    "lead_later",
    "form_t_later",
    "yardstick",
    "source_file",
]
WORDS = {
    "snap": "printed alpha t",
    "json": "printed alpha t",
    "hand": "printed t",
    "regress": "printed alpha t",
    "ratio": "ratio x root years",
    "hand_ratio": "ratio x root years",
    "range": "lead over a quarter of its range",
    "lead_error": "printed lead over its error",
    "derived": "derived from printed swing and slope",
}


def span(period):
    a, b = (dt.date.fromisoformat(x) for x in period)
    return (b - a).days / 365.25


def derived(part, years):
    """Alpha and its t from printed ratios, swings and slope."""
    s, b, r = part["strategy"], part["benchmark"], part["relative"]
    beta = r.get("beta")
    if beta is None:
        beta = r["correlation"] * s["vol_ann"] / b["vol_ann"]
    alpha = s["sharpe_excess"] * s["vol_ann"] - beta * b["sharpe_excess"] * b["vol_ann"]
    left = s["vol_ann"] ** 2 - beta**2 * b["vol_ann"] ** 2
    return alpha, alpha / (left**0.5 / years**0.5)


def member_later(name, read):
    member = name.split(":")[0]
    how = read["how"] if read else "snap"
    if how == "none":
        return None
    record = newest_record(member)
    summary = json.loads((record / "summary.json").read_text()) if record else {}
    hold = summary.get("holdout") or {}
    sheet = {}
    if record and (record / "tearsheet.json").exists():
        sheet = json.loads((record / "tearsheet.json").read_text())["periods"].get("holdout") or {}
    swing = (sheet.get("strategy") or {}).get("vol_ann")
    if swing is None and record:
        stats = json.loads((record / "meta.json").read_text()).get("statistics") or {}
        swing = (stats.get("holdout") or {}).get("vol_ann")
    years = float(read["years"]) if read and read["years"] else span(hold["period"])
    lead = float(read["lead"]) if read and read["lead"] else None
    source = (read or {}).get("source") or (
        str((record / "summary.json").relative_to(ROOT)) + ": holdout"
    )
    yard = read["yardstick"] if read and read["yardstick"] else summary["benchmark"]
    if how == "snap":
        t, lead = hold["alpha_t"], 100 * hold["alpha_ann"]
    elif how == "json":
        file, path = read["t"].split(":")
        found = dig(json.loads((NEXT / "results" / member / file).read_text()), path)
        t, lead = found["t_alpha"], 100 * found["alpha_a_year"]
        source = f"docs/research/next-level/results/{member}/{file}: {path}"
    elif how in ("hand", "regress"):
        t = float(read["t"])
    elif how == "hand_ratio":
        t = t_from_ratio(float(read["t"]), years)
    elif how == "ratio":
        t = t_from_ratio(hold["excess_sharpe"], years)
        lead = 100 * hold["excess_sharpe"] * swing if lead is None and swing else lead
    elif how == "range":
        value, lo, hi = map(float, read["t"].split())
        t = t_from_range(value, lo, hi)
        lead = 100 * value * swing if lead is None and swing else lead
    elif how == "lead_error":
        # one printed lead over its error, or the mean of several ways of counting
        pairs = [x.split("/") for x in read["t"].split()]
        t = statistics.fmean(float(a) / float(b) for a, b in pairs)
    elif how == "derived":
        # its own sheet has no yardstick: SPY of a sister over the same years, slope of the first
        # years
        sister, beta = read["t"].split()
        other = json.loads((newest_record(sister) / "tearsheet.json").read_text())["periods"][
            "holdout"
        ]
        alpha, t = derived(
            {
                "strategy": sheet["strategy"],
                "benchmark": other["benchmark"],
                "relative": {"beta": float(beta)},
            },
            years,
        )
        lead = 100 * alpha
        source = str((record / "tearsheet.json").relative_to(ROOT)) + ": periods.holdout"
    return {
        "t_later": t,
        "ratio_later": t / years**0.5,
        "years_later": years,
        "lead_later": lead,
        "form_t_later": WORDS[how],
        "yardstick": yard,
        "source_file": source,
    }


def main(traits, seal, target):
    if hashlib.sha256(Path(traits).read_bytes()).hexdigest() not in Path(seal).read_text():
        raise SystemExit("the traits do not match the seal")
    reads = {r["member"]: r for r in csv.DictReader((HERE / "r11_later.csv").open())}
    sealed = list(csv.DictReader(Path(traits).open()))
    rows = {r["row"]: r for r in csv.DictReader(ROWS.open())}
    with Path(target).open("w", newline="") as f:
        w = csv.DictWriter(f, [*sealed[0], *LATER], lineterminator="\n")
        w.writeheader()
        for row in sealed:
            parts = [member_later(n, reads.get(n)) for n in rows[row["row"]]["joined"].split(";")]
            parts = [p for p in parts if p]
            if not parts:
                print("no later figure printed, row falls out:", row["row"])
                continue
            out = {}
            for c in LATER[:4]:
                have = [p[c] for p in parts if p[c] is not None]
                out[c] = tidy(statistics.fmean(have)) if have else ""
            for c in LATER[4:]:
                out[c] = " / ".join(dict.fromkeys(p[c] for p in parts))
            w.writerow({**row, **out})


def fit():
    """Derived against the record's printed alpha t, whose errors allow for likeness of days."""
    gaps = []
    for row in csv.DictReader(ROWS.open()):
        for name in row["joined"].split(";"):
            record = newest_record(name.split(":")[0])
            if not record or not (record / "tearsheet.json").exists():
                continue
            periods = json.loads((record / "tearsheet.json").read_text())["periods"]
            summary = json.loads((record / "summary.json").read_text())
            for key, printed in (
                ("oos", summary.get("alpha_t")),
                ("holdout", (summary.get("holdout") or {}).get("alpha_t")),
            ):
                part = periods.get(key) or {}
                if not part.get("benchmark") or (part.get("relative") or {}).get("alpha_t") is None:
                    continue
                if (
                    part["relative"].get("beta") is None
                    or part["benchmark"].get("sharpe_excess") is None
                ):
                    continue
                _, t = derived(part, part["strategy"]["years"])
                if printed is not None:
                    gaps.append((name, key, t, printed))
    off = [abs(a - b) for _, _, a, b in gaps]
    far = max(gaps, key=lambda g: abs(g[2] - g[3]))
    same = sum((a >= 1) == (b >= 1) for _, _, a, b in gaps)
    print(f"{len(gaps)} periods: middle gap {statistics.median(off):.2f}")
    print(f"mean gap {statistics.fmean(off):.2f}")
    print(f"largest {max(off):.2f} {far[:2]}; same side of 1 in {same}")


if __name__ == "__main__":
    fit() if sys.argv[1] == "fit" else main(*sys.argv[1:4])
