# ruff: noqa: E501
"""models-r02, the skeptic on the read of ml_coin_week_rank_v2: rebuilds the books of the read with the frozen functions and keeps
them in a scratch folder, so that the later scripts can look inside. The same forms as the frozen plan, no other. Reads the store,
writes nothing there and no row anywhere.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python .../r02_read_build.py <scratch folder> read|check
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

for k in ("week_rank", "week_rank_v2"):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / k))
import v2_settings as v2  # noqa: E402
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import v2_books as vb  # noqa: E402
import v2_engine as ve  # noqa: E402
import v2_read as vr2  # noqa: E402
import v2_run as vr  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_figures as wf  # noqa: E402
import wr_inputs as wi  # noqa: E402

KEEP = ("times", "names", "use", "step4", "pick", "cls", "volume")


def keeper(out):
    out.mkdir(parents=True, exist_ok=True)

    def keep(name, x):
        with (out / f"{name}.pkl").open("wb") as f:
            pickle.dump(x, f)
        print("kept", name, "{:.1f} GB, most {:.1f}".format(*st.memory()), flush=True)
    return keep


def steps_of(s):
    return {k: getattr(s, k) for k in KEEP} | {"vol": s.grid.vol, "beta": s.grid.beta}


def spot_of(j, names):
    """Closes on spot of the coins of the forecast file, hours x coins, last close carried."""
    at = pd.Series(np.arange(len(j.coins["spot"])), j.coins["spot"]["coin"])[names].to_numpy()
    return j.get("spot", "close", at).T


def read(keep):
    cfg, p = v2.config(), vr2.place()
    vr2.the_forecasts(p)
    j = vt.load(p.folder / "tables", p.split - vb.RUN_UP)
    um = j.filled()
    s = vb.steps(j, um, p.forecasts)
    m = vb.market(j, um, p.split - vt.DAY + vt.HOUR)
    score = vb.scores(j, um, s, cfg)
    a = int(j.times.searchsorted(m.times[0]))
    keep("market", m)
    keep("coins", j.coins)
    keep("spot", {"close": spot_of(j, s.names)[a:], "names": s.names})
    keep("quote", um["quote"].T[a:])
    f, e = wf.week_later(__import__("dataclasses").replace(s, pick=vb.in_world(s.pick, vt.kept(j, s.names)[1], len(j.coins["um"]))))
    keep("steps", steps_of(s) | {"f": f, "eb": e, "score": score, "models": s.rank["yearly"]})
    keep("mean_coin", wf.mean_coin(s, m, pd.date_range("2025-01-01", "2026-11-30")))
    for form in ("stakes", "rest book", "known part"):
        o = vb.orders(s, score.get(form, score["final"]), m, cfg)
        b = ve.run(m, o, vr.rules(cfg, form))
        keep(form, {"book": b, "orders": o})


def check(keep):
    cfg = v2.config()
    um = wi.filled(cfg["first"])
    s = wi.steps(cfg["first"], um)
    m = wi.market(um, pd.Timestamp("2021-12-31 01:00"))
    final = s.score(s.mix("yearly"))
    o = wi.orders(s, *wi.fifths(final, s.step4, cfg["first"]), m, cfg["first"]["hours"])
    keep("market", m)
    keep("coins", {"um": wi.coins("um"), "spot": wi.coins("spot")})
    f, e = wf.week_later(s)
    keep("steps", steps_of(s) | {"f": f, "eb": e, "score": {"final": final}, "models": s.rank["yearly"]})
    keep("mean_coin", wf.mean_coin(s, m, pd.date_range("2022-01-01", "2024-12-31")))
    keep("stakes", {"book": ve.run(m, o, vr.rules(cfg, "stakes")), "orders": o})


if __name__ == "__main__":
    st.quiet()
    {"read": read, "check": check}[sys.argv[2]](keeper(Path(sys.argv[1]) / sys.argv[2]))
