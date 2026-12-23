"""Long histories (``data/store/ext/long_history/``): download, clean, check.

    python scripts/nl/data/build_long.py download clean check

See ``docs/research/next-level/data/long_history.md``. Computes no performance of any rule.
"""

from __future__ import annotations

import hashlib
import json
import re
import struct
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

DS = "long_history"
TROY_OUNCE_G = 31.1034768

BBK = "https://api.statistiken.bundesbank.de/rest/data/BBEX3/"
MH = "https://www.macrohistory.net"
FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id="
GOLD_DM, USD_DM = BBK + "D.XAU.DEM.EA.AC.C01", BBK + "D.USD.DEM.AA.AC.000"
AS_CSV = "?format=csv&lang=en"
JST = MH + "/app/download/"
FILES = [  # url, file name, extra arguments of common.fetch
    (GOLD_DM + AS_CSV, "bbk_gold_frankfurt_dm_kg_daily.csv", {"pause": 3}),
    (USD_DM + AS_CSV, "bbk_usd_dm_frankfurt_daily.csv", {"pause": 3}),
    ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/related/"
     "CMO-Historical-Data-Monthly.xlsx", "worldbank_cmo_monthly.xlsx", {"pause": 3}),
    (JST + "9834512569/JSTdatasetR6.xlsx?t=1763503850", "JSTdatasetR6.xlsx", {"pause": 6}),
    (JST + "9834516169/JST_documentationR6.pdf?t=1676279836",
     "JST_documentationR6.pdf", {"pause": 6}),
    (MH + "/database/licence-terms/", "JST_licence_terms.html", {"pause": 6}),
    (FRED + "SPASTT01DEM661N", "fred_SPASTT01DEM661N.csv", {"ua": None, "pause": 2}),
    (FRED + "NASDAQXNDX", "fred_NASDAQXNDX.csv", {"ua": None, "pause": 2}),
]


def download() -> None:
    for url, name, kw in FILES:
        common.fetch(url, DS, name, **kw)
    # Shiller: the file link carries a version, so it is read from the front page
    page = common.fetch("https://shillerdata.com/", DS, "shillerdata_home.html", pause=3)
    pattern = r"//img1\.wsimg\.com/blobby/go/[^\"'\s\\]*ie_data\.xls[^\"'\s\\]*"
    link = re.search(pattern, page.read_text())
    common.fetch("https:" + link.group(0), DS, "shiller_ie_data.xls", pause=3)
    yahoo("^SP500-60")


def yahoo(ticker: str) -> None:
    import yfinance as yf

    out = common.dataset_dir(DS) / "raw" / "yahoo" / (ticker.replace("^", "IDX_") + ".parquet")
    if out.exists():
        return
    h = yf.Ticker(ticker).history(period="max", auto_adjust=False, actions=False)
    if len(h) < 6:
        raise RuntimeError(f"{ticker}: Yahoo serves only {len(h)} rows")
    out.parent.mkdir(parents=True, exist_ok=True)
    h.to_parquet(out)
    rec = {"url": f"yfinance:{ticker}:period=max", "file": f"raw/yahoo/{out.name}",
           "bytes": out.stat().st_size, "sha256": hashlib.sha256(out.read_bytes()).hexdigest(),
           "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "yfinance": yf.__version__}
    with open(common.dataset_dir(DS) / "provenance.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    time.sleep(2)


def _raw(name: str) -> Path:
    return common.dataset_dir(DS) / "raw" / name


# --- a small reader for the one legacy .xls file (no xlrd in the environment) ---------------
def _ole_stream(b: bytes, names: tuple[str, ...]) -> bytes:
    """One stream of an OLE2 compound file (the large-stream case is all we need)."""
    ssize = 1 << struct.unpack_from("<H", b, 30)[0]
    nfat, dirstart = struct.unpack_from("<I", b, 44)[0], struct.unpack_from("<I", b, 48)[0]
    difat_next, ndifat = struct.unpack_from("<II", b, 68)
    difat = list(struct.unpack_from("<109I", b, 76))

    def sec(n: int) -> bytes:
        return b[(n + 1) * ssize:(n + 2) * ssize]

    for _ in range(ndifat):
        v = struct.unpack(f"<{ssize // 4}I", sec(difat_next))
        difat += v[:-1]
        difat_next = v[-1]
    fat: list[int] = []
    for n in difat[:nfat]:
        fat += struct.unpack(f"<{ssize // 4}I", sec(n))

    def chain(n: int) -> bytes:
        out = []
        while n < 0xFFFFFFFA:
            out.append(sec(n))
            n = fat[n]
        return b"".join(out)

    d = chain(dirstart)
    for i in range(0, len(d), 128):
        ln = struct.unpack_from("<H", d, i + 64)[0]
        if d[i:i + max(ln - 2, 0)].decode("utf-16-le") in names:
            start, size = struct.unpack_from("<II", d, i + 116)
            if size < 4096:
                raise ValueError("small stream not supported")
            return chain(start)[:size]
    raise KeyError(names)


def _rk(v: int) -> float:
    x = float(struct.unpack("<i", struct.pack("<I", v & 0xFFFFFFFC))[0] >> 2) if v & 2 else \
        struct.unpack("<d", struct.pack("<Q", (v & 0xFFFFFFFC) << 32))[0]
    return x / 100 if v & 1 else x


def xls_numbers(path: Path, sheet: str) -> pd.DataFrame:
    """Numeric cells (constants and cached formula results) of one BIFF8 sheet, row x column."""
    w = _ole_stream(path.read_bytes(), ("Workbook", "Book"))

    def records(pos: int):
        while pos + 4 <= len(w):
            op, ln = struct.unpack_from("<HH", w, pos)
            yield op, w[pos + 4:pos + 4 + ln]
            pos += 4 + ln

    start = None
    for op, body in records(0):
        if op == 0x85:  # BOUNDSHEET
            n, flag = body[6], body[7]
            width, codec = (2, "utf-16-le") if flag & 1 else (1, "latin-1")
            name = body[8:8 + n * width].decode(codec)
            if name == sheet:
                start = struct.unpack_from("<I", body)[0]
        if op == 0x0A:
            break
    cells: dict[tuple[int, int], float] = {}
    for op, body in records(start):
        if op == 0x0A:  # EOF of the sheet
            break
        if op == 0x203:  # NUMBER
            r, c = struct.unpack_from("<HH", body)
            cells[r, c] = struct.unpack_from("<d", body, 6)[0]
        elif op == 0x27E:  # RK
            r, c = struct.unpack_from("<HH", body)
            cells[r, c] = _rk(struct.unpack_from("<I", body, 6)[0])
        elif op == 0xBD:  # MULRK
            r, c0 = struct.unpack_from("<HH", body)
            for k in range((len(body) - 6) // 6):
                cells[r, c0 + k] = _rk(struct.unpack_from("<I", body, 6 + 6 * k)[0])
        elif op == 0x06 and body[12:14] != b"\xff\xff":  # FORMULA with a numeric result
            r, c = struct.unpack_from("<HH", body)
            cells[r, c] = struct.unpack_from("<d", body, 6)[0]
    return pd.Series(cells).unstack()


# --- cleaning -------------------------------------------------------------------------------
def _bbk(name: str) -> pd.Series:
    df = pd.read_csv(_raw(name), encoding="utf-8-sig", header=None, usecols=[0, 1], dtype=str)
    df = df[df[0].str.match(r"^\d{4}-\d\d-\d\d$", na=False)]
    s = pd.to_numeric(df[1], errors="coerce")
    s.index = pd.DatetimeIndex(df[0], name="date")
    return s.dropna()


def _month_end(idx) -> pd.DatetimeIndex:
    m = pd.DatetimeIndex(idx).to_period("M").to_timestamp("M")
    return m.as_unit("ns").rename("date")


def clean_gold() -> None:
    d = pd.DataFrame({"dm_per_kg": _bbk("bbk_gold_frankfurt_dm_kg_daily.csv")})
    d["dm_per_usd"] = _bbk("bbk_usd_dm_frankfurt_daily.csv").reindex(d.index)
    print("gold days without a DM/USD fixing (dropped):", int(d.dm_per_usd.isna().sum()))
    d = d.dropna()
    d["usd_per_oz"] = d.dm_per_kg * TROY_OUNCE_G / 1000 / d.dm_per_usd
    common.save_clean(d, DS, "gold_daily_frankfurt")
    w = pd.read_excel(_raw("worldbank_cmo_monthly.xlsx"), sheet_name="Monthly Prices", header=None)
    col = next(c for c in w.columns if (w[c].iloc[:8] == "Gold").any())
    m = w[w[0].astype(str).str.match(r"^\d{4}M\d\d$")]
    g = pd.DataFrame({"usd_per_oz": pd.to_numeric(m[col], errors="coerce").to_numpy()},
                     index=_month_end(pd.to_datetime(m[0], format="%YM%m")))
    common.save_clean(g.dropna(), DS, "gold_monthly_worldbank")


SHILLER_COLS = {0: "yyyy_mm", 1: "price", 2: "dividend", 3: "earnings", 4: "cpi",
                5: "date_fraction", 6: "long_rate_pct", 7: "real_price", 8: "real_dividend",
                9: "real_tr_price", 10: "real_earnings", 11: "real_tr_earnings",
                12: "cape", 14: "tr_cape"}


def clean_shiller() -> None:
    t = xls_numbers(_raw("shiller_ie_data.xls"), "Data")
    t = t[t[0].between(1871, 2100) & t[1].notna()]
    t = t.reindex(columns=list(SHILLER_COLS)).rename(columns=SHILLER_COLS)
    ym = (t.yyyy_mm * 100).round().astype(int)  # 1871.1 is October
    t.index = _month_end(pd.to_datetime(ym.astype(str), format="%Y%m"))
    ret = (t.price + t.dividend / 12) / t.price.shift(1) - 1  # dividend is an annual rate
    t["ret_total"] = ret
    t["tr_index"] = (1 + ret.fillna(0)).cumprod().where(ret.notna() | (np.arange(len(t)) == 0))
    common.save_clean(t.drop(columns="yyyy_mm"), DS, "shiller_monthly")


def clean_others() -> None:
    for name, sid, out, col in [("fred_SPASTT01DEM661N.csv", "SPASTT01DEM661N",
                                 "germany_share_price_monthly", "index_2015_100"),
                                ("fred_NASDAQXNDX.csv", "NASDAQXNDX", "ndx_total_return", "close")]:
        f = pd.read_csv(_raw(name), na_values=".")
        s = pd.DataFrame({col: f[sid].to_numpy()},
                         index=pd.DatetimeIndex(f.observation_date, name="date")).dropna()
        if out.endswith("monthly"):
            s.index = _month_end(s.index)
        common.save_clean(s, DS, out)
    h = pd.read_parquet(_raw("yahoo/IDX_SP500-60.parquet"))
    h.index = pd.DatetimeIndex(h.index.tz_localize(None).normalize(), name="date")
    h.columns = [c.lower().replace(" ", "_") for c in h.columns]
    common.save_clean(h, DS, "sp500_realestate_index")
    j = pd.read_excel(_raw("JSTdatasetR6.xlsx"))
    common.save_clean(j, DS, "jst_annual")


def par_bond_returns(y: pd.Series, years: int = 10) -> pd.DataFrame:
    """Total return from t-1 to t of a par bond bought at yield y[t-1] and repriced at y[t]."""
    y = y.dropna() / 100
    c, n = y.shift(1), 2 * years
    disc = (1 + y / 2) ** -n
    price = c / y * (1 - disc) + disc
    days = y.index.to_series().diff().dt.days
    return pd.DataFrame({"ret": price - 1 + c * days / 365.25, "yield_pct": y * 100}).dropna()


def clean_ust10() -> None:
    f = pd.read_parquet(common.dataset_dir("fx_rates") / "clean" / "fred.parquet")
    y = f.loc[f.series == "DGS10", "value"].sort_index()
    out = par_bond_returns(y)
    out.index.name = "date"
    out["computed"] = True
    common.save_clean(out, DS, "ust10_return_from_yield")


def clean() -> None:
    clean_gold()
    clean_shiller()
    clean_others()
    clean_ust10()


# --- checks ---------------------------------------------------------------------------------
def _cmp(a: pd.Series, b: pd.Series) -> dict:
    """Agreement of two monthly level series: monthly changes, direction and size."""
    j = pd.concat([a, b], axis=1, keys=["a", "b"], sort=True).dropna()
    r = j.pct_change().dropna()
    d = (r.a - r.b).abs()
    lv = (j.a / j.b - 1).abs()
    level = float(lv.median())
    gap = {"median_level_gap_pct": round(level * 100, 2)} if level < 0.2 else {}
    return {"from": str(j.index[0].date()), "to": str(j.index[-1].date()), "months": len(r),
            "corr": round(float(r.a.corr(r.b)), 4),
            "same_sign": round(float((np.sign(r.a) == np.sign(r.b)).mean()), 3),
            "median_abs_diff_pct": round(float(d.median() * 100), 3),
            "max_abs_diff_pct": round(float(d.max() * 100), 2),
            "max_month": str(d.idxmax().date()), **gap}


def check() -> None:
    rd = lambda n: common.read_clean(DS, n)  # noqa: E731
    ext = common.ext_root()
    res: dict = {}
    series = {"gold_daily": (rd("gold_daily_frankfurt").usd_per_oz, "price", 0.08),
              "gold_monthly": (rd("gold_monthly_worldbank").usd_per_oz, "price", 0.2),
              "shiller_price": (rd("shiller_monthly").price, "price", 0.2),
              "germany_price": (rd("germany_share_price_monthly").index_2015_100, "price", 0.2),
              "ndx_tr": (rd("ndx_total_return").close, "price", 0.1),
              "sp500_realestate": (rd("sp500_realestate_index").close, "price", 0.1),
              "ust10_ret": (rd("ust10_return_from_yield").ret, "return", 0.03)}
    for k, (s, kind, jump) in series.items():
        res[k] = common.check_series(s, kind=kind, jump=jump)
        idx = s.index.to_series()
        days = idx.diff().dt.days
        res[k]["max_gap_days"] = int(days.max())
        daily = days.median() < 20
        res[k]["gaps_over_7d"] = int((days > 7).sum()) if daily else None
    me = lambda s: s.resample("ME").last()  # noqa: E731
    mm = lambda s: s.resample("ME").mean()  # noqa: E731
    etf = pd.read_parquet(ext / "etf_daily" / "clean" / "daily.parquet").reset_index()
    etf = etf[etf.ticker.isin(["GLD", "IEF", "QQQ", "XLRE"])]
    adj = {t: g.set_index("date").adj_close.sort_index() for t, g in etf.groupby("ticker")}
    idx = pd.read_parquet(ext / "index_daily" / "clean" / "daily.parquet").reset_index()
    ix = {t: g.set_index("date").close.sort_index() for t, g in idx.groupby("symbol")}
    gm, gd = series["gold_monthly"][0], series["gold_daily"][0]
    res["cmp_gold_frankfurt_vs_worldbank"] = _cmp(mm(gd), gm)
    res["cmp_gold_worldbank_vs_gld_monthly_mean"] = _cmp(mm(adj["GLD"]) * 10, gm)
    sh = rd("shiller_monthly")
    res["cmp_shiller_vs_gspc_monthly_mean"] = _cmp(mm(ix["^GSPC"]), sh.price)
    res["cmp_shiller_vs_gspc_month_end"] = _cmp(me(ix["^GSPC"]), sh.price)
    ger = series["germany_price"][0]
    res["cmp_germany_vs_gdaxi_monthly_mean"] = _cmp(mm(ix["^GDAXI"]), ger)
    tr, px = series["ndx_tr"][0], ix["^NDX"]
    cut = lambda a, b: a[a.index.isin(b.index)]  # noqa: E731  same days before month ends
    res["cmp_xndx_vs_qqq_month_end"] = _cmp(me(cut(adj["QQQ"], tr)), me(cut(tr, adj["QQQ"])))
    res["cmp_xndx_vs_ndx_month_end"] = _cmp(me(cut(px, tr)), me(cut(tr, px)))
    j = pd.concat([tr, px], axis=1, keys=["tr", "px"], sort=True).dropna().pct_change().dropna()
    gap = j.tr - j.px
    yearly = gap.groupby(gap.index.year).sum().agg(["min", "max"])
    res["xndx_minus_ndx"] = {"days_tr_below_px_by_5bp": int((gap < -0.0005).sum()),
                             "days_gap_over_50bp": int((gap.abs() > 0.005).sum()),
                             "annual_gap_pct_range": [round(float(x) * 100, 2) for x in yearly]}
    ix_re = series["sp500_realestate"][0].dropna()
    xlre = adj["XLRE"]
    res["cmp_realestate_vs_xlre_month_end"] = _cmp(me(cut(xlre, ix_re)), me(cut(ix_re, xlre)))
    u = rd("ust10_return_from_yield").ret
    res["cmp_ust10_vs_ief_month_end"] = _cmp(me(adj["IEF"]), me((1 + u).cumprod()))
    jst = rd("jst_annual")
    us = jst[jst.iso == "USA"].set_index("year")
    fr = pd.read_parquet(ext / "french" / "clean" /
                         "f-f_research_data_factors__factors_annual.parquet").reset_index()
    fr = fr.pivot_table(index="date", columns="series", values="value")
    mkt = fr["Mkt-RF"] + fr["RF"]
    mkt.index = mkt.index.year
    a = pd.concat([us.eq_tr, mkt, us.bill_rate, fr.RF.set_axis(mkt.index)], axis=1,
                  keys=["jst", "french", "jst_bill", "french_rf"]).dropna()
    res["cmp_jst_usa_vs_french_annual"] = {
        "years": len(a), "corr": round(float(a.jst.corr(a.french)), 3),
        "median_abs_diff_pct": round(float((a.jst - a.french).abs().median() * 100), 2),
        "max_abs_diff_pct": round(float((a.jst - a.french).abs().max() * 100), 1),
        "bill_median_abs_diff_pct":
            round(float((a.jst_bill - a.french_rf).abs().median() * 100), 2)}
    def span(g: pd.DataFrame, c: str):
        years = g.year[g[c].notna()]
        return [int(years.min()), int(years.max()), len(years)] if len(years) else None

    res["jst"] = {"rows": len(jst), "countries": int(jst.iso.nunique()),
                  "duplicate_country_year": int(jst.duplicated(["iso", "year"]).sum()),
                  "coverage": {iso: {c: span(g, c) for c in ("eq_tr", "bond_tr", "bill_rate")}
                               for iso, g in jst.groupby("iso")},
                  "eq_tr_over_150pct_or_below_minus_80pct": [
                      [r.iso, int(r.year), round(float(r.eq_tr), 2)] for r in
                      jst[(jst.eq_tr > 1.5) | (jst.eq_tr < -0.8)].itertuples()]}
    out = common.dataset_dir(DS) / "clean" / "checks.json"
    out.write_text(json.dumps(res, indent=1, default=str))
    print(json.dumps(res, default=str, indent=1))


if __name__ == "__main__":
    for step in sys.argv[1:] or ["download", "clean", "check"]:
        {"download": download, "clean": clean, "check": check}[step]()
