# ruff: noqa
"""masters-r09: names of listed companies in the printed Federal Register. Counts and lists only, no price beyond the 5 million line."""
import re, sys, glob
import pandas as pd

END = r"\b(inc|corp|corporation|co|company|companies|ltd|limited|plc|llc|lp|l p|holdings?|group|the|nv|n v|sa|s a|ag|se|trust|new|de|class [abc]|incorporated|international|enterprises|com)\b"


def norm(s):
    s = re.sub(r"[^a-z0-9& ]", " ", re.sub(r"\(.*?\)", " ", s.lower().replace("'", "")))
    return re.sub(r"\s+", " ", re.sub(END, " ", s)).strip()


def listed(path, year):
    d = pd.read_parquet(path); d = d[(d.y == year) & ~d.category.astype(str).str.contains("ETF|ETN|Fund|Preferred|Warrant", case=False)]
    d["n"] = d.name.map(norm); return d[d.n.str.len() >= 4].drop_duplicates("n").set_index("n")


def docs(path):
    x = open(path, encoding="utf8", errors="replace").read()
    for k in re.findall(r"<(RULE|PRORULE|NOTICE)>(.*?)</\1>", x, re.S):
        b = k[1]; g = lambda t: re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", (re.search(rf"<{t}[^>]*>(.*?)</{t}>", b, re.S) or [None, ""])[1])).strip()
        yield k[0], g("AGENCY") or g("SUBAGY"), g("SUBJECT"), (re.search(r"Filed ([0-9-–]+; *[0-9:]+ *[ap]m)", b) or [None, ""])[1], re.sub(r"\s+", " ", re.sub("<[^>]+>", " ", b))


if __name__ == "__main__":
    out = []
    for f in sorted(glob.glob(sys.argv[2] + "/FR-*.xml")):
        L = listed(sys.argv[1], int(f[-14:-10])); n = 0; hit = 0
        rx = re.compile(r"(?<![a-z0-9&])(" + "|".join(re.escape(k) for k in sorted(L.index, key=len, reverse=True)) + r")(?![a-z0-9&]) (?:s )?(?=(?:inc|corp|corporation|co|company|companies|ltd|limited|plc|llc|lp|holdings|group|nv|incorporated|international|enterprises|pharma|pharmaceuticals|laboratories|bank)\b)")
        for kind, ag, sub, filed, text in docs(f):
            n += 1; t = re.sub(r"\s+", " ", re.sub(r"[^a-z0-9& ]", " ", text.lower())); h = {m.group(1) for m in rx.finditer(t)}
            if h: hit += 1
            for k in h: out.append((f[-14:-4], kind, ag[:40], sub[:90], filed, L.ticker[k], L.name[k][:30]))
        print(f[-14:-4], "documents", n, "with a listed name", hit)
    o = pd.DataFrame(out, columns=["day", "kind", "agency", "subject", "filed", "ticker", "name"]); o.to_csv(sys.argv[2] + "/fr_hits.csv", index=False)
    print(len(o), "pairs of document and company")
    s = o.sample(min(50, len(o)), random_state=9092)
    for r in s.itertuples(): print(r.day, r.kind, "|", r.agency, "|", r.subject, "|", r.filed, "|", r.ticker, r.name)
