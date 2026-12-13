# ruff: noqa: E501
"""Temporary: check that every world-board source answers from GitHub Actions."""
import yaml

from quantdesk import world
from quantdesk.data import load_ohlcv

cfg = yaml.safe_load(open("config/market.yaml"))
start = "2024-01-01"
priced = [t for items in cfg["world"].values() for t, m in items.items() if "yield" not in m]
close = load_ohlcv(priced, start)["close"]
for t in priced:
    s = close[t].dropna() if t in close else []
    print(f"PRICE {t:10} rows={len(s):4} last={s.iloc[-1] if len(s) else None} date={s.index[-1].date() if len(s) else None}")
for items in cfg["world"].values():
    for k, m in items.items():
        if "yield" in m:
            for src in m["yield"]:
                s, used = world.load_yield([src], start)
                print(f"YIELD {k:6} {src[:40]:40} used={used} rows={len(s)} last={s.iloc[-1] if len(s) else None} date={s.index[-1].date() if len(s) else None}")
