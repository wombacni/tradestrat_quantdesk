"""Tidy tables and checks of the sets downloaded by ``build_archive.py`` (no strategy figures).

``clean(group)`` writes ``<ext>/<dataset>/clean/*.parquet``; ``check(group)`` writes
``clean/checks.json`` and prints it. Curves are long tables: ``date, curve, maturity, yield_pct``
with ``yield_pct`` in the publisher's own compounding (see each sheet).
"""

from __future__ import annotations

import io
import json
import re
import zipfile

import common
import numpy as np
import openpyxl
import pandas as pd
from build_long import par_bond_returns

TR_YEARS = (2, 5, 10, 30)
MAX_GAP_DAYS = 10  # a return over a longer hole in a daily curve is dropped


def _raw(dataset: str, name: str):
    return common.dataset_dir(dataset) / "raw" / name


def _fred(series: str) -> pd.Series:
    f = common.read_clean("fx_rates", "fred")
    return f.loc[f.series == series, "value"].sort_index()


def _save_checks(dataset: str, res: dict) -> None:
    out = common.dataset_dir(dataset) / "clean" / "checks.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(dataset, json.dumps(res, default=str))


# ---------------------------------------------------------------- curves
def to_semiannual(y_pct: pd.Series, compounding: str) -> pd.Series:
    """A yield in percent restated with semiannual compounding, as ``par_bond_returns`` needs."""
    y = y_pct / 100
    if compounding == "continuous":
        return 200 * np.expm1(y / 2)
    if compounding == "annual":
        return 200 * ((1 + y) ** 0.5 - 1)
    if compounding == "semiannual":
        return y_pct
    raise ValueError(compounding)


def constant_maturity_returns(yields_pct: pd.Series, years: int, compounding: str,
                              monthly: bool = False) -> pd.DataFrame:
    """COMPUTED total return of a constant-maturity par bond (the desk's 10-year method,
    ``build_long.par_bond_returns``). A zero yield is nudged by 1e-6 percent, because the
    formula divides by the yield."""
    y = to_semiannual(yields_pct.dropna(), compounding)
    y = y.mask(y.abs() < 1e-6, 1e-6)
    out = par_bond_returns(y, years=years)
    if not monthly:
        gap = y.index.to_series().diff().dt.days.reindex(out.index)
        out = out[gap <= MAX_GAP_DAYS]
    return out


def tr_table(curve: pd.DataFrame, compounding: str, maturities=TR_YEARS) -> pd.DataFrame:
    """Returns at each of ``maturities`` for one curve of the long format."""
    parts = []
    for m in maturities:
        y = curve.loc[curve.maturity == m].set_index("date").yield_pct.sort_index()
        if y.notna().sum() < 2:
            continue
        r = constant_maturity_returns(y, m, compounding)
        r.index.name = "date"
        parts.append(r.reset_index().assign(maturity=m, computed=True))
    return pd.concat(parts, ignore_index=True)


def _long(wide: pd.DataFrame, curve: str) -> pd.DataFrame:
    """date-indexed, maturity-columned frame -> long rows without missing values."""
    s = wide.rename_axis(index="date", columns="maturity").stack().dropna()
    return s.rename("yield_pct").reset_index().assign(curve=curve)[
        ["date", "curve", "maturity", "yield_pct"]]


def clean_gsw() -> None:
    lines = _raw("ust_gsw", "feds200628.csv").read_text().splitlines()
    head = next(i for i, x in enumerate(lines) if x.startswith("Date,"))
    d = pd.read_csv(io.StringIO("\n".join(lines[head:])), na_values=["NA", -999.99],
                    index_col="Date", parse_dates=True).sort_index()
    common.save_clean(d, "ust_gsw", "gsw_all_columns")
    parts, rets = [], []
    for prefix, curve, comp in (("SVENPY", "par", "semiannual"), ("SVENY", "zero", "continuous")):
        cols = [c for c in d.columns if re.fullmatch(prefix + r"\d\d", c)]
        w = d[cols].set_axis([int(c[-2:]) for c in cols], axis=1).astype(float)
        parts.append(_long(w, curve))
        if curve == "par":
            rets = tr_table(parts[-1], comp)
    common.save_clean(pd.concat(parts, ignore_index=True), "ust_gsw", "curve")
    common.save_clean(rets, "ust_gsw", "total_return_computed")


def clean_jgb() -> None:
    frames = []
    for name in ("jgbcme_all.csv", "jgbcme_current.csv"):
        text = _raw("jgb_mof", name).read_bytes().decode("utf-8", "replace")
        rows = [x for x in text.splitlines() if re.match(r"^(Date|\d{4}/\d)", x)]
        frames.append(pd.read_csv(io.StringIO("\n".join(rows)), na_values="-", index_col="Date"))
    d = pd.concat(frames)
    d.index = pd.to_datetime(d.index, format="%Y/%m/%d")
    d = d[~d.index.duplicated(keep="last")].sort_index()
    d.columns = [int(c.rstrip("Y")) for c in d.columns]
    c = _long(d.astype(float), "jgb_compound_yield")
    common.save_clean(c, "jgb_mof", "curve")
    common.save_clean(tr_table(c, "semiannual"), "jgb_mof", "total_return_computed")


def _boe_spot(path, member_filter: str) -> pd.DataFrame:
    """The spot curve sheet of every workbook in one Bank of England archive."""
    out = []
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if member_filter not in name:
                continue
            wb = openpyxl.load_workbook(io.BytesIO(z.read(name)), read_only=True, data_only=True)
            sheet = next(s for s in wb.sheetnames if re.fullmatch(r"\d\. .*spot curve", s))
            years: list = []
            rows, dates = [], []
            for r in wb[sheet].iter_rows(values_only=True):
                if r and r[0] == "years:":
                    years = [None if v is None else round(float(v), 4) for v in r[1:]]
                elif r and hasattr(r[0], "year"):
                    dates.append(r[0])
                    rows.append([v if isinstance(v, int | float) else np.nan
                                 for v in r[1:len(years) + 1]])
            keep = [i for i, v in enumerate(years) if v is not None]
            w = pd.DataFrame(rows, index=pd.DatetimeIndex(dates))
            w = w.reindex(columns=keep).set_axis([years[i] for i in keep], axis=1)
            out.append(w.astype(float))
            wb.close()
    d = pd.concat(out).sort_index()
    return d[~d.index.duplicated(keep="last")]


def clean_boe() -> None:
    gilt = _long(_boe_spot(_raw("boe_curves", "glcnominalddata.zip"), "Nominal daily"),
                 "gilt_nominal_spot")
    ois = _long(_boe_spot(_raw("boe_curves", "oisddata.zip"), "OIS daily"), "ois_spot")
    common.save_clean(pd.concat([gilt, ois], ignore_index=True), "boe_curves", "curve")
    common.save_clean(tr_table(gilt, "continuous"), "boe_curves", "total_return_computed")


def bund_maturity(code: str) -> float:
    """``R005X`` -> 0.5, ``R01XX`` -> 1, ``R105X`` -> 10.5 (residual maturity in years)."""
    m = re.fullmatch(r"R(\d\d)([5X])X", code)
    return int(m.group(1)) + (0.5 if m.group(2) == "5" else 0.0)


def clean_bund() -> None:
    d = pd.read_csv(_raw("bund_curve", "bbsis_zero_curve_daily.csv"), encoding="utf-8-sig",
                    dtype=str)
    d = d[d.iloc[:, 0].str.match(r"^\d{4}-\d\d-\d\d$", na=False)]
    d.index = pd.DatetimeIndex(d.iloc[:, 0])
    cols = [c for c in d.columns[1:] if not c.endswith("_FLAGS")]
    w = d[cols].apply(pd.to_numeric, errors="coerce")
    w.columns = [bund_maturity(c.split(".")[9]) for c in cols]
    c = _long(w[sorted(w.columns)].sort_index(), "bund_zero_svensson")
    common.save_clean(c, "bund_curve", "curve")
    common.save_clean(tr_table(c, "annual"), "bund_curve", "total_return_computed")


def clean_curves() -> None:
    clean_gsw()
    clean_jgb()
    clean_boe()
    clean_bund()


def _diff_stats(a: pd.Series, b: pd.Series) -> dict:
    j = pd.concat([a, b], axis=1, keys=["a", "b"], sort=True).dropna()
    d = j.a - j.b
    return {"from": str(j.index[0].date()), "to": str(j.index[-1].date()), "n": len(j),
            "median_diff": round(float(d.median()), 3),
            "median_abs_diff": round(float(d.abs().median()), 3),
            "p99_abs_diff": round(float(d.abs().quantile(0.99)), 3),
            "max_abs_diff": round(float(d.abs().max()), 3),
            "max_date": str(d.abs().idxmax().date())}


def curve_checks(dataset: str) -> dict:
    c = common.read_clean(dataset, "curve")
    res: dict = {"rows": len(c)}
    for name, g in c.groupby("curve"):
        days = pd.DatetimeIndex(sorted(g.date.unique()))
        gaps = days.to_series().diff().dt.days
        wide = g.pivot_table(index="date", columns="maturity", values="yield_pct")
        jumps = wide.diff().abs()
        res[name] = {
            "first": str(days[0].date()), "last": str(days[-1].date()), "days": len(days),
            "duplicates": int(g.duplicated(["date", "maturity"]).sum()),
            "max_gap_days": int(gaps.max()), "gaps_over_7d": int((gaps > 7).sum()),
            "min_pct": round(float(g.yield_pct.min()), 3),
            "max_pct": round(float(g.yield_pct.max()), 3),
            "daily_moves_over_75bp": int((jumps > 0.75).sum().sum()),
            "first_day_by_maturity": {
                str(m): str(wide[m].first_valid_index().date())
                for m in TR_YEARS if m in wide}}
    t = common.read_clean(dataset, "total_return_computed")
    res["total_return"] = {
        str(m): {"first": str(g.date.min().date()), "days": len(g),
                 "max_abs_daily_pct": round(float(g.ret.abs().max() * 100), 2)}
        for m, g in t.groupby("maturity")}
    return res


def check_curves() -> None:
    def at(dataset: str, curve: str, m: float) -> pd.Series:
        c = common.read_clean(dataset, "curve")
        return c[(c.curve == curve) & (c.maturity == m)].set_index("date").yield_pct.sort_index()

    res = curve_checks("ust_gsw")
    for m, sid in ((2, "DGS2"), (5, "DGS5"), (10, "DGS10"), (30, "DGS30")):
        res[f"par{m}_minus_{sid}_pct_points"] = _diff_stats(at("ust_gsw", "par", m), _fred(sid))
    ust = common.read_clean("long_history", "ust10_return_from_yield").ret
    t = common.read_clean("ust_gsw", "total_return_computed")
    own = t[t.maturity == 10].set_index("date").ret
    j = pd.concat([own, ust], axis=1, keys=["gsw", "dgs"], sort=True).dropna()
    m = (1 + j).resample("ME").prod() - 1
    res["tr10_vs_desk_dgs10_series"] = {
        "daily_corr": round(float(j.gsw.corr(j.dgs)), 4),
        "monthly_corr": round(float(m.gsw.corr(m.dgs)), 4),
        "monthly_median_abs_diff_pct": round(float((m.gsw - m.dgs).abs().median() * 100), 3)}
    _save_checks("ust_gsw", res)
    for ds, curve, sid in (("jgb_mof", "jgb_compound_yield", "IRLTLT01JPM156N"),
                           ("boe_curves", "gilt_nominal_spot", "IRLTLT01GBM156N"),
                           ("bund_curve", "bund_zero_svensson", "IRLTLT01DEM156N")):
        res = curve_checks(ds)
        ref = _fred(sid)
        ref.index = ref.index.to_period("M")
        y = at(ds, curve, 10)
        ours = y.groupby(y.index.to_period("M")).mean()
        j = pd.concat([ours, ref], axis=1, keys=["a", "b"], sort=True).dropna()
        j.index = j.index.to_timestamp("M")
        res[f"10y_month_mean_minus_{sid}_pct_points"] = _diff_stats(j.a, j.b)
        _save_checks(ds, res)


# ---------------------------------------------------------------- BIS policy rates
def differential_vs_usd(rates: pd.DataFrame, base: str = "US") -> pd.DataFrame:
    """``diff = rate(area, t) - rate(US, last US value on or before t)``, percentage points."""
    us = rates[rates.area == base].set_index("date").rate.sort_index()
    out = []
    for _, g in rates[rates.area != base].groupby("area"):
        g = g.sort_values("date")
        g = g.assign(usd_rate=us.reindex(g.date, method="ffill").to_numpy())
        out.append(g.assign(diff_vs_usd=g.rate - g.usd_rate))
    return pd.concat(out, ignore_index=True).dropna(subset=["diff_vs_usd"])


def clean_rates() -> None:
    cols = ["FREQ:Frequency", "REF_AREA:Reference area", "TIME_PERIOD:Time period or range",
            "OBS_VALUE:Observation Value"]
    with zipfile.ZipFile(_raw("bis_policy_rates", "WS_CBPOL_csv_flat.zip")) as z:
        with z.open(z.namelist()[0]) as fh:
            d = pd.read_csv(fh, usecols=cols, dtype=str)[cols]
    d.columns = ["freq", "area", "period", "rate"]
    d["rate"] = pd.to_numeric(d.rate, errors="coerce")
    d = d.dropna(subset=["rate"])
    d["area_name"] = d.area.str.split(": ").str[1]
    d["area"] = d.area.str.split(":").str[0]
    for freq, name in (("D", "daily"), ("M", "monthly")):
        g = d[d.freq.str.startswith(freq)]
        date = pd.to_datetime(g.period)
        if freq == "M":
            date = date + pd.offsets.MonthEnd(0)
        g = g.assign(date=date)[["date", "area", "area_name", "rate"]]
        g = g.sort_values(["area", "date"]).reset_index(drop=True)
        common.save_clean(g, "bis_policy_rates", f"policy_{name}")
        common.save_clean(differential_vs_usd(g), "bis_policy_rates", f"differential_usd_{name}")


def check_rates() -> None:
    res: dict = {}
    for name in ("daily", "monthly"):
        g = common.read_clean("bis_policy_rates", f"policy_{name}")
        res[name] = {"rows": len(g), "areas": int(g.area.nunique()),
                     "first": str(g.date.min().date()), "last": str(g.date.max().date()),
                     "duplicates": int(g.duplicated(["area", "date"]).sum()),
                     "negative_rows": int((g.rate < 0).sum()),
                     "over_100pct_rows": int((g.rate > 100).sum()),
                     "max": float(g.rate.max()), "min": float(g.rate.min()),
                     "areas_ended_before_2026": sorted(
                         a for a, x in g.groupby("area") if x.date.max().year < 2026)}
    g = common.read_clean("bis_policy_rates", "policy_daily")
    us = g[g.area == "US"].set_index("date").rate
    res["us_policy_minus_DFF_pct_points"] = _diff_stats(us, _fred("DFF"))
    _save_checks("bis_policy_rates", res)


# ---------------------------------------------------------------- World Bank Pink Sheet
def clean_commodities() -> None:
    path = _raw("worldbank_pinksheet", "CMO-Historical-Data-Monthly.xlsx")
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    rows = list(wb["Monthly Prices"].iter_rows(values_only=True))
    head = next(i for i, r in enumerate(rows) if "Crude oil, average" in r)
    names, units = rows[head], rows[head + 1]
    data = [r for r in rows[head + 2:] if re.fullmatch(r"\d{4}M\d\d", str(r[0]))]
    idx = pd.to_datetime([r[0] for r in data], format="%YM%m") + pd.offsets.MonthEnd(0)
    wide = {}
    meta = []
    for j, n in enumerate(names):
        if j == 0 or not n:
            continue
        n = str(n).replace("**", "").strip()
        unit = str(units[j]).strip("() ")
        wide[n] = pd.to_numeric(pd.Series([r[j] for r in data]), errors="coerce").to_numpy()
        meta.append((n, unit))
    w = pd.DataFrame(wide, index=idx.rename("date"))
    w = w.where(w > 0)  # a zero in the workbook is a missing price (Thai 25% rice, 2008)
    common.save_clean(w, "worldbank_pinksheet", "monthly_wide")
    long = w.rename_axis(columns="commodity").stack().dropna().rename("price").reset_index()
    long["unit"] = long.commodity.map(dict(meta))
    common.save_clean(long, "worldbank_pinksheet", "monthly_long")


def check_commodities() -> None:
    w = common.read_clean("worldbank_pinksheet", "monthly_wide")
    r = w.pct_change(fill_method=None)
    res: dict = {"months": len(w), "series": w.shape[1], "first": str(w.index[0].date()),
                 "last": str(w.index[-1].date()),
                 "duplicate_months": int(w.index.duplicated().sum()),
                 "missing_months": int(len(pd.date_range(w.index[0], w.index[-1], freq="ME")
                                           .difference(w.index))),
                 "nonpositive_values": int((w <= 0).sum().sum()),
                 "monthly_moves_over_50pct": int((r.abs() > 0.5).sum().sum()),
                 "series_without_latest_month": [c for c in w if pd.isna(w[c].iloc[-1])],
                 "series_starting_after_1960": {
                     c: str(w[c].first_valid_index().date()) for c in w
                     if w[c].first_valid_index() > w.index[0]}}

    def cmp(col: str, ref: pd.Series) -> dict:
        ref = ref.copy()
        ref.index = ref.index + pd.offsets.MonthEnd(0)
        j = pd.concat([w[col], ref], axis=1, keys=["a", "b"], sort=True).dropna()
        d = (j.a / j.b - 1).abs() * 100
        return {"months": len(j), "median_abs_gap_pct": round(float(d.median()), 3),
                "max_abs_gap_pct": round(float(d.max()), 2), "max_month": str(d.idxmax().date())}

    gold = common.read_clean("long_history", "gold_monthly_worldbank").usd_per_oz
    res["gold_vs_desk_long_history"] = cmp("Gold", gold)
    res["wti_vs_fred_DCOILWTICO_month_mean"] = cmp(
        "Crude oil, WTI", _fred("DCOILWTICO").resample("MS").mean())
    res["copper_vs_fred_PCOPPUSDM"] = cmp("Copper", _fred("PCOPPUSDM"))
    _save_checks("worldbank_pinksheet", res)


# ---------------------------------------------------------------- Cboe put/call
def _cboe_rows(name: str) -> list[list[str]]:
    text = _raw("cboe_putcall", f"{name}.csv").read_text(encoding="utf-8-sig", errors="replace")
    return [[x.strip() for x in line.split(",")] for line in text.splitlines()
            if re.match(r"^\d{1,2}/\d{1,2}/\d{4}\s*,", line)]


def _frame(rows, columns: dict[str, int], product: str, source: str) -> pd.DataFrame:
    out = pd.DataFrame({"date": pd.to_datetime([r[0] for r in rows], format="%m/%d/%Y")})
    for col in ("call", "put", "total", "pc_ratio"):
        j = columns.get(col)
        out[col] = np.nan if j is None else pd.to_numeric(
            pd.Series([r[j] if j < len(r) else "" for r in rows]), errors="coerce")
    return out.assign(product=product, source_file=source)


def clean_putcall() -> None:
    std = {"call": 1, "put": 2, "total": 3, "pc_ratio": 4}
    parts = []
    for product in ("total", "equity", "index"):
        parts.append(_frame(_cboe_rows(f"{product}pc"), std, product, f"{product}pc"))
        parts.append(_frame(_cboe_rows(f"{product}pcarchive"), std, product,
                            f"{product}pcarchive"))
    vix = {"pc_ratio": 1, "put": 2, "call": 3, "total": 4}
    parts.append(_frame(_cboe_rows("vixpc"), vix, "vix", "vixpc"))
    old = _cboe_rows("pcratioarchive")
    for j, product in ((1, "total"), (2, "index"), (3, "equity")):
        parts.append(_frame(old, {"pc_ratio": j}, product, "pcratioarchive"))
    d = pd.concat(parts, ignore_index=True)
    d = d.dropna(subset=["pc_ratio", "total"], how="all")
    # one row per product and day: current file, then its archive, then the ratio-only archive
    rank = d.source_file.map(lambda s: 2 if s == "pcratioarchive" else int("archive" in s))
    d = d.assign(_rank=rank).sort_values(["product", "date", "_rank"], kind="stable")
    common.save_clean(d.drop(columns="_rank").reset_index(drop=True), "cboe_putcall",
                      "all_files")
    one = d.drop_duplicates(["product", "date"]).drop(columns="_rank")
    common.save_clean(one.reset_index(drop=True), "cboe_putcall", "putcall_daily")


def check_putcall() -> None:
    a = common.read_clean("cboe_putcall", "all_files")
    d = common.read_clean("cboe_putcall", "putcall_daily")
    res: dict = {}
    for p, g in d.groupby("product"):
        g = g.sort_values("date")
        gaps = g.date.diff().dt.days
        v = g.dropna(subset=["call", "put", "total"])
        ratio = g.dropna(subset=["put", "call", "pc_ratio"])
        ratio = ratio[ratio.call > 0]
        res[p] = {"rows": len(g), "first": str(g.date.iloc[0].date()),
                  "last": str(g.date.iloc[-1].date()), "max_gap_days": int(gaps.max()),
                  "gaps_over_7d": int((gaps > 7).sum()),
                  "total_not_call_plus_put": int(((v.call + v.put - v.total).abs() > 1).sum()),
                  "ratio_off_by_over_0.02": int(
                      ((ratio.put / ratio.call - ratio.pc_ratio).abs() > 0.02).sum()),
                  "ratio_min": float(g.pc_ratio.min()), "ratio_max": float(g.pc_ratio.max())}
    dup = a[a.duplicated(["product", "date"], keep=False)]
    spread = dup.groupby(["product", "date"]).pc_ratio.agg(lambda x: x.max() - x.min())
    res["overlap_between_files"] = {
        p: {"days": int(len(s)), "ratio_differs_over_0.02": int((s > 0.02).sum())}
        for p, s in spread.groupby(level=0)}
    res["duplicate_rows_within_one_file"] = int(
        a.duplicated(["product", "date", "source_file"]).sum())
    _save_checks("cboe_putcall", res)


def _run(action: str, group: str) -> None:
    if group == "sec":
        import archive_sec

        getattr(archive_sec, action)()
    elif group == "changes":
        import archive_changes

        getattr(archive_changes, action)()
    else:
        globals()[f"{action}_{group}"]()


def clean(group: str) -> None:
    _run("clean", group)


def check(group: str) -> None:
    _run("check", group)
