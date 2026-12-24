"""Checked daily panel of about 5,600 US stocks since 2016, the gone ones included.

The one way to read ``ext/alpaca_daily`` for a test. ``build`` (no network) decides once, for all
tests, what the raw files leave open, and writes wide tables to ``ext/us_panel/``; ``load`` returns
a :class:`Panel`. Settings: ``config/us_panel.yaml``. What was measured and what remains wrong:
``docs/research/next-level/data/us_panel.md``.

1. **One column is one company, and only while it traded.** Labels (``SYM`` or ``SYM@<year>``) and
   their spans come from ``segments.parquet``. The vendor carries many dead stocks on for months
   or years as bars without volume at the last price, sometimes until another company takes the
   symbol; here a series ends with its last traded day (a pause of more than 20 sessions ends it
   too, unless the company was a member after it). Days without volume in between stay, marked.
2. **Closes.** Known wrong closes of the daily bars are replaced: by the auction price of the
   minute bars, else by the daily store's close where a third source sided with it. Days that no
   source can check stay marked in ``suspect``.
3. **Returns.** The vendor's adjusted series has errors (splits counted twice or not at all,
   spin-offs before 2020 ignored). What happened to a share overnight is therefore decided per
   day from the vendor's step, the step that follows from the published action, and the step of
   the daily store (another vendor) where it holds the same company: (a) what the two vendors
   agree on; (b) a spin-off whose new share has a price counts at that price; (c) what the store
   and the action agree on; (d) else the smaller move, because a missed or doubled event makes a
   huge false return. A split booked a day off is moved; a jump because the old share was
   cancelled and a new one took the symbol is no return. Single cases that were looked up are in
   the config (``known_returns``). Every decision that changed something is in
   ``decisions.parquet``.
4. **Ends.** ``ends.parquet`` says why a series stopped and what a holder got. What is assumed
   where nobody knows is a named table of the config (``by_reason_v1``), never a silent default.
5. **Members.** Quarterly lists count from the session after they were public (``known_from``).

``close`` is a total-return level (its changes are returns, its height means nothing);
``price`` is the price as traded, for price and dollar-volume filters.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import yaml

from . import alpaca_daily, data_version, store

log = logging.getLogger(__name__)
CONFIG = Path(__file__).resolve().parent.parent / "config" / "us_panel.yaml"
FIELDS = ("close", "open", "high", "low", "price", "volume", "suspect")
INPUTS = ("alpaca_daily", "daily")
DEALS = ("cash_mergers", "stock_mergers", "stock_and_cash_mergers")


def load_config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def folder(store_root=None) -> Path:
    return store.root(store_root) / "ext" / "us_panel"


# ----------------------------------------------------------------------- 1, 2: bars per label
def store_wins(store_root=None) -> pd.DataFrame:
    """Days on which the vendor's close is wrong and the daily store's is right, by a third source
    (``checks/store_gaps.csv``, class ii): ``label date ref``."""
    p = alpaca_daily.base(store_root) / "checks" / "store_gaps.csv"
    if not p.exists():
        return pd.DataFrame({"label": [], "date": pd.to_datetime([]), "ref": []})
    g = pd.read_csv(p, parse_dates=["date"], dtype={"label": str}, keep_default_na=False,
                    na_values={"close": "", "ref": "", "third": ""})
    return g[g["cls"].str.startswith("ii ")][["label", "date", "ref"]]


def traded_span(raw: pd.DataFrame, window: dict | None, calendar: pd.DatetimeIndex) -> slice:
    """The company's own stretch, counting only days with volume."""
    days = pd.DatetimeIndex(raw.index[raw["volume"] > 0]).intersection(calendar)
    if window is None:                                       # an index fund, no member
        return slice(days[0], days[-1]) if len(days) else slice(None, pd.Timestamp.min)
    span = alpaca_daily.keep_span(days, window, calendar) if len(days) else None
    return slice(*span) if span else slice(None, pd.Timestamp.min)


def _bars(args) -> pd.DataFrame:
    label, fixes, window, calendar, store_root = args
    raw = alpaca_daily.read_bars(label, False, store_root)
    raw = raw.loc[traded_span(raw, window, calendar)]
    if raw.empty:
        return pd.DataFrame()
    adj = alpaca_daily.read_bars(label, True, store_root)
    x = pd.DataFrame({c: raw[c] for c in ("open", "high", "low", "volume")}).astype("float64")
    x["price"] = raw["close_best"]
    ref = fixes.reindex(x.index)
    x["price"] = x["price"].where(ref.isna(), ref)
    x["suspect"] = (raw["close_suspect"] & ref.isna() & (raw["close_best"] == raw["close"])) \
        | (raw["volume"] == 0)
    factor = (adj["close"] / raw["close"]).reindex(x.index)
    x["vendor"] = factor / factor.shift()
    x["other"] = np.nan
    if "@" not in label and store.daily_path(label, store_root).exists():
        d = store.read_daily_one(label, store_root)
        d = d[d["close"] > 0]                                # a few files hold negative closes
        x["other"] = (d["close"] / d["close"].shift()).reindex(x.index)
    return x.assign(label=label).rename_axis("date").reset_index()


# --------------------------------------------------------------------------- 3: what happened
def actions_by_day(actions: pd.DataFrame, closes: pd.DataFrame) -> pd.DataFrame:
    """``symbol date ratio cash value acted``: new shares per old, cash and the worth of a spun-off
    company's shares per old share (NaN if that company has no price)."""
    a = actions[actions["ex_date"].astype(str).str.slice(0, 4).between("2015", "2030")].copy()
    a["date"] = pd.to_datetime(a["ex_date"]).astype("datetime64[ns]")
    split = a[a["type"].isin(["forward_splits", "reverse_splits"])]
    split = split.drop_duplicates(["symbol", "date"])
    split = split.assign(ratio=split["new_rate"] / split["old_rate"])[["symbol", "date", "ratio"]]
    cash = a[a["type"] == "cash_dividends"].groupby(["symbol", "date"], as_index=False)["rate"] \
        .sum().rename(columns={"rate": "cash"})
    spin = a[(a["type"] == "spin_offs") & (a["new_symbol"] != a["source_symbol"])] \
        if "new_symbol" in a else a.iloc[:0]
    if len(spin):
        spin = spin.drop(columns="symbol", errors="ignore").rename(
            columns={"source_symbol": "symbol"})
        child = closes.rename(columns={"symbol": "new_symbol", "price": "child"}) \
            .drop_duplicates(["new_symbol", "date"])
        spin = spin.merge(child, how="left", on=["new_symbol", "date"])
        spin["value"] = spin["child"] * spin["new_rate"] / spin["source_rate"].fillna(1.0)
        spin = spin.groupby(["symbol", "date"], as_index=False)["value"].agg(
            lambda v: v.sum(skipna=False)).assign(spun=True)
    else:
        spin = pd.DataFrame(columns=["symbol", "date", "value", "spun"])
    out = split.merge(cash, how="outer", on=["symbol", "date"]).merge(
        spin.astype({"date": "datetime64[ns]"}), how="outer", on=["symbol", "date"])
    spun = out["spun"].notna()
    out["value"] = out["value"].where(spun, 0.0).astype("float64")
    return out.assign(ratio=out["ratio"].fillna(1.0), cash=out["cash"].fillna(0.0), acted=True) \
        .drop(columns="spun")


def decide(x: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Growth of one share's worth per day (``growth``), with ``source`` and ``why``.

    ``x``: rows sorted by label and date with ``price prev vendor other ratio cash value acted``."""
    lim = cfg["steps"]
    raw = x["price"] / x["prev"]
    vendor = raw * x["vendor"]
    action = (x["price"] * x["ratio"] + x["cash"] + x["value"]) / x["prev"]
    other = x["other"].where(x["same_company"])

    def agree(a, b):
        return ((a / b - 1).abs() <= lim["same"]).fillna(False)

    acted = x["acted"].fillna(False).astype(bool) & action.notna()
    valued = acted & (x["value"] > 0)                    # a spin-off whose new share has a price
    # a single close on which the vendors differ comes back the next day; a step does not
    gap = np.log(vendor / other).fillna(0.0)
    by = gap.groupby(x["label"], sort=False)
    lasting = (gap.abs() > lim["same"]) & ((gap + by.shift().fillna(0.0)).abs() > lim["same"]) \
        & ((gap + by.shift(-1).fillna(0.0)).abs() > lim["same"])
    dispute = (acted & ~agree(vendor, action)) | lasting \
        | (~acted & ((x["vendor"] - 1).abs() > lim["same"]))
    # the vendor's step and the action feed are one source: only the store is a second one
    vo, ao = agree(vendor, other), agree(action, other) & acted
    moves = pd.DataFrame({"vendor": vendor, "action": action.where(acted), "store": other,
                          "raw": raw.where(~acted)})
    # nobody agrees: the smallest move. Without a second source a step of the vendor is kept only
    # if it makes the move smaller, which is the same rule.
    small = np.abs(np.log(moves.clip(lower=1e-9))).fillna(np.inf)
    least = small.idxmin(axis=1)
    rules = [~dispute, vo, valued, ao]
    source = np.select(rules, ["vendor", "vendor", "action", "action"], default="")
    why = np.select(rules, ["", "two agree", "spin-off valued", "two agree"],
                    default="smaller move")
    source = pd.Series(np.where(source == "", least, source), index=x.index)
    col = {c: i for i, c in enumerate(moves.columns)}
    growth = moves.to_numpy()[np.arange(len(x)), source.map(col).to_numpy()]
    known = x["known"].notna() if "known" in x else pd.Series(False, index=x.index)
    if known.any():
        growth = np.where(known, 1 + x["known"], growth)
        source, why = source.mask(known, "config"), np.where(known, "known case", why)
    out = pd.DataFrame({"growth": growth, "source": source, "why": why, "vendor_growth": vendor},
                       index=x.index)
    first = x["prev"].isna()
    out.loc[first, ["growth", "source", "why"]] = [np.nan, "", ""]
    out.loc[~first & out["growth"].isna(), "growth"] = raw[~first & out["growth"].isna()]
    return out


def _same_company(x: pd.DataFrame, gap: float) -> pd.Series:
    """The daily store's returns match the vendor's around the day (the day itself aside: a median
    over 21 days does not care)."""
    d = (x["price"] / x["prev"] * x["vendor"] - x["other"]).abs()
    m = d.groupby(x["label"], sort=False).transform(
        lambda s: s.rolling(21, center=True, min_periods=5).median())
    return m <= gap


# ----------------------------------------------------------------------------- 4: the ends
def ends(x: pd.DataFrame, actions: pd.DataFrame, calendar: pd.DatetimeIndex,
         cfg: dict) -> pd.DataFrame:
    """One row per series that stopped: ``label last reason paid evidence``. ``paid`` is what a
    holder got per dollar at the last close, less one, where an action says so, else NaN."""
    c = cfg["delisting"]
    lo, hi = c["action_days"]
    g = x.groupby("label", sort=False)
    last = g.tail(1).set_index("label")
    last = last[last["date"] < calendar[-6]]                 # the engine's own rule for a live end
    a = actions.assign(day=pd.to_datetime(actions["process_date"]).astype("datetime64[ns]"),
                       gone=actions["acquiree_symbol"].where(
                           actions["type"].isin(DEALS), actions["symbol"]))
    a.loc[a["type"] == "name_changes", "gone"] = a["old_symbol"]
    a = a[a["type"].isin([*DEALS, "worthless_removals", "name_changes", "redemptions"])]
    by = {s: r for s, r in a.groupby("gone")}
    price = x.drop_duplicates(["symbol", "date"]).set_index(["symbol", "date"])["price"]
    tail = {k: v["price"].to_numpy() for k, v in g}
    rows = []
    for label, r in last.iterrows():
        near = by.get(r["symbol"])
        if near is not None:
            lag = (near["day"] - r["date"]).dt.days
            near = near[(lag >= lo) & (lag <= hi)]
        reason, paid, proof = "", np.nan, ""
        if near is not None and len(near):
            kinds = set(near["type"])
            deal = near[near["type"].isin(DEALS)]
            if len(deal):
                e = deal.iloc[0]
                reason = "cash_merger" if e["type"] == "cash_mergers" else "stock_merger"
                got = _payment(e, r["date"], price)
                paid = got / r["price"] - 1 if got == got else np.nan
                if not abs(paid) <= c["payment_range"]:
                    paid = np.nan
                proof = f"{e['type']} {e['day'].date()}"
            elif "worthless_removals" in kinds:
                reason, proof = "worthless", "worthless_removals"
            elif "redemptions" in kinds:
                reason, proof = "cash_merger", "redemptions"
            else:
                reason = "renamed"
                proof = f"name change to {near.iloc[0]['new_symbol']}"
        else:
            reason, proof = _pattern(tail[label], c)
        rows.append((label, r["date"], r["price"], reason, paid, proof))
    return pd.DataFrame(rows, columns=["label", "last", "price", "reason", "paid", "evidence"])


def _payment(e: pd.Series, day: pd.Timestamp, price: pd.Series) -> float:
    """Dollars per old share of a deal; NaN if the buyer's price is not in the panel."""
    if e["type"] == "cash_mergers":
        return float(e["rate"])
    each = float(e["acquiree_rate"]) if e["acquiree_rate"] == e["acquiree_rate"] else 1.0
    buyer = price.get((e["acquirer_symbol"], day), np.nan)
    cash = e.get("cash_rate", np.nan)
    cash = float(cash) if cash == cash and e["type"] == "stock_and_cash_mergers" else 0.0
    return (float(e["acquirer_rate"]) * float(buyer) + cash) / each


def _pattern(p: np.ndarray, c: dict) -> tuple[str, str]:
    """No action on file (most ends before mid-2020): what the last prices look like."""
    s, d = c["still"], c["distress"]
    w = p[-d["sessions"]:]
    left = p[-1] / w.max()
    seen = f"last price {p[-1]:.2f}, {left - 1:.0%} from its high of half a year"
    if p[-1] < d["price"] or left < 1 - d["fall"]:
        return "distress", seen
    t = p[-s["sessions"]:]
    if len(t) == s["sessions"] and t.max() / t.min() - 1 < s["range"]:
        return "deal_pattern", f"last {s['sessions']} closes within {t.max() / t.min() - 1:.1%}"
    if p[-1] >= c["good_standing"]["price"] and left >= c["good_standing"]["of_high"]:
        return "good_standing", seen
    return "unknown", seen


# -------------------------------------------------------------------------------- 5: members
def member_days(members: pd.DataFrame, calendar: pd.DatetimeIndex) -> dict[str, pd.DataFrame]:
    """Per index: ``start stop label``; a list holds from the first session after it was public to
    the session before the next one does."""
    out = {}
    for name, m in members.groupby("index"):
        known = m.groupby("date")["known_from"].max()
        first = calendar.searchsorted(known.to_numpy(), side="right")
        rows = []
        for i, d in enumerate(known.index):
            stop = first[i + 1] if i + 1 < len(first) else len(calendar)
            if first[i] < stop:
                rows.append(m.loc[m["date"] == d, ["label"]].drop_duplicates()
                            .assign(start=first[i], stop=stop))
        out[name] = pd.concat(rows, ignore_index=True)
    return out


# ---------------------------------------------------------------------------------- build
def build(store_root=None, processes: int = 6) -> dict:
    """Write ``ext/us_panel/``: one wide table per field, ``ends``, ``decisions``, ``state``."""
    cfg = load_config()
    base = alpaca_daily.base(store_root)
    segments = pd.read_parquet(base / "segments.parquet")
    actions = pd.read_parquet(base / "corporate_actions.parquet")
    universe = store.root(store_root) / alpaca_daily.load_config()["universe"]
    sym = pd.read_csv(universe / "symbols.csv", dtype=str,
                      keep_default_na=False).set_index("label")["symbol"]
    calendar = store.trading_days("2016-01-01", store=store_root)
    wins = {k: v.set_index("date")["ref"] for k, v in store_wins(store_root).groupby("label")}
    none = pd.Series(dtype="float64", index=pd.DatetimeIndex([]))
    members = pd.read_parquet(universe / "membership.parquet", columns=["label", "ticker", "date"])
    windows = alpaca_daily.windows(members)
    jobs = [(k, wins.get(k, none), windows.get(k), calendar, store_root)
            for k in segments["label"]]
    if processes > 1:
        with ProcessPoolExecutor(processes) as ex:
            parts = list(ex.map(_bars, jobs, chunksize=40))
    else:
        parts = [_bars(j) for j in jobs]
    x = pd.concat([p for p in parts if len(p)], ignore_index=True)
    x["date"] = x["date"].astype("datetime64[ns]")
    x = x[x["date"].isin(calendar)].reset_index(drop=True)
    x["symbol"] = x["label"].map(sym).fillna(x["label"])
    x["prev"] = x["price"].shift().where(x["label"].eq(x["label"].shift()))
    x = x.merge(actions_by_day(actions, x[["symbol", "date", "price"]]), how="left",
                on=["symbol", "date"])
    x["ratio"], x["cash"] = x["ratio"].fillna(1.0), x["cash"].fillna(0.0)
    x["value"] = x["value"].where(x["acted"].notna(), 0.0)
    x["same_company"] = _same_company(x, cfg["steps"]["company_gap"])
    known = pd.DataFrame(cfg["known_returns"])
    known["date"] = pd.to_datetime(known["date"]).astype("datetime64[ns]")
    x = x.merge(known[["label", "date", "known"]], how="left", on=["label", "date"])
    d = decide(x, cfg)
    x["growth"] = d["growth"]
    moved = _late_steps(x)
    x["growth"] = moved.fillna(x["growth"])
    d["why"] = d["why"].mask(moved.notna(), "split booked a day off")
    new_share = _new_share(x, cfg)
    x["growth"] = x["growth"].mask(new_share, 1.0)
    d["why"] = d["why"].mask(new_share, "new share: no return")
    d["growth"] = x["growth"]
    lone = _lone_drops(x, cfg)
    x["suspect"] = x["suspect"] | lone | new_share

    changed = d["source"].ne("vendor") & d["source"].ne("") | d["why"].ne("")
    changed |= lone
    log_ = x.loc[changed, ["label", "date", "prev", "price", "ratio", "cash", "value"]].assign(
        vendor=d["vendor_growth"] - 1, store=x["other"].where(x["same_company"]) - 1,
        used=d["growth"] - 1, source=d["source"],
        why=d["why"].where(~lone, "one source, large fall: marked"))
    level = x.groupby("label", sort=False)["growth"].transform(lambda s: s.fillna(1.0).cumprod())
    f = level / x["price"]
    tables = {"close": level, "open": x["open"] * f, "high": x["high"] * f, "low": x["low"] * f,
              "price": x["price"], "volume": x["volume"], "suspect": x["suspect"].astype(float)}
    out = folder(store_root)
    out.mkdir(parents=True, exist_ok=True)
    (out / "state.json").unlink(missing_ok=True)
    labels = sorted(x["label"].unique())
    row = calendar.get_indexer(x["date"])
    column = pd.Index(labels).get_indexer(x["label"])
    for name, v in tables.items():
        w = np.full((len(calendar), len(labels)), np.nan)
        w[row, column] = v.to_numpy(dtype="float64")
        store._atomic_write_parquet(pd.DataFrame(w, index=calendar, columns=labels)
                                    .rename_axis("date"), out / f"{name}.parquet")
    e = ends(x[["label", "symbol", "date", "price"]], actions, calendar, cfg)
    store.atomic_write_parquet_plain(e, out / "ends.parquet")
    store.atomic_write_parquet_plain(log_, out / "decisions.parquet")
    state = {"inputs": {n: data_version.current(n, store_root).code for n in INPUTS},
             "labels": len(labels), "sessions": len(calendar), "stock_days": len(x),
             "decisions": log_["why"].value_counts().to_dict(),
             "ends": e["reason"].value_counts().to_dict()}
    store.atomic_write_text(out / "state.json", json.dumps(state, indent=1))
    return state


def _late_steps(x: pd.DataFrame) -> pd.Series:
    """Growth of the two days around a split that was booked one day before or after the price
    changed: a large move and its reverse, both gone when the step sits on the other day."""
    raw = x["price"] / x["prev"]
    step = x["growth"] / raw
    by = x["label"]
    out = pd.Series(np.nan, index=x.index)
    for n in (1, -1):                                    # the step belongs to the next / last day
        near_raw, near = (s.groupby(by, sort=False).shift(-n) for s in (raw, x["growth"]))
        now = np.log(x["growth"]).abs() + np.log(near).abs()
        then = np.log(raw).abs() + np.log(near * step).abs()
        hit = (np.log(step).abs() > 0.3) & (now - then > 0.5) \
            & (np.log(near / near_raw).abs() < 0.3)
        at = np.flatnonzero(hit.to_numpy())
        out.iloc[at] = raw.iloc[at]
        out.iloc[at + n] = (near * step).iloc[at].to_numpy()
    return out


def _usual_volume(x: pd.DataFrame) -> pd.Series:
    return x.groupby("label", sort=False)["volume"].transform(
        lambda s: s.shift().rolling(20, min_periods=5).median())


def _new_share(x: pd.DataFrame, cfg: dict) -> pd.Series:
    """A jump nobody earned: the old share was cancelled in a bankruptcy and the new one trades
    under its symbol, or a reverse split no source reports. Real jumps come with many times the
    usual volume; these do not, follow a pause without any trade, or are beyond any real one-day
    gain. A jump that the daily store shows too is real."""
    usual = _usual_volume(x)
    busy = x["volume"] / usual.where(usual > 0)
    seen_twice = x["same_company"] & ((x["other"] / x["growth"] - 1).abs() < cfg["steps"]["same"])
    return ~seen_twice & pd.concat([(x["growth"] > c["growth"]) & ~(busy >= c["volume"])
                      for c in cfg["steps"]["new_share"]], axis=1).any(axis=1)


def _lone_drops(x: pd.DataFrame, cfg: dict) -> pd.Series:
    """A large fall against the median stock before the action feed is complete, on ordinary
    volume, with nobody to ask: it may be a spin-off. Marked, not changed."""
    lim = cfg["steps"]
    market = x.groupby("date")["growth"].transform("median")
    return ((x["growth"] / market < 1 - lim["drop"])
            & (x["volume"] < lim["drop_volume"] * _usual_volume(x))
            & (x["date"] < pd.Timestamp(cfg["actions_complete_from"]))
            & ~(x["same_company"] & x["other"].notna()))


# ----------------------------------------------------------------------------------- load
class PanelOutdated(RuntimeError):
    """The files the panel was built from have changed: run the build again."""


@dataclass(frozen=True)
class Panel:
    """Date x label tables from ``lookback`` sessions before ``start``."""

    start: pd.Timestamp
    version: str                       # cite it in the register: ``ext/us_panel [<version>]``
    close: pd.DataFrame                # total-return level: only its changes mean something
    price: pd.DataFrame                # as traded: price filters, order sizes
    volume: pd.DataFrame               # shares as traded that day
    member: pd.DataFrame               # bool: on a list that was public, and priced
    suspect: pd.DataFrame              # bool: do not signal or fill on this close
    ends: pd.DataFrame
    more: dict[str, pd.DataFrame] = field(default_factory=dict)     # open, high, low if asked for

    @property
    def dollar_volume(self) -> pd.DataFrame:
        return self.price * self.volume

    def delisting(self, table: str) -> dict[str, float]:
        """Return on the day after the last price, per label: the ``delisting`` argument of the
        bench engine. What a deal paid where it is known, else the named table's assumption
        (``flat_30`` uses no payment)."""
        t = load_config()["delisting"]["tables"][table]
        e = self.ends
        r = e["reason"].map(t).astype("float64")
        if len(set(t.values())) > 1:
            r = e["paid"].where(e["paid"].notna(), r)
        return dict(zip(e["label"], r, strict=True))


def load(universe: str | Iterable[str], start: str, end: str | None = None, lookback: int = 252,
         extra: Iterable[str] = (), fields: Iterable[str] = (), store_root=None,
         verify: bool = True) -> Panel:
    """The panel of one or more indexes (``sp400 sp600 r1000 r2000``) plus ``extra`` labels (SPY).

    ``lookback`` sessions before ``start`` are included; a start for which the data does not reach
    back that far is refused (the files begin on 2016-01-04). ``verify`` recomputes the version of
    the panel and its inputs."""
    cfg = load_config()
    names = [universe] if isinstance(universe, str) else list(universe)
    unknown = set(names) - set(cfg["indexes"])
    if unknown:
        raise KeyError(f"unknown universe {sorted(unknown)}; one of {list(cfg['indexes'])}")
    bad = set(fields) - {"open", "high", "low"}
    if bad:
        raise KeyError(f"unknown fields {sorted(bad)}")
    out = folder(store_root)
    if not (out / "state.json").exists():
        raise PanelOutdated("no finished panel: run scripts/data/us_panel.py build")
    state = json.loads((out / "state.json").read_text())
    if verify:
        for name, code in state["inputs"].items():
            now = data_version.current(name, store_root).code
            if now != code:
                raise PanelOutdated(f"built from {code}, the store holds {now}: run "
                                    "scripts/data/us_panel.py build")
    version = data_version.current("us_panel", store_root).code

    calendar = pd.DatetimeIndex(pq.read_table(out / "price.parquet", columns=["date"])
                                .to_pandas().index)
    first = int(calendar.searchsorted(pd.Timestamp(start)))
    if first < lookback:
        raise ValueError(f"{start} needs {lookback} sessions before it; the data begins on "
                         f"{calendar[0].date()}, so the first start is "
                         f"{calendar[lookback].date()}")
    stop = len(calendar) if end is None else int(calendar.searchsorted(pd.Timestamp(end), "right"))
    members = pd.read_parquet(store.root(store_root) / alpaca_daily.load_config()["universe"]
                              / "membership.parquet",
                              columns=["index", "date", "label", "known_from"])
    spans = member_days(members[members["index"].isin([cfg["indexes"][n] for n in names])],
                        calendar)
    have = set(pq.read_schema(out / "price.parquet").names) - {"date"}
    spans = pd.concat(spans.values(), ignore_index=True)
    spans = spans[spans["label"].isin(have)]
    listed = spans[(spans["stop"] > first) & (spans["start"] < stop)]
    missing = set(extra) - have
    if missing:
        raise KeyError(f"no series: {sorted(missing)}")
    labels = sorted(set(listed["label"]) | set(extra))
    spans = spans[spans["label"].isin(labels)]
    rows = slice(first - lookback, stop)

    def table(name):
        return pq.read_table(out / f"{name}.parquet",
                             columns=[*labels, "date"]).to_pandas()[labels].iloc[rows] \
            .astype("float64")

    price = table("price")
    on = np.zeros((len(calendar), len(labels)), dtype=bool)
    for j, a, b in zip(pd.Index(labels).get_indexer(spans["label"]), spans["start"],
                       spans["stop"], strict=True):
        on[a:b, j] = True
    member = pd.DataFrame(on[rows], index=price.index, columns=labels) & price.notna()
    e = pd.read_parquet(out / "ends.parquet")
    e = e[e["label"].isin(labels) & (e["last"] <= price.index[-1])].reset_index(drop=True)
    return Panel(calendar[first], version, table("close"), price, table("volume"), member,
                 table("suspect") > 0, e, {f: table(f) for f in fields})
