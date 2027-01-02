# ruff: noqa: E501
"""Round masters-r13: the lot, and the only door to returns.

THE LOT. Time is cut into half years, January to June and July to December, 2009 to 2021. Of the two halves of each year one is for
learning, one is left alone, so every year and every weather is in both parts. The season is balanced too: six or seven of the thirteen
learning halves begin in January (a silence belongs to a calendar month, so the season must not be left to a coin).

WHAT BELONGS TO A HALF is the RETURN, not the case. A holding month r runs from the close of the fourth session of r to the close of
the fourth session of r + 1. A company chosen in May and held for three months earns May and June in one half and July in the other;
the learning part sees only its own months. So no return of the part left alone can be seen in the workshop, whatever is held.
What still leaks: the same case can stand in both halves, and a good June tells a little about July. The check therefore shows
the months of a left-alone block that come from cases chosen in the block before (its first two) apart from the rest.
Known before: purchases of 2009 to 2021 were read here by five screens, both halves alike (ev02, ev56, US08, US18, discovery D1);
and a printed paper counts a joint score of insiders on US shares from 2003 to 2021, so for the joint question no half is unseen.

THE SEED is the full name of the commit that brought this very file, found by the program itself: the last commit that changed it. So
nobody chooses it, an empty commit does not change it, and a list written by hand does not fit. Program first, then the draw, once:

    python r13_halves.py draw      writes r13_halves.csv beside this file; refuses if this file is not committed as it stands, or if a
                                   list was ever committed before
    python r13_halves.py show      the halves

THE DOOR. Returns are given out only when the list itself is committed, and has one history: brought once, never changed. "learning"
reads prices of learning months only. "alone" asks for the name of the commit that holds the plan of the one check, leaves a mark beside
this file before it reads, and refuses when the mark is there. 2022 and later are never read: the last holding month is November 2021.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

sys.path.insert(0, str(Path(__file__).parent))
import r13_ground as G  # noqa: E402

HERE = Path(__file__).resolve()
LIST = HERE.with_name("r13_halves.csv")
CHECK = HERE.with_name("r13_check.py")                 # does not exist before the rule stands
MARK = HERE.with_name("r13_check_opened.txt")
YEARS = range(2009, 2022)
LAST_MONTH = 2021 * 12 + 10


def git(*a: str) -> bytes:
    return subprocess.run(["git", "-C", str(HERE.parent), *a], capture_output=True, check=True).stdout


def committed(commit: str, file: Path) -> bool:
    """Does this commit hold this file, byte for byte?"""
    name = git("ls-files", "--full-name", file.name).decode().strip()
    try:
        return bool(name) and git("show", f"{commit}:{name}") == file.read_bytes()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return False


def history(file: Path, *where: str) -> list[str]:
    """Commits that changed this file, on this branch or, with "--all", on any."""
    return git("log", *where, "--format=%H", "--", file.name).decode().split()


def seed_of_program() -> str:
    """The last commit that changed this file, and only if it holds the file as it stands."""
    s = git("log", "-1", "--format=%H", "--", HERE.name).decode().strip()
    if not s or not committed(s, HERE):
        raise SystemExit("this program is not committed as it stands")
    return s


def draw(seed: str) -> pd.DataFrame:
    """Six or seven years, by lot, give their first half to learning, the others their second."""
    def number(key: object) -> str:
        return hashlib.sha256(f"{seed}:masters-r13:{key}".encode()).hexdigest()

    january = set(sorted(YEARS, key=number)[:6 + int(number("six or seven"), 16) % 2])
    rows = []
    for y in YEARS:
        first = y in january
        rows += [(f"{y}-01", "learning" if first else "alone", seed), (f"{y}-07", "alone" if first else "learning", seed)]
    return pd.DataFrame(rows, columns=["block_from", "half", "seed"])


def lot() -> pd.DataFrame:
    """The list on file, refused if it is missing or not what the commit of this program gives."""
    if not LIST.exists():
        raise SystemExit("no lot on file: commit the program, then `draw`")
    q = pd.read_csv(LIST, dtype=str)
    if not q.equals(draw(seed_of_program()).astype(str)):
        raise SystemExit("the lot on file is not the lot drawn with the commit of this program")
    return q


def settled() -> pd.DataFrame:
    """The list, drawn and committed once."""
    q, h = lot(), history(LIST)
    if len(h) != 1 or not committed(h[0], LIST):
        raise SystemExit("the list of the halves must be committed, once and for all, before a return is read")
    return q


def months(half: str, q: pd.DataFrame | None = None) -> list[int]:
    """Holding months (year * 12 + month - 1) of one half."""
    q = lot() if q is None else q
    out = []
    for b in q.block_from[q.half == half]:
        y, m = (int(x) for x in b.split("-"))
        out += [y * 12 + m - 1 + h for h in range(6)]
    return sorted(x for x in out if x <= LAST_MONTH)


def ending_loss(tickers: pd.Series, day: pd.Series, fell: pd.Series) -> np.ndarray:
    """What a holder loses beyond the last price, by the reason on file (the desk's table by_reason_v1): bankruptcy all of it,
    thrown out by the exchange 55%, a deal nothing; no reason on file 30% if the share had halved in the month, else nothing."""
    a = pd.read_parquet(G.SHARES / "actions.parquet", columns=["date", "action", "ticker"])
    a = a[a.ticker.isin(set(tickers)) & a.action.isin(["bankruptcyliquidation", "regulatorydelisting", "acquisitionby", "acquisitioncash", "acquisitionstock", "mergerto", "voluntarydelisting"])]
    a["date"] = pd.to_datetime(a.date)
    j = pd.DataFrame({"ticker": tickers.to_numpy(), "day": day.to_numpy()}).reset_index(names="n").merge(a, on="ticker")
    j = j[(j.date - j.day).dt.days.between(-10, 30)]
    kinds = j.groupby("n").action.agg(set).reindex(range(len(tickers)))
    return np.array([(-.30 if f else 0.) if not isinstance(k, set) else -1. if "bankruptcyliquidation" in k else -.55 if "regulatorydelisting" in k else 0.
                     for k, f in zip(kinds, fell, strict=True)])


def read(out: Path, want: list[int]) -> pd.DataFrame:
    """Return of each share in each wanted holding month. Rows months, columns tickers. Go through `returns`: once the lot is on
    file this refuses every month of the half left alone unless the check has been opened."""
    if LIST.exists() and not MARK.exists() and not set(want) <= set(months("learning", lot())):
        raise SystemExit("months of the half left alone are asked for")
    c = pd.read_parquet(out / "days.parquet").set_index("m").fill
    want = [m for m in want if m in c.index and m + 1 in c.index and m <= LAST_MONTH]
    d = G.days()
    span = {m: d[(d >= c[m]) & (d <= c[m + 1])] for m in want}
    need = sorted({x.date() for v in span.values() for x in v})
    if need[-1].year > 2021:
        raise SystemExit("a closed year is asked for")
    t = G.names().ticker.tolist()
    p = ds.dataset(str(G.SHARES / "stocks.parquet")).to_table(columns=["ticker", "date", "closeadj"], filter=ds.field("date").isin(pa.array(need, type=pa.date32())) & ds.field("ticker").isin(t)).to_pandas()
    p["date"] = pd.to_datetime(p.date)
    w = p.pivot_table(index="date", columns="ticker", values="closeadj", aggfunc="last")
    rows = {}
    for m, v in span.items():
        x = w.reindex(v)
        r = x.ffill().iloc[-1] / x.iloc[0] - 1
        gone = x.iloc[-1].isna() & x.iloc[0].notna()
        if gone.any():
            n = gone[gone].index
            last = x[n].apply(lambda s: s.last_valid_index())
            r[n] = (1 + r[n]) * (1 + ending_loss(pd.Series(n), last, r[n] < -.5)) - 1
        rows[m] = r
    return pd.DataFrame(rows).T


def returns(out: Path, half: str, commit: str = "") -> pd.DataFrame:
    q = settled()
    if half not in ("learning", "alone"):
        raise SystemExit("learning or alone")
    if half == "alone":
        if not committed(commit, CHECK):
            raise SystemExit("the half left alone opens only for the one check, behind the commit that holds its plan")
        if MARK.exists() or history(MARK, "--all"):
            raise SystemExit("the half left alone has been opened; it is opened once")
        MARK.write_text(f"opened by r13_check.py of commit {commit}\n")
    return read(out, months(half, q))


def main() -> None:
    if sys.argv[1] == "draw":
        if LIST.exists():
            raise SystemExit("drawn already; the lot is drawn once")
        if history(LIST, "--all"):
            raise SystemExit("a list was committed before; the lot is drawn once")
        seed = seed_of_program()
        draw(seed).to_csv(LIST, index=False)
        print("drawn with", seed)
    q = lot()
    print("seed", q.seed.iloc[0])
    for h in ("learning", "alone"):
        print(f"{h}: {len(months(h, q))} holding months, half years from", ", ".join(q.block_from[q.half == h]))


if __name__ == "__main__":
    main()
