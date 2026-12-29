# ruff: noqa: E501
"""Loads Sharadar's bulk files (plan "Prices, Full History") into the local store. Either
the owner runs it in his own terminal and types the key, which is not shown and written nowhere, or
the one-off job of the private repository runs it (deploy/private/sharadar.yml) with the key from
that repository's secret SHARADAR_KEY, which he enters himself.

    python scripts/research/sharadar/full_load.py [OUT]

The key goes to api.sharadar.com alone and not to the address of the file that it answers with.
A file that is there and whole is not loaded again. Only names, sizes and sums are printed.
"""
import getpass
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
import zipfile
from datetime import UTC, datetime
from pathlib import Path

API = "https://api.sharadar.com/v1.0/data/"
TABLES = ("actions", "sp500", "tickers", "stocks", "funds")
FREE_GB = 40  # 30 GB have to stay free; the files take about 2


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def main_checkout() -> Path:
    out = subprocess.run(["git", "worktree", "list", "--porcelain"], capture_output=True, text=True,
                         check=True, cwd=Path(__file__).parent).stdout
    return Path(out.split("\n")[0].removeprefix("worktree "))


def address(table: str, key: str, api: str = API) -> str:
    """Where the zip lies. The answer is a redirect; it is read, not followed."""
    ask = urllib.request.Request(f"{api}{table}?years=full",
                                 headers={"x-api-key": key, "User-Agent": "research-script/1.0"})
    try:
        with urllib.request.build_opener(NoRedirect).open(ask, timeout=60) as r:
            raise SystemExit(f"{table}: expected a link to a file, got answer {r.status}")
    except urllib.error.HTTPError as e:
        if e.code in (301, 302, 303, 307, 308):
            return e.headers["Location"]
        why = {401: "the key was not accepted", 403: "the plan does not cover this file (is it Full History?)",
               429: "too many requests, try again in some minutes"}.get(e.code, "no file")
        raise SystemExit(f"{table}: answer {e.code}, {why}") from None


def fetch(table: str, key: str, out: Path, api: str = API) -> dict:
    path, part = out / f"{table}.zip", out / f"{table}.zip.part"
    if path.exists():
        print(f"{table}: there already")
        return {}
    print(f"{table}: loading ...", flush=True)
    ask = urllib.request.Request(address(table, key, api), headers={"User-Agent": "research-script/1.0"})
    try:
        with urllib.request.urlopen(ask, timeout=120) as r, open(part, "wb") as f:
            shutil.copyfileobj(r, f, 1 << 20)
    except OSError as e:
        raise SystemExit(f"{table}: broke off ({type(e).__name__}); start the same command again") from None
    try:
        with zipfile.ZipFile(part) as z:
            bad, inside = z.testzip(), [(i.filename, i.file_size) for i in z.infolist()]
    except zipfile.BadZipFile:
        bad, inside = "no zip", []
    if bad:
        part.unlink()
        raise SystemExit(f"{table}: the file is damaged ({bad}); start the same command again")
    with open(part, "rb") as f:
        total = hashlib.file_digest(f, "sha256").hexdigest()
    part.rename(path)
    print(f"{table}: {path.stat().st_size / 1e6:,.0f} MB, whole")
    return {"table": table, "bytes": path.stat().st_size, "sha256": total, "inside": inside,
            "at": datetime.now(UTC).isoformat(timespec="seconds")}


def main() -> None:
    given = Path(sys.argv[1]) if len(sys.argv) > 1 else None
    out = (given or main_checkout() / "data/store/ext/sharadar") / "raw"
    out.mkdir(parents=True, exist_ok=True)
    if given is None and shutil.disk_usage(out).free < FREE_GB * 1e9:
        raise SystemExit(f"less than {FREE_GB} GB free on the disk: nothing loaded")
    key = (os.environ.get("SHARADAR_KEY") or
           getpass.getpass("Sharadar key (stays invisible, then Enter): ")).strip()
    if not key:
        raise SystemExit("no key typed")
    for table in TABLES:
        row = fetch(table, key, out)
        if row:
            with open(out.parent / "provenance.jsonl", "a") as f:
                f.write(json.dumps(row) + "\n")
            time.sleep(1)
    print("\nDone. All files are in", out)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit("\nstopped; start the same command again to go on")
