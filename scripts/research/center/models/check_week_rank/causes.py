"""Gaps to the run, one cause at a time. Written after the run's figures were opened:
diagnostics, no own figure."""

import json

import crypto_signals as cs
import forms
import numpy as np
import pandas as pd
import sister as s
from common import SCRATCH, STORE
from engine import Market, metrics, run
from select_coins import Data
from tests_crypto_models.features import ranks


def main():
    theirs = pd.read_parquet(STORE / "nl_results/center/ml_coin_week_rank/all_forms.parquet")
    data = Data()
    # 1. D: her z over the common coins instead of over her 60
    t = s.trees(SCRATCH / "panel_filled_0")
    common = np.load(SCRATCH / "common.npy")
    com = s.at_midnight(data, t, common.astype(float), common).eq(1.0)
    hers = cs.z(t["PR"].where(com))
    got = {}
    for tag, rate in (("daily", 1), ("half_way", 0.5)):
        x = s.her_book(t, hers, com & hers.notna(), rate, "2022-01-08", "2024-12-29")
        got[tag] = s.figures(x)["sharpe"]
        run_tag = "D daily" if tag == "daily" else "D half way"
        a, b = x.net.align(theirs[run_tag].dropna(), join="inner")
        print(
            run_tag,
            "z over common:",
            round(got[tag], 5),
            "largest day gap to run",
            float((a - b).abs().max()),
        )
    c = json.loads((SCRATCH / "sister.json").read_text())
    cm = (c["C daily"]["sharpe"] + c["C half_way"]["sharpe"]) / 2
    print(
        "C mean",
        round(cm, 5),
        "D mean",
        round(sum(got.values()) / 2, 5),
        "C - D",
        round(cm - sum(got.values()) / 2, 5),
    )

    # 2. rest and known: the 30-day median of her filter opened as well
    q = cs.load(SCRATCH / "panel_filled_0", "2024-12-31")["quote"]
    print("panel quote NaN share", float(q.isna().to_numpy().mean()))
    keep = dict(cs.U)
    update = cs.U.update

    def open_all(*a, **kw):
        update(*a, **kw)
        if kw.get("top") == 10**9:
            update(median_days=1, least_days=1)

    class Patched(dict):
        pass

    patched = Patched(keep)
    patched.update = lambda *a, **kw: (
        dict.update(patched, *a, **kw),
        kw.get("top") == 10**9 and dict.update(patched, median_days=1, least_days=1),
    )
    cs.U = patched
    S = forms.eight_signals(data)
    cs.U = keep
    mk = Market(data)
    for label, T in (("float64 signals (mine)", S), ("float32 signals", S.astype(np.float32))):
        r = [np.nan_to_num(ranks(T[i], data.step4)) for i in range(8)]
        rest = data.final(data.g["mix_yearly"], data.step4, r)
        known = data.final(
            np.where(data.step4, sum(x.astype(float) for x in r) / 8, np.nan), data.step4
        )
        for name, run_name, score in (
            ("17 rest", "rest book", rest),
            ("18 known", "known part", known),
        ):
            res = run(mk, data.fifths(score, data.step4))
            m = metrics(res["daily"])
            a_, b_ = res["daily"].net.align(theirs[run_name].dropna(), join="inner")
            print(
                label,
                name,
                round(m["ret"], 5),
                round(m["sharpe"], 5),
                round(m["loss"], 5),
                "2022-24",
                [round(m[f"sharpe_{y}"], 3) for y in (2022, 2023, 2024)],
                "largest day gap to run",
                float((a_ - b_).abs().max()),
            )
    for i, name in enumerate(("funding", "mom", "lowvol", "max", "crowd", "top", "oi", "flow")):
        x, y = ranks(S[i], data.step4), ranks(S[i].astype(np.float32), data.step4)
        d = np.abs(np.nan_to_num(x) - np.nan_to_num(y)) > 1e-6
        print(
            "  ranks that change with the precision:",
            name,
            round(float(d.sum() / data.step4.sum()), 4),
        )
    # 3. E: where the days differ
    e = pd.read_parquet(SCRATCH / "series_ladder.parquet")[("26 E", "net")]
    a, b = e.align(theirs["E"].dropna(), join="inner")
    d = (a - b).abs()
    print(
        "E days with a gap above 1e-6:",
        int((d > 1e-6).sum()),
        "of",
        len(d),
        [
            (str(i.date()), round(float(v), 5))
            for i, v in d.sort_values(ascending=False).head(4).items()
        ],
    )


if __name__ == "__main__":
    main()
