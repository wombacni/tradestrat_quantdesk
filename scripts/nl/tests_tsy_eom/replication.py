"""Replication of the frozen rule on bond futures (prereg/tsy_eom.md, "Replication, exact", C1).

Per market, on the weekday dates of its own file (C8: weekend rows are not sessions, their move
is booked on the next session): tau(m) is the last date of month m, tau-k is k rows earlier. A
month whose true tau (dates of the full file) lies after the end of a set is skipped (C8). The
literal reading with the weekend rows as sessions is reported as information only.

Cell k buys at the close of tau-k and sells at the close of tau; its window return R is
compounded from the same-contract daily returns of tau-k+1 .. tau. Weight
w = 0.10 / (sd_252 sqrt(252)), sd_252 the sample standard deviation of the last 252 daily returns
through tau-k-1, no cap. Cell k of a market-month: gross w R; cost w (c / P_buy + c / P_sale)
(two sides), c = SpreadCost + PerBlock / Pointsize in price points, P the price of the held
contract at that close; net (1 + gross)(1 - cost) - 1 (the rule of bench.series). Prices are the
LAST INTRADAY SAMPLE of the day in the pysystemtrade files, not the exchange settlement.

Market-month: the mean of its four cells, gross and net. Series per month: the equal average over
the markets that have the month, gross and net. The "cost" column is what turns the pooled gross
into the pooled net, 1 - (1 + net) / (1 + gross), so that bench.series reproduces both (and
double cost, 2 net - gross). Returns of a future are already in excess of bills.

    <python> scripts/nl/tests_tsy_eom/replication.py <set name> <frozen hash> <reader>

reads one set once (bench.guard) and writes JSON and CSV. For the READER, not the developer.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Mapping
from pathlib import Path

if __package__ in (None, ""):
    _NL = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(_NL), str(_NL.parents[1])]

import numpy as np
import pandas as pd
from bench import guard, prereg, registry, series, stats
from bench.engine import RunInfo

from tests_tsy_eom import CANDIDATE, HYPOTHESIS, PARAMS, outputs, rule

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
import loaders_xasset  # noqa: E402

_RULE = PARAMS["replication"]
K_VALUES = tuple(_RULE["k"])
VOL_DAYS = int(_RULE["vol_days"])   # returns in the volatility estimate, and needed to enter
YEAR_DAYS = int(_RULE["year_days"])                     # sd_252 x sqrt(252)
TARGET_VOL = float(_RULE["target_vol"])
MAX_GAP_DAYS = int(_RULE["max_gap_days"])  # between sessions of a window, and tau to month end
FALSIFIER_T = float(_RULE["falsifier_t"])
INFORMATION_WITHOUT = _RULE["information_without"]  # C1: net without it, information only
PRICE_NOTE = ("futures prices are the last intraday sample of the day, not the exchange "
              "settlement")


# ------------------------------------------------------------------------------- loading
def load_market(market: str) -> pd.DataFrame:
    """date x price (held contract), return (same contract, NaN where unlinkable), roll (1 on the
    first day of a new held contract)."""
    contracts = loaders_xasset.load_futures_contracts(market)
    contract = contracts["price_contract"]
    roll = (contract != contract.shift(1)).astype(float)
    roll.iloc[0] = 0.0
    return pd.DataFrame({"price": contracts["price"].astype(float),
                         "return": loaders_xasset.load_futures_returns(market), "roll": roll})


def _config_dir() -> Path:
    return loaders_xasset.common.dataset_dir("futures_proxies")


def spread_file() -> Path:
    return _config_dir() / "raw" / "carver" / "csvconfig" / "spreadcosts.csv"


def load_cost_table(markets: list[str]) -> pd.DataFrame:
    """market x spread (SpreadCost, price points), per_block (currency a contract), pointsize."""
    spread = pd.read_csv(spread_file()).set_index("Instrument")["SpreadCost"]
    info = loaders_xasset.common.read_clean("futures_proxies", "carver_instruments")
    info = info.set_index("Instrument").loc[markets]
    for column in ("Percentage", "PerTrade"):
        if (info[column].astype(float) != 0).any():
            raise ValueError(f"{column} is not zero: this cost model would miss it")
    out = pd.DataFrame({"spread": spread.loc[markets].astype(float),
                        "per_block": info["PerBlock"].astype(float),
                        "pointsize": info["Pointsize"].astype(float)})
    out.index.name = "market"
    return out


def cost_points(table: pd.DataFrame) -> pd.Series:
    """Cost of one side in price points: 1 x SpreadCost plus PerBlock / Pointsize."""
    return table["spread"] + table["per_block"] / table["pointsize"]


def listed_markets() -> set[str]:
    return set(loaders_xasset.common.read_clean("futures_proxies", "carver_multiple")["market"])


# ------------------------------------------------------------------------- windows of one file
def without_weekends(frame: pd.DataFrame) -> pd.DataFrame:
    """C8: weekend rows are not sessions. Their returns are compounded into the next weekday row,
    so no move is lost (also before the sd window); a roll on them is counted there. Weekend rows
    after the last weekday row have no next session and are dropped."""
    weekday = np.asarray(frame.index.dayofweek < 5)
    if weekday.all():
        return frame
    starts = np.flatnonzero(np.r_[True, weekday[:-1]])  # first row of each run up to a weekday
    n = int(weekday.sum())
    out = frame[weekday].copy()
    growth = 1.0 + frame["return"].to_numpy(dtype=float)
    single = np.diff(np.r_[starts, len(frame)])[:n] == 1
    combined = np.multiply.reduceat(growth, starts)[:n] - 1.0
    out["return"] = np.where(single, out["return"].to_numpy(dtype=float), combined)
    out["roll"] = np.maximum.reduceat(frame["roll"].to_numpy(dtype=float), starts)[:n]
    return out


def months_ending_after(dates: pd.DatetimeIndex, end: pd.Timestamp) -> set[str]:
    """Months (YYYY-MM) whose true tau, the last of ``dates`` in the month, lies after ``end``.
    ``dates``: those of the FULL file. Dates only, no price."""
    if not len(dates):
        return set()
    taus = dates[rule.month_ends(dates)]
    return set(taus[taus > end].strftime("%Y-%m"))


def month_calendar(dates: pd.DatetimeIndex) -> list[dict]:
    """One entry per month of a market's file, from dates alone: month, tau (position of its last
    date) and reason ("" or why the data rules skip the month: a gap above 5 calendar days between
    sessions of the window tau-5 .. tau, or the last row more than 5 days before the month end).
    A file without rows (a market that begins after the set ends) has no months."""
    if not len(dates):
        return []
    k_max = max(K_VALUES)
    out = []
    for tau in rule.month_ends(dates):
        tau = int(tau)
        reasons = []
        if tau - k_max >= 0:
            steps = np.diff(dates[tau - k_max : tau + 1])
            if (steps > np.timedelta64(MAX_GAP_DAYS, "D")).any():
                reasons.append("gap above 5 calendar days in the window")
        if (dates[tau] + pd.offsets.MonthEnd(0) - dates[tau]).days > MAX_GAP_DAYS:
            reasons.append("last row more than 5 calendar days before the month end")
        out.append({"month": dates[tau].strftime("%Y-%m"), "tau": tau,
                    "reason": "; ".join(reasons)})
    return out


def window_positions(tau: int, k: int) -> tuple[int, int]:
    """Positions of the buy close and the sale close; the returns after the first up to and
    including the second are earned."""
    return tau - k, tau


def _cell(returns: np.ndarray, price: np.ndarray, tau: int, k: int,
          points: float) -> tuple[float, float, float]:
    """(gross, net, weight) of cell k in the month that ends at ``tau``."""
    buy, sale = window_positions(tau, k)
    history = returns[:buy]  # through tau-k-1
    history = history[~np.isnan(history)][-VOL_DAYS:]
    sd = history.std(ddof=1)
    if not sd > 0:
        raise ValueError(f"no volatility in the {VOL_DAYS} returns before position {buy}")
    weight = TARGET_VOL / (sd * np.sqrt(YEAR_DAYS))
    gross = weight * float(np.prod(1.0 + returns[buy + 1 : sale + 1]) - 1.0)
    cost = weight * points * (1.0 / price[buy] + 1.0 / price[sale])
    return gross, (1.0 + gross) * (1.0 - cost) - 1.0, weight


def market_months(frame: pd.DataFrame, points: float, start: pd.Timestamp, market: str,
                  late: frozenset | set = frozenset()) -> tuple[pd.DataFrame, list[dict]]:
    """Month x (gross, net, weight, rolls) of one market, and the months that the data rules skip.

    A month counts when the close of tau-5 (the first buy) is on or after ``start``, all of
    k = 2..5 have 252 returns behind them (through tau-k-1), no data rule skips it and it is not
    in ``late`` (true tau after the end of the set, C8). A NaN return inside a counted window
    raises. ``rolls``: contract changes inside tau-4 .. tau (not
    charged: the text books two sides a window)."""
    returns = frame["return"].to_numpy(dtype=float)
    price = frame["price"].to_numpy(dtype=float)
    k_max = max(K_VALUES)
    rows, skipped = [], []
    for entry in month_calendar(frame.index):
        tau = entry["tau"]
        first = tau - k_max
        if first < 0 or frame.index[first] < start \
                or np.count_nonzero(~np.isnan(returns[:first])) < VOL_DAYS:
            continue
        reason = entry["reason"]
        if entry["month"] in late:
            reason = "true month end after the end of the set"
        if reason:
            skipped.append({"market": market, "month": entry["month"], "reason": reason})
            continue
        bad = np.flatnonzero(np.isnan(returns[first + 1 : tau + 1]))
        if len(bad):
            day = frame.index[first + 1 + bad[0]]
            raise ValueError(f"{market}: no same-contract return on {day.date()}, inside the "
                             f"window of {entry['month']}")
        cells = [_cell(returns, price, tau, k, points) for k in K_VALUES]
        gross, net, weight = (float(np.mean(x)) for x in zip(*cells, strict=True))
        rows.append({"month": entry["month"], "gross": gross, "net": net, "weight": weight,
                     "rolls": float(frame["roll"].iloc[first + 1 : tau + 1].sum())})
    table = pd.DataFrame(rows, columns=["month", "gross", "net", "weight", "rolls"])
    return table.set_index("month"), skipped


def _missing_months(frame: pd.DataFrame, counted: pd.DataFrame, market: str) -> list[dict]:
    """Months after the first counted one for which the file has no row at all."""
    if counted.empty:
        return []
    have = set(frame.index.strftime("%Y-%m"))
    span = pd.period_range(counted.index[0], frame.index[-1], freq="M")
    return [{"market": market, "month": str(m), "reason": "no row in the file"}
            for m in span if str(m) not in have]


def pooled(frames: Mapping[str, pd.DataFrame], costs: pd.DataFrame, start: pd.Timestamp,
           late: Mapping[str, set] | None = None) -> tuple[pd.DataFrame, list[dict]]:
    """The monthly series: equal average over the markets that have the month. Columns date (last
    date of the month over the files), gross, net, cost (see the module), weight, rolls,
    n_markets and per market gross_X, net_X (empty where it has none). Also the skipped
    market-months."""
    points = cost_points(costs)
    per_market, skipped = {}, []
    for market, frame in frames.items():
        table, lost = market_months(frame, float(points[market]), start, market,
                                    (late or {}).get(market, frozenset()))
        per_market[market] = table
        skipped += lost + _missing_months(frame, table, market)
    months = sorted(set().union(*(set(t.index) for t in per_market.values())))
    every = pd.DatetimeIndex(sorted(set().union(*(set(f.index) for f in frames.values()))))
    last_date = pd.Series(every, index=every.strftime("%Y-%m")).groupby(level=0).max()
    out = pd.DataFrame(index=pd.Index(months, name="month"))
    out["date"] = last_date.reindex(months).to_numpy()
    wide = {column: pd.DataFrame({m: t[column].reindex(months) for m, t in per_market.items()})
            for column in ("gross", "net", "weight", "rolls")}
    out["gross"], out["net"] = wide["gross"].mean(axis=1), wide["net"].mean(axis=1)
    out["cost"] = 1.0 - (1.0 + out["net"]) / (1.0 + out["gross"])
    out["weight"], out["rolls"] = wide["weight"].mean(axis=1), wide["rolls"].sum(axis=1)
    out["n_markets"] = wide["gross"].notna().sum(axis=1)
    for market in per_market:
        out[f"gross_{market}"] = wide["gross"][market]
        out[f"net_{market}"] = wide["net"][market]
    return out, sorted(skipped, key=lambda s: (s["month"], s["market"]))


def replication_fetch(markets: list[str], start: pd.Timestamp, costs: pd.DataFrame,
                      loader: Callable) -> tuple[Callable, dict]:
    """``fetch`` of ``guard.replication_panel``: a calendar of one row per counted month (the
    prices are a constant, only the dates are used), rf 0 (futures returns are excess), the daily
    tables of the markets as dated extras (cut at the set's end, weekend rows still in them) and
    the cost table as a static one. ``holder`` gets what must not pass the guard as a table:
    the skip lists from the full files' dates (C8), the months the data rules skipped and the
    cut tables as they were read."""
    holder: dict = {}

    def fetch(_, end) -> dict:
        end = pd.Timestamp(end)
        full = {m: loader(m) for m in markets}
        frames = {m: f.loc[:end].copy() for m, f in full.items()}
        for frame in frames.values():
            frame.index.name = "date"
        # from here on only the DATES of the full files are used
        holder["late"] = {m: months_ending_after(f.index[f.index.dayofweek < 5], end)
                          for m, f in full.items()}
        holder["late_literal"] = {m: months_ending_after(f.index, end) for m, f in full.items()}
        holder["frames"] = frames
        sessions = {m: without_weekends(f) for m, f in frames.items()}
        table, holder["skipped"] = pooled(sessions, costs, start, holder["late"])
        index = pd.DatetimeIndex(table["date"], name="date")
        return {"prices": pd.DataFrame({"pooled": 1.0}, index=index),
                "rf": pd.Series(0.0, index=index),
                "extra": {**frames, "costs": costs}, "static": ["costs"]}

    return fetch, holder


# -------------------------------------------------------------------------------- the read
def markets_of(dataset: str) -> list[str]:
    """"ext/futures_proxies carver_multiple: GILT, CAD10" -> ["GILT", "CAD10"]."""
    return [name.strip() for name in dataset.split(":", 1)[1].split(",")]


def _series_stats(x: pd.Series) -> dict:
    boot = stats.bootstrap_sharpe(x, seed=0, ppy=12)
    return {"months": len(x), "mean_monthly": float(x.mean()),
            "t_newey_west": stats.mean_t(x, ppy=12), "sharpe": boot["sharpe"], "lo": boot["lo"],
            "hi": boot["hi"], "share_positive": float((x > 0).mean())}


def _information(name: str, reader: str, dataset: str, table: pd.DataFrame,
                 params: dict) -> dict:
    """Statistics and one registry row of a variant that is information only (its own months,
    by the same start rule and set end)."""
    net = table.set_index("date")["net"]
    registry.record_run(
        RunInfo(team=reader, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                purpose="replication", params={**params, "information_only": True}),
        dataset, (net.index[0].date(), net.index[-1].date()),
        stats.sharpe(net, ppy=12)["sharpe"], f"set {name}, information only")
    return _series_stats(net)


def run_replication(name: str, frozen_hash: str, reader: str, *,
                    loader: Callable = load_market, costs: pd.DataFrame | None = None,
                    listed: Callable = listed_markets, out_dir: Path | None = None) -> dict:
    """The one read of the set ``name``. Everything that can fail without reading returns is
    checked before the guard is called (the guard counts the read before it loads). The deciding
    result (C8: weekend rows are not sessions) is written first; the information-only variants
    follow and are added to the same file."""
    pre, _ = prereg.require_frozen(CANDIDATE)
    if frozen_hash != pre.sha256:
        raise ValueError("frozen_hash is not the hash of the frozen pre-registration")
    sets = {r.name: r for r in pre.replication}
    one = sets[name]
    markets = markets_of(one.dataset)
    start = pd.Timestamp(one.start)
    absent = sorted(set(markets) - listed())
    if absent:
        raise ValueError(f"markets not in the file: {absent}")
    costs = load_cost_table(markets) if costs is None else costs
    out = outputs.prepare(out_dir)
    fetch, holder = replication_fetch(markets, start, costs, loader)

    panel = guard.replication_panel(CANDIDATE, frozen_hash, name, fetch, reader)

    frames = {m: without_weekends(panel.extra[m]) for m in markets}
    table, _ = pooled(frames, panel.extra["costs"], start, holder["late"])
    monthly = table.set_index(pd.DatetimeIndex(table["date"])).drop(columns="date")
    if not monthly.index.equals(panel.prices.index):
        raise AssertionError("the monthly series differs from the calendar of the panel")
    months = monthly.loc[panel.eval_start : panel.eval_end]
    info = RunInfo(team=reader, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                   purpose="replication", params={}, note=f"set {name}")
    result = series.run_series(
        panel, months["gross"], info=info, cost=months["cost"], exposure=months["weight"], lag=1,
        cash="zero", basis="excess",
        note="pooled month-end window, scripts/nl/tests_tsy_eom/replication.py, weekend rows "
             "are not sessions (C8), net of 1 x SpreadCost + PerBlock a side; " + PRICE_NOTE)

    net = result.daily["excess"]
    read = holder["frames"]
    summary = {
        "candidate": CANDIDATE, "set": name, "markets": markets, "reader": reader,
        "frozen_hash": frozen_hash, "code": outputs.code_state(), "price_note": PRICE_NOTE,
        "parameters": PARAMS,
        "first_month": months.index[0], "last_month": months.index[-1],
        "net": _series_stats(net),
        "net_double_cost_sharpe": stats.sharpe(result.daily["excess_2x"], ppy=12)["sharpe"],
        "gross": _series_stats(months["gross"]),
        "mean_cost_monthly": float(months["cost"].mean()),
        "mean_weight": float(months["weight"].mean()),
        "months_by_number_of_markets": months["n_markets"].value_counts().sort_index().to_dict(),
        "entered": {m: (str(months[f"net_{m}"].first_valid_index().date())
                        if months[f"net_{m}"].notna().any() else None) for m in markets},
        "rolls_inside_windows": int(months["rolls"].sum()),
        "weekend_rows_booked_on_next_session": {
            m: int((read[m].index.dayofweek >= 5).sum()) for m in markets},
        "max_drawdown": stats.drawdown(net, 12), "year_table": stats.year_table(net, ppy=12),
        "skipped_market_months": holder["skipped"],
    }
    if name == pre.replication[0].name:  # falsifier 1 is about the first set
        t = summary["net"]["t_newey_west"]["t"]
        summary["falsifier_1"] = {
            "text": "mean monthly window return pooled over the first set: t below 1.5 or the "
                    "wrong sign", "mean": float(net.mean()), "t": t,
            "falsified": bool(not (net.mean() > 0 and t >= FALSIFIER_T))}
    outputs.write_json(out / f"replication_{name}.json", summary)
    outputs.write_csv(out / f"replication_{name}_monthly.csv", months)

    literal, _ = pooled(read, costs, start, holder["late_literal"])
    summary["information_only"] = {"literal_weekend_rows": _information(
        name, reader, panel.dataset, literal, {"weekend_rows": "literal"})}
    if INFORMATION_WITHOUT in markets:
        left_out = INFORMATION_WITHOUT
        others = {m: f for m, f in frames.items() if m != left_out}
        without, _ = pooled(others, costs, start, holder["late"])
        summary["information_only"]["without_market"] = {"without": left_out, **_information(
            name, reader, panel.dataset, without, {"without": left_out})}
    outputs.write_json(out / f"replication_{name}.json", summary)
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="One read of a replication set of tsy_eom.")
    parser.add_argument("set_name")
    parser.add_argument("frozen_hash")
    parser.add_argument("reader")
    args = parser.parse_args(argv)
    summary = run_replication(args.set_name, args.frozen_hash, args.reader)
    net, t = summary["net"], summary["net"]["t_newey_west"]["t"]
    gross_t = summary["gross"]["t_newey_west"]["t"]
    print(f"{args.set_name}: {net['months']} months, mean net {net['mean_monthly']:.5f}, "
          f"t {t:.2f}, Sharpe {net['sharpe']:.2f}; gross t {gross_t:.2f}")
    if "falsifier_1" in summary:
        print("falsifier 1:", "FALSIFIED" if summary["falsifier_1"]["falsified"] else "not met")
    for skip in summary["skipped_market_months"]:
        print("skipped", skip["market"], skip["month"], skip["reason"])


if __name__ == "__main__":
    main()
