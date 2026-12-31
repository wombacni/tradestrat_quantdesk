# ruff: noqa: B023, B905, C408, E402, E501, E731, UP031
"""models-r09, count only: the cases of the parts that come from the two chart maps, 2017 to 2021.
Uses the old programs' own signal functions; no later price is joined to a signal and no outcome function is called.
Writes store/nl_results/center/ml_small_occasions/cases_maps.parquet (not for git)."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
for p in (ROOT / "scripts/nl/data", ROOT / "scripts/nl", ROOT):
    sys.path.insert(0, str(p))
from tests_chart_patterns import data as cd
from tests_chart_patterns import levels, patterns
from tests_x_rs_short_map import data as sister
from tests_x_rs_short_map import measures as ms
from tests_x_rs_short_map.evaluate import event_rows

OUT = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_small_occasions"
END = "2021-12-31"


def rows(part, mask, side, hold, days, names):
    t, i = np.nonzero(mask)
    ok = t + 1 + hold < len(days)                           # entry at the close of t+1, exit inside the file
    t, i = t[ok], i[ok]
    return pd.DataFrame({"part": part, "signal": days[t], "label": np.array(names)[i], "side": side, "entry": days[t + 1], "exit": days[t + 1 + hold]})


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    got = cd.fetch(None, END)
    m = cd.half_hours(END)
    p = sister.from_panel(got["prices"], got["extra"], m)
    days, names, out = p.days, p.names, []
    # map of one to four weeks: first of the groups of masters-r08
    b, first = ms.base(p), event_rows(p)
    on = np.zeros(p.eligible.shape, bool)
    on[first] = True
    l10, l21 = ms.lines(p, 10), ms.lines(p, 21)
    yes, no = ms.marks(ms.blocks(p, b, l10)["traded"], "traded", l10.leader)
    out += [rows("B_traded", yes & on, -1, 5, days, names), rows("B_traded", no & on, 1, 5, days, names)]
    out += [rows("A3_sectors", l21.strong & p.eligible & on, -1, 10, days, names), rows("A3_sectors", l21.weak & p.eligible & on, 1, 10, days, names)]
    del b
    # chart patterns: events as the study counts them (eligible, development days, ten sessions of silence)
    bars = cd.bars_of(p, got["extra"], m)
    use = p.eligible
    z, vol = levels.zones(bars, use), levels.profile(bars, use)
    hits = patterns.shapes(bars) | levels.signals(bars, z, vol)
    dev = use.copy()
    dev[: int(days.searchsorted(np.datetime64("2017-01-03")))] = False
    for key, part, side, hold in (("break", "V_break", -1, 5), ("round_surge", "V_round", -1, 5), ("triangle", "R1_triangle", -1, 21), ("air_above", "V_air", 1, 10)):
        out.append(rows(part, patterns.cooled(hits[key] & dev), side, hold, days, names))
    x = pd.concat(out, ignore_index=True)
    x["moment"] = "close"
    x.to_parquet(OUT / "cases_maps.parquet", index=False)
    print(x.groupby(["part", "side", x.signal.dt.year]).size().unstack().to_string())


if __name__ == "__main__":
    main()
