# ruff: noqa: E501
"""events_flow-r12: is form C one of the desk's own coin books in another coat? Links of daily gains on days of the learning quarters only.

    r12_coat.py <scratch>"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import r12_door as door  # noqa: E402

R = Path(os.environ["QUANTDESK_STORE"]) / "nl_results"
END = pd.Timestamp("2024-12-31")

if __name__ == "__main__":
    c = pd.read_csv(Path(sys.argv[1]) / "C_days.csv", index_col=0, parse_dates=True).iloc[:, 0].rename("C")
    a = pd.read_parquet(R / "coin_premia/dev/books.parquet")
    n = pd.read_parquet(R / "coin_neutral/books.parquet", filters=[("__index_level_0__", "<=", END)])
    w = pd.read_parquet(R / "center/ml_coin_week_rank_v2/check/daily.parquet", filters=[("date", "<=", END)])
    print("forms of the week ranking:", w.form.unique().tolist())
    w = w.pivot_table(index="date", columns="form", values="net")
    for name, d in (("coin_premia", a), ("coin_neutral", n), ("week ranking v2", w)):
        d.index = pd.to_datetime(d.index).tz_localize(None).normalize()
        d = d[d.index.to_period("Q").isin(door.LEARN)]
        for shift in (0, 1):  # some books date the day by its end
            e = d.copy()
            e.index = e.index - pd.Timedelta(days=shift)
            j = pd.concat([c, e], axis=1, join="inner")
            print(f"{name}, rows dated {'by the day' if shift == 0 else 'by its end'}: {len(j)} days;", {str(k): round(float(j.C.corr(j[k])), 2) for k in d.columns})
            if shift == 0 or name == "week ranking v2":
                x = j.dropna()
                A = np.column_stack([np.ones(len(x)), x.drop(columns="C").iloc[:, :3]])
                q, *_ = np.linalg.lstsq(A, x.C, rcond=None)
                e2 = x.C - A @ q
                print(f"   C a year {36500 * x.C.mean():.1f}%, left beside the first three {36500 * q[0]:.1f}% (error {36500 * e2.std() / len(x)**.5:.1f})")
