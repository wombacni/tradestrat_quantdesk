"""The replication set ``large_stocks_five_countries`` of ndx_leaders, for the one read.

The panel is that of ``data.fetch_intl`` through ``guard.replication_panel``; the developer runs
this on made-up data only. Per country, on its own sessions and in local currency:

* a hole of more than 20 sessions starts a new series (a new instrument ``...#2``), so that no
  score looks across it and a position held into it ends there. What that position earns on its
  first day without a price comes from ``holes.csv`` by class (failure -100%, unknown -30%, the
  others 0); a hole the list lacks is taken as unknown and named in the output;
* eligible: member on d with a close on d, 505 closes in the last 510 sessions, at most 10% of
  the last 60 sessions without volume, a score; no price floor;
* the score is taken against the equal-weight basket of the index's members (mean daily return
  of yesterday's members), the lists have the sizes of ``config/research/ndx_leaders.yaml``
  (10/25, 6/15, 4/10);
* that d is the last session of a month comes from the country's own calendar in the data set
  (exchange holidays are planned ahead); after the last day of the data: the next weekday;
* 10 bp a side; cash at the country's call money rate.

The five books are pooled as the mean of their daily returns on the union of the calendars; a
market that is closed counts 0 that day, its cash included. Books: the board on sessions 1, 6,
11, 16 and its two forms, plain momentum the same, the equal weight of the eligible names.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from bench import engine, stats

from . import data, report, rule

INTL = data.INTL
LINEAR = ("pre", "gross", "net", "net_2x", "rf", "exposure", "cost", "turnover", "n_pos")
SUBPERIODS = ("2009-01-01", "2019-01-01")        # 2008 was read by no test; then two halves


@dataclass
class Country:
    code: str
    market: rule.Market
    prices: pd.DataFrame          # the country's sessions x pieces
    cash: np.ndarray
    delisting: dict
    ends: pd.DataFrame            # pieces that end before the data do, with their class
    start: int                    # first evaluation row
    end: int


def cut_pieces(close: pd.DataFrame, member: pd.DataFrame, volume: pd.DataFrame, hole: int
               ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, list[dict]]:
    """``close`` (sessions x tickers) cut at every hole of more than ``hole`` sessions. Returns
    (close, member, volume) on the pieces ``ticker``, ``ticker#2``, ... and one row per piece
    that ends before the last session: piece, ticker, last_bar, first_bar (NaT: it never comes
    back)."""
    values = close.to_numpy(dtype=float)
    flags = member.reindex(index=close.index, columns=close.columns).to_numpy(dtype=bool)
    traded = volume.reindex(index=close.index, columns=close.columns).to_numpy(dtype=float)
    last_row = len(close) - 1
    pieces, names, ended = [], [], []
    for j, name in enumerate(close.columns):
        rows = np.flatnonzero(np.isfinite(values[:, j]))
        if not len(rows):
            continue
        gaps = np.flatnonzero(np.diff(rows) - 1 > hole)
        starts = np.r_[rows[:1], rows[gaps + 1]]
        stops = np.r_[rows[gaps], rows[-1:]]
        for k, (first, stop) in enumerate(zip(starts, stops, strict=True)):
            label = name if k == 0 else f"{name}#{k + 1}"
            pieces.append((j, first, stop))
            names.append(label)
            again = close.index[starts[k + 1]] if k < len(starts) - 1 else pd.NaT
            if stop < last_row:
                ended.append({"piece": label, "ticker": name.split(data.SEP, 1)[-1],
                              "last_bar": close.index[stop], "first_bar": again,
                              "sessions_to_end": int(last_row - stop)})

    def cut(source: np.ndarray, fill, kind) -> pd.DataFrame:
        out = np.full((len(close), len(pieces)), fill, dtype=kind)
        for k, (j, first, stop) in enumerate(pieces):
            out[first : stop + 1, k] = source[first : stop + 1, j]
        return pd.DataFrame(out, index=close.index, columns=names)

    return cut(values, np.nan, float), cut(flags, False, bool), cut(traded, np.nan, float), ended


def hole_returns(ended: list[dict], listed: pd.DataFrame, hole: int) -> tuple[dict, pd.DataFrame]:
    """The return of a position on the first day after each piece that ends: by the class of
    ``holes.csv``. A piece that stops within ``hole`` sessions of the end of the data and is not
    listed is a gap, not an end (the engine carries the position)."""
    table = {(r["ticker"], r["last_bar"]): r for r in listed.to_dict("records")}
    returns, rows = {}, []
    for one in ended:
        row = table.get((one["ticker"], one["last_bar"]))
        if row is None and pd.isna(one["first_bar"]) and one["sessions_to_end"] <= hole:
            continue
        kind = row["class"] if row is not None else "unknown"
        returns[one["piece"]] = float(INTL["hole_returns"][kind])
        rows.append({**one, "class": kind, "listed": row is not None})
    return returns, pd.DataFrame(rows, columns=["piece", "ticker", "last_bar", "first_bar",
                                                "sessions_to_end", "class", "listed"])


def country_of(panel, code: str) -> Country:
    """One country on its own sessions, holes cut, as a market for the rule."""
    extra = panel.extra
    names = [n for n, c in extra["country"].items() if c == code and n in panel.prices.columns]
    open_days = extra["calendar"][code].reindex(panel.prices.index).fillna(False).astype(bool)
    sessions = panel.prices.index[open_days.to_numpy()]
    close, member, volume, ended = cut_pieces(
        panel.prices.loc[sessions, names], extra["member"].reindex(sessions),
        extra["volume"].reindex(sessions), int(INTL["hole_sessions"]))
    listed = extra["holes"]
    returns, ends = hole_returns(ended, listed[listed["country"] == code],
                                 int(INTL["hole_sessions"]))
    market = rule.make_market(close, member, bench=None,
                              next_session=rule.calendar_next(sessions), volume=volume,
                              zero_volume=INTL["zero_volume"])
    start = int(sessions.searchsorted(panel.eval_start))
    end = int(sessions.searchsorted(panel.eval_end, side="right")) - 1
    cash = extra["cash"][code].reindex(sessions).to_numpy(dtype=float)
    if np.isnan(cash[start : end + 1]).any():
        raise ValueError(f"{code}: no cash rate on an evaluation day")
    return Country(code, market, close, np.nan_to_num(cash),
                   {"*": float(INTL["hole_returns"]["unknown"]), **returns}, ends, start, end)


def country_books(country: Country, first_fill) -> tuple[dict, dict]:
    """``({path: daily frame}, {path: engine log})`` of one country: ``board_<session>``,
    ``plain_<session>`` and ``equal``."""
    size = INTL["countries"][country.code]
    m = country.market
    frames, labels = [], []
    for kind in ("board", "plain"):
        for s in report.SESSIONS:
            weights, _ = rule.book(m, s, first_fill, kind=kind, n=int(size["held"]),
                                   watch=int(size["watch"]))
            frames.append(weights)
            labels.append(f"{kind}_{s}")
    frames.append(rule.equal_weights(m, first_fill))
    labels.append("equal")
    days, _, cols, _, _, logs = engine.simulate_cells(
        country.prices, country.cash, frames, engine.Costs(bps=float(INTL["cost_bps"])),
        cash="tbill", lag=1, missing="hold", delisting=country.delisting, start=country.start,
        end=country.end, ppy=252)
    daily = {label: pd.DataFrame(engine.finish_columns({n: a[:, k] for n, a in cols.items()}),
                                 index=days) for k, label in enumerate(labels)}
    return daily, dict(zip(labels, logs, strict=True))


def mean_of(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Equal sub-accounts: the mean of the daily columns."""
    return sum(frames) / len(frames)


def with_forms(paths: dict) -> dict:
    """Add the two forms and their mean for the board and for plain momentum."""
    out = dict(paths)
    for kind in ("board", "plain"):
        four = mean_of([paths[f"{kind}_{s}"] for s in report.SESSIONS])
        out[f"{kind}_single_date"] = paths[f"{kind}_{report.SESSIONS[0]}"]
        out[f"{kind}_four_tranche"] = four
        out[kind] = mean_of([out[f"{kind}_single_date"], four])
    return out


def pool(parts: list[pd.DataFrame], days: pd.DatetimeIndex) -> pd.DataFrame:
    """The mean of the countries' daily columns on ``days``; a closed market counts 0."""
    full = [p.reindex(days)[list(LINEAR)].fillna(0.0) for p in parts]
    frame = sum(full) / len(full)
    frame["excess"] = frame["net"] - frame["rf"]
    frame["excess_2x"] = frame["net_2x"] - frame["rf"]
    return frame


def run(panel, *, team: str = "reader") -> dict:
    """Everything of the set: ``{"pooled": {path: daily}, "countries": {code: {path: daily}},
    "ends", "closed"}``; a real panel writes one registry row per pooled path."""
    first_fill = INTL["first_fill"]
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    per_country, ends, closed = {}, [], []
    for code in INTL["countries"]:
        country = country_of(panel, code)
        daily, logs = country_books(country, first_fill)
        per_country[code] = with_forms(daily)
        ends.append(country.ends.assign(country=code))
        closed += [{"country": code, "path": path, **item}
                   for path, log in logs.items() for item in log.get("delistings", [])]
    names = list(next(iter(per_country.values())))
    pooled = {name: pool([per_country[c][name] for c in per_country], days) for name in names}
    out = {"pooled": pooled, "countries": per_country,
           "ends": pd.concat(ends, ignore_index=True), "closed": closed}
    _register(panel, pooled, team)
    return out


def _register(panel, pooled: dict, team: str) -> None:
    """One registry row per pooled path (nothing on made-up panels)."""
    grid = {"grid": {"form": [c["form"] for c in report.FORM_CELLS]}}
    items = []
    for kind, hypothesis in (("board", "H1"), ("plain", "C3_plain")):
        more = {} if kind == "board" else {"book": "plain_12_1"}
        for s in report.SESSIONS:
            form = "single_date" if s == 1 else "four_tranche"
            items.append((f"{kind}_{s}", hypothesis, {"form": form, "fill_session": s, **more}))
        items.append((f"{kind}_four_tranche", hypothesis, {"form": "four_tranche", **more}))
        items.append((kind, hypothesis, {**grid, **more}))
    items.append(("equal", "C5_equal_weight", {**grid, "book": "equal_weight"}))
    for name, hypothesis, params in items:
        info = engine.RunInfo(team=team, candidate=report.CANDIDATE, hypothesis_id=hypothesis,
                              purpose="replication", params=params)
        if engine.check_run(panel, info, True):
            x = pooled[name]["excess"]
            engine.register_run(info, panel.dataset, x.index, x.to_numpy(), 252,
                                "five countries, pooled")


def statistics(out: dict) -> dict:
    """The numbers of the set: the pooled headline, its forms, plain momentum and the equal
    weight; what counts for criterion 6; turnover; each country; the sub-periods."""
    pooled = out["pooled"]
    head, plain, equal = pooled["board"], pooled["plain"], pooled["equal"]
    numbers: dict = {"set": "large_stocks_five_countries",
                     "window": [head.index[0], head.index[-1]], "n": len(head), "errors": []}
    block = report.attempt
    block(numbers, "headline", lambda: report.path_block(head, 252))
    block(numbers, "forms", lambda: {f: report.path_block(pooled[f"board_{f}"], 252)
                                     for f in ("single_date", "four_tranche")})
    block(numbers, "plain", lambda: report.path_block(plain, 252))
    block(numbers, "equal", lambda: report.path_block(equal, 252))
    block(numbers, "headline_against_plain",
          lambda: report.versus(head, plain, "plain_12_1", 252))
    block(numbers, "headline_against_equal", lambda: report.versus(head, equal, "equal", 252))

    def criterion_6():
        own = stats.mean_t(head["excess"], ppy=252)
        against = stats.mean_t(head["net"] - equal["net"], ppy=252)
        return {"t_net_excess": own["t"], "mean_excess_a_year": own["mean_ann"],
                "t_net_minus_equal_weight": against["t"],
                "mean_minus_equal_weight_a_year": against["mean_ann"],
                "counts": bool(own["t"] >= 1.5 and against["t"] >= 1.5),
                "note": "survivors only; both t of 1.5 are needed (pre-registration)"}
    block(numbers, "criterion_6", criterion_6)
    block(numbers, "turnover", lambda: {
        "board": float(head["turnover"].mean() * 252),
        "plain": float(plain["turnover"].mean() * 252),
        "falsifier_turnover_not_lower": bool(not head["turnover"].mean()
                                             < plain["turnover"].mean())})
    block(numbers, "tranches", lambda: {
        kind: {str(s): {"sharpe": stats.sharpe(pooled[f"{kind}_{s}"]["excess"], 252)["sharpe"],
                        "cagr": report.cagr(pooled[f"{kind}_{s}"]["net"], 252)}
               for s in report.SESSIONS} for kind in ("board", "plain")})

    def by_country():
        table = {}
        for code, paths in out["countries"].items():
            table[code] = {name: {"sharpe": stats.sharpe(paths[name]["excess"], 252)["sharpe"],
                                  "cagr": report.cagr(paths[name]["net"], 252),
                                  "turnover_a_year": float(paths[name]["turnover"].mean() * 252)}
                           for name in ("board", "plain", "equal")}
        return table
    block(numbers, "countries", by_country)
    cuts = [b for b in SUBPERIODS if head.index[0] < pd.Timestamp(b) <= head.index[-1]]
    block(numbers, "subperiods", lambda: {
        name: stats.subperiod_table(d["excess"], boundaries=cuts, ppy=252)
        for name, d in (("headline", head), ("plain", plain), ("equal", equal))})
    ends = out["ends"]
    numbers["series_that_end"] = {
        "pieces": int(len(ends)), "by_class": ends["class"].value_counts().to_dict(),
        "not_in_holes_csv": ends.loc[~ends["listed"], "piece"].tolist()}
    numbers["positions_closed_by_an_end"] = len(out["closed"])
    return numbers


# ------------------------------------------------------- made-up data (tests and --check runs)
def made_up_intl(seed: int = 0):
    """A synthetic panel with the shape of ``data.fetch_intl``: five countries with 30 to 60
    names each, different holidays, a hole, an early end, call money."""
    from bench.panel import SYNTHETIC_DATASET, Panel

    rng = np.random.default_rng(seed)
    every = pd.bdate_range("2006-01-02", "2010-12-31")
    parts = {}
    sizes = {"GB": 60, "JP": 60, "CA": 40, "DE": 30, "FR": 30}
    for k, (code, count) in enumerate(sizes.items()):
        days = every[np.arange(len(every)) % (37 + k) != 5]          # its own holidays
        market = rng.normal(0.0003, 0.01, len(days))
        own = rng.normal(0.0, 0.015, (len(days), count))
        names = [f"SYN{code}{j:02d}" for j in range(count)]
        close = pd.DataFrame(30.0 * np.exp(np.cumsum(market[:, None] + own, axis=0)),
                             index=days, columns=names)
        close.iloc[700:740, 1] = np.nan                               # a hole of 40 sessions
        close.iloc[900:, 2] = np.nan                                  # an early end
        volume = pd.DataFrame(1e6, index=days, columns=names)
        volume.iloc[:, 3] = 0.0                                       # no volume: never eligible
        spells = pd.DataFrame({"ticker": names, "start": pd.Timestamp("2005-12-30"),
                               "end": pd.NaT})
        spells.loc[4, "end"] = pd.Timestamp("2009-06-30")
        parts[code] = {"close": close, "volume": volume, "spells": spells, "calendar": days,
                       "cash": pd.Series(0.0001, index=days)}
    holes = pd.DataFrame({"ticker": ["SYNGB02"], "country": ["GB"],
                          "last_bar": [parts["GB"]["calendar"][899]], "first_bar": [pd.NaT],
                          "class": ["failure"]})
    raw = data.assemble_intl(parts, holes)
    names = {c: f"SYN{c}" for c in raw["prices"].columns}     # made-up names start with SYN
    extra = dict(raw["extra"])
    for key in ("volume", "member"):
        extra[key] = extra[key].rename(columns=names)
    extra["country"] = extra["country"].rename(index=names)
    prices = raw["prices"].rename(columns=names)
    return Panel(prices=prices, rf=raw["rf"], dataset=SYNTHETIC_DATASET, kind="synthetic",
                 candidate=None, eval_start=pd.Timestamp("2008-02-01"), eval_end=prices.index[-1],
                 extra=extra, static=tuple(raw["static"]))
