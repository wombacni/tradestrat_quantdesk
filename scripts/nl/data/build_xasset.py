"""Build the cross-asset datasets (etf_daily, index_daily, fx_rates, futures_proxies).

Usage::

    python scripts/nl/data/build_xasset.py etf-symbols etf-download etf-clean
    python scripts/nl/data/build_xasset.py etf-screen etf-closed etf-clean

Every step is resumable: a raw file that exists is not fetched again. Yahoo is read through
yfinance (serial, about one request a second); everything else through ``common.fetch``.
Nothing here computes strategy performance.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

ETF = "etf_daily"
NY = "America/New_York"
# last session that was complete when the collection started (2026-12-21 18:22 New York)
LAST_SESSION = pd.Timestamp("2026-12-21")
PAUSE = 1.0
# symbols for which Yahoo answers "period max is invalid": asked with a start date instead
NEEDS_START = {"^XNDX", "WIG20.WA", "000300.SS", "^MERV", "^KS200", "^SET.BK", "CT=F", "CC=F"}
NASDAQ_DIR = "https://www.nasdaqtrader.com/dynamic/symdir/{}.txt"


# ------------------------------------------------------------------------------ ETF list
# Hand-written list and classes (from the author's knowledge of the funds, not from a vendor file).
GROUPS: tuple[tuple[str, str, str, str], ...] = (
    ("equity", "broad", "US", "SPY IVV VOO VTI QQQ DIA IWM IWB IWV ITOT SCHB VV SCHX SPTM SPLG "
     "SPYM QQQM OEF MGC ONEQ RSP EQAL VXF"),
    ("equity", "size", "US", "IJH MDY VO IWR IVOO SCHM IJR VB IWC VTWO SCHA SPSM SLY SPMD VIOO"),
    ("equity", "style", "US", "IWF IWD IWN IWO IWP IWS IVW IVE VUG VTV VOE VOT VBR VBK IJS IJT "
     "IJJ IJK SCHG SCHV SPYG SPYV MGK MGV IUSG IUSV RPG RPV RZV RZG"),
    ("equity", "factor", "US", "MTUM QUAL USMV VLUE SIZE SPLV SPHB SPHQ SPHD PDP PRF FNDX FNDA "
     "DON DES DLN DGRW NOBL SDY DVY SCHD VIG VYM HDV DGRO SPYD FVD FDL PKW MOAT COWZ QVAL QMOM "
     "SYLD CALF DSTL AVUV AVLV DFAC DFAT DFAS DFUS JQUA JMOM VFMO VFVA VFQY LRGF SMLF XMMO "
     "XSVM OMFL SPMO SEIM"),
    ("equity", "factor", "international", "EFAV EEMV ACWV IMOM IVAL"),
    ("equity", "sector", "US", "XLK XLF XLE XLV XLY XLP XLI XLB XLU XLRE XLC VGT VFH VDE VHT "
     "VCR VDC VIS VAW VPU VOX IYW IYF IYE IYH IYC IYK IYJ IYM IDU IYZ FXL FXO FXH FXD FXG FXR "
     "FXZ FXU FXN RSPT RSPF RSPG RSPH RSPD RSPS RSPN RSPM RSPU FTEC FHLC FNCL FENY FSTA FDIS "
     "FIDU FMAT FUTY FCOM"),
    ("equity", "industry", "US", "SMH SOXX XSD PSI IGV SKYY CIBR HACK WCLD CLOU BOTZ ROBO AIQ "
     "FINX IPAY ARKK ARKW ARKG ARKF ARKQ ARKX FDN PNQI KBE KRE KIE KBWB KBWR IAI IAT IHF IHI "
     "XHE XHS XPH IHE PPH IBB XBI PJP XHB ITB PKB XRT RTH XOP OIH XES IEO IEZ FCG AMLP MLPA "
     "EMLP XME CGW ITA XAR PPA IYT XTN JETS BJK BETZ PEJ PAVE IFRA GRID SNSR DRIV IDRV KARS "
     "IGE IGM IGN SOCL ESPO HERO MSOS MJ BLOK BITQ"),
    ("equity", "industry", "global", "GDX GDXJ RING SIL SILJ COPX PICK SLX REMX LIT URA "
     "URNM NLR TAN ICLN QCLN PBW FAN PHO FIW MOO WOOD CUT IXN IXJ IXG IXC MXI JXI EXI KXI RXI"),
    ("real_estate", "reit", "US", "VNQ IYR SCHH RWR ICF USRT REM MORT KBWY REZ"),
    ("real_estate", "reit", "international", "VNQI RWX REET"),
    ("infrastructure", "listed", "global", "IGF GII NFRA TOLZ"),
    ("equity", "international_broad", "developed", "EFA IEFA VEA SCHF SPDW EFG EFV SCZ VSS "
     "GWX DLS HEFA DBEF EPP VPL"),
    ("equity", "region", "europe", "DFE HEDJ"),
    ("equity", "international_broad", "emerging", "EEM IEMG VWO SCHE SPEM AAXJ AIA EEMA FM FRN "
     "EMXC XSOE DEM DGS EMQQ GMF GML"),
    ("equity", "international_broad", "global", "ACWI ACWX VT VXUS VEU IXUS URTH"),
    ("equity", "region", "europe", "EZU FEZ VGK IEV IEUR SPEU BBEU"),
    ("equity", "region", "other", "ILF AFK GULF BBAX"),
    ("equity", "country", "japan", "EWJ DXJ BBJP HEWJ SCJ FLJP EWV EZJ"),
    ("equity", "country", "germany", "EWG HEWG DXGE FLGR EWGS"),
    ("equity", "country", "united_kingdom", "EWU EWUS FLGB"),
    ("equity", "country", "france", "EWQ FLFR"),
    ("equity", "country", "switzerland", "EWL FLSW"),
    ("equity", "country", "australia", "EWA FLAU"),
    ("equity", "country", "canada", "EWC BBCA FLCA"),
    ("equity", "country", "hong_kong", "EWH FLHK"),
    ("equity", "country", "singapore", "EWS"),
    ("equity", "country", "malaysia", "EWM"),
    ("equity", "country", "mexico", "EWW FLMX"),
    ("equity", "country", "south_korea", "EWY FLKR"),
    ("equity", "country", "taiwan", "EWT FLTW"),
    ("equity", "country", "brazil", "EWZ FLBR"),
    ("equity", "country", "china", "KWEB FXI MCHI ASHR KBA CNXT ECNS CHIQ CHIX MCHS"),
    ("equity", "country", "india", "INDA EPI PIN INDY SMIN FLIN"),
    ("equity", "country", "south_africa", "EZA"),
    ("equity", "country", "turkey", "TUR"),
    ("equity", "country", "thailand", "THD"),
    ("equity", "country", "indonesia", "EIDO IDX"),
    ("equity", "country", "poland", "EPOL"),
    ("equity", "country", "sweden", "EWD"),
    ("equity", "country", "netherlands", "EWN"),
    ("equity", "country", "belgium", "EWK"),
    ("equity", "country", "italy", "EWI"),
    ("equity", "country", "spain", "EWP"),
    ("equity", "country", "austria", "EWO"),
    ("equity", "country", "denmark", "EDEN"),
    ("equity", "country", "finland", "EFNL"),
    ("equity", "country", "norway", "NORW ENOR"),
    ("equity", "country", "ireland", "EIRL"),
    ("equity", "country", "greece", "GREK"),
    ("equity", "country", "portugal", "PGAL"),
    ("equity", "country", "israel", "EIS"),
    ("equity", "country", "new_zealand", "ENZL"),
    ("equity", "country", "argentina", "ARGT"),
    ("equity", "country", "chile", "ECH"),
    ("equity", "country", "peru", "EPU"),
    ("equity", "country", "colombia", "GXG COLO"),
    ("equity", "country", "vietnam", "VNM"),
    ("equity", "country", "philippines", "EPHE"),
    ("equity", "country", "saudi_arabia", "KSA FLSA"),
    ("equity", "country", "gulf", "UAE QAT KWT"),
    ("equity", "country", "pakistan", "PAK"),
    ("equity", "country", "nigeria", "NGE"),
    ("equity", "country", "egypt", "EGPT"),
    ("bond", "treasury_bill", "US", "BIL SHV SGOV TBIL USFR TFLO GBIL CLTL"),
    ("bond", "treasury_short", "US", "SHY VGSH SCHO SPTS"),
    ("bond", "treasury_intermediate", "US", "IEI VGIT SCHR SPTI IEF GOVT"),
    ("bond", "treasury_long", "US", "TLH TLT VGLT SPTL EDV ZROZ GOVZ"),
    ("bond", "tips", "US", "TIP VTIP STIP SCHP SPIP LTPZ STPZ TDTT"),
    ("bond", "aggregate", "US", "AGG BND SCHZ SPAB IUSB FBND BOND TOTL"),
    ("bond", "short_term", "US", "BIV BSV BLV MINT JPST ICSH NEAR GSY"),
    ("bond", "floating_rate", "US", "FLOT FLRN VRP"),
    ("bond", "mortgage", "US", "MBB VMBS SPMB GNMA"),
    ("bond", "municipal", "US", "MUB VTEB SUB SHM TFI HYD HYMB SHYD PZA CMF NYF"),
    ("bond", "investment_grade", "US", "LQD VCIT VCSH VCLT IGSB IGIB IGLB SPIB SPSB SPLB SPBO "
     "QLTA CORP"),
    ("bond", "high_yield", "US", "HYG JNK USHY SHYG SJNK HYLB ANGL FALN HYS PHB HYLS"),
    ("bond", "bank_loan_clo", "US", "BKLN SRLN FTSL JAAA CLOA CLOI"),
    ("bond", "em_debt", "emerging", "EMB VWOB PCY EMLC LEMB EBND HYEM CEMB EMHY"),
    ("bond", "international", "developed", "BNDX IAGG BWX IGOV BWZ WIP"),
    ("bond", "convertible", "US", "CWB ICVT"),
    ("bond", "preferred", "US", "PFF PGX PGF PFFD FPE PSK"),
    ("commodity", "broad", "global", "DBC GSG PDBC DJP COMT GCC RJI USCI COMB BCI FTGC CMDY GSP"),
    ("commodity", "precious_metal", "global", "GLD IAU SGOL GLDM SLV SIVR PPLT PALL GLTR DBP"),
    ("commodity", "industrial_metal", "global", "DBB CPER"),
    ("commodity", "energy", "global", "DBE DBO USO USL BNO UNG UNL UGA"),
    ("commodity", "agriculture", "global", "DBA CORN WEAT SOYB CANE TAGS"),
    ("currency", "usd_index", "US", "UUP UDN USDU"),
    ("currency", "single", "global", "FXE FXY FXB FXA FXC FXF CEW CYB"),
    ("volatility", "vix_futures", "US", "VIXY VXX VIXM VXZ UVXY SVXY UVIX SVIX"),
    ("alternative", "managed_futures", "global", "DBMF KMLM CTA WTMF FMF"),
    ("alternative", "multi_strategy", "global", "QAI MNA HDG BTAL CCOR SWAN TAIL PFIX IVOL"),
    ("alternative", "capital_efficient", "global", "NTSX NTSI NTSE GDE RSST RSSB RPAR UPAR"),
    ("option_overlay", "option_income", "US", "XYLD QYLD RYLD JEPI JEPQ DIVO SPYI QQQI XYLG QYLG "
     "SVOL PBP KNG PUTW"),
    ("crypto", "spot_or_futures", "global", "IBIT FBTC ARKB BITB GBTC ETHA ETHE BITO"),
    ("equity", "leveraged_inverse", "US", "SSO UPRO SPXL SPXS SPXU SDS SH QLD TQQQ SQQQ QID PSQ "
     "DDM UDOW SDOW DOG DXD UWM TNA TZA TWM RWM URTY SRTY MVV UMDD MIDU SOXL SOXS TECL TECS "
     "FAS FAZ UYG SKF LABU LABD DRN DRV URE SRS CURE RETL DPST NAIL WEBL FNGU BULZ USD ROM "
     "RXL UXI DIG DUG UPW UYM SMN SSG REW ERX ERY NUGT DUST JNUG JDST"),
    ("equity", "leveraged_inverse", "international", "EFO EFU EFZ EEV EUM EET FXP XPP YINN YANG "
     "EDC EDZ KORU"),
    ("commodity", "leveraged_inverse", "global", "UGL GLL AGQ ZSL UCO SCO BOIL KOLD"),
    ("currency", "leveraged_inverse", "global", "EUO ULE YCS YCL"),
    ("bond", "leveraged_inverse", "US", "TMF TMV TYD TYO UBT TBT UST PST TBF TTT"),
)

# Daily target multiple; 1.0 when not listed. Current mandate: several funds changed it
# (for example the Direxion energy and gold miner funds went from 3x to 2x in 2020).
_LEV = {
    3.0: "UPRO SPXL TQQQ UDOW TNA URTY UMDD MIDU SOXL TECL FAS LABU DRN CURE RETL DPST NAIL "
         "WEBL FNGU BULZ YINN EDC KORU TMF TYD",
    2.0: "SSO QLD DDM UWM MVV UYG URE USD ROM RXL UXI DIG UPW UYM EFO EET XPP EZJ ERX NUGT JNUG "
         "UGL AGQ UCO BOIL ULE YCL UBT UST",
    1.5: "UVXY",
    -3.0: "SPXS SPXU SQQQ SDOW TZA SRTY SOXS TECS FAZ LABD DRV YANG EDZ TMV TYO TTT",
    -2.0: "SDS QID DXD TWM SKF SRS DUG SMN SSG REW ERY DUST JDST EFU EEV FXP EWV GLL ZSL SCO "
          "KOLD EUO YCS TBT PST ",
    -1.0: "SH PSQ DOG RWM EFZ EUM TBF SVIX",
    -0.5: "SVXY",
}
LEVERAGE: dict[str, float] = {t: k for k, names in _LEV.items() for t in names.split()}
LEVERAGE["UVIX"] = 2.0

# Closed, matured or renamed exchange-traded products, listed from memory. This is a SAMPLE of
# well-known closures, not a census; "not listed today" is checked against the Nasdaq directory.
CLOSED_CANDIDATES = (
    "XIV ZIV TVIX TVIZ VIIX VIIZ XIVH XVZ UWTI DWTI UGAZ DGAZ UGLD DGLD USLV DSLV OIL OLEM "
    "OILU OILD GAZ DCNG JJC JJG JJA JJE JJM JJN JJP JJS JJT JJU JO SGG NIB BAL COW LD PGM PTM "
    "RJA RJI RJN RJZ GSP DEE DTO DZZ DGZ DGL DBS DGP AGA ADZ BDD BDG BOM BOS DBV CYB FXCH ICN "
    "BZF FXS FXSG FXM XRU RSX RSXJ ERUS RUSL RUSS PLND BRF BRAQ KOL HAO TAO ROOF GEX PUW FTAG "
    "HHH BHH TTH WMH UTH IAH RKH BDH BBH NY NYC INDL BRZU UBOT RXD SIJ SCC SZK SDD MZZ BIS EPV "
    "BSCE BSCF BSCG BSCH BSCI BSCJ BSCK IBDC IBDD IBDH IBDK IBDL IBDM XRLV HDGE CHEP MOM DYLS "
    "FUTS ALFA GURU MSXX EMLB EMDD FCAN FBZ EGPT NGE PAK IDX PGAL GXG CNY EU ERO DRR GBB INR "
    "XVIX VQT VZZB VZZ XXV IVOP VXAA IVO DTUS DTUL DTYS DTYL FLAT STPP DLBS DLBL TVC"
)

# --------------------------------------------------------------------------------- Yahoo
def safe_name(ticker: str) -> str:
    return ticker.replace("^", "IDX_").replace("=", "_EQ")


def _yf():
    import yfinance as yf

    cache = Path(os.environ.get("XASSET_YF_CACHE", Path(tempfile.gettempdir()) / "xasset_yf"))
    cache.mkdir(parents=True, exist_ok=True)
    yf.set_tz_cache_location(str(cache))
    yf.config.debug.hide_exceptions = False
    return yf


def _status_path(dataset: str) -> Path:
    return common.dataset_dir(dataset) / "download_status.jsonl"


def read_status(dataset: str) -> dict[str, dict]:
    """Last recorded Yahoo answer per ticker."""
    p = _status_path(dataset)
    out: dict[str, dict] = {}
    if p.exists():
        for line in p.read_text(encoding="utf-8").splitlines():
            rec = json.loads(line)
            out[rec["ticker"]] = rec
    return out


def yahoo_history(tickers: list[str], dataset: str, *, tz: str | None = NY,
                  start_label: str = "") -> None:
    """Fetch full daily history (raw, unadjusted OHLC plus Adj Close and actions) per ticker."""
    yf = _yf()
    from yfinance.exceptions import YFRateLimitError

    raw = common.dataset_dir(dataset) / "raw"
    raw.mkdir(parents=True, exist_ok=True)
    status = read_status(dataset)
    todo = [t for t in dict.fromkeys(tickers)
            if not (raw / f"{safe_name(t)}.parquet").exists()
            and status.get(t, {}).get("status") != "empty"]
    print(f"{start_label} {dataset}: {len(todo)} tickers to fetch of {len(tickers)}", flush=True)
    limited = 0
    for i, t in enumerate(todo):
        began = time.monotonic()
        if tz:
            yf.cache.get_tz_cache().store(t, tz)  # saves one request per US symbol
        rec = {"ticker": t, "status": "", "rows": 0}
        df = None
        for _ in range(3):
            try:
                span = {"start": "1970-01-01"} if t in NEEDS_START else {"period": "max"}
                df = yf.Ticker(t).history(interval="1d", auto_adjust=False, actions=True,
                                          timeout=30, **span)
                rec["status"] = "ok" if len(df) else "empty"
                break
            except YFRateLimitError:
                limited += 1
                if limited > 4:
                    raise SystemExit("Yahoo keeps rate limiting: stopped") from None
                time.sleep(120)
            except Exception as exc:  # yfinance raises many types; record the reason
                msg = f"{type(exc).__name__}: {exc}"
                gone = any(k in msg for k in ("delisted", "No data found", "PricesMissing",
                                              "TzMissing", "no price data", "Not Found"))
                rec["status"] = "empty" if gone else "error"
                rec["message"] = msg[:200]
                break
        if df is not None and len(df):
            df.index = pd.DatetimeIndex(df.index.strftime("%Y-%m-%d"), name="date")
            buf = io.BytesIO()
            df.to_parquet(buf, compression="zstd")
            out = raw / f"{safe_name(t)}.parquet"
            tmp = out.with_name(out.name + ".part")
            tmp.write_bytes(buf.getvalue())
            os.replace(tmp, out)
            rec["rows"] = int(len(df))
            prov = {"url": f"yfinance {yf.__version__} Ticker({t!r}).history(period='max', "
                           "interval='1d', auto_adjust=False, actions=True)",
                    "file": f"raw/{out.name}", "bytes": len(buf.getvalue()),
                    "sha256": hashlib.sha256(buf.getvalue()).hexdigest(),
                    "retrieved_utc": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "last_modified": None}
            with open(common.dataset_dir(dataset) / "provenance.jsonl", "a",
                      encoding="utf-8") as fh:
                fh.write(json.dumps(prov) + "\n")
        with open(_status_path(dataset), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec) + "\n")
        if (i + 1) % 100 == 0:
            print(f"  {i + 1}/{len(todo)}", flush=True)
        time.sleep(max(0.0, PAUSE - (time.monotonic() - began)))


def raw_frame(ticker: str, dataset: str) -> pd.DataFrame | None:
    p = common.dataset_dir(dataset) / "raw" / f"{safe_name(ticker)}.parquet"
    return pd.read_parquet(p) if p.exists() else None


COLS = {"Open": "open", "High": "high", "Low": "low", "Close": "close",
        "Adj Close": "adj_close", "Volume": "volume", "Dividends": "dividend",
        "Stock Splits": "split", "Capital Gains": "capital_gain"}


def tidy(df: pd.DataFrame, last: pd.Timestamp = LAST_SESSION) -> pd.DataFrame:
    """Rename, drop rows without a close, add one adjustment factor per day and adjusted OHLC.

    ``factor = adj_close / close``; ``adj_open = open * factor`` and so on. A bar is dropped
    only if it has no positive close; other defects are flagged by the checks, not repaired.
    """
    out = df.rename(columns=COLS)
    for c in COLS.values():
        if c not in out:
            out[c] = 0.0 if c in ("dividend", "split", "capital_gain") else np.nan
    out = out[list(COLS.values())].astype(float)
    out = out[(out.index <= last) & (out["close"] > 0)]
    out = out[~out.index.duplicated(keep="last")].sort_index()
    out["factor"] = out["adj_close"] / out["close"]
    out.loc[~(out["factor"] > 0), "factor"] = np.nan
    for c in ("open", "high", "low"):
        v = out[c].where(out[c] > 0)
        out[f"adj_{c}"] = v * out["factor"]
    return out


# --------------------------------------------------------------------------- ETF symbols
def parse_symbol_directory(text: str, exchange_col: str | None) -> pd.DataFrame:
    """Parse nasdaqlisted.txt / otherlisted.txt into ``symbol, name, etf, test``."""
    rows = [ln.split("|") for ln in text.splitlines() if ln and not ln.startswith("File ")]
    head, body = rows[0], rows[1:]
    d = pd.DataFrame([r for r in body if len(r) == len(head)], columns=head)
    sym = d["Symbol"] if "Symbol" in d else d["ACT Symbol"]
    return pd.DataFrame({"symbol": sym.str.strip(), "name": d["Security Name"].str.strip(),
                         "etf": d["ETF"].str.strip().eq("Y"),
                         "test": d["Test Issue"].str.strip().eq("Y")})


def etf_symbols() -> pd.DataFrame:
    frames = []
    for f in ("nasdaqlisted", "otherlisted"):
        p = common.fetch(NASDAQ_DIR.format(f), ETF, f"{f}.txt")
        frames.append(parse_symbol_directory(p.read_text(encoding="utf-8", errors="replace"), None))
    d = pd.concat(frames, ignore_index=True)
    d = d[~d["test"]].drop_duplicates("symbol")
    common.save_clean(d.reset_index(drop=True), ETF, "symbol_directory")
    print(f"directory: {len(d)} symbols, {int(d['etf'].sum())} ETFs", flush=True)
    return d


def curated() -> dict[str, tuple[str, str, str]]:
    """ticker -> (asset_class, sub_class, region); the first group that names a ticker wins."""
    out: dict[str, tuple[str, str, str]] = {}
    for asset, sub, region, names in GROUPS:
        for t in names.split():
            out.setdefault(t, (asset, sub, region))
    return out


def etf_download() -> None:
    yahoo_history(list(curated()), ETF, start_label="curated")


def screen_list() -> list[str]:
    d = common.read_clean(ETF, "symbol_directory")
    known = curated()
    syms = d.loc[d["etf"], "symbol"]
    syms = [s.replace(".", "-") for s in syms if "$" not in s]
    return [s for s in syms if s not in known]


def etf_screen() -> None:
    """Every other listed ETF, full history (liquidity is judged afterwards)."""
    yahoo_history(screen_list(), ETF, start_label="screen")


def etf_closed() -> None:
    names = [t for t in CLOSED_CANDIDATES.split() if t not in curated()]
    yahoo_history(names, ETF, start_label="closed")


# ------------------------------------------------------------------------- known errors
# bars removed from the CLEAN tables (raw files stay as served); reason in the data sheet
KNOWN_BAD_BARS = {
    # 10-for-1 split effective that day (abrdn announcement) not applied by Yahoo on retrieval
    ("GLTR", "2026-12-21"),
    # futures: price off by a factor of ten
    ("6J=F", "2001-12-17"),
    # low 0.27 and close 10.17 between two bars near 28.8: bad print (judgement)
    ("DFEN", "2024-06-03"),
}
# Yahoo records one reverse split twice and rescales the history before the first entry twice.
# Seen in the data only (price jumps by exactly the ratio on the first entry; judgement).
# (ticker, date of the first, spurious entry) -> factor for all earlier prices
KNOWN_DOUBLE_SPLITS = {("MUD", "2026-03-05"): 0.1, ("NVDS", "2023-08-09"): 0.2}
# permanent level break with no recorded action: flagged, not changed
KNOWN_UNEXPLAINED = {("LITZ", "2026-12-11")}
# left out of the clean ETF panel: not usable as served
CLEAN_EXCLUDE = {
    "ARKB": "Yahoo served only 3 bars for a fund listed since 2024",
    "FUTS": "candidate closed fund; the symbol returns a different, broken series",
    "IVO": "closed fund; zero-volume bars with 30-fold daily moves",
    "JO": "closed fund; one bar only",
}


def fix_double_split(ticker: str, d: pd.DataFrame) -> pd.DataFrame:
    """Undo a split that Yahoo applied twice (see KNOWN_DOUBLE_SPLITS)."""
    for (t, day), factor in KNOWN_DOUBLE_SPLITS.items():
        if t != ticker:
            continue
        d = d.copy()
        before = d.index < pd.Timestamp(day)
        money = [c for c in d.columns if c.startswith("adj_") or c in
                 ("open", "high", "low", "close", "dividend", "capital_gain")]
        d.loc[before, money] = d.loc[before, money] * factor
        d.loc[before, "volume"] = d.loc[before, "volume"] / factor
        d.loc[pd.Timestamp(day), "split"] = 0.0
    return d


def drop_known(ticker: str, d: pd.DataFrame | pd.Series) -> pd.DataFrame | pd.Series:
    bad = [pd.Timestamp(day) for t, day in KNOWN_BAD_BARS if t == ticker]
    return d[~d.index.isin(bad)] if bad else d


def suspect_bars(d: pd.DataFrame, market: pd.Series, leverage: float = 1.0) -> pd.DataFrame:
    """Flag (never remove) one-day spikes that reverse the next day while SPY was quiet.

    Move above 10% x leverage, next move above 70% of that with the opposite sign, two-day
    net under half of it, SPY under 3% on both days. ``thin``: under 250,000 USD traded.
    """
    r = d["adj_close"].pct_change(fill_method=None)
    th = 0.10 * max(1.0, abs(leverage))
    nx = r.shift(-1)
    today, after = market.reindex(r.index), market.shift(-1).reindex(r.index)
    quiet = today.abs().lt(0.03) & after.abs().lt(0.03)
    hit = (r.abs() > th) & (nx.abs() > 0.7 * th) & (np.sign(r) != np.sign(nx)) \
        & (((1 + r) * (1 + nx) - 1).abs() < 0.5 * th) & quiet
    return pd.DataFrame({"ret": r[hit], "next_ret": nx[hit], "close": d["close"][hit],
                         "thin": (d["close"] * d["volume"])[hit] < 250_000})


def range_bars(d: pd.DataFrame, leverage: float = 1.0) -> pd.DataFrame:
    """Flag bars whose low or high lies more than 25% x leverage outside open and close.

    Some are real (6 May 2010, 24 August 2015), some are bad prints; nothing is removed.
    """
    width = 0.25 * max(1.0, abs(leverage))
    lo, hi = d[["open", "close"]].min(axis=1), d[["open", "close"]].max(axis=1)
    hit = (d["low"] < lo * (1 - width)) | (d["high"] > hi * (1 + width))
    return pd.DataFrame({"close": d["close"][hit],
                         "thin": (d["close"] * d["volume"])[hit] < 250_000})


# ------------------------------------------------------------------------------ ETF meta
ISSUERS = (
    "iShares", "SPDR", "Vanguard", "Invesco", "ProShares", "Direxion", "VanEck", "WisdomTree",
    "Global X", "First Trust", "Schwab", "Xtrackers", "JPMorgan", "J.P. Morgan", "PIMCO",
    "KraneShares", "Franklin", "Fidelity", "Goldman Sachs", "ARK", "Pacer", "Amplify", "Innovator",
    "Dimensional", "Avantis", "Capital Group", "Simplify", "YieldMax", "GraniteShares", "T-Rex",
    "Defiance", "Roundhill", "NEOS", "Janus Henderson", "Nuveen", "FlexShares", "Sprott",
    "abrdn", "Teucrium", "United States", "iPath", "iMGP", "Alerian", "ALPS", "Cambria",
    "AdvisorShares",
    "Alpha Architect", "BlackRock", "Grayscale", "Bitwise", "Volatility Shares", "MicroSectors",
    "Tradr", "Leverage Shares", "Principal", "Hartford", "PGIM", "BondBloxx", "Eaton Vance",
    "T. Rowe", "AllianzIM", "FT Vest", "REX", "KFA", "Columbia", "American Century", "Harbor",
)


def issuer_of(name: str) -> str:
    low = name.lower()
    for i in ISSUERS:
        if i.lower() in low:
            return {"J.P. Morgan": "JPMorgan"}.get(i, i)
    return ""


def classify_by_name(name: str) -> tuple[str, str, str, float]:
    """Rough class from the security name, for symbols outside the curated list."""
    n = f" {name.lower()} "
    lev = 1.0
    ultra_short_income = any(k in n for k in ("ultra-short", "ultra short", "ultrashort")) and any(
        k in n for k in ("income", "bond", "duration", "maturity", "municipal", "government"))
    inverse = any(k in n for k in (" inverse", " bear ", "-1x", " -1x", "short bitcoin",
                                   "proshares short ", "ultrashort", "ultrapro short"))
    if not ultra_short_income:
        for k, v in (("3x", 3.0), ("ultrapro", 3.0), ("2x", 2.0), ("ultra ", 2.0),
                     ("ultrashort", 2.0), ("1.5x", 1.5), ("1.75x", 1.75), ("4x", 4.0),
                     ("1.25x", 1.25)):
            if k in n:
                lev = v
                break
        if inverse:
            lev = -lev
    pairs = (
        (("treasury", "t-bill", "bond", "municipal", "muni", "income etf", "credit", "mortgage",
          "loan", "clo ", "duration", "debt", "tips"), "bond"),
        (("gold", "silver", "commodity", "oil", "natural gas", "copper", "platinum"), "commodity"),
        (("bitcoin", "ether", "solana", "xrp", "crypto"), "crypto"),
        (("reit", "real estate"), "real_estate"),
        (("currency", "dollar index", "yen trust", "euro trust"), "currency"),
        (("vix", "volatility futures"), "volatility"),
        (("option", "premium", "buywrite", "covered call", "yieldmax", "buffer", "defined"),
         "option_overlay"),
    )
    asset = "equity"
    for keys, cls in pairs:
        if any(k in n for k in keys):
            asset = cls
            break
    if "yieldmax" in n or "option income" in n:
        return "option_overlay", "option_income", "US", 1.0
    single = abs(lev) > 1 and any(k in n for k in (" daily ", "daily target")) and not any(
        k in n for k in ("s&p", "nasdaq", "russell", "dow", "index", "sector", "semiconductor",
                         "treasury", "gold", "silver", "bitcoin", "ether", "crude", "natural gas",
                         "miners", "msci", "ftse", "aerospace", "utilities", "biotech", "financial",
                         "energy", "technology", "china", "treasur", "homebuild", "retail"))
    sub = "single_stock_leveraged" if single else "name_rule"
    region = "US" if asset != "equity" else "unclassified"
    return asset, sub, region, lev


def build_meta(frames: dict[str, pd.DataFrame], directory: pd.DataFrame,
               min_dollar_volume: float) -> pd.DataFrame:
    known = curated()
    names = dict(zip(directory["symbol"].str.replace(".", "-", regex=False), directory["name"],
                     strict=False))
    listed = set(directory["symbol"].str.replace(".", "-", regex=False))
    rows = []
    for t, d in frames.items():
        name = names.get(t, "")
        if t in known:
            asset, sub, region = known[t]
            lev, how = LEVERAGE.get(t, 1.0), "curated"
        else:
            asset, sub, region, lev = classify_by_name(name)
            how = "name_rule"
        year = d[d.index > LAST_SESSION - pd.Timedelta(days=365)]
        dv = float((year["close"] * year["volume"]).median()) if len(year) else np.nan
        rows.append({"ticker": t, "name": name, "asset_class": asset, "sub_class": sub,
                     "region": region, "leverage": lev, "classified_by": how,
                     "issuer": issuer_of(name), "first": d.index[0], "last": d.index[-1],
                     "rows": len(d), "listed": t in listed,
                     "median_dollar_volume_1y": dv,
                     "n_dividends": int((d["dividend"] > 0).sum()),
                     "n_splits": int((d["split"] > 0).sum()),
                     "n_capital_gains": int((d["capital_gain"] > 0).sum())})
    m = pd.DataFrame(rows)
    liquid = m["median_dollar_volume_1y"] >= min_dollar_volume
    m["curated"] = m["classified_by"].eq("curated")
    m["in_clean"] = m["curated"] | liquid
    m["liquid"] = liquid
    return m.sort_values("ticker").reset_index(drop=True)


def etf_clean(min_dollar_volume: float = 5e6) -> None:
    """One long table of all curated ETFs plus every other ETF above the liquidity threshold.

    The threshold uses the LAST year's volume, so membership of the set is known only today: it
    must not be used to select a universe in the past.
    """
    raw = common.dataset_dir(ETF) / "raw"
    directory = common.read_clean(ETF, "symbol_directory")
    listed = set(directory["symbol"].str.replace(".", "-", regex=False))
    closed = set(CLOSED_CANDIDATES.split())
    frames = {}
    for p in sorted(raw.glob("*.parquet")):
        d = fix_double_split(p.stem, drop_known(p.stem, tidy(pd.read_parquet(p))))
        if len(d):
            frames[p.stem] = d
    meta = build_meta(frames, directory, min_dollar_volume)
    meta.loc[meta["ticker"].isin(closed) & ~meta["ticker"].isin(listed), "in_clean"] = True
    meta.loc[meta["ticker"].isin(CLEAN_EXCLUDE), "in_clean"] = False
    keep = meta.loc[meta["in_clean"], "ticker"]
    long = pd.concat([frames[t].assign(ticker=t) for t in keep])
    long.index.name = "date"
    long["ticker"] = long["ticker"].astype("category")
    common.save_clean(long, ETF, "daily")
    common.save_clean(meta, ETF, "meta")
    meta.to_csv(common.dataset_dir(ETF) / "clean" / "meta.csv", index=False)
    spy = frames["SPY"]["adj_close"].pct_change(fill_method=None)
    lev = meta.set_index("ticker")["leverage"]
    sus = [suspect_bars(frames[t], spy, lev[t]).assign(ticker=t, kind="reversal") for t in keep]
    sus += [range_bars(frames[t], lev[t]).assign(ticker=t, kind="range") for t in keep]
    sus += [frames[t].loc[[pd.Timestamp(day)], ["close"]].assign(ticker=t, kind="level_break")
            for t, day in sorted(KNOWN_UNEXPLAINED) if t in set(keep)]
    sus = pd.concat(sus).sort_values(["ticker"], kind="stable")
    sus.index.name = "date"
    sus.to_csv(common.dataset_dir(ETF) / "clean" / "suspect_bars.csv")
    print(f"suspect bars {sus['kind'].value_counts().to_dict()}", flush=True)
    print(f"raw frames {len(frames)}, in clean {len(keep)}, rows {len(long)}", flush=True)


# ------------------------------------------------------------------------------ fx_rates
FX = "fx_rates"
FRED_CSV = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
ECB_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"

# group -> series ids
FRED_SERIES: dict[str, str] = {
    "treasury_yield": "DGS1MO DGS3MO DGS6MO DGS1 DGS2 DGS3 DGS5 DGS7 DGS10 DGS20 DGS30",
    "money_market": "DTB4WK DTB3 DTB6 DFF EFFR SOFR IORB",
    "spread_breakeven": "T10Y2Y T10Y3M T5YIE T10YIE T5YIFR DFII5 DFII10 DFII30",
    "credit": "DAAA DBAA AAA10Y BAA10Y BAMLH0A0HYM2 BAMLC0A0CM BAMLH0A0HYM2EY "
              "BAMLHYH0A0HYM2TRIV BAMLCC0A0CMTRIV AAA BAA",
    "fx_h10": "DEXUSEU DEXJPUS DEXUSUK DEXCAUS DEXSZUS DEXUSAL DEXUSNZ DEXSDUS DEXNOUS "
              "DEXDNUS DEXMXUS DEXBZUS DEXCHUS DEXHKUS DEXINUS DEXKOUS DEXSFUS DEXSIUS DEXTAUS "
              "DEXTHUS DEXMAUS DEXSLUS DEXVZUS DEXGEUS DEXFRUS DEXITUS",
    "usd_index": "DTWEXBGS DTWEXAFEGS DTWEXEMEGS DTWEXM",
    "commodity": "DCOILWTICO DCOILBRENTEU DHHNGSP PCOPPUSDM",
    "volatility": "VIXCLS VXVCLS VXNCLS OVXCLS GVZCLS",
    "conditions": "NFCI ANFCI STLFSI4 USREC USEPUINDXD",
    "equity_second_source": "SP500 DJIA NASDAQCOM NASDAQ100 NIKKEI225",
}
RATE_COUNTRIES = "US EZ JP GB CH CA AU NZ SE NO DK MX BR ZA KR IN PL HU CZ TR CL CO ID IL CN RU " \
                 "DE FR IT"
# OECD main economic indicators as republished by FRED, monthly, percent a year
RATE_PATTERNS = {"interbank_3m": "IR3TIB01{}M156N", "call_money": "IRSTCI01{}M156N",
                 "gov_10y": "IRLTLT01{}M156N"}


def fred_ids() -> dict[str, str]:
    """series id -> group."""
    out = {s: g for g, names in FRED_SERIES.items() for s in names.split()}
    for g, pat in RATE_PATTERNS.items():
        out.update({pat.format(c): g for c in RATE_COUNTRIES.split()})
    return out


def parse_fred(text: str) -> pd.Series:
    """One fredgraph CSV (date, value); FRED's missing marker '.' or blank becomes NaN."""
    d = pd.read_csv(io.StringIO(text))
    if d.shape[1] != 2 or not d.columns[0].lower().endswith("date"):
        raise ValueError(f"not a FRED series file: {list(d.columns)}")
    s = pd.to_numeric(d.iloc[:, 1], errors="coerce")
    s.index = pd.DatetimeIndex(pd.to_datetime(d.iloc[:, 0]), name="date")
    s.name = d.columns[1]
    return s.astype(float)


def fx_download() -> None:
    import requests

    failures = []
    common.fetch(ECB_URL, FX, "eurofxref-hist.zip")
    for sid in fred_ids():
        try:
            common.fetch(FRED_CSV.format(sid), FX, f"fred/{sid}.csv", ua=None)
        except requests.HTTPError as exc:
            code = exc.response.status_code
            if code == 403:
                raise SystemExit(f"FRED refused (403) at {sid}: stopped") from exc
            failures.append({"series": sid, "http": code})
            time.sleep(PAUSE)
    (common.dataset_dir(FX) / "fred_failures.json").write_text(json.dumps(failures, indent=1))
    print(f"FRED: {len(fred_ids()) - len(failures)} series, not available: "
          f"{[f['series'] for f in failures]}", flush=True)


def parse_ecb(zip_bytes: bytes) -> pd.DataFrame:
    """ECB history: units of currency per 1 EUR; 'N/A' becomes NaN."""
    import zipfile

    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])), na_values=["N/A"])
    d = d.loc[:, ~d.columns.str.startswith("Unnamed")]
    d.index = pd.DatetimeIndex(pd.to_datetime(d.pop("Date")), name="date")
    return d.sort_index().astype(float)


def fred_available(dates: pd.DatetimeIndex, group: str) -> pd.DatetimeIndex:
    """Conservative first date on which an observation may be used (assumed lags).

    Daily series: next business day. Monthly series: first day of the second month after the
    observation month (one full month of publication lag). H.10 FX: the Monday after the week.
    """
    if group in ("interbank_3m", "call_money", "gov_10y"):
        return dates + pd.offsets.MonthBegin(2)
    if group == "fx_h10":
        return dates + pd.to_timedelta(7 - dates.day_of_week, unit="D")
    if group == "conditions":
        return dates + pd.Timedelta(days=45)
    return dates + pd.offsets.BDay(1)


def fx_clean() -> None:
    root = common.dataset_dir(FX)
    ecb = parse_ecb((root / "raw" / "eurofxref-hist.zip").read_bytes())
    common.save_clean(ecb, FX, "ecb_eur")
    parts, meta = [], []
    for sid, group in fred_ids().items():
        p = root / "raw" / "fred" / f"{sid}.csv"
        if not p.exists():
            continue
        s = parse_fred(p.read_text(encoding="utf-8")).dropna()
        if s.empty:
            continue
        monthly = len(s) > 2 and np.median(np.diff(s.index.values).astype("timedelta64[D]")
                                           .astype(int)) > 20
        avail = fred_available(s.index, group)
        if monthly and group not in ("interbank_3m", "call_money", "gov_10y", "conditions"):
            avail = s.index + pd.offsets.MonthBegin(2)
        parts.append(pd.DataFrame({"series": sid, "value": s.to_numpy(), "available": avail},
                                  index=s.index))
        meta.append({"series": sid, "group": group, "rows": len(s), "first": s.index[0],
                     "last": s.index[-1], "monthly": bool(monthly)})
    long = pd.concat(parts)
    long.index.name = "date"
    common.save_clean(long, FX, "fred")
    common.save_clean(pd.DataFrame(meta), FX, "fred_meta")
    print(f"ECB {ecb.shape} to {ecb.index[-1].date()}; FRED {len(meta)} series", flush=True)


# --------------------------------------------------------------------------- index_daily
IDX = "index_daily"
# symbol | name | currency | time zone | regular close (local) | return type | ETFs (local, US)
# Return type and close times are from the author's knowledge of the index rules; they are not
# read from Yahoo. Current close times only: several exchanges changed theirs over the years.
INDICES = """
^GSPC|S&P 500|USD|America/New_York|16:00|price|SPY
^SP500TR|S&P 500 total return|USD|America/New_York|16:00|total|SPY
^NDX|Nasdaq-100|USD|America/New_York|16:00|price|QQQ
^XNDX|Nasdaq-100 total return|USD|America/New_York|16:00|total|QQQ
^IXIC|Nasdaq Composite|USD|America/New_York|16:00|price|ONEQ
^RUT|Russell 2000|USD|America/New_York|16:00|price|IWM
^RUTTR|Russell 2000 total return|USD|America/New_York|16:00|total|IWM
^DJI|Dow Jones Industrial Average|USD|America/New_York|16:00|price|DIA
^MID|S&P MidCap 400|USD|America/New_York|16:00|price|MDY
^SP600|S&P SmallCap 600|USD|America/New_York|16:00|price|IJR
^OEX|S&P 100|USD|America/New_York|16:00|price|OEF
^NYA|NYSE Composite|USD|America/New_York|16:00|price|VTI
^SOX|PHLX Semiconductor|USD|America/New_York|16:00|price|SOXX
^DJT|Dow Jones Transportation|USD|America/New_York|16:00|price|IYT
^DJU|Dow Jones Utility|USD|America/New_York|16:00|price|XLU
^GDAXI|DAX (performance index)|EUR|Europe/Berlin|17:30|total|EXS1.DE EWG
^MDAXI|MDAX (performance index)|EUR|Europe/Berlin|17:30|total|EXS3.DE
^SDAXI|SDAX (performance index)|EUR|Europe/Berlin|17:30|total|EXSE.DE
^TECDAX|TecDAX (performance index)|EUR|Europe/Berlin|17:30|total|EXS2.DE
^STOXX50E|Euro Stoxx 50|EUR|Europe/Berlin|17:30|price|EXW1.DE FEZ
^STOXX|Stoxx Europe 600|EUR|Europe/Berlin|17:30|price|EXSA.DE VGK
^FTSE|FTSE 100|GBP|Europe/London|16:30|price|ISF.L EWU
^FTMC|FTSE 250|GBP|Europe/London|16:30|price|MIDD.L
^FCHI|CAC 40|EUR|Europe/Paris|17:30|price|CAC.PA EWQ
^IBEX|IBEX 35|EUR|Europe/Madrid|17:30|price|BBVAI.MC EWP
FTSEMIB.MI|FTSE MIB|EUR|Europe/Rome|17:30|price|ETFMIB.MI EWI
^AEX|AEX|EUR|Europe/Amsterdam|17:30|price|IAEX.AS EWN
^BFX|BEL 20|EUR|Europe/Brussels|17:30|price|EWK
^ATX|ATX|EUR|Europe/Vienna|17:30|price|EWO
^SSMI|SMI|CHF|Europe/Zurich|17:30|price|CSSMI.SW EWL
^OMX|OMX Stockholm 30|SEK|Europe/Stockholm|17:30|price|XACT-OMXS30.ST EWD
^OMXC25|OMX Copenhagen 25|DKK|Europe/Copenhagen|17:00|price|EDEN
^OMXH25|OMX Helsinki 25|EUR|Europe/Helsinki|18:30|price|EFNL
OBX.OL|OBX (total return)|NOK|Europe/Oslo|16:20|total|NORW
^N225|Nikkei 225|JPY|Asia/Tokyo|15:30|price|1321.T EWJ
^TOPX|TOPIX|JPY|Asia/Tokyo|15:30|price|1306.T
998405.T|TOPIX (alternative symbol)|JPY|Asia/Tokyo|15:30|price|1306.T
^HSI|Hang Seng|HKD|Asia/Hong_Kong|16:00|price|2800.HK EWH
^HSCE|Hang Seng China Enterprises|HKD|Asia/Hong_Kong|16:00|price|2828.HK FXI
000001.SS|SSE Composite|CNY|Asia/Shanghai|15:00|price|510210.SS
000300.SS|CSI 300|CNY|Asia/Shanghai|15:00|price|510300.SS ASHR
399001.SZ|Shenzhen Component|CNY|Asia/Shanghai|15:00|price|159903.SZ
^AXJO|S&P/ASX 200|AUD|Australia/Sydney|16:10|price|STW.AX EWA
^AORD|All Ordinaries|AUD|Australia/Sydney|16:10|price|VAS.AX
^NZ50|S&P/NZX 50 (gross)|NZD|Pacific/Auckland|16:45|total|ENZL
^GSPTSE|S&P/TSX Composite|CAD|America/Toronto|16:00|price|XIU.TO EWC
^BVSP|Ibovespa (total return by construction)|BRL|America/Sao_Paulo|17:00|total|BOVA11.SA EWZ
^MXX|S&P/BMV IPC|MXN|America/Mexico_City|15:00|price|NAFTRACISHRS.MX EWW
^MERV|S&P Merval|ARS|America/Argentina/Buenos_Aires|17:00|price|ARGT
^IPSA|S&P IPSA|CLP|America/Santiago|16:00|price|ECH
^KS11|KOSPI|KRW|Asia/Seoul|15:30|price|069500.KS EWY
^KS200|KOSPI 200|KRW|Asia/Seoul|15:30|price|069500.KS
^TWII|TAIEX|TWD|Asia/Taipei|13:30|price|0050.TW EWT
^BSESN|BSE Sensex|INR|Asia/Kolkata|15:30|price|INDA
^NSEI|Nifty 50|INR|Asia/Kolkata|15:30|price|NIFTYBEES.NS INDY
^STI|Straits Times|SGD|Asia/Singapore|17:00|price|ES3.SI EWS
^JKSE|Jakarta Composite|IDR|Asia/Jakarta|16:00|price|EIDO
^KLSE|FTSE Bursa Malaysia KLCI|MYR|Asia/Kuala_Lumpur|17:00|price|0820EA.KL EWM
^SET.BK|SET Index|THB|Asia/Bangkok|16:30|price|THD
^TA125.TA|TA-125|ILS|Asia/Jerusalem|17:25|price|EIS
XU100.IS|BIST 100|TRY|Europe/Istanbul|18:00|price|TUR
^J203.JO|FTSE/JSE All Share|ZAR|Africa/Johannesburg|17:00|price|EZA
WIG20.WA|WIG20|PLN|Europe/Warsaw|17:00|price|EPOL
"""


def index_table() -> pd.DataFrame:
    rows = [ln.split("|") for ln in INDICES.strip().splitlines()]
    d = pd.DataFrame(rows, columns=["symbol", "name", "currency", "tz", "close_local",
                                    "return_type", "etfs"])
    for label, day in (("close_ny_january", "2026-01-15"), ("close_ny_july", "2026-07-15")):
        d[label] = [
            pd.Timestamp(f"{day} {c}").tz_localize(z).tz_convert(NY).strftime(
                "%H:%M" if pd.Timestamp(f"{day} {c}").tz_localize(z).tz_convert(NY).date()
                == pd.Timestamp(day).date() else "%H:%M (previous day)")
            for c, z in zip(d["close_local"], d["tz"], strict=True)]
    return d


def index_download() -> None:
    t = index_table()
    yahoo_history(list(t["symbol"]), IDX, tz=None, start_label="indices")
    etfs = [e for names in t["etfs"] for e in names.split()]
    yahoo_history(etfs, IDX, tz=None, start_label="paired ETFs")


def ohlc_year_table(d: pd.DataFrame) -> pd.DataFrame:
    """Per year: shares of bars whose open, high or low look synthetic or are impossible.

    ``d`` has columns open, high, low, close (one row per session, ascending). Shares are of all
    rows of the year. ``open_is_prev_close``: open equals the previous close; ``flat``: high
    equals low; ``hl_from_oc``: high is exactly max(open, close) AND low exactly min(open,
    close); ``hl_from_cc``: the same against max/min of previous close and close;
    ``missing``: any of O, H, L absent or not positive; ``violation``: high below max(O, C) or
    low above min(O, C) by more than 0.01%.
    """
    o, h, low, c = (d[k].where(d[k] > 0) for k in ("open", "high", "low", "close"))
    pc = c.shift(1)

    def eq(a, b):
        return (a - b).abs() <= 1e-6 * b.abs()

    top, bot = np.maximum(o, c), np.minimum(o, c)
    top2, bot2 = np.maximum(pc, c), np.minimum(pc, c)
    flags = pd.DataFrame({
        "missing": o.isna() | h.isna() | low.isna(),
        "open_is_prev_close": eq(o, pc),
        "open_is_close": eq(o, c),
        "flat": eq(h, low),
        "hl_from_oc": eq(h, top) & eq(low, bot),
        "hl_from_cc": eq(h, top2) & eq(low, bot2),
        "violation": (h < top * (1 - 1e-4)) | (low > bot * (1 + 1e-4)),
        "close_at_extreme": eq(c, h) | eq(c, low),
    }, index=d.index).astype(float)
    g = flags.groupby(flags.index.year)
    out = g.mean()
    out.insert(0, "n", g.size())
    out.index.name = "year"
    return out


def real_from(ok: pd.Series) -> float:
    """First year from which every later year passes (the last, partial year included)."""
    bad = ok.index[~ok.to_numpy(dtype=bool)]
    good = ok.index[ok.index > bad.max()] if len(bad) else ok.index
    return float(good.min()) if len(good) else np.nan


def hl_pass(y: pd.DataFrame) -> pd.Series:
    """High and low usable in a year (thresholds chosen here, see the data sheet)."""
    return ((y["missing"] <= 0.02) & (y["flat"] <= 0.02) & (y["hl_from_oc"] <= 0.15)
            & (y["hl_from_cc"] <= 0.15) & (y["violation"] <= 0.02)
            & (y["close_at_extreme"] <= 0.30))


def open_pass(y: pd.DataFrame) -> pd.Series:
    return (y["missing"] <= 0.02) & (y["open_is_prev_close"] <= 0.20)


def ibs(d: pd.DataFrame) -> pd.Series:
    """Internal bar strength (close - low) / (high - low); NaN for flat or broken bars."""
    rng = d["high"] - d["low"]
    out = (d["close"] - d["low"]) / rng.where(rng > 0)
    return out.where((out >= -0.001) & (out <= 1.001))


def index_clean() -> None:
    t = index_table()
    frames, etfs, years = [], [], []
    meta = []
    cur = pd.Timestamp(LAST_SESSION)
    for r in t.to_dict("records"):
        raw = raw_frame(r["symbol"], IDX)
        rec = dict(r)
        if raw is None or raw.empty:
            rec.update(served=False)
            meta.append(rec)
            continue
        d = tidy(raw, cur)
        if len(d) < 100:  # Yahoo serves only the latest bar for some symbols
            rec.update(served=False)
            meta.append(rec)
            continue
        y = ohlc_year_table(d)
        hp, op = hl_pass(y), open_pass(y)
        y = y.assign(symbol=r["symbol"], hl_ok=hp, open_ok=op)
        pair = []
        for e in r["etfs"].split():
            raw_e = raw_frame(e, IDX)
            if raw_e is None or raw_e.empty:
                pair.append(f"{e}: not served")
                continue
            de = tidy(raw_e, cur)
            # same-calendar-day IBS agreement: meaningful only if both bars are genuine
            both = pd.concat({"i": ibs(d), "e": ibs(de)}, axis=1, join="inner").dropna()
            corr = {yr: x["i"].corr(x["e"]) for yr, x in both.groupby(both.index.year)
                    if len(x) > 50}
            y[f"ibs_corr_{'local' if '.' in e else 'us'}"] = pd.Series(corr, dtype=float).reindex(
                y.index)
            pair.append(f"{e}: from {de.index[0].date()}, ibs corr "
                        f"{both['i'].corr(both['e']):.2f} on {len(both)} days")
        years.append(y.reset_index())
        rec.update(served=True, first=d.index[0], last=d.index[-1], rows=len(d),
                   hl_real_from=real_from(hp), open_real_from=real_from(op),
                   pairs="; ".join(pair))
        meta.append(rec)
        frames.append(d[["open", "high", "low", "close", "adj_close", "volume"]]
                      .assign(symbol=r["symbol"]))
    for e in dict.fromkeys(e for names in t["etfs"] for e in names.split()):
        raw_e = raw_frame(e, IDX)
        if raw_e is not None and len(raw_e):
            etfs.append(tidy(raw_e, cur).assign(ticker=e))
    for name, parts, col in (("daily", frames, "symbol"), ("paired_etfs", etfs, "ticker")):
        long = pd.concat(parts)
        long.index.name = "date"
        long[col] = long[col].astype("category")
        common.save_clean(long, IDX, name)
    m = pd.DataFrame(meta)
    common.save_clean(m, IDX, "meta")
    m.to_csv(common.dataset_dir(IDX) / "clean" / "meta.csv", index=False)
    yt = pd.concat(years, ignore_index=True)
    common.save_clean(yt, IDX, "ohlc_quality_by_year")
    yt.to_csv(common.dataset_dir(IDX) / "clean" / "ohlc_quality_by_year.csv", index=False)
    print(m[["symbol", "served", "rows", "first", "hl_real_from", "open_real_from"]]
          .to_string(), flush=True)


# ----------------------------------------------------------------------- futures_proxies
FUT = "futures_proxies"
YAHOO_FUTURES = ("ES=F NQ=F YM=F RTY=F CL=F BZ=F NG=F HO=F RB=F GC=F SI=F HG=F PL=F PA=F ZT=F "
                 "ZF=F ZN=F ZB=F ZC=F ZS=F ZW=F ZL=F ZM=F KC=F SB=F CT=F CC=F LE=F HE=F 6E=F "
                 "6J=F 6B=F 6A=F 6C=F 6S=F DX=F")
REPO = "https://api.github.com/repositories/46975254"
RAWREPO = "https://raw.githubusercontent.com/pst-group/pysystemtrade/{}/{}"


def yahoo_futures() -> None:
    yahoo_history(YAHOO_FUTURES.split(), FUT, tz=None, start_label="Yahoo continuous")


def carver_download() -> None:
    """Price files of pysystemtrade (GPL-3.0), pinned to the commit that is current today."""
    head = common.fetch(f"{REPO}/commits/develop", FUT, "carver/commit.json")
    sha = json.loads(head.read_text())["sha"]
    tree = common.fetch(f"{REPO}/git/trees/{sha}?recursive=1", FUT, "carver/tree.json")
    d = json.loads(tree.read_text())
    if d.get("truncated"):
        raise SystemExit("repository tree came back truncated")
    folders = ("data/futures/multiple_prices_csv/", "data/futures/csvconfig/")
    paths = [x["path"] for x in d["tree"] if x["type"] == "blob"
             and (x["path"].startswith(folders) or x["path"] in ("LICENSE", "docs/data.md"))]
    print(f"pysystemtrade {sha[:10]}: {len(paths)} files", flush=True)
    for path in paths:
        name = "carver/" + path.replace("data/futures/", "").replace("docs/", "")
        common.fetch(RAWREPO.format(sha, path), FUT, name, pause=0.7)


def carver_daily(text: str) -> pd.DataFrame:
    """One multiple_prices file reduced to the last sample of each calendar day.

    The three prices are each taken from the last row of the day that has all of PRICE and its
    contract; a FORWARD or CARRY missing on that row is filled from earlier rows of the same day
    only if the contract is unchanged.
    """
    d = pd.read_csv(io.StringIO(text), dtype={"PRICE_CONTRACT": str, "CARRY_CONTRACT": str,
                                              "FORWARD_CONTRACT": str})
    d.columns = [c.lower() for c in d.columns]
    d["datetime"] = pd.to_datetime(d["datetime"], format="ISO8601")
    d = d.sort_values("datetime")
    d["date"] = d["datetime"].dt.normalize()
    for c in ("price_contract", "carry_contract", "forward_contract"):
        d[c] = d[c].str.replace(r"\.0$", "", regex=True)
    d = d.dropna(subset=["price", "price_contract"])
    last = d.groupby("date").tail(1).set_index("date")
    for leg in ("carry", "forward"):
        have = d.dropna(subset=[leg]).groupby(["date", f"{leg}_contract"]).tail(1)
        have = have.set_index(["date", f"{leg}_contract"])[leg]
        key = pd.MultiIndex.from_arrays([last.index, last[f"{leg}_contract"]])
        last[leg] = have.reindex(key).to_numpy()
    cols = ["price", "price_contract", "carry", "carry_contract", "forward", "forward_contract"]
    out = last[cols]
    out.index.name = "date"
    return out


def carver_clean() -> None:
    root = common.dataset_dir(FUT) / "raw" / "carver"
    parts = []
    for p in sorted((root / "multiple_prices_csv").glob("*.csv")):
        d = carver_daily(p.read_text(encoding="utf-8"))
        d = d[d.index <= LAST_SESSION]
        parts.append(d.assign(market=p.stem))
    long = pd.concat(parts)
    common.save_clean(long, FUT, "carver_multiple")
    cfg = pd.read_csv(root / "csvconfig" / "instrumentconfig.csv")
    common.save_clean(cfg.astype(str), FUT, "carver_instruments")
    print(f"carver: {len(parts)} markets, {len(long)} daily rows", flush=True)


# ---------------------------------------------------------------------------------- CFTC
CFTC = "https://www.cftc.gov/files/dea/history/{}.zip"
COT_FILES = {
    "legacy": ["deacot1986_2016"] + [f"deacot{y}" for y in range(2017, 2027)],
    "disaggregated": ["fut_disagg_txt_hist_2006_2016"]
    + [f"fut_disagg_txt_{y}" for y in range(2017, 2027)],
    "financial": ["fin_fut_txt_2006_2016"] + [f"fut_fin_txt_{y}" for y in range(2017, 2027)],
}


def cot_download() -> None:
    for names in COT_FILES.values():
        for n in names:
            common.fetch(CFTC.format(n), FUT, f"cftc/{n}.zip")


def eia_download() -> None:
    for name in ("manifest.txt", "PET.zip", "NG.zip"):
        url = "https://www.eia.gov/opendata/bulk/" + name
        if name == "manifest.txt":
            common.fetch(url, FUT, "eia/manifest.txt")
        else:
            common.fetch(url, FUT, f"eia/{name}", timeout=600)


# Releases that differ from the holiday rule. "notice": date taken from a CFTC announcement or
# schedule (cftc.gov Historical Special Announcements, releases 9147-25, 7864-19, 6745-13).
# "estimate": the notice gives only a pattern or a week, the LATEST consistent date is used.
COT_NOTICE = {
    "2013-10-01": "2013-10-25",
    "2014-12-23": "2014-12-30", "2015-06-30": "2015-07-06", "2020-12-21": "2020-12-28",
    "2021-06-15": "2021-06-21", "2018-12-24": "2019-02-01", "2025-01-07": "2025-01-13",
    "2023-01-31": "2023-02-24", "2023-02-07": "2023-03-03", "2023-02-14": "2023-03-08",
    "2023-02-21": "2023-03-10", "2023-02-28": "2023-03-14", "2023-03-07": "2023-03-16",
    "2023-03-14": "2023-03-21",
    "2025-09-30": "2025-11-19", "2025-10-07": "2025-11-21", "2025-10-14": "2025-11-25",
    "2025-10-21": "2025-12-02", "2025-10-28": "2025-12-05", "2025-11-04": "2025-12-09",
    "2025-11-10": "2025-12-10", "2025-11-18": "2025-12-12", "2025-11-25": "2025-12-15",
    "2025-12-02": "2025-12-17", "2025-12-09": "2025-12-19", "2025-12-16": "2025-12-23",
    "2025-12-23": "2025-12-29",
}
COT_ESTIMATE = {
    "2013-10-08": "2013-11-01", "2013-10-15": "2013-11-01", "2013-10-22": "2013-11-08",
    "2013-10-29": "2013-11-08",
    "2018-12-31": "2019-02-05", "2019-01-08": "2019-02-08", "2019-01-15": "2019-02-12",
    "2019-01-22": "2019-02-15", "2019-01-29": "2019-02-19", "2019-02-05": "2019-02-22",
    "2019-02-12": "2019-02-26", "2019-02-19": "2019-03-01", "2019-02-26": "2019-03-05",
}
SEMIWEEKLY_FROM = pd.Timestamp("2026-12-14")  # CFTC release 9336-26


def cot_available(dates: pd.DatetimeIndex) -> pd.DataFrame:
    """First day (15:30 New York) on which the report for each as-of date was public.

    Columns ``available`` and ``basis`` (notice, estimate, rule). Rule: before 1990 the 12th of
    the month after the as-of month; 1990-1991 plus 6 business days; 1992-1999 plus 3 business
    days (frequencies from the CFTC "About the COT Reports" page); from 2000 the first Friday at
    least three days after the as-of date; from the semiweekly start, as-of plus 2 days. From
    2000 a federal holiday between the two dates moves the release one business day on.
    """
    from pandas.tseries.holiday import USFederalHolidayCalendar
    from pandas.tseries.offsets import CustomBusinessDay

    cal = USFederalHolidayCalendar()
    bday = CustomBusinessDay(calendar=cal)
    holidays = cal.holidays("1980-01-01", "2030-12-31")
    notice = {pd.Timestamp(k): pd.Timestamp(v) for k, v in COT_NOTICE.items()}
    estimate = {pd.Timestamp(k): pd.Timestamp(v) for k, v in COT_ESTIMATE.items()}
    out = []
    for d in dates:
        if d in notice:
            out.append((notice[d], "notice"))
        elif d in estimate:
            out.append((estimate[d], "estimate"))
        elif d.year < 1990:  # month-end data only were published then
            out.append((d + pd.offsets.MonthEnd(0) + pd.Timedelta(days=12) + 0 * bday, "rule"))
        elif d.year < 1992:
            out.append((d + 6 * bday, "rule"))
        elif d.year < 2000:
            out.append((d + 3 * bday, "rule"))
        else:
            if d >= SEMIWEEKLY_FROM:
                due = d + pd.Timedelta(days=2)
            else:  # first Friday at least three days later (Tuesday -> same week)
                due = d + pd.Timedelta(days=3 + (4 - (d.day_of_week + 3)) % 7)
            if ((holidays > d) & (holidays <= due)).any():
                due = due + bday
            out.append((due, "rule"))
    return pd.DataFrame(out, index=dates, columns=["available", "basis"])


COT_COLUMNS = {
    "legacy": {
        "open_interest": "Open Interest (All)",
        "noncomm_long": "Noncommercial Positions-Long (All)",
        "noncomm_short": "Noncommercial Positions-Short (All)",
        "noncomm_spread": "Noncommercial Positions-Spreading (All)",
        "comm_long": "Commercial Positions-Long (All)",
        "comm_short": "Commercial Positions-Short (All)",
        "nonrept_long": "Nonreportable Positions-Long (All)",
        "nonrept_short": "Nonreportable Positions-Short (All)",
    },
    "disaggregated": {
        "open_interest": "Open_Interest_All",
        "producer_long": "Prod_Merc_Positions_Long_All",
        "producer_short": "Prod_Merc_Positions_Short_All",
        "swap_long": "Swap_Positions_Long_All", "swap_short": "Swap__Positions_Short_All",
        "swap_spread": "Swap__Positions_Spread_All",
        "money_long": "M_Money_Positions_Long_All",
        "money_short": "M_Money_Positions_Short_All",
        "money_spread": "M_Money_Positions_Spread_All",
        "other_long": "Other_Rept_Positions_Long_All",
        "other_short": "Other_Rept_Positions_Short_All",
        "nonrept_long": "NonRept_Positions_Long_All",
        "nonrept_short": "NonRept_Positions_Short_All",
    },
    "financial": {
        "open_interest": "Open_Interest_All",
        "dealer_long": "Dealer_Positions_Long_All", "dealer_short": "Dealer_Positions_Short_All",
        "dealer_spread": "Dealer_Positions_Spread_All",
        "asset_mgr_long": "Asset_Mgr_Positions_Long_All",
        "asset_mgr_short": "Asset_Mgr_Positions_Short_All",
        "asset_mgr_spread": "Asset_Mgr_Positions_Spread_All",
        "lev_long": "Lev_Money_Positions_Long_All",
        "lev_short": "Lev_Money_Positions_Short_All",
        "lev_spread": "Lev_Money_Positions_Spread_All",
        "nonrept_long": "NonRept_Positions_Long_All",
        "nonrept_short": "NonRept_Positions_Short_All",
    },
}


def parse_cot(text: str, report: str) -> pd.DataFrame:
    """One CFTC annual or historical text file, indexed by report (as-of) date."""
    d = pd.read_csv(io.StringIO(text), dtype=str, skipinitialspace=True)
    d.columns = [c.strip() for c in d.columns]
    name = d.columns[0]
    day = next(c for c in d.columns if c.replace("_", " ").startswith("As of Date in Form YYMMDD")
               or c == "As_of_Date_In_Form_YYMMDD")
    code = next(c for c in d.columns
                if c.replace("_", " ") == "CFTC Contract Market Code")
    out = pd.DataFrame({"market": d[name].str.strip(), "market_code": d[code].str.strip()})
    for new, old in COT_COLUMNS[report].items():
        out[new] = pd.to_numeric(d[old].str.strip().replace(".", np.nan), errors="coerce")
    out.index = pd.DatetimeIndex(pd.to_datetime(d[day].str.strip().str.zfill(6),
                                                format="%y%m%d"), name="report_date")
    return out


def cot_clean() -> None:
    import zipfile

    root = common.dataset_dir(FUT) / "raw" / "cftc"
    for report, names in COT_FILES.items():
        parts = []
        for n in names:
            with zipfile.ZipFile(root / f"{n}.zip") as z:
                parts.append(parse_cot(z.read(z.namelist()[0]).decode("latin-1"), report))
        d = pd.concat(parts).sort_index(kind="stable")
        dup = d.reset_index().duplicated(["report_date", "market_code"], keep="last")
        print(f"COT {report}: {len(d)} rows, {int(dup.sum())} duplicate (date, code) dropped",
              flush=True)
        d = d[~dup.to_numpy()]
        d = d[d.index <= LAST_SESSION]
        av = cot_available(pd.DatetimeIndex(d.index.unique()))
        d = d.join(av, how="left")
        common.save_clean(d, FUT, f"cot_{report}")


# ----------------------------------------------------------------------------------- EIA
EIA_SERIES = {
    "PET.zip": ["PET.RCLC1.D", "PET.RCLC2.D", "PET.RCLC3.D", "PET.RCLC4.D", "PET.RWTC.D",
                "PET.EER_EPMRR_PE1_Y35NY_DPG.D", "PET.EER_EPMRR_PE2_Y35NY_DPG.D",
                "PET.EER_EPD2F_PE1_Y35NY_DPG.D", "PET.EER_EPD2F_PE2_Y35NY_DPG.D",
                "PET.EER_EPD2F_PE3_Y35NY_DPG.D", "PET.EER_EPD2F_PE4_Y35NY_DPG.D",
                "PET.EER_EPMRR_PE3_Y35NY_DPG.D", "PET.EER_EPMRR_PE4_Y35NY_DPG.D"],
    "NG.zip": ["NG.RNGC1.D", "NG.RNGC2.D", "NG.RNGC3.D", "NG.RNGC4.D", "NG.RNGWHHD.D"],
}


def parse_eia_bulk(lines, wanted: list[str]) -> pd.DataFrame:
    """EIA bulk file (one JSON series per line) -> long frame date, series, value."""
    parts, keys = [], set(wanted)
    for line in lines:
        head = line[:120].decode() if isinstance(line, bytes) else line[:120]
        if not any(f'"{k}"' in head for k in keys):
            continue
        rec = json.loads(line)
        idx = pd.DatetimeIndex(pd.to_datetime([r[0] for r in rec["data"]], format="%Y%m%d"),
                               name="date")
        val = pd.to_numeric(pd.Series([r[1] for r in rec["data"]]), errors="coerce").to_numpy()
        parts.append(pd.DataFrame({"series": rec["series_id"], "value": val}, index=idx))
    if not parts:
        return pd.DataFrame(columns=["series", "value"], index=pd.DatetimeIndex([], name="date"))
    return pd.concat(parts).dropna().sort_index(kind="stable")


def eia_clean() -> None:
    import zipfile

    root = common.dataset_dir(FUT) / "raw" / "eia"
    parts = []
    for name, wanted in EIA_SERIES.items():
        with zipfile.ZipFile(root / name) as z, z.open(z.namelist()[0]) as fh:
            d = parse_eia_bulk(fh, wanted)
        missing = sorted(set(wanted) - set(d["series"]))
        print(f"EIA {name}: {d['series'].nunique()} series, not in file: {missing}", flush=True)
        parts.append(d)
    out = pd.concat(parts)
    common.save_clean(out, FUT, "eia_futures")
    print(out.groupby("series").apply(lambda x: (x.index.min().date(), x.index.max().date(),
                                                  len(x)), include_groups=False).to_string())


# -------------------------------------------------------------------------------- checks
def reconcile(d: pd.DataFrame, tol: float = 0.001) -> pd.DataFrame:
    """Days on which close, dividends and adjusted close do not fit together.

    Yahoo's rule on an ex-date: ``adj[t]/adj[t-1] = close[t] / (close[t-1] - D[t])`` with
    split-adjusted close and dividend; on other days D = 0. The gap is the log difference; the
    capital gains column is tried too and the smaller gap counts. Returns the rows above ``tol``.
    """
    prev = d["close"].shift(1)
    got = np.log(d["adj_close"] / d["adj_close"].shift(1))
    gaps = []
    for pay in (d["dividend"], d["dividend"] + d["capital_gain"]):
        base = prev - pay
        gaps.append(got - np.log(d["close"] / base.where(base > 0)))
    a, b = gaps
    gap = a.where(a.abs() <= b.abs(), b)
    bad = gap.abs() > tol
    return pd.DataFrame({"gap": gap[bad], "dividend": d["dividend"][bad],
                         "capital_gain": d["capital_gain"][bad], "close": d["close"][bad]})


def bar_defects(d: pd.DataFrame) -> dict:
    """Counts of impossible or suspicious bars in one ETF history."""
    o, h, low, c = (d[k] for k in ("open", "high", "low", "close"))
    top, bot = np.maximum(o.where(o > 0), c), np.minimum(o.where(o > 0), c)
    return {"high_below_low": int((h < low * (1 - 1e-6)).sum()),
            "open_close_outside_range": int(((h < top * (1 - 1e-3))
                                             | (low > bot * (1 + 1e-3))).sum()),
            "nonpositive_ohl": int(((o <= 0) | (h <= 0) | (low <= 0)).sum()),
            "zero_volume_days": int((d["volume"] == 0).sum()),
            "flat_bar_days": int((h == low).sum())}


def etf_check() -> None:
    long = common.read_clean(ETF, "daily")
    meta = common.read_clean(ETF, "meta").set_index("ticker")
    frames = {t: x.drop(columns="ticker") for t, x in long.groupby("ticker", observed=True)}
    calendar = frames["SPY"].index
    rows, gap_rows = [], []
    for t, d in frames.items():
        lev = abs(meta.loc[t, "leverage"])
        base = common.check_series(d["adj_close"], kind="price", calendar=calendar,
                                   jump=0.25 * max(1.0, lev), stale=5)
        bad = reconcile(d)
        ret = d["adj_close"].pct_change(fill_method=None)
        # a split day whose price move is more than half the split ratio: adjustment failed
        sp = d["split"].where(d["split"] > 0)
        split_fail = int((np.log1p(ret).abs() > np.log(sp).abs() / 2).sum())
        prev = d["close"].shift(1)
        rows.append({"ticker": t, **base, **bar_defects(d),
                     "recon_bad_days": len(bad),
                     "recon_log_gap_sum": float(bad["gap"].sum()),
                     "recon_abs_gap_max": float(bad["gap"].abs().max()) if len(bad) else 0.0,
                     "split_days": int(sp.notna().sum()), "split_fail": split_fail,
                     "payout_over_15pct": int((d["dividend"] > 0.15 * prev).sum())})
        gap_rows.append(bad.assign(ticker=t))
    res = pd.DataFrame(rows)
    res.to_csv(common.dataset_dir(ETF) / "clean" / "checks.csv", index=False)
    gaps = pd.concat(gap_rows)
    gaps.index.name = "date"
    common.save_clean(gaps, ETF, "reconcile_gaps")
    jumps = []
    for t, d in frames.items():
        ret = d["adj_close"].pct_change(fill_method=None)
        big = ret[ret.abs() > 0.25 * max(1.0, abs(meta.loc[t, "leverage"]))]
        jumps += [(t, i, float(v)) for i, v in big.items()]
    pd.DataFrame(jumps, columns=["ticker", "date", "return"]).to_csv(
        common.dataset_dir(ETF) / "clean" / "jumps.csv", index=False)
    summary = {
        "tickers": len(res), "rows": int(res["rows"].sum()),
        "duplicates": int(res["duplicates"].sum()), "nonpositive": int(res["nonpositive"].sum()),
        "jump_days": int(res["jumps"].sum()), "tickers_with_jumps": int((res["jumps"] > 0).sum()),
        "missing_days_vs_spy": int(res["missing_vs_calendar"].sum()),
        "tickers_missing_over_1pct": int((res["missing_vs_calendar"] > 0.01 * res["rows"]).sum()),
        "days_not_in_spy_calendar": int(res["not_in_calendar"].sum()),
        "tickers_stale_5": int(res["stale"].sum()),
        "zero_volume_days": int(res["zero_volume_days"].sum()),
        "high_below_low": int(res["high_below_low"].sum()),
        "open_close_outside_range": int(res["open_close_outside_range"].sum()),
        "recon_bad_days": int(res["recon_bad_days"].sum()),
        "recon_tickers": int((res["recon_bad_days"] > 0).sum()),
        "recon_tickers_gap_over_1pct": int((res["recon_abs_gap_max"] > 0.01).sum()),
        "tracking": tracking_check(frames),
        "split_days": int(res["split_days"].sum()), "split_fail": int(res["split_fail"].sum()),
        "payout_over_15pct": int(res["payout_over_15pct"].sum()),
    }
    (common.dataset_dir(ETF) / "clean" / "checks_summary.json").write_text(
        json.dumps(summary, indent=1))
    print(json.dumps(summary, indent=1))


def tracking_check(frames: dict[str, pd.DataFrame]) -> dict:
    """Calendar-year total return of an ETF minus its index (FRED-free, both Yahoo), in bp.

    Only the DIFFERENCE is kept: a data check on dividends, not a performance figure.
    """
    out = {}
    try:
        idx = common.read_clean("index_daily", "daily")
    except FileNotFoundError:
        return out
    for etf, index in (("SPY", "^SP500TR"), ("IWM", "^RUTTR")):
        a = frames[etf]["adj_close"]
        b = idx[idx["symbol"] == index]["close"]
        x = pd.concat({"a": a, "b": b}, axis=1, join="inner").dropna()
        y = x.groupby(x.index.year).last()
        r = y / y.shift(1) - 1
        diff = ((r["a"] - r["b"]) * 1e4).dropna().loc[: LAST_SESSION.year - 1]
        out[f"{etf} minus {index}"] = {
            "years": len(diff), "median_abs_bp": float(diff.abs().median()),
            "max_abs_bp": float(diff.abs().max()), "worst_year": int(diff.abs().idxmax())}
    return out


# issuer NAV history (State Street), a source that is not Yahoo
NAV_URL = ("https://www.ssga.com/library-content/products/fund-data/etfs/us/"
           "navhist-us-en-{}.xlsx")
NAV_FUNDS = "spy mdy dia xlk xle xlf xlu xlv xlp xli bil jnk"


def parse_nav(path: Path) -> pd.Series:
    """State Street navhist spreadsheet -> NAV per share by date (not split adjusted)."""
    import openpyxl

    ws = openpyxl.load_workbook(path, read_only=True, data_only=True).worksheets[0]
    out = {}
    for row in ws.iter_rows(values_only=True):
        if row and isinstance(row[0], str) and len(row[0]) == 11 and row[0][2] == "-":
            out[pd.Timestamp(row[0])] = float(row[1])
    return pd.Series(out, name="nav").sort_index()


def nav_compare(d: pd.DataFrame, nav: pd.Series) -> dict:
    """Market close (Yahoo) against issuer NAV: price level and daily total return."""
    nav = nav[nav > 0]
    splits = d["split"].where(d["split"] > 0, 1.0)
    # factor that puts raw NAV on today's share basis: product of all later splits
    later = (splits[::-1].cumprod()[::-1] / splits)
    x = pd.concat({"close": d["close"], "div": d["dividend"] + d["capital_gain"],
                   "later": later, "nav": nav}, axis=1, join="inner").dropna()
    n = x["nav"] / x["later"]
    prem = x["close"] / n - 1
    r_m = (x["close"] + x["div"]) / x["close"].shift(1) - 1
    r_n = (n + x["div"]) / n.shift(1) - 1
    diff = (r_m - r_n).abs().dropna()
    return {"days": len(x), "first": str(x.index[0].date()), "last": str(x.index[-1].date()),
            "median_abs_premium_bp": float(prem.abs().median() * 1e4),
            "days_premium_over_1pct": int((prem.abs() > 0.01).sum()),
            "median_abs_return_diff_bp": float(diff.median() * 1e4),
            "p99_abs_return_diff_bp": float(diff.quantile(0.99) * 1e4),
            "days_return_diff_over_1pct": int((diff > 0.01).sum())}


def etf_second() -> None:
    long = common.read_clean(ETF, "daily")
    out = []
    for f in NAV_FUNDS.split():
        t = f.upper()
        p = common.fetch(NAV_URL.format(f), ETF, f"second_source/navhist-us-en-{f}.xlsx")
        d = long[long["ticker"] == t].drop(columns="ticker")
        out.append({"ticker": t, **nav_compare(d, parse_nav(p))})
    res = pd.DataFrame(out)
    res.to_csv(common.dataset_dir(ETF) / "clean" / "second_source_nav.csv", index=False)
    print(res.to_string(index=False))


# Yahoo continuous symbol -> pysystemtrade market
PAIRS = {"ES=F": "SP500", "NQ=F": "NASDAQ", "CL=F": "CRUDE_W", "NG=F": "GAS_US",
         "GC=F": "GOLD", "SI=F": "SILVER", "HG=F": "COPPER", "ZN=F": "US10", "ZB=F": "US20",
         "ZC=F": "CORN", "ZS=F": "SOYBEAN", "ZW=F": "WHEAT", "6E=F": "EUR", "6J=F": "JPY"}


def gap_measure(yahoo_close: pd.Series, same_contract: pd.Series) -> dict:
    """How far a continuous series' price change is from the same-contract return.

    ``yahoo_close`` is a price series, ``same_contract`` daily decimal returns with NaN where
    unknown. Both are compared over the steps between common dates. ``cum_log_gap`` is the sum
    of log differences: the price move of the continuous series that no held contract earned.
    """
    y = yahoo_close[yahoo_close > 0]
    level = (1.0 + same_contract.fillna(0.0)).cumprod()
    holes = same_contract.isna().astype(float).cumsum()
    x = pd.concat({"y": y, "c": level, "holes": holes}, axis=1, join="inner").dropna()
    d = np.log(x["y"] / x["y"].shift(1)) - np.log(x["c"] / x["c"].shift(1))
    d = d[(x["holes"].diff() == 0)].dropna()
    big = d[d.abs() > max(0.01, 4 * d.abs().median())]
    years = (d.index[-1] - d.index[0]).days / 365.25
    return {"first": str(x.index[0].date()), "last": str(x.index[-1].date()), "days": len(d),
            "median_abs_daily_gap_bp": float(d.abs().median() * 1e4),
            "days_gap_over_threshold": len(big),
            "median_abs_big_gap_pct": float(big.abs().median() * 100) if len(big) else 0.0,
            "max_abs_gap_pct": float(d.abs().max() * 100),
            "cum_log_gap_pct": float(d.sum() * 100),
            "cum_log_gap_pct_per_year": float(d.sum() * 100 / years)}


def expiry_days(calendar: pd.DatetimeIndex, product: str) -> pd.DatetimeIndex:
    """Last trading days of the front contract on ``calendar`` (NYMEX rules).

    CL: 3 business days before the last business day on or before the 25th of the month.
    NG: 3 business days before the first business day of the next month.
    """
    out = []
    for per in calendar.to_period("M").unique():
        anchor = per.start_time + pd.Timedelta(days=24) if product == "CL" else (per + 1).start_time
        if anchor > calendar[-1]:
            continue
        side = "right" if product == "CL" else "left"
        pos = calendar.searchsorted(anchor, side=side)
        pos = pos - 1 if product == "CL" else pos
        if pos - 3 >= 0:
            out.append(calendar[pos - 3])
    return pd.DatetimeIndex(out)


def eia_roll_gaps(c1: pd.Series, c2: pd.Series, yahoo: pd.Series, product: str) -> dict:
    """Jump of a front-month series at each expiry, from EIA contract 1 and contract 2."""
    both = pd.concat({"c1": c1, "c2": c2}, axis=1, join="inner").dropna()
    ltd = expiry_days(both.index, product)
    pos = both.index.get_indexer(ltd)
    pos = pos[(pos >= 0) & (pos + 1 < len(both))]
    at, nxt = both.iloc[pos], both.iloc[pos + 1]
    ok = (at["c1"].to_numpy() > 0) & (at["c2"].to_numpy() > 0) & (nxt["c1"].to_numpy() > 0)
    at, nxt = at[ok], nxt[ok]
    naive = nxt["c1"].to_numpy() / at["c1"].to_numpy() - 1
    same = nxt["c1"].to_numpy() / at["c2"].to_numpy() - 1
    gap = pd.Series(naive - same, index=nxt.index)
    y = yahoo.reindex(both.index)
    rel = (y / both["c1"] - 1).abs().dropna()
    ynext = y.reindex(nxt.index)
    yat = y.reindex(at.index)
    y_ret = pd.Series(ynext.to_numpy() / yat.to_numpy() - 1, index=nxt.index)
    seen = y_ret.notna()
    closer_naive = ((y_ret - naive).abs() < (y_ret - same).abs())[seen]
    year = gap.groupby(gap.index.year).sum()
    return {"rolls": len(gap), "first": str(gap.index[0].date()), "last": str(gap.index[-1].date()),
            "median_abs_gap_pct": float(gap.abs().median() * 100),
            "p90_abs_gap_pct": float(gap.abs().quantile(0.9) * 100),
            "max_abs_gap_pct": float(gap.abs().max() * 100),
            "sum_of_gaps_pct": float(gap.sum() * 100),
            "median_yearly_sum_of_gaps_pct": float(year.median() * 100),
            "yahoo_vs_contract1_median_abs_pct": float(rel.median() * 100),
            "yahoo_vs_contract1_share_within_05pct": float((rel < 0.005).mean()),
            "share_of_rolls_where_yahoo_return_contains_the_gap": float(closer_naive.mean())}


def carver_vs_eia(carver: pd.DataFrame, eia: pd.DataFrame, product: str) -> dict:
    """Contract-level second source: match each pysystemtrade price to the EIA position 1-4."""
    root = "PET.RCLC" if product == "CL" else "NG.RNGC"
    wide = eia[eia["series"].str.startswith(root)].pivot(columns="series", values="value")
    wide.columns = [int(c[len(root)]) for c in wide.columns]
    cal = wide[1].dropna().index
    ltd = expiry_days(cal, product)
    x = carver[["price", "price_contract"]].join(wide, how="inner").dropna(subset=["price"])
    # delivery month of contract 1: month after the next last trading day
    nxt = pd.Series(ltd, index=ltd).reindex(cal, method="bfill").reindex(x.index)
    front = nxt.dt.to_period("M") + 1
    con = pd.PeriodIndex(pd.to_datetime(x["price_contract"].str[:6], format="%Y%m"), freq="M")
    valid = front.notna().to_numpy()
    k = np.full(len(x), -1)
    k[valid] = [(c - f).n + 1 for c, f in zip(con[valid], front[valid], strict=True)]
    ref = np.full(len(x), np.nan)
    for j in (1, 2, 3, 4):
        ref[k == j] = x[j].to_numpy()[k == j]
    rel = np.abs(x["price"].to_numpy() / ref - 1)
    rel = rel[np.isfinite(rel)]
    return {"instrument_days": len(rel), "median_abs_pct": float(np.median(rel) * 100),
            "share_within_05pct": float((rel < 0.005).mean()),
            "share_over_3pct": float((rel > 0.03).mean())}


def futures_check() -> None:
    from loaders_xasset import load_eia_futures, load_futures_contracts, roll_safe_returns

    yahoo = {}
    for s in YAHOO_FUTURES.split():
        r = raw_frame(s, FUT)
        if r is not None and len(r) > 100:  # raw closes: a futures price may be negative
            yahoo[s] = drop_known(s, r.loc[r.index <= LAST_SESSION, "Close"].dropna()
                                  .astype(float))
    long = pd.concat({s: v for s, v in yahoo.items()}, axis=1)
    long.index.name = "date"
    common.save_clean(long, FUT, "yahoo_continuous_close")
    out = {"yahoo_vs_same_contract": {}, "eia_roll_gaps": {}, "carver_vs_eia": {},
           "roll_return_holes": {}}
    for s, market in PAIRS.items():
        d = load_futures_contracts(market)
        r = roll_safe_returns(d)
        changes = d["price_contract"] != d["price_contract"].shift(1)
        out["roll_return_holes"][market] = {
            "rolls": int(changes.sum() - 1), "nan_returns": int(r.isna().sum() - 1)}
        if s in yahoo:
            out["yahoo_vs_same_contract"][f"{s} vs {market}"] = gap_measure(yahoo[s], r)
    eia = load_eia_futures()
    piv = eia.pivot(columns="series", values="value")
    for s, product, root, market in (("CL=F", "CL", "PET.RCLC", "CRUDE_W"),
                                     ("NG=F", "NG", "NG.RNGC", "GAS_US")):
        out["eia_roll_gaps"][s] = eia_roll_gaps(piv[root + "1.D"],
                                                piv[root + "2.D"], yahoo[s], product)
        out["carver_vs_eia"][market] = carver_vs_eia(load_futures_contracts(market), eia, product)
    path = common.dataset_dir(FUT) / "clean" / "checks.json"
    path.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


INDEX_FRED = {"^GSPC": "SP500", "^NDX": "NASDAQ100", "^IXIC": "NASDAQCOM", "^DJI": "DJIA",
              "^N225": "NIKKEI225"}


def compare_levels(a: pd.Series, b: pd.Series) -> dict:
    """Relative difference of two level series on their common dates, and missing days."""
    x = pd.concat({"a": a, "b": b}, axis=1, join="inner").dropna()
    rel = (x["a"] / x["b"] - 1).abs()
    lo, hi = x.index[0], x.index[-1]
    ai, bi = a.dropna().loc[lo:hi].index, b.dropna().loc[lo:hi].index
    return {"common_days": len(x), "first": str(lo.date()), "last": str(hi.date()),
            "median_bp": float(rel.median() * 1e4), "days_over_1bp": int((rel > 1e-4).sum()),
            "days_over_10bp": int((rel > 1e-3).sum()), "max_pct": float(rel.max() * 100),
            "only_in_first": len(ai.difference(bi)), "only_in_second": len(bi.difference(ai))}


def index_check() -> None:
    idx = common.read_clean(IDX, "daily")
    fred = common.read_clean("fx_rates", "fred")
    out = {"vs_fred": {}, "series": {}}
    for sym, sid in INDEX_FRED.items():
        a = idx[idx["symbol"] == sym]["close"]
        b = fred[fred["series"] == sid]["value"]
        out["vs_fred"][f"{sym} vs {sid}"] = compare_levels(a, b)
    for sym, d in idx.groupby("symbol", observed=True):
        out["series"][sym] = common.check_series(d["close"], kind="price", jump=0.15)
        out["series"][sym]["gaps_over_7_days"] = int(
            (pd.Series(d.index).diff() > pd.Timedelta(days=7)).sum())
    (common.dataset_dir(IDX) / "clean" / "checks.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out["vs_fred"], indent=1))
    bad = {k: (v["jumps"], v["gaps_over_7_days"], v["duplicates"], v["nonpositive"])
           for k, v in out["series"].items()}
    print("symbol: (jumps>15%, gaps>7d, duplicates, nonpositive)", bad)


def fx_check() -> None:
    ecb = common.read_clean(FX, "ecb_eur")
    fred = common.read_clean(FX, "fred")
    pairs = {"DEXUSEU": ecb["USD"], "DEXJPUS": ecb["JPY"] / ecb["USD"],
             "DEXUSUK": ecb["USD"] / ecb["GBP"], "DEXSZUS": ecb["CHF"] / ecb["USD"],
             "DEXUSAL": ecb["USD"] / ecb["AUD"], "DEXCAUS": ecb["CAD"] / ecb["USD"]}
    out = {}
    for sid, cross in pairs.items():
        b = fred[fred["series"] == sid]["value"]
        x = pd.concat({"a": cross, "b": b}, axis=1, join="inner").dropna()
        rel = (x["a"] / x["b"] - 1).abs()
        out[sid] = {"common_days": len(x), "median_pct": float(rel.median() * 100),
                    "p99_pct": float(rel.quantile(0.99) * 100),
                    "max_pct": float(rel.max() * 100), "days_over_2pct": int((rel > 0.02).sum())}
    checks = {}
    for sid, d in fred.groupby("series"):
        s = d["value"]
        checks[sid] = {"duplicates": int(s.index.duplicated().sum()),
                       "longest_gap_days": int(pd.Series(s.index).diff().dt.days.max() or 0)}
    (common.dataset_dir(FX) / "clean" / "checks.json").write_text(
        json.dumps({"ecb_vs_h10": out, "series": checks}, indent=1))
    print(json.dumps(out, indent=1))
    print("ECB duplicates", int(ecb.index.duplicated().sum()),
          "nonpositive", int((ecb <= 0).sum().sum()))


def main(argv: list[str]) -> None:
    steps = {"etf-symbols": etf_symbols, "etf-download": etf_download, "etf-screen": etf_screen,
             "etf-closed": etf_closed, "etf-clean": etf_clean,
             "fx-download": fx_download, "fx-clean": fx_clean,
             "index-download": index_download, "index-clean": index_clean,
             "yahoo-futures": yahoo_futures, "carver-download": carver_download,
             "carver-clean": carver_clean, "cot-download": cot_download,
             "eia-download": eia_download, "cot-clean": cot_clean,
             "eia-clean": eia_clean, "etf-check": etf_check, "etf-second": etf_second,
             "futures-check": futures_check, "index-check": index_check, "fx-check": fx_check}
    for a in argv:
        steps[a]()


if __name__ == "__main__":
    main(sys.argv[1:])
