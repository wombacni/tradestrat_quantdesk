"""US31: companies whose past research spending turned into sales (Cohen, Diether, Malloy 2013).

Mean slope of yearly sales growth on log(1 + R&D / sales) one to five years earlier (each slope: at
least six pairs in the last eight years), from filings since 2009. a: ability in the best third and
R&D / sales in the better half of the companies that have both, equal weight. b: the 40 best by
ability among all with R&D. First month with 12 names starts the sample."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd
from check1 import log, matched
from engine import OUT, Sample, against, cagr, rank, screen

warnings.filterwarnings("ignore")


def table() -> pd.DataFrame:
    f = pd.read_parquet(OUT / "funda.parquet", columns=[
        "date", "cik", "revenue_now", "revenue_ago", "research_and_development_now",
        "research_and_development_ago"])
    m = pd.period_range(f["date"].min(), f["date"].max(), freq="M")
    f["m"] = f["date"].dt.to_period("M")

    def wide(c):
        now = f.pivot_table(index="m", columns="cik", values=f"{c}_now").reindex(m)
        ago = f.pivot_table(index="m", columns="cik", values=f"{c}_ago").reindex(m).shift(-12)
        # the year before the first filing: known since that filing, dated twelve months back
        return now.where(now.notna(), ago.reindex(columns=now.columns)) \
            if c else now

    rev, rd = wide("revenue"), wide("research_and_development")
    rd = rd.reindex(columns=rev.columns)
    sales = np.stack([rev.shift(12 * k).to_numpy() for k in range(13)])
    spend = np.stack([rd.shift(12 * k).to_numpy() for k in range(13)])
    # row 0 must hold only what a filing of the month itself says, never the later comparative
    today = f.pivot_table(index="m", columns="cik", values="revenue_now").reindex(m).to_numpy()
    sales[0] = today
    growth = np.log(np.where(sales[:-1] > 0, sales[:-1], np.nan)
                    / np.where(sales[1:] > 0, sales[1:], np.nan))
    x = np.log1p(np.where(spend > 0, spend, np.nan) / np.where(sales > 0, sales, np.nan))
    slopes = []
    for j in range(1, 6):
        a, b = growth[:8], x[j:j + 8]
        a = a[: len(b)]
        ok = np.isfinite(a) & np.isfinite(b)
        a, b = np.where(ok, a, np.nan), np.where(ok, b, np.nan)
        db = b - np.nanmean(b, 0)
        sl = np.nansum((a - np.nanmean(a, 0)) * db, 0) / np.nansum(db ** 2, 0)
        slopes.append(np.where(ok.sum(0) >= 6, sl, np.nan))
    out = pd.DataFrame(np.nanmean(np.stack(slopes), 0), index=m, columns=rev.columns)
    out = out.stack().rename("ability").reset_index()
    out.columns = ["m", "cik", "ability"]
    return f[["date", "cik", "m"]].merge(out, on=["m", "cik"])[["date", "cik", "ability"]]


if __name__ == "__main__":
    t = table()
    for tag in ("S", "L"):
        s = Sample(tag)
        rd, rev = s.f("research_and_development_now"), s.f("revenue_now")
        ab = np.where(s.ok & (rd > 0), s.by_company(t, "ability"), np.nan)
        rds = np.where(np.isfinite(ab), rd / rev, np.nan)
        pick = (rank(ab) >= 2 / 3) & (rank(rds) >= 0.5)
        n = pick.sum(1)
        print(tag, "names by year", {int(y): int(n[s.dates.year == y].mean())
                                     for y in np.unique(s.dates.year)}, "with ability",
              int(np.isfinite(ab[-1]).sum()))
        first = int(np.argmax(n >= 12))
        s.rows = s.rows[first:]
        s.dates = s.dates[first:]
        for key in ("ok", "sec", "vol", "mom", "bench", "bucket", "_f", "shares", "mcap"):
            s.__dict__.pop(key, None)
        a = s.equal(pick[first:])
        out = screen(s, "US31", "a", a, "rerun with the full filing history")
        screen(s, "US31", "b", s.top(ab[first:]))
        rf = pd.Series(s.rf, index=s.days).reindex(out["r"].index)
        e = against(out["r"], matched(s, a, s.sec), rf)
        have = s.run(s.equal(np.isfinite(ab[first:])), free=True)["r"]
        h = against(out["r"], have, rf)
        txt = (f"against same sectors {e['active']:+.1%} (t {e['t']:.1f}); against all with an "
               f"ability figure ({cagr(have):.1%}) {h['active']:+.1%} (t {h['t']:.1f})")
        print("  ", txt, "| years", out["years"].round(2).to_dict())
        print("   last book", " ".join(s.names[a[-1] > 0]))
        log("US31", "check a", s, txt)
