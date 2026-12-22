# ruff: noqa: E501
"""Append audit rows to the shared trial register (idempotent: a row already present is skipped).

usage: registry_add.py <json file with "registry_rows"> <basis note> [...more pairs]
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

REG = Path(__file__).resolve().parents[3] / "docs/research/next-level/registry.csv"


def add(rows, basis=""):
    with REG.open(newline="") as f:
        seen = {tuple(r[1:]) for r in csv.reader(f)}
    now, n = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"), 0
    with REG.open("a", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        for r in rows:
            p = r["params"] if isinstance(r["params"], str) else json.dumps(r["params"], sort_keys=True)
            s = r["result_sharpe"]
            row = ["1A", r["candidate"], r["hypothesis_id"], p, r["dataset"], r["period"], r["purpose"],
                   "" if s is None else f"{float(s):.4f}", f"[{basis}] {r.get('note', '')}".strip()]
            if tuple(row) not in seen:
                w.writerow([now, *row])
                seen.add(tuple(row))
                n += 1
    print("added", n)


if __name__ == "__main__":
    for path, basis in zip(sys.argv[1::2], sys.argv[2::2], strict=True):
        add(json.load(open(path))["registry_rows"], basis)
