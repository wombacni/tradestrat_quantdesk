"""Skeptic, models-r12: what else differs between payers and coins that pay nobody.

Reads trade volume, list of coins, and the time and interval columns of the funding files of 2021
to 2024. The column with the rate is never parsed, no price is read.
"""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[1])]
import r12_classes as cl  # noqa: E402
import r12_door as door  # noqa: E402

EXACT = "ADA XTZ ATOM NEAR KAVA AVAX ETH DOT KSM".split()
pd.set_option("display.width", 200)


def panel() -> pd.DataFrame:
    """coin-quarters with at least 45 days on the list."""
    ok = door.listed()
    p = door.pairs()
    usual = door.usual("um").reindex(ok.index)[ok.columns]
    usd = door._usd("um")[ok.columns]
    first = (usd > 0).idxmax()
    q = ok.index.to_period("Q")
    days = ok.groupby(q).sum().stack()
    days = days[days >= 45]
    rows = []
    for (quarter, perp), n in days.items():
        a = p.asset[perp]
        u = usual.loc[q == quarter, perp][ok.loc[q == quarter, perp]].median()
        rows.append((str(quarter), perp, a, cl.kind(a.split("#")[0], str(quarter)), n, u / 1e6,
                     (quarter.start_time - first[perp]).days, pd.notna(p.spot[perp])))
    return pd.DataFrame(rows, columns="quarter perp asset kind days usd_m age spot".split())


def intervals(symbols: list[str]) -> pd.DataFrame:
    root = Path(door.os.environ["QUANTDESK_STORE"]) / (
        "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate")
    rows = []
    for s in symbols:
        for f in sorted((root / s).glob("*.zip")):
            month = f.stem[-7:]
            if not "2021-01" <= month <= "2024-12":
                continue
            with zipfile.ZipFile(f) as z:
                t = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])),
                                usecols=["calc_time", "funding_interval_hours"])
            h = pd.to_datetime(t.calc_time, unit="ms").dt.round("1h")
            gap = h.diff().dt.total_seconds().div(3600).median()
            rows.append((s, month, len(t), t.funding_interval_hours.median(), gap))
    return pd.DataFrame(rows, columns="symbol month n said seen".split())


if __name__ == "__main__":
    x = panel()
    p = door.pairs()
    names = {a.split("#")[0] for a in p.asset}
    print("PAYS without a perpetual of that name:", sorted(cl.PAYS - names))
    print("ZERO without a perpetual of that name:", sorted(cl.ZERO - names))
    un = x[x.kind == "unclear"].groupby("asset").size().sort_values(ascending=False)
    print(f"unclear and on the list: {len(un)} coins:", " ".join(un.index))
    print("\ncoin-quarters by quarter\n", x.groupby(["quarter", "kind"]).size().unstack())
    e = x[x.asset.isin(EXACT)]
    print("\nexact nine by quarter\n", e.groupby("quarter").asset.agg(["size", " ".join]))
    g = x.assign(kind=np.where(x.asset.isin(EXACT), "exact", x.kind))
    print("\ncoins, middle trade (m$), age (days), share with a spot pair")
    print(g.groupby("kind").agg(coins=("asset", "nunique"), rows=("asset", "size"),
                                usd=("usd_m", "median"), age=("age", "median"),
                                spot=("spot", "mean")).round(2))
    print(g.groupby([g.quarter.str[:4], "kind"]).agg(rows=("asset", "size"),
          usd=("usd_m", "median"), age=("age", "median")).round(0).unstack())
    dup = x.groupby(["quarter", "asset"]).size()
    print("\nassets twice in a quarter:\n", dup[dup > 1])
    x["symbol"] = x.perp.map(p.symbol)
    iv = intervals(sorted(x.symbol.unique()))
    iv["quarter"] = pd.PeriodIndex(iv.month, freq="M").asfreq("Q").astype(str)
    m = x.merge(iv, on=["symbol", "quarter"], how="left")
    m["kind"] = np.where(m.asset.isin(EXACT), "exact", m.kind)
    print("\nno funding file for a month on the list:", int(m.seen.isna().sum()))
    print("share of coin-months not on 8 hours (times of payments)")
    m["other"] = (m.seen != 8).astype(float)
    print(m.groupby([m.quarter, "kind"]).other.mean().unstack().round(2))
    print("interval said against seen differ:", int((m.said != m.seen).sum()), "of", len(m))
    old = m[(m.seen != 8) & (m.month < "2023-11")]
    print("not 8 hours before November 2023:\n", old.groupby(["asset", "kind"]).month.agg(
        ["min", "max", "size"]).to_string())
