"""Add a version query to the site's own CSS and JS references before deployment.

GitHub Pages serves every file with a ten-minute cache, and phones keep files longer. After a
release a browser can therefore combine the new ``index.html`` with an old ``style.css`` or an old
JavaScript module, which renders a broken page. Stamping every reference with the commit id makes
the browser fetch a matching set. Run by the Pages workflow on the checked-out copy; the stamped
files are deployed, not committed.

    python scripts/stamp_assets.py site --version "$GITHUB_SHA"
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

_HTML = re.compile(r'((?:href|src)=")(assets/[\w./-]+\.(?:css|js))(?:\?v=[\w.-]+)?(")')
_IMPORT = re.compile(
    r'(\bfrom\s*"|\bimport\s*\(\s*"|\bimport\s*")(\./[\w./-]+\.js)(?:\?v=[\w.-]+)?(")'
)


def stamp_html(text: str, version: str) -> str:
    return _HTML.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(3)}", text)


def stamp_js(text: str, version: str) -> str:
    return _IMPORT.sub(lambda m: f"{m.group(1)}{m.group(2)}?v={version}{m.group(3)}", text)


def stamp_site(site: Path, version: str) -> int:
    """Stamp ``index.html`` and the modules under ``assets``; return how many files changed."""
    changed = 0
    jobs = [(site / "index.html", stamp_html)]
    jobs += [(p, stamp_js) for p in sorted((site / "assets").glob("*.js"))]
    for path, fn in jobs:
        old = path.read_text(encoding="utf-8")
        new = fn(old, version)
        if new != old:
            path.write_text(new, encoding="utf-8")
            changed += 1
    return changed


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("site", type=Path)
    ap.add_argument("--version", required=True)
    args = ap.parse_args()
    version = re.sub(r"[^\w.-]", "", args.version)[:12] or "dev"
    print(f"stamped {stamp_site(args.site, version)} files with v={version}")


if __name__ == "__main__":
    main()
