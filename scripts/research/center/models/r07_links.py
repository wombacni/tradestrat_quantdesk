# ruff: noqa: E501
"""models-r07, steps 1 and 2: what the week and the day ranking share, and which trades of the week book could wait.

    python r07_links.py <scratch folder>          (after r07_tables.py)

Stored forecasts and the week book's own trades, 2022 to 2024. No return after a decision is read or printed.
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

YEARS = (2022, 2023, 2024)


def table(folder: str) -> dict:
    z = np.load(Path(folder) / "tables.npz", allow_pickle=True)
    ok = z["ok"]
    t = {k[5:]: z[k][ok] for k in z.files if k.startswith("rank ")}
    t |= {k: z[k] for k in ("units", "open", "before", "paid", "hs", "equity", "names")}
    t["times"] = pd.DatetimeIndex(z["times"])[ok]
    t["price"] = np.where(np.isfinite(t["open"]), t["open"], t["before"]).astype(float)
    return t


def link(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    """Correlation of ranks, one figure a decision."""
    on = np.isfinite(a) & np.isfinite(b)
    n = on.sum(1)
    x, y = np.where(on, a, 0.0), np.where(on, b, 0.0)
    x, y = x - on * (x.sum(1) / n)[:, None], y - on * (y.sum(1) / n)[:, None]
    return (x * y).sum(1) / np.sqrt((x ** 2).sum(1) * (y ** 2).sum(1))


def trades(t: dict) -> np.ndarray:
    """Net change at each fill over the equity, above zero bought; decisions x coins."""
    d = np.diff(t["units"], axis=0, prepend=0.0)
    d[np.abs(d) < 1e-9 * np.maximum(np.abs(t["units"]), 1e-12)] = 0.0
    return np.nan_to_num(d * t["price"]) / t["equity"][:, None]


def main() -> None:
    t = table(sys.argv[1])
    keep = t["times"] >= "2022-01-08"
    year = t["times"].year.to_numpy()
    fast = [k for k in t if "yearly" in k or "monthly" in k]
    side = t["side"]
    print("## 1 link of the two rankings (mean over decisions; coins with a perpetual)")
    rows = []
    for k in fast:
        r = pd.Series(link(t["week"], t[k]))
        toward = t[k] * side                                # above zero: agrees with the week's side
        for y in (*YEARS, "all"):
            m = keep if y == "all" else keep & (year == y)
            x, top, low = toward[m], t[k][m][side[m] == 1], t[k][m][side[m] == -1]
            v = x[np.isfinite(x) & (side[m] != 0)]
            row = {"fast": k, "year": y, "link": r[m].mean(), "link sd": r[m].std(), "mean rank toward": v.mean(),
                   "best 5th: against": (top < 0).mean(), "best: far against": (top < -.6).mean(),
                   "worst 5th: against": (low > 0).mean(), "worst: far against": (low > .6).mean()}
            for lag in (1, 6, 12, 18):
                a, b = toward[m][:-lag], t[k][m][lag:] * side[m][:-lag]
                bad = (side[m][:-lag] != 0) & (a < 0) & np.isfinite(b)
                far = (side[m][:-lag] != 0) & (a < -.6) & np.isfinite(b)
                row |= {f"still against {4 * lag}h": (b[bad] < 0).mean(), f"far, still against {4 * lag}h": (b[far] < 0).mean()}
            rows.append(row)
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    d = trades(t)
    days = keep.sum() / 6
    print("\n## 2 trades of the week book (net changes at the fills, share of the equity)")
    rows = []
    for y in (*YEARS, "all"):
        m = keep if y == "all" else keep & (year == y)
        x = np.abs(d[m])
        n = m.sum() / 6
        row = {"year": y, "traded a day": x.sum() / n, "orders a day": (x > 0).sum() / n, "coins traded a day": np.mean(
            [len(np.unique(np.nonzero(x[i:i + 6])[1])) for i in range(0, len(x) - 5, 6)]),
            "ranked": x[np.isfinite(t["week"][m])].sum() / x.sum(), "median order, bp of equity": np.median(x[x > 0]) * 1e4}
        for k in fast[:2] + fast[-1:]:
            a = np.sign(d[m]) * t[k][m]
            for q in (0, -.2, -.6):
                row[f"{k[:5]}{k[7:11]} <{q}"] = x[a < q].sum() / x.sum()
        rows.append(row)
    print(pd.DataFrame(rows).round(3).T.to_string())
    print("days", days)


if __name__ == "__main__":
    np.seterr(all="ignore")
    main()
