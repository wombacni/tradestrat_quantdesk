"""Data and rule of the two sector-relative reruns.

The combined panel (which gap, which company, one more column per accepted company, what a
delisting pays) is wave 1's code, imported unchanged. New here: the parent's tables with opens and
sector codes, the sector of an added company, and the adapter to the parent's signals.

``research_sector_relative.Ctx`` reads the store itself. ``PanelCtx`` replaces that one method and
fills the same attributes from a bench panel, with the lines of ``research_meanrev.b_data`` that
make the eligibility. Targets, walk-forward and gap screen are the parents' functions.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from functools import lru_cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml
from tests_reruns_wave1 import data as wave1

from quantdesk import evidence as ev
from quantdesk import store as st
from quantdesk.strategies import residual_reversal as rr
from quantdesk.strategies import sector_relative as sr

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "reruns_wave2.yaml").read_text())
SUFFIX = wave1.SUFFIX
RECORD = ROOT / "history" / "snapshots" / "local-2026-12-22"


@lru_cache(maxsize=1)
def parent():
    """``scripts/corrections/sector_relative.py`` (its ``rsr`` is the research script)."""
    name = "wave2_sector_relative"
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            name, ROOT / "scripts" / "corrections" / "sector_relative.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


@lru_cache(maxsize=1)
def floors() -> dict:
    """The parameters of ``Ctx`` (price and size floor, gap screen), without sector funds: they
    feed the fitted labels, which the record does not use, and not the gap screen."""
    entries = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())["strategies"]
    own = next(s for s in entries if s["id"] == "resid_reversal_sp500")["params"]
    return {**rr.DEFAULTS, **own, "sector_etfs": []}


# ------------------------------------------------------------------------------- the old data
def store_sectors() -> tuple[list[str], pd.Series]:
    """``(sector names in the parent's order, today's label by ticker)``."""
    uni = pd.read_csv(st.meta_dir() / "universe.csv").set_index("ticker")["sector"]
    return sorted(s for s in uni.dropna().unique() if s != "Other"), uni


def old_dict(end) -> dict:
    """What the parent's loader reads, before it fills holes: the same calls as
    ``research_meanrev.b_data`` in the data mode of the 22 Dec record."""
    code, p = parent(), floors()
    with code.data_mode(old=False, nyse=True):
        mem = st.read_membership()
        members = sorted(set(mem["ticker"]) & set(st.list_daily()))
        got = st.read_daily(sorted({*members, p["market"]}), start="2000-01-01",
                            fields=("open", "close", "close_raw", "volume"))
        got = {k: v.sort_index() for k, v in got.items()}
        close = got["close"]
        cols = [c for c in members if c in close.columns and close[c].notna().any()]
        take = {k: v.reindex(columns=cols) for k, v in got.items()}
        # on the whole history: a later split is in the stored volume (store.dollar_volume)
        dollars = st.dollar_volume(take["close"], take["close_raw"], take["volume"])
    last = pd.Timestamp(end)
    close, dollars = close.loc[:last], dollars.loc[:last]
    take = {k: v.loc[:last] for k, v in take.items()}
    days = close.index
    member = pd.DataFrame(False, index=days, columns=cols)
    for r in mem[mem["ticker"].isin(cols)].itertuples():
        member.loc[wave1.live(days, r.start, r.end), r.ticker] = True
    names, today = store_sectors()
    code_of = {s: k for k, s in enumerate(names)}
    labels = np.array([code_of.get(today.get(c), -1) for c in cols], dtype=float)
    prices = close[[*cols, p["market"]]]
    extra = {"member": member, "close_raw": take["close_raw"], "dollar_volume": dollars,
             "open": take["open"],
             "sector": pd.DataFrame(np.tile(labels, (len(days), 1)), index=days, columns=cols)}
    for frame in (prices, *extra.values()):
        frame.index.name = "date"
        frame.columns.name = None
    return {"prices": prices.where(prices > 0), "rf": ev.tbill(days).rename("rf"), "extra": extra}


def same_as_parent(old: dict) -> bool:
    """Real-data check: the eligibility of the adapter is that of the parent's own loader."""
    code = parent()
    with code.data_mode(old=False, nyse=True):
        entries = {**floors(), "sector_etfs": rr.DEFAULTS["sector_etfs"]}
        close, _, cols, elig, _ = code.rsr.rm.b_data(entries)
    n = len(old["prices"])
    ours = eligibility(old["prices"], old["extra"])
    return list(cols) == list(old["extra"]["member"].columns) \
        and close.index[:n].equals(old["prices"].index) and bool((elig[:n] == ours).all())


# ------------------------------------------------------------------- sector of an added company
def dated_sectors(labels, days: pd.DatetimeIndex, lists: pd.DataFrame,
                  names: list[str], by_hand: bool = True) -> pd.DataFrame:
    """Sector code per day and panel label, -1 where there is none.

    The label is the SIC group of the latest public quarterly list, if a filing dated by then
    states it (basis ``dated``), carried over to the parent's sectors with the table of the
    config. It counts from the session after the list was public; the days before a company's
    first list take that first label (they are look-back days). A company without any filing label
    takes the one the config names (``by_hand``: banks that do not file with the SEC, and lists
    rebuilt without a company number); the parent's own labels are of today as well."""
    from tests_x_rs_smid_map.data import stepwise

    own = lists[lists["label"].isin(list(labels))].sort_values(["known_from", "date"],
                                                               kind="stable")
    code_of = {s: float(k) for k, s in enumerate(names)}
    table = CONFIG["sectors"]["to_parent"]
    unknown = set(own["sector"].dropna()) - set(table) - set(CONFIG["sectors"]["none"])
    if unknown:
        raise ValueError(f"sectors not in the config: {sorted(unknown)}")
    code = own["sector"].map(table).map(code_of).where(own["sector_basis"] == "dated").fillna(-1.0)
    rows = days.searchsorted(pd.DatetimeIndex(own["known_from"]), side="right")
    columns = pd.Index(labels).get_indexer(own["label"])
    out = stepwise(rows, columns, code.to_numpy(dtype=float), (len(days), len(labels)))
    out = np.where(np.isfinite(out), out, -1.0)
    if by_hand:
        for j, label in enumerate(labels):
            if label in CONFIG["sectors"]["by_hand"]:
                known = code_of[CONFIG["sectors"]["by_hand"][label]]
                out[:, j] = np.where(out[:, j] < 0, known, out[:, j])
    return pd.DataFrame(out, index=days, columns=list(labels))


def add_companies(old: dict, table: pd.DataFrame, src: wave1.Sources, lists: pd.DataFrame,
                  names: list[str]) -> tuple[dict, dict[str, str]]:
    """Wave 1's ``add_names`` plus the two tables it does not know: opens and sectors. Store
    columns keep their label, so nothing about them changes."""
    new, added = wave1.add_names(old, table, src)
    if not added:
        return old, added
    days, panel = old["prices"].index, src.panel
    opens = panel.more["open"][list(added.values())].set_axis(list(added), axis=1).reindex(days)
    opens = opens.where(new["prices"][list(added)].notna())
    sector = dated_sectors(list(added.values()), days, lists, names).set_axis(list(added), axis=1)
    extra = dict(new["extra"])
    extra["open"] = pd.concat([extra["open"], opens], axis=1)
    extra["sector"] = pd.concat([extra["sector"], sector], axis=1)
    return {**new, "extra": extra}, added


def sector_counts(new: dict, added: dict, names: list[str]) -> dict:
    """How many added companies have a sector on their member days, and which one."""
    member = new["extra"]["member"][list(added)]
    sector = new["extra"]["sector"][list(added)]
    days = member.sum()
    known = (member & (sector >= 0)).sum()
    last = [int(sector[c][member[c]].iloc[-1]) for c in added if days[c]]
    return {"added": len(added), "sector_on_all_member_days": int((known == days).sum()),
            "on_some": int(((known > 0) & (known < days)).sum()),
            "on_none": sorted(added[c] for c in added if known[c] == 0),
            "member_days": int(days.sum()), "member_days_with_a_sector": int(known.sum()),
            "labelled_by_hand": sorted(set(added.values()) & set(CONFIG["sectors"]["by_hand"])),
            "by_sector": pd.Series([names[k] for k in last if k >= 0], dtype=object)
            .value_counts().to_dict()}


def scheme_agreement(old: dict, src: wave1.Sources, lists: pd.DataFrame, names: list[str]) -> dict:
    """How often the carried-over label equals the parent's own, on S&P 500 members that have
    both: the error an added company's label must be expected to have."""
    sector, member = old["extra"]["sector"], old["extra"]["member"]
    days = member.index[member.index >= src.panel.price.index[0]]
    both = [c for c in member.columns if c in src.panel.price.columns
            and member.loc[days, c].any() and sector[c].iloc[-1] >= 0]
    theirs = dated_sectors(both, days, lists, names, by_hand=False)
    on = member.loc[days, both].to_numpy() & (theirs.to_numpy() >= 0)
    same = on & (theirs.to_numpy() == sector.loc[days, both].to_numpy())
    return {"companies": len(both), "member_days": int(on.sum()),
            "share_that_agree": float(same.sum() / max(1, on.sum()))}


# ----------------------------------------------------------------------------------- the rule
def eligibility(prices: pd.DataFrame, extra) -> np.ndarray:
    """``b_data``: member, price above the floor, 60-day median of traded dollars above it."""
    p, cols = floors(), extra["member"].columns
    member = extra["member"].astype(float).gt(0.5).to_numpy()
    raw = extra["close_raw"][cols].ffill(limit=5)
    dollars = extra["dollar_volume"][cols].rolling(60, min_periods=40).median()
    return member & (raw > p["min_price"]).to_numpy() \
        & (dollars > p["min_dollar_volume"]).to_numpy()


def panel_ctx(panel, market: str = "SPY"):
    """A ``research_sector_relative.Ctx`` whose tables come from a bench panel."""
    base = parent().rsr.Ctx

    class PanelCtx(base):
        def __init__(self):
            extra = panel.extra
            self.cols, self.mk = list(extra["member"].columns), market
            self.close_df = panel.prices[[*self.cols, market]].ffill(limit=5)
            self.idx = self.close_df.index
            self.elig = eligibility(panel.prices, extra)
            p = {**floors(), "market": market}
            prep = rr.prepare(self.close_df[self.cols], self.close_df[[market]], p,
                              extra["open"][self.cols])
            self.gap = prep["gap"]
            self.C = self.close_df[self.cols].to_numpy(dtype=float)
            self.spy = self.close_df[market].to_numpy(dtype=float)
            self.T, self.N = self.C.shape
            code = extra["sector"][self.cols].to_numpy(dtype=float)
            n = len(sr.SECTOR_ETF)
            with np.errstate(invalid="ignore"):
                known = (code >= 0) & (code < n) & (code == np.round(code))
            self.labels = np.where(known, code, -1).astype(int)
            self.rets = self.close_df.pct_change(fill_method=None)
            self.rets_cols = [*self.cols, market]
            self.rows = sr.month_end_rows(self.idx)
            self._panel, self._sig = {}, {}

    return PanelCtx()


def weights(panel, cand: str, params: dict, market: str = "SPY", ctx=None) -> pd.DataFrame:
    """The month-end targets of one parameter set, dated the signal day (the engine fills them at
    lag 1, which is the parent's timing)."""
    c = panel_ctx(panel, market) if ctx is None else ctx
    rows, targets = parent().rsr.targets_for(c, cand, params)
    return pd.DataFrame(targets, index=c.idx[rows], columns=c.rets_cols)


# ------------------------------------------------------------------------ settings of the record
@lru_cache(maxsize=4)
def record_choices(sid: str) -> list[tuple[pd.Timestamp, pd.Timestamp, dict]]:
    """``(first day, last day, grid values)``: the yearly choices of the record and, from 2022,
    the frozen one."""
    folds = json.loads((RECORD / sid / "folds.json").read_text())
    frozen = json.loads((RECORD / sid / "meta.json").read_text())["frozen_params"]
    out = [(pd.Timestamp(f["test"][0]), pd.Timestamp(f["test"][1]), f["params"]) for f in folds]
    return [*out, (parent().HOLD_START, pd.Timestamp.max,
                   {k: frozen[k] for k in folds[0]["params"]})]


def choices_again(panel, cand: str, sid: str, market: str = "SPY") -> dict[int, dict]:
    """Test year -> the choice the parent's walk-forward makes on this panel (its own function)."""
    code = parent()
    c = panel_ctx(panel, market)
    spec = code.CFG["candidates"][cand]
    frozen = {**spec["fixed"], **record_choices(sid)[-1][2]}
    folds = code.walk(c, cand, 1, panel.rf, frozen)["folds"]
    return {f.test_start.year: f.params for f in folds.itertuples()}


def record_daily(sid: str) -> pd.DataFrame:
    """Path A: the committed daily file of the corrected record."""
    r = pd.read_csv(RECORD / sid / "returns.csv", parse_dates=["date"], index_col="date")
    return pd.DataFrame({"net": r["ret"], "rf": r["rf"], "excess": r["ret"] - r["rf"],
                         "exposure": r["exposure"]})


def stitch(results: dict, choices: list, switch_bps: float) -> SimpleNamespace:
    """One path from the cells' own runs, as ``corrections.sector_relative.walk`` joins them: in
    each test year the chosen cell's days; on the first day of a year with another choice, half
    the switch cost on each of the two books. ``results``: cell key -> engine result."""
    first = next(iter(results.values())).daily.index
    daily, held, ended, before = [], [], [], None
    for start, stop, params in choices:
        days = first[(first >= start) & (first <= stop)]
        if not len(days):
            before = params
            continue
        got = results[key_of(params)]
        part = got.daily.loc[days].copy()
        if before is not None and before != params and days[0] > first[0]:
            other = results[key_of(before)].daily["exposure"]
            fee = switch_bps / 2 / 1e4 * (other.iloc[first.get_loc(days[0]) - 1]
                                          + part["exposure"].iloc[0])
            part.loc[days[0], ["net", "excess"]] -= fee
        daily.append(part)
        held.append(got.held.loc[days])
        ended += [d for d in got.diagnostics["delistings"]
                  if days[0] <= pd.Timestamp(d["date"]) <= days[-1]]
        before = params
    out = pd.concat(daily)
    if not out.index.equals(first):
        raise ValueError("the yearly choices do not cover the window")
    return SimpleNamespace(daily=out, held=pd.concat(held).fillna(0.0),
                           diagnostics={"delistings": ended})


def key_of(params: dict) -> str:
    return json.dumps(params, sort_keys=True)
