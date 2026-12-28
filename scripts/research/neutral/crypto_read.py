# ruff: noqa: E501, F403, F405
"""The one read. ``--dev`` runs the same path on development years; without it the read is entered first, then the files are opened."""
import csv
import datetime as dt
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_books import *  # noqa: F403
from crypto_tree import tree_book
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[3]
NL = ROOT / "docs/research/next-level"
DEV = {"neutral": 1.69, "trend": 0.92, "both": 1.70}           # development Sharpe, plan section 4


def main():
    dev = "--dev" in sys.argv
    work = Path(sys.argv[1])
    end, a, e = ("2025-01-01", "2023-01-01", "2024-12-29") if dev else ("2026-12-24", "2025-01-01", "2026-12-21")
    if not dev:
        sys.path.insert(0, str(ROOT / "scripts/nl"))
        from bench import prereg
        pre, row = prereg.require_frozen("coin_neutral")
        path = NL / "locked_reads.csv"
        if any(",coin_neutral,locked," in x for x in path.read_text().splitlines()):
            if "--continue" not in sys.argv:
                raise SystemExit("already read")
        else:
            with path.open("a", newline="") as f:
                csv.writer(f, lineterminator="\n").writerow([
                    dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), "coin_neutral", "locked",
                    "ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, funding, metrics)", "2025-01-01:2026-12-24",
                    row["sha256"], row["commit"], "lead session of 28 Dec 2026, on the owner's standing word", 0])
    panel = work / "panel"
    if not (panel / "h18/ls_top.parquet").exists():
        subprocess.run([sys.executable, "-W", "ignore", str(Path(__file__).with_name("crypto_raw.py")), str(panel), "2020-01-01", end,
                        "0,6,12,18"], check=True)
    B = books([panel / f"h{h:02d}" for h in FI["hours"]], end)
    T = tree_book(load(panel / "h00", end), a[:7], e[:7])
    T.index = T.index.normalize()
    B["trees"] = T
    tab = pd.DataFrame([line(k, B[k], a, e, B["market"]) for k in ("both", "neutral", "trend", "trees")]).T
    print(tab.round(3).to_string())
    p = {k: float(1 - norm.cdf(nwt(B[k].net.loc[a:e]))) for k in ("both", "neutral", "trend")}


    def verdict(k, level):
        s = sr(B[k].net.loc[a:e])
        if s <= 0:
            return "AGAINST"
        return "CONFIRMED" if p[k] <= level and s >= DEV[k] / 2 else "NOT SHOWN"


    v = {"both": verdict("both", .05)}
    lo, hi = sorted(("neutral", "trend"), key=p.get)
    v[lo] = verdict(lo, .025)
    v[hi] = verdict(hi, .05 if v[lo] == "CONFIRMED" else .025)
    print("p", {k: round(x, 4) for k, x in p.items()}, "\nverdicts", v)
    yr = pd.DataFrame({k: B[k].net.loc[a:e].groupby(B[k].loc[a:e].index.year).agg(lambda x: x.sum()) for k in B if k != "market"})
    qt = pd.DataFrame({k: B[k].net.loc[a:e].resample("QE").sum() for k in ("both", "neutral", "trend", "trees")})
    print(yr.round(3), "\n", qt.round(3))
    rng = np.random.default_rng(20261228)
    ci = {}
    for k in ("both", "neutral", "trend", "trees"):
        x = B[k].net.loc[a:e].dropna().to_numpy()
        d = []
        for _ in range(4000):                                     # stationary blocks of 20 days
            st = rng.integers(0, len(x), len(x))
            new = rng.random(len(x)) < 1 / 20
            new[0] = True
            s = np.where(new, np.arange(len(x)), 0)
            s = np.maximum.accumulate(s)
            y = x[(st[s] + np.arange(len(x)) - s) % len(x)]
            d.append(y.mean() / y.std() * 365**.5)
        ci[k] = [round(float(q), 2) for q in np.quantile(d, [.025, .975])]
    print("95% interval of the Sharpe", ci, "\ncorr neutral, trend", round(B["neutral"].net.loc[a:e].corr(B["trend"].net.loc[a:e]), 2))
    shock = pd.DatetimeIndex(["2025-10-09", "2025-10-10", "2025-10-11"])   # decisions whose holding time touches the two days
    print("Sharpe without 10 and 11 Oct 2025", {k: round(sr(B[k].net.loc[a:e].drop(shock, errors="ignore")), 2) for k in ci},
          "\nthose days", {k: B[k].net.reindex(shock).round(4).tolist() for k in ci})
    pd.DataFrame({k: B[k].net for k in B}).to_parquet(work / "books.parquet")
    (work / "result.json").write_text(json.dumps({"table": tab.to_dict(), "p": p, "verdicts": v, "ci": ci}, indent=1, default=float))


if __name__ == "__main__":
    main()
