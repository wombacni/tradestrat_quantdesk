"""Data of turnover_continuation: the panel of ``reversal_lowturn`` (imported unchanged) with one
added column on its industry table (``tech``), and the data check. Nothing here computes a result.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_reversal_lowturn import data as base

from . import rule

store_dir = base.store_dir
fetch_french = base.fetch_french
BIG = base.BIG


def tech_sector_number() -> float:
    """The number ``reversal_lowturn``'s industry table gives the sector code of technology (its
    numbering: the sorted sector codes of the rows with an industry and a sector)."""
    table = pd.read_parquet(
        base.sec_dir("ZipLime__industry-classification") / "data" / "spans" / "part-00000.parquet",
        columns=["industry_code", "sector_code"]).dropna()
    codes = sorted(table["sector_code"].unique())
    return float(codes.index(rule.CONFIG["technology_sector_code"]))


def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period)."""
    out = base.fetch(start, end)
    industry = out["extra"]["industry"].copy()
    industry["tech"] = (industry["sector"] == tech_sector_number()).astype(float)
    out["extra"]["industry"] = industry
    return out


def check(panel, m, crosses: list, months: list) -> dict:
    """reversal_lowturn's coverage counts, and those of TO1. No return leaves this function."""
    out = base.check(panel, m, crosses)
    table = pd.DataFrame([{"date": m.days[mo.row], **mo.counts} for mo in months]).set_index("date")
    judged = table[table["universe"] > 0]

    def spread(x: pd.Series) -> dict:
        return {"min": int(x.min()), "median": float(x.median()), "max": int(x.max())}

    sizes = {}
    for cut in (0.2, 0.4):
        h = judged["universe"].map(lambda n, c=cut: rule.base.ceil_share(c, n))
        sizes[str(cut)] = {"H": spread(h), "held": spread(
            h.map(lambda n: rule.base.ceil_share(rule.BEST, n)))}
    out["to1"] = {"names_a_month": {k: spread(judged[k]) for k in table.columns},
                  "groups": sizes,
                  "technology_sector_number": rule.tech_code_of(panel.extra["industry"]),
                  "median_to1_by_year": {
                      str(y): float(np.median(np.concatenate(
                          [mo.to1 for mo in months if m.days[mo.row].year == y])))
                      for y in sorted({m.days[mo.row].year for mo in months if len(mo.cols)})}}
    return out


def problems(checked: dict) -> list[str]:
    out = base.problems(checked)
    names = checked["to1"]["names_a_month"]
    if names["universe"]["min"] < 50:
        out.append("a decision has fewer than 50 names with TO1")
    if names["technology"]["max"] == 0:
        out.append("no technology name found: the sector number is wrong")
    if not np.isfinite(checked["to1"]["technology_sector_number"]):
        out.append("technology sector number not found")
    return out
