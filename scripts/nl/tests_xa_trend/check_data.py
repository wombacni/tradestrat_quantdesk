"""Mechanical checks of the data: dates, coverage, availability, costs in bp, rolls.

No return, mean, Sharpe or cumulative figure is computed for printing or saved.

    python scripts/nl/tests_xa_trend/check_data.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import tests_xa_trend  # noqa: E402, F401  (first: puts bench, loaders and this worktree on the path)

# isort: split
import loaders_xasset  # noqa: E402
import pandas as pd  # noqa: E402
from bench import prereg  # noqa: E402

from quantdesk import store  # noqa: E402
from tests_xa_trend import load, output, rule, sessions, stages  # noqa: E402
from tests_xa_trend.settings import Settings, load_settings  # noqa: E402


def availability(prices: pd.DataFrame, calendar: pd.DatetimeIndex, settings: Settings,
                 universe: str) -> dict:
    """Available markets on the order rows: at each year end, and the first row with enough."""
    chosen = settings.universes[universe]
    closes = prices[chosen.markets]
    rows = sessions.fill_row_mask(closes.index, calendar, settings.rule.fill_sessions)
    ready = rule.available(rule.daily_returns(closes), settings.rule.min_returns)
    count = ready.sum(axis=1)[rows]
    enough = count[count >= settings.rule.min_markets]
    return {
        "markets": len(chosen.markets), "order_rows": int(rows.sum()),
        "first_row_with_enough": None if enough.empty else str(enough.index[0].date()),
        "available_at_year_end": {str(y): int(v) for y, v in
                                  count.groupby(count.index.year).last().items()}}


def check_etfs(pre, settings: Settings) -> dict:
    """The ETF panel over its whole history: dates against the NYSE rules (raises on any
    difference), gaps (raises), T-bill coverage and availability."""
    fetch = load.etf_fetch(settings.universes["broad31"].markets)
    data = fetch(None, None)
    prices = data["prices"]
    calendar = sessions.calendar_for(prices.index, "etf", settings.nyse)
    rows = sessions.fill_row_mask(prices.index, calendar, settings.rule.fill_sessions)
    rates = store.read_rates()
    other = loaders_xasset.load_fred("DTB3", as_of_available=False)["DTB3"].dropna()
    both = pd.concat([rates.rename("store"), other.rename("ext")], axis=1, join="inner").dropna()
    return {
        "first_date": str(prices.index[0].date()), "last_date": str(prices.index[-1].date()),
        "n_days": len(prices), "dates_equal_nyse_sessions": True, "gaps_after_first_price": 0,
        "first_price": {m: str(prices[m].first_valid_index().date()) for m in prices.columns},
        "order_rows": int(rows.sum()), "last_day_is_an_order_row": bool(rows[-1]),
        "tbill": {"store_first": str(rates.index[0].date()),
                  "store_last": str(rates.index[-1].date()),
                  "ext_last": str(other.index[-1].date()), "common_dates": len(both),
                  "differing": int((both["store"] != both["ext"]).sum()),
                  "ext_dates_after_store": int((other.index > rates.index[-1]).sum()),
                  "series_used_last": str(load.tbill_rates().index[-1].date())},
        "availability": {u: availability(prices, calendar, settings, u)
                         for u in pre.grid["universe"]}}


def cost_bp(market: str, spec, calendar: pd.DatetimeIndex) -> float:
    """Median over the calendar of the cost of one side, in basis points of the notional."""
    price = load.read_market(market)["price"].reindex(calendar).dropna()
    return float((spec.side_cost / (price * spec.multiplier)).median() * 1e4)


def check_set(one, settings: Settings) -> dict:
    """One futures set up to its end: calendar, coverage, availability, costs, rolls."""
    universe = settings.universes[one.name]
    marks = settings.benchmarks["futures"]
    markets = list(dict.fromkeys([*universe.markets, marks.base, *marks.sixty_forty]))
    calendar = load.calendar_until(settings.calendar_market, one.end, load.read_market)
    prices = load.futures_fetch(markets, settings.calendar_market,
                                load.read_market)(None, one.end)["prices"]
    specs = load.futures_specs(markets, load.carver_config(), settings.ticks_per_side)
    contracts, held = load.contract_frames(markets, calendar, load.read_market)
    start = pd.Timestamp(one.start)
    per_market, events = {}, {"postponed": [], "stale": []}
    for market in markets:
        walk = load.roll_walk(contracts[market], held[market], calendar)
        priced = contracts[market].index
        inside = calendar[(calendar >= priced[0]) & (calendar <= priced[-1])]
        per_market[market] = {
            "first_price": str(priced[0].date()), "last_price": str(priced[-1].date()),
            "calendar_days_without_price": int(len(inside.difference(priced))),
            "cost_bp_per_side": round(cost_bp(market, specs[market], calendar), 3),
            "rolls": len(walk["rolls"]), "rolls_postponed": len(walk["postponed"]),
            "rolls_at_stale_price": len(walk["stale"]),
            "days_owned_contract_without_price": len(walk["no_price"])}
        for kind in events:
            events[kind] += [(day, market) for day in walk[kind]]
    days = calendar.to_series()
    first_day = str(start.date())
    return {
        "calendar": {"first": str(calendar[0].date()), "last": str(calendar[-1].date()),
                     "days": len(calendar),
                     "days_in_period": int((days >= start).sum())},
        "availability": availability(prices, sessions.calendar_for(
            prices.index, "futures", settings.nyse), settings, one.name),
        "markets": per_market,
        "rolls_postponed_in_period": [e for e in sorted(events["postponed"]) if e[0] >= first_day],
        "rolls_stale_in_period": [e for e in sorted(events["stale"]) if e[0] >= first_day],
        "unlinked_rolls": load.unlinked_rolls(markets, calendar, load.read_market)}


def main() -> dict:
    pre, _ = prereg.require_frozen(stages.CANDIDATE)
    settings = load_settings()
    stages.check_prereg(settings, pre)
    report = {"etf": check_etfs(pre, settings),
              **{one.name: check_set(one, settings) for one in pre.replication}}
    folder = output.repo_folder()
    folder.mkdir(parents=True, exist_ok=True)
    output.write_json(folder / "data_check.json", report)
    return report


if __name__ == "__main__":
    main()
