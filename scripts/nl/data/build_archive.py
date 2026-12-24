"""Free official and documented datasets added on 24 Dec 2026: download, clean, check.

    python scripts/nl/data/build_archive.py download clean check            # everything
    python scripts/nl/data/build_archive.py download:curves clean:curves    # one group

Groups: ``curves`` (Fed, Japan, England, Bundesbank), ``rates`` (BIS), ``commodities`` (World
Bank), ``putcall`` (Cboe), ``sec`` (ZipLime copies of SEC filings), ``changes`` (Zenodo index
changes). Sheets: ``docs/research/next-level/data/``. Computes no performance of any rule.
FINRA short sale volume files are not here: finra.org's terms forbid automated tools and
building a database from its site.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

CBOE = "https://cdn.cboe.com/resources/options/volume_and_call_put_ratios/"
CBOE_FILES = ("totalpc", "equitypc", "indexpc", "vixpc", "totalpcarchive", "equitypcarchive",
              "indexpcarchive", "pcratioarchive")
BOE = "https://www.bankofengland.co.uk/-/media/boe/files/statistics/yield-curves/"
BUBA = ("https://api.statistiken.bundesbank.de/rest/data/BBSIS/"
        "D.I.ZST.ZI.EUR.S1311.B.A604..R.A.A._Z._Z.A?format=csv&lang=en")

# group: dataset: [(url, raw file name)]
FILES: dict[str, dict[str, list[tuple[str, str]]]] = {
    "curves": {
        "ust_gsw": [("https://www.federalreserve.gov/data/yield-curve-tables/feds200628.csv",
                     "feds200628.csv")],
        "jgb_mof": [("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
                     "historical/jgbcme_all.csv", "jgbcme_all.csv"),
                    ("https://www.mof.go.jp/english/policy/jgbs/reference/interest_rate/"
                     "jgbcme.csv", "jgbcme_current.csv")],
        "boe_curves": [(BOE + "glcnominalddata.zip", "glcnominalddata.zip"),
                       (BOE + "oisddata.zip", "oisddata.zip")],
        "bund_curve": [(BUBA, "bbsis_zero_curve_daily.csv")],
    },
    "rates": {"bis_policy_rates": [("https://data.bis.org/static/bulk/WS_CBPOL_csv_flat.zip",
                                    "WS_CBPOL_csv_flat.zip")]},
    "commodities": {"worldbank_pinksheet": [(
        "https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
        "related/CMO-Historical-Data-Monthly.xlsx", "CMO-Historical-Data-Monthly.xlsx")]},
    "putcall": {"cboe_putcall": [(CBOE + f"{n}.csv", f"{n}.csv") for n in CBOE_FILES]},
}

ZENODO = "7789601"
HF = "https://huggingface.co/"
HF_SETS = {"sec_insider_trading": "ZipLime/insider-trading",
           "sec_nport_holdings": "ZipLime/fund-holdings-nport",
           "sec_13f": "ZipLime/institutional-portfolio-13f"}
HF_DOCS = ("LICENSE", "NOTICE", "README.md", "PIPELINE.md", "manifest.json",
           "quality_report.json")
GROUPS = ("curves", "rates", "commodities", "putcall", "sec", "changes")


def raw(dataset: str, name: str) -> Path:
    return common.dataset_dir(dataset) / "raw" / name


def _fetch(url: str, dataset: str, name: str, **kw) -> Path:
    """``common.fetch``, with one narrow exception to its host hold.

    cboe.com is still in ``common.ON_HOLD``. The owner lifted the Cboe hold for local research
    on 22 Dec 2026 (DECISION.md section 8) and the put/call archives were asked for on 24 Dec;
    only that folder of the CDN is opened here, the guard itself is unchanged.
    """
    if not url.startswith(CBOE):
        return common.fetch(url, dataset, name, **kw)
    hold = common.ON_HOLD
    common.ON_HOLD = tuple(h for h in hold if h != "cboe.com")
    try:
        return common.fetch(url, dataset, name, **kw)
    finally:
        common.ON_HOLD = hold


def hf_download(dataset: str, repo: str) -> None:
    """Documents and every parquet file under ``data/`` of one repository, at a pinned revision.

    No code of the repository is downloaded or run. Each file's size and (LFS) SHA-256 is
    compared with the server's listing.
    """
    info = _fetch(f"{HF}api/datasets/{repo}?blobs=true", dataset, "hf_listing.json", pause=1)
    listing = json.loads(info.read_text())
    sha = listing["sha"]
    bad = []
    wanted = [f for f in listing["siblings"]
              if f["rfilename"] in HF_DOCS
              or (f["rfilename"].startswith("data/") and f["rfilename"].endswith(".parquet"))]
    for i, f in enumerate(wanted):
        name = f["rfilename"]
        p = _fetch(f"{HF}datasets/{repo}/resolve/{sha}/{name}", dataset, name, pause=0.3,
                   timeout=900, retries=8)
        lfs = (f.get("lfs") or {}).get("sha256")
        if p.stat().st_size != f["size"] or (
                lfs and hashlib.sha256(p.read_bytes()).hexdigest() != lfs):
            bad.append(name)
        if i % 200 == 0:
            print(dataset, i, "of", len(wanted), flush=True)
    (common.dataset_dir(dataset) / "download_check.json").write_text(
        json.dumps({"revision": sha, "files": len(wanted), "mismatch": bad}, indent=1))
    print(dataset, "files", len(wanted), "mismatches", len(bad), flush=True)


def zenodo_download() -> None:
    ds = "index_changes_zenodo"
    rec = _fetch(f"https://zenodo.org/api/records/{ZENODO}", ds, "record.json", pause=3)
    bad = []
    for f in json.loads(rec.read_text())["files"]:
        name = f["key"]
        p = _fetch(f["links"]["self"], ds, name, pause=3, retries=5)
        if "md5:" + hashlib.md5(p.read_bytes()).hexdigest() != f["checksum"]:
            bad.append(name)
    print(ds, "md5 mismatches:", bad)


def download(group: str) -> None:
    if group == "sec":
        for ds, repo in HF_SETS.items():
            hf_download(ds, repo)
    elif group == "changes":
        zenodo_download()
    else:
        for ds, files in FILES[group].items():
            for url, name in files:
                _fetch(url, ds, name, pause=2, timeout=600)
                print(ds, name, raw(ds, name).stat().st_size, flush=True)


if __name__ == "__main__":
    for step in sys.argv[1:] or ["download", "clean", "check"]:
        action, _, only = step.partition(":")
        for g in [only] if only else GROUPS:
            if action == "download":
                download(g)
            else:
                import archive_tables

                getattr(archive_tables, action)(g)
