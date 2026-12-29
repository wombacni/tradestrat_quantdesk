# ruff: noqa: E501
"""Skeptic, crypto-r02, the ordered read (1 January 2025 to 30 November 2026, locked_reads.csv of 29 December 2026 02:18 UTC): the 270 cases, their weeks four weeks later and the old coins on a like day again
from the raw zips with own code. Dollars by day, for the choice of the ten, come from the tables of the read. The rule as frozen and nothing else. December 2026 is never opened.

    python r02_read_raw.py <scratch folder>
"""
import json
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import r02_result_raw as raw

raw.LAST = "2026-11"
D, H = raw.D, raw.H
HOME = raw.STORE / "nl_results/center/crypto/newperp"


def dollars() -> tuple[pd.DataFrame, pd.DataFrame]:
    n = pd.read_csv(HOME / "read/names.csv", keep_default_na=False)
    t0 = pd.Timestamp(json.loads((HOME / "read/done.json").read_text())["t0"])
    with np.load(HOME / "read/hours.npz") as z:
        q = z["quote"]
    q = q[: len(q) // 24 * 24].reshape(-1, 24, q.shape[1])
    on = np.isfinite(q).any(axis=1)
    x = pd.DataFrame(np.where(on, np.nansum(q, axis=1), np.nan), pd.date_range(t0, periods=len(q)), n.symbol)
    return x, x.notna().cumsum() + n.age0.astype(int).to_numpy()


def main() -> None:
    T = pd.read_csv(HOME / "step2_cases.csv", parse_dates=["decision"], keep_default_na=False, na_values=[""])
    q, age = dollars()
    own, later, like = [], [], []
    for r in T.itertuples():
        own.append(raw.case(r.contract, r.decision, raw.ten(q, age, r.decision, r.contract)))
        d = r.decision + 28 * D
        later.append(raw.case(r.contract, d, raw.ten(q, age, d, r.contract), costs=False) if np.isfinite(r[13]) else None)
        s = str(r[14]).split(" ")
        like.append(raw.case(s[0], pd.Timestamp(s[1]), raw.ten(q, age, pd.Timestamp(s[1]), s[0]), costs=False) if len(s) == 2 else None)
    with open(Path(sys.argv[1]) / "read.pkl", "wb") as f:
        pickle.dump((own, later, like), f)
    o = pd.DataFrame([{"net": x["before"] - x["cost"], "before costs": x["before"], "price of the short": x["short"], "price of the ten": x["long"], "funding": x["funding"], "costs": -x["cost"], "forced": x["forced"] is not None} for x in own])
    o["four weeks later, before costs"] = [np.nan if x is None else x["before"] for x in later]
    o["like day, before costs"] = [np.nan if x is None else x["before"] for x in like]
    for c in ("net", "before costs", "price of the short", "price of the ten", "funding", "costs", "four weeks later, before costs", "like day, before costs"):
        d = (o[c] - T[c]).abs()
        print(f"{c:34s} greatest difference {d.max():.2e}, over 1 bp {int((d > 1e-4).sum())}, mean here {o[c].mean():+.4%}, there {T[c].mean():+.4%}", T.contract[d > 1e-4].tolist()[:8])
    print("forced here", int(o.forced.sum()), "there", int((T["ended by"] == "forced").sum()), "same cases", bool((o.forced == (T["ended by"] == "forced")).all()))
    # who is a case, by the plan's own words, from the list of names and the tables
    n = pd.read_csv(raw.ROOT / "scripts/research/center/crypto/newperp/names.csv", keep_default_na=False)
    n = n[(n["in"] == "in") & (n.first_month >= "2024-12")]
    mine = {}
    for s in n.symbol:
        x = pd.concat([v for m in sorted({m for m in pd.period_range(n.first_month[n.symbol == s].iloc[0], periods=2, freq="M").astype(str)}) if m <= raw.LAST and (v := raw.bars(s, "1h", m)) is not None])
        day = (x.index - H).normalize()
        for d in sorted(set(day))[:4]:
            if (day == d).sum() == 24 and (d - day[0]).days <= 3:
                if x.quote[day == d].sum() >= 1e7 and pd.Timestamp("2025-01-01") <= d + D <= pd.Timestamp("2026-11-23"):
                    mine[s] = d + D
                break
    there = dict(zip(T.contract, T.decision, strict=True))
    print("cases by own search", len(mine), "| same contracts and days:", mine == there, "| only here", sorted(set(mine) - set(there)), "| only there", sorted(set(there) - set(mine)))


if __name__ == "__main__":
    main()
