# ruff: noqa: E501
"""Round crypto-r04, question 2: does market value over price step when tokens are released? Supply only, no return; days to 31 December 2024."""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
D = Path(os.environ["QUANTDESK_STORE"]) / "ext/cr_coinmetrics"
PRIVATE = D / "notes"  # steps of single coins: kept in the store, not in the public repository
N = ROOT / "docs/research/center/departments/crypto/notes"


def supply() -> tuple[pd.DataFrame, pd.DataFrame]:
    d = pd.read_parquet(D / "daily.parquet", columns=["asset", "day", "CapMrktEstUSD", "PriceUSD", "SplyCur"])
    d = d[d.day <= "2024-12-31"]
    d["S"] = (d.CapMrktEstUSD.where(d.CapMrktEstUSD > 0) / d.PriceUSD)
    return d.pivot(index="day", columns="asset", values="S"), d.pivot(index="day", columns="asset", values="SplyCur")


def main() -> None:
    S, C = supply()
    m = pd.read_csv(D / "ticker_map.csv")
    of = {s.removesuffix("USDT").lstrip("0123456789"): a for s, a in zip(m.symbol, m.asset, strict=True) if isinstance(a, str)}
    of |= {"1INCH": "1inch"}
    r = pd.read_csv(N / "crypto-r04_releases.csv")
    r = r[r.kind.isin(["release", "postponed", "burn", "mint"]) & (r.date < "2025")]
    print("largest one-day step of S from 10 days before to 60 after; change over windows as a share of the released count (rel) and of S before")
    for _, e in r.iterrows():
        a = of.get(e.ticker, str(e.ticker).lower())
        day = pd.Timestamp(e.date)
        if a not in S or S[a].loc[day - pd.Timedelta(days=11):day + pd.Timedelta(days=61)].notna().sum() < 30:
            print(f"{e.kind:9s} {e.ticker:5s} {e.date}  no supply figure ({a})")
            continue
        s = S[a].ffill(limit=5)
        b = s.asof(day - pd.Timedelta(days=11))
        w = s.loc[day - pd.Timedelta(days=11):day + pd.Timedelta(days=61)]
        j = w.diff()
        steps = j[(j.abs() / w.shift()) > .02]
        n = pd.to_numeric(e.tokens, errors="coerce")
        rb = pd.to_numeric(e.circulating_before, errors="coerce")
        f = [(s.asof(day + pd.Timedelta(days=k)) - b) for k in (1, 7, 30, 60)]
        print(f"{e.kind:9s} {e.ticker:5s} {e.date} {e.confidence:8s} S/public before {b / rb:5.2f} | change of S by day 1, 7, 30, 60 in % of S " + " ".join(f"{100 * x / b:7.1f}" for x in f)
              + (" | in % of tokens released " + " ".join(f"{100 * x / n:6.0f}" for x in f) if n > 0 else " |")
              + " | steps >2% on day " + ", ".join(f"{(t - day).days:+d}: {100 * v / w.shift()[t]:+.0f}%" for t, v in steps.items()))


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
