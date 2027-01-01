# ruff: noqa: E501
"""events_flow-r12: the first check of the one rule on the eight quarters left alone. Plan: notes/events_flow-r12_plan.md.

    r12_check.py trial     the whole path on the learning quarters, known already
    r12_check.py chances   how often the lines are met at full, half and a third of the size, and at nothing
    r12_check.py run       once, on the head's word: the quarters left alone

The map is the one in the store whose hash stands in the settings. `run` writes its mark before the first price is opened and its
figures after; with the mark there it never runs again. Daily series go to the store, not into the repository."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import r12_door as learning  # noqa: E402
import r12_maps as maps  # noqa: E402
import r12_rule as rule  # noqa: E402
import r12_second as second  # noqa: E402
import yaml  # noqa: E402

ROOT = learning.ROOT
CONFIG = ROOT / "config/research/ef_linked_coins.yaml"
NOTES = ROOT / "docs/research/center/departments/events_flow/notes"
CFG = yaml.safe_load(CONFIG.read_text())
R, LINES = CFG["rule"], CFG["lines"]
WINDOWS = tuple(R["windows_hours"])
PRIVATE = Path(os.environ.get("QUANTDESK_STORE", "")) / CFG["map"]
RESULT = NOTES / "events_flow-r12_check.txt"
assert (tuple(R["moments_utc"]), R["held_hours"], R["filled_hours_later"], R["share_each_side"], R["fee"], R["least_coins"]) == (second.CLOCK, second.HELD, second.WAIT, second.SHARE, second.FEE, second.LEAST)


def the_map(where: Path = PRIVATE) -> Path:
    """The folder of the map, refused if a single window differs."""
    x = hashlib.sha256()
    for f in sorted((where / "people").glob("month_*")):
        x.update(f.name.encode())
        x.update(f.read_bytes())
    if x.hexdigest() != CFG["map_sha256"]:
        raise learning.Closed("this is not the map of the plan")
    return where


def door_for(which: str):
    """The learning door, or a second one with the same lock turned to the quarters left alone."""
    if which == "learning":
        return learning
    if not CFG["word_of_the_head"]:
        raise learning.Closed("the head has not given the word")
    spec = importlib.util.spec_from_file_location("r12_door_check", learning.__file__)
    d = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(d)
    d.LEARN = [pd.Period(q, "Q") for q in learning.HALVES["quarters_left_alone"]]
    assert not set(d.LEARN) & set(learning.LEARN) and max(d.LEARN).year <= 2024
    return d


def setup(which: str):
    maps.SCRATCH = PRIVATE
    d = door_for(which)
    second.door = d
    second.fixed.cache_clear()
    return d


def days(b: pd.DataFrame) -> pd.DataFrame:
    b = second.counted(b)
    return b[["after", "twice", "cost", "funding", "gain"]].groupby((b.index - second.SEC).normalize()).sum()


def twin(job: tuple) -> np.ndarray:
    which, k = job
    d = setup(which)
    lot = pd.Series(np.random.default_rng(20270102 + k).random(len(d.hours("close").columns)), d.hours("close").columns)
    return days(second.book(d.hours("close"), rule.scores(d, windows=WINDOWS, lot=lot))).after


def books(which: str) -> dict:
    d = setup(which)
    x = d.hours("close")
    when = rule.moments(d)
    s = lambda **kw: rule.scores(d, windows=kw.pop("windows", WINDOWS), when=when, **kw)  # noqa: E731
    good = s()
    return {"the rule": second.book(x, good), "own move alone": second.book(x, s(parts=("own",))), "circle alone": second.book(x, s(parts=("circle",))), "circle's whole move less own": second.book(x, s(rises=False)),
            "one day only": second.book(x, s(windows=(24,))), "by theme": second.book(x, s(ties=("theme",))), "by like movement": second.book(x, s(ties=("price",))), "filled 6 hours later": second.book(x, good, wait=6)}


def errors(x: pd.Series) -> float:
    """Mean of the weeks over its error."""
    w = x.groupby(x.index.to_period("W")).sum()
    return float(w.mean() / w.std() * np.sqrt(len(w)))


def verdict(rule_: pd.DataFrame, own: pd.DataFrame, twins: np.ndarray) -> tuple[dict, list[bool]]:
    a = rule_.after
    q = a.groupby(a.index.to_period("Q")).sum()
    v = {"1 ratio after all cost": a.mean() / a.std() * 365**0.5, "2 a year at twice the cost, %": 36500 * rule_.twice.mean(), "3 share of twins beaten, after all cost": float(np.mean(a.sum() > twins)), "4 ahead of the own move alone, in errors, after all cost": errors(a - own.after), "5 quarters above zero, after all cost": int((q > 0).sum())}
    x = list(v.values())
    return v, [x[0] >= LINES["ratio_after_cost"], x[1] > 0, x[2] >= LINES["twins_beaten"], x[3] > LINES["ahead_of_own_in_errors"], x[4] >= LINES["quarters_above_zero"]]


def words(ok: list[bool]) -> str:
    pays, circle = ok[0] and ok[1] and ok[4], ok[2] and ok[3]
    return "HELD" if pays and circle else "PAYS, CIRCLE NOT SHOWN" if pays else "CIRCLE HINTED, MONEY MISSED" if circle else "NOT SHOWN"


def whole(which: str) -> None:
    the_map()
    b = books(which)
    with ProcessPoolExecutor(2) as ex:
        t = list(ex.map(twin, [(which, k) for k in range(LINES["twins"])]))
    second.show(b)
    d = {k: days(v) for k, v in b.items()}
    sums = np.array([x.sum() for x in t])
    v, ok = verdict(d["the rule"], d["own move alone"], sums)
    n = len(d["the rule"])
    print(f"\n{len(t)} twins after all cost, % a year: mean {36500 * sums.mean() / n:.1f}, width {36500 * sums.std() / n:.1f}, 95th {36500 * np.quantile(sums, .95) / n:.1f}, highest {36500 * sums.max() / n:.1f}")
    for (k, x), o in zip(v.items(), ok, strict=True):
        print(f"line {k}: {x:.2f} {'met' if o else 'MISSED'}")
    print("-> " + words(ok))
    a = d["the rule"].after
    print("\nbeside it, without a say:", {f"{y}": f"{36500 * g.mean():.1f}%" for y, g in a.groupby(a.index.year)}, "| worst days:", {str(i.date()): round(100 * z, 1) for i, z in a.nsmallest(8).items()})
    hour = second.counted(b["the rule"]).after
    c = hour.cumsum()
    print(f"largest loss by the hour {100 * (c.cummax().clip(lower=0) - c).max():.1f}% of the stake; worst hour {100 * hour.min():.1f}%; orders without a bar {b['the rule'].attrs['unfilled']}")
    who = b["the rule"].attrs["by coin"].sort_values()
    print(f"coins: {int((who != 0).sum())}, above zero {(who[who != 0] > 0).mean():.0%}; best five bring {100 * who[-5:].sum():.1f} of {100 * who.sum():.1f} points, worst five {100 * who[:5].sum():.1f}")
    name = which.replace(" ", "_")
    out = {"rule": d["the rule"], "own": d["own move alone"], "whole move": d["circle's whole move less own"], "theme": d["by theme"]}
    pd.DataFrame({f"{k}{c}": v["after" if not c else "cost"] for k, v in out.items() for c in ("", " cost")} | {"twins": np.mean(t, axis=0)}).to_csv(PRIVATE / f"days_{name}.csv")
    (PRIVATE / f"twins_{name}.json").write_text(json.dumps((36500 * sums / n).tolist()))


def loss(x: np.ndarray) -> np.ndarray:
    c = np.cumsum(x, axis=1)
    return (np.maximum.accumulate(np.maximum(c, 0), axis=1) - c).max(axis=1)


def chances(runs: int = 20_000) -> None:
    """Weeks of the workshop in blocks of four, drawn again; the gain BEFORE cost set as named, the cost left as it is.
    A circle that tells nothing leaves a rule that earns what the twins earn, not what the own move alone earns."""
    d = pd.read_csv(PRIVATE / "days_learning.csv", index_col=0, parse_dates=True)
    width = np.std(json.loads((PRIVATE / "twins_learning.json").read_text())) / 36500 * 7
    w = d.groupby(d.index.to_period("W")).sum()
    w = w[d.groupby(d.index.to_period("W")).size() == 7]
    rng = np.random.default_rng(3)
    at = (rng.integers(0, len(w) - 3, (runs, 26))[:, :, None] + np.arange(4)).reshape(runs, 104)
    a_year = 36500 / 7
    for form in ("rule", "whole move"):
        cost, cost_own = w[f"{form} cost"].mean(), w["own cost"].mean()
        big = {"rule": w[form].mean() + cost, "own": w.own.mean() + cost_own, "twins": w.twins.mean() + cost_own}
        swing = d[form].std() * 7**0.5 / w[form].std()  # the ratio is taken from days
        late = 3.3 / a_year  # lead over the own move in the four late learning quarters
        truth = {"all as in the workshop": (big["rule"], 1), "half of it": (big["rule"] / 2, 0.5), "a third of it": (big["rule"] / 3, 1 / 3), "own move whole, lead of the late quarters": (big["own"] + late, 1), "own move whole, circle tells nothing": (big["twins"], 1), "nothing at all": (0, 0)}
        print(f"\nform: {form}")
        for name, (gain, size) in truth.items():
            r = (w[form] - w[form].mean()).to_numpy()[at] + gain - cost
            o = (w.own - w.own.mean()).to_numpy()[at] + size * big["own"] - cost_own
            t = (w.twins - w.twins.mean()).to_numpy()[at] + size * big["twins"] - cost_own
            diff = r - o
            ok = np.column_stack([r.mean(1) / (r.std(1) * swing) * (365 / 7) ** 0.5 >= LINES["ratio_after_cost"], r.mean(1) - cost > 0, r.mean(1) - t.mean(1) > 1.645 * width, diff.mean(1) / (diff.std(1) / 104**0.5) > LINES["ahead_of_own_in_errors"], (r.reshape(runs, 8, 13).sum(2) > 0).sum(1) >= LINES["quarters_above_zero"]])
            word = pd.Series([words(list(x)) for x in ok]).value_counts(normalize=True).mul(100).round(1).to_dict()
            big_loss = 100 * np.quantile(loss(r[:4000]), [0.5, 0.9])
            print(f"{name}: after cost {a_year * (gain - cost):.1f}% a year | lines 1 to 5 in {(100 * ok.mean(0)).round().astype(int).tolist()} of 100 | {word} | largest loss by weeks {big_loss[0]:.0f}%, one in ten {big_loss[1]:.0f}%")


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "chances":
        chances()
    elif step == "trial":
        whole("learning")
    elif step == "run":
        the_map()
        if not CFG["word_of_the_head"]:
            raise learning.Closed("the head has not given the word")
        with RESULT.open("x") as h:  # fails if the mark is there
            h.write(f"events_flow-r12, first check, opened on the head's word {CFG['word_of_the_head']}\n")
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            whole("left alone")
        with RESULT.open("a") as h:
            h.write(said.getvalue())
        print(said.getvalue())
