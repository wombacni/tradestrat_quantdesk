# ruff: noqa: E501, B905
"""crypto-r09: dollars within 1% of the price around large negative stamps, 2023 and 2024, tier C coins of the store.

    python r09_depth.py     -> notes/crypto-r09_depth.txt
"""
import pandas as pd
import r09_scatter as s

DEPTH = s.STORE / "ext/crypto_archive/reduced/data/futures/um/daily/bookDepth"
NOTE = s.NOTE.with_name("crypto-r09_depth.txt")
AT = {"-60 to -30": range(-60, -29), "-5": (-5,), "-1": (-1,), "0": (0,), "+1": (1,), "+2": (2,), "+5": (5,), "+15": (15,), "+30 to +60": range(30, 61)}


def main() -> None:
    lines = []

    def say(x: str) -> None:
        lines.append(x)
        print(x)

    t = pd.read_parquet(s.OUT / "stamps.parquet")
    t = t[(t.day >= 1e6) & (t.before5 >= 1e5) & t.stamp.between("2023-01-01", "2024-12-31 20:00") & (t.rate <= -0.003)]
    rows = []
    for x in t.itertuples():
        days = pd.date_range((x.stamp - pd.Timedelta("61min")).normalize(), (x.stamp + pd.Timedelta("61min")).normalize())
        files = [DEPTH / x.plain / f"{x.plain}-bookDepth-{d:%Y-%m-%d}.parquet" for d in days]
        if not all(f.exists() for f in files):
            continue
        b = pd.concat([pd.read_parquet(f) for f in files])
        side = b[b.percentage.abs() == 1].groupby("bar_end").notional.agg(["mean", "size"])
        side = side["mean"][side["size"] == 2]
        minute = ((side.index - x.stamp) / pd.Timedelta("1min")).round().astype(int)
        side = side.groupby(minute).last()
        rows.append({"plain": x.plain, "stamp": x.stamp, **{k: side.reindex(list(v)).mean() for k, v in AT.items()}})
    r = pd.DataFrame(rows).dropna()
    say(f"{len(t)} tradable stamps at -0.3% or lower in 2023 and 2024, {len(r)} with depth, {r.plain.nunique()} contracts, {r.stamp.dt.date.nunique()} days; dollars within 1%, mean of both sides")
    say("minute (state at its end) | 10%, middle, 90%, thousand USD | over the reference, middle | beyond the best price at even spread, bp, USD 1,000 / 2,000 / 5,000: mean")
    for k in AT:
        v = r[k]
        cost = [(size / (v / 100) / 2).mean() for size in (1000, 2000, 5000)]
        say(f"  {k:11s} | {v.quantile(.1) / 1e3:6.0f} {v.median() / 1e3:6.0f} {v.quantile(.9) / 1e3:6.0f} | {(v / r['-60 to -30']).median():.2f} | " + " / ".join(f"{c:.1f}" for c in cost))
    NOTE.write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
