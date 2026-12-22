"""Download and clean the factor replication datasets (area ``factors``).

Datasets: ``french`` (Kenneth R. French data library), and further below ``aqr``, ``osap``,
``jkp``. Raw files go to ``data/store/ext/<dataset>/raw`` and tidy tables to ``clean``. Downloaded
files are only parsed as data, never executed. No strategy performance is computed here.

Usage: ``python -I scripts/nl/data/build_factors.py french [--refresh]``
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
import zipfile
from pathlib import Path
from urllib.parse import quote

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import dataset_dir, fetch, save_clean  # noqa: E402

FRENCH_BASE = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/"
FRENCH_MISSING = (-99.99, -999.0)
INTL_REGIONS = ("Developed", "Developed_ex_US", "Europe", "Japan", "Asia_Pacific_ex_Japan",
                "North_America")


# ---------------------------------------------------------------- french: what to download

def french_file_list() -> list[str]:
    """File stems (without ``_CSV.zip``) to download from the ``ftp/`` folder."""
    both = [  # (monthly stem, daily stem)
        ("F-F_Research_Data_Factors", "F-F_Research_Data_Factors_daily"),
        ("F-F_Research_Data_5_Factors_2x3", "F-F_Research_Data_5_Factors_2x3_daily"),
        ("F-F_Momentum_Factor", "F-F_Momentum_Factor_daily"),
        ("F-F_ST_Reversal_Factor", "F-F_ST_Reversal_Factor_daily"),
        ("F-F_LT_Reversal_Factor", "F-F_LT_Reversal_Factor_daily"),
        ("Portfolios_Formed_on_ME", "Portfolios_Formed_on_ME_Daily"),
        ("Portfolios_Formed_on_BE-ME", "Portfolios_Formed_on_BE-ME_Daily"),
        ("Portfolios_Formed_on_OP", "Portfolios_Formed_on_OP_Daily"),
        ("Portfolios_Formed_on_INV", "Portfolios_Formed_on_INV_Daily"),
        ("6_Portfolios_2x3", "6_Portfolios_2x3_daily"),
        ("25_Portfolios_5x5", "25_Portfolios_5x5_Daily"),
        ("6_Portfolios_ME_Prior_12_2", "6_Portfolios_ME_Prior_12_2_Daily"),
        ("25_Portfolios_ME_Prior_12_2", "25_Portfolios_ME_Prior_12_2_Daily"),
        ("10_Portfolios_Prior_12_2", "10_Portfolios_Prior_12_2_Daily"),
        ("6_Portfolios_ME_Prior_1_0", "6_Portfolios_ME_Prior_1_0_Daily"),
        ("25_Portfolios_ME_Prior_1_0", "25_Portfolios_ME_Prior_1_0_Daily"),
        ("10_Portfolios_Prior_1_0", "10_Portfolios_Prior_1_0_Daily"),
        ("6_Portfolios_ME_Prior_60_13", "6_Portfolios_ME_Prior_60_13_Daily"),
        ("10_Portfolios_Prior_60_13", "10_Portfolios_Prior_60_13_Daily"),
    ]
    both += [(f"{n}_Industry_Portfolios", f"{n}_Industry_Portfolios_daily")
             for n in (5, 10, 12, 17, 30, 48, 49)]
    for r in INTL_REGIONS:
        mom = "MOM" if r == "Asia_Pacific_ex_Japan" else "Mom"
        both += [
            (f"{r}_3_Factors", f"{r}_3_Factors_Daily"),
            (f"{r}_5_Factors", f"{r}_5_Factors_Daily"),
            (f"{r}_{mom}_Factor", f"{r}_{mom}_Factor_Daily"),
            (f"{r}_6_Portfolios_ME_Prior_12_2", f"{r}_6_Portfolios_ME_Prior_250_20_daily"),
            (f"{r}_25_Portfolios_ME_Prior_12_2", f"{r}_25_Portfolios_ME_Prior_250_20_daily"),
        ]
    stems = [s for pair in both for s in pair]
    stems += [f"Portfolios_Formed_on_{c}"
              for c in ("E-P", "CF-P", "D-P", "AC", "NI", "BETA", "VAR", "RESVAR")]
    stems += ["Emerging_5_Factors", "Emerging_MOM_Factor",
              "Emerging_Markets_6_Portfolios_ME_Prior_12_2"]
    return stems


def french_key(stem: str) -> str:
    """Stable lower-case file key, e.g. ``f-f_momentum_factor_daily``."""
    return stem.lower()


# ---------------------------------------------------------------- french: parser

def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")


def _table_key(title: str, freq: str) -> tuple[str, str]:
    """(table key, kind) from a French table title. kind: ``return`` or ``raw``."""
    t = " ".join(title.split()).lower()
    if not t or t.startswith("annual factors"):
        return f"factors_{freq}", "return"
    m = re.search(r"(value|equal)[ -]weight(?:ed)? returns", t)
    if m:
        return f"{'vw' if m.group(1) == 'value' else 'ew'}_returns_{freq}", "return"
    if "number of firms" in t:
        return f"n_firms_{freq}", "raw"
    if re.search(r"average (firm size|market cap)", t):
        return f"avg_firm_size_{freq}", "raw"
    m = re.search(r"value[ -]weight(?:ed)? average of (.+?)(?: calculated| as:|$)", t)
    if m:
        return f"vwavg_{_slug(m.group(1))}_{freq}", "raw"
    return f"{_slug(t)[:60]}_{freq}", "raw"


def _fix_column(name: str) -> str:
    """Undo the spreadsheet date artefact in decile headers (``2-Dec`` is ``Dec 2``)."""
    name = name.strip()
    m = re.fullmatch(r"(\d)-Dec", name)
    return f"Dec {m.group(1)}" if m else name


def parse_french_csv(text: str) -> tuple[str, list[dict]]:
    """Split one French CSV into its tables.

    Returns ``(preamble, tables)``; every table is ``{"title", "key", "kind", "freq", "frame"}``
    with a wide float frame indexed by date (period end). Return tables are converted from percent
    to decimal; -99.99 and -999 become NaN in all tables; counts, sizes and ratios keep their units.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    preamble: list[str] = []
    title: list[str] = []
    tables: list[dict] = []
    i, n = 0, len(lines)
    seen_header = False
    while i < n:
        line = lines[i]
        cells = [c.strip() for c in line.split(",")]
        if line.startswith(",") and len(cells) > 1 and any(cells[1:]):
            seen_header = True
            cols = [_fix_column(c) for c in cells[1:]]
            while cols and not cols[-1]:
                cols.pop()
            dates: list[str] = []
            rows: list[list[float]] = []
            i += 1
            while i < n:
                c = [x.strip() for x in lines[i].split(",")]
                if not dates and c == [""]:  # some annual tables have a blank line under it
                    i += 1
                    continue
                if not re.fullmatch(r"\d{4}|\d{6}|\d{8}", c[0]) or len(c) < 2:
                    break
                vals = c[1:]
                while len(vals) > len(cols) and vals[-1] == "":
                    vals.pop()
                if len(vals) != len(cols):
                    raise ValueError(f"row {c[0]}: {len(vals)} values for {len(cols)} columns")
                dates.append(c[0])
                rows.append([float(v) if v else np.nan for v in vals])
                i += 1
            if not dates:
                raise ValueError(f"header without data: {line!r}")
            widths = {len(d) for d in dates}
            if len(widths) != 1:
                raise ValueError(f"mixed date formats in table {title}")
            width = widths.pop()
            freq = {4: "annual", 6: "monthly", 8: "daily"}[width]
            if width == 8:
                idx = pd.to_datetime(dates, format="%Y%m%d")
            elif width == 6:
                idx = pd.to_datetime(dates, format="%Y%m") + pd.offsets.MonthEnd(0)
            else:
                idx = pd.to_datetime(dates, format="%Y") + pd.offsets.YearEnd(0)
            name = " ".join(" ".join(title).split())
            key, kind = _table_key(name, freq)
            arr = np.array(rows, dtype="float64")
            for code in FRENCH_MISSING:
                arr[np.isclose(arr, code, rtol=0, atol=1e-6)] = np.nan
            if kind == "return":
                arr = arr / 100.0
            frame = pd.DataFrame(arr, index=pd.DatetimeIndex(idx, name="date"), columns=cols)
            tables.append({"title": name, "key": key, "kind": kind, "freq": freq, "frame": frame})
            title = []
            continue
        s = line.strip().strip(",").strip()
        if not s:
            if not seen_header:
                preamble += title
            title = []
        elif not s.lower().startswith("copyright"):
            title.append(s)
        i += 1
    if not seen_header:
        raise ValueError("no table found")
    keys = [t["key"] for t in tables]
    if len(set(keys)) != len(keys):
        raise ValueError(f"duplicate table keys {keys}")
    return " ".join(preamble), tables


def to_long(frame: pd.DataFrame) -> pd.DataFrame:
    """Wide date x series frame to tidy (date index, ``series``, ``value``)."""
    n, k = frame.shape
    out = pd.DataFrame(
        {"series": np.tile(np.array(frame.columns, dtype=object), n),
         "value": frame.to_numpy(dtype="float64").reshape(n * k)},
        index=pd.DatetimeIndex(np.repeat(frame.index.to_numpy(), k), name="date"))
    out["series"] = out["series"].astype("str")
    return out


def build_french(refresh: bool = False) -> pd.DataFrame:
    fetch(FRENCH_BASE + "data_library.html", "french", "data_library.html", overwrite=refresh)
    prov = dataset_dir("french") / "provenance.jsonl"
    logged = set()
    if prov.exists():
        logged = {json.loads(x)["file"] for x in prov.read_text().splitlines() if x.strip()}
    records, failed = [], []
    for stem in french_file_list():
        fname = f"{stem}_CSV.zip"
        try:
            # a file present without a provenance record is fetched again, so that all are logged
            p = fetch(f"{FRENCH_BASE}ftp/{fname}", "french", fname,
                      overwrite=refresh or f"raw/{fname}" not in logged)
            with zipfile.ZipFile(p) as z:
                members = z.namelist()
                if len(members) != 1:
                    raise ValueError(f"expected one member, got {members}")
                text = z.read(members[0]).decode("latin-1")
            preamble, tables = parse_french_csv(text)
        except Exception as exc:  # report every failure, keep going
            failed.append((stem, repr(exc)))
            print("FAILED", stem, repr(exc), flush=True)
            if "403" in repr(exc):
                raise
            continue
        vintage = re.search(r"\b(20\d{4})\s+(?:CRSP|Bloomberg)", preamble)
        for t in tables:
            key = f"{french_key(stem)}__{t['key']}"
            save_clean(to_long(t["frame"]), "french", key)
            fr = t["frame"]
            records.append({
                "table": key, "file": french_key(stem), "kind": t["kind"], "freq": t["freq"],
                "title": t["title"], "n_series": fr.shape[1], "n_dates": fr.shape[0],
                "first": fr.index.min(), "last": fr.index.max(),
                "nan_share": float(np.isnan(fr.to_numpy()).mean()),
                "vintage": vintage.group(1) if vintage else "", "preamble": preamble})
        print(stem, [t["key"] for t in tables], flush=True)
    manifest = pd.DataFrame(records)
    save_clean(manifest, "french", "_tables")
    (dataset_dir("french") / "clean" / "_failed.json").write_text(json.dumps(failed))
    if not failed:  # drop tables of an earlier parser version so none can be read by mistake
        for p in (dataset_dir("french") / "clean").glob("*__*.parquet"):
            if p.stem not in set(manifest["table"]):
                p.unlink()
    print(f"french: {len(manifest)} tables, {len(failed)} failed files")
    return manifest


# ---------------------------------------------------------------- aqr

AQR_BASE = "https://www.aqr.com/-/media/AQR/Documents/Insights/Data-Sets/"
AQR_FILES = (
    "Time-Series-Momentum-Factors-Monthly",
    "Time-Series-Momentum-Original-Paper-Data",
    "Century-of-Factor-Premia-Monthly",
    "Value-and-Momentum-Everywhere-Factors-Monthly",
    "Value-and-Momentum-Everywhere-Portfolios-Monthly",
    "Value-and-Momentum-Everywhere-Original-Paper-Data",
    "Betting-Against-Beta-Equity-Factors-Monthly",
    "Betting-Against-Beta-Equity-Factors-Daily",
    "Betting-Against-Beta-Original-Paper-Data",
    "Quality-Minus-Junk-Factors-Monthly",
    "Quality-Minus-Junk-Factors-Daily",
    "Quality-Minus-Junk-10-QualitySorted-Portfolios-Monthly",
    "Quality-Minus-Junk-Six-Portfolios-Formed-on-Size-and-Quality-Monthly",
    "The-Devil-in-HMLs-Details-Factors-Monthly",
    "The-Devil-in-HMLs-Details-Factors-Daily",
    "Commodities-for-the-Long-Run-Index-Level-Data-Monthly",
    "Commodities-for-the-Long-Run-Original-Paper-Data",
    "Momentum-Indices-Monthly",
)


def aqr_key(name: str) -> str:
    return _slug(name)


def _cell_date(v) -> pd.Timestamp | None:
    """A date in the first column of an AQR sheet, else None."""
    if isinstance(v, (dt.datetime, dt.date)):
        return pd.Timestamp(v).normalize()
    if isinstance(v, (int, str)):
        s = str(v).strip()
        for pat, fmt in ((r"\d{1,2}/\d{1,2}/\d{4}", "%m/%d/%Y"),
                         (r"\d{4}-\d{2}-\d{2}( 00:00:00)?", "%Y-%m-%d"),
                         (r"(18|19|20)\d{2}(0[1-9]|1[0-2])", "%Y%m")):
            if re.fullmatch(pat, s):
                d = pd.to_datetime(s[:10], format=fmt)
                return d + pd.offsets.MonthEnd(0) if fmt == "%Y%m" else d
    return None


def _text(v) -> str:
    return "" if v is None else " ".join(str(v).split())


def _column_names(header: list, groups: list[list]) -> list[str]:
    """Header names; names used twice are prefixed with the forward-filled group labels."""
    names = [_text(c) for c in header]
    labels = []
    for row in groups:
        filled, last = [], ""
        for i in range(len(names)):
            last = _text(row[i]) if i < len(row) and _text(row[i]) else last
            filled.append(last)
        labels.append(filled)
    used = [n for n in names[1:] if n]
    if len(set(used)) != len(used):
        names = [" | ".join([g[i] for g in labels if g[i]] + [n]) if n else ""
                 for i, n in enumerate(names)]
    used = [n for n in names[1:] if n]
    if len(set(used)) != len(used):
        raise ValueError(f"column names stay ambiguous: {used}")
    return names


def parse_aqr_sheet(rows) -> dict | None:
    """One AQR sheet (iterable of value tuples) to ``{"values", "labels", "stopped"}``.

    Returns None when the sheet holds no dated rows (notes, disclosures). Only the block of
    columns left of the first unnamed column is read (some sheets carry an annual table to the
    right). Numbers stay as given (returns are already decimal); text cells go to ``labels``.
    """
    head: list[list] = []
    names: list[str] = []
    cols: list[int] = []
    dates, num, lab = [], [], []
    stopped = 0
    for row in rows:
        row = list(row)
        d = _cell_date(row[0]) if row else None
        if not cols:
            if d is None:
                if any(_text(c) for c in row):
                    head = [*head[-5:], row]
                continue
            if not head:
                raise ValueError("data without a header row")
            header = head[-1]
            last = 0
            for i in range(1, len(header)):
                if _text(header[i]):
                    last = i
                elif last:
                    break
            if not last:
                raise ValueError("empty header row")
            groups = [r[: last + 1] for r in head[-4:-1] if not _text(r[0])
                      and any(isinstance(c, str) and c.strip() for c in r[1: last + 1])]
            names = _column_names(header[: last + 1], groups)
            cols = [i for i in range(1, last + 1) if names[i]]
        if d is None:
            stopped += 1 if any(_text(c) for c in row) else 0
            continue
        nums, texts = [], []
        for i in cols:
            v = row[i] if i < len(row) else None
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                nums.append(float(v))
                texts.append(None)
                continue
            t = _text(v)
            try:
                nums.append(float(t) if t else np.nan)
                texts.append(None)
            except ValueError:
                nums.append(np.nan)
                texts.append(None if t.startswith("#") else t)
        dates.append(d)
        num.append(nums)
        lab.append(texts)
    if not cols:
        return None
    idx = pd.DatetimeIndex(dates, name="date")
    columns = [names[i] for i in cols]
    values = pd.DataFrame(np.array(num, dtype="float64"), index=idx, columns=columns)
    labels = pd.DataFrame(lab, index=idx, columns=columns)
    monthly = len(idx) > 2 and np.median(np.diff(idx.values).astype("timedelta64[D]")
                                         .astype(int)) > 20
    if monthly:
        values.index = labels.index = pd.DatetimeIndex(idx + pd.offsets.MonthEnd(0), name="date")
    values = values.dropna(axis=1, how="all").dropna(axis=0, how="all")
    labels = labels.dropna(axis=1, how="all")
    return {"values": values, "labels": labels, "stopped": stopped,
            "freq": "monthly" if monthly else "daily"}


def build_aqr(refresh: bool = False) -> pd.DataFrame:
    import openpyxl

    records, failed = [], []
    for name in AQR_FILES:
        try:
            p = fetch(f"{AQR_BASE}{name}.xlsx", "aqr", f"{name}.xlsx", timeout=300,
                      overwrite=refresh)
            wb = openpyxl.load_workbook(p, read_only=True, data_only=True)
            for ws in wb.worksheets:
                if ws.title.lower() in ("disclosures", "definition", "definitions",
                                        "data sources", "sources and definitions"):
                    continue
                if not hasattr(ws, "iter_rows"):  # chart sheets (navigation tabs)
                    continue
                res = parse_aqr_sheet(ws.iter_rows(values_only=True))
                if res is None:
                    continue
                key = f"{aqr_key(name)}__{_slug(ws.title)}"
                v = res["values"]
                if v.index.duplicated().any():
                    raise ValueError(f"duplicate dates in {key}")
                v = v.sort_index()
                save_clean(to_long(v), "aqr", key)
                if res["labels"].shape[1]:
                    lab = res["labels"].melt(var_name="series", value_name="value",
                                             ignore_index=False).dropna()
                    save_clean(lab.astype("str"), "aqr", key + "_labels")
                records.append({
                    "table": key, "file": aqr_key(name), "sheet": ws.title, "freq": res["freq"],
                    "n_series": v.shape[1], "n_dates": v.shape[0], "first": v.index.min(),
                    "last": v.index.max(), "nan_share": float(np.isnan(v.to_numpy()).mean()),
                    "non_date_rows_after_data": res["stopped"],
                    "labels": res["labels"].shape[1]})
                print(key, v.shape, v.index.min().date(), v.index.max().date(), flush=True)
            wb.close()
        except Exception as exc:
            failed.append((name, repr(exc)))
            print("FAILED", name, repr(exc), flush=True)
            if "403" in repr(exc):
                raise
    manifest = pd.DataFrame(records)
    save_clean(manifest, "aqr", "_tables")
    (dataset_dir("aqr") / "clean" / "_failed.json").write_text(json.dumps(failed))
    print(f"aqr: {len(manifest)} tables, {len(failed)} failed files")
    return manifest


# ---------------------------------------------------------------- osap

OSAP_RELEASE = "Data-Release-2026.10"
OSAP_BASE = "https://huggingface.co/datasets/OpenSourceAP/CrossSection/"
_ALT = "Portfolios/Full Sets Alt/PredictorAltPorts_"
_OP = "Portfolios/Full Sets OP/"
OSAP_ALT = ("Deciles", "DecilesEW", "DecilesVW", "Quintiles", "QuintilesEW", "QuintilesVW",
            "FF93style", "LiqScreen_Price_gt_5", "LiqScreen_ME_gt_NYSE20pct",
            "LiqScreen_NYSEonly", "LiqScreen_VWforce", "HoldPer_1", "HoldPer_3", "HoldPer_6",
            "HoldPer_12")
OSAP_DAILY = ("Predictor", "PredictorVW", "CtsPredictorDecile", "CtsPredictorDecileVW",
              "CtsPredictorQuintile", "CtsPredictorQuintileVW")
OSAP_FILES = (
    ["SignalDoc.csv", "Release Notes 2026.10.md", "storage_checks.txt",
     _OP + "PredictorSummary.xlsx", _OP + "PredictorPortsFull.parquet",
     _OP + "PredictorLSretWide.parquet", "DailyPortfolios/DailyPortSummary.xlsx"]
    + [f"{_ALT}{n}.parquet" for n in OSAP_ALT]
    + [f"DailyPortfolios/{n}.parquet" for n in OSAP_DAILY])


def osap_local_name(remote: str) -> str:
    name = remote.split("/")[-1].replace(" ", "_")
    return "daily_" + name if remote.startswith("DailyPortfolios/") else name


def osap_clean_name(local: str) -> str:
    """Clean table name of a portfolio file, e.g. ``ports_decilesvw`` or ``daily_predictor``."""
    stem = local.removesuffix(".parquet")
    if stem == "PredictorPortsFull":
        return "ports_op"
    if stem.startswith("PredictorAltPorts_"):
        return "ports_" + _slug(stem.removeprefix("PredictorAltPorts_"))
    return _slug(stem)


def osap_batch(tab, monthly: bool):
    """Percent to decimal, date to timestamp (monthly: calendar month end)."""
    import pyarrow as pa
    import pyarrow.compute as pc

    i = tab.schema.get_field_index("ret")
    tab = tab.set_column(i, "ret", pc.divide(tab["ret"].cast(pa.float64()), 100.0))
    j = tab.schema.get_field_index("date")
    d = pd.DatetimeIndex(tab["date"].to_numpy(zero_copy_only=False))
    if monthly:
        d = d + pd.offsets.MonthEnd(0)
    return tab.set_column(j, "date", pa.array(d.as_unit("ms")))


def stream_osap(src: Path, out: Path, monthly: bool) -> dict:
    """Rewrite one portfolio parquet in batches; returns counts and the date range."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    writer, rows, lo, hi, biggest, nans = None, 0, None, None, 0.0, 0
    for batch in pq.ParquetFile(src).iter_batches(batch_size=500_000):
        tab = osap_batch(pa.Table.from_batches([batch]), monthly)
        if writer is None:
            writer = pq.ParquetWriter(tmp, tab.schema, compression="zstd")
        writer.write_table(tab)
        rows += tab.num_rows
        mm = pc.min_max(tab["date"]).as_py()
        lo = mm["min"] if lo is None else min(lo, mm["min"])
        hi = mm["max"] if hi is None else max(hi, mm["max"])
        biggest = max(biggest, pc.max(pc.abs(tab["ret"])).as_py() or 0.0)
        nans += tab["ret"].null_count
    writer.close()
    tmp.replace(out)
    return {"rows": rows, "first": lo, "last": hi, "max_abs_ret": biggest, "null_ret": nans}


def build_osap(refresh: bool = False) -> pd.DataFrame:
    fetch(OSAP_BASE + "raw/main/README.md", "osap", "README_main.md", overwrite=refresh)
    for remote in OSAP_FILES:
        fetch(f"{OSAP_BASE}resolve/{OSAP_RELEASE}/{quote(remote)}", "osap",
              osap_local_name(remote), timeout=900, overwrite=refresh)
    raw = dataset_dir("osap") / "raw"
    records = []
    for remote in OSAP_FILES:
        local = osap_local_name(remote)
        if not local.endswith(".parquet") or local == "PredictorLSretWide.parquet":
            continue
        name = osap_clean_name(local)
        monthly = not local.startswith("daily_")
        info = stream_osap(raw / local, dataset_dir("osap") / "clean" / f"{name}.parquet",
                           monthly)
        records.append({"table": name, "freq": "monthly" if monthly else "daily", **info})
        print(name, info, flush=True)

    wide = pd.read_parquet(raw / "PredictorLSretWide.parquet")
    idx = pd.DatetimeIndex(pd.to_datetime(wide.pop("date"))) + pd.offsets.MonthEnd(0)
    wide = (wide.astype("float64") / 100.0).set_axis(pd.DatetimeIndex(idx, name="date"))
    save_clean(wide, "osap", "ls_op_monthly")
    records.append({"table": "ls_op_monthly", "freq": "monthly", "rows": len(wide),
                    "first": wide.index.min(), "last": wide.index.max(),
                    "max_abs_ret": float(wide.abs().max().max()),
                    "null_ret": int(wide.isna().sum().sum())})

    doc = pd.read_csv(raw / "SignalDoc.csv")
    for col in [c for c, t in doc.dtypes.items() if t.kind == "O"]:
        doc[col] = doc[col].astype("str")
    save_clean(doc, "osap", "signaldoc")
    manifest = pd.DataFrame(records)
    save_clean(manifest, "osap", "_tables")
    print(f"osap: {len(manifest)} tables")
    return manifest


# ---------------------------------------------------------------- jkp

JKP_BASE = "https://data.jkpfactors.com/"


def jkp_file_list() -> list[str]:
    """Files under ``public/`` (without ``.parquet``) as the download page names them."""
    names = []
    for r in ("all_countries", "all_regions", "usa"):
        for t in ("mkt", "all_themes", "all_factors"):
            names += [f"[{r}]_[{t}]_[{f}]_[vw_cap]" for f in ("monthly", "daily")]
    names += [f"[usa]_[{t}]_[{f}]_[{w}]" for t, w in (("all_factors", "vw"),
              ("all_factors", "ew"), ("mkt", "vw")) for f in ("monthly", "daily")]
    names += ["portfolios/[usa]_[all_factors]_[monthly]_[vw_cap]",
              "portfolios/[usa]_[all_factors]_[monthly]_[vw]",
              "portfolios/[usa]_[all_factors]_[daily]_[vw_cap]",
              "industry/[usa]_[ff49]_[monthly]_[vw_cap]",
              "industry/[usa]_[gics]_[monthly]_[vw_cap]"]
    return names


def jkp_local_name(remote: str) -> str:
    """``portfolios/[usa]_[x]`` to ``portfolios__usa_x`` (no brackets or slashes)."""
    return remote.replace("/", "__").replace("[", "").replace("]", "")


def stream_jkp(src: Path, out: Path) -> dict:
    """Copy one JKP parquet with ``date`` as timestamp; returns counts and range."""
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(out.name + ".tmp")
    writer, rows, lo, hi, biggest, nans = None, 0, None, None, 0.0, 0
    value = None
    for batch in pq.ParquetFile(src).iter_batches(batch_size=500_000):
        tab = pa.Table.from_batches([batch])
        j = tab.schema.get_field_index("date")
        tab = tab.set_column(j, "date", tab["date"].cast(pa.timestamp("ms")))
        if writer is None:
            writer = pq.ParquetWriter(tmp, tab.schema, compression="zstd")
            value = next(c for c in ("ret", "ret_vw_cap", "ret_vw", "ret_ew")
                         if c in tab.schema.names)
        writer.write_table(tab)
        rows += tab.num_rows
        mm = pc.min_max(tab["date"]).as_py()
        lo = mm["min"] if lo is None else min(lo, mm["min"])
        hi = mm["max"] if hi is None else max(hi, mm["max"])
        biggest = max(biggest, pc.max(pc.abs(tab[value])).as_py() or 0.0)
        nans += tab[value].null_count
    writer.close()
    tmp.replace(out)
    return {"rows": rows, "first": lo, "last": hi, "max_abs_ret": biggest, "null_ret": nans,
            "value_column": value}


def build_jkp(refresh: bool = False) -> pd.DataFrame:
    fetch("https://jkpfactors.com/data", "jkp", "data_page.html", overwrite=refresh)
    fetch(JKP_BASE + "public/availability.json", "jkp", "availability.json", overwrite=refresh)
    fetch(JKP_BASE + "documents/Documentation.pdf", "jkp", "Documentation.pdf",
          overwrite=refresh)
    fetch("https://github.com/bkelly-lab/jkp-data/raw/main/src/jkp/data/resources/"
          "factor_details.xlsx", "jkp", "factor_details.xlsx", overwrite=refresh)
    fetch(JKP_BASE + "public/other/nyse_cutoffs.csv", "jkp", "nyse_cutoffs.csv",
          overwrite=refresh)
    records = []
    for remote in jkp_file_list():
        name = jkp_local_name(remote)
        src = fetch(f"{JKP_BASE}public/{quote(remote)}.parquet", "jkp", f"{name}.parquet",
                    timeout=1200, overwrite=refresh)
        info = stream_jkp(src, dataset_dir("jkp") / "clean" / f"{name}.parquet")
        records.append({"table": name, **info})
        print(name, info, flush=True)
    manifest = pd.DataFrame(records)
    save_clean(manifest, "jkp", "_tables")
    print(f"jkp: {len(manifest)} tables")
    return manifest


BUILDERS = {"french": build_french, "aqr": build_aqr, "osap": build_osap, "jkp": build_jkp}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("datasets", nargs="+", choices=sorted(BUILDERS))
    ap.add_argument("--refresh", action="store_true", help="download again")
    args = ap.parse_args(argv)
    for d in args.datasets:
        BUILDERS[d](args.refresh)


if __name__ == "__main__":
    main()
