# ruff: noqa: E501
"""Fourth pass: small tables in scratch, cut from the shared development tables (spot, to 2024-12-31) and the stored forecasts.

    python p4_cache.py scan      the shared loader's check for price jumps, hourly and 5-minute tables (refuses, never repairs)
    python p4_cache.py hours     stored forecasts, eligibility of the run, class, beta, volatility, hourly prices 2022 to 2024
    python p4_cache.py orders    what a waiting order would have met, per coin and day, from the 5-minute bars, a coin at a time

Universe, class, beta and volatility: ``decisions.npz`` of the recheck of the models (tests_crypto_models_recheck/prep.py, own code,
agrees with the run); turnover: the shared layer's universe in ``p3.npz`` (p3_cache.py).
"""
import sys

import numpy as np
import pandas as pd
from base import tables

ROOT = tables.Path("/private/tmp/claude-501/s/458681496549/scratchpad")
SCRATCH = ROOT / "search/crypto_other"
CHECK = ROOT / "cmrecheck/decisions.npz"
RUN = tables.quant_store.root() / "nl_results/crypto_models/run/forecasts.npz"
CUT = pd.Timestamp("2025-01-01")
MODELS = ("M0", "M1", "M2")


def spot_names() -> list[str]:
    c = tables.coin_table()
    return list(c.loc[c["market"] == "spot", "coin"])


def hours() -> None:
    d, r, z3 = np.load(CHECK), np.load(RUN), np.load(SCRATCH / "p3.npz", allow_pickle=True)
    time, names = pd.DatetimeIndex(d["time"]), [str(x) for x in d["names"]]
    assert names == spot_names() and time[-1] < CUT
    at = pd.DatetimeIndex(r["times"]).get_indexer(time)
    assert (at >= 0).all() and (np.diff(at) == 1).all()
    col = np.array([names.index(n) for n in r["names"]])
    mine = r["m"] >= at[0]
    row, c = r["m"][mine] - at[0], col[r["i"][mine]]
    use = np.zeros(d["use"].shape, bool)
    use[row, c] = True
    use &= d["use"]
    keep = np.flatnonzero(use.any(axis=0))
    out = {"use": use[:, keep], "names": np.array(names)[keep], "time": time.to_numpy()}
    for m in MODELS:
        x = np.full(use.shape, np.nan, np.float32)
        x[row, c] = r[f"monthly {m}"][mine][:, 1]                       # 4, 24, 168 hours
        out[m] = x[:, keep]
    for k in ("cls", "beta", "vol", "f24"):
        out[k] = d[k][:, keep]
    where = {str(n): j for j, n in enumerate(z3["names"])}
    days = pd.DatetimeIndex(z3["days"])                                 # ends of the daily bars
    day = days.get_indexer(time.normalize())
    vol = np.full((len(time), len(keep)), np.nan, np.float32)
    for j, n in enumerate(out["names"]):
        if n in where:
            vol[:, j] = z3["volume"][day, where[n]]
    assert np.isfinite(vol[out["use"]]).all()
    out["volume"] = vol
    # hourly prices: row i is the moment first + i hours; the first trade after it, else the last one before
    g = tables.grid("spot", 60)
    a = int(g.get_loc(pd.Timestamp("2022-01-01")))
    raw = {k: np.load(tables.folder() / "spot_60" / f"{k}.npy", mmap_mode="r") for k in ("open", "close", "hs", "trades")}
    n = len(g) - a
    price, hs, last = np.empty((n, len(keep))), np.empty((n, len(keep)), np.float32), np.empty(len(keep), int)
    for j, i in enumerate(keep):
        cl = pd.Series(np.array(raw["close"][i])).ffill().to_numpy()[a:]
        op = np.r_[np.array(raw["open"][i])[a + 1:], np.nan]
        price[:, j] = np.where(np.isfinite(op), op, cl)
        hs[:, j] = pd.Series(np.array(raw["hs"][i])).ffill().to_numpy()[a:]
        t = np.flatnonzero(np.array(raw["trades"][i]) > 0)
        last[j] = t[-1] - a                                             # hour row at which its last bar ended
    assert g[-1] == CUT
    np.savez(SCRATCH / "p4_hours.npz", price=price, hs=hs, last=last, hour=g[a:].to_numpy(), **out)
    print(len(time), "decisions", len(keep), "coins; eligible a day", out["use"].sum(axis=1).mean().round(1))


def orders() -> None:
    names, fine = spot_names(), tables.fine_coins("spot")
    g = tables.grid("spot", 5)
    assert g[-1] <= CUT
    raw = {k: np.load(tables.folder() / "spot_5" / f"{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close")}
    hh = np.load(tables.folder() / "spot_60" / "hs.npy", mmap_mode="r")
    hg = tables.grid("spot", 60)
    for tag, hour, start in (("t00", 0, "2018-01-01"), ("t01", 1, "2022-01-01")):
        when = pd.date_range(start, "2024-12-30", freq="D") + pd.Timedelta(hours=hour)
        r = g.get_indexer(when)                                         # bar that ended at the order's moment
        assert (r > 288).all() and r[-1] + 26 < len(g)
        out = {k: np.full((len(when), len(fine)), np.nan, np.float64) for k in ("close", "ref", "low6", "low24", "high6", "high24", "low6s", "low24s", "high6s", "high24s", "end6", "end24", "step", "hs")}
        hr = hg.get_indexer(when)
        for j, n in enumerate(fine):
            o, h, lo, c = (np.array(raw[k][j]) for k in ("open", "high", "low", "close"))
            nxt = pd.Series(o).bfill(limit=13).to_numpy()               # first traded open within about an hour
            out["close"][:, j] = pd.Series(c).ffill(limit=12).to_numpy()[r]
            out["ref"][:, j] = nxt[r + 1]
            for w in (6, 24):                                           # bars 1 (s: 2, as the shared layer) to w after the moment
                for tail, b in (("", 1), ("s", 2)):
                    k = r[:, None] + np.arange(b, w + 1)
                    with np.errstate(all="ignore"):
                        out[f"low{w}{tail}"][:, j] = np.where(np.isfinite(lo[k]), lo[k], np.inf).min(axis=1)
                        out[f"high{w}{tail}"][:, j] = np.where(np.isfinite(h[k]), h[k], -np.inf).max(axis=1)
                out[f"end{w}"][:, j] = nxt[r + w + 1]
            for q in np.flatnonzero(np.isfinite(out["close"][:, j])):
                s = slice(r[q] - 287, r[q] + 1)
                out["step"][q, j] = tables.costs.price_step(np.concatenate([o[s], h[s], lo[s], c[s]]))
            out["hs"][:, j] = pd.Series(np.array(hh[names.index(n)])).ffill().to_numpy()[hr]
        np.savez(SCRATCH / f"p4_{tag}.npz", names=np.array(fine), when=when.to_numpy(), **out)
        print(tag, len(when), "days", len(fine), "coins", flush=True)


if __name__ == "__main__":
    tables.refuse_locked("2024-12-31")
    if "scan" in sys.argv:
        tables.refuse_jumps(True)
        print("no unlisted price jump: the tables load")
    if "hours" in sys.argv:
        hours()
    if "orders" in sys.argv:
        orders()
