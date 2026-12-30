# ruff: noqa: E501
"""events_flow-r03, third count: targets paid in shares. After its jump such a share follows ONE other share, the buyer.
Is that seen from daily returns alone, and is the partner found the true buyer? COUNT ONLY, no return after a signal.
Looked at later than the signal, 1999 to 2009 only: was the line taken over within 250 sessions, and by whom.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/events_flow/r03_count3.py
"""
from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("r03_count", HERE / "r03_count.py")
c1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c1)

DAYS, BEFORE, STEP, LAST = 20, 60, 5, 60          # window of the link, sessions before the jump, looks every week, to this session
FLOOR = 0.75                                      # everything from here is kept, the thresholds are applied below


def unit(x: np.ndarray) -> np.ndarray:
    z = x - x.mean(0)
    return z / np.sqrt((z ** 2).sum(0))


def candidates(d: dict, jump: float) -> pd.DataFrame:
    ret, usd, price, mark, prim = d["ret"], d["usd"], d["price"], d["mark"], d["primary"]
    ok = prim & ((mark & 16) == 0) & (price >= 3)
    with np.errstate(all="ignore"):
        market = np.nanmedian(np.where(ok, np.clip(ret, -0.5, 0.5), np.nan), axis=1)
    js, cs = np.nonzero(ret - market[:, None] >= jump)
    byday: dict[int, list] = {}
    for j, c in zip(js, cs, strict=True):
        if j <= BEFORE or not ok[j, c]:
            continue
        pre = ret[j - BEFORE:j, c]
        if np.isnan(pre).any() or usd[j, c] < 3 * np.median(usd[j - BEFORE:j, c]):
            continue
        for k in range(DAYS + 1, LAST + 1, STEP):
            if j + k < len(ret):
                byday.setdefault(j + k, []).append((j, c, float(pre.std())))
    rows = []
    for t in sorted(byday):
        a = t - DAYS + 1
        w = ret[a:t + 1]
        full = np.isfinite(w).all(0)
        liquid = full & ok[t] & (np.median(np.nan_to_num(usd[a:t + 1]), axis=0) >= 5e6)      # the partner must be easy to sell short
        pool = np.flatnonzero(liquid)
        with np.errstate(all="ignore"):
            pz = unit(w[:, pool].astype(np.float64))
        for j, c, sd0 in byday[t]:
            if not full[c] or not ok[t, c] or np.median(usd[a:t + 1, c]) < 1e6 or w[:, c].std() == 0:
                continue
            r = pz.T @ unit(w[:, [c]].astype(np.float64))[:, 0]
            r[pool == c] = -1
            r = np.nan_to_num(r, nan=-1)
            top = np.argsort(-r)[:2]
            if r[top[0]] < FLOOR:
                continue
            b = pool[top[0]]
            slope = r[top[0]] * w[:, c].std() / w[:, b].std()
            rest = float((w[:, c] - slope * w[:, b]).std())
            p0, p1 = ret[j - BEFORE:j, c], ret[j - BEFORE:j, b]
            before = float(np.corrcoef(p0, p1)[0, 1]) if np.isfinite(p1).all() else np.nan
            rows.append((c, j, t, b, float(r[top[0]]), float(r[top[1]]), before, float(slope), rest, sd0, float(np.median(usd[a:t + 1, c]))))
    x = pd.DataFrame(rows, columns=["c", "j", "t", "b", "corr", "second", "before", "slope", "rest", "sd0", "usd"])
    x["date"] = d["dates"][x.t.to_numpy()]
    x["year"] = pd.to_datetime(x.date).dt.year
    return x


def first_only(x: pd.DataFrame) -> pd.DataFrame:
    x = x.sort_values(["c", "t"]).drop_duplicates(["c", "j"])
    return x[~((x.c == x.c.shift()) & (x.t - x.t.shift() < 250))]


def show(name: str, x: pd.DataFrame, d: dict, buyers: dict) -> None:
    x = first_only(x)
    x = x[x.year >= 1999]
    y = c1.outcome(x, d)
    sym = d["lines"].symbol.to_numpy()
    comp = d["lines"].company.to_numpy()
    of = dict(zip(sym, comp, strict=True))
    right = [any(of.get(z, z) == comp[b] for z in buyers.get(sym[c], ())) for c, b in zip(y.c, y.b, strict=True)]
    y["right"] = np.array(right, bool) & y.deal.to_numpy()
    print(f"{name}: {len(x)} pairs, 1999-2009 {len(y)}, 2010-2021 {len(x) - len(y)}; taken over within 250 sessions {y.deal.mean():.3f}, by the partner found {y.right.mean():.3f}; sessions left, quartiles {np.percentile(y.left[y.deal], [25, 50, 75]) if y.deal.any() else None}; middle daily swing of the pair {x.rest.median():.4f}, slope quartiles {np.round(np.percentile(x.slope, [25, 50, 75]), 2)}")
    print("   by year", x.groupby("year").size().to_dict())
    print("   by the partner found, by year", y.groupby("year").right.mean().round(2).to_dict())


def main() -> None:
    d = c1.load()
    act = pd.read_parquet(c1.panel.store() / "clean/actions.parquet", columns=["date", "action", "ticker", "contraticker"])
    act = act[act.action.isin(["acquisitionby", "acquisitionstock", "mergerto", "acquisitionelectstock"]) & (pd.to_datetime(act.date) < "2011-01-15")]
    buyers = act.dropna().groupby("ticker").contraticker.agg(set).to_dict()
    for jump in (0.10, 0.05):
        x = candidates(d, jump)
        print(f"\njump of {jump:.0%}; looks kept {len(x)}")
        calm = x.rest <= 0.25 * x.sd0
        new = (x.before <= 0.6) | x.before.isna()
        show("link 0.90, new, calm pair", x[(x["corr"] >= 0.90) & new & calm], d, buyers)
        show("link 0.95, new, calm pair", x[(x["corr"] >= 0.95) & new & calm], d, buyers)
        show("link 0.90, new, clear of the second by 0.05", x[(x["corr"] >= 0.90) & new & (x["corr"] - x.second >= 0.05)], d, buyers)
        show("link 0.90, new, calm, clear by 0.05", x[(x["corr"] >= 0.90) & new & calm & (x["corr"] - x.second >= 0.05)], d, buyers)
        show("link 0.85, new, clear by 0.10", x[(x["corr"] >= 0.85) & new & (x["corr"] - x.second >= 0.10)], d, buyers)


if __name__ == "__main__":
    main()
