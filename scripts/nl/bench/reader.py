"""The command line of a one-time read, once for all tests.

Until December 2026 every test folder carried its own copy (some 50 ``preflight`` functions). A new
test writes a ``run_locked.py`` of a few lines instead:

    READ = reader.Read(id="my_id", run=report.evaluate, fetch=data.fetch,
                       code=["scripts/nl/tests_my_id", "quantdesk", "scripts/nl/bench"],
                       datasets=["us_panel"], ready=data.ready)
    if __name__ == "__main__":
        reader.main(READ)

``--check`` does everything that needs no read; without it the period is read ONCE. In this order:
the hash is the frozen one; the code is committed; nobody has read before; no result file exists;
the folders can be written; the data still have the versions of the development run; ``ready`` finds
nothing wrong; and the whole run passes a dress rehearsal under the locked rules
(``bench.rehearse``). Only then the read is recorded and the data loaded. ``run(panel)`` returns a
dict of results, saved at once.

Old test folders keep their own files: they are the record of what ran.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from . import guard, prereg, registry, rehearse
from .panel import Panel


@dataclass(frozen=True)
class Read:
    """One read: the locked period, or the replication set ``name``."""

    id: str
    run: Callable[[Panel], dict]
    fetch: guard.Fetch
    code: Sequence[str]                        # what must be committed, from the project root
    name: str | None = None
    datasets: Sequence[str] = ()               # names of config/datasets.yaml
    ready: Callable[[], list[str]] | None = None      # own checks on development data: problems
    made_up: Callable[[], dict] | None = None  # data for the rehearsal, if the rule needs extras

    @property
    def folder(self) -> Path:
        return registry.research_dir() / "results" / self.id

    @property
    def output(self) -> Path:
        return self.folder / ("locked.json" if self.name is None
                              else f"replication_{self.name}.json")


def code_state(paths: Sequence[str]) -> dict:
    """Commit of the project root and the uncommitted files below ``paths``."""
    def git(*args):
        done = subprocess.run(["git", "-C", str(registry.root()), *args], capture_output=True,
                              text=True)
        if done.returncode:
            raise RuntimeError(f"git {' '.join(args)}: {done.stderr.strip()}")
        return done.stdout.strip()

    return {"commit": git("rev-parse", "HEAD"),
            "uncommitted": git("status", "--porcelain", "--", *paths).splitlines()}


def data_versions(names: Sequence[str]) -> dict[str, str]:
    from quantdesk import data_version

    return {n: data_version.current(n).code for n in names}


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_text(json.dumps(value, indent=1, default=str) + "\n")
    tmp.replace(path)


def _changed_data(read: Read, now: dict[str, str]) -> list[str]:
    """Versions that differ from those in the development result (``data_versions`` there)."""
    path = read.folder / "result.json"
    then = json.loads(path.read_text()).get("data_versions", {}) if path.exists() else {}
    return [f"development ran on {then[n]}, the store holds {c}" for n, c in now.items()
            if n in then and then[n] != c]


def preflight(read: Read, frozen_hash: str, reader: str) -> tuple[list[str], dict]:
    """``(problems, state)``; reads nothing."""
    pre, _ = prereg.require_frozen(read.id)
    problems = []
    if frozen_hash != pre.sha256:
        problems.append(f"--hash is not the frozen pre-registration ({pre.sha256[:12]}...)")
    if not reader.strip():
        problems.append("--reader is empty")
    state = code_state(read.code)
    if state["uncommitted"]:
        problems.append("uncommitted code: " + ", ".join(state["uncommitted"]))
    args, kind = rehearse._the_set(pre, read.name)
    if any((r["kind"], r["dataset"]) == (kind, args["dataset"])
           for r in prereg.locked_reads(read.id)):
        problems.append(f"the {kind} data was already read (locked_reads.csv)")
    if read.output.exists():
        problems.append(f"{read.output.name} exists already")
    read.folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryFile(dir=read.folder):
        pass
    state["data_versions"] = data_versions(read.datasets)
    problems += _changed_data(read, state["data_versions"])
    if read.ready is not None:
        problems += list(read.ready())
    try:
        rows = rehearse.rehearse(read.id, read.run, read.name,
                                 read.made_up() if read.made_up else None)
        state["registry_rows"] = len(rows)
    except rehearse.RehearsalFailed as exc:
        problems.append(str(exc))
    return problems, state


def main(read: Read, argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=f"The one read of {read.id}"
                                     + (f", set {read.name}" if read.name else ""))
    parser.add_argument("--reader", required=True, help="who reads (not the developer)")
    parser.add_argument("--hash", required=True, help="frozen sha256 of the pre-registration")
    parser.add_argument("--check", action="store_true", help="preflight only, reads nothing")
    a = parser.parse_args(argv)
    problems, state = preflight(read, a.hash, a.reader)
    if problems:
        raise SystemExit("nothing was read:\n  " + "\n  ".join(problems))
    print(f"preflight ok: commit {state['commit'][:12]}, {state['registry_rows']} registry rows "
          "in the rehearsal")
    if a.check:
        print("--check: nothing was read")
        return {}
    if read.name is None:
        panel = guard.locked_panel(read.id, a.hash, read.fetch, a.reader)
    else:
        panel = guard.replication_panel(read.id, a.hash, read.name, read.fetch, a.reader)
    out = {"id": read.id, "stage": read.name or "locked", "reader": a.reader,
           "prereg_sha256": a.hash, "code": state, **read.run(panel)}
    write_json(read.output, out)
    return out
