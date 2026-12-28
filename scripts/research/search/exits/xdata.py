# ruff: noqa: E501
"""Panels of the area `exits`, cut at 2021-12-31, written to the scratch folder. python xdata.py"""

import os
import sys
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "2")
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
for p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    sys.path.insert(0, str(p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

CUT = pd.Timestamp("2021-12-31")
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/exits")


def save(tag, close, open_, high, low, member, pay, suspect=None):
    assert close.index[-1] <= CUT
    bad = np.zeros(close.shape, bool) if suspect is None else suspect.to_numpy(bool)
    np.savez_compressed(OUT / f"{tag}.npz", days=close.index.to_numpy(), names=np.array(close.columns, dtype=str), close=close.to_numpy(float),
                        open=open_.to_numpy(float), high=high.to_numpy(float), low=low.to_numpy(float), member=member.to_numpy(bool), pay=pay.to_numpy(float), suspect=bad)
    print(tag, close.shape, close.index[0].date(), close.index[-1].date())


def big():
    from tests_reruns_wave1 import data, run

    from quantdesk import store

    src = data.load_sources(end=str(CUT.date()))
    assert src.panel.close.index[-1] <= CUT
    for rid, tag in (("mom_rot_ndx100_d1", "ndx"), ("mom_rot_sp500_d1", "sp")):
        got = run.load_inputs(rid, src, end=str(CUT.date()))
        mix = run.combine(rid, got, src)
        new, names = mix["new"], mix["names"]
        member = new["extra"]["member"]
        close = new["prices"][member.columns]
        pay, _ = data.delistings(new, names, src, "by_reason_v1", 0.0)
        pay = pd.Series({c: pay.get(c, 0.0) for c in close.columns})
        bars = store.read_daily([c for c in close.columns if c not in names], fields=("open", "high", "low"))
        parts = {}
        for f in ("open", "high", "low"):
            up = pd.DataFrame({c: src_fields[f][k] for c, k in names.items()})
            parts[f] = pd.concat([bars[f], up], axis=1).reindex(index=close.index, columns=close.columns)
        save(tag, close, parts["open"], parts["high"], parts["low"], member, pay)
        cov = pd.DataFrame({"members": count(src.raw[run.RERUNS[rid]["index"]], close.index), "priced": (member & close.notna()).sum(axis=1)})
        print((cov.groupby(cov.index.year).mean().assign(share=lambda d: d.priced / d.members)).loc[2005:].round(3).to_string())
        print({k: v for k, v in mix["coverage"].items() if k in ("unpriced_member_days", "names_added", "left_out")})


def count(raw, days):
    out = np.zeros(len(days))
    for r in raw.itertuples():
        out += (days >= r.start) & (np.asarray(days < r.end) if pd.notna(r.end) else True)
    return pd.Series(out, days)


def small():
    from quantdesk import us_panel

    for tag, uni in (("s400", ["sp400"]), ("s600", ["sp600"]), ("all", ["sp400", "sp600", "r1000", "r2000"])):
        p = us_panel.load(uni, start="2016-01-04", end=str(CUT.date()), lookback=0, fields=["open", "high", "low"], verify=tag == "s400")
        dv = p.dollar_volume.rolling(63, min_periods=40).median()
        ok = p.member & (p.price >= 5) & (dv >= 3e6) & ~p.suspect.astype(bool)
        pay = pd.Series(p.delisting("by_reason_v1")).reindex(p.close.columns).fillna(0.0)
        save(tag, p.close, p.more["open"], p.more["high"], p.more["low"], ok, pay, p.suspect.astype(bool))


if __name__ == "__main__":
    from quantdesk import us_panel as _u

    _p = _u.load(["sp400", "sp600", "r1000", "r2000"], start="2016-01-04", end=str(CUT.date()), lookback=0, fields=["open", "high", "low"])
    src_fields = _p.more
    big()
    del _p
    small()
