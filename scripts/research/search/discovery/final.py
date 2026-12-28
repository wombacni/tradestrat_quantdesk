# ruff: noqa: E501
"""Stage 3, FINAL: opened once, for the rules written in rules.yaml, and for nothing else.

    python final.py            (needs rules.yaml, codes_final; refuses a second run)
"""

import json
import sys

import pandas as pd
import yaml
from book import Books, by_list, summary
from confirm import code_of
from dlib import FINAL, HERE, LEVELS, OUT, TOP, Judge, log
from work import stage

rules = yaml.safe_load((HERE / "rules.yaml").read_text())["rules"]
assert 1 <= len(rules) <= 5
done = OUT / "final_opened"
if done.exists():
    sys.exit("the final period has been opened already")
p, folder, _ = stage("final")
j, books = Judge(p, FINAL), Books(p, FINAL)
done.write_text("opened\n")
out = []
for r in rules:
    q = dict(kind=r["kind"], name=r["name"], end=json.dumps(r["parts"]) if r["kind"] == "pair" else r.get("end", "top"), h=r["h"])
    code = code_of(p, folder, q, "final")
    s = j.stat(j.cohorts((code >= TOP) & (code < LEVELS), r["h"])[0])
    b = summary(books.run(code, 4))
    lists = by_list(books, code)
    out.append({**q, "id": r["id"], "f_mean": s["mean"], "f_t": s["t"], "f_p": s["p"], **b, "lists": lists})
    log([dict(idea="F1", variant=f"{r['id']} {r['name']} ({r['h']})", period="2020-07 to 2021-12", kind="final, opened once",
              figure=f"{s['mean']:+.1f} bp (t {s['t']:.2f}, p {s['p']:.3f}); book a year before cost {b['gross']:+.1%}, after {b['net']:+.1%} (t {b['t']:.2f}), double {b['double']:+.1%}; without best month {b['without_best']:+.1%}; turnover {b['turn']:.1f}; return {b['ret']:.1%} against {b['ret_same']:.1%}; loss {b['loss']:.0%} against {b['loss_same']:.0%}; beta {b['beta']:.2f}, alpha {b['alpha']:+.1%} (t {b['alpha_t']:.2f}); lists {lists}")])
    print(r["id"], r["name"], {k: (round(v, 4) if isinstance(v, float) else v) for k, v in out[-1].items() if k not in ("months", "end")})
pd.DataFrame(out).to_pickle(OUT / "final.pkl")
