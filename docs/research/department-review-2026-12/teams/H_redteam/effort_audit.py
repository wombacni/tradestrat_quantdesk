"""Effort audit: classify every non-merge commit since 2026-12-01 by area.

Input: gitlog_numstat.txt (git log --since=2026-12-01 --no-merges --numstat --format='@@%h|%s').
Each FILE is mapped to an area; generated output (history/snapshots, history/research,
site/data, history/metrics, intraday bars) is counted apart and excluded from hand-written lines.
Each COMMIT is assigned to the area with the most hand-written added lines in it (commits with
only generated files -> 'generated').
Outputs: chart_effort.csv, effort_detail.json
"""
import csv, json, re, collections, pathlib, sys

HERE = pathlib.Path(__file__).parent
A, B, C, D, G = "a_infra_data_dashboard", "b_method_corrections", "c_testing_ideas", "d_paper_trading", "generated_output"


def area(p: str) -> str:
    if p.startswith(("history/snapshots", "history/research", "history/metrics", "history/data_quality",
                     "history/intraday", "site/data", "history/lab_log", "history/market")):
        return G
    if p.startswith("history/paper") or "paper" in p.split("/")[-1].lower() or p.startswith("docs/PAPER"):
        return D
    if p.startswith(("scripts/nl/", "scripts/tech/", "scripts/pairs/", "scripts/restart/")):
        sub = p.split("/")[2]
        if sub.startswith("tests_") or sub.startswith("finish") or sub == "report":
            return C
        if sub.startswith("reimpl") or sub in ("audit", "bench", "t2_checks"):
            return B
        if sub in ("data", "t2_data_check"):
            return A
        return C
    if p.startswith("docs/research/next-level/"):
        sub = p.split("/")[3]
        if sub in ("PROTOCOL.md", "corrections.md", "audit", "bench", "registry.csv", "locked_reads.csv"):
            return B
        if sub == "data":
            return A
        return C  # ideas, prereg, results
    if p.startswith("docs/research/"):
        if "realism" in p or "live-candidates" in p:
            return B
        return C
    if p.startswith("scripts/corrections") or p.startswith("tests/test_corrections"):
        return B
    name = p.split("/")[-1]
    if p.startswith("quantdesk/") or p.startswith("tests/") or p.startswith("scripts/"):
        if re.search(r"validation|evidence|lab|tearsheet|report|realism|normalize_snapshots|cache_identity|site_records|price_corrections|ticker_changes|engine|backtest|metrics", name):
            return B
        if re.search(r"strateg|research|swing|vix|portfolio|signals|meanrev|momentum|opening|orb|pairs|pullback|qullamaggie|sector_relative|universes", p):
            return C
        return A  # feeds, providers, store, fetch, data, market, pipeline, bundle, refdata, universe, world, clock, changelog, stamp
    if p.startswith("config/"):
        if "research" in p or "strategies" in p:
            return C
        if "price_corrections" in p or "ticker_changes" in p:
            return B
        return A
    if p.startswith("docs/"):
        if name in ("RESULTS.md",):
            return B
        if name in ("STRATEGIES.md",):
            return C
        return A  # PLAN, DASHBOARD, DATA, DATA_LAYER, MARKET, WORKPLAN, handoff
    return A  # site/, .github/, README, CHANGELOG, pyproject, design


SQUASH = {"9d28c01", "4dd87b9"} if len(sys.argv) > 1 else set()  # all-branch view: drop the squash copies on main
SUFFIX = "_all_branches" if len(sys.argv) > 1 else "_main_only"
commits = []
cur = None
for line in (HERE / (sys.argv[1] if len(sys.argv) > 1 else "gitlog_numstat.txt")).read_text().splitlines():
    if line.startswith("@@"):
        h, s = line[2:].split("|", 1)
        cur = {"hash": h, "subject": s, "lines": collections.Counter(), "files": collections.Counter()}
        if h not in SQUASH:
            commits.append(cur)
    elif line.strip():
        parts = line.split("\t")
        if len(parts) != 3:
            continue
        add = 0 if parts[0] == "-" else int(parts[0])
        a = area(parts[2])
        cur["lines"][a] += add
        cur["files"][a] += 1

n_commits = collections.Counter()
lines = collections.Counter()
files = collections.Counter()
for c in commits:
    hand = {k: v for k, v in c["lines"].items() if k != G}
    if hand and sum(hand.values()) > 0:
        dom = max(hand, key=hand.get)
    elif c["files"]:
        dom = max(c["files"], key=c["files"].get)
    else:
        dom = A
    if c["subject"].startswith("data: "):
        dom = G  # scheduled CI data commits
    c["area"] = dom
    c["substantive"] = sum(hand.values()) >= 20 and dom != G
    n_commits[dom] += 1
    lines.update(c["lines"])
    files.update(c["files"])

hand_total = sum(v for k, v in lines.items() if k != G)
commit_total_hand = sum(v for k, v in n_commits.items() if k != G)
rows = []
for k in (A, B, C, D, G):
    rows.append({
        "area": k,
        "commits": n_commits[k],
        "share": round(n_commits[k] / len(commits), 3),
        "commit_share_excl_generated": "" if k == G else round(n_commits[k] / commit_total_hand, 3),
        "commits_ge20_lines": sum(1 for c in commits if c["area"] == k and c.get("substantive")),
        "lines_added": lines[k],
        "line_share_excl_generated": "" if k == G else round(lines[k] / hand_total, 3),
        "files_touched": files[k],
    })
with open(HERE / f"chart_effort{SUFFIX}.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
json.dump({"n_commits_nonmerge": len(commits), "rows": rows,
           "commits": [{"hash": c["hash"], "area": c["area"], "subject": c["subject"], "lines": dict(c["lines"])} for c in commits]},
          open(HERE / f"effort_detail{SUFFIX}.json", "w"), indent=1)
for r in rows:
    print(r)
print("commits", len(commits), "hand lines", hand_total)
