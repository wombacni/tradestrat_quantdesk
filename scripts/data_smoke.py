"""WP0 smoke test: call every source once for a handful of symbols and record what the plan serves.

Manual (workflow_dispatch of data-smoke.yml) with the secrets in the environment. Prints a table
``source, symbol, status, latency, as-of, price`` (never the key) and writes
``history/data_quality/smoke-<date>.json``. Costs at most 24 Twelve Data credits, paced 6 a minute.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

from quantdesk.feeds import http
from quantdesk.feeds.adapters.finnhub import Finnhub
from quantdesk.feeds.adapters.official import Official
from quantdesk.feeds.adapters.twelvedata import TwelveData
from quantdesk.feeds.adapters.yahoo import Yahoo
from quantdesk.feeds.budget import TokenBucket
from quantdesk.feeds.schema import Spec

TD_SPECS = [Spec("SPY", "SPY", "ARCX"), Spec("QQQ", "QQQ", "XNMS"), Spec("UUP", "UUP", "ARCX"),
            Spec("EURUSD", "EUR/USD", "", "fx"), Spec("XAUUSD", "XAU/USD", "", "fx"),
            Spec("XAGUSD", "XAG/USD", "", "fx"), Spec("GDAXI", "GDAXI", "", "index"),
            Spec("FTSE", "FTSE", "", "index"), Spec("STOXX50E", "STOXX50E", "", "index"),
            Spec("N225", "N225", "", "index")]
YAHOO_SPECS = [Spec(s, s, "", "index") for s in ("^GSPC", "^VIX", "GC=F", "DX-Y.NYB", "^TNX")]


def _row(source: str, symbol: str, status: str, t0: float, asof: str = "", price=None,
         note: str = "") -> dict:
    return {"source": source, "symbol": symbol, "status": status,
            "latency_s": round(time.perf_counter() - t0, 2), "asof": asof, "price": price,
            "note": http.redact(note)}


def _quote_rows(source: str, adapter, specs: list[Spec], plan_set: set | None = None) -> list[dict]:
    rows = []
    for s in specs:
        t0 = time.perf_counter()
        try:
            got = adapter.quotes([s])
        except http.HttpError as e:
            status = "not_on_plan" if e.status == 403 else "error"
            rows.append(_row(source, s.symbol, status, t0, note=str(e)))
            continue
        except Exception as e:  # noqa: BLE001 - the smoke test reports, it does not stop
            rows.append(_row(source, s.symbol, "error", t0, note=f"{type(e).__name__}: {e}"))
            continue
        q = got.get(s.id)
        if q:
            rows.append(_row(source, s.symbol, "ok", t0, q.ts_utc, q.price,
                             f"volume_scope={q.volume_scope}"))
        elif plan_set is not None and s.symbol in plan_set:
            rows.append(_row(source, s.symbol, "not_on_plan", t0))
        else:
            rows.append(_row(source, s.symbol, "no_data", t0))
    return rows


def run(env, td=None, yahoo=None, finnhub=None, official=None, now=None) -> dict:
    now = now or datetime.now(UTC)
    td = td or TwelveData(env, bucket=TokenBucket(6))
    yahoo, finnhub = yahoo or Yahoo(env), finnhub or Finnhub(env, bucket=TokenBucket(30))
    official = official or Official(env)
    rows: list[dict] = []
    extra: dict = {}

    if td.available:
        rows += _quote_rows("twelvedata", td, TD_SPECS, td.not_on_plan)
        t0 = time.perf_counter()
        try:                                    # one /batch-like multi-symbol call of 2
            got = td.quotes([TD_SPECS[0], TD_SPECS[2]])
            status = "ok" if len(got) == 2 else "no_data"
            rows.append(_row("twelvedata", "multi:SPY,UUP", status, t0))
        except Exception as e:  # noqa: BLE001
            rows.append(_row("twelvedata", "multi:SPY,UUP", "error", t0, note=str(e)))
        try:
            usage = td._call("/api_usage", {}, 0)
            extra["twelvedata_api_usage"] = {k: v for k, v in usage.items()
                                             if k in ("timestamp", "current_usage", "plan_limit",
                                                      "plan_category", "daily_usage", "plan")}
            extra["twelvedata_credit_headers"] = {k: v for k, v in td.last_headers.items()
                                                  if "credit" in k.lower() or "limit" in k.lower()}
        except Exception as e:  # noqa: BLE001
            extra["twelvedata_api_usage"] = {"error": http.redact(e)}
    else:
        rows.append(_row("twelvedata", "*", "no_data", time.perf_counter(), note="no key"))

    try:
        rows += _quote_rows("yahoo", yahoo, YAHOO_SPECS)
    except Exception as e:  # noqa: BLE001
        rows.append(_row("yahoo", "*", "error", time.perf_counter(), note=str(e)))
    if finnhub.available:
        rows += _quote_rows("finnhub", finnhub, [Spec("SPY", "SPY", "ARCX")])

    def series_row(source, symbol, fn):
        t0 = time.perf_counter()
        try:
            s = fn()
        except http.HttpError as e:
            rows.append(_row(source, symbol, "not_on_plan" if e.status == 403 else "error", t0,
                             note=str(e)))
            return
        except Exception as e:  # noqa: BLE001
            rows.append(_row(source, symbol, "error", t0, note=f"{type(e).__name__}: {e}"))
            return
        if s is None or len(s) == 0:
            rows.append(_row(source, symbol, "no_data", t0))
        else:
            rows.append(_row(source, symbol, "ok", t0, str(s.index[-1].date()), float(s.iloc[-1])))

    start = (pd.Timestamp(now).tz_localize(None) - pd.Timedelta(days=20)).strftime("%Y-%m-%d")
    if official.env.get("FRED_API_KEY"):
        series_row("fred", "DGS10", lambda: official.fetch_fred("DGS10", start))
    series_row("treasury", "10 Yr", lambda: official.fetch_treasury("10 Yr", start))
    series_row("ecb", "EXR USD", lambda: official.fetch_ecb("EXR", "D.USD.EUR.SP00.A", 5))
    series_row("ecb", "EST", lambda: official.fetch_ecb("EST", "B.EU000A2X2A25.WT", 5))
    series_row("ecb", "DFR", lambda: official.fetch_ecb("FM", "D.U2.EUR.4F.KR.DFR.LEV", 5))
    series_row("bundesbank", "Bund 10Y", lambda: official.fetch_bundesbank(
        "D.I.ZST.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A"))
    series_row("nyfed", "EFFR", lambda: pd.Series(
        [float(d["effr"])], index=pd.to_datetime([d["date"]])) if (d := official.fetch_nyfed())
        .get("effr") else None)
    series_row("cboe", "VIX_History.csv", lambda: _cboe_vix())
    if env.get("STOOQ_API_KEY"):
        rows.append(_row("stooq", "*", "no_data", time.perf_counter(), note="not implemented"))

    return {"generated_utc": pd.Timestamp(now).strftime("%Y-%m-%dT%H:%M:%SZ"), "rows": rows,
            "td_credits_planned": len(TD_SPECS) + 2, **extra}


def _cboe_vix() -> pd.Series:
    import io
    text = http.get("https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
                    source="cboe").text
    df = pd.read_csv(io.StringIO(text))
    return pd.Series(df["CLOSE"].values, index=pd.to_datetime(df["DATE"])).dropna()


def format_table(result: dict) -> str:
    lines = [f"{'source':<11}{'symbol':<18}{'status':<12}{'lat s':>6}  {'as-of':<22}price"]
    for r in result["rows"]:
        lines.append(f"{r['source']:<11}{r['symbol']:<18}{r['status']:<12}{r['latency_s']:>6}  "
                     f"{r['asof'] or '':<22}{'' if r['price'] is None else r['price']}")
    return http.redact("\n".join(lines))


def main(argv=None) -> int:
    import os
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default="history/data_quality")
    args = ap.parse_args(argv)
    http.install_log_redaction()
    res = run(os.environ)
    print(format_table(res))
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / f"smoke-{res['generated_utc'][:10]}.json"
    dest.write_text(http.redact(json.dumps(res, indent=1, default=str)))
    print(f"wrote {dest}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
