"""Builds chart_effort.csv from the two views written by effort_audit.py.
Run: python effort_audit.py ; python effort_audit.py gitlog_numstat_all.txt ; python combine_effort.py
(gitlog_numstat*.txt come from: git log [--all] --since=2026-12-01 --no-merges --numstat --format='@@%h|%s')"""
import json, csv, pathlib
H = pathlib.Path(__file__).parent
a = json.load(open(H / "effort_detail_all_branches.json")); m = json.load(open(H / "effort_detail_main_only.json"))
ra = {r["area"]: r for r in a["rows"]}; rm = {r["area"]: r for r in m["rows"]}
n = a["n_commits_nonmerge"]
rows = [dict(area=k, commits=ra[k]["commits"], share=round(ra[k]["commits"] / n, 3),
             commits_main_only=rm[k]["commits"], share_main_only=rm[k]["share"],
             handwritten_lines_main_only=rm[k]["lines_added"],
             line_share_main_only_excl_generated=rm[k]["line_share_excl_generated"]) for k in ra]
with open(H / "chart_effort.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
