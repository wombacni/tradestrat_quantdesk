# ruff: noqa: E501
"""models-r02, asked by the head after the run of ml_coin_week_rank: what does filling the two holes of 2022 in the perpetual tables do to the two
books of ``coin_neutral`` on March 2021 to December 2024? Her code and settings unchanged; described, no new version of her books."""
import os
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "week_rank"))
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
import wr_sister as ws  # noqa: E402

A, Z = "2021-03-01", "2024-12-29"
st.quiet()
rows = []
for name, um in (("as stored", None), ("holes filled", wi.filled(st.config()))):
    panels = ws.Panels(um, Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ml_coin_week_rank" / f"holes_{len(rows)}")
    try:
        _, own = ws.two_books(panels, um or wi.unfilled())
    finally:
        panels.close()
    for book in ("neutral", "trend"):
        parts = [t.set_axis(t.index.normalize()) for (b, _), (t, _) in own.items() if b == book]
        n = (sum(p.reindex(parts[0].index) for p in parts) / len(parts)).loc[A:Z, "net"].dropna()
        e = (1 + n).cumprod()
        rows.append({"book": book, "tables": name, "sharpe": ws.cs.sr(n), "return a year": n.mean() * 365, "largest loss": -(e / e.cummax() - 1).min(),
                     "sharpe 2022": ws.cs.sr(n.loc["2022"])})
print(pd.DataFrame(rows).sort_values("book").round(3).to_string(index=False))
