# ruff: noqa: B905, E501, E702, E731, E741, I001
"""Line by line against the first version's result tables (run after own figures were saved)."""
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RES = HERE.parents[4] / "docs/research/next-level/results/ml_setting_persistence"
FAM = {"the one-month setting": "one month"}


def mine(v, row):
    x = v["single" if row["costs"] == "cost once" else "double"]
    g, w = row["group"], row["what"]
    if g == "measures":
        return x[w]
    if g in ("D without", "F without"):
        return x[f"{g} {FAM.get(w, w)}"]
    if g.startswith("1 ") and w == "average minus mean single":
        return x["smoothing"]
    if g == "5 long-only":
        return x["long_only"][w]
    if g == "unit":
        u = x["units"][w]
        return {"est": u["D"], "unit_years": u["years"]}
    return None


for name in ("primary", "weekend_after"):
    v = json.loads((HERE / f"figures_{name}.json").read_text())
    n, worst, worst_se, out, skipped = 0, {}, 0.0, [], set()
    for row in csv.DictReader(open(RES / "figures.csv")):
        m = mine(v, row)
        if m is None:
            skipped.add(f"{row['group']}: {row['what']}")
            continue
        n += 1
        d = abs(m["est"] - float(row["value"]))
        ds = abs(m["se"] - float(row["se"])) if "se" in m else 0.0
        dn = m["unit_years"] - float(row["unit_years"])
        g = row["group"]
        worst[g] = max(worst.get(g, 0), d)
        worst_se = max(worst_se, ds)
        if d > 0.001 or ds > 0.001 or dn:
            out.append((row["costs"], g, row["what"], float(row["value"]), round(m["est"], 5), round(ds, 4), dn))
    print("=====", name, "lines", n, "worst", {k: float(f"{x:.2g}") for k, x in worst.items()}, "worst se", float(f"{worst_se:.2g}"))
    print("  lines off by > 0.001:", len(out))
    for o in out[:60]:
        print("   ", o)
    x = v["single"]
    for row in csv.DictReader(open(RES / "units.csv")):
        u = x["units"][row["unit"]]
        choice_t = u["turn_choice"] * 12
        bad = (int(row["choices"]) != u["years"] or int(row["changes"]) != x["changes"][row["unit"]]["changes"]
               or int(row["choice_from"]) != u["first_year"] or int(row["history_from"]) != int(u["history_from"][:4]))
        t = (float(row["turnover_choice"]), round(choice_t * 0.1 / float(row["volatility_choice"]), 5),
             float(row["turnover_average"]), round(u["turn_average"] * 12 * 0.1 / float(row["volatility_average"]), 5))
        if bad or abs(t[0] - t[1]) > 0.01 or abs(t[2] - t[3]) > 0.01:
            print("  unit", row["unit"], "hist", row["history_from"], u["history_from"], "choices", row["choices"], u["years"],
                  "changes", row["changes"], x["changes"][row["unit"]]["changes"], "turnover", t)
    worst_a = 0
    for row in csv.DictReader(open(RES / "agreement.csv")):
        tag = "single" if row["costs"] == "cost once" else "double"
        k, dist = row["distance"].split(", ")
        key = dist.replace(" years apart", "")
        a = v[tag]["agreement"][k.replace(" ", "_")][key]
        dd = (abs(a["by_unit_years"] - float(row["agreement"])), abs(a["pooled_pairs"] - float(row["agreement"])))
        if tag == "single":
            print(f"  agreement {row['distance']:40s} first {float(row['agreement']):+.5f} by unit-years {a['by_unit_years']:+.5f} pooled {a['pooled_pairs']:+.5f}")
    res = json.loads((RES / "result.json").read_text())
    for tag, key in (("single", "cost once"), ("double", "cost twice")):
        print("  SR avg", tag, "first", res[key]["verdict"]["sharpe_of_the_average"], "mine", v[tag]["sharpe_average"])
    print("  skipped:", sorted(skipped))
