"""Data for the pre-registration ``muni_cef_january``: municipal closed-end funds and MUB.

usage (from the repo root): .venv/bin/python scripts/nl/data/build_muni_cef.py <step> [...]
steps: download (Yahoo via yfinance: raw close, adjusted close, dividends, splits), second
(StockAnalysis dividend pages), prices (StockAnalysis price history for a sample), sponsor
(BlackRock, Invesco and Eaton Vance releases), dead (probe Yahoo for symbols of funds that are
gone), check (offline: compare store, Yahoo and the second sources, coverage, eligibility
counts; writes clean/).
Raw files live in data/store/ext/muni_cef/raw/. Nothing here computes strategy performance, and
nothing here summarises returns by month or around the year end. The check step needs macOS
(PDFKit through osascript) to read the BlackRock PDF releases.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import dataset_dir, ext_root, fetch, save_clean  # noqa: E402
from loaders_muni_cef import HEDGE, PRIMARY, SINGLE_STATE, TICKERS  # noqa: E402

DATASET = "muni_cef"

DEAD_CANDIDATES = (
    # Symbols of municipal closed-end funds believed to be gone, used only to ask Yahoo whether
    # it still serves them. Compiled mostly from background knowledge: not a verified list.
    "BKN BYM BLE BFZ BFK MUE MHN BNY BTA MQT MVT MYD MVF CXE CXH CMU KTF VFL NXC NXN NOM NXJ "
    "NQP PMF PMX PYN BAF BBF BBK BFO BKK BPK BSD BSE BJZ BNJ BHY BHD BLH BLJ BQH MUH MUS MEN "
    "MUI MYC MCA MZA MYF MYJ MFL MFT MMV MYM BZM RAA RFA BLN BKT NPI NPM NPT NQM NQS NQI NQU "
    "NIO NQJ NEV NMA NMO NPP NPF NPX NVC NKL NZH NXE NQC NFZ NKR NQN NXK NVN NKO NUO NXI NVJ "
    "NZR NMY NKG NPG NNC NRB NNP NUN NKK NTC NFC NGK NGO NFM NGX NUJ NHA NID NIQ NTX NUM NMP "
    "NCU NPC NCO NCB NJV NNJ NXM NZX NII NPY NQH NQF NQG NSL NXQ NXR NIF NPE NCP VKL VKV VTJ "
    "VOQ VFM VNM VQC VIM VIC VMT IQC IQN IQM ICS IMC IMS IMT IIC OIB OIC TFA VKA VOT VPQ VTF "
    "VTP VBF VAP VNV EVM EVP MAB EIA ENX EIV EIO EIP EMI EMJ ENJ EVJ EVO EVY EIW EMB KSM SGF "
    "DVM VMM VCF DMF MAV MHI AKP AYN MTT SAB SBF MNP PIA MIO CCA IQT MIW NYH VMV"
).split()


START = "1998-01-01"
END = "2026-12-23"  # exclusive; the last session on disk at retrieval time is the one before


def _record(path: Path, source: str) -> None:
    body = path.read_bytes()
    rec = {"url": source, "file": str(path.relative_to(dataset_dir(DATASET))),
           "bytes": len(body), "sha256": hashlib.sha256(body).hexdigest(),
           "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")}
    with open(dataset_dir(DATASET) / "provenance.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")


def fetch_yahoo(ticker: str, subdir: str = "raw", overwrite: bool = False) -> pd.DataFrame:
    """Daily history with actions from Yahoo, saved as CSV (``auto_adjust=False``)."""
    import yfinance as yf

    out = dataset_dir(DATASET) / subdir / f"{ticker}.csv"
    if out.exists() and not overwrite:
        return pd.read_csv(out, index_col=0, parse_dates=True)
    df = yf.Ticker(ticker).history(start=START, end=END, auto_adjust=False, actions=True)
    if df.empty:
        return df
    df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
    df.index.name = "date"
    out.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out)
    _record(out, f"yfinance.Ticker('{ticker}').history(start={START}, end={END}, "
                 "auto_adjust=False, actions=True)")
    return df


def download(overwrite: bool = False) -> None:
    failed = []
    for t in TICKERS:
        try:
            df = fetch_yahoo(t, overwrite=overwrite)
        except Exception as exc:  # report, never hide
            failed.append({"ticker": t, "error": f"{type(exc).__name__}: {exc}"})
            print("FAILED", t, exc, flush=True)
            time.sleep(5)
            continue
        if df.empty:
            failed.append({"ticker": t, "error": "empty"})
        last = None if df.empty else df.index[-1].date()
        print(t, len(df), last, flush=True)
        time.sleep(1.0)
    out = dataset_dir(DATASET) / "failed_downloads.json"
    out.write_text(json.dumps(failed, indent=1), encoding="utf-8")


SA_STOCK = "https://stockanalysis.com/stocks/{}/dividend/"
SA_ETF = "https://stockanalysis.com/etf/{}/dividend/"


def second(overwrite: bool = False) -> None:
    """Second source for the recent distributions: StockAnalysis dividend pages (public, no
    login; terms of use allow AI agents that follow robots.txt, read 2026-12-22). The free page
    shows about the last 20 distributions."""
    failed = []
    for t in TICKERS:
        url = (SA_ETF if t in HEDGE else SA_STOCK).format(t.lower())
        try:
            fetch(url, DATASET, f"sa_{t}.html", subdir="raw/second", overwrite=overwrite,
                  retries=2)
        except requests.RequestException as exc:
            code = getattr(getattr(exc, "response", None), "status_code", None)
            failed.append({"ticker": t, "status": code, "error": type(exc).__name__})
            print("FAILED", code, t, flush=True)
            if code in (401, 403, 429):
                break  # a refusal ends this source
    out = dataset_dir(DATASET) / "failed_second.json"
    out.write_text(json.dumps(failed, indent=1), encoding="utf-8")


def dead(overwrite: bool = False) -> None:
    """Ask Yahoo for each dead-fund candidate; keep only the coverage (rows, first and last
    date, median dollar volume), never returns."""
    import yfinance as yf

    out_dir = dataset_dir(DATASET) / "raw" / "dead"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for t in DEAD_CANDIDATES:
        if t in TICKERS:
            continue
        path = out_dir / f"{t}.csv"
        err = ""
        if path.exists() and not overwrite:
            df = pd.read_csv(path, index_col=0, parse_dates=True)
        else:
            try:
                df = yf.Ticker(t).history(period="max", auto_adjust=False, actions=True)
            except Exception as exc:  # report, never hide
                df, err = pd.DataFrame(), type(exc).__name__
            time.sleep(1.0)
            if not df.empty:
                df.index = pd.DatetimeIndex(df.index).tz_localize(None).normalize()
                df.index.name = "date"
                df.to_csv(path)
                _record(path, f"yfinance.Ticker('{t}').history(period=max, auto_adjust=False)")
        rows.append({"ticker": t, "rows": len(df), "error": err,
                     "first": None if df.empty else str(df.index[0].date()),
                     "last": None if df.empty else str(df.index[-1].date())})
        print(t, rows[-1]["rows"], rows[-1]["first"], rows[-1]["last"], flush=True)
    pd.DataFrame(rows).to_csv(dataset_dir(DATASET) / "dead_probe.csv", index=False)


BR_URL = "https://www.blackrock.com/us/individual/literature/press-release/{}.pdf"
BLACKROCK_RELEASES = (
    "01-02-25-dividend-release", "04-01-25-dividend-release", "07-01-25-dividend-release",
    "09-02-25-dividend-release", "12-12-25-pr-div-release", "1-2-26-pr-div-release",
    "1-2-26-pr-muni-div-release", "9-10-2026-pr-div-release",
)
PRN_URL = "https://www.prnewswire.com/news-releases/{}.html"
_INV = "invesco-closed-end-funds-declare-dividends-{}"
INVESCO_RELEASES = tuple(_INV.format(n) for n in (
    "134836433", "300759114", "300788332", "300878778", "300967668", "301014561", "301122231",
    "301144216", "301165161", "301182891", "301200335", "301435540", "301691790", "302003433",
    "302047025", "302341357", "302953102",
))


EATON_VANCE_RELEASES = (
    "distribution-dates-and-amounts-announced-for-eaton-vance-closed-end-funds-300772001",
    "distribution-dates-and-amounts-announced-for-eaton-vance-closed-end-funds-301200447",
    "distribution-dates-and-amounts-announced-for-eaton-vance-closed-end-funds-301452980",
    "eaton-vance-declares-early-monthly-distributions-and-special-distributions-for-certain-"
    "eaton-vance-closed-end-funds-300978518",
    "eaton-vance-national-municipal-opportunities-trust-declares-capital-gain-distributions-"
    "300968562",
    "eaton-vance-municipal-bond-funds-declare-monthly-distributions-112721194",
    "eaton-vance-announces-final-distributions-relating-to-the-reorganizations-of-five-"
    "municipal-closed-end-funds-300759402",
)


PRICE_SAMPLE = "NUV NAD AFB MHD VMO LEO PML BHV NMT MPA PMM RMI".split()


def prices(overwrite: bool = False) -> None:
    """Second source for raw closes: StockAnalysis price history pages (about 6 months)."""
    for t in PRICE_SAMPLE:
        url = f"https://stockanalysis.com/stocks/{t.lower()}/history/"
        fetch(url, DATASET, f"sah_{t}.html", subdir="raw/prices", overwrite=overwrite, retries=2)


def price_agreement(store_root: Path) -> pd.DataFrame:
    """Absolute differences of raw closes, store against StockAnalysis, per sampled fund."""
    from bs4 import BeautifulSoup

    from quantdesk import store

    raw = store.read_daily(PRICE_SAMPLE, fields=["close_raw"], store=store_root)["close_raw"]
    rows = []
    for t in PRICE_SAMPLE:
        page = dataset_dir(DATASET) / "raw" / "prices" / f"sah_{t}.html"
        table = BeautifulSoup(page.read_text(), "lxml").find_all("table")[0]
        head = [c.get_text(strip=True) for c in table.find_all("tr")[0].find_all(["th", "td"])]
        col = head.index("Close")
        other = {}
        for tr in table.find_all("tr")[1:]:
            cells = [c.get_text(strip=True) for c in tr.find_all("td")]
            if len(cells) > col:
                other[pd.to_datetime(cells[0], format="%b %d, %Y")] = float(cells[col])
        j = pd.concat([raw[t], pd.Series(other, name="other")], axis=1, join="inner").dropna()
        diff = (j[t] - j["other"]).abs()
        rows.append({"ticker": t, "days": len(j), "over_half_cent": int((diff > 0.0051).sum()),
                     "max_abs_diff": float(diff.max())})
    return pd.DataFrame(rows)


# BMN's 2025 annual report: total distributions 1.13 a share, term date 30 September 2037
BMN_REPORT = ("https://www.blackrock.com/us/individual/literature/annual-report/"
              "ar-retail-muni-target-trust.pdf")


def sponsor(overwrite: bool = False) -> None:
    """Sponsor releases (second source): BlackRock PDFs, and Invesco and Eaton Vance releases
    on PR Newswire."""
    jobs = [(BR_URL.format(n), f"{n}.pdf") for n in BLACKROCK_RELEASES]
    jobs += [(PRN_URL.format(n), f"invesco_{n.rsplit('-', 1)[1]}.html") for n in INVESCO_RELEASES]
    jobs += [(PRN_URL.format(n), f"eatonvance_{n.rsplit('-', 1)[1]}.html")
             for n in EATON_VANCE_RELEASES]
    fetch(BMN_REPORT, DATASET, "ar_target_2025.pdf", subdir="raw/sponsor_ar", overwrite=overwrite,
          retries=2)
    failed = []
    for url, name in jobs:
        try:
            fetch(url, DATASET, name, subdir="raw/sponsor", overwrite=overwrite, retries=2,
                  pause=1.2)
        except requests.RequestException as exc:
            code = getattr(getattr(exc, "response", None), "status_code", None)
            failed.append({"url": url, "status": code, "error": type(exc).__name__})
            print("FAILED", code, url, flush=True)
    out = dataset_dir(DATASET) / "failed_sponsor.json"
    out.write_text(json.dumps(failed, indent=1), encoding="utf-8")

# ------------------------------------------------------------------ parsers of the second sources
def parse_stockanalysis(html: str) -> pd.DataFrame:
    """Columns date (ex-date), amount from a StockAnalysis dividend page."""
    from bs4 import BeautifulSoup

    tables = BeautifulSoup(html, "lxml").find_all("table")
    rows = []
    for tr in tables[0].find_all("tr") if tables else []:
        cells = [c.get_text(strip=True) for c in tr.find_all("td")]
        if len(cells) < 2:
            continue
        rows.append((pd.to_datetime(cells[0], format="%b %d, %Y"),
                     float(cells[1].replace("$", "").replace(",", ""))))
    return pd.DataFrame(rows, columns=["date", "amount"])


_MONTHS = ("January|February|March|April|May|June|July|August|September|October|November|"
           "December")


def parse_blackrock(text: str, tickers=TICKERS) -> pd.DataFrame:
    """Columns ticker, date, amount from the text of a BlackRock distribution release."""
    rows, ex, table = [], [], False
    for line in text.splitlines():
        m = re.search(r"Ex-Date-?\s*(\d{1,2}/\d{1,2}/\d{4})", line)
        if m:
            ex, table = [pd.to_datetime(m.group(1), format="%m/%d/%Y")], False
        if line.startswith("Distribution Month"):
            ex, table = [], True
        m = re.match(rf"(?:{_MONTHS})\s+((?:{_MONTHS}) \d{{1,2}}, \d{{4}})", line)
        if m and table:
            ex.append(pd.to_datetime(m.group(1)))
        m = re.search(r"\b([A-Z]{3,4})\s+\$(\d+\.\d+)", line)
        if m and m.group(1) in tickers:
            rows += [(m.group(1), d, float(m.group(2))) for d in ex]
    return pd.DataFrame(rows, columns=["ticker", "date", "amount"]).drop_duplicates()


def _body(html: str):
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "lxml")
    return soup.find(class_=re.compile("release-body")) or soup


def parse_invesco(html: str, tickers=TICKERS) -> pd.DataFrame:
    """Columns ticker, date, amount (monthly plus capital gain tables) from an Invesco release."""
    rows, ex = [], None
    for table in _body(html).find_all("table"):
        cells = [[c.get_text(" ", strip=True) for c in tr.find_all(["td", "th"])]
                 for tr in table.find_all("tr")]
        flat = " ".join(" ".join(r) for r in cells)
        head = re.search(r"(?i)ex[- ]?(dividend )?date", flat)
        if head:
            m = re.search(r"\d{1,2}/\d{1,2}/(\d{4}|\d{2})", flat[head.start():])
            if m:
                fmt = "%m/%d/%y" if len(m.group(1)) == 2 else "%m/%d/%Y"
                ex = pd.to_datetime(m.group(0), format=fmt)
        if ex is None:
            continue
        gains = "Short-Term" in flat or "Long-Term" in flat
        for r in cells:
            names = [c.strip() for c in r if c.strip() in tickers]
            vals = [float(x) for c in r for x in re.findall(r"\$\s*(\d*\.\d+)", c)]
            if names and vals:
                rows.append((names[0], ex, sum(vals) if gains else vals[0],
                             "gains" if gains else "monthly"))
    out = pd.DataFrame(rows, columns=["ticker", "date", "amount", "kind"]).drop_duplicates()
    return out.groupby(["ticker", "date"], as_index=False)["amount"].sum()


def parse_eatonvance(html: str, tickers=TICKERS) -> pd.DataFrame:
    """Columns ticker, date, amount from an Eaton Vance release on PR Newswire."""
    text = re.sub(r"\s+", " ", _body(html).get_text(" "))
    names = "|".join(tickers)
    rows = []
    old = re.search(r"ex-date is (\w+ \d{1,2}, \d{4})", text)
    if old:
        ex = pd.to_datetime(old.group(1))
        for m in re.finditer(rf":\s*({names})\s*\)\s*\$(\d*\.\d+)", text):
            rows.append((m.group(1), ex, float(m.group(2))))
    marks = [(m.start(), pd.to_datetime(m.group(1), format="%m/%d/%Y")) for m in
             re.finditer(r"Ex-Date\s*[\u2013-]\s*(\d{1,2}/\d{1,2}/\d{4})", text)]
    for k, (pos, ex) in enumerate(marks):
        seg = text[pos:marks[k + 1][0] if k + 1 < len(marks) else len(text)]
        for m in re.finditer(rf"\b({names})\s+((?:\$\d*\.\d+\s*)+)", seg):
            vals = [float(x) for x in re.findall(r"\$(\d*\.\d+)", m.group(2))]
            if "Total Distribution" in seg[:400]:
                amount = vals[-1]
            else:
                amount = sum(vals) if "Capital Gain" in seg[:400] else vals[0]
            rows.append((m.group(1), ex, amount))
    return pd.DataFrame(rows, columns=["ticker", "date", "amount"]).drop_duplicates()


def _pdf_text(path: Path) -> str:
    js = ("ObjC.import('Quartz');function run(a){return ObjC.unwrap($.PDFDocument.alloc"
          ".initWithURL($.NSURL.fileURLWithPath(a[0])).string)}")
    return subprocess.run(["osascript", "-l", "JavaScript", "-e", js, str(path)], check=True,
                          capture_output=True, text=True).stdout


# ------------------------------------------------------------------------------------ check step
def _yahoo(ticker: str) -> pd.DataFrame:
    return pd.read_csv(dataset_dir(DATASET) / "raw" / f"{ticker}.csv", index_col=0,
                       parse_dates=True)


def second_sources() -> pd.DataFrame:
    """Every distribution of the second sources against Yahoo's amount on the same ex-date."""
    raw = dataset_dir(DATASET) / "raw"
    parts = []
    for t in TICKERS:
        d = parse_stockanalysis((raw / "second" / f"sa_{t}.html").read_text())
        d = d.groupby("date", as_index=False)["amount"].sum()  # regular plus special
        parts.append(d.assign(ticker=t, source="stockanalysis"))
    for f in sorted((raw / "sponsor").iterdir()):
        if f.suffix == ".pdf":
            d, name = parse_blackrock(_pdf_text(f)), "blackrock"
        elif f.name.startswith("invesco"):
            d, name = parse_invesco(f.read_text()), "invesco"
        else:
            d, name = parse_eatonvance(f.read_text()), "eatonvance"
        parts.append(d.assign(source=name))
    out = pd.concat(parts, ignore_index=True)
    out["date"] = pd.to_datetime(out["date"])
    out = out.drop_duplicates(["source", "ticker", "date"])
    yahoo = {t: _yahoo(t)["Dividends"] for t in out["ticker"].unique()}
    out["yahoo"] = [float(yahoo[r.ticker].get(r.date, 0.0)) for r in out.itertuples()]
    last = {t: yahoo[t].index[-1] for t in yahoo}
    out = out[[r.date <= last[r.ticker] for r in out.itertuples()]].copy()
    # Yahoo rounds many amounts to three decimals
    close = (out["yahoo"] - out["amount"]).abs() < 0.0006
    out["status"] = np.where(close, "ok", np.where(out["yahoo"] == 0, "missing", "amount"))
    return out.sort_values(["ticker", "date", "source"]).reset_index(drop=True)


def month_gaps() -> pd.DataFrame:
    """Fund-months from 2000 with no or more than one ex-date in Yahoo's list."""
    rows = []
    for t in TICKERS:
        y = _yahoo(t).loc["2000-01-01":]
        div = y["Dividends"][y["Dividends"] > 0]
        months = pd.period_range(y.index[0], pd.Period("2026-12", "M"), freq="M")
        count = div.groupby(div.index.to_period("M")).size().reindex(months, fill_value=0)
        rows += [(t, str(m), int(n)) for m, n in count.items() if n != 1]
    return pd.DataFrame(rows, columns=["ticker", "month", "n"])


def coverage_and_reconcile(store_root: Path) -> pd.DataFrame:
    """Per fund: store coverage, mechanical checks and agreement with the fresh download."""
    from common import check_series

    from quantdesk import store

    d = store.read_daily(TICKERS + ["SPY"], fields=["close", "close_raw", "volume"],
                         store=store_root)
    calendar = d["close"]["SPY"].dropna().index
    rows = []
    for t in TICKERS:
        c, raw = d["close"][t].dropna(), d["close_raw"][t].dropna()
        y = _yahoo(t)
        j = pd.DataFrame({"c": c, "raw": raw}).join(y[["Close", "Adj Close", "Dividends"]])
        factor = j["c"] / j["raw"]
        implied = j["raw"].shift(1) * (1 - factor.shift(1) / factor)
        ratio = j["c"] / j["Adj Close"]
        chk = check_series(raw, kind="price", calendar=calendar, jump=0.10)
        rows.append({
            "ticker": t, "first": chk["first"], "last": chk["last"], "rows": chk["rows"],
            "missing_sessions": chk["missing_vs_calendar"],
            "extra_days": chk["not_in_calendar"], "duplicates": chk["duplicates"],
            "nonpositive": chk["nonpositive"], "longest_stale": chk["longest_stale_run"],
            "zero_volume_days": int((d["volume"][t].reindex(c.index) == 0).sum()),
            "splits_yahoo": int((y["Stock Splits"] != 0).sum()),
            "raw_vs_yahoo_over_half_cent": int(((j["raw"] - j["Close"]).abs() > 0.005).sum()),
            "max_adj_ratio_dev": float((ratio / ratio.iloc[-1] - 1).abs().max()),
            "dividends_not_implied": int(((implied - j["Dividends"]).abs().iloc[1:] > 0.003)
                                         .sum()),
        })
    return pd.DataFrame(rows)


def eligibility(store_root: Path) -> pd.DataFrame:
    """Counts only: funds eligible by the prereg's rule at the close before each entry."""
    from quantdesk import store

    d = store.read_daily(TICKERS + ["SPY"], fields=["close", "close_raw", "volume"],
                         store=store_root)
    cal = d["close"]["SPY"].dropna().index
    raw, vol = d["close_raw"].reindex(cal), d["volume"].reindex(cal)
    returns = d["close"].reindex(cal).notna().cumsum() - 1
    med = (raw * vol).rolling(60, min_periods=60).median()
    ok = (returns >= 250) & (raw >= 5) & (med >= 500_000)
    rows = []
    for year in range(2000, 2026):
        dec = cal[(cal.year == year) & (cal.month == 12)]
        for entry, f_in in (("fifth_last", dec[-5]), ("last_session", dec[-1])):
            e = ok.iloc[cal.get_loc(f_in) - 1]
            rows.append({"december": year, "entry": entry, "f_in": f_in,
                         "primary": int(e[PRIMARY].sum()), "state": int(e[SINGLE_STATE].sum())})
    return pd.DataFrame(rows)


def dollar_volume(store_root: Path) -> pd.DataFrame:
    """Median of close_raw x volume (USD) per fund and calendar year."""
    from quantdesk import store

    d = store.read_daily(TICKERS, fields=["close_raw", "volume"], store=store_root)
    dv = d["close_raw"] * d["volume"]
    out = dv.groupby(dv.index.year).median()
    out.columns.name = None
    out.index.name = "year"
    return out


def overlay() -> None:
    """Write the correction table (the single source is ``loaders_muni_cef.CORRECTIONS``)."""
    from loaders_muni_cef import CORRECTIONS

    out = dataset_dir(DATASET) / "clean" / "overlay.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(CORRECTIONS, columns=["ticker", "ex_date", "amount_usd", "source"]).to_csv(
        out, index=False)


def check() -> None:
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    root = ext_root().parent
    tables = {
        "second_sources": second_sources(), "month_gaps": month_gaps(),
        "coverage": coverage_and_reconcile(root), "eligibility": eligibility(root),
        "dollar_volume": dollar_volume(root), "price_agreement": price_agreement(root),
    }
    for name, df in tables.items():
        save_clean(df, DATASET, name)
    print(tables["price_agreement"].to_string(index=False))
    s = tables["second_sources"]
    print(s.groupby(["source", "status"]).size().to_string())
    cross = s[s["date"].dt.month.isin([12, 1])].drop_duplicates(["ticker", "date"])
    print("December and January fund-dates with a second source:", len(cross))
    print("fund-dates with a second source:", len(s.drop_duplicates(["ticker", "date"])))
    print(s[(s["status"] != "ok") & (s["ticker"] != "NMCO")].to_string(index=False))
    c = tables["coverage"]
    print(c[["missing_sessions", "extra_days", "duplicates", "nonpositive", "splits_yahoo",
             "raw_vs_yahoo_over_half_cent", "dividends_not_implied"]].sum().to_string())


def main(argv: list[str]) -> None:
    steps = {"download": download, "second": second, "sponsor": sponsor, "dead": dead,
             "prices": prices,
             "overlay": overlay, "check": check}
    if not argv or any(a not in steps for a in argv):
        print(__doc__)
        raise SystemExit(2)
    for a in argv:
        steps[a]()


if __name__ == "__main__":
    main(sys.argv[1:])
