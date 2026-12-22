"""Team H: small computations from project records (read-only).
1. Five largest Sharpe/IR moves in docs/research/next-level/corrections.md (table T:main).
2. Expected number of Tier A passes for the 12 ranked ideas of ideas/IDEAS.md, using the project's own
   power table (bench/VALIDATION.md 3.2, 'all cells equally good', 15 years) and the ideas' own priors.
3. Registry and programme counts.
All EXPLORATORY arithmetic on published records; no strategy is run, no price data are read.
"""
import re, json, csv, pathlib, subprocess
import numpy as np
P = pathlib.Path("<repo>")
out = {}

# 1 corrections
txt = (P / "docs/research/next-level/corrections.md").read_text()
tab = txt.split("<!-- T:main -->")[1].split("<!-- /T -->")[0]
moves = []
for line in tab.splitlines():
    c = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(c) < 10 or not c[0].startswith("`"):
        continue
    name = c[0].split("`")[1]
    m_old = re.match(r"([−\-]?\d+\.\d+)", c[1])
    m_new = re.search(r"\*\*([−\-]?\d+\.\d+)\*\*", c[2])
    if not (m_old and m_new):
        continue
    f = lambda s: float(s.replace("−", "-"))
    moves.append({"strategy": name, "before": f(m_old.group(1)), "after": f(m_new.group(1)),
                  "delta": round(f(m_new.group(1)) - f(m_old.group(1)), 2), "metric": "IR" if "(IR)" in c[1] else "SR"})
moves.sort(key=lambda r: -abs(r["delta"]))
out["corrections_top"] = moves[:8]
out["corrections_n_compared"] = len(moves)
out["corrections_n_abs_move_ge_0.2"] = sum(abs(m["delta"]) >= 0.2 for m in moves)
out["corrections_median_abs_move"] = float(np.median([abs(m["delta"]) for m in moves]))
out["corrections_n_down"] = sum(m["delta"] < 0 for m in moves)
out["corrections_n_up"] = sum(m["delta"] > 0 for m in moves)

# 2 expected Tier A count: priors from IDEAS.md ranking (prior real, prior net Sharpe), power from VALIDATION 3.2
power_sr = [0.0, 0.3, 0.5, 0.8, 1.0]
power_15y = [0.0, 0.021, 0.160, 0.588, 0.785]   # Tier A as amended, all cells equally good, 15 years
power_10y = [0.0, 0.010, 0.095, 0.426, 0.649]
ideas = {  # id: (prior real net, prior net Sharpe) as printed in IDEAS.md section 1
    "tsy_eom": (0.65, 0.40), "xa_trend": (0.55, 0.40), "multi_premium": (0.55, 0.50), "rb_core": (0.50, 0.45),
    "muni_cef_january": (0.65, 0.40), "ind_trend": (0.45, 0.40), "stockbond_flow": (0.35, 0.15),
    "mom_div": (0.40, 0.50), "xs_premia": (0.35, 0.15), "crypto_trend": (0.45, 0.50),
    "eq_composite": (0.30, 0.05), "loser_eom": (0.25, 0.15)}
for label, pw in (("15y", power_15y), ("10y", power_10y)):
    ps = {k: p * float(np.interp(s, power_sr, pw)) for k, (p, s) in ideas.items()}
    out[f"expected_tierA_12ideas_{label}"] = round(sum(ps.values()), 3)
    out[f"p_zero_tierA_12ideas_{label}"] = round(float(np.prod([1 - v for v in ps.values()])), 3)
# NOTE: this is an UPPER bound: the prior Sharpe of most ideas is premium/beta, the 'gain' over the static
# alternative is stated as +0.03 to +0.10 in IDEAS.md, and VALIDATION.md says real chances are lower.

# scenario for the next 6 months, same space (judgement inputs, stated in REPORT.md)
def p_any(n, p_real, p_pass_real, p_fp):
    per = p_real * p_pass_real + (1 - p_real) * p_fp
    return per, 1 - (1 - per) ** n
out["optionA_scenarios"] = {}
for name, (n, pr, pp, fp) in {"central": (25, 0.15, 0.03, 0.0013), "generous": (25, 0.25, 0.08, 0.0013), "harsh": (25, 0.10, 0.015, 0.0013)}.items():
    per, pa = p_any(n, pr, pp, fp)
    out["optionA_scenarios"][name] = {"n_ideas": n, "p_real": pr, "p_pass_given_real": pp, "p_false_pass": fp,
                                      "p_per_idea": round(per, 4), "p_any_6m": round(pa, 3),
                                      "share_of_passes_false": round((1 - pr) * fp / per, 2)}

# 3 registry
rows = list(csv.DictReader(open(P / "docs/research/next-level/registry.csv")))
out["registry_rows"] = len(rows)
import collections
out["registry_by_purpose"] = dict(collections.Counter(r["purpose"] for r in rows))
out["registry_candidates"] = len(set(r["candidate"] for r in rows))
out["locked_reads_rows"] = sum(1 for _ in open(P / "docs/research/next-level/locked_reads.csv")) - 1
cl = (P / "docs/research/next-level/prereg/CLARIFICATIONS.md").read_text()
out["clarification_rulings_max_C"] = max(int(x) for x in re.findall(r"\bC(\d+)\b", cl))
pr = (P / "docs/research/next-level/PROTOCOL.md").read_text()
out["protocol_amendments"] = len(set(re.findall(r"\*\*A(\d+)", pr)))
# per-idea code volume in scripts/nl
def loc(d):
    return sum(len(f.read_text(errors="ignore").splitlines()) for f in d.rglob("*.py"))
nl = P / "scripts/nl"
t = {d.name: loc(d) for d in nl.iterdir() if d.is_dir()}
out["loc_tests_per_idea_mean"] = round(np.mean([v for k, v in t.items() if k.startswith("tests_")]))
out["loc_reimpl_per_idea_mean"] = round(np.mean([v for k, v in t.items() if k.startswith("reimpl_")]))
out["loc_bench"] = t.get("bench"); out["loc_audit"] = t.get("audit"); out["loc_data"] = t.get("data")
out["loc_corrections"] = loc(P / "scripts/corrections")
json.dump(out, open(pathlib.Path(__file__).parent / "analysis.json", "w"), indent=1)
print(json.dumps(out, indent=1))
