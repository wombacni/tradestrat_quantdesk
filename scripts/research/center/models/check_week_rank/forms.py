"""The book forms of the plan, each through the checker's engine. ``forms.py main`` runs the
named block."""

import json
import sys

import crypto_signals as cs
import numpy as np
import pandas as pd
from common import HOURS, SCRATCH
from engine import Market, metrics, run
from select_coins import Data
from tests_crypto_models.features import ranks


def single(picks, hour):
    return {t: v for t, v in picks.items() if t.hour == hour}


def largest_mask(data) -> np.ndarray:
    """Of step 4 the 60 with the highest median dollar volume in the 30 spans of 24 hours that
    end at h."""
    q = np.where(data.traded, np.nan_to_num(data.um["quote"]), 0.0).astype(float)
    c = np.cumsum(q, axis=1)
    day = c - np.pad(c, ((0, 0), (24, 0)))[:, : c.shape[1]]
    out = np.zeros(data.step4.shape, dtype=bool)
    for n, r in enumerate(data.row):
        js = np.flatnonzero(data.step4[n])
        med = np.median(day[data.chosen[n, js][:, None], r - 24 * np.arange(30)[None, :]], axis=1)
        out[n, js[np.argsort(-med, kind="stable")[:60]]] = True
    return out


def eight_signals(data) -> np.ndarray:
    """(8, decisions, spot coins): the sister's signals on the panel of each hour, her filter
    opened."""
    old = dict(cs.U)
    cs.U.update(top=10**9, least_usd_day=-1, least_days=0)
    out = np.full((8, *data.step4.shape), np.nan)
    names = data.g["um_names"]
    try:
        for h in HOURS:
            P = cs.load(SCRATCH / f"panel_filled_{h}", "2024-12-31")
            S = cs.signals(P)[0]
            col = P["close"].columns.get_indexer(names)
            idx = P["close"].index
            values = [S[k].to_numpy() for k in S]
            for n, when in enumerate(data.dec):
                if when.hour != h:
                    continue
                i = idx.get_loc(when.normalize())
                js = np.flatnonzero(data.step4[n])
                for s in range(8):
                    out[s, n, js] = values[s][i, col[data.chosen[n, js]]]
    finally:
        cs.U.update(old)
    return out


def main(block: str) -> None:
    data = Data()
    mk = Market(data)
    final = data.final(data.g["mix_yearly"])
    picks = data.fifths(final, data.step4)
    at00 = data.dec.hour == 0
    forms = {}
    if block == "main":
        forms = {
            "3 main": dict(picks=picks),
            "4 main 10bp": dict(picks=picks, fee_bp=10),
            "5 main 10bp 2hs": dict(picks=picks, fee_bp=10, hs_mult=2),
        }
        np.save(SCRATCH / "final.npy", final)
    elif block == "safe":
        forms = {
            "6 safe": dict(picks=picks, cap=True, forced=True, scale=True),
            "7 cap alone": dict(picks=picks, cap=True),
            "8 forced alone": dict(picks=picks, forced=True),
        }
    elif block == "rest":
        S = eight_signals(data)
        r = [np.nan_to_num(ranks(S[s], data.step4)) for s in range(8)]
        rest = data.final(data.g["mix_yearly"], data.step4, r)
        known_mix = np.where(data.step4, sum(x.astype(float) for x in r) / 8, np.nan)
        known = data.final(known_mix, data.step4)
        forms = {
            "17 rest": dict(picks=data.fifths(rest, data.step4)),
            "18 known": dict(picks=data.fifths(known, data.step4)),
        }
        np.save(SCRATCH / "rest_score.npy", rest)
    elif block == "hours":
        for n, h in enumerate(HOURS):
            forms[f"{10 + n} hour {h:02d}"] = dict(picks=single(picks, h), frac=1 / 7)
        forms["16 largest60"] = dict(picks=data.fifths(final, largest_mask(data)))
        forms["27 late 24h"] = dict(picks=picks, delay=24)
        forms["9 monthly"] = dict(picks=data.fifths(data.final(data.g["mix_monthly"]), data.step4))
        forms["28 trees M1"] = dict(picks=data.fifths(data.final(data.g["rank_m1"]), data.step4))
    elif block == "ladder":
        common = np.load(SCRATCH / "common.npy")
        forms["19 B"] = dict(picks=single(data.fifths(final, common), 0), frac=1 / 7)
        pr = np.load(SCRATCH / "trees_score.npy")
        mask = common & np.isfinite(pr) & at00[:, None]
        hers = data.final(np.where(mask, pr, np.nan), mask)
        forms["26 E"] = dict(picks=single(data.fifths(hers, mask), 0), frac=1 / 7)

    out, series = {}, {}
    for name, kw in forms.items():
        p = kw.pop("picks")
        res = run(mk, p, parts_of=name == "3 main", **kw)
        out[name] = metrics(res["daily"]) | res["extra"]
        series[name] = res["daily"]
        if name.startswith(("19", "26")) or name == "10 hour 00":
            out[name]["sharpe_to_29dec"] = metrics(res["daily"], b=pd.Timestamp("2024-12-29"))[
                "sharpe"
            ]
        if res["contrib"] is not None:
            res["contrib"].columns = data.g["um_names"]
            res["contrib"].to_parquet(SCRATCH / "contrib_main.parquet")
        show = {k: round(v, 4) if isinstance(v, float) else v for k, v in out[name].items()}
        print(name, json.dumps(show), flush=True)
    (SCRATCH / f"forms_{block}.json").write_text(json.dumps(out))
    pd.concat(series, axis=1).to_parquet(SCRATCH / f"series_{block}.parquet")


if __name__ == "__main__":
    main(sys.argv[1])
