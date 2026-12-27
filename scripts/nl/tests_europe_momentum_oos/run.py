"""One read of the published European size-by-momentum portfolios from January 2022
(docs/research/next-level/prereg/europe_momentum_oos.md; settings: config/research/<id>.yaml).

    python scripts/nl/tests_europe_momentum_oos/run.py --stage check
    python scripts/nl/tests_europe_momentum_oos/run.py --stage run --reader <name>

``check`` never loads a row after 2021. ``run`` reads once through ``guard.locked_panel``, which
refuses a file that is not frozen, a second read, and the developer as reader. Only statistics are
written: the portfolio returns are the author's data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT / "scripts" / "nl") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts" / "nl"))

from bench import engine, guard, prereg, registry  # noqa: E402

ID = "europe_momentum_oos"
SETTINGS = ROOT / "config" / "research" / f"{ID}.yaml"
CFG = yaml.safe_load(SETTINGS.read_text())
DEV_END = pd.Timestamp("2021-12-31")
CODE = ("scripts/nl/tests_europe_momentum_oos/run.py", f"config/research/{ID}.yaml")


# ------------------------------------------------------------------------------- the book
def cells(k: int) -> list[str]:
    """The five momentum groups of size fifth ``k``, losers first, winners last."""
    if k not in (2, 3, 4):
        raise ValueError("the two outer fifths have other names and are not used here")
    return [f"ME{k} PRIOR{j}" for j in range(1, 6)]


def gap(frames: dict, k: int, weights: str = "vw") -> pd.Series:
    """Winners less all five groups of the same size fifth. Weights: companies x mean size (value)
    or companies (equal) of the month's row, which the author states as of the month before."""
    c = cells(k)
    ret = frames[f"ret_{weights}"][c]
    w = frames["firms"][c] * (frames["size"][c] if weights == "vw" else 1.0)
    w = w.where(ret.notna())
    out = ret[c[-1]] - (ret * w).sum(axis=1) / w.sum(axis=1)
    if out.isna().any():
        raise ValueError(f"fifth {k}: a month without winners or without a group")
    return out


# --------------------------------------------------------------------------- the statistic
def draws(x: np.ndarray, block: int, runs: int, seed_or_rng) -> np.ndarray:
    """Means of ``runs`` circular block samples of ``x``."""
    rng = np.random.default_rng(seed_or_rng)
    n = len(x)
    starts = rng.integers(0, n, (runs, -(-n // block)))
    i = (starts[..., None] + np.arange(block)).reshape(runs, -1)[:, :n] % n
    return x[i].mean(axis=1)


def measure(x, runs=None, blocks=None, seed=None) -> dict:
    """Points a year (monthly mean x 12) with the area's t and 95% range (the wider of the block
    lengths), the one-sided p of "not above zero" (the larger one) and the plain t."""
    b = CFG["bootstrap"]
    runs, blocks = runs or b["runs"], blocks or b["blocks"]
    seed = b["seed"] if seed is None else seed
    x = np.asarray(x, float)
    if not np.isfinite(x).all() or len(x) < 24:
        raise ValueError("at least 24 months without holes")
    mean, out, rng = x.mean(), {}, np.random.default_rng(seed)
    error, p = 0.0, 0.0
    for block in blocks:
        z = draws(x, block, runs, rng)
        p = max(p, (1 + int((z - mean >= mean).sum())) / (1 + runs))
        if z.std(ddof=1) > error:
            error = z.std(ddof=1)
            out["lo"], out["hi"] = (float(v) * 1200 for v in np.percentile(z, [2.5, 97.5]))
    plain = mean / (x.std(ddof=1) / len(x) ** 0.5)
    return {"months": len(x), "points": mean * 1200, "error": error * 1200, "t": mean / error,
            **out, "p_one_sided": p, "t_plain": plain,
            "tracking": x.std(ddof=1) * 12**0.5 * 100, "months_above": float((x > 0).mean())}


def reading(points: float, p: float) -> str:
    """The three readings fixed in the pre-registration."""
    if p < CFG["pass_p"] and points > 0:
        return "PASS"
    return "AGAINST" if points < CFG["against_below"] else "NOT SHOWN"


def net(points: float, k: int) -> dict:
    """Gross points less turnover x cost, by country group: arithmetic, no new data."""
    c, out = CFG["costs"], {}
    for name, (currency, tax) in c["groups"].items():
        for level, half in c["half_spread"].items():
            trip = 2 * (half[k] + c["fee"] + currency) + tax
            out.setdefault(name, {})[level] = points - c["turnover"][k] * trip / 100
    return out


def evaluate(frames: dict) -> dict:
    """The claim, its reading and the secondary figures. ``frames`` hold the judged months only."""
    claim = gap(frames, 2)
    main = measure(claim)
    third, equal = gap(frames, 3), gap(frames, 2, "ew")
    year = claim.index.year
    out = {
        "claim": main, "reading": reading(main["points"], main["p_one_sided"]),
        "secondary": {
            "third fifth, value weights": measure(third),
            "second fifth, equal weights": measure(equal),
            "published momentum factor, long less short": measure(frames["factor"]["WML"]),
        },
        "by_year": {int(y): {"points": float(claim[year == y].sum() * 100),
                             "months": int((year == y).sum())} for y in sorted(set(year))},
        "net_second_fifth": net(main["points"], 2),
        "net_third_fifth": net(float(third.mean() * 1200), 3),
    }
    out["sharpe"] = {"claim": sharpe(claim), "third": sharpe(third), "equal": sharpe(equal),
                     "factor": sharpe(frames["factor"]["WML"])}
    return out


def sharpe(x) -> float:
    return float(x.mean() / x.std(ddof=1) * 12**0.5)


def power(dev: pd.Series, months: int) -> dict:
    """Share of made-up periods in which the test passes: development months, mean taken out and a
    true gain put in, drawn in blocks of three months."""
    s, b = CFG["power"], CFG["bootstrap"]
    rng = np.random.default_rng(s["seed"])
    x = dev.to_numpy() - dev.mean()
    n, hits = len(x), dict.fromkeys(s["gains"], 0)
    for _ in range(s["sims"]):
        i = (rng.integers(0, n, -(-months // 3))[:, None] + np.arange(3)).ravel()[:months] % n
        y = x[i]
        need = max(np.quantile(draws(y, k, b["runs"], rng) - y.mean(), 1 - CFG["pass_p"])
                   for k in b["blocks"])
        for true in s["gains"]:
            hits[true] += y.mean() + true / 1200 > need
    return {true: float(h / s["sims"]) for true, h in hits.items()}


# -------------------------------------------------------------------------------- the data
def folder() -> Path:
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE")
    return Path(store) / "ext" / "french" / "clean"


def check_files(where: Path) -> None:
    """The versions named in the settings, or nothing is loaded. Hashes bytes, shows no value."""
    for one in CFG["files"].values():
        path = where / f"{one['name']}.parquet"
        if hashlib.sha256(path.read_bytes()).hexdigest() != one["sha256"]:
            raise SystemExit(f"{path.name} is not the version of the pre-registration")


def load(end, where: Path | None = None) -> dict:
    """The five tables, wide, months up to ``end`` only (the cut is part of the read)."""
    where = where or folder()
    out = {}
    for key, one in CFG["files"].items():
        x = pd.read_parquet(where / f"{one['name']}.parquet",
                            filters=[("date", "<=", pd.Timestamp(end))])
        if x.index.max() > pd.Timestamp(end):
            raise RuntimeError("a row after the cut was loaded")
        out[key] = x.set_index("series", append=True)["value"].unstack().astype(float)
    return out


def fetch(start, end) -> dict:
    """What the guard wants: levels of the claim as prices, no T-bill, the tables as extras."""
    frames = load(end)
    level = (1 + gap(frames, 2)).cumprod().to_frame("WINNERS_LESS_GROUP")
    return {"prices": level, "rf": pd.Series(0.0, level.index), "extra": frames}


def judged(frames: dict, start, end) -> dict:
    return {k: v.loc[pd.Timestamp(start):pd.Timestamp(end)] for k, v in frames.items()}


def made_up(months: int, points: float = 6.0, seed: int = 0, start="2022-01-31") -> dict:
    """Tables of the same form with a planted gain of the winners; for tests and the rehearsal."""
    rng = np.random.default_rng(seed)
    days = pd.date_range(start, periods=months, freq="ME", name="date")
    names = [c for k in (2, 3, 4) for c in cells(k)]
    market = rng.normal(0.006, 0.05, (months, 1))
    ret = pd.DataFrame(market + rng.normal(0, 0.015, (months, len(names))), days, names)
    for k in (2, 3, 4):
        ret[cells(k)[-1]] += points / 1200 * 1.25          # the winners are a fifth of the group
    ones = pd.DataFrame(100.0, days, names)
    return {"ret_vw": ret, "ret_ew": ret + rng.normal(0, 0.001, ret.shape), "firms": ones,
            "size": ones * 5,
            "factor": pd.DataFrame({"WML": rng.normal(0.005, 0.03, months)}, days)}


# ------------------------------------------------------------------------------ the stages
def results_dir() -> Path:
    return registry.research_dir() / "results" / ID


def stage_check() -> dict:
    where = folder()
    check_files(where)
    frames = load(DEV_END, where)
    found = {
        "2010-2021": measure(gap(frames, 2).loc["2010":]),
        "2016-2021": measure(gap(frames, 2).loc["2016":]),
        "2010-2021 fifth 3": measure(gap(frames, 3).loc["2010":]),
    }
    for name, want in CFG["development"].items():
        have = found[name]
        print(f"{name}: {have['points']:+.2f} points, t {have['t']:.2f}, "
              f"p {have['p_one_sided']:.4f}")
        if round(have["points"], 1) != want["points"] or round(have["t"], 1) != want["t"]:
            raise SystemExit(f"{name}: the development figure {want} was not found again")
    found["power"] = power(gap(frames, 2).loc["2010":], CFG["months"])
    print("power (share of passes by true gain, points a year):", found["power"])
    evaluate(made_up(CFG["months"]))
    print("the whole path ran on made-up tables; no month after 2021 was loaded")
    return found


def unchanged_since(commit: str) -> None:
    """The code that runs is the code that was frozen."""
    for name in CODE:
        done = subprocess.run(["git", "-C", str(ROOT), "show", f"{commit}:{name}"],
                              capture_output=True)
        if done.returncode != 0 or done.stdout != (ROOT / name).read_bytes():
            raise SystemExit(f"{name} is not the file of the frozen commit {commit[:8]}")


def stage_run(reader: str) -> dict:
    out = results_dir()
    if (out / "result.json").exists():
        raise SystemExit(f"{out}/result.json exists: the months are read once")
    pre, frozen = prereg.require_frozen(ID)                    # refuses before any data is opened
    unchanged_since(frozen["commit"])
    check_files(folder())
    evaluate(made_up(CFG["months"]))                           # a fault must show before the read
    panel = guard.locked_panel(ID, pre.sha256, fetch, reader)
    frames = judged(panel.extra, panel.eval_start, panel.eval_end)
    if len(frames["ret_vw"]) != CFG["months"]:
        raise RuntimeError(f"{len(frames['ret_vw'])} months, not {CFG['months']}")
    result = evaluate(frames)
    period = (panel.eval_start, panel.eval_end)
    note = "gross, lag 0 of the author's month-end sort that skips a month; reading {}"
    info = {"team": reader, "candidate": ID, "params": {}}
    s = result["sharpe"]
    registry.record_many([
        (engine.RunInfo(hypothesis_id="claim", purpose="locked", **info), panel.dataset, period,
         s["claim"], note.format(result["reading"])),
        *((engine.RunInfo(hypothesis_id=f"secondary_{k}", purpose="robustness", **info),
           panel.dataset, period, s[k], "secondary, no pass rule")
          for k in ("third", "equal", "factor")),
    ])
    result |= {"id": ID, "reader": reader, "prereg_sha256": pre.sha256,
               "commit": frozen["commit"], "written": registry.utc_now(),
               "period": [str(d.date()) for d in period],
               "files": {k: v["sha256"] for k, v in CFG["files"].items()}}
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    (out / "RESULT.md").write_text(page(result))
    print(page(result))
    return result


def page(r: dict) -> str:
    """The figures as a page, without comment beyond the fixed readings."""
    meaning = {
        "PASS": "strong support that the published gain, before costs, went on",
        "NOT SHOWN": "not shown, consistent with a smaller effect or none",
        "AGAINST": "evidence against: a true gain of 3 points would give so low a mean in one of "
                   "twenty cases",
    }
    third = r["net_third_fifth"]
    sign = " The sign is negative." if r["reading"] == "NOT SHOWN" and r["claim"]["points"] < 0 \
        else ""

    def line(name, m):
        return (f"| {name} | {m['points']:+.1f} | {m['lo']:+.1f} to {m['hi']:+.1f} | {m['t']:.1f} "
                f"| {m['t_plain']:.1f} | {m['p_one_sided']:.3f} |")
    rows = [f"# {ID}: result of the one read", "",
            f"Pre-registration `prereg/{ID}.md`, {r['period'][0]} to {r['period'][1]}, "
            f"{r['claim']['months']} months, reader {r['reader']}, {r['written']}.", "",
            f"**{r['reading']}**: {meaning[r['reading']]}.{sign}", "",
            "Points a year before costs, dollars.", "",
            "| | Points | 95% range | t (blocks) | t (plain) | One-sided p |",
            "|---|---|---|---|---|---|",
            line("**Claim: second fifth, value weights**", r["claim"]),
            *(line(f"secondary: {n}", m) for n, m in r["secondary"].items()), "",
            "| Year | Points | Months |", "|---|---|---|",
            *(f"| {y} | {v['points']:+.1f} | {v['months']} |" for y, v in r["by_year"].items()), "",
            "After assumed costs (central, high), arithmetic on the gross figure:", "",
            "| Group | Second fifth | Third fifth |", "|---|---|---|",
            *(f"| {g} | {v['central']:+.1f}, {v['high']:+.1f} | {third[g]['central']:+.1f}, "
              f"{third[g]['high']:+.1f} |" for g, v in r["net_second_fifth"].items()), ""]
    return "\n".join(rows)


def main(argv=None) -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--stage", choices=("check", "run"), required=True)
    p.add_argument("--reader", default="")
    a = p.parse_args(argv)
    if a.stage == "check":
        stage_check()
    elif not a.reader.strip():
        raise SystemExit("--stage run needs --reader: someone who did not develop the test")
    else:
        stage_run(a.reader.strip())


if __name__ == "__main__":
    main()
