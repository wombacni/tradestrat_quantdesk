# ruff: noqa: E501
"""Step 4: ten random cases beside their raw bars, straight from the files with no shared code; largest gap of the two exits. Output to the store only."""

import os
from pathlib import Path

import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
OUT = S / "nl_results/center/ef_results_fall_short"
c = pd.read_parquet(OUT / "result_cases.parquet")
d = (c.exit / c.last_bar - 1).abs() * 1e4
print("two exits apart, bp: median", round(d.median(), 1), "95%", round(d.quantile(0.95), 1), "largest", round(d.max(), 1))
for r in c.sample(10, random_state=20261228).sort_values("date").itertuples():
    b = pd.read_parquet(S / f"ext/alpaca_minutes/bars/{r.t}/{r.date.year}.parquet", columns=["ts", "open", "high", "low", "close", "volume"], filters=[("ts", ">=", r.date), ("ts", "<", r.date + pd.Timedelta(days=1))]).set_index("ts")
    assert b.index.max() < pd.Timestamp("2022-01-01")
    day = pd.read_parquet(S / f"ext/alpaca_daily/bars/raw/{r.t}.parquet", columns=["ts", "close"], filters=[("ts", ">=", r.date - pd.Timedelta(days=5)), ("ts", "<", r.date + pd.Timedelta(days=1))])
    print(f"\n{r.t} {r.date:%Y-%m-%d} last close {r.rawprev:.2f} daily closes {day.close.tolist()} open 9:30 {b.between_time('09:30', '09:30').open.tolist()} low to 9:59 {b.between_time('09:30', '09:59').low.min()} last 9:59 {b.between_time('09:30', '09:59').close.iloc[-1]}")
    print(b.between_time("10:00", "10:11").to_string(header=False))
    print("last bars", b.between_time("15:59", "16:00")[["open", "close"]].to_numpy().tolist())
    print(f"MACHINE limit {r.limit:.4f} minute {r.k} exit {r.exit} from the limit {r.fall:.1f} bp, plan {r.d:.1f} bp")
