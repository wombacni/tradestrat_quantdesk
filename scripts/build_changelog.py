"""Write site/data/changelog.json from git history.

Every commit becomes an entry on the dashboard's Changelog page. Commits that
touch strategy code or config are tagged so parameter/logic changes stand out.
Run in a full clone (actions/checkout with fetch-depth: 0).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

SEP = "\x1e"
FIELDS = "%H%x1f%h%x1f%aI%x1f%an%x1f%s%x1f%b%x1d"


def tags_for(files: list[str]) -> list[str]:
    tags = set()
    for f in files:
        if f.startswith("config/"):
            tags.add("config")
        elif f.startswith("quantdesk/strategies/"):
            tags.add("strategy")
        elif f.startswith("quantdesk/"):
            tags.add("engine")
        elif f.startswith("site/"):
            tags.add("dashboard")
        elif f.startswith("docs/") or f.endswith(".md"):
            tags.add("docs")
        elif f.startswith(".github/"):
            tags.add("ci")
        elif f.startswith("history/"):
            tags.add("data")
    return sorted(tags)


def main(out: str = "site/data/changelog.json", limit: int = 300) -> None:
    try:
        raw = subprocess.check_output(
            ["git", "log", f"-n{limit}", f"--pretty=format:{SEP}{FIELDS}", "--name-only"],
            text=True, stderr=subprocess.DEVNULL,
        )
    except subprocess.CalledProcessError:
        raw = ""  # no commits yet
    entries = []
    for block in raw.split(SEP)[1:]:
        head, _, files_part = block.partition("\x1d")
        parts = head.split("\x1f")
        if len(parts) < 6:
            continue
        full, short, date, author, subject, body = parts[:6]
        files = [ln.strip() for ln in files_part.splitlines() if ln.strip()]
        entries.append({
            "sha": short, "full_sha": full, "date": date, "author": author,
            "subject": subject, "body": body.strip(), "files": files[:40],
            "tags": tags_for(files),
        })
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(entries))
    print(f"wrote {len(entries)} commits to {out}")


if __name__ == "__main__":
    main(*sys.argv[1:])
