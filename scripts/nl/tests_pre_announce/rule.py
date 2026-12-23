"""The frozen rule of pre_announce. Members, series resolution, holding values, the exposure
scaling and the clustered mean are those of earn_reaction; new here are the expected-date and
"regular" logic, the volume concentration C, the weights frames and the month loop.

Sessions: m is a calendar month, L the last session of m-1, D the session before L, L' the last
session of m. A frame row is dated D and filled at the close of L (lag 1).
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from bench import engine
from tests_earn_reaction import rule as base

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "pre_announce.yaml").read_text())
SLOTS = int(CONFIG["book"]["slots"])
EACH = float(CONFIG["book"]["weight_each"])
CELLS = (1, 4)
SCHEDULE_COLUMNS = ["month", "d", "l", "end", "col", "cik", "priced", "regular", "expected",
                    "c1", "c4", "quarterly"]


def ticker_of(col: str) -> str:
    return col[len(base.PREFIX):] if col.startswith(base.PREFIX) else col


# ------------------------------------------------------------------------------- releases
def releases(events: pd.DataFrame) -> pd.DataFrame:
    """Calendar rows of form 8-K with a CIK (already item 2.02 rows), one per CIK and day 0."""
    keep = (events["form"] == CONFIG["releases"]["form"]) & events["cik"].notna()
    out = events[keep.to_numpy()].sort_values(["available", "cik", "accession"], kind="stable")
    return out.drop_duplicates(["cik", "available"])[["cik", "available"]].reset_index(drop=True)


def days_by_cik(table: pd.DataFrame) -> dict:
    return {cik: np.sort(g.to_numpy("datetime64[ns]")) for cik, g in
            table.groupby("cik")["available"]}


def classify(days: np.ndarray, d, month: pd.Period) -> tuple[bool, bool]:
    """``(regular, expected)`` of a company with release days ``days`` at the decision ``d`` for
    ``month``. Nothing after ``d`` is read."""
    cfg = CONFIG["releases"]
    d = np.datetime64(pd.Timestamp(d), "ns")
    past = days[days <= d]
    year = past[past > d - np.timedelta64(cfg["regular_days"], "D")]
    if len(year) != cfg["regular_count"]:
        return False, False
    ahead = pd.DatetimeIndex(year + np.timedelta64(cfg["expect_after_days"], "D"))
    due = bool((ahead.to_period("M") == month).any())
    quiet = bool((year > d - np.timedelta64(cfg["quiet_days"], "D")).any())
    return True, due and not quiet


# ------------------------------------------------------------------------- concentration
def window_months(cell: int, month: pd.Period) -> int:
    """W of the cell for month m."""
    for first, width in CONFIG["concentration"]["windows"][cell]:
        if month >= pd.Period(first, "M"):
            return int(width)
    raise ValueError(f"no window for {month}")


def monthly_volume(volume: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Share volume summed and sessions counted per calendar month."""
    key = volume.index.to_period("M")
    return volume.groupby(key).sum(), volume.notna().groupby(key).sum()


def concentration(total: np.ndarray, count: np.ndarray, months: pd.PeriodIndex,
                  release_months: set, month: pd.Period, width: int) -> float:
    """C of one series: the window of ``width`` months ending with m-4; every month needs 15
    sessions and exactly width/3 of them a release, else NaN."""
    cfg = CONFIG["concentration"]
    last = month - (cfg["lag_months"] + 1)
    wanted = pd.period_range(end=last, periods=width, freq="M")
    at = months.get_indexer(wanted)
    if (at < 0).any() or (count[at] < cfg["min_sessions"]).any():
        return np.nan
    held = np.array([p in release_months for p in wanted])
    if 3 * int(held.sum()) != width:
        return np.nan
    whole = total[at].sum()
    return float(total[at][held].sum() / whole) if whole > 0 else np.nan


# ------------------------------------------------------------------------------ schedule
def member_ciks(panel, at: int, band: str) -> dict:
    """``{series: CIK}`` of the members at position ``at`` (``base.members`` unchanged), by the
    same latest-release step it uses; of two companies on one series the later release wins."""
    cols = base.members(panel, at, band)
    if not cols:
        return {}
    table = panel.extra["events"]
    day = panel.prices.index[at]
    since = day - pd.Timedelta(days=base.CONFIG["baseline"]["release_days"])
    recent = table[(table["available"] <= day) & (table["available"] > since)
                   & table["ticker"].notna() & table["cik"].notna()]
    latest = recent.sort_values(["available", "accession"], kind="stable").drop_duplicates(
        "cik", keep="last")
    col, _ = base.resolve(latest["ticker"].to_numpy(), np.full(len(latest), at),
                          panel.extra["raw"], panel.extra["mismatch"], identity_offset=0)
    owner = {c: k for c, k in zip(col, latest["cik"], strict=True) if c is not None}
    return {c: owner[c] for c in cols}


def decisions(index: pd.DatetimeIndex, first) -> list[tuple]:
    """``(month, d, l, end)`` positions for every month from the month of ``first``."""
    ends = base.month_ends(index)
    start = pd.Timestamp(first).to_period("M")
    out = []
    for k, at in enumerate(ends):
        month = index[at + 1].to_period("M")
        if month < start or at < 1:
            continue
        end = int(ends[k + 1]) if k + 1 < len(ends) else len(index) - 1
        out.append((month, int(at) - 1, int(at), end))
    return out


def schedule(panel, band: str = "mid") -> pd.DataFrame:
    """One row per month and member at D: regular, expected, C of both cells. Data through D
    only; ``priced`` (a close on L) and ``end`` say what the holding needs."""
    index = panel.prices.index
    names = {name: j for j, name in enumerate(panel.prices.columns)}
    level = panel.prices.to_numpy(float)
    total, count = monthly_volume(panel.extra["volume"])
    months = total.index
    spot = {name: j for j, name in enumerate(total.columns)}
    totals, counts = total.to_numpy(float), count.to_numpy(float)
    rel = releases(panel.extra["events"])
    by_cik = days_by_cik(rel)
    rel_months = {cik: set(pd.DatetimeIndex(v).to_period("M")) for cik, v in by_cik.items()}
    quarter = set(CONFIG["quarter_months"])
    rows = []
    for month, d, at, end in decisions(index, panel.eval_start):
        day = index[d]
        for col, cik in member_ciks(panel, d, band).items():
            days = by_cik.get(cik, np.empty(0, "datetime64[ns]"))
            regular, expected = classify(days, day, month)
            row = {"month": month, "d": d, "l": at, "end": end, "col": col, "cik": cik,
                   "priced": bool(np.isfinite(level[at, names[col]])), "regular": regular,
                   "expected": expected, "c1": np.nan, "c4": np.nan, "quarterly": False}
            if regular:
                j = spot[col]
                for cell in CELLS:
                    row[f"c{cell}"] = concentration(
                        totals[:, j], counts[:, j], months, rel_months[cik], month,
                        window_months(cell, month))
                year = pd.DatetimeIndex(days[(days <= np.datetime64(day, "ns")) & (
                    days > np.datetime64(day, "ns") - np.timedelta64(365, "D"))])
                row["quarterly"] = bool(set(year.month) <= quarter)
            rows.append(row)
    return pd.DataFrame(rows, columns=SCHEDULE_COLUMNS)


# ------------------------------------------------------------------------------ selection
def fifth(month_rows: pd.DataFrame, cell: int, which: str = "top") -> np.ndarray:
    """Which rows (regular, with a C) lie in the top or bottom fifth of C of the month."""
    c = month_rows[f"c{cell}"].to_numpy(float)
    known = month_rows["regular"].to_numpy(bool) & np.isfinite(c)
    if not known.any():
        return known
    cfg = CONFIG["concentration"]
    cut = np.percentile(c[known], cfg[f"{which}_percentile"])
    with np.errstate(invalid="ignore"):
        return known & ((c >= cut) if which == "top" else (c <= cut))


def ordered(month_rows: pd.DataFrame, cell: int) -> pd.DataFrame:
    """Highest C first, ties by ticker."""
    return month_rows.assign(_t=[ticker_of(c) for c in month_rows["col"]]).sort_values(
        [f"c{cell}", "_t"], ascending=[False, True], kind="stable")


def picks(month_rows: pd.DataFrame, cell: int) -> dict:
    """The names of one month: ``book``, ``control`` and ``expected``."""
    top = fifth(month_rows, cell)
    due = month_rows["expected"].to_numpy(bool)
    book = ordered(month_rows[top & due], cell)["col"].head(SLOTS).tolist()
    control = ordered(month_rows[top & ~due], cell)["col"].head(len(book)).tolist()
    return {"book": book, "control": control, "expected": month_rows.loc[due, "col"].tolist()}


def weights(sched: pd.DataFrame, index: pd.DatetimeIndex, cell: int, what: str = "book",
            sell_at_end: bool = True) -> pd.DataFrame:
    """Target weights dated D. ``book`` and ``control``: 1/40 each. ``expected``: all expected
    announcers, equal weight, at the book's target exposure. With ``sell_at_end`` a zero row
    dated the second last session closes the book at the last close (L' of the last month)."""
    rows = {}
    for month_d, table in sched.groupby("d", sort=True):
        got = picks(table, cell)
        names = got[what]
        each = EACH
        if what == "expected":
            each = len(got["book"]) * EACH / len(names) if names else 0.0
        rows[index[int(month_d)]] = {c: each for c in names}
    if not rows:
        return pd.DataFrame(index=pd.DatetimeIndex([]))
    cols = sorted({c for r in rows.values() for c in r})
    out = pd.DataFrame(0.0, index=pd.DatetimeIndex(list(rows)), columns=cols)
    for day, r in rows.items():
        for c, w in r.items():
            out.at[day, c] = w
    if sell_at_end and index[-2] not in out.index:
        out.loc[index[-2]] = 0.0
    return out.sort_index()


def signal(panel, band: str = "mid") -> pd.DataFrame:
    """Every decision of the rule as one frame dated D (for the look-ahead probe): the book of
    both cells, the flags of the regular members and their C."""
    sched = schedule(panel, band)
    index = panel.prices.index
    every = panel.extra["volume"].columns     # one column set, whatever the data says
    days = pd.DatetimeIndex(sorted(index[sched["d"].unique().astype(int)]))
    parts = []
    for cell in CELLS:
        book = weights(sched, index, cell, sell_at_end=False)
        parts.append(book.reindex(index=days, columns=every).fillna(0.0).add_prefix(
            f"book{cell}|"))
        known = sched[sched[f"c{cell}"].notna()]
        parts.append(known.assign(day=index[known["d"].to_numpy(int)]).pivot_table(
            index="day", columns="col", values=f"c{cell}").reindex(
                index=days, columns=every).add_prefix(f"c{cell}|"))
    regular = sched[sched["regular"]]
    parts.append(regular.assign(day=index[regular["d"].to_numpy(int)],
                                flag=regular["expected"].astype(float) + 1.0).pivot_table(
        index="day", columns="col", values="flag").reindex(
            index=days, columns=every).add_prefix("expected|"))
    out = pd.concat(parts, axis=1)
    out.index = pd.DatetimeIndex(out.index)
    out.columns.name = None
    return out.sort_index()


def whole_share_weights(frame: pd.DataFrame, raw: pd.DataFrame, nav: pd.Series,
                        capital: float) -> pd.DataFrame:
    """The book in whole shares: the number is fixed at D from the account value and raw close of
    D (``nav``: account path of the unrounded book, 1.0 before it starts)."""
    out = frame.copy()
    for day in frame.index:
        account = capital * float(nav.asof(day)) if day >= nav.index[0] else capital
        row = frame.loc[day]
        held = row[row > 0]
        price = raw.loc[day, held.index].to_numpy(float)
        with np.errstate(divide="ignore", invalid="ignore"):
            shares = np.floor(held.to_numpy(float) * account / price)
        out.loc[day, held.index] = np.where(np.isfinite(shares), shares * price / account, 0.0)
    return out


# ------------------------------------------------------------------------ holdings, returns
class Holding:
    """Values of one unit of each series bought at the close of L, to the close of L'."""

    def __init__(self, panel, delisting: dict):
        self.names = {name: j for j, name in enumerate(panel.prices.columns)}
        self.level = panel.prices.to_numpy(float)
        self.day, self.ret = engine.delisting_table(self.level, list(panel.prices.columns),
                                                    delisting)

    def path(self, cols: list[str], at: int, end: int) -> np.ndarray:
        held = [self.names[c] for c in cols]
        return base.held_values(self.level[at:end + 1][:, held], at, self.day[held],
                                self.ret[held])


def stock_months(panel, sched: pd.DataFrame, delisting: dict) -> pd.DataFrame:
    """The rows of ``sched`` with a close on L, with the return from L to L'."""
    hold = Holding(panel, delisting)
    out = []
    for _, table in sched[sched["priced"]].groupby("d", sort=True):
        at, end = int(table["l"].iloc[0]), int(table["end"].iloc[0])
        value = hold.path(table["col"].tolist(), at, end)
        out.append(table.assign(ret=value[-1] - 1.0))
    return pd.concat(out, ignore_index=True)


def baseline(panel, sched: pd.DataFrame, delisting: dict) -> pd.DataFrame:
    """Equal weight of all members at D, held from L to L', no cost: daily ``ret`` and ``n``."""
    hold = Holding(panel, delisting)
    index = panel.prices.index
    ret, count = np.full(len(index), np.nan), np.zeros(len(index))
    for _, table in sched[sched["priced"]].groupby("d", sort=True):
        at, end = int(table["l"].iloc[0]), int(table["end"].iloc[0])
        total = hold.path(table["col"].tolist(), at, end).mean(axis=1)
        ret[at + 1:end + 1] = total[1:] / total[:-1] - 1.0
        count[at + 1:end + 1] = len(table)
    return pd.DataFrame({"ret": ret, "n": count}, index=index)


# ------------------------------------------------------------------------------- readings
def versus_non(months: pd.DataFrame, group: np.ndarray | None = None) -> dict:
    """Reading (a)/(b): each expected announcer minus the mean of the month's non-announcers
    (within ``group``), pooled, t clustered by month; and the monthly difference of means."""
    t = months[months["regular"]] if group is None else months[group]
    non = t[~t["expected"]].groupby("month")["ret"].mean()
    due = t[t["expected"]]
    x = due["ret"].to_numpy(float) - due["month"].map(non).to_numpy(float)
    got = base.cluster_mean(x, due["month"].astype(str))
    monthly = (due.groupby("month")["ret"].mean() - non).dropna()
    series = base.cluster_mean(monthly.to_numpy(), monthly.index.astype(str))
    return {"pooled_mean": got["mean"], "pooled_t": got["t"], "se": got["se"], "n": got["n"],
            "months": got["clusters"], "announcer_mean": float(due["ret"].mean()),
            "non_announcer_mean": float(t.loc[~t["expected"], "ret"].mean()),
            "monthly_difference_of_means": series["mean"], "monthly_t": series["t"],
            "monthly_months": series["n"]}


def fifth_mask(months: pd.DataFrame, cell: int, which: str) -> np.ndarray:
    mask = np.zeros(len(months), dtype=bool)
    for _, at in months.groupby("month").indices.items():
        mask[at] = fifth(months.iloc[at], cell, which)
    return mask


def hits(sched: pd.DataFrame, rel: pd.DataFrame) -> np.ndarray:
    """Hindsight: did the company of each row report in month m?"""
    seen = set(zip(rel["cik"], rel["available"].dt.to_period("M"), strict=True))
    return np.array([(c, m) in seen for c, m in zip(sched["cik"], sched["month"], strict=True)],
                    dtype=bool)


def around_report(panel, book: pd.DataFrame, delisting: dict) -> pd.DataFrame:
    """Hindsight, for book names that reported in m (first release): the return from L to the
    close of day -2, over days -1 to +1, and after, each clipped to the holding."""
    hold = Holding(panel, delisting)
    index = panel.prices.index
    by_cik = days_by_cik(releases(panel.extra["events"]))
    out = []
    for row in book.itertuples():
        days = pd.DatetimeIndex(by_cik.get(row.cik, []))
        in_month = days[days.to_period("M") == row.month]
        if not len(in_month):
            continue
        pos = int(index.searchsorted(in_month[0]))
        value = hold.path([row.col], row.l, row.end)[:, 0]
        a = min(max(pos - 2, row.l), row.end) - row.l
        b = min(max(pos + 1, row.l), row.end) - row.l
        out.append({"month": row.month, "before": value[a] - 1.0,
                    "window": value[b] / value[a] - 1.0, "after": value[-1] / value[b] - 1.0})
    return pd.DataFrame(out, columns=["month", "before", "window", "after"])


def unrowed_report(panel, sched: pd.DataFrame) -> dict:
    """Item 2.02 filings of members in the 150 days to D that have no calendar row."""
    table = panel.extra.get("unrowed")
    if table is None:
        return {"error": "no filings table"}
    by_cik = days_by_cik(table.rename(columns={"date": "available"}))
    index = panel.prices.index
    span = np.timedelta64(CONFIG["calendar_report_days"], "D")
    filings, members = 0, 0
    for row in sched[["d", "cik"]].itertuples():
        days = by_cik.get(row.cik)
        if days is None:
            continue
        d = np.datetime64(index[row.d], "ns")
        got = int(((days <= d) & (days > d - span)).sum())
        filings += got
        members += got > 0
    return {"member_months": len(sched), "member_months_with_one": members,
            "filing_member_months": filings}
