"""The January fit of the coin ranking, without a person: woken by macOS every few hours.

    january.py --code <commit>              one wake: does what is left to do, or ends at once
    january.py --code <commit> --dry-run    touches every folder it needs, computes nothing
    january.py --code <commit> --plist      prints the LaunchAgent for this checkout
    january.py --code <commit> --again "<reason>"    a person has looked at a STOP: go on

At each wake it asks, for the year of the calendar (UTC):

    1. Are this year's models handed over?  then it ends, without a line.
    2. Has a STOP been noted?               then it ends, until a person starts it with --again.
    3. Is another run at work?              then it ends.
    4. Are the models made?                 if not: ``new_year.py --load``, then ``--fit``.
    5. It hands over: models, sum.txt and the row for trials.csv go to the private repository,
       folder coin_rank/models/<year>/, by a commit on top of what stands there. Nothing else is
       touched.

Before the fit it waits for mains power, and says so once. The owner sees a line in German when the
training begins, when it has to wait for power, when the new models are handed over, and at a STOP.
A break-off costs only the fit that was running; after ``MOST`` starts without an end it stops.
``--code`` is the commit whose programs may work: other programs in the checkout are a STOP. No key
is in here; git uses what the machine has. Everything it says stands in the log beside the models.
"""

from __future__ import annotations

import argparse
import csv
import fcntl
import io
import json
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
RULE = "ml_coin_week_rank_v2"
LABEL = "quantdesk.coin-rank-january"
HOURS = range(1, 24, 3)                      # local hours of a wake, at 20 past
MOST = 8                                     # starts of the heavy steps before a person must look
FROM, TITLE = "coin_rank/models", "Coin-Depot"
PATHS = ("scripts/research/center/models/week_rank_states",
         "scripts/research/center/models/week_rank_v2", "scripts/research/center/models/week_rank",
         "config/research/ml_coin_week_rank.yaml", "config/research/ml_coin_week_rank_v2.yaml",
         "config/research/crypto_base.yaml", "config/research/crypto_models.yaml",
         "scripts/nl/crypto_base", "scripts/nl/tests_crypto_models", "scripts/nl/tests_crypto_map",
         "scripts/nl/tests_chart_patterns", "scripts/data/crypto_archive.py",
         "config/crypto_archive.yaml")


class Stop(Exception):
    """A person must look."""


class Later(Exception):
    """The next wake tries again."""


class Wake:
    """One wake. ``now`` and ``work`` are replaced by the tests."""

    def __init__(self, code: str, store: Path, now: datetime | None = None, work=None,
                 tell=None, private: Path | None = None, mains=None):
        self.code, self.store, self.year = code, store, (now or datetime.now(UTC)).year
        self.own = store / "nl_results" / "center" / RULE / "models" / str(self.year)
        self.private = private or store / "private_site"
        self.work, self.tell = work or self._work, tell or notify
        self.mains = mains or on_mains

    # -------------------------------------------------------------------------------- helpers
    def say(self, text: str) -> None:
        line = f"{datetime.now(UTC):%Y-%m-%d %H:%M:%S} UTC  {text}"
        print(line, flush=True)
        self.own.mkdir(parents=True, exist_ok=True)
        with (self.own / "log.txt").open("a") as f:
            f.write(line + "\n")

    def _work(self, step: str) -> int:
        """A heavy step in its own process, kept awake, behind the slot of the research center."""
        env = os.environ | {"QUANTDESK_STORE": str(self.store), "PYTHONWARNINGS": "ignore"}
        with (self.own / "log.txt").open("a") as log:
            p = subprocess.Popen([sys.executable, "scripts/research_center.py", "run", "--",
                                  sys.executable, str(HERE / "new_year.py"), f"--{step}", str(
                                      self.year), "--code", self.code], cwd=ROOT, env=env,
                                 stdout=log, stderr=log)
            awake = shutil.which("caffeinate")
            if awake:
                subprocess.Popen([awake, "-ims", "-w", str(p.pid)])
            return p.wait()

    def stop(self, why: str) -> None:
        (self.own / "stop.json").write_text(json.dumps({"why": why}, indent=1) + "\n")
        self.say(f"STOP: {why}")
        self.tell(TITLE, f"Training für {self.year} angehalten, bitte nachsehen: {why}")

    def once(self, name: str, text: str) -> None:
        """A line for the owner that is not said again at the next wake."""
        mark = self.own / f"told_{name}"
        if not mark.exists():
            mark.touch()
            self.tell(TITLE, text)

    # ------------------------------------------------------------------------------ the wake
    def run(self, again: str | None = None) -> str:
        own, handed = self.own, self.own / "handed_over.json"
        if handed.exists():
            return "done before"
        stop = own / "stop.json"
        if stop.exists() and not again:
            return "stopped before"
        own.mkdir(parents=True, exist_ok=True)
        with (own / "wake.lock").open("w") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except OSError:
                return "another run is at work"
            if again:
                self.say(f"a person goes on: {again}")
                stop.unlink(missing_ok=True)
                (own / "starts.txt").unlink(missing_ok=True)
                (own / "told_begun").unlink(missing_ok=True)
            try:
                same_code(self.code)
                if not (own / "made.json").exists():
                    for step in ("load", "fit"):
                        self.step(step)
                self.hand_over()
            except Later as e:
                self.say(f"later: {e}")
                return "later"
            except Stop as e:
                self.stop(str(e))
                return "stopped"
            self.once("done", f"Training für {self.year} ist fertig, die neuen Modelle sind "
                      "übergeben.")
            return "handed over"

    def step(self, name: str) -> None:
        count = self.own / "starts.txt"
        had = len(count.read_text().splitlines()) if count.exists() else 0
        if name == "fit":                                     # waiting for files costs no start
            if had >= MOST:
                raise Stop(f"{had} starts of the fit without an end")
            if not self.mains():
                self.once("battery", f"Training für {self.year} wartet auf Netzstrom, bitte Laptop "
                          "anschließen.")
                raise Later("on battery, waits for mains power")
            self.once("begun", f"Training für {self.year} hat begonnen, dauert etwa zwei Stunden, "
                      "bitte Laptop anlassen.")
            with count.open("a") as f:
                f.write(f"{datetime.now(UTC):%Y-%m-%d %H:%M:%S}\n")
        got = self.work(name)
        if got == 10:
            if name == "fit":                                 # it did not begin
                count.write_text("".join(x + "\n" for x in count.read_text().splitlines()[:-1]))
            raise Later(f"{name}: see the line above")
        if got == 3:
            why = json.loads((self.own / "stop.json").read_text())["why"]
            raise Stop(f"{name}: {why}")
        if got:
            raise Later(f"{name} broke off (exit code {got})")

    # -------------------------------------------------------------------------- the hand-over
    def papers(self) -> dict[str, bytes]:
        """What goes to the private repository beside the models."""
        made = json.loads((self.own / "made.json").read_text())
        import hashlib

        body = (self.own / "states.npz").read_bytes()
        if hashlib.sha256(body).hexdigest() != made["sha256"]:
            raise Stop("the file of the models is not the one whose sum was noted")
        row = io.StringIO()
        csv.writer(row, lineterminator="\n").writerow([
            made["made"], "models-r03", "january.py", RULE, f"January fit complete: {self.year}",
            "ext/crypto_archive (Binance), known by "
            f"{self.year - 1}-12-31", f"2020-01-01 to {self.year - 1}-12-31", "training", "none",
            f"sha256 {made['sha256']}; code {self.code[:10]}; {made['what']}; no outcome of the "
            "year seen"])
        return {"states.npz": body, "made.json": (self.own / "made.json").read_bytes(),
                "row_for_trials.csv": row.getvalue().encode(),
                "sum.txt": f"{made['sha256']}  states.npz\n".encode()}

    def hand_over(self) -> None:
        """A commit on top of the remote branch, made in a folder of its own: whatever lies unsaved
        in the clone stays as it is. A copy that is there already is not made twice."""
        papers, where = self.papers(), f"{FROM}/{self.year}"
        git = Git(self.private)
        branch = git("symbolic-ref", "--short", "HEAD")
        git("fetch", "--quiet", "origin", branch, passing=True)
        tip = f"origin/{branch}"
        there = git("ls-tree", "--name-only", tip, f"{where}/", ok=(0, 128)).splitlines()
        if f"{where}/states.npz" in there:
            theirs = git("rev-parse", f"{tip}:{where}/states.npz")
            ours = git("hash-object", str(self.own / "states.npz"))
            if theirs != ours:
                raise Stop("the private repository holds other models of this year")
        else:
            with tempfile.TemporaryDirectory(dir=self.own) as t:
                tree = Path(t) / "tree"
                git("worktree", "add", "--quiet", "--detach", "--no-checkout", str(tree), tip)
                try:
                    g = Git(tree)
                    g("read-tree", "HEAD")
                    (tree / where).mkdir(parents=True)
                    for name, body in papers.items():
                        (tree / where / name).write_bytes(body)
                    g("add", "--", where)
                    changed = g("diff", "--cached", "--name-only").splitlines()
                    if sorted(changed) != sorted(f"{where}/{n}" for n in papers):
                        raise Stop(f"the commit would hold other files: {changed[:5]}")
                    g("commit", "--quiet", "-m", f"Coin ranking: models of January {self.year}")
                    g("push", "--quiet", "origin", f"HEAD:refs/heads/{branch}", passing=True)
                finally:
                    git("worktree", "remove", "--force", str(tree))
            git("fetch", "--quiet", "origin", branch, passing=True)
        try:
            git("merge", "--quiet", "--ff-only", tip)
        except Stop as e:
            self.say(f"the clone itself was not moved on: {e}")
        (self.own / "handed_over.json").write_text(json.dumps({
            "commit": git("rev-parse", tip), "folder": where, "time": str(datetime.now(UTC))},
            indent=1) + "\n")
        self.say(f"handed over: {where} in the private repository")

    # ------------------------------------------------------------------------------- the rest
    def dry_run(self) -> str:
        """Reads and writes where the real run does. One line; raises what macOS refuses."""
        import urllib.request

        archive = self.store / "ext" / "crypto_archive"
        for folder in (self.own, archive / "raw" / "data", archive / "plan", ROOT / ".git" if (
                ROOT / ".git").is_dir() else self.own):
            folder.mkdir(parents=True, exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=folder) as f:
                f.write(b"x")
        with next((archive / "raw").rglob("*.zip")).open("rb") as f:
            f.read(1)
        same_code(self.code)
        got = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]);"
                              "import new_year as n; n.v2.require_read(); print(n.fs.md."
                              "pick_device(None), len(n.raw.wi.coins('um')))", str(HERE)],
                             capture_output=True, text=True, cwd=ROOT, env=os.environ | {
                                 "QUANTDESK_STORE": str(self.store), "PYTHONWARNINGS": "ignore"})
        if got.returncode:
            raise Stop(f"the programs do not start: {got.stderr.strip().splitlines()[-1:]}")
        git = Git(self.private)
        branch = git("symbolic-ref", "--short", "HEAD")
        git("fetch", "--quiet", "origin", branch)
        git("push", "--dry-run", "--quiet", "origin", f"origin/{branch}:refs/heads/{branch}")
        url = "https://data.binance.vision/data/spot/daily/klines/BTCUSDT/1h/BTCUSDT-1h-2026-12-01"
        with urllib.request.urlopen(f"{url}.zip.CHECKSUM", timeout=60) as r:
            r.read()
        text = (f"dry run fine: chip and coins {got.stdout.strip()}, "
                f"{shutil.disk_usage(self.store).free / 1e9:.0f} GB free, mains power "
                f"{self.mains()}, git and archive answer")
        self.say(text)
        self.tell(TITLE, "Probelauf in Ordnung.")
        return "dry run fine"


class Git:
    def __init__(self, folder: Path):
        self.folder = folder

    def __call__(self, *args, passing: bool = False, ok=(0,)) -> str:
        """``passing``: a failure is the network's, the next wake tries again."""
        got = subprocess.run(["git", "-C", str(self.folder), *args], capture_output=True, text=True,
                             timeout=1800, env=os.environ | {"GIT_TERMINAL_PROMPT": "0"})
        if got.returncode not in ok:
            what = f"git {args[0]}: {(got.stderr.strip() or 'failed').splitlines()[-1]}"
            raise (Later if passing else Stop)(what)
        return got.stdout.strip()


def same_code(commit: str) -> None:
    """The programs in this checkout are those of the commit that was named at the installation."""
    git = Git(ROOT)
    if git("diff", "--name-only", commit, "--", *PATHS) or git(
            "ls-files", "--others", "--exclude-standard", "--", *PATHS):
        raise Stop(f"the programs in {ROOT.name} are not those of commit {commit[:10]}")


def on_mains() -> bool:
    """False only if macOS says that the machine runs on its battery."""
    if not shutil.which("pmset"):
        return True
    got = subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True, timeout=30)
    return "Battery Power" not in got.stdout.split("\n")[0]


def notify(title: str, text: str) -> None:
    """A macOS notification; silent elsewhere. The words go in as arguments, not as program."""
    if shutil.which("osascript"):
        subprocess.run(["osascript", "-e", "on run a", "-e", "display notification (item 2 of a) "
                        "with title (item 1 of a)", "-e", "end run", title, text[:200]],
                       capture_output=True, timeout=30)


def plist(code: str, store: Path) -> bytes:
    log = str(Path.home() / "Library" / "Logs" / f"{LABEL}.log")
    return plistlib.dumps({
        "Label": LABEL, "ProgramArguments": [sys.executable, str(HERE / "january.py"), "--code",
                                             code],
        "WorkingDirectory": str(ROOT), "EnvironmentVariables": {
            "QUANTDESK_STORE": str(store), "PATH": "/usr/bin:/bin:/usr/sbin:/sbin"},
        "StartCalendarInterval": [{"Hour": h, "Minute": 20} for h in HOURS], "RunAtLoad": True,
        "ProcessType": "Standard", "StandardOutPath": log, "StandardErrorPath": log})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--code", required=True)
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--plist", action="store_true")
    ap.add_argument("--again")
    a = ap.parse_args()
    store = Path(os.environ.get("QUANTDESK_STORE") or ROOT / "data" / "store")
    if a.plist:
        sys.stdout.buffer.write(plist(a.code, store))
        return 0
    wake = Wake(a.code, store)
    if a.dry_run:
        try:
            wake.dry_run()
        except Exception as e:                                # the reason is what is asked for
            print(f"dry run failed: {type(e).__name__}: {e}", flush=True)
            wake.tell(TITLE, f"Probelauf fehlgeschlagen: {e}")
            return 1
        return 0
    return {"stopped": 3, "later": 0}.get(wake.run(a.again), 0)


if __name__ == "__main__":
    raise SystemExit(main())
