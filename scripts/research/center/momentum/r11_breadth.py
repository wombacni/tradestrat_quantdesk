# ruff: noqa: E501
"""momentum-r11: how many Warsaw shares trade a million dollars a day, and at what spread.

Reads the text of the exchange's own yearly statistics bulletins (PDF, one line a share with turnover and
average spread). No price, no return. Text made by
`swift r11_pdf_text.swift <year>_GPW.pdf > <year>.txt`, files from gpw.pl/pub/GPW/statystyki/statystyki_roczne/.
Usage: r11_breadth.py <folder with 2011.txt 2016.txt 2021.txt>
"""

import os
import re
import sys
from pathlib import Path

import pandas as pd

NUM = r"(?:\d{1,3}(?: \d{3})*),\d\d"
ROW = re.compile(rf"^(?:(\d{{1,3}}) )?(?:[A-Z]{{2}}[A-Z0-9]{{9}}\d )?(\S.*?) ({NUM}) ({NUM}) ({NUM}) ({NUM}) (.*)$")
SESSIONS = 250  # about; 247 to 252 in every year
TOTAL_2025 = 470.3e9 / 250  # PLN a day, press release of 23 March 2026 says 1.89 bn


def number(text: str) -> float:
    return float(text.replace(" ", "").replace(",", "."))


def shares(path: Path) -> pd.DataFrame:
    """Lines of the table 'Akcje (transakcje sesyjne)' only; other tables have other titles."""
    rows, inside = [], False
    for line in path.read_text().splitlines():
        if line.startswith("==="):
            inside = False
        if line.startswith("Akcje (transakcje sesyjne)"):
            inside = True
        hit = ROW.match(line) if inside else None
        if hit:
            rank, name, pln, eur, share, _, rest = hit.groups()
            last = rest.split()[-1]
            rows.append((int(rank or 0), name, number(pln), number(eur), number(share), float(last) if last.isdigit() else None))
    return pd.DataFrame(rows, columns=["rank", "name", "pln_m", "eur_m", "share", "spread_bp"])


def main(folder: str) -> None:
    store = Path(os.environ["QUANTDESK_STORE"])
    fx = pd.read_parquet(store / "ext/fx_rates/clean/ecb_eur.parquet")
    fx.index = pd.to_datetime(fx.index)
    usdpln = (fx["PLN"] / fx["USD"]).groupby(fx.index.year).mean()
    for year in (2011, 2016, 2021):
        t = shares(Path(folder) / f"{year}.txt").drop_duplicates(["name", "pln_m"]).reset_index(drop=True)
        assert (t["rank"] == 1).sum() == 1, "a second table was read"
        t["usd_day_m"] = t["pln_m"] / usdpln[year] / SESSIONS
        print(f"\n{year}: {len(t)} shares read, turnover {t.pln_m.sum() / 1e3:.1f} bn PLN, "
              f"shares of turnover add to {t.share.sum():.1f}%, dollar at {usdpln[year]:.2f} PLN")
        print(f"  largest 20 hold {t.pln_m.nlargest(20).sum() / t.pln_m.sum():.0%} of turnover, largest 40 {t.pln_m.nlargest(40).sum() / t.pln_m.sum():.0%}")
        for floor in (1.0, 0.5, 0.25, 0.1):
            s = t[t.usd_day_m >= floor]
            print(f"  over {floor:4.2f} m dollars a day: {len(s):3d} shares, middle spread {s.spread_bp.median():.0f} bp, "
                  f"dearest tenth over {s.spread_bp.quantile(0.9):.0f} bp")
        if len(t) > 100:
            b = t.sort_values("usd_day_m", ascending=False).iloc[99]
            print(f"  share number 100 trades {b.usd_day_m:.2f} m dollars a day, spread {b.spread_bp:.0f} bp")
        if year == 2021:
            up = TOTAL_2025 * 250 / 1e6 / t.pln_m.sum()
            now = t.usd_day_m * up * usdpln[2021] / usdpln[2025]
            print(f"  if every share had grown like the whole market to 2025 (times {up:.2f}, dollar at {usdpln[2025]:.2f}): "
                  f"{(now >= 1).sum()} shares over a million, {(now >= 0.5).sum()} over half a million")


if __name__ == "__main__":
    main(sys.argv[1])
