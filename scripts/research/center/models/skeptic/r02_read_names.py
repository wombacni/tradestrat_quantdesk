# ruff: noqa: E501
"""models-r02, the skeptic on the read, second attack of the head: which names in the book needed something that was known only later, and
what is left of the return without them (their gains and losses taken out of the sum, nothing put in their place).
python r02_read_names.py <folder of r02_read_build.py>"""
import csv
import sys

import yaml
from r02_read_common import Built, np, pd, sr, st, stats


def main(folder):
    R = Built(folder, "read")
    c, m, s = R.get("coins"), R.get("market"), R.get("steps")
    um, spot = c["um"], c["spot"]
    x, y = R.by_coin(), 365 / len(R.by_coin())
    net = R.book().frame().loc[R.a:R.z, "net"]
    held = [a for a in x if (x[a] != 0).any()]
    cfg = yaml.safe_load((st.ROOT / "config/crypto_archive.yaml").read_text())
    renamed = {r["asset"] for r in cfg["renames"]}
    first_spot = pd.to_datetime(spot["first"]).groupby(spot["asset"]).min()
    first_um = pd.to_datetime(um["first"]).groupby(um["asset"]).min()
    last = {a: m.last[np.flatnonzero(um["asset"] == a)].max() for a in held}
    ended = {a for a in held if last[a] < len(m.times) - 24}
    many = {a for a in held if (um["asset"] == a).sum() > 1 or (spot["asset"] == a).sum() > 1}
    later = {a for a in held if first_spot[a] > first_um[a] + pd.Timedelta(days=1)}
    fresh = {a for a in held if first_um[a] >= pd.Timestamp("2025-01-01")}
    with (st.store() / cfg["root"] / "plan/universe.csv").open() as f:
        uni = list(csv.DictReader(f))
    hand = set(cfg["universe"]["um_coins_without_spot"])
    clear = {a for a in held if a in hand}
    groups = {"asset name by the hand-made list of renames": {a for a in held if a in renamed}, "several pieces of one coin (renamed, split, listed again)": many,
              "contract ended before the end of the read": ended, "spot pair later than the perpetual": later,
              "perpetual first listed in 2025 or 2026": fresh, "on the list of coins without spot": clear}
    print("held", len(held), "; contracts dropped by the plan of the download, by reason:", pd.Series([r["excluded"] for r in uni]).value_counts().to_dict())
    allof = set()
    for k, g in groups.items():
        g = sorted(g)
        left = net - x[g].sum(axis=1)
        print(f"{k}: {len(g)} names, {x[g].sum().sum() * y * 100:+.2f} points; without them {left.mean() * 365:.1%}, Sharpe {sr(left):.2f}, t {stats.mean_t(left, 10, 365)['t']:.2f}")
        if len(g) < 60:
            print("    ", {a: round(x[a].sum() * y * 100, 2) for a in sorted(g, key=lambda a: -abs(x[a].sum()))[:25]})
        if not k.startswith("perpetual first"):
            allof |= set(g)
    left = net - x[sorted(allof)].sum(axis=1)
    print(f"all of these but the new ones together: {len(allof)} names, without them {left.mean() * 365:.1%}, Sharpe {sr(left):.2f}, t {stats.mean_t(left, 10, 365)['t']:.2f}")
    # coins whose spot pair came later: was the coin ever ranked before its spot pair had 30 days?
    t = s["times"].to_numpy()
    a_of = np.array([n.split("/")[1] if "/" in n else n for n in s["names"]])
    soon = 0
    for j in np.flatnonzero(s["step4"].any(0)):
        k = np.flatnonzero(s["step4"][:, j])[0]
        if a_of[j] in first_spot.index and t[k] < (first_spot[a_of[j]] + pd.Timedelta(days=29)).to_datetime64():
            soon += 1
    print("coins ranked earlier than 29 days after their first spot bar:", soon)


if __name__ == "__main__":
    main(sys.argv[1])
