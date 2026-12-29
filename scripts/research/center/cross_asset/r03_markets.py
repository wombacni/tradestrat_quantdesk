# ruff: noqa: E501  (long tables of names)
"""cross_asset-r03, step B1: the non-coin perpetuals of Hyperliquid (HIP-3) and Binance, counts and dates only.

Also: first and last day of home bars by ticker (manifest files of ext/alpaca_minutes and alpaca_daily).
Reads: ext/ca_hl_accounts/holdings (columns coin, account, size only), today's market description of
api.hyperliquid.xyz (prices are dropped on reading, only dollars traded and open interest are kept), and the
bucket listings cached by scripts/data/crypto_archive.py (file names and sizes; no request to the archive).
No price, mark, oracle, premium or funding rate is stored, printed or joined; no account number is written.

    python r03_markets.py SCRATCH_DIR OUT.csv      # SCRATCH_DIR keeps hl_api.json, so the pull happens once
"""

import collections
import datetime as dt
import gzip
import hashlib
import json
import os
import sys
import time
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
KEEP_META = ("name", "maxLeverage", "onlyIsolated", "marginMode", "isDelisted", "growthMode")
KEEP_DEX = ("assetToStreamingOiCap", "assetToFundingMultiplier", "assetToFundingInterestRate",
            "assetToFundingClamp", "assetToFundingPremiumFormula", "deployerFeeScale")


def post(body):
    req = urllib.request.Request("https://api.hyperliquid.xyz/info", data=json.dumps(body).encode(),
                                 headers={"User-Agent": "research-script/1.0", "Content-Type": "application/json"})
    out = json.loads(urllib.request.urlopen(req, timeout=60).read())  # a refusal raises and ends the run
    time.sleep(2)
    return out


def pull(path):
    if path.exists():
        return json.loads(path.read_text())
    out = {"pulled": dt.datetime.now(dt.UTC).isoformat(timespec="seconds"), "dex": {}}
    dexs = post({"type": "perpDexs"})
    out["categories"] = dict(post({"type": "perpCategories"}))
    for d in filter(None, dexs):
        meta, ctx = post({"type": "metaAndAssetCtxs", "dex": d["name"]})
        rows = [{**{k: a.get(k) for k in KEEP_META}, "dayNtlVlm": float(c["dayNtlVlm"]),
                 "openInterest": float(c["openInterest"])} for a, c in zip(meta["universe"], ctx, strict=True)]
        del ctx
        out["dex"][d["name"]] = {"full": d.get("fullName"), "params": {k: d.get(k) for k in KEEP_DEX},
                                 "collateralToken": meta.get("collateralToken"), "rows": rows}
    path.write_text(json.dumps(out))
    return out


def holdings():
    """One row a market and midnight: accounts holding, largest account's share of its side."""
    rows, days = [], []
    for f in sorted((STORE / "ext/ca_hl_accounts/holdings").glob("*.parquet")):
        days.append(f.stem)
        t = pq.read_table(f, columns=["coin", "account", "size"]).to_pandas()
        t["coin"] = t["coin"].astype(str)
        t = t[t["coin"].str.contains(":") & (t["size"] != 0)]
        t = t.assign(a=t["size"].abs(), s=np.sign(t["size"]))
        g = t.groupby(["coin", "s"])["a"].agg(["max", "sum"])
        share = (g["max"] / g["sum"]).groupby(level=0).max()
        n = t.groupby("coin")["account"].nunique()
        rows += [(f.stem, c, int(n[c]), float(share[c])) for c in n.index]
    return pd.DataFrame(rows, columns=["day", "coin", "accounts", "top_share"]), days


# ---- kinds: my own judgement from the names; "?" after a kind marks a doubtful one --------------------------
KIND = {
    "index": "SP500 US500 USA500 USA100 USTECH XYZ100 JP225 JPN225 KR200 NIFTY IBOV? VIX SMALL2000 SEMI SEMIS "
             "GLDMINE BIOTECH DEFENSE ENERGY INFOTECH MAG7 NUCLEAR ROBOT USENERGY VOL?",
    "fund": "EWJ EWT EWY EWZ KRE XBI XLE SMH IGV GDX URNM TLT MAGS DRAM? KSTR USBOND? VXX SPY QQQ IWM IVV EWZS "
            "KODEX200 EWJ IBIT ETHA SOXX XBI TBT BITO SMHX CSOPHSI? ARKK? ",
    "leveraged_fund": "KORU SOXL SOXS TQQQ SQQQ MUU? SNXX? NVDL UVXY AMDL INTW? MSTUU? MVLL NVD? SKDD? SKUU? "
                      "SOXS TMF TSLL TZA CSOPSAMSUNG2L CSOPSKHYNIX2L ",
    "metal": "GOLD SILVER PLATINUM PALLADIUM COPPER ALUMINIUM GOLDJM? SILVERJM? XAU XAG XPT XPD",
    "metal_token": "PAXG XAUT",
    "energy": "CL BRENTOIL WTI USOIL OIL NATGAS GAS TTF HO URANIUM? BZ BWET?",
    "agri": "CORN WHEAT SOY",
    "currency": "EUR GBP JPY KRW DXY USDBRL",
    "rate": "10Y 2Y 30Y",
    "preipo": "OPENAI OAI ANTHROPIC ANTH ANDURIL KALSHI KLSH KRAKEN KRAK POLY STRIPE REVOLUT BYTEDANCE DEEPSEEK "
              "MOONSHOT SHEIN YMTC OURA RAMP SPACEX ANT? ANTH? COGNITION CRUSOE",
    "foreign_share": "ADVANTEST AMEC? CAMBRICON CATL CXMT? GIGADEV HYUNDAI IBIDEN INNOLIGHT JIO? KIOXIA RELIANCE "
                     "SKHX SMSN SOFTBANK TENCENT TCNT XIAOMI ZHIPU MINIMAX UNITREE? SAMSUNG SKHYNIX SAMSUNGEM? "
                     "HANMI NAVER LGELECTRONICS HK0625? HK0700 HK0992 HK1810 HK1888 BYD? KUAISHOU MEITUAN POPMART "
                     "FOXCONN MEDIATEK TSMC? ZHONGJI SONY?",
    "coin": "BTC ETH USDE XMR 1000PEPE ADA BASED BCH BNB DOGE ENA FARTCOIN HYPE IP LIGHTER LINK LIT LTC PUMP SOL "
            "SUI XPL XRP ZEC PRL? ANSEM DRV PAPER? TREAD? VAR? ACU? ARTY BILL? CTR? CT? NETX? O? WEN DOS? EIDO? "
            "DATAIP? PENG? STAR? BBX? RAM? ",
    "coin_index": "BTCD TOTAL2 OTHERS HYPE2 BVIV",
    "other": "H100? PERP? SBE? SSI? THINK?",
}
# share names whose kind or identity I could not tell from the name
DOUBT_SHARE = ("SPCX LYTE QNT SKHY SHAZ BOT BIRD NCLD ZCSH FWDI GPRO SECZ VST? CRML ANDD ANUU ASE DAMD AGPU BNC BSP "
               "ETN VSTUSDT").split()
ALIAS = {"SP500": "SP500", "US500": "SP500", "USA500": "SP500", "SPY": "SP500(fund)", "IVV": "SP500(fund)",
         "USA100": "NDX", "USTECH": "NDX", "XYZ100": "NDX", "QQQ": "NDX(fund)", "JPN225": "N225", "JP225": "N225",
         "SEMIS": "SEMI", "XAU": "GOLD", "XAG": "SILVER", "XPT": "PLATINUM", "XPD": "PALLADIUM", "GOLDJM": "GOLD",
         "SILVERJM": "SILVER", "PAXG": "GOLD", "XAUT": "GOLD", "CL": "WTI", "USOIL": "WTI", "OIL": "WTI",
         "BZ": "BRENT", "BRENTOIL": "BRENT", "GAS": "NATGAS", "ANTH": "ANTHROPIC", "OAI": "OPENAI",
         "TCNT": "TENCENT", "HK0700": "TENCENT", "HK1810": "XIAOMI", "SPCX": "SPACEX", "KRAK": "KRAKEN",
         "KLSH": "KALSHI", "SMSN": "SAMSUNG", "SKHX": "SKHYNIX", "ANT": "ANTHROPIC"}
TABLE = {}
for kind, words in KIND.items():
    for w in words.split():
        TABLE[w.rstrip("?")] = (kind, w.endswith("?"))


def kind_of(name):
    if name in TABLE:
        return TABLE[name]
    return "us_share", name in DOUBT_SHARE


def binance():
    """Non-coin USD-margined perpetuals from the cached listings; the 25 older names were never listed."""
    root = STORE / "ext/crypto_archive"
    u = pd.read_csv(root / "plan/universe.csv")
    u = u[(u.market == "um") & u.excluded.isin(["new_perpetual_not_a_known_coin", "not_crypto",
                                                 "wrapped_or_commodity"])]

    def cached(prefix, start=""):
        f = root / "listing" / (hashlib.sha1(f"{prefix}|{start}".encode()).hexdigest() + ".json.gz")
        return json.loads(gzip.decompress(f.read_bytes()))["files"] if f.exists() else None

    def date(key):
        stem = key.rsplit("/", 1)[1][:-4]
        return stem[-10:] if stem[-3] == "-" and stem[-6] == "-" else stem[-7:]

    out = []
    for r in u.itertuples():
        s, base = r.symbol, r.symbol[:-4]
        rec = {"venue": "binance", "market": s, "name": base, "listing_known": False}
        for kind, iv in (("klines", "1d"), ("klines", "1h"), ("klines", "1m"), ("fundingRate", None),
                         ("metrics", None)):
            tail, label = (f"{s}/{iv}/", iv) if iv else (f"{s}/", kind)
            mon = cached(f"data/futures/um/monthly/{kind}/{tail}")
            day_prefix = f"data/futures/um/daily/{kind}/{tail}"
            day = cached(day_prefix, f"{day_prefix}{s}-{iv}-2026-12") if iv else cached(day_prefix)
            if mon is None and day is None:
                continue
            last_month = max((date(k) for k, _ in mon or []), default="")
            files = list(mon or []) + [x for x in day or [] if date(x[0])[:7] > last_month]
            rec[f"files_{label}"], rec[f"mb_{label}"] = len(files), round(sum(z for _, z in files) / 1e6, 4)
            if label == "1d" and files:
                rec["listing_known"] = True
                rec["first_month_bars"] = min(date(k) for k, _ in files)[:7]
                rec["last_file"] = max(date(k) for k, _ in files)
            if label == "metrics" and day:
                ds = sorted(date(k) for k, _ in day)
                rec["first_day_metrics"], rec["last_day_metrics"] = ds[0], ds[-1]
                rec["weekend_days_metrics"] = sum(dt.date.fromisoformat(d).weekday() >= 5 for d in ds)
        out.append(rec)
    return pd.DataFrame(out)


def main():
    scratch, target = Path(sys.argv[1]), Path(sys.argv[2])
    api = pull(scratch / "hl_api.json")
    d, days = holdings()
    d["month"] = d.day.str[:7]
    months = sorted({x[:7] for x in days})
    today = {r["name"]: (dex, r) for dex, v in api["dex"].items() for r in v["rows"]}
    rows = []
    for name in sorted(set(today) | set(d.coin)):
        dex, short = name.split(":")
        h = d[d.coin == name]
        r = today.get(name, (dex, {}))[1]
        rec = {"venue": f"hl:{dex}", "market": name, "name": short,
               "exchange_category": api["categories"].get(name, ""), "delisted_today": r.get("isDelisted") or False,
               "traded_usd_24h_29dec": round(r.get("dayNtlVlm", 0)), "open_interest_units_29dec":
               r.get("openInterest"), "max_leverage": r.get("maxLeverage"),
               "margin_mode": r.get("marginMode") or ("onlyIsolated" if r.get("onlyIsolated") else ""),
               "growth_mode": r.get("growthMode") or "", "days_held": len(h)}
        if len(h):
            rec.update(first_midnight=h.day.min(), last_midnight=h.day.max(),
                       days_missing_between=sum(h.day.min() <= x <= h.day.max() for x in days) - len(h),
                       top_share_median=round(h.top_share.median(), 3))
            for m, v in h.groupby("month").accounts.median().items():
                rec[f"accounts_{m}"] = int(round(v))
        rows.append(rec)
    out = pd.concat([pd.DataFrame(rows), binance()], ignore_index=True)
    kinds = [kind_of(n) for n in out["name"]]
    out["kind"] = [k for k, _ in kinds]
    out["kind_doubtful"] = [q for _, q in kinds]
    out["underlying"] = [ALIAS.get(n, n) for n in out["name"]]
    venues = collections.defaultdict(set)
    for u, v, k in zip(out.underlying, out.venue, out.kind, strict=True):
        if k != "coin":
            venues[u].add(v)
    out["venues_with_underlying"] = [" ".join(sorted(venues.get(u, []))) for u in out.underlying]
    # home prices in the local store, by ticker (US names only; a ticker may have meant another company earlier)
    for label, folder in (("home_minutes", "alpaca_minutes"), ("home_daily", "alpaca_daily")):
        m = pd.read_csv(STORE / f"ext/{folder}/manifest.csv", usecols=["label", "first", "last"], index_col="label")
        us = out.kind.isin(["us_share", "fund", "leveraged_fund"])
        for col in ("first", "last"):
            out[f"{label}_{col}"] = [str(m[col].get(n))[:10] if u and n in m.index else "" for n, u in
                                     zip(out["name"], us, strict=True)]
    first = ["venue", "market", "name", "underlying", "kind", "kind_doubtful", "venues_with_underlying"]
    cols = first + [c for c in out.columns if c not in first and not c.startswith("accounts_")]
    cols += [f"accounts_{m}" for m in months if f"accounts_{m}" in out]
    out = out[cols]
    for c in out.columns:
        if c.startswith(("accounts_", "files_", "days_", "weekend", "max_lev")):
            out[c] = out[c].astype("Int64")
    out.to_csv(target, index=False)
    print(len(out), "markets written; API pulled", api["pulled"], "; midnights", len(days), days[0], days[-1])


if __name__ == "__main__":
    main()
