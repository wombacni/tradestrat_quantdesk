# ruff: noqa: E501
"""Round masters-r13, after look 1: what its figure is made of. Ordered by the head after the look was known; description, no claim.

First the machine, without any sign: all companies above the line against the S&P 500 fund in the same learning months, and wild prices.
Then the cases of look 1, cut in the four ways the head named and no other: half years, industry groups, less and more traded half,
first, second and third month of the holding. Size and month of holding are new comparisons and count as two looks; the other two cut
the same figure. Groups under five cases are not formed. The learning half only.

    python r13_look1_apart.py <scratch>/build
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.dataset as ds

sys.path.insert(0, str(Path(__file__).parent))
import r13_halves as H  # noqa: E402
import r13_like as L  # noqa: E402
import r13_look1 as K  # noqa: E402


def fund(out: Path, months: pd.Index) -> pd.Series:
    c = pd.read_parquet(out / "days.parquet").set_index("m").fill
    need = sorted({c[m + j].date() for m in months for j in (0, 1)})
    p = ds.dataset(str(H.G.SHARES / "funds.parquet")).to_table(columns=["date", "closeadj"], filter=(ds.field("ticker") == "SPY") & ds.field("date").isin(pa.array(need, type=pa.date32()))).to_pandas()
    p = p.assign(date=pd.to_datetime(p.date)).set_index("date").closeadj
    return pd.Series({m: p[c[m + 1]] / p[c[m]] - 1 for m in months})


def keep(pairs: dict, ok) -> dict:
    """Cases for which ok(month, tickers) holds."""
    return {m: (a[k], b[k]) for m, (a, b) in pairs.items() if (k := ok(m, a)).any()}


def line(x: pd.Series) -> str:
    return f"{1200 * x.mean():+6.1f}  error {1200 * L.error(x):.1f}"


def main() -> None:
    out = Path(sys.argv[1])
    g, s = pd.read_parquet(out / "ground.parquet"), pd.read_parquet(out / "signs.parquet")
    if K.stamp(out) != K.TABLES:
        raise SystemExit("the tables are not those of the plan")
    ret = H.returns(out, "learning")
    u = g[g.full & g.m.isin(ret.index)]
    r = ret.stack().reindex(pd.MultiIndex.from_frame(u[["m", "ticker"]]))
    r = pd.Series(r.to_numpy(), index=pd.MultiIndex.from_frame(u[["m", "ticker"]])).dropna()
    spy = fund(out, ret.index)
    every = r.groupby(level="m").mean()
    print("THE MACHINE, no sign: learning months", len(ret.index))
    print(f"   all companies above the line, each alike: {1200 * every.mean():.1f}% a year (sum of months); S&P 500 fund {1200 * spy.mean():.1f}; they move together {every.corr(spy):.2f}")
    print(f"   company-months {len(r)}: above +100% {(r > 1).sum()}, above +300% {(r > 3).sum()}, below -90% {(r < -.9).sum()}; what the months above +100% add to the mean: {1200 * (r.clip(upper=1).groupby(level='m').mean() - every).mean():+.2f} points a year if cut at +100%")

    p, q = K.pairs(g, s, K.SIGN), K.pairs(g, s, K.CONTROL)
    a, b = L.book(p, ret).lead, L.book(q, ret).lead
    print(f"\nLOOK 1 AGAIN: silent {line(a)} | control {line(b)} | positions held, middle {L.book(p, ret).cases.median():.0f} (a company chosen in two months counts twice)")
    print("\nA. half years, points a year")
    for k, x in a.groupby(a.index // 6):
        print(f"   {k // 2}-{'01' if k % 2 == 0 else '07'}: silent {1200 * x.mean():+6.1f}   control {1200 * b[x.index].mean():+6.1f}")
    t = a.groupby(a.index // 6).mean()
    print(f"   above zero in {(t > 0).sum()} of {len(t)}; scatter of the half years {1200 * t.std():.1f}, expected from the months alone {1200 * a.std() / np.sqrt(6):.1f}; without the best {1200 * a[a.index // 6 != t.idxmax()].mean():+.1f}, without the worst {1200 * a[a.index // 6 != t.idxmin()].mean():+.1f}")
    at = g.set_index(["ticker", "m"])

    def trait(name: str):
        v = at[name]
        return lambda m, x: v.reindex(pd.MultiIndex.from_product([x, [m]])).to_numpy()

    print("\nB. industry groups (groups with a book in at least 60 of 77 months)")
    ind, z = trait("industry"), []
    for k in sorted(g.industry.unique()):
        w = L.book(keep(p, lambda m, x, k=k: ind(m, x) == k), ret)
        if len(w) >= 60:
            z.append(w.lead.mean() / L.error(w.lead))
            print(f"   {k:22s} {line(w.lead)}   positions {w.cases.median():.0f}")
    print(f"   {len(z)} groups, {sum(abs(x) >= 2 for x in z)} beyond two errors; scatter of the ratios {np.std(z, ddof=1):.2f}, 1 is what chance gives")
    print("\nC. by dollars traded (a new comparison, one look)")
    d = trait("p_dollars")
    less, more = (L.book(keep(p, f), ret) for f in (lambda m, x: d(m, x) < .5, lambda m, x: d(m, x) >= .5))
    for lab, w in (("less traded half", less), ("more traded half", more)):
        print(f"   {lab}: {line(w.lead)}   positions {w.cases.median():.0f}")
    print(f"   less traded, less more traded: {line((less.lead - more.lead).dropna())}")
    print("\nD. month of the holding (a new comparison, one look)")
    for j, lab in enumerate(("first", "second", "third")):
        print(f"   {lab}: {line(L.book({m + j: v for m, v in p.items()}, ret, hold=1).lead)}")


if __name__ == "__main__":
    main()
