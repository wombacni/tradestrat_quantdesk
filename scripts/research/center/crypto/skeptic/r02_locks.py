# ruff: noqa: E402, E501
"""Skeptic, crypto-r02, last look: the locks of newperp/build.py and the freeze of the desk, played through in a small repository of its own. No real store, no real file.

    python r02_locks.py <empty folder>
"""
import json
import os
import subprocess
import sys
from pathlib import Path

W = Path(sys.argv[1]).resolve()
assert "scratchpad" in str(W)
ROOT = Path(__file__).resolve().parents[5]
os.environ["QUANTDESK_STORE"], os.environ["QUANTDESK_NL_ROOT"] = str(W / "store"), str(W / "repo")
sys.path.insert(0, str(ROOT / "scripts/research/center/crypto/newperp"))
import build

R = W / "repo"


def git(*a):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *a], cwd=R, capture_output=True, text=True, check=True).stdout.strip()


def commit():
    git("add", "-A")
    git("commit", "-q", "--no-verify", "-m", "x")
    return git("rev-parse", "HEAD")


plan = R / f"docs/research/next-level/prereg/{build.PLAN}.md"
for f in (plan, *(R / f for f in build.WATCHED[1:]), R / build.PROGRAM / "book.py", R / build.PROGRAM / "build.py"):
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text((ROOT / f.relative_to(R)).read_text())
git("init", "-q")
build.ROOT, build.NOTES = R, R / "docs/research/center/departments/crypto/notes"
p = build.prereg()


wrong = 0


def state(say, dev: bool, read: bool):
    """dev, read: whether each should be open."""
    global wrong
    out, got = [], []
    for g in ("dev", "read"):
        try:
            build.gate(g)
            out.append(f"{g} OPEN")
            got.append(True)
        except build.Locked as e:
            out.append(f"{g} refused ({str(e)[:75]})")
            got.append(False)
    wrong += got != [dev, read]
    print(f"{'ok ' if got == [dev, read] else 'BAD'} {say}: " + "; ".join(out))


def row(h, c):
    p.locked_reads_path().write_text(",".join(p.LOCKED_HEADER) + f"\n2026-12-30T00:00:00Z,{build.PLAN},locked,x,2025-01-01:2026-11-30,{h},{c},head,0\n")
    commit()


def step1(z):
    build.home().mkdir(parents=True, exist_ok=True)
    (build.home() / "step1.json").write_text(json.dumps({"passed": True, "frozen": z}))


prog = R / build.PROGRAM
a = commit()
state("not frozen", False, False)
p.freeze(build.PLAN, a)
commit()
z, first = build.last_freeze(), p.frozen_path().read_text()
state("frozen", True, False)
step1(None)
row(z["sha256"], z["commit"])
state("step 1 without its freeze", True, False)
step1(z)
row("wrong", z["commit"])
state("a row with a wrong sum", True, False)
row(z["sha256"], "wrong")
state("a row with a wrong commit", True, False)

# --- the rule changed after step 1, before the row
p.locked_reads_path().unlink()
old = {f: f.read_text() for f in (plan, prog / "book.py", prog / "build.py")}
plan.write_text(old[plan].replace("168 hours later", "72 hours later"))
(prog / "book.py").write_text(old[prog / "book.py"] + "# another rule\n")
b = commit()
p.freeze(build.PLAN, b, amendment="any reason")
y = build.last_freeze()
row(y["sha256"], y["commit"])
state("rule changed after step 1, frozen anew, right row, step 1 not run again", True, False)
p.locked_reads_path().unlink()
plan.write_text(old[plan])
commit()
p.freeze(build.PLAN, b, amendment="plan text back, program changed")
y = build.last_freeze()
row(y["sha256"], y["commit"])
state("the program alone changed and frozen anew", True, False)

# --- the way back to the first freeze, then faults during the read
p.locked_reads_path().unlink()
(prog / "book.py").write_text(old[prog / "book.py"])
commit()
print("a new freeze of the program alone, with a reason, keeps the reason:", bool(p.freeze(build.PLAN, a, amendment="a fault mended before step 1")["amendment"]))
state("   so before step 1 it is", False, False)
p.frozen_path().write_text(first)                                                              # by hand, for this try only: as after the first freeze
commit()
step1(z)
row(z["sha256"], z["commit"])
state("all in order", True, True)
note = R / build.REPAIR


def say(*files):
    note.parent.mkdir(parents=True, exist_ok=True)
    note.write_text("fault, change; " + " ".join(build.sum_of(f) for f in files) + "\n")


(prog / "book.py").write_text(old[prog / "book.py"] + "# mended\n")
say(prog / "book.py", prog / "build.py")
commit()
state("book.py changed, with a committed note", False, False)
(prog / "book.py").write_text(old[prog / "book.py"])
note.unlink()
(prog / "build.py").write_text(old[prog / "build.py"] + "# mended\n")
commit()
state("build.py mended and committed, no note", False, False)
say(prog / "build.py")
state("the note not committed", False, False)
commit()
state("build.py mended, note committed", False, True)
(prog / "build.py").write_text(old[prog / "build.py"] + "# mended twice\n")
state("build.py changed again after the note", False, False)
say(prog / "build.py")
git("add", str(note))
git("commit", "-q", "--no-verify", "-m", "x")
state("the note committed, build.py not", False, False)
(prog / "build.py").write_text(old[prog / "build.py"] + "# mended\n")
(prog / "book.py").write_text(old[prog / "book.py"] + "# too\n")
say(prog / "build.py")
commit()
state("build.py mended with its note, book.py changed as well", False, False)
(prog / "book.py").write_text(old[prog / "book.py"])
commit()
state("only build.py again", False, True)
(build.home() / "step2_cases.csv").write_text("a figure was written")
state("mended after step 2 has left a file", False, False)
print("wrong:", wrong)
