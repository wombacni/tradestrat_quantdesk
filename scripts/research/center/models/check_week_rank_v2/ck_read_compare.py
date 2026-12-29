"""After the own figures were written down: the picks of v2_books (its steps and scores, nothing
else) and the stored daily series of the read against the second person's; then the rest book with
an own regression.

The eight signals are computed here by the formulas of ``crypto_signals.signals`` from the daily
panels that ``v2_books.Panels`` cuts (her filter opened: a signal where the panel has a close and a
half-spread)."""

import json

import numpy as np
import pandas as pd
from ck_read_common import READ, SCRATCH, joined, v2_settings
from ck_read_picks import BITCOIN_SEED, rank_row
from v2_books import Panels, scores, steps  # its steps, scores and Panels only


def picks_of_theirs(j, um, cfg):
    import wr_inputs as wi

    s = steps(j, um, READ / "forecasts.npz")
    score = scores(j, um, s, cfg)
    out = {}
    for name in ("final", "rest book"):
        out[name] = wi.fifths(score[name], s.step4, cfg["first"])
    return s, score, out


def sides(pick, top, t):
    return set(pick[t, top[t]].tolist())


def signals(panel: dict) -> list:
    c, q = panel["close"], panel["quote"]
    r = c.pct_change(fill_method=None)
    with np.errstate(invalid="ignore", divide="ignore"):
        lr = np.log(c).diff()
        vol = lr.rolling(30, min_periods=25).std()
        eight = [
            -panel["funding_day"].rolling(7, min_periods=7).mean(),
            np.log(c.shift(1) / c.shift(29)) / vol,
            -vol,
            -r.rolling(28, min_periods=25).max(),
            -np.log(panel["ls_all"]).rolling(3, min_periods=1).mean(),
            (np.log(panel["ls_top"]) - np.log(panel["ls_all"])).rolling(3, min_periods=1).mean(),
            -np.log(panel["oi"] / panel["oi"].shift(7)),
            2 * panel["buy"].rolling(7).sum() / q.rolling(7).sum() - 1,
        ]
    ok = c.notna() & panel["hs"].notna()
    return [x.replace([np.inf, -np.inf], np.nan).where(ok) for x in eight]


def own_rest(z, panels):
    times = pd.DatetimeIndex(z["times"])
    step4, pick, mix, vol, beta = z["step4"], z["pick"], z["mix"], z["vol"], z["beta"]
    values = np.full((8, *step4.shape), np.nan, np.float32)
    for hour in (0, 4, 8, 12, 16, 20):
        mine = np.flatnonzero(times.hour == hour)
        eight = signals(panels.get(hour))
        label = eight[0].index.get_indexer(times[mine] - pd.Timedelta(hours=hour))
        assert (label >= 0).all()
        for k, x in enumerate(eight):
            table = x.to_numpy()
            for at, row in zip(mine, label, strict=True):
                c = np.flatnonzero(step4[at])
                values[k, at, c] = table[row, pick[at, c]]
    noise = np.random.default_rng([BITCOIN_SEED, 77, 0]).random(step4.shape)
    top, low = np.zeros(step4.shape, bool), np.zeros(step4.shape, bool)
    for t in range(len(times)):
        u = step4[t]
        k = np.flatnonzero(u)
        if len(k) < 20:
            continue
        y = rank_row(mix[t], u)[k].astype(float) + 1e-5 * (noise[t, k] - 0.5)
        v = np.nan_to_num(rank_row(vol[t], u)[k])
        a = np.column_stack(
            [
                np.ones(len(k)),
                v,
                v * v,
                np.nan_to_num(rank_row(beta[t], u)[k]),
                *(np.nan_to_num(rank_row(values[i, t], u)[k]) for i in range(8)),
            ]
        )
        left = (y - a @ np.linalg.lstsq(a, y, rcond=None)[0]).astype(np.float32)
        place = np.empty(len(k), int)
        place[np.argsort(left, kind="stable")] = np.arange(len(k))
        tile = place * 5 // len(k)
        if (tile == 4).sum() >= 5 and (tile == 0).sum() >= 5:
            top[t, k[tile == 4]], low[t, k[tile == 0]] = True, True
    return top, low


def main():
    j = joined()
    cfg = v2_settings.config()
    z = dict(np.load(SCRATCH / "read_picks.npz"))
    um = j.filled()
    s, score, theirs = picks_of_theirs(j, um, cfg)
    res = {
        "use_equal": bool(np.array_equal(s.use, z["use"])),
        "step4_equal": bool(np.array_equal(s.step4, z["step4"])),
    }
    res["perpetual_differs_on"] = int(((s.pick != z["pick"]) & z["use"]).sum())
    top, low = theirs["final"]
    res["decisions_with_other_picks"] = int(
        ((top != z["top"]) | (low != z["low"])).any(axis=1).sum()
    )
    both = z["step4"]
    res["largest_gap_of_the_final_score"] = float(
        np.abs(score["final"][both] - z["final"][both]).max()
    )
    # a different drawing of equal scores could only change a fifth where the scores at its edge
    # lie this close
    near = 0
    for t in range(len(both)):
        c = np.flatnonzero(both[t])
        x = np.sort(z["final"][t, c])
        n = len(c)
        edges = [int(np.searchsorted(np.arange(n) * 5 // n, k)) for k in (1, 4)]
        near += any(x[e] - x[e - 1] < 1e-5 for e in edges)
    res["decisions_where_the_drawing_could_decide"] = near
    print(json.dumps(res), flush=True)

    daily = pd.read_parquet(READ / "series" / "daily.parquet")
    daily = daily[daily["run"] == "main"]
    res["forms"] = {}
    for form in ("stakes", "at 10 bp", "stress", "cap", "dearer way"):
        mine = pd.read_parquet(SCRATCH / f"read_own_daily_{form.replace(' ', '_')}.parquet")
        b = daily[daily["form"] == form]
        b = b.set_index(pd.DatetimeIndex(b["date"]))["net"]
        a = mine["ret"].reindex(b.index)
        res["forms"][form] = {
            "days": len(b),
            "correlation": float(np.corrcoef(a, b)[0, 1]),
            "largest_daily_gap": float((a - b).abs().max()),
            "own_return": float(a.mean() * 365),
            "read_return": float(b.mean() * 365),
        }
        print(form, json.dumps(res["forms"][form]), flush=True)

    mine_top, mine_low = own_rest(z, Panels(j, um))
    t2, l2 = theirs["rest book"]
    res["rest_decisions_with_other_picks"] = int(
        ((t2 != mine_top) | (l2 != mine_low)).any(axis=1).sum()
    )
    res["rest_coin_places_that_differ"] = int((t2 != mine_top).sum() + (l2 != mine_low).sum())
    res["rest_coin_places"] = int(t2.sum() + l2.sum())
    np.savez_compressed(SCRATCH / "read_rest_picks.npz", **{**z, "top": mine_top, "low": mine_low})
    b = daily[daily["form"] == "rest book"]
    res["rest_read_return"] = float(b["net"].mean() * 365)
    print(json.dumps({k: v for k, v in res.items() if k.startswith("rest")}), flush=True)
    (SCRATCH / "read_compare.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
