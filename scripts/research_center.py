"""The research center's desk tool: who works on what, was it done before, when to save.

The center is described in ``docs/research/center/README.md``; the head of research starts it with
``/research-center``. This script holds what must not depend on an agent's memory:

    P="python scripts/research_center.py"
    $P status                             rounds, ideas, signal, signs of life, disk
    $P search momentum residual           everything tested, listed or proposed on these words
    $P next                               which departments may start now
    $P start momentum                     open the department's next round
    $P stage momentum-r01 testing         move a round on
    $P close momentum-r01 useful_negative "feedback in one sentence"
    $P usage 63 2026-12-28T22:30:00Z --weekly 12      log a reading, get the forecast
    $P signal save|go                     head only: tell every agent to save and stop
    $P beat momentum/quant "grid done"    sign of life; prints the signal
    $P wait 10                            or: wait --until 2026-12-28T22:32:00Z
    $P disk 4.5                           may a download of 4.5 GB be approved?
    $P run -- python my_test.py           a heavy computation, at most four at a time
    $P check                              are state, ideas and data requests well formed?

Committed: ``state.yaml``, ``ideas/<id>.yaml`` and ``data_requests/<id>.yaml`` under
``docs/research/center/``. Not committed: ``.claude/research-center/`` (signal, signs of life,
readings). No market data, no network, no limit on how much research is done: the forecast only
says when to save.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import re
import shutil
import subprocess
import sys
import time
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
CENTER = "docs/research/center"
LIVE = ".claude/research-center"
KB = "docs/research/knowledge_base.yaml"
SEARCH_PAGES = (
    "docs/research/lines/high_return/search/CATALOGUE.md",
    "docs/research/lines/high_return/search/UNTESTED.md",
)

STAGES = ("scouting", "ideas_review", "testing", "result_review", "closed")
OUTCOMES = {
    "promising": "held up so far and deserves a next step",
    "useful_negative": "a clean no that closes a direction",
    "not_decidable": "the data cannot answer the question",
    "repeat": "known before: the search of the knowledge base was not good enough",
    "weak_work": "faults in the work; the result does not count until it is redone",
}
IDEA_STATUSES = ("proposed", "approved", "rejected", "needs_data", "in_test", "tested")
IDEA_FIELDS = ("id", "department", "title", "thesis", "who_pays", "source", "nearest", "new",
               "data", "status", "date")
DATA_FIELDS = ("id", "department", "source", "url", "terms", "size_gb", "needed_for",
               "point_in_time", "dead_names", "second_source", "status", "date")
DATA_STATUSES = ("requested", "approved", "refused", "loaded", "owner")

MIN_FREE_GB = 50        # stays free on the laptop after any download (owner, 28 December 2026)
COMPUTE_SLOTS = 4       # ten cores, two processes a worker (PROTOCOL.md, section 8), one pair spare
SAVE_MINUTES = 25       # forecast below this: tell everybody to save
SAVE_PERCENT = 92       # or a reading above this
SAVE_WEEKLY = 97


def now() -> datetime:
    return datetime.now(UTC).replace(microsecond=0)


def parse_time(text: str) -> datetime:
    t = datetime.fromisoformat(text.replace("Z", "+00:00"))
    return (t if t.tzinfo else t.replace(tzinfo=UTC)).astimezone(UTC)


# ---------------------------------------------------------------- committed state
def center(root: Path) -> Path:
    return root / CENTER


def load_state(root: Path = ROOT) -> dict:
    return yaml.safe_load((center(root) / "state.yaml").read_text(encoding="utf-8"))


def save_state(state: dict, root: Path = ROOT) -> None:
    head = ("# Written by scripts/research_center.py (start, stage, close). The head of research\n"
            "# changes `parallel` and `queue` by hand. Guide: docs/research/center/README.md\n")
    text = head + yaml.safe_dump(state, sort_keys=False, allow_unicode=True, width=110)
    (center(root) / "state.yaml").write_text(text, encoding="utf-8")


def cards(root: Path, kind: str) -> list[dict]:
    """The idea cards (``ideas``) or the data requests (``data_requests``), one file each."""
    return [yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            for p in sorted((center(root) / kind).glob("*.yaml"))]


def open_rounds(state: dict) -> list[dict]:
    return [r for r in state["rounds"] if r["stage"] != "closed"]


def startable(state: dict) -> list[str]:
    """Departments that may start now: fewest rounds first, then the order of the queue."""
    busy = {r["department"] for r in open_rounds(state)}
    done = Counter(r["department"] for r in state["rounds"])
    waiting = sorted((d for d in state["queue"] if d not in busy), key=lambda d: done[d])
    return waiting[: max(0, state["parallel"] - len(busy))]


def start_round(state: dict, department: str) -> dict:
    if department not in state["queue"]:
        raise ValueError(f"unknown department {department!r}; known: {', '.join(state['queue'])}")
    if any(r["department"] == department for r in open_rounds(state)):
        raise ValueError(f"{department} has an open round: resume it")
    n = sum(r["department"] == department for r in state["rounds"]) + 1
    row = {"id": f"{department}-r{n:02d}", "department": department, "stage": "scouting",
           "started": now().isoformat()}
    state["rounds"].append(row)
    return row


def find_round(state: dict, round_id: str) -> dict:
    for r in state["rounds"]:
        if r["id"] == round_id:
            return r
    raise ValueError(f"no round {round_id!r}")


def problems(root: Path = ROOT) -> list[str]:
    out: list[str] = []
    state = load_state(root)
    kb_ids = {e["id"] for e in _kb_entries(root)}
    if not isinstance(state.get("parallel"), int) or state["parallel"] < 1:
        out.append("state: 'parallel' must be a whole number from 1")
    for d in state["queue"]:
        if not (center(root) / "departments" / d / "CHARTER.md").exists():
            out.append(f"{d}: no CHARTER.md")
    out += [f"round {i} exists twice"
            for i, n in Counter(r["id"] for r in state["rounds"]).items() if n > 1]
    for r in state["rounds"]:
        if r["stage"] not in STAGES:
            out.append(f"{r['id']}: unknown stage {r['stage']!r}")
        if r["stage"] == "closed":
            if r.get("outcome") not in OUTCOMES or not r.get("feedback"):
                out.append(f"{r['id']}: a closed round needs an outcome and feedback")
            page = center(root) / "departments" / r["department"] / "rounds" / f"{r['id']}.md"
            if not page.exists():
                out.append(f"{r['id']}: closed without its round page")
    for kind, fields, statuses in (("ideas", IDEA_FIELDS, IDEA_STATUSES),
                                   ("data_requests", DATA_FIELDS, DATA_STATUSES)):
        for p in sorted((center(root) / kind).glob("*.yaml")):
            card = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            where = f"{kind}/{p.name}"
            out += [f"{where}: '{f}' is missing" for f in fields if card.get(f) in (None, "", [])]
            if card.get("id") != p.stem:
                out.append(f"{where}: id must be the file name")
            if card.get("status") not in statuses:
                out.append(f"{where}: unknown status {card.get('status')!r}")
            if card.get("status") not in ("proposed", "requested") and not card.get("decision"):
                out.append(f"{where}: decided without a 'decision' sentence")
            if kind == "ideas" and card.get("status") == "tested" and card.get("kb") not in kb_ids:
                out.append(f"{where}: tested, but 'kb' names no entry of the knowledge base "
                           "(without it the result is not on the site)")
    return out


# ---------------------------------------------------------------- was it done before?
def _kb_entries(root: Path) -> list[dict]:
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    return yaml.load((root / KB).read_text(encoding="utf-8"), Loader=loader)["entries"]


def _corpus(root: Path):
    for e in _kb_entries(root):
        text = " ".join(str(e.get(k, "")) for k in
                        ("id", "title", "idea", "family", "asset_class", "result", "notes", "data"))
        yield "knowledge base", e["id"], e["title"], f"{e['failure_class']}: {e['verdict']}", text
    for page in SEARCH_PAGES:
        path = root / page
        for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else ():
            if line.startswith("|") and not line.startswith("|--"):
                cells = [c.strip() for c in line.strip("| ").split("|")]
                yield path.stem.lower(), cells[0], " / ".join(cells[1:3]), cells[-1], line
    for c in cards(root, "ideas"):
        yield ("center idea", c.get("id"), c.get("title"),
               f"{c.get('status')}: {c.get('decision') or ''}", json.dumps(c, default=str))


def search(words: list[str], root: Path = ROOT, limit: int = 25) -> list[tuple]:
    """``(hits, source, id, title, verdict)``: rows with the most of the words first.
    Unlike ``knowledge_base.py find`` a row need not hold every word, and the strategy search
    counts too."""
    want = [w.lower() for w in words]
    rows = []
    for source, i, title, verdict, text in _corpus(root):
        hits = sum(w in text.lower() for w in want)
        if hits:
            rows.append((hits, source, str(i), str(title), str(verdict)))
    rows.sort(key=lambda r: -r[0])
    best = [r for r in rows if r[0] >= min(2, len(want))]
    return (best or rows)[:limit]


# ---------------------------------------------------------------- live files, not committed
def live(root: Path = ROOT) -> Path:
    p = root / LIVE
    p.mkdir(parents=True, exist_ok=True)
    return p


def get_signal(root: Path = ROOT) -> str:
    p = live(root) / "signal"
    return p.read_text(encoding="utf-8").strip() if p.exists() else "go"


def _append(path: Path, row: dict) -> None:
    with open(path, "a", encoding="utf-8") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.write(json.dumps(row) + "\n")


def _rows(path: Path) -> list[dict]:
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    return [json.loads(x) for x in text.splitlines()]


def forecast(readings: list[dict]) -> dict:
    """From the readings of the running 5-hour window: percent a minute, minutes until it is full.
    One reading gives no rate. The last 40 minutes count, so a new wave of agents shows quickly."""
    last = readings[-1]
    t1 = parse_time(last["at"])
    same = [r for r in readings if abs((parse_time(r["resets"]) - parse_time(last["resets"]))
                                       .total_seconds()) < 600 and r["percent"] <= last["percent"]]
    recent = [r for r in same if (t1 - parse_time(r["at"])).total_seconds() <= 2400]
    first = recent[0]
    minutes = (t1 - parse_time(first["at"])).total_seconds() / 60
    rate = (last["percent"] - first["percent"]) / minutes if minutes >= 3 else None
    to_reset = (parse_time(last["resets"]) - t1).total_seconds() / 60
    to_full = (100 - last["percent"]) / rate if rate else None
    cut = to_full is not None and to_full < to_reset
    save = (last["percent"] >= SAVE_PERCENT or (cut and to_full <= SAVE_MINUTES)
            or (last.get("weekly") or 0) >= SAVE_WEEKLY)
    return {"rate": rate, "to_full": to_full, "to_reset": to_reset, "cut": cut, "save": save}


def disk(size_gb: float, root: Path = ROOT) -> dict:
    """Raw files and the cleaned copy both need room, hence twice the size."""
    free = shutil.disk_usage(root).free / 1e9
    left = free - 2 * size_gb
    return {"free": free, "left": left, "ok": left >= MIN_FREE_GB}


@contextlib.contextmanager
def compute_slot(root: Path = ROOT, poll: float = 5.0):
    """Waits for one of the slots; the lock ends with the process, also when it is killed."""
    folder = live(root)
    while True:
        for i in range(COMPUTE_SLOTS):
            f = open(folder / f"slot{i}", "w")
            try:
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                f.close()
                continue
            try:
                yield i
            finally:
                f.close()
            return
        time.sleep(poll)


# ---------------------------------------------------------------- commands
def cmd_status(root: Path) -> None:
    state = load_state(root)
    print(f"signal: {get_signal(root)} | parallel departments: {state['parallel']} | "
          f"disk free: {disk(0, root)['free']:.0f} GB")
    for r in open_rounds(state):
        print(f"open    {r['id']:<18} {r['stage']}  (since {r['started']})")
    for r in [r for r in state["rounds"] if r["stage"] == "closed"][-8:]:
        print(f"closed  {r['id']:<18} {r['outcome']}: {r['feedback']}")
    print("may start now:", ", ".join(startable(state)) or "none")
    for kind in ("ideas", "data_requests"):
        n = Counter(c.get("status") for c in cards(root, kind))
        print(f"{kind}:", ", ".join(f"{v} {k}" for k, v in n.items()) or "none yet")
    last: dict[str, dict] = {b["who"]: b for b in _rows(live(root) / "beats.jsonl")}
    for b in sorted(last.values(), key=lambda b: b["at"])[-20:]:
        age = (now() - parse_time(b["at"])).total_seconds() / 60
        print(f"sign of life {age:5.0f} min ago  {b['who']}: {b['what']}")


def cmd_usage(root: Path, percent: float, resets: str, weekly: float | None) -> None:
    path = live(root) / "usage.jsonl"
    _append(path, {"at": now().isoformat(), "percent": percent,
                   "resets": parse_time(resets).isoformat(), "weekly": weekly})
    f = forecast(_rows(path))
    if f["rate"] is None:
        print(f"{percent:.0f}% used, resets in {f['to_reset']:.0f} min; "
              "no rate yet, read again in a few minutes")
    else:
        full = "not before the reset" if not f["cut"] else f"in about {f['to_full']:.0f} min"
        print(f"{percent:.0f}% used, {f['rate']:.2f} points a minute, full {full}; "
              f"resets in {f['to_reset']:.0f} min")
    if f["save"]:
        print("SAVE NOW: signal save, tell the leads, then wait --until the reset")


def wait(until: datetime) -> None:
    """By the wall clock in short steps, so that a laptop that slept does not add its sleep."""
    while (left := (until - datetime.now(UTC)).total_seconds()) > 0:
        time.sleep(min(20, left))


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("status", "next", "check"):
        sub.add_parser(name)
    sub.add_parser("search").add_argument("words", nargs="+")
    sub.add_parser("start").add_argument("department")
    p = sub.add_parser("stage")
    p.add_argument("round")
    p.add_argument("stage", choices=STAGES[:-1])
    p = sub.add_parser("close")
    p.add_argument("round")
    p.add_argument("outcome", choices=OUTCOMES)
    p.add_argument("feedback")
    p = sub.add_parser("usage")
    p.add_argument("percent", type=float)
    p.add_argument("resets")
    p.add_argument("--weekly", type=float)
    sub.add_parser("signal").add_argument("value", choices=("save", "go"))
    p = sub.add_parser("beat")
    p.add_argument("who")
    p.add_argument("what")
    p = sub.add_parser("wait")
    p.add_argument("minutes", type=float, nargs="?")
    p.add_argument("--until")
    sub.add_parser("disk").add_argument("gb", type=float)
    sub.add_parser("run").add_argument("command", nargs=argparse.REMAINDER)
    a = ap.parse_args(argv)

    try:
        if a.cmd == "status":
            cmd_status(root)
        elif a.cmd == "search":
            for hits, source, i, title, verdict in search(a.words, root):
                print(f"[{hits}/{len(a.words)}] {source}: {i}  {title[:140]}")
                print(f"      {verdict[:200]}")
        elif a.cmd == "next":
            print("\n".join(startable(load_state(root))) or "none: wait until a round closes")
        elif a.cmd in ("start", "stage", "close"):
            state = load_state(root)
            if a.cmd == "start":
                row = start_round(state, a.department)
            else:
                row = find_round(state, a.round)
                if a.cmd == "stage":
                    row["stage"] = a.stage
                else:
                    row.update(stage="closed", outcome=a.outcome, feedback=a.feedback,
                               closed=now().isoformat())
            save_state(state, root)
            print(f"{row['id']}: {row['stage']}")
            if a.cmd == "close":
                print("may start now:", ", ".join(startable(state)) or "none")
        elif a.cmd == "usage":
            cmd_usage(root, a.percent, a.resets, a.weekly)
        elif a.cmd == "signal":
            (live(root) / "signal").write_text(a.value, encoding="utf-8")
            print(f"signal: {a.value}")
        elif a.cmd == "beat":
            _append(live(root) / "beats.jsonl",
                    {"at": now().isoformat(), "who": a.who, "what": a.what})
            print("SAVE: finish the running step, write your state to the journal, report, stop"
                  if get_signal(root) == "save" else "go")
        elif a.cmd == "wait":
            if a.until is None and a.minutes is None:
                ap.error("wait needs minutes or --until")
            wait(parse_time(a.until) if a.until
                 else datetime.fromtimestamp(time.time() + 60 * a.minutes, UTC))
        elif a.cmd == "disk":
            d = disk(a.gb, root)
            print(f"free {d['free']:.0f} GB, left after raw and clean copy {d['left']:.0f} GB "
                  f"(at least {MIN_FREE_GB} must stay): {'enough' if d['ok'] else 'NOT ENOUGH'}")
            return 0 if d["ok"] else 1
        elif a.cmd == "run":
            command = a.command[1:] if a.command[:1] == ["--"] else a.command
            if not command:
                ap.error("run needs a command after --")
            env = {"OMP_NUM_THREADS": "2", "VECLIB_MAXIMUM_THREADS": "2", **os.environ}
            with compute_slot(root):
                return subprocess.run(command, env=env).returncode
        elif a.cmd == "check":
            found = problems(root)
            print("\n".join([*found, f"{len(found)} problems"]))
            return 1 if found else 0
    except ValueError as exc:
        print(re.sub(r"\s+", " ", str(exc)), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
