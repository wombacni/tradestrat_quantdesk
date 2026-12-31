# ruff: noqa: E501, B905
"""crypto-r09: the same scatter with at most five contracts a stamp (largest rates), and the half spread of the hour before.

    python r09_scatter2.py     -> notes/crypto-r09_scatter2.txt
"""

import numpy as np
import pandas as pd
import r09_scatter as s

NOTE = s.NOTE.with_name("crypto-r09_scatter2.txt")


def spread(t: pd.DataFrame) -> pd.Series:
    """Half spread in bp of the hourly table, bar that ended one hour before the stamp."""
    coins = pd.read_csv(s.DEV / "coins.csv")
    coins = coins[coins.market == "um"].reset_index(drop=True)
    row = {c.split("/")[0]: i for i, c in enumerate(coins.coin)}
    hs = np.load(s.DEV / "um_60/hs.npy", mmap_mode="r")
    assert len(coins) == hs.shape[0]
    pos = ((t.stamp - pd.Timestamp("2020-01-01")) / pd.Timedelta("1h")).astype(int).to_numpy()
    return pd.Series([hs[row[p], k - 2] if p in row else np.nan for p, k in zip(t.plain, pos)], index=t.index)


def main() -> None:
    out = []

    def say(x: str) -> None:
        out.append(x)
        print(x)

    t = pd.read_parquet(s.OUT / "stamps.parquet")
    t = t[(t.day >= 1e6) & (t.before5 >= 1e5) & t.stamp.between("2021-01-01", "2024-12-31 20:00") & (t.rate <= -0.002)].reset_index(drop=True)
    day = t.stamp.dt.normalize()
    x = s.scrambled(t, np.ones(len(t)))
    t["rank"] = t.groupby("stamp").rate.rank(method="first")
    say("negative rates, at most five contracts a stamp; bp; sd / 1 in 100 / worst / error by day / seen net 5, 10, 20 bp in 100")
    for z in (0.002, 0.003, 0.005):
        for lab, y in (("2021-2023", t.stamp < "2024"), ("2024", t.stamp >= "2024"), ("2021-2024", t.stamp >= "2021")):
            m = (t.rate <= -z) & y & (t["rank"] <= 5)
            say(f"\nrate <= -{z:.1%}, {lab}: {m.sum()} stamps, {day[m].nunique()} days, {t.plain[m].nunique()} contracts")
            for w in s.WINDOWS:
                v = x.loc[m, w].dropna()
                e = s.error(v, day)
                say(f"  {w:10s} sd {v.std():5.0f} | {v.quantile(.01):6.0f} | {v.min():6.0f} | {e:5.1f} | {s.chance(5, e):3.0f} {s.chance(10, e):3.0f} {s.chance(20, e):3.0f}")
    hs = spread(t) * (1e4 if np.nanmedian(np.load(s.DEV / "um_60/hs.npy", mmap_mode="r")[:, -2000:]) < 0.05 else 1)
    say("\nhalf spread of the hourly table, hour that ended an hour before the stamp, bp: 25/50/75/90%, missing")
    for z in (0.002, 0.003, 0.005):
        v = hs[t.rate <= -z]
        say(f"  rate <= -{z:.1%}: {v.quantile([.25, .5, .75, .9]).round(1).tolist()} mean {v.mean():.1f} missing {v.isna().mean():.0%}")
    NOTE.write_text("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
