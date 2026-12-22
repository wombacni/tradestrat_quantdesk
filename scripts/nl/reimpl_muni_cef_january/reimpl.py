"""Second, independent implementation of the pre-registration ``muni_cef_january`` (team T1).

Written from the text alone: ``prereg/muni_cef_january.md`` with its rulings, clarifications C1,
C3 and C9, and the path formulas in ``bench/DESIGN.md`` ("Conventions (all modules)", financing
spread 2.5% by amendment A1). No developer code and no bench engine was read.

Development period only: results 2007-12-03 to 2019-06-28 (Januaries 2008 to 2019). Data from
November 2006 on serve as history. Everything is cut at 2019-06-28 right after loading.

Run: ``python scripts/nl/reimpl_muni_cef_january/reimpl.py`` (writes ``out/`` beside this file).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts" / "nl" / "data"))

from loaders_muni_cef import PRIMARY, load_muni_cef  # noqa: E402

from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

STORE = Path("data/store")
OUT = HERE / "out"

HISTORY_START = pd.Timestamp("2006-11-01")
DEV_START = pd.Timestamp("2007-12-03")
DEV_END = pd.Timestamp("2019-06-28")
JANUARIES = tuple(range(2008, 2020))

HEDGE = "MUB"
SELECTIONS = ("all", "ytd_losers")
ENTRIES = {"last_session": 0, "fifth_last": 4}  # sessions before tau(December)
HEDGES = (0.0, 1.0)

COST_BPS = 15.0  # per side, funds and MUB
BORROW_BPS = 50.0  # a year, on the short
FINANCING_SPREAD = 0.025  # a year, over the T-bill, on long weight above 1 (amendment A1)
PPY = 252

MIN_RETURNS = 250
MIN_RAW_CLOSE = 5.0
MIN_DOLLAR_VOLUME = 500_000.0
VOLUME_WINDOW = 60


# ------------------------------------------------------------------------------ data
def load_data() -> tuple[dict[str, pd.DataFrame], pd.Series]:
    """Panels (close, close_raw, volume) of the primary funds and MUB, and the daily T-bill."""
    columns = [*PRIMARY, HEDGE]
    panels = {}
    for field in ("close", "close_raw", "volume"):
        panel, _ = load_muni_cef(field, store_root=STORE)
        panels[field] = panel.loc[HISTORY_START:DEV_END, columns]  # cut right after loading
    spy = pd.read_parquet(STORE / "daily" / "SPY.parquet", columns=["close"])["close"]
    spy.index = pd.DatetimeIndex(spy.index)
    sessions = spy.sort_index().loc[HISTORY_START:DEV_END].dropna().index
    for field, panel in panels.items():
        extra = panel.dropna(how="all").index.difference(sessions)
        if len(extra):
            raise ValueError(f"{field}: {len(extra)} dates that are no SPY session")
        panels[field] = panel.reindex(sessions)
    rates = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"], index_col="date")
    rf = tbill_daily(rates["dtb3"].loc[:DEV_END], sessions)
    return panels, rf


# ------------------------------------------------------------------------------ rule
def month_end(sessions: pd.DatetimeIndex, year: int, month: int) -> pd.Timestamp:
    """tau(month): the last session of the calendar month."""
    return sessions[(sessions.year == year) & (sessions.month == month)][-1]


def window_dates(sessions: pd.DatetimeIndex, year: int, offset: int) -> dict[str, pd.Timestamp]:
    """Dates for January ``year``: fill in, last signal day, fill out, base of the price return."""
    i_in = sessions.get_loc(month_end(sessions, year - 1, 12)) - offset
    return {
        "f_in": sessions[i_in],
        "signal": sessions[i_in - 1],
        "f_out": month_end(sessions, year, 1),
        "base": sessions[sessions.year == year - 2][-1],
    }


def eligibility(close: pd.DataFrame, close_raw: pd.DataFrame, volume: pd.DataFrame,
                signal: pd.Timestamp) -> pd.DataFrame:
    """Per fund: the three eligibility figures at ``signal`` (= F_in - 1) and the verdict."""
    close, close_raw, volume = (x.loc[:signal] for x in (close, close_raw, volume))
    n_returns = close.pct_change(fill_method=None).notna().sum()
    raw = close_raw.iloc[-1]
    dollar = (close_raw * volume).tail(VOLUME_WINDOW).median()
    table = pd.DataFrame({"n_returns": n_returns, "raw_close": raw, "dollar_volume": dollar})
    table["eligible"] = ((n_returns >= MIN_RETURNS) & (raw >= MIN_RAW_CLOSE)
                         & (dollar >= MIN_DOLLAR_VOLUME))
    return table


def select_names(eligible: list[str], close_raw: pd.DataFrame, signal: pd.Timestamp,
                 base: pd.Timestamp, selection: str, n_with_base: bool = False) -> list[str]:
    """``all``: every eligible fund. ``ytd_losers``: the floor(n/2) lowest price returns since
    ``base``; funds without a base price are left out; ties by ticker.

    n is the number of eligible funds (``n_with_base=True``: only those with a base price)."""
    eligible = sorted(eligible)
    if selection == "all":
        return eligible
    if selection != "ytd_losers":
        raise ValueError(selection)
    ytd = (close_raw.loc[signal, eligible] / close_raw.loc[base, eligible] - 1.0).dropna()
    k = (len(ytd) if n_with_base else len(eligible)) // 2
    ranked = sorted(ytd.index, key=lambda name: (ytd[name], name))
    return sorted(ranked[:k])


def target_vector(columns: pd.Index, names: list[str], hedge: float) -> np.ndarray:
    """Weights at entry: 1/len(names) each, short MUB ``hedge``; nothing selected = all cash."""
    target = np.zeros(len(columns))
    if not names:
        return target
    target[columns.get_indexer(names)] = 1.0 / len(names)
    target[columns.get_loc(HEDGE)] = -hedge
    return target


# ------------------------------------------------------------------------------ path
def simulate(returns: pd.DataFrame, rf: pd.Series, orders: dict[pd.Timestamp, np.ndarray],
             cost_bps: float = COST_BPS) -> pd.DataFrame:
    """Daily path by the formulas of ``bench/DESIGN.md``. ``orders``: fill date -> target weights,
    filled at that close. Weights drift between fills."""
    values = returns.to_numpy(dtype=float)
    bills = rf.reindex(returns.index).to_numpy(dtype=float)
    weights = np.zeros(values.shape[1])
    rows = []
    for i, date in enumerate(returns.index):
        r = values[i]
        if np.any((weights != 0.0) & np.isnan(r)):
            raise ValueError(f"held instrument without a return on {date.date()}")
        r = np.nan_to_num(r)
        long = weights[weights > 0].sum()
        short = -weights[weights < 0].sum()
        cash_income = max(0.0, 1.0 - long) * bills[i]
        financing = max(0.0, long - 1.0) * (bills[i] + FINANCING_SPREAD / PPY)
        borrow = short * BORROW_BPS / 1e4 / PPY
        pre = float(weights @ r) + cash_income - financing - borrow
        weights = weights * (1.0 + r) / (1.0 + pre)
        cost = 0.0
        if date in orders:
            cost = float(np.abs(orders[date] - weights).sum()) * cost_bps / 1e4
            weights = orders[date].copy()
        net = (1.0 + pre) * (1.0 - cost) - 1.0
        net_2x = (1.0 + pre) * (1.0 - 2.0 * cost) - 1.0
        rows.append((net, net_2x, cost, borrow, financing, long, short))
    cols = ["net", "net_2x", "cost", "borrow", "financing", "long", "short"]
    return pd.DataFrame(rows, index=returns.index, columns=cols)


# ------------------------------------------------------------------------------ statistics
def sharpe(excess: pd.Series) -> float:
    return float(excess.mean() / excess.std(ddof=1) * np.sqrt(PPY))


def mean_t(x: pd.Series) -> tuple[float, float]:
    return float(x.mean()), float(x.mean() / (x.std(ddof=1) / np.sqrt(len(x))))


def window_excess(net: pd.Series, rf: pd.Series, start: pd.Timestamp,
                  end: pd.Timestamp) -> float:
    """Compounded net return above the compounded T-bill, days ``start`` to ``end`` inclusive."""
    return float(np.prod(1.0 + net.loc[start:end]) - np.prod(1.0 + rf.loc[start:end]))


# ------------------------------------------------------------------------------ run
def cell_name(selection: str, entry: str, hedge: float) -> str:
    return f"{selection}__{entry}__h{int(hedge)}"


def run(panels: dict[str, pd.DataFrame], rf: pd.Series, n_with_base: bool = False
        ) -> tuple[dict[str, pd.DataFrame], pd.DataFrame]:
    """All 8 cells on the development period. Returns the daily paths and the selections."""
    close, close_raw, volume = panels["close"], panels["close_raw"], panels["volume"]
    sessions = close.index
    funds = [c for c in close.columns if c != HEDGE]
    returns = close.pct_change(fill_method=None).loc[DEV_START:DEV_END]
    bills = rf.loc[DEV_START:DEV_END]
    cells, picks = {}, []
    for selection in SELECTIONS:
        for entry, offset in ENTRIES.items():
            plan = []
            for year in JANUARIES:
                d = window_dates(sessions, year, offset)
                table = eligibility(close[funds], close_raw[funds], volume[funds], d["signal"])
                eligible = sorted(table.index[table["eligible"]])
                names = select_names(eligible, close_raw, d["signal"], d["base"], selection,
                                     n_with_base)
                plan.append((d, names))
                picks.append({
                    "january": year, "entry": entry, "selection": selection,
                    "f_in": d["f_in"].date(), "f_out": d["f_out"].date(),
                    "signal": d["signal"].date(), "base": d["base"].date(),
                    "n_eligible": len(eligible), "n_selected": len(names),
                    "eligible": " ".join(eligible), "selected": " ".join(names),
                })
            for hedge in HEDGES:
                orders = {}
                for d, names in plan:
                    orders[d["f_in"]] = target_vector(returns.columns, names, hedge)
                    orders[d["f_out"]] = np.zeros(returns.shape[1])
                cells[cell_name(selection, entry, hedge)] = simulate(returns, bills, orders)
    order = ["january", "entry", "selection"]
    return cells, pd.DataFrame(picks).sort_values(order).reset_index(drop=True)


def average(cells: dict[str, pd.DataFrame], names: list[str]) -> pd.DataFrame:
    """Simple mean of the cells' daily returns."""
    return pd.DataFrame({col: sum(cells[n][col] for n in names) / len(names)
                         for col in ("net", "net_2x")})


def daily_table(series: dict[str, pd.DataFrame], rf: pd.Series) -> pd.DataFrame:
    index = next(iter(series.values())).index
    bills = rf.reindex(index)
    columns = {"tbill": bills}
    for name, frame in series.items():
        columns[f"{name}__net"] = frame["net"]
        columns[f"{name}__net_2x"] = frame["net_2x"]
        columns[f"{name}__excess"] = frame["net"] - bills
        columns[f"{name}__excess_2x"] = frame["net_2x"] - bills
    out = pd.DataFrame(columns, index=index)
    out.index.name = "date"
    return out


def main() -> None:
    panels, rf = load_data()
    cells, picks = run(panels, rf)
    hedged = [n for n in cells if n.endswith("__h1")]
    series = dict(cells)
    series["average"] = average(cells, list(cells))
    series["hedged_average"] = average(cells, hedged)
    bills = rf.loc[DEV_START:DEV_END]

    OUT.mkdir(exist_ok=True)
    daily_table(series, rf).to_csv(OUT / "daily.csv", float_format="%.12g")
    keep = ["january", "entry", "selection", "f_in", "f_out", "n_eligible", "n_selected",
            "eligible", "selected"]
    picks[keep].to_csv(OUT / "selections.csv", index=False)

    print(f"sessions {len(bills)}: {bills.index[0].date()} to {bills.index[-1].date()}")
    print("\nSharpe of daily excess returns (base, double cost)")
    for name, frame in series.items():
        base, double = sharpe(frame["net"] - bills), sharpe(frame["net_2x"] - bills)
        print(f"  {name:32s} {base:8.4f} {double:8.4f}")

    print("\nHedged average, compounded net minus compounded T-bill per January")
    sessions = panels["close"].index
    rows = []
    for year in JANUARIES:
        d = window_dates(sessions, year, ENTRIES["fifth_last"])
        h = series["hedged_average"]
        rows.append({
            "january": year, "start": d["f_in"].date(), "end": d["f_out"].date(),
            "base": window_excess(h["net"], bills, d["f_in"], d["f_out"]),
            "double": window_excess(h["net_2x"], bills, d["f_in"], d["f_out"]),
            "compounded_excess": float(np.prod(
                1.0 + (h["net"] - bills).loc[d["f_in"]:d["f_out"]]) - 1.0),
        })
    table = pd.DataFrame(rows).set_index("january")
    print(table.to_string(float_format=lambda x: f"{x: .6f}"))
    for column in ("base", "double", "compounded_excess"):
        mean, t = mean_t(table[column])
        print(f"  {column}: mean {mean:.6f}  t {t:.4f}")

    print("\nEligible and selected per January")
    counts = picks.pivot_table(index="january", columns=["entry", "selection"],
                               values=["n_eligible", "n_selected"], aggfunc="first")
    print(counts.to_string())


if __name__ == "__main__":
    main()
