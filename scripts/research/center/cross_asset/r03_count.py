"""Cases for the weekend cards of cross_asset-r03: contracts held and traded over each weekend.

Reads account, coin and size of ext/ca_hl_accounts (no prices in it). Prints counts only.
"""

import os
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"])
HOLD = STORE / "ext/ca_hl_accounts/holdings"
NOTES = ROOT / "docs/research/center/departments/cross_asset/notes"
MARKETS = NOTES / "cross_asset-r03_markets.csv"
OUT = NOTES / "cross_asset-r03_count.txt"


def day(d):
    """Sizes of one midnight picture for markets with a colon, one row an account and market."""
    p = HOLD / f"{d:%Y-%m-%d}.parquet"
    if not p.exists():
        return None
    x = pd.read_parquet(p, columns=["coin", "account", "size"])
    x["coin"] = x["coin"].astype(str)
    return x[x.coin.str.contains(":")].set_index(["coin", "account"])["size"]


def nights(kind):
    """Foreign shares: names with 30 or more accounts that changed from one midnight to the next."""
    rows = []
    before = None
    for d in pd.date_range("2026-02-20", "2026-12-28", freq="D"):
        now = day(d)
        now = now[now.index.get_level_values(0).map(kind) == "foreign_share"]
        if before is not None and d.weekday() in (1, 2, 3, 4, 5):
            j = pd.concat([before, now], axis=1, keys=["a", "b"]).fillna(0.0)
            n = (j.a != j.b).groupby(level=0).sum()
            rows.append({"day": d, "names": int((n[n.index.str.startswith("xyz:")] >= 30).sum())})
        before = now
    x = pd.DataFrame(rows)
    x["month"] = x.day.dt.strftime("%Y-%m")
    g = x.groupby("month").names.agg(["size", "median", "sum"]).astype(int)
    g.columns = ["weekdays", "names (middle day)", "name-days"]
    few = int((x.names >= 5).sum())
    return [
        "\nforeign shares at xyz, at least 30 accounts changed within a weekday",
        g.to_string(),
        f"weekdays with at least 5 such names: {few}",
    ]


def main():
    m = pd.read_csv(MARKETS)
    kind = m[m.venue.str.startswith("hl:")].drop_duplicates("market").set_index("market")["kind"]
    rows = []
    for sun in pd.date_range("2025-10-05", "2026-12-27", freq="7D"):
        a, b = day(sun), day(sun + pd.Timedelta(days=1))
        if a is None or b is None:
            continue
        j = pd.concat([a, b], axis=1, keys=["a", "b"]).fillna(0.0)
        j["moved"] = j.a != j.b
        g = j.groupby(level=0).agg(moved=("moved", "sum"))
        g["sunday"] = sun
        rows.append(g.reset_index())
    t = pd.concat(rows, ignore_index=True)
    t["kind"] = t["coin"].map(kind).fillna("?")
    t["op"] = t["coin"].str.split(":").str[0]
    t["month"] = t.sunday.dt.strftime("%Y-%m")
    first, last = t.sunday.min(), t.sunday.max()
    span = f"({first:%Y-%m-%d} to {last:%Y-%m-%d})"
    lines = [f"weekends with both pictures: {t.sunday.nunique()} {span}"]
    for floor in (30, 100):
        lines.append(
            f"\ncontracts of xyz whose holdings were changed by at least {floor} accounts between "
            "Sunday 00:00 and Monday 00:00 UTC, middle weekend of the month"
        )
        s = t[(t.op == "xyz") & (t.moved >= floor)]
        c = s.groupby(["month", "sunday", "kind"]).size().unstack(fill_value=0)
        n = t.groupby("month").sunday.nunique().rename("weekends")
        table = pd.concat([n, c.groupby("month").median()], axis=1).fillna(0).astype(int)
        lines.append(table.to_string())
        lines.append(f"sum of contract-weekends by kind: {s.groupby('kind').size().to_dict()}")
    s = t[(t.op == "xyz") & (t.kind == "us_share")]
    lines.append("\nUS shares at xyz: accounts that changed over Sunday, tenths 1, 5, 9")
    q = s.groupby("month").moved.quantile([0.1, 0.5, 0.9]).unstack().round(0)
    lines.append(q.to_string())
    w = s[s.moved >= 30].groupby("sunday").size()
    lines.append(f"weekends with at least 10 such US shares (30 accounts): {int((w >= 10).sum())}")
    lines.append(f"of them from 1 July 2026: {int((w[w.index >= '2026-07-01'] >= 10).sum())}")
    lines += nights(kind)
    txt = "\n".join(lines)
    OUT.write_text(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
