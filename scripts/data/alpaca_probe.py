"""Ten-minute test of what Alpaca's free market-data plan serves (findings: docs/DATA.md, section
"Alpaca minute bars (free)").

    python scripts/data/alpaca_probe.py          # needs ALPACA_API_KEY / ALPACA_SECRET_KEY

About 60 requests, market-data host only. Prints statistics, stores no bars.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from quantdesk import minute_store, store  # noqa: E402
from quantdesk.providers.alpaca import AlpacaProvider  # noqa: E402


def regular(df: pd.DataFrame) -> pd.DataFrame:
    t = df["ts"].dt.strftime("%H:%M")
    return df[(t >= "09:30") & (t < "16:00")]


def day(p: AlpacaProvider, sym: str, d: str, asof: str | None = None) -> pd.DataFrame:
    a = pd.Timestamp(d)
    return p.raw_minute_bars(sym, a, a + pd.Timedelta(days=1), asof)


def main() -> None:
    p = AlpacaProvider()
    p.check_ready()

    print("(i) delisted and renamed names: bars that day, by asof")
    for sym, d, asof in [("TWTR", "2022-10-03", "2022-10-03"), ("ATVI", "2023-10-02", "2023-10-02"),
                         ("CELG", "2018-06-01", "2018-06-01"), ("TWX", "2018-06-01", "2018-06-01"),
                         ("SIVB", "2023-03-01", "2023-03-01"), ("FB", "2021-06-01", "2021-06-01"),
                         ("META", "2021-06-01", "2026-12-01"),
                         ("BRK-B", "2021-06-01", "2026-12-01"),
                         ("AXON", "2019-06-03", "2026-12-01"), ("AAXN", "2019-06-03", "2019-06-03"),
                         ("LIN", "2018-06-01", "2026-12-01"), ("SKYD", "2021-06-01", "2026-12-01"),
                         ("CB", "2016-01-05", "2026-12-01"), ("CA", "2018-06-01", "2018-06-01")]:
        n = {}
        for name, a in (("none", None), ("then", asof), ("off", "-")):
            try:
                x = day(p, sym, d, a)
                n[name] = f"{len(x)} bars, last {regular(x)['close'].iloc[-1]}" if len(x) else "0"
            except Exception as exc:
                n[name] = f"{type(exc).__name__} {getattr(exc, 'status_code', '')}"
        print(f"  {sym:6s} {d}  no asof: {n['none']} | asof {asof}: {n['then']} | '-': {n['off']}")

    print("(ii) volume of the day against the daily store and the Databento (Nasdaq) bars")
    for sym, d in [("AAPL", "2016-03-01"), ("AAPL", "2021-06-01"), ("AAPL", "2024-06-03"),
                   ("SPY", "2024-06-03"), ("AAPL", "2026-06-01")]:
        x, dly = day(p, sym, d), store.read_daily_one(sym).loc[pd.Timestamp(d)]
        full = store.read_daily_one(sym)
        ratio = 4.0 if sym == "AAPL" and d < "2020-08-31" else 1.0  # store: today's shares
        v = x["volume"].sum() * ratio
        try:
            b = minute_store.read_bars(sym, d, d, session="all")["volume"].sum() / v
        except (KeyError, FileNotFoundError):
            b = float("nan")
        print(f"  {sym} {d}: {v / full.loc[pd.Timestamp(d), 'volume']:.4f} of the daily volume, "
              f"regular minutes {len(regular(x))}, last regular bar {regular(x)['close'].iloc[-1]} "
              f"vs close_raw {dly['close_raw']:.4f}; Databento/Alpaca volume {b:.3f}")

    print("(iii) raw prices over AAPL's 4-for-1 split")
    d = store.read_daily_one("AAPL")
    for x in ("2020-08-28", "2020-08-31"):
        print(f"  {x}: last regular bar {regular(day(p, 'AAPL', x))['close'].iloc[-1]}, "
              f"close_raw {d.loc[pd.Timestamp(x), 'close_raw']:.4f}")

    print("(iv) page size, rate headers, time per page")
    base = {"timeframe": "1Min", "adjustment": "raw", "feed": "sip", "limit": 10000}
    for syms, a, b in [("AAPL", "2022-01-03", "2022-12-30"), ("XYL", "2022-01-03", "2022-12-30"),
                       ("AAPL,MSFT,XYL,JNJ", "2022-01-03", "2022-01-31")]:
        prm, sizes, secs = {**base, "symbols": syms, "start": a, "end": b}, [], []
        while len(sizes) < 6:
            t0 = time.monotonic()
            o = p.get_page("/stocks/bars", prm)
            secs.append(time.monotonic() - t0)
            sizes.append(sum(len(v) for v in (o.get("bars") or {}).values()))
            if not o.get("next_page_token"):
                break
            prm["page_token"] = o["next_page_token"]
        print(f"  {syms} {a}..{b}: bars per page {sizes}, seconds {[round(x, 2) for x in secs]}")
    print(f"  headers: {p.rate}")

    print("(v) historical quotes, SPY, one minute")
    for y in range(2016, 2027):
        d0 = pd.Timestamp(f"{y}-06-01 14:00", tz="America/New_York")
        while d0.day_of_week > 4:
            d0 += pd.Timedelta(days=1)
        try:
            u = d0.tz_convert("UTC")
            o = p.get_page("/stocks/quotes", {
                "symbols": "SPY", "feed": "sip", "limit": 10,
                "start": u.strftime("%Y-%m-%dT%H:%M:%SZ"),
                "end": (u + pd.Timedelta(minutes=1)).strftime("%Y-%m-%dT%H:%M:%SZ")})
            n = len((o.get("quotes") or {}).get("SPY") or [])
        except Exception as exc:
            print(f"  {d0.date()}: {type(exc).__name__} {getattr(exc, 'status_code', '')}")
            break
        print(f"  {d0.date()}: {n} quotes (limit 10)")
        if n:
            break

    print("(vi) corporate actions since 2016-01-01")
    for syms in (["AAPL"], ["TWTR", "ATVI", "CELG"], ["FB", "META"], ["GE", "HON"]):
        try:
            r = pd.DataFrame(p.corporate_actions(syms, "2016-01-01", "2026-12-23"))
        except Exception as exc:
            print(f"  {syms}: {type(exc).__name__} {getattr(exc, 'status_code', '')}")
            continue
        when = r["ex_date"].fillna(r["process_date"]) if "ex_date" in r else r.get("process_date")
        print(f"  {syms}: {r['type'].value_counts().to_dict() if len(r) else 0}, "
              f"first {when.min() if len(r) else ''}")
        for x in r[r["type"].str.contains("split|spin|name")].to_dict("records") if len(r) else []:
            keep = {k: v for k, v in x.items() if pd.notna(v) and ("symbol" in k or "rate" in k
                                                                  or "date" in k)}
            print("    ", x["type"], keep)
    print(f"requests {p.requests}, answers 429: {p.limited}")


if __name__ == "__main__":
    main()
