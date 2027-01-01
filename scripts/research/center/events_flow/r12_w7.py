# ruff: noqa: E501
"""events_flow-r12, workshop: what could make the book without being true? The head's questions, asked of the chosen form C. Learning quarters only.

    r12_w7.py <scratch> <scratch of the map without lists>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pandas as pd  # noqa: E402
import r12_door as door  # noqa: E402
import r12_maps as maps  # noqa: E402
import r12_rule as rule  # noqa: E402
import r12_second as second  # noqa: E402

DAYS = (24, 48, 72)


def clear() -> None:
    for f in (maps.windows, maps.owners, rule.weights):
        f.cache_clear()


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours("close")
    when = rule.moments(door)
    print("1. map windows that end less than eight days before the Monday of the week of use:", sum(maps.known(last)[-1]["end"] > last for _, last, _ in when), "of", len(when), "| least days from the end of the newest window to the ranking:", min((t - maps.known(last)[-1]["end"]).days for t, last, _ in when))
    sets = [(w["end"], set(w["f"].index)) for w in maps.windows()]
    come = [len(b - a) for (_, a), (_, b) in zip(sets[:-1], sets[1:], strict=True)]
    go = [len(a - b) for (_, a), (_, b) in zip(sets[:-1], sets[1:], strict=True)]
    print(f"2. coins that come to the map from window to window, mean {sum(come) / len(come):.1f}, that leave {sum(go) / len(go):.1f}, on it {sum(len(s) for _, s in sets) / len(sets):.0f}")
    s = rule.scores(door, windows=DAYS)
    rows = {"C": second.book(x, s)}
    two = []
    for t, last, names in when:
        k = maps.known(last)
        if len(k) >= 2:
            old = set(k[-2]["f"].index)
            n = [c for c in names if c in old]
            if len(n) >= second.LEAST:
                two.append((t, last, n))
    rows["2. C, on the map for two windows"] = second.book(x, rule.scores(door, windows=DAYS, when=two))
    circle, own = rule.scores(door, windows=DAYS, parts=("circle",)), rule.scores(door, windows=DAYS, parts=("own",))
    for h in (1, 6, 24):
        rows[f"3. circle alone, {h} h later"] = second.book(x, circle, wait=h)
        rows[f"3. own alone turned, {h} h later"] = second.book(x, own, wait=h)
    rows["3. C, 6 h later"], rows["3. C, 24 h later"] = second.book(x, s, wait=6), second.book(x, s, wait=24)
    gone = [c for c in x.columns if x[c].notna().any() and x[c].last_valid_index() < x.index.max() - pd.Timedelta(days=1)]
    held = {c for v in s.values() for c in v.index}
    by = rows["C"].attrs["by coin"] * 100 * 365 / 730
    print(f"5. coins ranked {len(held)}; of them without a bar at the end of September 2024 {len(held & set(gone))}, they bring {by[[c for c in gone if c in held]].sum():.1f} of {by.sum():.1f} points a year; orders without a bar {rows['C'].attrs['unfilled']}")
    print("   ", {c: (str(x[c].last_valid_index().date()), round(float(by[c]), 2)) for c in sorted(held & set(gone))})
    maps.SCRATCH = Path(sys.argv[2])
    clear()
    rows["1. C, map without any wallet list"] = second.book(x, rule.scores(door, windows=DAYS))
    second.show(rows)
    d = second.counted(rows["C"])
    d.after.groupby((d.index - second.SEC).normalize()).sum().to_csv(Path(sys.argv[1]).parent / "C_days.csv")
