"""After the own figures were saved: the lead's daily series and lost stakes against the second
person's."""

import os

import numpy as np
import pandas as pd
from ck_common import SCRATCH

LEAD = (
    __import__("pathlib").Path(os.environ["QUANTDESK_STORE"])
    / "nl_results/center/ml_coin_week_rank_v2/check"
)
daily = pd.read_parquet(LEAD / "daily.parquet")
lost = pd.read_csv(LEAD / "lost.csv")
NAMES = {"stakes": "stakes", "stress": "stress", "cap": "cap", "dearer": "dearer way"}
for mine_name, lead_name in NAMES.items():
    a = pd.read_parquet(SCRATCH / f"daily_{mine_name}.parquet").loc["2022-01-08":"2024-12-31"]
    b = daily[daily["form"] == lead_name].set_index(
        pd.DatetimeIndex(daily.loc[daily["form"] == lead_name, "date"])
    )
    assert a.index.equals(b.index), mine_name
    gap = (a["ret"] - b["net"]).abs()
    print(
        f"{mine_name}: correlation {np.corrcoef(a['ret'], b['net'])[0, 1]:.12f}  "
        f"largest daily gap {gap.max():.2e}  "
        f"return {a['ret'].mean() * 365:.9f} / {b['net'].mean() * 365:.9f}  "
        f"days apart by > 1e-9: {(gap > 1e-9).sum()}"
    )
    m = pd.read_csv(SCRATCH / f"lost_{mine_name}.csv")
    theirs = lost[lost["form"] == lead_name]
    mk = sorted(zip(m["coin"], pd.to_datetime(m["bar_end"]).astype(str), m["side"], strict=True))
    lk = sorted(
        zip(theirs["coin"], pd.to_datetime(theirs["hour"]).astype(str), theirs["side"], strict=True)
    )
    from collections import Counter

    only_m, only_l = Counter(mk) - Counter(lk), Counter(lk) - Counter(mk)
    print(
        f"   lost: {len(mk)} / {len(lk)}; only mine {sum(only_m.values())}, "
        f"only lead {sum(only_l.values())}",
        list(only_m)[:5],
        list(only_l)[:5],
    )
    m2 = m.assign(hour=pd.to_datetime(m["bar_end"]).astype(str))
    j = m2.groupby(["coin", "hour", "side"]).agg(
        money=("money", "sum"),
        at_open=("money_at_open", "sum"),
        stake=("stake", "sum"),
        frac=("money", "sum"),
        eq=("equity", "first"),
    )
    k = (
        theirs.assign(hour=pd.to_datetime(theirs["hour"]).astype(str))
        .groupby(["coin", "hour", "side"])
        .agg(share=("share", "sum"), also=("also", "sum"))
    )
    t = j.join(k)
    print(
        f"   lead's 'share' summed {t['share'].sum():.9f}; "
        f"mine money/equity {(t['money'] / t['eq']).sum():.9f}; "
        f"stake/equity {(t['stake'] / t['eq']).sum():.9f}; "
        f"at_open/equity {(t['at_open'] / t['eq']).sum():.9f}"
    )
print(lost.columns.tolist())
