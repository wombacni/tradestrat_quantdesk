# ruff: noqa: E501
"""Third pass: a small 6-hourly table of the shared development tables (spot, to 2024-12-31), built once in scratch.

Read-only use of ``scripts/nl/crypto_base``; the tables hold nothing dated 2025 or later. Spot alone is loaded (memory),
so the size class behind one of the filters against made volume uses spot volume only.
"""
import numpy as np
import pandas as pd
from base import tables
from crypto_base import world

OUT = tables.Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/crypto_other/p3.npz")


def main():
    tables.refuse_locked("2024-12-31")
    tables.refuse_jumps(False)
    coins = tables.coin_table()
    mine = coins[coins["market"] == "spot"].reset_index(drop=True)
    assets = sorted(mine["asset"].unique())
    asset = np.array([assets.index(a) for a in mine["asset"]])
    raw = {k: np.load(tables.folder() / "spot_60" / f"{k}.npy", mmap_mode="r") for k in (*tables.FIELDS, "hs")}
    q = np.array(raw["quote"])
    days = q.shape[1] // 24
    daily = pd.DataFrame(q[:, : days * 24].reshape(len(q), days, 24).sum(axis=2).T)
    keep = np.flatnonzero((daily.rolling(30).median() >= 5e6).any().to_numpy())
    del q, daily
    t = {k: np.array(v[keep]).T for k, v in raw.items()}
    b = world.Bars("spot", 60, tables.grid("spot", 60), list(mine.loc[keep, "coin"]), asset[keep], **t)
    assert b.times[-1] <= pd.Timestamp("2025-01-01 00:00")
    u = world.universe(world.World(b, None, assets))["spot"]
    d = b._keep("days", lambda: world.to_days(b))
    rows = np.arange(5, len(b.times), 6)                                     # bars ending 06, 12, 18, 00 UTC
    first, last = b.first, b.last
    age = d.traded.cumsum(axis=0)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez(OUT, times=b.times[rows].to_numpy(), names=np.array(b.names), price=world.forward_fill(b.close)[rows],
             hs=world.forward_fill(b.hs)[rows], first=first, last=b.times[last].to_numpy(), day=world.day_of(rows, 60),
             eligible=u.eligible, volume=u.median_day, age=age.astype(np.int16), days=d.times.to_numpy())
    e = pd.Series(u.eligible.sum(axis=1), d.times)
    print(e.groupby(e.index.year).mean().round(0).to_dict(), len(keep))


if __name__ == "__main__":
    main()
