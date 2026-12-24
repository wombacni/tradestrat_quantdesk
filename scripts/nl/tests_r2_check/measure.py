"""Where rule R2 changed a series of the joined S&P 500 panel, what ``us_panel`` says about those
days, and what the six tests that used R2 had on. Reads saved results; runs no strategy and prints
dates, tickers, shares and single-day moves only.

    QUANTDESK_STORE=... python scripts/nl/tests_r2_check/measure.py
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT / "scripts"), str(ROOT)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from tests_ndx_leaders import stock_join  # noqa: E402

from quantdesk import us_panel  # noqa: E402
from tests_r2_check import classify as cl  # noqa: E402

END = "2026-12-11"
BOOKS = {   # test: headline books (their mean), other stored books
    "learned_weights_v2": (["prior_60", "prior_240", "prior_960"],
                           ["composite", "mom", "equal_weight"]),
    "path_shape": (["prior_60", "prior_240", "prior_960"],
                   ["linear", "store", "mom", "equal_weight"]),
    "trend_factor": (["ridge", "smoothed_ols"], ["mom", "equal_weight"]),
    "slope_rank": (["rule"], ["no_filter", "plain", "equal"]),
}


def panels() -> dict:
    """Per test the fetched data with R2 and, as ``raw``, the prices without it."""
    from tests_ath_trend import data as ath
    from tests_path_shape import data as ps
    from tests_reversal_lowturn import data as rl
    from tests_slope_rank import data as sl
    from tests_trend_factor import data as tf

    v2 = ps.v2
    join, cache = stock_join.joined_panel, {}

    def once(index, end, **kw):
        key = (index, str(end), repr(sorted(kw.items())))
        if key not in cache:
            cache[key] = join(index, end, **kw)
        return cache[key]

    stock_join.joined_panel = once
    rule_r2, out = v2.apply_r2, {}
    for name, fetch in [("learned_weights_v2", v2.fetch), ("ath_trend", ath.fetch),
                        ("path_shape", ps.fetch), ("reversal_lowturn", rl.fetch),
                        ("slope_rank", sl.fetch_sp500), ("trend_factor", tf.fetch)]:
        data = fetch(None, END)
        v2.apply_r2 = lambda prices, dollar, jumps: (prices.copy(), [])
        data["raw"] = fetch(None, END)["prices"]
        v2.apply_r2 = rule_r2
        out[name] = data
    stock_join.joined_panel = join
    return out


def returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices / prices.shift() - 1


def changed_days(data: dict) -> pd.DataFrame:
    adj, raw = returns(data["prices"]), returns(data["raw"])
    diff = (adj - raw).abs() > 1e-9
    member = data["extra"]["member"]
    rows = [{"column": c, "date": d, "adjusted": adj.at[d, c], "unadjusted": raw.at[d, c],
             "member": bool(member.at[d, c]) if c in member else False}
            for c in adj.columns[diff.any()] for d in adj.index[diff[c]]]
    out = pd.DataFrame(rows)
    out["factor"] = (1 + out["adjusted"]) / (1 + out["unadjusted"])
    return out.sort_values(["date", "column"], ignore_index=True)


def panel_view(days: pd.DataFrame) -> pd.DataFrame:
    folder = us_panel.folder()
    have = set(pq.read_schema(folder / "price.parquet").names)
    decided = pd.read_parquet(folder / "decisions.parquet")
    out = []
    for row in days.itertuples():
        label = row.column.split(".dl")[0]
        value, suspect = np.nan, False
        if label in have and row.date >= cl.PANEL_FROM:
            close, marked = (pq.read_table(folder / f"{f}.parquet", columns=[label, "date"])
                             .to_pandas()[label] for f in ("close", "suspect"))
            at = close.index.get_loc(row.date)
            value = close.iloc[at] / close.iloc[at - 1] - 1
            suspect = marked.iloc[at] > 0
        why = decided.loc[(decided["label"] == label) & (decided["date"] == row.date), "why"]
        out.append({"column": row.column, "date": row.date, "panel": value, "suspect": suspect,
                    "decision": ",".join(why),
                    "class": cl.classify(row.date, row.unadjusted, row.adjusted, value)})
    return pd.DataFrame(out)


def stored(test: str, phase: str, book: str) -> pd.DataFrame:
    folder = us_panel.store.root() / "nl_results" / test
    return pd.read_parquet(folder / f"{phase}_{book}_held.parquet")


def held_books(data: dict, wrong: pd.DataFrame) -> pd.DataFrame:
    out = []
    for test, (head, others) in BOOKS.items():
        adj = returns(data[test]["prices"])
        for phase in ("dev", "locked"):
            tables = {b: stored(test, phase, b).fillna(0.0) for b in head + others}
            mean = sum(tables[b].reindex(columns=tables[head[0]].columns, fill_value=0.0)
                       for b in head) / len(head)
            for book, held in {"headline": mean, **{b: tables[b] for b in others}}.items():
                for row in wrong.itertuples():
                    # 2014 days are out of reach of every look-back by 2019
                    if row.date > held.index[-1] or (phase == "locked"
                                                      and row.date < held.index[0]):
                        continue
                    own = held[row.column] if row.column in held else pd.Series(dtype=float)
                    weight, gap = cl.on_the_day(own, row.date, row.adjusted, row.true)
                    n, later = cl.afterwards(own, adj[row.column], row.date) \
                        if len(own) else (0, 0.0)
                    out.append({"test": test, "phase": phase, "book": book,
                                "column": row.column, "date": row.date, "weight": weight,
                                "points": 100 * gap, "sessions_after": n,
                                "points_after": 100 * later,
                                "years": len(held) / 252})
    return pd.DataFrame(out)


def ath_books(data: dict, wrong: pd.DataFrame) -> None:
    """ath_trend stores trades: weight at entry 1/40, then grown with the price over the account."""
    folder = us_panel.store.root() / "nl_results" / "ath_trend"
    prices = data["ath_trend"]["prices"]
    for phase in ("dev", "locked"):
        trades = pd.read_parquet(folder / f"{phase}_cells_trades.parquet")
        daily = pd.read_parquet(folder / f"{phase}_cells_daily.parquet")
        for row in wrong.itertuples():
            if not daily.index[0] <= row.date <= daily.index[-1]:
                continue
            for cell, own in trades[trades["symbol"] == row.column].groupby("cell"):
                nav = (1 + daily[(cell, "net")]).cumprod()
                for t in own.itertuples():
                    entry, leave = pd.Timestamp(t.entry_date), pd.Timestamp(t.exit_date)
                    live = daily.index[(daily.index > entry) & (daily.index <= leave)]
                    before = prices[row.column].shift().reindex(live) / t.entry_price
                    weight = before / (nav.shift().reindex(live) / nav.at[entry]) / 40
                    ret = returns(prices[[row.column]])[row.column].reindex(live)
                    print(f"  ath {phase} {cell} {row.column} {row.date.date()}: trade "
                          f"{entry.date()} to {leave.date()}, on the day "
                          f"{'yes' if row.date in live else 'no'}, points after "
                          f"{100 * float((weight * ret)[live > row.date].sum()):+.2f}")


def turnover_ranks(data: dict, wrong: pd.DataFrame) -> None:
    """reversal_lowturn stores no holdings: where the name's turnover stood at the month ends
    around each day (its books come only from the quiet fifth or two fifths). No selection by the
    reversal signal and no return is computed."""
    from tests_reversal_lowturn import rule

    market = rule.market_of(rule_panel(data["reversal_lowturn"]))
    daily = {p: pd.read_parquet(us_panel.store.root() / "nl_results" / "reversal_lowturn"
                                / f"{p}_low_daily.parquet") for p in ("dev", "locked")}
    for row in wrong.itertuples():
        if row.date < pd.Timestamp("2010-12-31"):
            continue
        j = list(market.names).index(row.column)
        ends = [t for t in market.decisions
                if -40 <= (market.days[t] - row.date).days <= 130]
        for t in ends:
            cross = rule.cross_section(market, t)
            at = np.flatnonzero(cross.cols == j)
            where = f"{(cross.to < cross.to[at[0]]).mean():.2f}" if len(at) else "not in universe"
            day = market.days[t + 1] if t + 1 < len(market.days) else market.days[t]
            frame = daily["locked" if day.year >= 2019 else "dev"]
            n = {c: frame.loc[day:, (c, "n_pos")].iloc[1:2].tolist()
                 for c in ("cut_0.2", "cut_0.4")}
            print(f"  turnover {row.column} {market.days[t].date()} universe {len(cross.cols)} "
                  f"share of names with lower turnover {where} baseline names {n}")


def rule_panel(data: dict):
    from types import SimpleNamespace

    return SimpleNamespace(prices=data["prices"], extra=data["extra"])


def main() -> None:
    data = panels()
    tables = {name: changed_days(d) for name, d in data.items()}
    days = pd.concat(tables.values()).drop_duplicates(["column", "date"]) \
        .sort_values(["date", "column"], ignore_index=True)
    view = days.merge(panel_view(days), on=["column", "date"])
    print(view.to_string(index=False))
    print("by year", view.groupby(view["date"].dt.year).size().to_dict(), "member days",
          view[view["member"]].groupby(view["date"].dt.year).size().to_dict())
    for name, t in tables.items():
        print(name, "days", len(t), "member days", int(t["member"].sum()))
    # wrong: the panel keeps the move; SBNY has no series there and is counted as wrong too
    wrong = view[view["class"].isin([cl.WRONG, cl.NO_SERIES])].copy()
    wrong["true"] = wrong["unadjusted"]
    # the set books the DISC split a day early (08-06): that day is wrong by the split ratio
    early = []
    for name in ("DISCA.dl", "DISCK.dl"):
        adj = returns(data["learned_weights_v2"]["prices"])[name]
        value = adj.at[pd.Timestamp("2014-08-06")]
        early.append({"column": name, "date": pd.Timestamp("2014-08-06"), "adjusted": value,
                      "true": (1 + value) / 2 - 1})
        print(name, "2014-08-06 adjusted", round(float(value), 4))
    wrong = pd.concat([wrong, pd.DataFrame(early)], ignore_index=True)
    books = held_books(data, wrong)
    hit = books[(books["weight"] != 0) | (books["sessions_after"] > 0)]
    print(hit.drop(columns="years").to_string(index=False))
    total = books.groupby(["test", "phase", "book"])[["points", "points_after"]].sum()
    total["years"] = books.groupby(["test", "phase", "book"])["years"].first()
    print(total.to_string())
    ath_books(data, wrong)
    turnover_ranks(data, wrong)
    for name in ("MRO.dl", "WPX.dl", "CHK.dl", "SBNY.dl", "DISCA.dl", "DISCK.dl"):
        flag = data["learned_weights_v2"]["extra"]["member"][name]
        on = flag[flag].index
        print(name, "member", (on[0].date(), on[-1].date()) if len(on) else "never")


if __name__ == "__main__":
    main()
