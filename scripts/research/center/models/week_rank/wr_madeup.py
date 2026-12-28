"""A made-up store in the form of the real one, so that a trial run walks the real path.

Coins have a market part, a part of their own, and a drift that is ``edge`` a day times a hidden
score, drawn anew every four weeks. The forecasts are that score with noise. ``edge`` 0: nothing to
find. In the market stand the odd cases of the plan: the two holes of 2022, a coin of which two
perpetuals live, perpetuals of 1,000 coins, coins that die, one that pauses over a fill, a
standstill of the exchange (one decision is missing), a moment with too few coins for fifths.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import wr_inputs as wi
import wr_settings as st
from crypto_base import tables
from tests_crypto_models import features as ft

MARK = "MADE_UP"
BLOCK = 28 * 24                                               # hours a hidden score lasts
FEW = pd.Timestamp("2023-06-10 08:00")                       # a decision with fewer than 20 coins
STILL = pd.Timestamp("2023-03-24 12:00")                      # a decision that is missing


def is_made_up() -> bool:
    return (st.store() / MARK).exists()


def write(where: Path, edge: float = 0.0, seed: int = 1, coins: int = 46, noise: float = 0.5,
          market: float = 0.02) -> dict:
    """Writes the store and points ``QUANTDESK_STORE`` to it. Gives the hidden truth: ``drift``, a
    day, hours of the perpetual tables x coins."""
    where.mkdir(parents=True, exist_ok=False)
    (where / MARK).write_text("made up by scripts/research/center/models/week_rank/wr_madeup.py\n")
    os.environ["QUANTDESK_STORE"] = str(where)
    cfg = st.config()
    dev = where / cfg["tables"]
    for d in ("spot_60", "um_60", "spot_5", "um_5"):
        (dev / d).mkdir(parents=True)
    rng = np.random.default_rng(seed)
    t_um, t_spot = tables.grid("um", 60), tables.grid("spot", 60)
    hours, lead = len(t_um), len(t_spot) - len(t_um)
    asset = ["BTC", "ETH", *(f"S{i:02d}" for i in range(2, coins))]

    # ---- returns
    own = rng.uniform(0.02, 0.05, coins) / 24**0.5
    beta = rng.uniform(0.7, 1.4, coins)
    hidden = rng.normal(size=(hours // BLOCK + 1, coins)).clip(-2, 2)
    drift = edge * np.repeat(hidden, BLOCK, axis=0)[:hours]
    common = rng.normal(0, market / 24**0.5, hours)
    z = rng.normal(size=(hours, coins))
    var = own**2 + (beta * market / 24**0.5) ** 2
    r = z * own + common[:, None] * beta - var / 2 + drift / 24
    size = np.abs(r) / var**0.5
    close = 10 * np.exp(np.cumsum(r, axis=0))
    open_ = np.vstack([np.full(coins, 10.0), close[:-1]])
    wide = np.exp(0.5 * own * np.abs(rng.normal(size=(2, hours, coins))))
    high, low = np.maximum(open_, close) * wide[0], np.minimum(open_, close) / wide[1]

    # ---- who trades when
    born = np.where(np.arange(coins) < coins - 6, 0, rng.integers(9000, 25000, coins))
    dead = np.full(coins, hours)
    dead[5:9] = t_um.get_indexer(pd.to_datetime(
        ["2022-05-03 14:00", "2022-11-12 03:00", "2023-08-20 01:00", "2024-04-15 09:00"]))
    row = np.arange(hours)[:, None]
    on = (row >= born) & (row < dead)
    base = rng.uniform(2.0e7, 2.0e8, coins)
    quote = base / 24 * (1 + size**1.5) / 1.9

    def save(market_, name, x):
        np.save(dev / f"{market_}_60" / f"{name}.npy", x.T.astype(np.float32))

    def put(market_, on_, scale):
        """The tables of one market. ``scale``: units of the contract."""
        out = np.zeros((lead if market_ == "spot" else 0, on_.shape[1]))
        q = np.where(on_, quote[:, which] * (1 if market_ == "spot" else 2), 0.0)
        for name, x in (("open", open_), ("high", high), ("low", low), ("close", close)):
            x = np.where(on_, x[:, which] * scale, np.nan)
            save(market_, name, np.vstack([out * np.nan, x]))
        for name, x in (("quote", q), ("buy", q * 0.5 * (1 + 0.1 * np.tanh(z[:, which]))),
                        ("trades", np.ceil(q / 300))):
            save(market_, name, np.vstack([out, x]))
        first = pd.DataFrame(on_).idxmax().to_numpy()
        hs = np.where(row >= first + 24, rng.uniform(1e-4, 6e-4, on_.shape[1]), np.nan)
        return out, hs, first
    which = np.arange(coins)
    out, hs, first_spot = put("spot", on, 1.0)
    save("spot", "hs", np.vstack([out * np.nan, hs]))

    # ---- perpetuals: one more contract of coin 3, two coins without any
    which = np.r_[np.arange(coins - 2), 3]
    scale = np.where(np.arange(len(which)) % 9 == 4, 1000.0, 1.0)
    on_um = on[:, which].copy()
    on_um[: t_um.get_loc(pd.Timestamp("2022-07-01")), -1] = False
    for h in cfg["holes"]:
        a = t_um.get_loc(pd.Timestamp(h["start"]))
        on_um[a:a + h["hours"], 10:22] = False
    a = t_um.get_loc(pd.Timestamp("2022-09-14 00:00"))
    on_um[a:a + 30, 12] = False                               # a pause that no hole explains
    _, hs, first_um = put("um", on_um, scale)
    hs[t_um.get_loc(FEW), 15:] = np.nan
    for h in cfg["holes"]:                                    # no spread is measured in a hole
        a = t_um.get_loc(pd.Timestamp(h["start"]))
        hs[a:a + h["hours"], 10:22] = np.nan
    save("um", "hs", hs)
    stamp = np.asarray(t_um.hour % 8 == 0)[:, None]
    save("um", "funding", np.where(stamp & on[:, which], 1e-4 * rng.normal(1, 1, on_um.shape), 0.0))
    listed = []
    for m, own_, first in (("spot", range(coins), first_spot), ("um", which, first_um)):
        for i, (w, f) in enumerate(zip(own_, first, strict=True)):
            k = int(m == "um" and i == coins - 2)             # the second contract of coin 3
            listed.append({"market": m, "coin": f"{asset[w]}USDT/{asset[w]}/{k}", "asset": asset[w],
                           "symbol": f"{asset[w]}USDT{k or ''}", "first": str(t_um[f])})
    pd.DataFrame(listed).to_csv(dev / "coins.csv", index=False)

    # ---- five-minute tables: only the bars her panel reads are filled; the standstill
    still = np.zeros(12 * len(t_spot), dtype=np.float32)
    a = t_spot.get_loc(STILL)
    still[12 * a - 12:12 * a + 12] = 1
    np.save(dev / "spot_5" / "still.npy", still)
    names = pd.read_csv(dev / "coins.csv").query("market == 'um'")["coin"].tolist()
    (dev / "um_5" / "done.json").write_text(json.dumps({"names": names}))
    for name in ("oi", "ls_all", "ls_top"):
        x = np.zeros((len(which), 12 * hours), dtype=np.int8)
        x[:, 47::48] = rng.integers(20, 100, (len(which), hours // 4))
        np.save(dev / "um_5" / f"{name}.npy", x)

    # ---- bills and the index
    (where / "meta").mkdir()
    pd.DataFrame({"date": pd.date_range("2017-01-01", "2024-12-31", freq="MS").strftime("%Y-%m-%d"),
                  "dtb3": 3.0}).to_csv(where / "meta" / "rates.csv", index=False)
    (where / "daily").mkdir()
    days = pd.bdate_range("2021-12-01", "2024-12-31", name="date")
    spy = pd.DataFrame({"close": 100 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, len(days))))}, days)
    spy.to_parquet(where / "daily" / "SPY.parquet")

    # ---- forecasts for exactly the coins the tables call eligible
    spot_names = [f"{x}USDT/{x}/0" for x in asset]
    w = wi.world(spot_names, wi.filled(cfg))
    g = ft.make_grid(w, start="2022-01-01", end="2024-12-31")
    m, i = np.nonzero(g.use)
    at = g.rows + hours - len(w.um.times)
    truth = hidden[at[m] // BLOCK, i]
    data = {"times": g.times.to_numpy(), "names": np.array(spot_names), "m": m, "i": i}
    for schedule in cfg["fits"].values():
        for model in cfg["models"]:
            x = truth + noise * rng.normal(size=len(m))
            x = np.round(x, 1) if model == "M1" else x          # trees say few different values
            data[f"{schedule} {model}"] = np.repeat(x[:, None], 3, axis=1).astype(np.float32)
    path = where / cfg["forecasts"]
    path.parent.mkdir(parents=True)
    np.savez(path, **data)
    return {"drift": drift[:, which], "hidden": hidden[:, which]}
