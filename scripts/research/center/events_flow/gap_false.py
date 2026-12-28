# ruff: noqa: E501
"""Many made-up markets: how often the program finds something where nothing is, and what it makes of each planted fault. No real price.

python gap_false.py <cell> <number of markets> [first seed]     writes one row a market to $QUANTDESK_STORE/nl_results/center/ef_gap_auction/made/<cell>.csv
python gap_false.py table                                       the table of all cells"""

import sys
import time
from concurrent.futures import ProcessPoolExecutor

import gap_common as g
import gap_controls as gc
import gap_made as md
import gap_prints as pr
import gap_stats as st
import numpy as np
import pandas as pd

CELLS = {
    "no effect": {},
    "gain equal to the cost": {"edge": "cost"},
    "10 bp": {"edge": 10.},
    "13.5 bp": {"edge": 13.5},
    "false NYSE 5%, busy minute": {"false_nyse": .05},
    "false NYSE 5%, thin minute": {"false_nyse": .05, "thin": True},
    "false NYSE 5%, thin minute, gain equal to the cost": {"false_nyse": .05, "thin": True, "edge": "cost"},
    "false Nasdaq 5%": {"false_nasdaq": .05},
    "false Nasdaq 20%": {"false_nasdaq": .20},
    "market falls after gaps": {"fall_after_gaps": .8},
    "market falls after gaps, order stocks swing 1.28 times": {"fall_after_gaps": .8, "swing": 1.28},
}


def one(job) -> dict:
    cell, seed = job
    kw = CELLS[cell]
    x = md.market(seed, **kw)
    t = gc.test(x)
    j = gc.judge(t)
    b = j["legs"]["both legs"]
    n = len(t["days"])
    every = t["every"][t["every"]["lead"].notna()]
    r = {"cell": cell, "seed": seed, "verdict": j["verdict"], "lead": b["before cost"]["mean"], "net": b["net"]["mean"], "error": b["net"]["error"], "p": b["net"]["p"],
         "long": j["legs"]["long"]["before cost"]["mean"], "short": j["legs"]["short"]["before cost"]["mean"], "without repairs": st.mean(every, "lead", n),
         "without gap days": st.mean(t["cases"], "lead", n, ~t["cases"].whole), "account": j["account"]["return a year"], "drop": j["cross"]["drop"], "cross false": j["cross"]["false"], "nyse false": j["nyse"]["false"],
         "orders": len(t["orders"]) / n * 252, "filled": len(t["cases"].drop_duplicates(["di", "xi"])) / n * 252, **{f"met {k}": v for k, v in j["conditions"]["met"].items()}}
    if kw.get("false_nyse"):
        q = t["x"].iloc[t["orders"].xi.to_numpy(int)]
        q = q[(q.lex.astype(str) == "NYSE").to_numpy()]
        for rule in ("or", "and", "largest"):
            bad = ~pr.sound(q, rule)
            r[f"unsound, {rule}"] = float(bad.mean())
            r[f"found, {rule}"] = float(bad[q.was_false].mean())
            r[f"lead, {rule}"] = r["lead"] if rule == g.BLD["prints"]["sound_rule"] else st.mean(gc.test(x, rule=rule)["cases"], "lead", n)
    if kw.get("false_nyse") or kw.get("false_nasdaq"):              # the same market without the false prints
        same = {k: v for k, v in kw.items() if not k.startswith("false") and k != "thin"}
        r["lead, true prices"] = st.mean(gc.test(md.market(seed, **same))["cases"], "lead", n)
    return r


def share(v) -> str:
    v = np.asarray(v, float)
    m = v.mean()
    return f"{m:.1%} (error {np.sqrt(m * (1 - m) / len(v)):.1%})" if v.any() else f"none of {len(v)} (95%: under {3 / len(v):.1%})"


def table(folder) -> str:
    out = []
    for cell in CELLS:
        f = folder / f"{name(cell)}.csv"
        if not f.exists():
            continue
        d = pd.read_csv(f)
        v = d.verdict.str.split(" \\(").str[0]

        def m(c, d=d):
            return f"{d[c].mean():.1f} (error {d[c].std() / np.sqrt(len(d)):.1f})"

        s = f"{cell}: {len(d)} markets; lead before cost {m('lead')}, long {d.long.mean():.1f}, short {d.short.mean():.1f}, without repairs {m('without repairs')}, net {m('net')}; error stated {d.error.mean():.2f}, spread over the markets {d.net.std():.2f}; " \
            f"p at most 0.05 with a gain {share((d.p <= .05) & (d.net > 0))}; WORTH A READ {share(v == 'WORTH A READ')}; verdicts {(v.value_counts(normalize=True) * 100).round(1).to_dict()}; FALSE PRICE by the cross {share(d['cross false'])}, by the NYSE rule {share(d['nyse false'])}; drop to the cross {m('drop')}; " \
            f"without gap days {m('without gap days')}; account {d.account.mean():.1%} a year; met " + ", ".join(f"{k}: {d[f'met {k}'].mean():.0%}" for k in range(1, 6))
        for c in [c for c in d if c.startswith(("unsound", "found"))]:
            s += f"; {c} {d[c].mean():.1%}"
        if "lead, true prices" in d:
            for c in ["without repairs", *[c for c in d if c.startswith("lead, ") and c != "lead, true prices"]]:
                e = d[c] - d["lead, true prices"]
                s += f"; {c} less the same market with true prices {e.mean():.1f} (error {e.std() / np.sqrt(len(e)):.1f})"
        out.append(s)
    return "\n\n".join(out)


def name(cell):
    return cell.replace(" ", "_").replace(",", "").replace("%", "")


def main(argv):
    folder = g.out() / "made"
    folder.mkdir(exist_ok=True)
    if argv[0] == "table":
        print(table(folder))
        return
    cell, n, first = argv[0], int(argv[1]), int(argv[2]) if len(argv) > 2 else 1000
    t = time.time()
    with ProcessPoolExecutor(2) as ex:
        r = pd.DataFrame(ex.map(one, [(cell, s) for s in range(first, first + n)]))
    f = folder / f"{name(cell)}.csv"
    if f.exists() and first != 1000:
        r = pd.concat([pd.read_csv(f), r]).drop_duplicates("seed", keep="last")
    r.to_csv(f, index=False)
    print(cell, len(r), "markets, seconds", round(time.time() - t))


if __name__ == "__main__":
    main(sys.argv[1:])
