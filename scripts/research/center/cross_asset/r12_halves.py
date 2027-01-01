# ruff: noqa: E501
"""Round cross_asset-r12: the lot, and the only door to prices.

THE LOT. New papers are drawn by blocks of three months that begin on 1 February, 1 May, 1 August and 1 November; of each
two neighbouring blocks one is for learning, one is left alone. By time and not by issuer, because papers listed in the
same weeks share what the market did to new issues then; halves by issuer would both hold that luck. The borders lie
between the days on which the S&P list was fixed (end of March, June, September, December), so that papers listed just
before and just after such a day, bought at once and bought a quarter later, stay in one half; and they never part a month,
so that the papers of one month end of the ICE years stay together. The last two months of 2021 belong to the block before.
Papers from before 2015 (the yardstick) are drawn by issuer, so that the later check has older papers of its own.

THE SEED is the full name of the commit that contains this very file. The program is committed first, then drawn:

    python r12_halves.py draw <commit>         writes r12_halves.csv beside this file; refuses if the commit holds another version
    python r12_halves.py count <scratch>       counts papers in each half

THE DOOR. `learning(out)` gives the days of the learning papers and of the older papers drawn for learning. Nothing else of
the round may read days.parquet for a return. Papers left alone are never handed out, also not as somebody's yardstick.
Papers that are no new issues (r12_listing.py, column `out`) are in neither half.
"""
from __future__ import annotations

import hashlib
import subprocess
import sys
from pathlib import Path

import pandas as pd

LIST = Path(__file__).with_name("r12_halves.csv")
STARTS = pd.DatetimeIndex([pd.Timestamp("2014-11-01") + pd.DateOffset(months=3 * i) for i in range(28)])
LAST = pd.Timestamp("2021-12-31")


def heads(seed: str, key: str) -> bool:
    return hashlib.sha256(f"{seed}:{key}".encode()).digest()[0] < 128


def draw(seed: str) -> pd.DataFrame:
    rows = []
    for i in range(0, 28, 2):
        a, b = (x.strftime("%Y-%m-%d") for x in STARTS[i:i + 2])
        first = heads(seed, f"{a}+{b}")
        rows += [(a, "learning" if first else "alone", seed), (b, "alone" if first else "learning", seed)]
    return pd.DataFrame(rows, columns=["block_from", "half", "seed"])


def lot() -> pd.DataFrame:
    """The list on file, refused if it is missing or not what its seed gives."""
    if not LIST.exists():
        raise SystemExit("no lot on file: commit the program, then `draw <commit>`")
    q = pd.read_csv(LIST, dtype=str)
    if q.seed.nunique() != 1 or not q.equals(draw(q.seed.iloc[0]).astype(str)):
        raise SystemExit("the lot on file is not the lot drawn")
    return q


def sides(t: pd.DataFrame, q: pd.DataFrame) -> pd.Series:
    """'learning', 'alone', or 'out' for each paper (index as given)."""
    seed = q.seed.iloc[0]
    i = STARTS.searchsorted(t["first"].clip(lower=STARTS[0]), side="right") - 1
    new = pd.Series(q.half.to_numpy()[i], index=t.index)
    old = t.cik.map(lambda c: "learning" if heads(seed, f"issuer:{c}") else "alone")
    return new.where(t.new, old).where(~t.out, "out")


def papers(out: Path) -> pd.DataFrame:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25].copy()
    gone = pd.read_parquet(out / "listing.parquet").out
    t["out"] = t.ticker.map(gone).eq(True)
    return t


def learning(out: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Papers and days open to the workshop."""
    q = lot()
    t = papers(out)
    t = t[sides(t, q) == "learning"]
    d = pd.read_parquet(out / "days.parquet", filters=[("ticker", "in", t.ticker.tolist())])
    if d.date.max() > LAST:
        raise SystemExit("a closed year is in the file")
    return t, d


def main() -> None:
    what, arg = sys.argv[1:3]
    if what == "draw":
        if LIST.exists():
            raise SystemExit("drawn already; the lot is drawn once")
        here = Path(__file__).resolve()
        git = lambda *a: subprocess.run(["git", "-C", str(here.parent), *a], capture_output=True, check=True).stdout  # noqa: E731
        seed = git("rev-parse", f"{arg}^{{commit}}").decode().strip()
        name = git("ls-files", "--full-name", here.name).decode().strip()
        if git("show", f"{seed}:{name}") != here.read_bytes():
            raise SystemExit("that commit holds another version of this program")
        draw(seed).to_csv(LIST, index=False)
        print("drawn with", seed)
        return
    q = lot()
    t = papers(Path(arg))
    t["half"] = sides(t, q)
    print("seed", q.seed.iloc[0])
    print("learning, blocks from:", ", ".join(q.block_from[q.half == "learning"]))
    print("left alone, blocks from:", ", ".join(q.block_from[q.half == "alone"]))
    n = t[t.new]
    rule = pd.cut(n["first"], [pd.Timestamp("2014-01-01"), pd.Timestamp("2019-01-20"), pd.Timestamp("2019-10-31"), LAST], labels=["S&P", "moving", "ICE"])
    print("\nnew papers by half and kind\n" + n.groupby(["half", "kind"]).size().unstack(fill_value=0).to_string())
    print("\nby half and index rule at the listing\n" + n.groupby(["half", rule], observed=True).size().unstack(fill_value=0).to_string())
    print("\npapers from before 2015:", t[~t.new].half.value_counts().to_dict())


if __name__ == "__main__":
    main()
