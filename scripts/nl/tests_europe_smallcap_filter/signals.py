"""How much does a form hang on hairs? The same real small-company fund, 2010 to 2021, behind
signals that should say the same: two funds on one index, the published market, and the first
fund with a made-up reading error of 0.05% a day (200 times). Development only.
Writes ``signals.json``: python scripts/nl/tests_europe_smallcap_filter/signals.py"""

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tests_europe_smallcap_filter import claims, funds, rules  # noqa: E402
from tests_europe_smallcap_filter.develop import FORMS, UNIT  # noqa: E402


def main():
    r = funds.development()[0].pct_change(fill_method=None)
    base = funds.signal(r)
    pub = funds.published(funds.DEV_END)[["market", "cash"]]
    b = r[funds.CFG["fund"]].loc["2010":]
    c = r[funds.CFG["cash"]].reindex(b.index).fillna(0.0)

    def look(signal, form):
        e = rules.exposure(signal, form).reindex(b.index, method="ffill")
        return claims.measure(b, rules.book(b, c, e, UNIT), c, e)

    out = {}
    named = {
        "Xtrackers MSCI Europe": base,
        "iShares MSCI Europe": funds.signal(r, "EUNK.DE"),
        "published market": pub,
    }
    for form in FORMS:
        for name, s in named.items():
            m = look(s, form)
            out[f"{form} | {name}"] = {k: m[k] for k in ("growth", "loss", "share")}
        if form == "vote":  # seconds a run
            continue
        rng, rows = np.random.default_rng(5), []
        for _ in range(200):
            z = rng.normal(0, 0.0005, len(base) + 1)  # an error of the level, gone the next day
            s = base.assign(market=(1 + base["market"]) * (1 + z[1:]) / (1 + z[:-1]) - 1)
            m = look(s, form)
            rows.append((m["growth"], m["loss"]))
        q = np.quantile(np.array(rows), [0.05, 0.5, 0.95], axis=0)
        out[f"{form} | reading errors"] = {"growth": q[:, 0].tolist(), "loss": q[:, 1].tolist()}
    (HERE / "signals.json").write_text(json.dumps(out, indent=1) + "\n")
    for k, v in out.items():
        print(k, {a: np.round(x, 3).tolist() for a, x in v.items()})


if __name__ == "__main__":
    main()
