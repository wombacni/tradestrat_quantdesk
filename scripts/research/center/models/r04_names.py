# ruff: noqa: E501
"""models-r04: names of one coin on several exchanges, and the test "has a live perpetual at Binance that day".

canon(venue, name, day) gives one name a coin. Same coin after a renaming = same name (nothing is computed across it, it only says
"the same coin has a perpetual there"). The same ticker for two coins is split by date or by venue."""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

# old name -> name used here. "sure": the exchange's own renaming or swap, or equal prices in the overlap; "doubtful": listed in the note.
SAME = {"RNDR": "RENDER", "MATIC": "POL", "FTM": "S", "EOS": "A", "GAL": "G", "RAYSOL": "RAY", "DODOX": "DODO", "BEAMX": "BEAMX", "RONIN": "RON",
        "JELLY": "JELLYJELLY", "BNX": "FORM", "LUNA_CLASSIC": "LUNC", "HPOS10I": "HPOS", "SHIB1000": "SHIB", "VELODROME": "VELO", "BTT": "BTTC",
        "KLAY": "KAIA", "STRAT": "STRAX", "ERD": "EGLD", "LEND": "AAVE", "VEN": "VET", "DAR": "D"}
DOUBTFUL = {"MKR": "SKY", "TOMO": "VIC", "FRONT": "SELF", "OCEAN": "FET", "AGIX": "FET", "OMNI": "NOM", "ORN": "LUMIA", "MC": "BEAMX", "REEF": "REEF"}   # kept APART (two contracts, another unit or coin); counted in the note
# the same ticker for two coins: (venue or "*", ticker): [(until, name), ..., (None, name)]
SPLIT = {("*", "LUNA"): [("2022-05-20", "LUNC"), (None, "LUNA2")],
         ("binance", "LIT"): [("2025-12-20", "LIT_ENTRY"), (None, "LIT")],
         ("bybit", "LIT"): [(None, "LIT_ENTRY")],
         ("spot", "LIT"): [("2025-12-20", "LIT_ENTRY"), (None, "LIT")]}
NO_COIN = {"NFTI": "index of pictures", "PAXG": "gold", "XAUT": "gold", "USTC": "failed stable coin, also out of the rule's universe",
           "USDC": "stable", "BTCDOM": "index", "DEFI": "index", "FOOTBALL": "index", "BLUEBIRD": "index", "DOTECO": "index", "ALL": "index", "FRIEND": ""}
NO_COIN.pop("FRIEND")            # points in 2023, a coin from May 2024: kept, doubtful
PREFIX = re.compile(r"^(1000000|1000|1M)(?=[^0-9]|$)")


def base(venue: str, name: str) -> str:
    """Ticker without quote money, SETTLED and the multiplier in front (kPEPE, 1000PEPE, 1MBABYDOGE)."""
    if venue == "hyperliquid":
        return name[1:] if re.match(r"^k[A-Z]", name) else name
    b = re.sub(r"USDT(SETTLED)*$", "", name)
    cut = PREFIX.sub("", b)
    return cut or b


def canon(venue: str, name: str, day=None) -> str:
    b = base(venue, name)
    parts = SPLIT.get((venue, b)) or SPLIT.get(("*", b))
    if parts:
        for until, new in parts:
            if until is None or (day is not None and pd.Timestamp(day) < pd.Timestamp(until)):
                return new
    return SAME.get(b, b)


def canon_all(venue: str, names: pd.Series, days: pd.Series) -> pd.Series:
    out = names.map({n: canon(venue, n) for n in names.unique()})
    for (v, b), parts in SPLIT.items():
        if v not in (venue, "*"):
            continue
        hit = names.map({n: base(venue, n) == b for n in names.unique()}).to_numpy(dtype=bool)
        start = pd.Timestamp.min
        for until, new in parts:
            end = pd.Timestamp.max if until is None else pd.Timestamp(until)
            out = out.mask(hit & (days >= start).to_numpy() & (days < end).to_numpy(), new)
            start = end
    return out


def alive(traded: pd.DataFrame, gap: int = 5) -> pd.DataFrame:
    """day x coin, True where the coin has a bar with trades on the day, or a hole of at most ``gap`` days lies around it (the archive's own
    holes of 2022 are no pause of the contract). A longer hole is a pause: not alive. The day after the last bar is not alive."""
    t = traded.to_numpy(dtype=bool)
    out = t.copy()
    for j in range(t.shape[1]):
        k = np.flatnonzero(t[:, j])
        for a, b in zip(k[:-1], k[1:], strict=True):
            if 1 < b - a <= gap + 1:
                out[a:b, j] = True
    return pd.DataFrame(out, index=traded.index, columns=traded.columns)
