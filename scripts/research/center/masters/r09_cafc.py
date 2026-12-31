# ruff: noqa
"""masters-r09: counts and samples from the public list of opinions of the Court of Appeals for the Federal Circuit.
The list page's own table request, robots.txt "Disallow:" empty (read 31 December 2026). Only counts and samples; no price is read here."""
import html, json, random, re, sys, time, urllib.parse, urllib.request
from pathlib import Path

PAGE = "https://www.cafc.uscourts.gov/home/case-information/opinions-orders/"
AJAX = "https://www.cafc.uscourts.gov/wp-admin/admin-ajax.php?action=get_wdtable&table_id=1"
COLS = ["Release_Date", "Appeal_Number", "Origin", "Document_Type", "Case_Name", "Status", "File_Path"]
H = {"User-Agent": "research-reader/1.0"}


def nonce(page):
    m = re.search(r'id="wdtNonceFrontendServerSide_1"[^>]*value="([^"]+)"', page) or re.search(r'wdtNonce[^>]*value="([^"]+)"', page)
    return m.group(1)


def ask(key, start=0, length=1, dates="|", origin="", kind=""):
    f = {"draw": 1, "start": start, "length": length, "search[value]": "", "search[regex]": "false", "order[0][column]": 0, "order[0][dir]": "asc", "wdtNonce": key, "sRangeSeparator": "|"}
    for i, c in enumerate(COLS):
        f |= {f"columns[{i}][data]": i, f"columns[{i}][name]": c, f"columns[{i}][searchable]": "true", f"columns[{i}][orderable]": "true",
              f"columns[{i}][search][value]": {0: dates, 2: origin, 3: kind}.get(i, ""), f"columns[{i}][search][regex]": "false"}
    r = urllib.request.Request(AJAX, urllib.parse.urlencode(f).encode(), H)
    time.sleep(2)
    with urllib.request.urlopen(r, timeout=60) as a:
        return json.loads(a.read())


if __name__ == "__main__":
    out = Path(sys.argv[1])
    key = nonce((out / "cafc_home.html").read_text())
    x = ask(key, 0, 2)
    print(x["recordsTotal"], x["recordsFiltered"], x["data"])
    x = ask(key, 0, 2, dates="01/01/2019|12/31/2019", origin="DCT")
    print(x["recordsTotal"], x["recordsFiltered"], x["data"])
