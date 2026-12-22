"""eq_composite, stage 1: the frozen rule as pure functions (no files, no registry).

Text: ``docs/research/next-level/prereg/eq_composite.md`` ("Exact rule, stage 1") and
``prereg/CLARIFICATIONS.md`` C5 points 14 to 17. The signal table below is the text's table; a test
parses the frozen file and compares.

Conventions: every frame is date x column with month-end dates. The value in row m is the return of
month m (close of month m-1 to close of month m). The published sorts form the portfolios at the
close they start to earn from (lag 0): all of this is an upper bound.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantdesk.validation import combo_key


@dataclass(frozen=True)
class Group:
    name: str
    jkp: tuple[tuple[str, int], ...]  # (characteristic, +1 long leg = tercile 3, -1 = tercile 1)
    osap: tuple[str, ...]             # portfolios are ordered so that decile 10 is the long side
    turnover: float                   # assumed one-way turnover a year (3.0 = 300%)


GROUPS: dict[str, Group] = {g.name: g for g in (
    Group("momentum", (("ret_12_1", 1),), ("Mom12m",), 3.0),
    Group("residual momentum", (("resff3_12_1", 1),), ("ResidualMomentum",), 3.0),
    Group("low risk", (("ivol_capm_252d", -1), ("beta_60m", -1)),
          ("IdioVol3F", "RealizedVol"), 1.0),
    Group("long-term reversal", (("ret_60_12", -1),), ("LRreversal",), 1.0),
    Group("seasonality", (("seas_1_1an", 1), ("seas_2_5an", 1)),
          ("MomSeasonShort", "MomSeason"), 10.0),
    Group("value", (("be_me", 1), ("ni_me", 1), ("ocf_me", 1), ("ebitda_mev", 1)),
          ("BM", "EP", "cfp", "EntMult"), 0.5),
    Group("profitability", (("cop_at", 1), ("gp_at", 1), ("ope_be", 1)),
          ("CBOperProf", "GP", "OperProfRD"), 0.5),
    Group("issuance and payout", (("chcsho_12m", -1), ("eqnpo_12m", 1), ("netis_at", -1)),
          ("ShareIss1Y", "NetPayoutYield", "XFIN"), 0.5),
    Group("investment", (("at_gr1", -1), ("noa_at", -1)), ("AssetGrowth", "NOA"), 0.5),
    Group("accruals", (("oaccruals_at", -1), ("taccruals_at", -1)),
          ("Accruals", "TotalAccruals"), 0.5),
)}

PRICE_FIVE = ("momentum", "residual momentum", "low risk", "long-term reversal", "seasonality")
FUNDAMENTAL_FIVE = ("value", "profitability", "issuance and payout", "investment", "accruals")
GROUP_SETS = {"all_ten": PRICE_FIVE + FUNDAMENTAL_FIVE, "fundamental_five": FUNDAMENTAL_FIVE,
              "price_five": PRICE_FIVE}
SOURCES = ("jkp", "osap")
RESETS = ("monthly", "quarterly")

JKP_SIGNS: dict[str, int] = {name: sign for g in GROUPS.values() for name, sign in g.jkp}
OSAP_SIGNALS: tuple[str, ...] = tuple(s for g in GROUPS.values() for s in g.osap)
OSAP_LONG = ("08", "09", "10")
COST_PER_SIDE = 5e-4  # 5 bp


def signals_of(group: str, source: str) -> list[str]:
    g = GROUPS[group]
    if source == "jkp":
        return [name for name, _ in g.jkp]
    if source == "osap":
        return list(g.osap)
    raise ValueError(f"source must be one of {SOURCES}, got {source!r}")


# ------------------------------------------------------------------------------- long legs
def jkp_long_legs(ports: pd.DataFrame) -> pd.DataFrame:
    """``ports``: columns "name|pf" (pf 1, 2, 3). Long leg: tercile 3 for (+), 1 for (-).
    The returns keep the basis of the input (JKP: excess of the T-bill)."""
    return pd.DataFrame({name: ports[f"{name}|{3 if sign > 0 else 1}"]
                         for name, sign in JKP_SIGNS.items()}, index=ports.index)


def osap_long_legs(ports: pd.DataFrame) -> pd.DataFrame:
    """``ports``: columns "signal|port". Long leg: the mean of deciles 08, 09, 10. A month in which
    one of the three is missing has no long leg (NaN) for that signal."""
    return pd.DataFrame({name: ports[[f"{name}|{p}" for p in OSAP_LONG]].mean(axis=1,
                                                                              skipna=False)
                         for name in OSAP_SIGNALS}, index=ports.index)


def long_short_legs(factors: pd.DataFrame, country: str) -> pd.DataFrame:
    """Replication: the country's JKP factors (columns "location|name"), already signed as
    published; no further sign is applied."""
    return pd.DataFrame({name: factors[f"{country}|{name}"] if f"{country}|{name}" in factors
                         else np.nan for name in JKP_SIGNS}, index=factors.index)


def missing_country_signals(factors: pd.DataFrame, countries: tuple[str, ...]) -> list[dict]:
    """Replication: every (month, country, signal) without a value."""
    return [{"date": day.strftime("%Y-%m-%d"), "country": c, "signal": name}
            for c in countries for name, column in long_short_legs(factors, c).items()
            for day in column.index[column.isna()]]


# ------------------------------------------------------------------------------- composite
def group_returns(legs: pd.DataFrame, groups: tuple[str, ...], source: str) -> pd.DataFrame:
    """Each group: the equal mean of its signals that have a value that month (NaN if none)."""
    return pd.DataFrame({g: legs[signals_of(g, source)].mean(axis=1, skipna=True)
                         for g in groups}, index=legs.index)


def missing_signals(legs: pd.DataFrame, groups: tuple[str, ...], source: str) -> list[dict]:
    """Every (month, signal) that was left out of its group's mean."""
    out = []
    for g in groups:
        for name in signals_of(g, source):
            for day in legs.index[legs[name].isna()]:
                out.append({"date": day.strftime("%Y-%m-%d"), "group": g, "signal": name})
    return out


def combine(returns: pd.DataFrame, reset: str) -> tuple[pd.Series, pd.DataFrame]:
    """``(composite, weights)`` from the group returns (date x group).

    The composite of month m is the sum of weight x group return; the weights of month m use
    returns up to month m-1 only. ``monthly``: equal weights every month. ``quarterly``: equal
    weights in the first month after each end of March, June, September and December, then the
    group sub-accounts drift with 1 + their return. A group without a value in a month gets no
    weight that month and its sub-account moves with the composite (its share is kept).
    ``returns`` must be on a total (or long-short) basis: they are what drifts.
    """
    if reset not in RESETS:
        raise ValueError(f"reset must be one of {RESETS}, got {reset!r}")
    index = returns.index
    if not (index.is_monotonic_increasing and index.is_unique):
        raise ValueError("dates must be sorted and unique")
    values = returns.to_numpy(dtype=float)
    quarter = index.to_period("Q")
    n, k = values.shape
    weights, out = np.zeros((n, k)), np.full(n, np.nan)
    account = np.ones(k)
    for t in range(n):
        if reset == "monthly" or t == 0 or quarter[t] != quarter[t - 1]:
            account = np.ones(k)
        present = ~np.isnan(values[t])
        if not present.any():
            continue
        w = np.where(present, account, 0.0)
        w = w / w.sum()
        weights[t] = w
        out[t] = w[present] @ values[t, present]
        account = account * (1.0 + np.where(present, values[t], out[t]))
    return (pd.Series(out, index=index, name="composite"),
            pd.DataFrame(weights, index=index, columns=returns.columns))


def turnover(groups: tuple[str, ...]) -> float:
    """Mean assumed one-way turnover a year of the groups in the set."""
    return float(np.mean([GROUPS[g].turnover for g in groups]))


def monthly_cost(groups: tuple[str, ...]) -> float:
    """Mean turnover x 2 sides x 5 bp / 12."""
    return turnover(groups) * 2 * COST_PER_SIDE / 12


# ------------------------------------------------------------------------------- the grid
def us_cells(cells: list[dict], legs: dict[str, pd.DataFrame], markets: dict[str, pd.Series]):
    """Every cell {groups, source, reset} of the US test.

    ``legs[source]``: long legs on a **total** return basis; ``markets[source]``: the market of the
    same source, total return, on the same dates. Returns ``(frames, weights, missing)``: frames
    holds "composite", "market", "active" (composite minus market, gross) and "cost", each
    date x combo_key(cell); weights and missing are per combo_key.
    """
    frames = {name: {} for name in ("composite", "market", "active", "cost")}
    weights, missing = {}, {}
    for cell in cells:
        key, source = combo_key(cell), cell["source"]
        groups = GROUP_SETS[cell["groups"]]
        market = markets[source]
        if not market.index.equals(legs[source].index):
            raise ValueError(f"{source}: market and long legs are on different dates")
        comp, w = combine(group_returns(legs[source], groups, source), cell["reset"])
        frames["composite"][key] = comp
        frames["market"][key] = market
        frames["active"][key] = comp - market
        frames["cost"][key] = pd.Series(monthly_cost(groups), index=comp.index)
        weights[key] = w
        missing[key] = missing_signals(legs[source], groups, source)
    return {k: pd.DataFrame(v) for k, v in frames.items()}, weights, missing


def pooled_long_short(cells: list[dict], factors: pd.DataFrame, countries: tuple[str, ...]):
    """Replication: per cell {groups, reset} each country's long-short composite, gross, then the
    equal average over the countries that have one that month.

    Returns ``(pooled, by_country, counts)``: pooled date x combo_key; by_country[key] date x
    country; counts date x (countries with a composite of all_ten's groups, signals available in
    all countries together).
    """
    legs = {c: long_short_legs(factors, c) for c in countries}
    pooled, by_country = {}, {}
    for cell in cells:
        key, groups = combo_key(cell), GROUP_SETS[cell["groups"]]
        frame = pd.DataFrame({c: combine(group_returns(legs[c], groups, "jkp"), cell["reset"])[0]
                              for c in countries}, index=factors.index)
        by_country[key] = frame
        pooled[key] = frame.mean(axis=1, skipna=True)
    signals = {c: legs[c].notna().sum(axis=1) for c in countries}
    counts = pd.DataFrame({f"signals_{c}": signals[c] for c in countries}, index=factors.index)
    counts["countries"] = sum((signals[c] > 0).astype(int) for c in countries)
    return pd.DataFrame(pooled), by_country, counts
