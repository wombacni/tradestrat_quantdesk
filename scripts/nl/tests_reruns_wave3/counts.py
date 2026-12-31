# ruff: noqa: E501
"""Counts before the plan is frozen: who is a member, who has a price, how much of each book is another one, and from
that the chance to see a drop. No return of a rule on the bought prices is computed; the swing comes from the saved
series of the OLD paths.

    python scripts/nl/tests_reruns_wave3/counts.py coverage | books | chances | starts
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

from tests_reruns_wave3 import books, data  # noqa: E402

CONFIG, RERUNS = data.CONFIG, books.RERUNS


def private_dir() -> Path:
    out = data.store.root() / "ext/sharadar/results" / CONFIG["id"]
    out.mkdir(parents=True, exist_ok=True)
    return out


def pairs_by_year(b: data.Bought, index: str, old: dict) -> pd.DataFrame:
    """``data.pairs`` on the members of each year (both sides over all days of the year)."""
    flags = b.member[index]
    oldc = old["prices"][old["extra"]["member"].columns]
    out = []
    for y in range(max(2000, flags.index[flags.any(axis=1)][0].year), data.END.year + 1):
        at = str(y)
        cols = flags.columns[flags.loc[at].any()]
        lo = b.days[max(b.days.searchsorted(pd.Timestamp(f"{y}-01-01")) - 1, 0)]
        got = data.pairs(b.level.loc[lo : f"{y}-12-31", cols], oldc.loc[lo : f"{y}-12-31"])
        out.append(got[got.year == y])
    return pd.concat(out, ignore_index=True)


def fake_panel(values: dict, start: str) -> SimpleNamespace:
    """What the order functions read; it cannot be handed to the engine."""
    return SimpleNamespace(prices=values["prices"], rf=values["rf"], extra=values["extra"], kind="counts",
                           eval_start=pd.Timestamp(start), eval_end=data.END)


def coverage(b: data.Bought) -> dict:
    out = {"labels_not_in_the_bought_prices": sorted(k for k, v in CONFIG["ndx100"]["by_hand"].items() if not v),
           "how_matched": b.ndx_table["how"].value_counts().to_dict()}
    seen = {}
    for rid, one in RERUNS.items():
        kind = "delisted set added" if one["kind"] in ("ndx_leaders", "slope_rank") else one["kind"]
        key = (one["index"], kind)
        if key in seen:
            out[rid] = f"as {seen[key]}"
            continue
        seen[key] = rid
        old = books.old_dict(rid)
        found = pairs_by_year(b, one["index"], old)
        found.to_parquet(private_dir() / f"pairs_{rid}.parquet")
        priced = data.priced_by_old(b, old, found)
        flags = b.member[one["index"]]
        year = flags.index.year
        total = flags.sum(axis=1).groupby(year).sum()
        new = (flags & b.level.notna()).sum(axis=1).groupby(year).sum() / total
        had = (flags & priced).sum(axis=1).groupby(year).sum() / total
        member = old["extra"]["member"].astype(float).gt(0.5)
        ours = (member & old["prices"][member.columns].notna()).sum(axis=1).groupby(member.index.year).mean()
        twice = found.groupby(["year", "old"]).new.nunique()
        out[rid] = {"new_share": new.dropna().round(4).to_dict(), "old_share": had[had > 0].round(3).to_dict(),
                    "old_members_priced_a_day": ours.round(0).to_dict(),
                    "old_columns_claimed_by_two_lines": int((twice > 1).sum()),
                    "lines_ever_member": int(flags.any().sum()),
                    "of_them_never_priced_by_old": int((~(flags & priced).any() & flags.any()).sum())}
    return out


def book_distance(b: data.Bought, only: list[str]) -> dict:
    """Share of each book that is another one on the bought prices, by year. Weights, no return."""
    made, out = books.tables(b), {}
    path = private_dir() / "distance.json"
    if path.exists():
        out = json.loads(path.read_text())
    for rid in only:
        one = RERUNS[rid]
        old = books.old_dict(rid)
        found = pairs_by_year(b, one["index"], old)
        same = {(int(r.year), r.new): r.old for r in found.itertuples()}
        new = data.new_dict(b, one["index"], one["benchmark"], kind=one["kind"], tables=made)
        first = one["span_word"][0]
        x = books.orders(rid, fake_panel(new, first), "new")
        y = books.orders(rid, fake_panel(old, first), "old")
        gaps = pd.concat([books.distance(x[k], y[k], same) for k in x if k in y], axis=1, sort=True).mean(axis=1).loc[first:]
        out[rid] = {"by_year": gaps.groupby(gaps.index.year).mean().round(3).to_dict(),
                    "word_span": round(float(gaps.loc[: one["span_word"][1]].mean()), 3)}
        for name in ("top_tenth", "equal"):
            if one["kind"] == "rotation":
                f = books.top_tenth if name == "top_tenth" else books.equal_weights
                more = (CONFIG["compare"]["top_tenth"]["top_n"][one["index"]],) if name == "top_tenth" else ()
                g = books.distance(f(fake_panel(new, first), one["parent"], *more),
                                   f(fake_panel(old, first), one["parent"], *more), same).loc[first:]
                out[f"{name}_{one['index']}"] = {"by_year": g.groupby(g.index.year).mean().round(3).to_dict(),
                                                 "word_span": round(float(g.loc[: one["span_word"][1]].mean()), 3)}
        path.write_text(json.dumps(out, indent=1))
        print(rid, out[rid]["word_span"], flush=True)
    return out


def starts(b: data.Bought) -> dict:
    """Share in stocks on the first day of the word, old and new, from the orders alone; and the matched pairs whose old
    symbol the line never carried."""
    made, out = books.tables(b), {}
    for rid, one in RERUNS.items():
        old = books.old_dict(rid)
        new = data.new_dict(b, one["index"], one["benchmark"], kind=one["kind"], tables=made)
        first, row = pd.Timestamp(one["span_word"][0]), {}
        for side, values in (("old", old), ("new", new)):
            cells = books.orders(rid, fake_panel(values, one["span_word"][0]), side)
            days = values["prices"].index
            filled = days[days.get_loc(first) - 2]          # ordered then, filled the day before the first return
            row[side] = round(float(np.mean([w.loc[:filled].iloc[-1].sum() if len(w.loc[:filled]) else 0.0
                                             for w in cells.values()])), 3)
        out[rid] = {**row, "ok": abs(row["old"] - row["new"]) <= CONFIG["reading"]["exposure_gap"]}
        print(rid, out[rid], flush=True)
    return out


def swing(rid: str) -> pd.Series:
    """Daily gap of the SAVED old path to the average of its own members (saved with it), over the word's years."""
    base, one = data.store.root() / "nl_results", RERUNS.get(rid, {})
    a, z = (one or RERUNS["mom_rot_sp500_d2" if "sp500" in rid else "mom_rot_ndx100_d2"])["span_word"]
    if rid.startswith("equal"):
        return pd.Series(dtype=float)
    if rid == "top_tenth_sp500":
        folder = base / "mom_div/dev/daily"
        x, y = (books._average_of(folder / f"{k}.parquet") for k in ("cell_raw_n50", "benchmark_ew"))
    elif one.get("kind") == "mom_div":
        folder = base / "mom_div/dev/daily"
        x, y = (books._average_of(folder / f"{k}.parquet") for k in ("grid_average", "benchmark_ew"))
    elif one.get("kind") in ("rotation", "sector"):
        r = pd.read_csv(ROOT / "history/snapshots/local-2026-12-22" / one["parent"] / "returns.csv",
                        parse_dates=["date"], index_col="date")
        return (r["ret"] - r["bench_ew"]).loc[a:z]
    elif one.get("kind") == "slope_rank":
        folder = base / "slope_rank"
        x, y = (books._average_of(folder / f"dev_{k}_daily.parquet") for k in ("rule", "exposure"))
    else:
        parts = ("replication_sp500_members_2002_2026",) if "sp500" in rid else \
            ("replication_ndx_survivors_2007_2012", "dev", "locked")
        book = "plain" if rid == "top_tenth_ndx100" else "board"
        folder = base / "ndx_leaders"
        x, y = (pd.concat([books._average_of(folder / f"{p}_{k}_daily.parquet") for p in parts]) for k in (book, "equal"))
    return (x["net"] - y["net"]).dropna().loc[a:z]


def chances() -> dict:
    """Error of the paired difference a year: sqrt(2 x share that differs) x swing against the members / sqrt(years).
    Then what a true drop would show. First the same sum for reruns whose error is known."""
    from scipy.stats import norm

    far = json.loads((private_dir() / "distance.json").read_text())
    known = {  # share of name-days that differed, half the printed 95% range over 1.96 (reruns_wave1, 2)
        "mom_rot_ndx100": (0.058, 1.15), "mom_rot_sp500": (0.098, 2.07), "mom_div": (0.059, 0.33),
        "ndx_leaders": (0.045, 1.05)}
    out = {}
    for rid, one in far.items():
        gap = swing(rid)
        if not len(gap):
            continue
        spans = RERUNS.get(rid) or RERUNS["mom_rot_sp500_d2" if "sp500" in rid else "mom_rot_ndx100_d2"]
        a, z = (pd.Timestamp(d) for d in spans["span_word"])
        years, te = (z - a).days / 365.25, float(gap.std() * 252**0.5)
        e = (2 * one["word_span"]) ** 0.5 * te / years**0.5 * 100
        row = {"years": round(years, 1), "swing": round(100 * te, 1), "differs": one["word_span"], "error": round(e, 2)}
        for f in (1.0, 1.25):
            for drop in (0, 2, 4, 8):
                weaker = norm.cdf((-1 + drop) / (e * f))
                flat = norm.cdf((min(-1.0, -1.96 * e * f) + drop) / (e * f))
                row[f"{drop} points, error x {f}"] = f"{100 * weaker:.0f}; {100 * flat:.0f}"
        out[rid] = row
    check = {}
    for parent, (share, error) in known.items():
        base = ROOT / "docs/research/next-level/results/reruns_wave1/result.json"
        one = json.loads(base.read_text())["reruns"][f"{parent}_d1"]
        saved = data.store.root() / f"nl_results/reruns_wave1/{parent}_d1/B_daily.parquet"
        days = pd.read_parquet(saved)["net"].loc[one["window"][0] : str(data.END.date())]
        fund = data.funds([one.get("bench") or ("QQQ" if "ndx" in parent else "SPY")], days.index).iloc[:, 0]
        te = float((days - fund.pct_change()).std() * 252**0.5)
        check[parent] = {"known error": error, "this sum, swing against the fund": round(
            100 * (2 * share) ** 0.5 * te / 10.4**0.5, 2)}
    return {"rules": out, "check on wave 1": check}


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    data.require_versions()
    if what == "chances":
        print(json.dumps(chances(), indent=None))
        raise SystemExit
    bought = data.load_bought()
    if what == "coverage":
        print(json.dumps(coverage(bought), indent=1, default=str))
    elif what == "starts":
        starts(bought)
    elif what == "books":
        print(json.dumps(book_distance(bought, sys.argv[2].split(",") if len(sys.argv) > 2 else list(RERUNS)), indent=None))
    else:
        raise SystemExit(__doc__)
