# ruff: noqa: E501
"""Matches of the ten football clubs with a coin on Binance, from openfootball (public domain), with kick-off in UTC.

    python club_matches.py <folder with the six repositories> <output.csv>

Files give no time zone. Reading tried here: European cups in Central European time, everything else in the local time of the
league (Brazil: Sao Paulo). `club_count.py` tests it on the coins' own trading volume.
"""

import re
import sys
from pathlib import Path

import pandas as pd

CLUBS = {
    "PSG": r"^Paris Saint-Germain( FC)?$", "BAR": r"^(FC )?Barcelona$", "JUV": r"^Juventus( FC| Turin)?$", "LAZIO": r"^(SS |S\.S\. )?Lazio( Roma)?$",
    "PORTO": r"^FC Porto$", "SANTOS": r"^Santos( FC)?$", "ACM": r"^(AC )?Milano?$", "CITY": r"^Manchester City( FC)?$",
    "ATM": r"^(Club )?Atl[ée]tico (de )?Madrid$", "ASR": r"^AS Roma$",
}
FILES = [
    ("champions-league/20*/*.txt", "Europe/Paris", "europe"), ("espana/20*/1-*.txt", "Europe/Madrid", "league"), ("espana/20*/cup.txt", "Europe/Madrid", "cup"),
    ("italy/20*/1-*.txt", "Europe/Rome", "league"), ("italy/20*/cup.txt", "Europe/Rome", "cup"), ("england/20*/1-*.txt", "Europe/London", "league"),
    ("england/20*/*cup.txt", "Europe/London", "cup"), ("europe/france/*_fr1.txt", "Europe/Paris", "league"), ("europe/france/*_frcup.txt", "Europe/Paris", "cup"),
    ("europe/portugal/*_pt1.txt", "Europe/Lisbon", "league"), ("europe/portugal/*_ptcup.txt", "Europe/Lisbon", "cup"),
    ("south-america/brazil/*_br1.txt", "America/Sao_Paulo", "league"), ("south-america/brazil/*_br2.txt", "America/Sao_Paulo", "league"), ("south-america/brazil/*cup.txt", "America/Sao_Paulo", "cup"),
]
MONTH = {m: i + 1 for i, m in enumerate("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())}
DAY = re.compile(r"^\s*(?:Mon|Tue|Wed|Thu|Fri|Sat|Sun)\s+([A-Z][a-z]{2})[ /](\d{1,2})(?:\s+(\d{4}))?\s*$")
CLOCK = re.compile(r"^\s*(\d{1,2}):(\d{2})(?:\s+UTC[+-]?\d*)?\s+")
SCORE = r"(?:\d+-\d+(?: pen\.| a\.e\.t\.)?\s*)+(?:\([^)]*\))?"


def teams(text):
    text = re.sub(r"\s+@ .*$", "", text)
    text = re.sub(r"\[[^\]]*\]", " ", text)
    if re.search(r"\sv\s", text):
        a, b = re.split(r"\s+v\s+", text, maxsplit=1)
        b = re.split(r"\s{2,}|\s+\d+-\d+", b.strip())[0]
    else:
        m = re.split(rf"\s+{SCORE}\s*", text, maxsplit=1)
        if len(m) != 2:
            return None
        a, b = m[0], re.split(r"\s{2,}", m[1].strip())[0]
    return [re.sub(r"\s*\([A-Z]{3}\)\s*$", "", x).strip() for x in (a, b)]


def read(path, zone, sort):
    lines = path.read_text(encoding="utf-8").splitlines()
    head = next((x for x in lines if x.startswith("# Date")), "")
    y0 = int(re.search(r"(20\d\d)", re.sub(r".*/", "", str(path)) if "south" in str(path) or "europe/" in str(path) else path.parent.name).group(1))
    m = re.search(r"# Date\s+\w{3} (\w{3}) \d+", head)
    m0 = MONTH[m[1]] if m else 7
    day = clock = None
    for x in lines:
        d = DAY.match(x)
        if d:
            mo = MONTH[d[1]]
            day = (int(d[3]) if d[3] else (y0 if mo >= m0 else y0 + 1), mo, int(d[2]))
            clock = None
            continue
        c = CLOCK.match(x)
        rest = x[c.end():] if c else x
        if c:
            clock = (int(c[1]), int(c[2]))
        if day is None or not rest.strip() or x.lstrip()[:1] in "(#=▪":
            continue
        t = teams(rest.strip())
        if not t:
            continue
        for coin, name in CLUBS.items():
            if any(re.match(name, y) for y in t):
                yield {"coin": coin, "file": path.name if "europe/" in str(path) else f"{path.parent.name}/{path.name}", "sort": sort, "zone": zone,
                       "day": pd.Timestamp(*day), "clock": f"{clock[0]:02d}:{clock[1]:02d}" if clock else None, "home": t[0], "away": t[1], "off": bool(re.search(r"\[(postponed|cancelled|awarded|abandoned)", x))}


def main():
    root, rows = Path(sys.argv[1]), []
    for pattern, zone, sort in FILES:
        for p in sorted(root.glob(pattern)):
            y = re.search(r"20\d\d", p.name if ("europe/" in str(p) or "south" in str(p)) else p.parent.name)
            if y and int(y[0]) >= 2020 and "-full" not in p.name:
                rows += list(read(p, zone, sort))
    t = pd.DataFrame(rows)
    local = pd.to_datetime(t.day.dt.strftime("%Y-%m-%d ") + t.clock.fillna("12:00"))
    t["utc"] = pd.concat([local[t.zone == z].dt.tz_localize(z).dt.tz_convert("UTC") for z in t.zone.unique()]).sort_index()
    t = t.sort_values(["coin", "utc"]).drop_duplicates(["coin", "day", "home", "away"])
    t.to_csv(sys.argv[2], index=False)
    print("matches", len(t), "without a clock", int(t.clock.isna().sum()), "marked as put off or cancelled", int(t.off.sum()))
    print(t.groupby(["coin", t.utc.dt.year]).size().unstack(fill_value=0).to_string())
    print(t.groupby(["coin", "sort"]).size().unstack(fill_value=0).to_string())
    gap = t.groupby("coin").utc.diff().dt.total_seconds() / 3600
    print("two matches of a club within 48 hours:", int((gap < 48).sum()))
    print("clocks by zone:")
    for z, g in t[t.sort != "europe"].groupby("zone"):
        s = g.day.dt.month.isin([4, 5, 8, 9])
        print(z, "summer", g[s].clock.value_counts().head(6).to_dict(), "winter", g[g.day.dt.month.isin([11, 12, 1, 2])].clock.value_counts().head(6).to_dict())
    print("cups of Europe", t[t.sort == "europe"].clock.value_counts().head(8).to_dict())


if __name__ == "__main__":
    main()
