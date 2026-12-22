"""The one read of ``pairs_vecm``: the locked period 3 January 2017 to 11 December 2026 and the
replication set ``etf_pairs``. For the READER (not team T7). Each read happens once; a failure
after a read is logged counts as the read.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_locked.py --check-only
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_locked.py \\
        --reader <team> --hash <frozen sha256>
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/run_locked.py --stats-only

``--check-only`` reads **no price**: dates and names of the price files, membership and labels.
It needs no reader and logs nothing.

The locked read is ONE guard read: the twelve cells and their average, the distance method, the
whole-share book, the counts, and the ladder of the thesis (January 2016 to December 2024 and
January to April 2025) from the same panel. The replication set is a second read. Every block is
saved as soon as it is done (``<store>/nl_results/pairs_vecm/{locked,replication/etf_pairs}/``,
format in ``evaluate.py``; the ladder in ``locked/ladder/``); ``--stats-only`` recomputes all
statistics from those files without a new read.

The ladder gets one registry row per step and period, purpose "locked", note "ladder, report
only"; its Sharpe there is the annualised one of the mean over the six thresholds, in their
return convention (per unit of the first stock).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests_mom_div import nyse_calendar, stockpanel  # noqa: E402

from tests_pairs_vecm import data, evaluate, ladder, select_pairs  # noqa: E402
from tests_pairs_vecm.rule import RULE  # noqa: E402

SET = "etf_pairs"
TODAY = "2025-04-30"          # "today's members": their download day (Q15)
TODAY_INFO = "2026-12-11"     # the list of the store's last day, as information
INFO_STEPS = "abc"            # the steps that use today's members
NOTE = "ladder, report only"


# ------------------------------------------------------------------------- before any read
def _column_of(path: Path, columns: list[str]) -> pd.DataFrame:
    """Named non-price columns (and the index) of one parquet file."""
    allowed = {"date", "ticker", "series"}
    if set(columns) - allowed:
        raise ValueError(f"not before the read: {columns}")
    return pd.read_parquet(path, columns=columns).reset_index()


def check_inputs(pre) -> dict:
    """Fail here, not after a read is logged. Dates, names and lists only: **no price and no
    return is read**. Returns what was found."""
    import loaders_factors
    import loaders_store_audit as audit
    from common import ext_root
    from tests_mom_div import books  # noqa: F401

    root = stockpanel.store_root()
    rep = {r.name: r for r in pre.replication}
    if set(rep) != {SET}:
        raise RuntimeError(f"replication sets differ: {sorted(rep)}")
    found: dict = {"prereg_sha256": pre.sha256, "store": str(root)}

    sessions = pd.DatetimeIndex(_column_of(root / "daily" / "SPY.parquet", [])["date"])
    if sessions.max() < pd.Timestamp(pre.locked_end):
        raise RuntimeError(f"the stock store ends {sessions.max().date()}")
    found["stock_sessions"] = [str(sessions.min().date()), str(sessions.max().date())]

    table = _column_of(ext_root() / "etf_daily" / "clean" / "daily.parquet", ["ticker", "date"])
    table["date"] = pd.to_datetime(table["date"])
    span = table.groupby(table["ticker"].astype(str))["date"].agg(["min", "max"])
    funds = sorted(data.fund_groups())
    missing = [f for f in funds if f not in span.index]
    if missing:
        raise RuntimeError(f"funds without a file: {missing}")
    short = [f for f in funds if span.loc[f, "max"] < pd.Timestamp(rep[SET].end)
             or span.loc[f, "min"] > pd.Timestamp("2006-06-30")]
    if short:
        raise RuntimeError(f"funds that start late or end early: {short}")
    found["funds"] = {"n": len(funds), "latest_first_date": str(span.loc[funds, "min"].max()
                                                                .date()),
                      "earliest_last_date": str(span.loc[funds, "max"].min().date())}

    rates = pd.read_csv(root / "meta" / "rates.csv", usecols=["date"], parse_dates=["date"])
    needed = max(pd.Timestamp(pre.locked_end), pd.Timestamp(rep[SET].end))
    if rates["date"].max() < needed - pd.Timedelta(days=10):
        raise RuntimeError(f"T-bill rates end {rates['date'].max().date()}")
    found["rates_to"] = str(rates["date"].max().date())

    names, last = set(), []
    for stem in ("f-f_research_data_5_factors_2x3_daily", "f-f_momentum_factor_daily"):
        one = _column_of(ext_root() / "french" / "clean" / f"{stem}__factors_daily.parquet",
                         ["series", "date"])
        names |= {loaders_factors._RENAME.get(str(x), str(x)) for x in one["series"].unique()}
        last.append(pd.to_datetime(one["date"]).max())
    absent = sorted(set(pre.factors) - names)
    if absent:
        raise RuntimeError(f"French factors lack {absent}: {sorted(names)}")
    found["factors_to"] = str(min(last).date())

    for day in (TODAY, TODAY_INFO):
        members = audit.clean_members_on(day, "sp500", recover=True, store_root=root)
        with_file = [t for t in members if stockpanel.store.daily_path(t, root).exists()]
        labels = data.sector_map(with_file, root)
        found[f"members_{day}"] = {"members": len(members), "with_a_price_file": len(with_file),
                                   "with_a_sector": int((labels != "").sum())}
    stockpanel.load_corrections()
    stockpanel.load_volume_splits()
    nyse_calendar.next_session(pre.locked_end)
    from bench import prereg as prereg_mod

    found["reads_so_far"] = prereg_mod.locked_reads(pre.id)
    return found


# ------------------------------------------------------------------------- the ladder
def members_on(member: pd.DataFrame, day: str) -> list[str]:
    row = member.loc[: pd.Timestamp(day)].iloc[-1]
    return sorted(row.index[row.to_numpy(dtype=float) > 0.5])


def run_ladder(panel, folder: Path, team: str) -> None:
    """The ladder from the locked panel, saved span by span, with one registry row per step and
    period as soon as that period is done."""
    from bench import registry

    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]
    prices = panel.prices[names]
    sectors = panel.extra["sector"]
    out = folder / "ladder"
    out.mkdir(parents=True, exist_ok=True)
    today, later = members_on(member, TODAY), members_on(member, TODAY_INFO)
    (out / "members.json").write_text(json.dumps({TODAY: today, TODAY_INFO: later}) + "\n")
    spans = (("2016-2024", "2024-12-31", "2015-01-01", 6, "2024-12-31"),
             ("2025", "2025-04-30", "2024-01-01", 1, None))
    for label, members, steps in (("", today, ladder.STEPS), ("today2026_", later, INFO_STEPS)):
        for span, data_to, first, months, last_end in spans:
            result = ladder.ladder(prices.loc[:data_to], sectors, members, member, panel.rf,
                                   first=first, trade_months=months, last_end=last_end,
                                   steps=steps)
            result["periods"].to_parquet(out / f"{label}{span}_periods.parquet")
            result["pairs"].to_parquet(out / f"{label}{span}_pairs.parquet")
            numbers = ladder.summary(result["periods"], months)
            if label:
                continue
            days = result["periods"]["period"]
            end = days.max() + pd.DateOffset(months=months)
            for letter, block in numbers.items():
                sharpe = block["unit"]["series_of_the_mean"]["sharpe_annual"]
                info = evaluate.run_info(
                    "ladder", "locked",
                    {"ladder_step": letter, "span": span, "thresholds": "mean of six",
                     "return": "per unit of x"}, note=NOTE, team=team)
                registry.record_run(info, panel.dataset, (days.min(), min(end, panel.eval_end)),
                                    sharpe)


def ladder_statistics(folder: Path) -> dict:
    """The ladder's figures from its saved tables."""
    out = folder / "ladder"
    numbers: dict = {}
    for label in ("", "today2026_"):
        for span, months in (("2016-2024", 6), ("2025", 1)):
            path = out / f"{label}{span}_periods.parquet"
            if not path.exists():
                continue
            pairs = pd.read_parquet(out / f"{label}{span}_pairs.parquet")
            numbers[label + span] = {
                "summary": ladder.summary(pd.read_parquet(path), months),
                "pairs_per_period": {
                    "printed_filter_today": float(
                        pairs[pairs["printed"] & pairs["today"]].groupby("period").size()
                        .mean()),
                    "corrected_filter_today": float(
                        pairs[pairs["corrected"] & pairs["today"]].groupby("period").size()
                        .mean())}}
    numbers["oddities_of_the_printed_code"] = list(ladder.PRINTED_ODDITIES)
    numbers["not_reproducible"] = list(ladder.NOT_REPRODUCIBLE)
    evaluate._write_json(out / "stats.json", numbers)
    return numbers


# ------------------------------------------------------------------------- the reads
def statistics_of(folder: Path, pre, kind: str) -> dict:
    run = evaluate.load(folder)
    days = run["paths"][evaluate.AVERAGE]["daily"].index
    factors = evaluate.french_factors(days, pre.factors)
    numbers = evaluate.statistics(run, pre, kind=kind, factors=factors)
    evaluate.write_stats(folder, numbers)
    return numbers


def _meta(panel, pre, period: str, reader: str) -> dict:
    return {"prereg_sha256": pre.sha256, "period": period,
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "team": reader}


def read_locked(pre, frozen_hash: str, reader: str) -> None:
    from bench import guard

    folder = evaluate.results_root() / "locked"
    panel = guard.locked_panel(evaluate.CANDIDATE, frozen_hash, data.fetch_stocks, reader)
    meta = _meta(panel, pre, "locked", reader)
    failures = []
    blocks = {
        "main runs": lambda: evaluate.run_period(
            panel, pre, rule=RULE, team=reader, purposes=("locked", "locked"),
            cache=evaluate.results_root() / "cache",
            keep=lambda out: evaluate.save(out, folder, meta)),
        "ladder": lambda: run_ladder(panel, folder, reader),
    }
    for label, block in blocks.items():      # one block that fails must not lose the other
        try:
            block()
        except Exception as exc:
            failures.append(f"{label}: {type(exc).__name__}: {exc}")
    if failures:
        raise RuntimeError("; ".join(failures))


def read_funds(pre, frozen_hash: str, reader: str) -> None:
    from bench import guard

    folder = evaluate.results_root() / "replication" / SET
    panel = guard.replication_panel(evaluate.CANDIDATE, frozen_hash, SET, data.fetch_funds,
                                    reader)
    meta = _meta(panel, pre, SET, reader)
    evaluate.run_period(
        panel, pre, rule=select_pairs.fund_rule(), team=reader,
        purposes=("replication", "replication"), distance_book=False, whole_shares=False,
        cache=evaluate.results_root() / "cache",
        keep=lambda out: evaluate.save(out, folder, meta))


def all_statistics(pre) -> list[str]:
    """Statistics of everything that was saved; returns the failures."""
    root, failures = evaluate.results_root(), []
    jobs = {"locked": lambda: statistics_of(root / "locked", pre, "locked"),
            "ladder": lambda: ladder_statistics(root / "locked"),
            SET: lambda: statistics_of(root / "replication" / SET, pre, "replication")}
    for label, job in jobs.items():
        try:
            numbers = job()
        except Exception as exc:
            failures.append(f"statistics of {label}: {type(exc).__name__}: {exc}")
            continue
        if label != "ladder":
            head = numbers["paths"][evaluate.AVERAGE]
            print(f"{label}: grid average sharpe {head['sharpe']:.2f}")
    return failures


# ------------------------------------------------------------------------- main
def refuse_developer(reader: str) -> None:
    """The guard compares the reader with the team named in the pre-registration ("main
    session"), which is not the team that developed the code. So the developer is refused
    here."""
    plain = "".join(c for c in reader.casefold() if c.isalnum()).removeprefix("team")
    if plain == evaluate.TEAM.casefold():
        raise SystemExit(f"team {evaluate.TEAM} developed this rule and does not read its "
                         "locked data")


def main(argv=None) -> None:
    from bench import prereg

    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", help="team that reads (not the developer's)")
    parser.add_argument("--hash", help="sha256 of the frozen pre-registration")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--stats-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(evaluate.CANDIDATE)
    if args.stats_only:
        failures = all_statistics(pre)
        if failures:
            raise RuntimeError("; ".join(failures))
        return
    found = check_inputs(pre)
    print("inputs checked")
    if args.check_only:
        print(json.dumps(found, indent=1))
        return
    if not args.reader or not args.hash:
        parser.error("--reader and --hash are needed for the read")
    refuse_developer(args.reader)
    failures = []
    for label, read in (("locked", read_locked), (SET, read_funds)):
        try:                                  # one failed read must not stop the other
            read(pre, args.hash, args.reader)
        except Exception as exc:
            failures.append(f"{label}: {type(exc).__name__}: {exc}")
        else:
            print(f"{label}: read and saved")
    failures += all_statistics(pre)
    if failures:
        raise RuntimeError("; ".join(failures))


if __name__ == "__main__":
    main()
