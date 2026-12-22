"""The paths the sleeve teams saved (C15): net returns per cell and of the average, and held
weights (start of each day) where a team left them.

Every read is cut at ``end`` before anything leaves. ``period`` "locked" is for run_locked.py
only, inside the one locked read of this candidate.
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd
from bench import engine, prereg, registry, validate

AVERAGE = "average"
PERIODS = ("dev", "locked")


def store_results() -> Path:
    root = os.environ.get("QUANTDESK_STORE")
    if not root:
        raise ValueError("set QUANTDESK_STORE")
    return Path(root) / "nl_results"


def candidate_of(name: str) -> str:
    return "rb_core" if name == "rb_core_no_gold" else name


def cell_keys(name: str) -> list[str]:
    grid = prereg.load(candidate_of(name)).grid
    return [engine.combo_key(c) for c in validate.grid_cells(grid)]


def _mom_file(key: str) -> str:
    cell = next(c for c in validate.grid_cells(prereg.load("mom_div").grid)
                if engine.combo_key(c) == key)
    return f"cell_{cell['signal']}_n{cell['n']}"


def locate(name: str, period: str) -> list[Path]:
    """The files that hold the saved net paths of ``name``. tsy_eom and muni_cef_january write
    their locked CSV to their results folder; a copy in the store is taken first."""
    if period not in PERIODS:
        raise ValueError(f"period: one of {PERIODS}")
    root = store_results()
    if name in ("rb_core", "rb_core_no_gold"):
        return [root / "rb_core" / f"{period}_daily.parquet"]
    if name == "xa_trend":
        return [root / "xa_trend" / f"{period}_daily.parquet"]
    if name == "mom_div":
        folder = root / "mom_div" / period / "daily"
        return [folder / f"{_mom_file(k)}.parquet" for k in cell_keys(name)] + [
            folder / "grid_average.parquet"]
    if name == "crypto_trend":
        folder = root / "crypto_trend"
        return [(folder if period == "dev" else folder / "locked") / "trend_daily.parquet"]
    if name in ("tsy_eom", "muni_cef_january"):
        if period == "dev":
            return [root / name / "dev_net.parquet"]
        stored = root / name / "locked_daily.csv"
        return [stored if stored.exists()
                else registry.research_dir() / "results" / name / "locked_daily.csv"]
    raise ValueError(f"no saved paths for {name!r}")


def _parquet(path: Path, end, **kwargs) -> pd.DataFrame:
    """Rows dated up to ``end``; the filter is applied by the reader of the file."""
    frame = pd.read_parquet(path, filters=[("date", "<=", pd.Timestamp(end))], **kwargs)
    if "date" in frame.columns:
        frame = frame.set_index("date")
    frame.index = pd.DatetimeIndex(frame.index).as_unit("ns")
    return frame.rename_axis("date")


def _csv(path: Path, end) -> pd.DataFrame:
    frame = pd.read_csv(path, parse_dates=["date"])
    return frame[frame.date <= pd.Timestamp(end)].set_index("date")


def net(name: str, period: str, end) -> dict[str, pd.Series]:
    """``{combo_key of a cell or "average": net}``, as far as the team saved it."""
    paths, keys = locate(name, period), cell_keys(name)
    if name in ("rb_core", "rb_core_no_gold", "xa_trend"):
        table = _parquet(paths[0], end)
        if name == "xa_trend":
            part = {AVERAGE: AVERAGE, **{k: f"cell:{k}" for k in keys}}
            return {k: table.loc[table["series"] == v, "net"] for k, v in part.items()}
        book = table[table["book"] == ("no_gold" if name == "rb_core_no_gold" else "rule")]
        return {k: book.loc[book["cell"] == k, "net"] for k in (*keys, AVERAGE)}
    if name == "mom_div":
        return {k: _parquet(p, end, columns=["net", "date"])["net"]
                for k, p in zip((*keys, AVERAGE), paths, strict=True)}
    if name == "crypto_trend":
        table = _parquet(paths[0], end)
        return {k: table[(k, "net")] for k in (*keys, AVERAGE)}
    if period == "dev":
        table = _parquet(paths[0], end)
        return {k: table[k] for k in (*keys, AVERAGE)}
    table = _csv(paths[0], end)
    if name == "tsy_eom":  # the grid average only
        return {AVERAGE: table["net"]}
    wide = {"grid_average": AVERAGE, **{k: k for k in keys}}
    return {v: table.loc[table["path"] == k, "net"] for k, v in wide.items()}


def gaps(ours: dict[str, pd.Series], theirs: dict[str, pd.Series], *,
         start=None) -> tuple[float, int]:
    """Largest absolute difference over every saved path, on every saved day from ``start``, and
    the number of days compared. A saved day we lack, or a path we lack, raises."""
    worst, days = 0.0, 0
    for key, saved in theirs.items():
        saved = saved if start is None else saved.loc[pd.Timestamp(start):]
        if key not in ours:
            raise ValueError(f"no rebuilt path for {key}")
        mine = ours[key].reindex(saved.index)
        if not len(saved) or mine.isna().any() or saved.isna().any():
            raise ValueError(f"{key}: {len(saved)} saved days, {int(mine.isna().sum())} of them "
                             "not rebuilt")
        worst = max(worst, float((mine - saved).abs().max()))
        days = max(days, len(saved))
    return worst, days


# ------------------------------------------------------------------- held weights (dev only)
def held(name: str, end) -> dict[str, pd.DataFrame]:
    """``{cell key or "average": weights at the start of each day}`` of the development run."""
    root, keys = store_results(), cell_keys(name)
    if name in ("rb_core", "rb_core_no_gold", "xa_trend"):
        path = (root / "rb_core" / "dev_weights.parquet" if name != "xa_trend"
                else root / "xa_trend" / "dev_held.parquet")
        table = _parquet(path, end)
        table = table[table["kind"] == "held"]
        if name == "xa_trend":
            part = {AVERAGE: AVERAGE, **{k: f"cell:{k}" for k in keys}}
            return {k: table[table["series"] == v].drop(columns=["series", "kind"])
                    for k, v in part.items()}
        book = table[table["book"] == ("no_gold" if name == "rb_core_no_gold" else "rule")]
        return {k: book[book["cell"] == k].drop(columns=["book", "cell", "kind"])
                for k in (*keys, AVERAGE)}
    if name == "mom_div":
        folder = root / "mom_div" / "dev" / "held"
        files = [*(_mom_file(k) for k in keys), "grid_average"]
        return {k: _parquet(folder / f"{f}.parquet", end)
                for k, f in zip((*keys, AVERAGE), files, strict=True)}
    if name == "crypto_trend":
        table = _parquet(root / name / "trend_held.parquet", end)
        return {k: table[k] for k in (*keys, AVERAGE)}
    table = _parquet(root / name / "dev_held.parquet", end)
    # column names are tuples written as text: "('<cell>', '<ticker>')"
    table.columns = pd.MultiIndex.from_tuples(
        [_pair(c) for c in table.columns])
    return {k: table[k] for k in table.columns.get_level_values(0).unique()}


def _pair(column) -> tuple[str, str]:
    if isinstance(column, tuple):
        return column
    import ast

    return ast.literal_eval(column)
