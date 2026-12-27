"""Build one self-contained HTML page from the explanation records of crypto_engine.

    python scripts/nl/tests_crypto_engine/viewer/build.py [explain folder] [-o out.html]
    [--clusters clusters.json]

The records hold prices of the Binance archive, whose terms forbid passing them on: the page is
written beside them in the store and never into the repository. Standard library only.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import os
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
PLAN = "crypto_engine"
DEV = ("2020-01-01", "2024-12-31")          # the plan's development period
LAST = "2025-01-01 00:00"                   # end of its last bar


def store_root() -> Path:
    return Path(os.environ.get("QUANTDESK_STORE") or ROOT / "data" / "store")


def within(path: Path, folder: Path) -> bool:
    return path.resolve().is_relative_to(folder.resolve())


def in_temporary(path: Path) -> bool:
    return any(within(path, Path(d)) for d in (tempfile.gettempdir(), "/tmp", "/var/folders"))


def refuse_repository(source: Path, out: Path) -> None:
    """Real bars stay out of git: inside a repository the page may only go into the store."""
    if in_temporary(source) and in_temporary(out):
        return
    if within(out, store_root()) and not within(out, HERE):
        return
    if any((p / ".git").exists() for p in out.resolve().parents):
        raise SystemExit(f"not written: {out} is inside a repository, the prices may not go there")


def clean(x):
    """JSON has no NaN."""
    if isinstance(x, dict):
        return {k: clean(v) for k, v in x.items()}
    if isinstance(x, list):
        return [clean(v) for v in x]
    if isinstance(x, float) and not math.isfinite(x):
        return None
    return x


def read(path: Path):
    return clean(json.loads(path.read_text()))


def script(element: str, obj, kind: str) -> str:
    """One JSON block. "<" is escaped, so no text in the data can end the block."""
    text = json.dumps(obj, separators=(",", ":"), allow_nan=False).replace("<", "\\u003c")
    return f'<script type="application/json" class="{kind}" id="{element}">{text}</script>\n'


def summary(one: dict) -> dict:
    """What the list filters and sorts on, so no record is parsed before it is selected."""
    exit_ = (one.get("engine") or {}).get("exit") or {}
    return {"id": one["id"], "day": one["day"], "size": one["size"], "stock": one["stock"],
            "why": one["why"], "exit_up": exit_.get("up"),
            "patterns": sorted({p["rule"] for p in one.get("patterns") or []})}


def find_clusters(source: Path, given: Path | None) -> Path | None:
    """The run writes clusters.json with its statistics, not beside the records."""
    spots = [source / "clusters.json",
             source.parent.parent / "results" / "clusters.json",       # the layout of --check
             ROOT / "docs" / "research" / "next-level" / "results" / PLAN / "clusters.json"]
    if given:
        return given
    if in_temporary(source):                       # never mix a made-up example with real results
        spots = spots[:2]
    return next((p for p in spots if p.is_file()), None)


def fonts() -> str:
    """The site's fonts from the repository, embedded; without them the system fonts."""
    out = ""
    for family, name in (("Geist", "Geist-Variable"), ("Geist Mono", "GeistMono-Variable")):
        path = ROOT / "site" / "assets" / "fonts" / f"{name}.woff2"
        if path.is_file():
            data = base64.b64encode(path.read_bytes()).decode()
            out += (f'@font-face{{font-family:"{family}";font-weight:100 900;'
                    f'src:url(data:font/woff2;base64,{data}) format("woff2")}}\n')
    return out


def build(source: Path, out: Path | None = None, clusters: Path | None = None) -> dict:
    source = Path(source)
    out = Path(out) if out else source / "viewer.html"
    if not (source / "index.json").is_file():
        raise SystemExit(f"no index.json in {source}: not an explain folder")
    refuse_repository(source, out)
    index, blocks, missing = [], [], []
    for entry in read(source / "index.json"):
        path, after = (source / sub / f"{entry['id']}.json" for sub in ("records", "later"))
        if not path.is_file():
            missing.append(entry["id"])
            continue
        one = read(path)
        index.append(summary(one))
        blocks.append(script(f"r-{one['id']}", one, "record"))
        if after.is_file():
            then = read(after)
            if max(then.get("dates") or [""]) > LAST:
                raise SystemExit(f"not written: the later bars of {one['id']} reach past the "
                                 "development period")
            blocks.append(script(f"l-{one['id']}", then, "later"))
    small = source / "thumbs.json"                           # the neighbours' bars, by id
    if small.is_file():
        blocks += [script(f"t-{k}", v, "thumb") for k, v in read(small).items()]
    found = find_clusters(source, clusters)
    late = [r["id"] for r in index if r["day"] > LAST]
    if late:
        raise SystemExit(f"not written: {late[0]} lies after the development period")
    days = [r["day"] for r in index]
    meta = {"plan": PLAN, "dev": DEV, "first": min(days, default=None),
            "last": max(days, default=None),
            "made_up": bool(index) and all(r["stock"].startswith("SYN") for r in index)}
    blocks.append(script("index", {"meta": meta, "records": index}, "index"))
    if found:
        blocks.append(script("clusters", read(found), "clusters"))
    page = (HERE / "page.html").read_text()
    head, tail = page.split("<!--DATA-->")
    head = head.replace("/*STYLE*/", fonts() + (HERE / "page.css").read_text())
    tail = tail.replace("/*SCRIPT*/", (HERE / "page.js").read_text())
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(head + "".join(blocks) + tail)
    return {"out": out, "records": len(index), "missing": missing, "clusters": found}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("source", nargs="?", type=Path,
                        default=store_root() / "nl_results" / PLAN / "explain")
    parser.add_argument("-o", "--out", type=Path, help="default: viewer.html in the source folder")
    parser.add_argument("--clusters", type=Path, help="clusters.json of the run's results")
    args = parser.parse_args(argv)
    got = build(args.source, args.out, args.clusters)
    print(f"{got['records']} records -> {got['out']}")
    print(f"clusters: {got['clusters'] or 'none found (third tab stays empty)'}")
    if got["missing"]:
        print(f"{len(got['missing'])} records of the index have no file")


if __name__ == "__main__":
    main()
