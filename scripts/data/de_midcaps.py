"""MDAX/SDAX (and DAX, TecDAX) membership and daily prices for ext/de_midcaps. Research data only.

Usage (from the repo root of the worktree):
  python scripts/data/de_midcaps.py parse      # STOXX PDF -> clean/stoxx_*.json (needs pypdf)
  python scripts/data/de_midcaps.py match      # check the company list against the parsed names
  python scripts/data/de_midcaps.py download   # Yahoo daily bars; resumable, skips what is on disk
  python scripts/data/de_midcaps.py status     # what is on disk, what is missing
The store path can be set with QUANTDESK_DE_MIDCAPS. See ext/de_midcaps/STATE.md.
"""

import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(
    os.environ.get(
        "QUANTDESK_DE_MIDCAPS",
        "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/de_midcaps",
    )
)
RAW = ROOT / "raw" / "yahoo"
PDF = ROOT / "raw" / "stoxx" / "Historical_Index_Compositions.pdf"
COMPANIES = Path(__file__).with_name("de_midcaps_companies.txt")
UA = {"User-Agent": "research-data-client/1.0"}


def parse():
    import pypdf
    from pypdf.generic import ContentStream

    r = pypdf.PdfReader(PDF)

    def page(i):
        pg = r.pages[i - 1]
        cs = ContentStream(pg.get_contents(), r)
        rects = set()
        for a, op in cs.operations:
            if op == b"re":
                x, y, w, h = [round(float(v), 1) for v in a]
                if h > 5 and 20 < w < 400:
                    rects.add((x, y, w, h))
        txt = []

        def v(t, cm, tm, fd, fs):
            if t.strip():
                txt.append(
                    (
                        tm[4] * cm[0] + tm[5] * cm[2] + cm[4],
                        tm[4] * cm[1] + tm[5] * cm[3] + cm[5],
                        t,
                    )
                )

        pg.extract_text(visitor_text=v)
        return rects, txt

    def inside(rc, txt):
        x, y, w, h = rc
        s = [t for t in txt if x - 1 <= t[0] < x + w - 1 and y - 1 <= t[1] < y + h - 1]
        s.sort(key=lambda t: (-round(t[1]), t[0]))
        lines = {}
        for t in s:
            lines.setdefault(round(t[1]), []).append(t[2])
        return [re.sub(r"\s+", " ", "".join(v)).strip() for v in lines.values()]

    def section(pages):
        events = []
        cur = None
        for p in pages:
            rects, txt = page(p)
            dc = sorted(
                [c for c in rects if 38 <= c[0] <= 41 and 60 < c[2] < 75], key=lambda c: -c[1]
            )

            def col(lo, hi, rects=rects):
                return [c for c in rects if lo <= c[0] < hi and c[3] < 40]

            dels = col(200, 220)
            adds = col(355, 375)
            ann = [c for c in rects if 105 <= c[0] < 113]
            hdr = [
                c
                for c in dc
                if "change" in " ".join(inside(c, txt)) or "Date" in " ".join(inside(c, txt))
            ]
            if not hdr:
                continue
            top = min(h[1] for h in hdr)
            dated = []
            for d in dc:
                if d in hdr:
                    continue
                dtxt = " ".join(inside(d, txt))
                m = re.search(r"\d\d\.\d\d\.\d{4}", dtxt)
                if m:
                    dated.append(
                        (
                            d,
                            m.group(0),
                            "".join(
                                t
                                for c in ann
                                if abs(c[1] - d[1]) < 1 and abs(c[3] - d[3]) < 1
                                for t in inside(c, txt)
                            ).replace(" ", ""),
                        )
                    )
            rows = sorted(
                [
                    (c[1] + c[3] / 2, k, c)
                    for k, cl in (("del", dels), ("add", adds))
                    for c in cl
                    if c[1] + c[3] <= top + 1
                ],
                key=lambda r: -r[0],
            )
            made = {}
            for mid, key, c in rows:
                n = " ".join(inside(c, txt))
                if not n or n in ("-", "Deletion", "Addition"):
                    continue
                hit = [x for x in dated if x[0][1] <= mid < x[0][1] + x[0][3]]
                if hit:
                    d, date, at = hit[0]
                    if date + str(d[1]) not in made:
                        cur = {"date": date, "ann": at, "del": [], "add": [], "page": p}
                        made[date + str(d[1])] = cur
                        events.append(cur)
                    made[date + str(d[1])][key].append(n)
                elif cur is not None:
                    cur[key].append(n)
        return events

    def initial(p, ymax_only=True):
        rects, txt = page(p)
        hdr = [c for c in rects if 38 <= c[0] <= 41 and 60 < c[2] < 75]
        names = []
        for c in rects:
            if c[2] > 90 and c[3] < 40 and (not hdr or c[1] > max(h[1] + h[3] for h in hdr) - 1):
                n = " ".join(inside(c, txt))
                if n and "Initial" not in n:
                    names.append(n)
        return names

    events = {
        k: section(range(a, b + 1))
        for k, a, b in [("DAX", 3, 5), ("TECDAX", 6, 8), ("MDAX", 9, 18), ("SDAX", 19, 32)]
    }
    init = {
        "DAX": initial(3),
        "TECDAX": initial(6),
        "MDAX": initial(9),
        "SDAX": initial(19),
        "SDAX2002": initial(22),
    }
    (ROOT / "clean" / "stoxx_events.json").write_text(
        json.dumps(events, indent=1, ensure_ascii=False)
    )
    (ROOT / "clean" / "stoxx_initial.json").write_text(
        json.dumps(init, indent=1, ensure_ascii=False)
    )


def norm(n):
    s = n.lower()
    for a, b in (("ü", "u"), ("ö", "o"), ("ä", "a"), ("é", "e"), ("ß", "ss")):
        s = s.replace(a, b)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def companies():
    """name -> {pats, stems}. A line is `name|regex on the normalised STOXX name|ticker stems`."""
    out = {}
    for line in COMPANIES.read_text().splitlines():
        name, _, rest = line.partition("|")
        pat, _, stems = rest.rpartition("|")
        if not pat:
            continue
        c = out.setdefault(name, {"pats": [], "stems": []})
        c["pats"].append(re.compile(pat))
        c["stems"] += [x for x in stems.split() if x not in c["stems"]]
    return out


def match(raw, comp):
    """Companies named in one STOXX cell (some cells hold several)."""
    n = norm(raw)
    hits = sorted(
        (m.start(), name) for name, c in comp.items() for p in c["pats"] for m in [p.search(n)] if m
    )
    return list(dict.fromkeys(h for _, h in hits))


def raw_names():
    events = json.loads((ROOT / "clean" / "stoxx_events.json").read_text())
    init = json.loads((ROOT / "clean" / "stoxx_initial.json").read_text())
    names = set()
    for v in init.values():
        names |= set(v)
    for v in events.values():
        for x in v:
            names |= set(x["del"]) | set(x["add"])
    return names


def wanted():
    comp = companies()
    return comp, sorted({m for r in raw_names() for m in match(r, comp)})


def get(sym, prov, fails):
    path = RAW / f"{sym}.json"
    none = RAW / f"{sym}.json.none"
    if path.exists():
        return json.loads(path.read_text())
    if none.exists():
        return None
    time.sleep(1.2)
    url = (
        f"https://query1.finance.yahoo.com/v8/finance/chart/{sym}"
        "?period1=0&period2=1798200000&interval=1d&events=div,splits"
    )
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        if e.code in (403, 429):
            sys.exit(f"refused ({e.code}) at {sym}: stop, do not work around it")
        if e.code == 404:
            none.touch()
        else:
            print("http", e.code, sym)
        return None
    except OSError as e:
        fails.append(sym)
        print("err", sym, e)
        if len(fails) > 20:
            sys.exit("too many errors")
        return None
    j = json.loads(body)
    res = (j.get("chart", {}).get("result") or [None])[0]
    if not res or not res.get("timestamp"):
        none.touch()
        return None
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(path)  # never a half-written series
    prov.write(
        json.dumps(
            {
                "url": url,
                "file": f"raw/yahoo/{sym}.json",
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "retrieved_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        + "\n"
    )
    prov.flush()
    return j


def nbars(j):
    if not j:
        return 0
    return sum(1 for c in j["chart"]["result"][0]["indicators"]["quote"][0]["close"] if c)


def download():
    RAW.mkdir(parents=True, exist_ok=True)
    comp, names = wanted()
    fails = []
    with open(ROOT / "provenance.jsonl", "a") as prov:
        for k, name in enumerate(names):
            stems = comp[name]["stems"]
            if not any(nbars(get(s + ".DE", prov, fails)) > 750 for s in stems):
                for suffix in (".HM", ".DU", ".F", ".MU"):
                    if nbars(get(stems[0] + suffix, prov, fails)) > 750:
                        break
            if k % 25 == 0:
                print(k, len(names), name, flush=True)
    print("done", flush=True)


def status():
    comp, names = wanted()
    have, tried, todo = [], [], []
    for name in names:
        syms = [s + x for s in comp[name]["stems"] for x in (".DE", ".HM", ".DU", ".F", ".MU")]
        if any((RAW / f"{s}.json").exists() for s in syms):
            have.append(name)
        elif any((RAW / f"{s}.json.none").exists() for s in syms):
            tried.append(name)
        else:
            todo.append(name)
    print(f"companies {len(names)}: with a series {len(have)},", end=" ")
    print(f"asked and none {len(tried)}, not asked {len(todo)}")
    for label, rows in (("SERIES", have), ("NONE", tried), ("NOT ASKED", todo)):
        print(f"--- {label} ({len(rows)}):", "; ".join(rows))


WIKI = ROOT / "raw" / "wiki" / "companies"


def slug(name):
    return norm(name).replace(" ", "_")[:60]


def wiki_links():
    """STOXX-like label -> article title, from the saved index pages."""
    out = {}
    for f in (ROOT / "raw" / "wiki").glob("*.wikitext"):
        for target, label in re.findall(r"\[\[([^\]|#]+)(?:\|([^\]]*))?\]\]", f.read_text()):
            out.setdefault(norm(label or target), target)
    return out


def wiki_get(query, prov):
    base = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "prop": "revisions",
        "rvprop": "content|timestamp|ids",
        "rvslots": "main",
        "redirects": "1",
    }
    url = "https://de.wikipedia.org/w/api.php?" + urllib.parse.urlencode(base | query)
    time.sleep(8)  # the API refused (429) at one request per 1.2 s
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=90) as r:
            body = r.read()
    except urllib.error.HTTPError as e:
        sys.exit(f"wikipedia answered {e.code}: stop; Retry-After {e.headers.get('Retry-After')}")
    return url, json.loads(body)


def save_article(name, page, url, prov):
    path = WIKI / f"{slug(name)}.json"
    body = json.dumps(page, ensure_ascii=False).encode()
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(body)
    tmp.replace(path)
    prov.write(
        json.dumps(
            {
                "url": url,
                "file": f"raw/wiki/companies/{path.name}",
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "retrieved_utc": dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            }
        )
        + "\n"
    )
    prov.flush()


COMPANY_WORDS = re.compile(r"Aktiengesellschaft|Unternehmen|ISIN|Aktie|Konzern|GmbH")


def wiki():
    """One German Wikipedia article per company entry (ISIN and exit facts). Resumable.

    First the titles in batches of 40 (linked title, else the company name), then a search
    for each name still without an article."""
    WIKI.mkdir(parents=True, exist_ok=True)
    comp, names = wanted()
    links = {}
    for label, target in wiki_links().items():
        for name in match(label, comp):
            links.setdefault(name, target)
    todo = [n for n in names if not (WIKI / f"{slug(n)}.json").exists()]
    title_of = {n: links.get(n) or re.sub(r"\(.*?\)", "", n.split(" / ")[0]).strip() for n in todo}
    with open(ROOT / "provenance.jsonl", "a") as prov:
        for k in range(0, len(todo), 40):
            group = todo[k : k + 40]
            query = {"titles": "|".join(title_of[n] for n in group)}
            pages, renamed, more = {}, {}, {}
            while True:  # long answers come in several parts
                url, j = wiki_get(query | more, prov)
                q = j.get("query", {})
                for r in q.get("normalized", []) + q.get("redirects", []):
                    renamed[r["from"]] = r["to"]
                for page in q.get("pages", []):
                    if page.get("revisions"):
                        pages[page["title"]] = page
                more = j.get("continue")
                if not more:
                    break
            for name in group:
                title = title_of[name]
                for _ in range(3):
                    title = renamed.get(title, title)
                page = pages.get(title)
                if page and COMPANY_WORDS.search(page["revisions"][0]["slots"]["main"]["content"]):
                    save_article(name, page, url, prov)
            print("titles", k + len(group), len(todo), flush=True)
        for name in [n for n in todo if not (WIKI / f"{slug(n)}.json").exists()]:
            term = re.sub(r"\(.*?\)", "", name.split(" / ")[0]).strip() + " Unternehmen"
            url, j = wiki_get({"generator": "search", "gsrlimit": "1", "gsrsearch": term}, prov)
            found = [p for p in j.get("query", {}).get("pages", []) if p.get("revisions")]
            save_article(name, found[0] if found else {"missing": True}, url, prov)
            print("search", name, flush=True)
    print("done", flush=True)


def iso(d):
    return f"{d[6:10]}-{d[3:5]}-{d[:2]}"


def membership():
    """Spells (index, company, from, to); `to` = effective day of the deletion (first day out)."""
    comp = companies()
    events = json.loads((ROOT / "clean" / "stoxx_events.json").read_text())
    init = json.loads((ROOT / "clean" / "stoxx_initial.json").read_text())
    start = {
        "DAX": "1987-12-30",
        "TECDAX": "2003-03-24",
        "MDAX": "1994-04-11",
        "SDAX": "1999-06-21",
    }
    spells, issues = [], []
    for index, evs in events.items():
        open_ = {}
        for raw in init[index]:
            for n in match(raw, comp):
                open_[n] = start[index]
        evs = sorted(evs, key=lambda e: iso(e["date"]))
        restarted = False
        for e in [*evs, {"date": "31.12.2999", "del": [], "add": []}]:
            day = iso(e["date"])
            if index == "SDAX" and not restarted and day > "2002-06-24":
                # the index was cut to 50 and relisted in full on 24 June 2002
                new = {n for raw in init["SDAX2002"] for n in match(raw, comp)}
                for n in [n for n in open_ if n not in new]:
                    spells.append((index, n, open_.pop(n), "2002-06-24"))
                for n in new:
                    open_.setdefault(n, "2002-06-24")
                restarted = True
            for raw in e["del"]:
                for n in match(raw, comp):
                    if n in open_:
                        spells.append((index, n, open_.pop(n), day))
                    else:
                        issues.append((index, day, "deletion of a non-member", n))
            for raw in e["add"]:
                for n in match(raw, comp):
                    if n in open_:
                        issues.append((index, day, "addition of a member", n))
                    else:
                        open_[n] = day
        spells += [(index, n, s, "") for n, s in open_.items()]
    spells.sort()
    merged = []
    for s in spells:
        last = merged[-1] if merged else None
        if last and last[:2] == list(s[:2]) and last[3] == s[2]:
            last[3] = s[3]
        else:
            merged.append(list(s))
    return [s for s in merged if s[2] != s[3]], issues


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "match":
        comp = companies()
        print("unmatched:", [r for r in sorted(raw_names()) if not match(r, comp)])
    else:
        {"parse": parse, "download": download, "status": status, "wiki": wiki}[cmd]()
