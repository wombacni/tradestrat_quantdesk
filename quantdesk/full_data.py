"""What only a private build writes besides the pages of the public one (docs/HOSTING.md).

Long tables go into pages below ``LIMIT`` bytes, so the site shows every row and loads only the
part that is looked at. A page is a JSON list of rows; the index that names the pages goes into the
file the site already loads:

    {"columns": [...], "rows": 231616, "page_rows": 12000, "pages": ["lab/trades/x-0.json", ...]}

Every function here is called only when ``private_overlay.is_private()``.
"""

from __future__ import annotations

import inspect
import json
from pathlib import Path

import numpy as np
import pandas as pd

LIMIT = 1_500_000        # bytes of one generated file
MIN_CHANGE = 1e-3        # a weight that moves less than this is drift, not a new holding


def _text(frame: pd.DataFrame) -> str:
    return frame.to_json(orient="values", double_precision=6)


def write_table(out: Path | str, name: str, frame: pd.DataFrame, limit: int = LIMIT) -> dict:
    """Write ``frame`` (rows in the order shown) as ``<out>/<name>-<k>.json`` and return its
    index. Dates must be text."""
    out = Path(out)
    n = len(frame)
    sample = len(_text(frame.iloc[: min(n, 2000)])) / max(min(n, 2000), 1)
    size = max(1, min(n or 1, int(limit * 0.8 / max(sample, 1))))
    while True:
        texts = [_text(frame.iloc[i:i + size]) for i in range(0, n, size)]
        if size == 1 or all(len(t.encode()) <= limit for t in texts):
            break
        size = max(1, size // 2)
    pages = [f"{name}-{k}.json" for k in range(len(texts))]
    for page, text in zip(pages, texts, strict=True):
        (out / page).parent.mkdir(parents=True, exist_ok=True)
        (out / page).write_text(text)
    return {"columns": list(frame.columns), "rows": n, "page_rows": size, "pages": pages}


# --------------------------------------------------------------------------- research records
TRADE_COLUMNS = ("id", "symbol", "side", "entry_date", "exit_date", "days", "entry_price",
                 "exit_price", "weight", "cost", "ret", "r_multiple", "exit_reason", "setup")


def trade_log(out: Path | str, sid: str, trades: pd.DataFrame) -> dict:
    """Every trade of a record, newest first."""
    t = trades[[c for c in TRADE_COLUMNS if c in trades.columns]].dropna(axis=1, how="all").copy()
    for c in ("entry_date", "exit_date"):
        t[c] = pd.to_datetime(t[c]).dt.strftime("%Y-%m-%d")
    t = t.sort_values(["exit_date", "entry_date"], ascending=False, kind="stable")
    return write_table(out, f"lab/trades/{sid}", t)


# -------------------------------------------------------------------------- strategy pages
def runs_with_detail(fn) -> dict:
    """``{"detail": True}`` for a strategy whose ``run`` can return its full trade list."""
    return {"detail": True} if "detail" in inspect.signature(fn).parameters else {}


def take_details(extras: dict) -> dict:
    """Remove the detail entries from ``extras`` (they are not part of the page's main file)."""
    names = ("all_trades", "trade_log", "formation_log", "prep", "gross_long", "gross_short",
             "npos", "session_log", "stocks")
    return {k: extras.pop(k) for k in names if k in extras}


def _day(x) -> str | None:
    return None if x is None or pd.isna(x) else pd.Timestamp(x).strftime("%Y-%m-%d")


def holdings(targets: pd.DataFrame) -> pd.DataFrame:
    """``date, symbol, weight`` of every holding on each day the book changed: a name came in, went
    out or turned round, or a weight moved by at least ``MIN_CHANGE``. A day on which the book went
    flat is one row without a symbol. Newest first."""
    w = targets.fillna(0.0)
    w = w.where(w.abs() > 1e-9, 0.0)
    step = w.diff()
    step.iloc[0] = w.iloc[0]
    turned = np.sign(w).diff().fillna(np.sign(w)).ne(0)
    w = w[(turned | step.abs().ge(MIN_CHANGE)).any(axis=1)].iloc[::-1]
    rows, cols = np.nonzero(w.to_numpy())
    dates = w.index.strftime("%Y-%m-%d").to_numpy()
    held = pd.DataFrame({"date": dates[rows], "symbol": w.columns.to_numpy()[cols],
                         "weight": w.to_numpy()[rows, cols], "_row": rows})
    flat = np.setdiff1d(np.arange(len(w)), rows)
    empty = pd.DataFrame({"date": dates[flat], "symbol": None, "weight": 0.0, "_row": flat})
    parts = [x for x in (held, empty) if len(x)]
    if not parts:
        return held.drop(columns="_row")
    table = pd.concat(parts, ignore_index=True)
    table["_size"] = -table["weight"].abs()
    return table.sort_values(["_row", "_size"], kind="stable").drop(
        columns=["_row", "_size"]).reset_index(drop=True)


def orders(targets: pd.DataFrame, prices: pd.DataFrame, cost_bps: float) -> pd.DataFrame:
    """Every change of a weight of at least ``MIN_CHANGE``: what the engine buys and sells at the
    close, at which price, and what it charges for it (as a share of capital). Newest first."""
    w = targets.fillna(0.0)
    step = w.diff()
    step.iloc[0] = w.iloc[0]
    rows, cols = np.nonzero(step.abs().ge(MIN_CHANGE).to_numpy())
    d = step.to_numpy()[rows, cols]
    px = prices.reindex(index=w.index, columns=w.columns).to_numpy(dtype=float)
    out = pd.DataFrame({
        "date": w.index.strftime("%Y-%m-%d").to_numpy()[rows],
        "symbol": w.columns.to_numpy()[cols], "side": np.where(d > 0, "buy", "sell"),
        "change": d, "weight": w.to_numpy()[rows, cols], "price": px[rows, cols],
        "cost": np.abs(d) * cost_bps / 1e4})
    return out.iloc[::-1].reset_index(drop=True)


def _prices_at(prices: pd.DataFrame, symbols, days) -> np.ndarray:
    """The close of each symbol on each day; NaN where there is none."""
    i = prices.index.get_indexer(pd.DatetimeIndex(pd.to_datetime(pd.Series(list(days)))))
    j = prices.columns.get_indexer(list(symbols))
    return np.where((i >= 0) & (j >= 0), prices.to_numpy(dtype=float)[i, j], np.nan)


BEFORE_COSTS = "Results are before trading costs; the costs are in the list of orders."
AFTER_COSTS = "Results are after trading costs."
TRADE_BASIS = {"opening": AFTER_COSTS, "qullamaggie": AFTER_COSTS}


def round_trips(family: str, details: dict, extras: dict, targets: pd.DataFrame,
                prices: pd.DataFrame) -> pd.DataFrame | None:
    """The strategy's own round trips, all of them; None where its code has no such list."""
    rows: list[dict] = []
    if family == "meanrev_index":
        from .strategies import meanrev_index as mi

        used = [c for c in targets.columns if targets[c].abs().max() > 0]
        for t in mi.trade_list(targets[used], prices[used].pct_change(fill_method=None)):
            rows.append({"symbol": t["ticker"], "side": t["side"], "entry_date": _day(t["entry"]),
                         "exit_date": None if t["open"] else _day(t["exit"]), "days": t["days"],
                         "weight": t["size"], "ret": t["ret"]})
    elif family == "residual_reversal" and "all_trades" in details:
        names, idx = details["stocks"], targets.index
        for j, e, x, side, ret in details["all_trades"]:
            rows.append({"symbol": names[j], "side": side, "entry_date": _day(idx[e]),
                         "exit_date": _day(idx[x]), "days": int(x - e), "ret": ret})
    elif family == "pairs":
        for p in extras["pairs"]:
            s = p["series"]
            pos, pnl = s["position"].fillna(0.0), s["pnl"]
            change = np.flatnonzero(pos.ne(pos.shift(1).fillna(0.0)).to_numpy())
            for k, i in enumerate(change):
                if pos.iloc[i] == 0:
                    continue
                last = i == change[-1]
                x = len(pos) - 1 if last else change[k + 1]
                rows.append({"symbol": p["pair"], "side": int(pos.iloc[i]),
                             "entry_date": _day(pos.index[i]),
                             "exit_date": None if last else _day(pos.index[x]),
                             "days": int(x - i), "book_ret": float(pnl.iloc[x] / pnl.iloc[i] - 1)})
    elif "trade_log" in details:                     # pairs with discovery
        rows = [{"symbol": f"{t['a']}/{t['b']}", "side": 1 if t["side"] == "long_a" else -1,
                 "entry_date": t["entry"],
                 "exit_date": t["exit"], "days": t["days"], "ret": t["ret"],
                 "exit_reason": t["reason"]} for t in details["trade_log"]]
    elif "all_trades" in details:                    # pullback, breakout swing
        rows = [{"symbol": t["ticker"], "side": t.get("side", 1), "entry_date": t["entry"],
                 "exit_date": t["exit"], "days": t["days"], "weight": t.get("weight"),
                 "ret": t.get("ret"), "r_multiple": t.get("r_mult"),
                 "exit_reason": t["reason"], "setup": t.get("setup")}
                for t in details["all_trades"]]
    elif "session_log" in details:                   # opening range: one trade a day at most
        log = details["session_log"]
        t = log[log["side"] != 0]
        return pd.DataFrame({
            "side": np.where(t["side"] > 0, "long", "short"),
            "entry_date": t.index.strftime("%Y-%m-%d"), "exit_date": t.index.strftime("%Y-%m-%d"),
            "entry_price": t["entry"], "stop": t["stop"], "exit_price": t["exit"],
            "cost": t["cost_unit"], "ret": t["ret_unit"], "r_multiple": t["r_net"],
            "exit_reason": t["reason"]}).iloc[::-1].reset_index(drop=True)
    else:
        return None
    table = pd.DataFrame(rows, columns=["symbol", "side", "entry_date", "exit_date", "days",
                                        "weight", "ret", "book_ret", "r_multiple", "exit_reason",
                                        "setup"])
    table["side"] = np.where(pd.to_numeric(table["side"]) > 0, "long", "short")
    legs = ("a", "b") if family in ("pairs", "pairs_auto") else ("",)
    for k, leg in enumerate(legs):       # breakout swing fills during the day: no price here
        names = table["symbol"].str.split("/").str[k] if leg else table["symbol"]
        for side in ("entry", "exit") if family != "qullamaggie" else ():
            table[f"{leg}{'_' if leg else ''}{side}_price"] = _prices_at(
                prices, names, table[f"{side}_date"])
    first = ["symbol", "side", "entry_date", "exit_date", "days",
             *(c for c in table.columns if c.endswith("_price"))]
    table = table[[*first, *(c for c in table.columns if c not in first)]]
    table = table.dropna(axis=1, how="all") if len(table) else table
    return table.iloc[::-1].reset_index(drop=True)


PRICE_NOTE = "daily closes adjusted for splits and dividends, as this build calculates with them"


def strategy_pages(out: Path | str, sid: str, family: str, targets: pd.DataFrame,
                   prices: pd.DataFrame, cost_bps: float, details: dict, extras: dict,
                   own_fills: bool = False) -> dict:
    """The full history of one strategy of this build, written below ``strategies/full``. Entries
    are null where the strategy has nothing of the kind. ``own_fills``: the strategy simulates its
    own fills, so the engine's orders at the close do not describe it."""
    base = f"strategies/full/{sid}"
    full: dict = {"holdings": None, "trades": None, "orders": None, "prices": None,
                  "min_change": MIN_CHANGE, "price_note": PRICE_NOTE,
                  "trade_basis": TRADE_BASIS.get(family, BEFORE_COSTS)}
    trips = round_trips(family, details, extras, targets, prices)
    if trips is not None and len(trips):
        full["trades"] = write_table(out, f"{base}/trades", trips)
    if not targets.shape[1]:
        return full
    used = [c for c in targets.columns if targets[c].abs().max() > 1e-9]
    if not used:
        return full
    targets = targets[used]
    full["holdings"] = write_table(out, f"{base}/holdings", holdings(targets))
    if not own_fills:
        full["orders"] = write_table(out, f"{base}/orders", orders(targets, prices, cost_bps))
    first = targets.abs().sum(axis=1).gt(0).idxmax()
    full["prices"] = {}
    folder = Path(out) / "strategies" / "full" / "prices"
    folder.mkdir(parents=True, exist_ok=True)
    for t in used:
        name = t.replace("^", "_").replace("/", "_")
        full["prices"][t] = f"strategies/full/prices/{name}.json"
        path = folder / f"{name}.json"
        if not path.exists() and t in prices:            # shared by the strategies that hold it
            s = prices[t].dropna()
            path.write_text(json.dumps({"dates": list(s.index.strftime("%Y-%m-%d")),
                                        "close": [round(float(v), 4) for v in s]},
                                       separators=(",", ":")))
    full["first"] = _day(first)
    return full


# ------------------------------------------------------------------------------- radar prices
def bars_payload(ticker: str, frame: pd.DataFrame, source: str) -> dict:
    """Daily bars of one stock or fund as traded (adjusted for splits only), with volume, and the
    close adjusted for dividends too (for returns)."""
    f = frame[frame["close"].notna()]
    factor = (f["close_raw"] / f["close"]).to_numpy(dtype=float)

    def col(values, nd: int = 4) -> list:
        return [round(float(v), nd) if np.isfinite(v) else None
                for v in np.asarray(values, dtype=float)]

    return {"t": ticker, "source": source, "dates": list(f.index.strftime("%Y-%m-%d")),
            **{k: col(f[n] * factor) for k, n in (("o", "open"), ("h", "high"), ("l", "low"))},
            "c": col(f["close_raw"]), "a": col(f["close"]),
            "v": [int(v) if np.isfinite(v) else None for v in f["volume"].astype(float)]}


def write_bars(out: Path | str, frames: dict, source: str) -> dict:
    """``<out>/radar/prices/<ticker>.json`` for every frame; returns what the radar index says."""
    folder = Path(out) / "radar" / "prices"
    folder.mkdir(parents=True, exist_ok=True)
    ends = []
    for t, f in sorted(frames.items()):
        if f is None or not len(f) or not f["close"].notna().any():
            continue
        doc = bars_payload(t, f, source)
        (folder / f"{t}.json").write_text(json.dumps(doc, separators=(",", ":"), allow_nan=False))
        ends.append(doc["dates"][-1])
    return {"n": len(ends), "asof": max(ends, default=None), "source": source}
