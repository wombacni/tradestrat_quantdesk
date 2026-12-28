# ruff: noqa: E501
"""Skeptic, plan cr_fall_goes_on: how many cases by the words of the plan (no CASE in five days) and by fall_card.py (not down that far on any of five days)? Counts only, 2022 to 2024."""
import os
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "research/neutral"))
from crypto_signals import load  # noqa: E402

P = load(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/coin_neutral/panel/h00", "2024-12-31")
c, q = P["close"], P["quote"]
ok = (c.notna().cumsum() >= 60) & c.notna() & (q > 0)
med = q.rolling(30, min_periods=25).median()
for n in (1, 2, 3):
    r = c / c.shift(n)
    w = ok & (med.shift(n) >= 1e6)
    f = r.div(r.where(w).median(axis=1), axis=0) - 1
    for d in (.2, .3):
        h = (w & (f <= -d)).drop(columns=["BTCUSDT", "ETHUSDT"]).loc["2021-12-20":"2024-12-31"]
        a = h & ~h.shift(1).rolling(5, min_periods=1).max().fillna(0).astype(bool)
        x, b = h.to_numpy(), np.zeros(h.shape, bool)
        for t in range(len(x)):
            b[t] = x[t] & ~b[max(t - 5, 0): t].any(axis=0)
        s = h.index >= "2022-01-01"
        print(n, d, "by the card", int(a.to_numpy()[s].sum()), "by the words", int(b[s].sum()), "| most cases on one day", int(b.sum(axis=1).max()), "days with more than three", int((b.sum(axis=1) > 3).sum()))
