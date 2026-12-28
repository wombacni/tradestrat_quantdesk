# ruff: noqa: E501
"""models-r02, the skeptic on the result: rebuilds pieces of the frozen run and keeps them in a scratch folder, so that the
later scripts can look inside. No other limit, fifth, horizon, coin or weight than the frozen plan has. Nothing after 2024.

    QUANTDESK_STORE=... python scripts/research_center.py run -- python .../r02_result_build.py <new scratch folder>
"""
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "week_rank"))
import wr_settings as st  # noqa: E402

if __name__ == "__main__":
    st.give_memory_back()
import crypto_signals as cs  # noqa: E402
import wr_engine as we  # noqa: E402
import wr_figures as wf  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_run as wr  # noqa: E402
import wr_sister as ws  # noqa: E402
from tests_crypto_models.features import ranks  # noqa: E402


def main(out):
    st.quiet()
    out.mkdir(parents=True, exist_ok=True)
    cfg = st.config()

    def keep(name, x):
        with (out / f"{name}.pkl").open("wb") as f:
            pickle.dump(x, f)
        print("kept", name, "{:.1f} GB, most {:.1f}".format(*st.memory()), flush=True)
    start = pd.Timestamp("2021-12-31 01:00")
    um = wi.unfilled()
    s = wi.steps(cfg, um)
    top, low = wi.fifths(s.score(s.mix("yearly")), s.step4, cfg)
    m = wi.market(um, start)
    o = wi.orders(s, top, low, m, [0])
    b = we.run(m, o, wr.rules(cfg, parts=7))
    keep("unfilled", {"book": b, "f": wf.week_later(s)[0], "top": top, "low": low, "pick": s.pick, "gains": we.gains_of_deals(m, b.deals)})
    del s, m, o, b, um

    um = wi.filled(cfg)
    s = wi.steps(cfg, um)
    m = wi.market(um, start)
    mix = s.mix("yearly")
    final = s.score(mix)
    f, e = wf.week_later(s)
    keep("steps", {"times": s.times, "rows": s.rows, "names": s.names, "use": s.use, "step4": s.step4, "pick": s.pick, "cls": s.cls,
                   "big": s.largest(60), "vol": s.grid.vol, "beta": s.grid.beta, "mix": mix, "final": final, "monthly": s.mix("monthly"), "f": f, "eb": e, "models": s.rank["yearly"]})
    keep("market", m)

    def run(score, use=None, r=None, at=cfg["hours"]):
        t_, l_ = wi.fifths(score, s.step4 if use is None else use, cfg)
        return we.run(m, wi.orders(s, t_, l_, m, at), r or wr.rules(cfg))
    keep("main", run(final))
    keep("at00", run(final, r=wr.rules(cfg, parts=7), at=[0]))
    for name, cap, closing in (("safe", True, True), ("cap", True, False), ("forced", False, True)):
        keep(name, run(final, r=wr.safe_rules(cfg, cap, closing)))

    panels = ws.Panels(um, out / "work")
    eight = ws.eight(panels, s, cfg["hours"])
    ranked = [ranks(x, s.step4) for x in eight.values()]
    rest = s.score(mix, s.step4, ranked)
    known = np.where(s.step4, np.mean([np.nan_to_num(x) for x in ranked], axis=0), np.nan)
    known = s.score(known, s.step4)
    keep("eight", {"names": list(eight), "ranked": ranked, "rest": rest, "known": known})
    keep("rest", run(rest))
    keep("known", run(known))
    p = panels.get(0)
    t = ws.trees(p, "2022-01", "2024-12")
    hers = ws.from_perpetuals(t["pred"], s)
    common = s.step4 & (ws.from_perpetuals(t["ok"].astype(float), s) > 0) & np.isfinite(hers)
    on_her = ws.onto_perpetuals(np.where(common, 1.0, np.nan), s, p["close"].index, p["close"].columns).notna()
    ours = ws.onto_perpetuals(mix, s, p["close"].index, p["close"].columns)
    two = {}
    for name, score in (("C", ours), ("D", t["pred"])):
        z = cs.z(score.where(on_her)).loc["2022-01-01":]
        ok = (on_her & score.notna()).loc["2022-01-01":]
        two[name] = cs.weights(z.where(ok), t["vol"].loc["2022-01-01":], t["beta"].loc["2022-01-01":], ok)
        for k, x in ws.her_way(score, on_her, t, p, "2022-01-01").items():
            two[name, k] = x
    keep("sister", {"trees": t, "hers": hers, "common": common, "weights": two, "returns": cs.returns(p), "panel": {k: p[k] for k in ("hs", "funding_held", "close")},
                    "score_e": s.score(hers, common)})
    b2, _ = ws.two_books(panels, um)
    keep("two_books", b2)
    panels.close()
    keep("mean_coin", wf.mean_coin(s, m, pd.date_range("2022-01-01", "2024-12-31")))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
