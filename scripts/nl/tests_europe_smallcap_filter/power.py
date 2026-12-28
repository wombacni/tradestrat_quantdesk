"""Power of the claims, before the read, from development data to 2021. Writes ``power.json``.
python scripts/nl/tests_europe_smallcap_filter/power.py"""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from tests_europe_smallcap_filter import claims, funds  # noqa: E402
from tests_europe_smallcap_filter.develop import series  # noqa: E402

FORMS = tuple(funds.CFG["forms"].values())  # the three claims


def main():
    lines, _ = series()
    out = {}
    for name, line, first in (
        ("2000 to 2021, reconstructed", "reconstructed", "2000"),
        ("2010 to 2021, real funds", funds.CFG["fund"], "2010"),
    ):
        fund, signal, cash = lines[line]
        pool = (
            pd.concat(
                [fund, signal["market"], cash], axis=1, keys=["fund", "market", "cash"], sort=True
            )
            .loc[first:]
            .fillna(0.0)
        )
        for (form, kind), row in claims.power(pool, FORMS).items():
            out[f"{name} | {kind} | {form}"] = row
        whole = claims.windows(pool["fund"], signal, pool["cash"], FORMS)
        out |= {f"{name} | real windows | {f}": r for f, r in whole.items()}
    (HERE / "power.json").write_text(json.dumps(out, indent=1) + "\n")
    pd.set_option("display.width", 200, "display.max_columns", 20)
    print(pd.DataFrame(out).T.round(2).to_string())


if __name__ == "__main__":
    main()
