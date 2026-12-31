# ruff: noqa: E501
"""The reruns of wave 3 (docs/research/next-level/prereg/reruns_wave3.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    R="python scripts/research_center.py run -- python scripts/nl/tests_reruns_wave3/run.py"
    $R --check                    # everything on made-up prices, no store
    $R --probe                    # look-ahead probe on the real panels, weights only
    $R --old                      # A and B: the record, and the old data run again today; needs the frozen plan
    $R --new --released <commit>  # C, C strict, C cut, once; needs the head's line in prereg/released.csv

Bought prices: statistics only leave this program. Daily paths and holdings stay under ext/sharadar/results/ in the
store, ``result.json`` (statistics, no name) goes to docs/research/next-level/results/reruns_wave3/.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, probes, reader, registry, rehearse, stats  # noqa: E402
from tests_reruns_wave1 import run as wave1  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_reruns_wave3 import books, counts, data, toy  # noqa: E402

CONFIG, ID, RERUNS = data.CONFIG, books.ID, books.RERUNS
READING, COMPARE = CONFIG["reading"], CONFIG["compare"]
HEADLINE, BESIDE = books.HEADLINE, books.BESIDE
T = pd.Timestamp
CODE = ("scripts/nl/tests_reruns_wave3", "config/research/reruns_wave3.yaml", "scripts/nl/tests_reruns_wave1",
        "config/research/reruns_wave1.yaml", "scripts/nl/tests_reruns_wave2/sectors.py",
        "config/research/reruns_wave2.yaml", "scripts/nl/bench", "scripts/nl/data", "scripts/nl/tests_mom_div",
        "scripts/nl/tests_ndx_leaders", "scripts/nl/tests_slope_rank", "scripts/nl/tests_learned_weights_v2",
        "config/research/mom_div.yaml", "config/research/ndx_leaders.yaml", "config/research/slope_rank.yaml",
        "config/research/momentum_rotation.yaml", "config/research/sector_relative.yaml", "config/strategies.yaml",
        "scripts/corrections/rotation.py", "scripts/corrections/sector_relative.py",
        "scripts/research_momentum_rotation.py", "scripts/research_sector_relative.py", "scripts/research_meanrev.py",
        "scripts/research/sharadar/panel.py", "config/research/sharadar_panel.yaml", "config/us_panel.yaml", "quantdesk")
RELEASED = "docs/research/next-level/prereg/released.csv"


# ---------------------------------------------------------------------------------------------- statistics
def within(daily: pd.DataFrame, span) -> pd.DataFrame:
    return daily.loc[T(span[0]) : T(span[1])]


def growth(x) -> float:
    return float(np.prod(1 + np.asarray(x)) ** (252 / len(x)) - 1)


def newey_t(x: np.ndarray, lags: int = 12) -> float:
    u = x - x.mean()
    s = u @ u + 2 * sum((1 - k / (lags + 1)) * (u[k:] @ u[:-k]) for k in range(1, lags + 1))
    return float(x.mean() / (s**0.5 / len(x)))


def against(net: pd.Series, rf: pd.Series, other: pd.Series) -> dict:
    """A book beside another line on the same days: money, risk, lead."""
    y = other.reindex(net.index)
    if y.isna().any() or net.isna().any():
        raise ValueError("a day of the span has no return")

    def sharpe(z):
        e = z - rf.reindex(net.index)
        return float(e.mean() / e.std(ddof=1) * 252**0.5)

    lead = (np.log1p(net) - np.log1p(y)).groupby(net.index.to_period("M")).sum()
    by_year = (np.log1p(net) - np.log1p(y)).groupby(net.index.year).sum()
    rest = net.index.year != by_year.idxmax()
    half = len(net) // 2
    return {"return_a_year": growth(net), "other_return_a_year": growth(y), "money_of_10000": float(1e4 * np.prod(1 + net)),
            "other_money_of_10000": float(1e4 * np.prod(1 + y)), "sharpe": sharpe(net), "other_sharpe": sharpe(y),
            "max_drawdown": stats.drawdown(net)["depth"], "other_max_drawdown": stats.drawdown(y)["depth"],
            "lead_t": newey_t(lead.to_numpy()), "years_ahead": int((by_year > 0).sum()), "years": int(len(by_year)),
            "best_year": int(by_year.idxmax()),
            "without_best_year": [growth(net[rest]), growth(y[rest]), sharpe(net[rest]), sharpe(y[rest])],
            "halves": [[growth(z), growth(y.loc[z.index])] for z in (net.iloc[:half], net.iloc[half:])]}


def word(gap: dict) -> str:
    """Section 5 of the plan, unrounded: C less B on the word's span."""
    d, s, hi = gap["points_a_year"]["difference"], gap["sharpe"]["difference"], gap["points_a_year"]["hi"]
    if d <= -READING["points_a_year"] and s <= -READING["sharpe"]:
        return "flattered" if hi < 0 else "weaker"
    return "stands"


def seen(gap: dict) -> float:
    """Chance in 100 to have given a worse word (by d alone) had the drop been 4 points, with the interval's own error."""
    from scipy.stats import norm

    d = gap["points_a_year"]
    error = (d["hi"] - d["lo"]) / (2 * 1.959964)
    return 100.0 if error <= 0 else float(100 * norm.cdf((READING["drop_seen"] - READING["points_a_year"]) / error))


def blamed_on_missing(gaps: dict) -> bool:
    """A worse word is laid on the missing companies only if they alone take 1.0 point or more."""
    return gaps["C_less_C_cut"]["points_a_year"]["difference"] <= -READING["points_a_year"]


def best_of(out: dict) -> dict:
    """The form with the highest t of its monthly lead over the fund on the whole span: a name for one of ten, no proof."""
    t = {k: (v["whole"]["fund"] if "whole" in v else v["top_tenth_against_fund"])["lead_t"] for k, v in out.items()}
    return {"form": max(t, key=t.get), "of": len(t), "t": t, "any_stands_out": any(v["out"]["stands_out"] for v in out.values())}


def higher(gap: dict) -> bool:
    return gap["points_a_year"]["difference"] >= READING["points_a_year"] and gap["sharpe"]["difference"] >= READING["sharpe"]


def lead_word(a: dict) -> str:
    money, risk = a["return_a_year"] > a["other_return_a_year"], a["sharpe"] > a["other_sharpe"]
    return "ahead" if money and risk else "behind" if not money and not risk else "ahead in one of two"


def stands_out(fund: dict, equal: dict) -> dict:
    """All must hold on the whole span for "one form stands out" (section 5)."""
    out = {"ahead_of_fund": lead_word(fund) == "ahead", "ahead_of_equal_weights": lead_word(equal) == "ahead",
           "t": bool(fund["lead_t"] >= READING["out_t"]),
           "without_best_year": bool(fund["without_best_year"][0] > fund["without_best_year"][1]
                                     and fund["without_best_year"][2] > fund["without_best_year"][3]),
           "both_halves": all(a > b for a, b in fund["halves"])}
    return {**out, "stands_out": all(out.values())}


def first_years(net: pd.Series, rf: pd.Series, fund: pd.Series, last: int = 2017) -> dict:
    """Every first year to the end: return and Sharpe ratio of the book and the fund. Description, no test."""
    out = {}
    for y in range(net.index[0].year, last + 1):
        x = net.loc[str(y) :]
        z = fund.reindex(x.index)
        e = [v - rf.reindex(x.index) for v in (x, z)]
        out[y] = [growth(x), growth(z), *(float(v.mean() / v.std(ddof=1) * 252**0.5) for v in e)]
    return out


# ---------------------------------------------------------------------------------------------- the paths
def panel_starts() -> dict[str, tuple[str, str]]:
    """``side read -> (first day, last day)``; the plan's front matter must say the same."""
    out = {}
    for rid, one in RERUNS.items():
        out[f"{rid}_old"] = (one["span_word"][0], CONFIG["end"])
        out[f"{rid}_new"] = (one["span_whole"][0], CONFIG["end"])
        out[f"{rid}_cut"] = (one["span_word"][0], CONFIG["end"])
    for index, first in COMPARE["span_old"].items():
        whole = min(o["span_whole"][0] for o in RERUNS.values() if o["index"] == index)
        out[f"compare_{index}_old"], out[f"compare_{index}_new"] = (first, CONFIG["end"]), (whole, CONFIG["end"])
    return out


def rotation_of(index: str) -> str:
    return next(r for r, o in RERUNS.items() if o["index"] == index and o["kind"] == "rotation")


def run_old(world, open_panel: Callable, team: str, keep: Callable, only: list[str]) -> dict:
    """A and B, and the two plain books on the old prices. Nothing bought is read."""
    out = {}
    for rid in only:
        one, old = RERUNS[rid], world.old(rid)
        panel = open_panel(f"{rid}_old", old)
        got = books.Runner(rid, team).run(panel, "old", "B", "parent", {"*": float(one["stopped_store_series"])})
        keep(rid, "B", got)
        record, what = world.record(rid)
        a, b = within(record, one["span_word"]), within(got.daily, one["span_word"])
        both = a.index.intersection(b.index)
        both = both[a.loc[both, "net"].notna()]
        gap = wave1.paired(b.loc[both], a.loc[both]) if len(both) else None
        bench = panel.prices[books._bench(panel)].pct_change(fill_method=None)
        if one["kind"] == "rotation" and len(both):                 # a new run of the old simulator
            engine.register_run(books.Runner(rid, team).info("A", "none", cell="old simulator"), panel.dataset, both,
                                a.loc[both, "excess"].to_numpy(), panel.ppy)
        out[rid] = {"record": what, "days_compared": int(len(both)), "drift": gap,
                    "record_figures": wave1.figures(a.loc[both], bench) if len(both) else None,
                    "B": wave1.figures(b, bench),
                    "B_against_fund": against(b["net"], b["rf"], bench),
                    "drift_to_explain_first": bool(gap and abs(gap["points_a_year"]["difference"]) > READING["drift_points_a_year"])}
        if one["kind"] == "rotation":
            index = one["index"]
            panel = open_panel(f"compare_{index}_old", old)
            for name in ("equal", "top_tenth"):
                keep(f"compare_{index}", f"{name}_B",
                     books.run_comparison(panel, index, name, "B", "parent", {"*": 0.0}, team))
    return out


def run_new(world, open_panel: Callable, team: str, keep: Callable, saved: Callable, only: list[str]) -> dict:
    """C, C strict, C cut and the readings. ``saved(rid, path)``: a daily path of ``run_old``."""
    b, made, out = world.bought(), world.tables(), {}
    plain: dict[tuple, pd.DataFrame] = {}
    for index in dict.fromkeys(RERUNS[r]["index"] for r in only):
        one = RERUNS[rotation_of(index)]
        new = data.new_dict(b, index, one["benchmark"] if world.real else toy.BENCH, kind="rotation", tables=made)
        panel = open_panel(f"compare_{index}_new", new)
        gaps = {}
        for name in ("equal", "top_tenth"):
            old, spans = within(saved(f"compare_{index}", f"{name}_B"), one["span_word"]), one["span_word"]
            for path, table in (("C", HEADLINE), ("C_strict", BESIDE)):
                got = books.run_comparison(panel, index, name, path, table,
                                           data.delisting(b, new["extra"]["member"].columns, table), team)
                keep(f"compare_{index}", f"{name}_{path}", got)
                plain[index, name if path == "C" else f"{name}_strict"] = got.daily
                gap = wave1.paired(within(got.daily, spans), old)
                gaps[f"{name}_{path}"] = {"less_B": gap, "word": word(gap), "seen_4_points": seen(gap)}
        fund = new["prices"].iloc[:, -1].pct_change(fill_method=None)
        x, whole = plain[index, "top_tenth"], [str(panel.eval_start.date()), CONFIG["end"]]
        out[f"compare_{index}"] = {
            "span_word": one["span_word"], "gaps": gaps, "span_whole": whole,
            "top_tenth_against_fund": against(x["net"], x["rf"], fund),
            "top_tenth_against_equal": against(x["net"], x["rf"], plain[index, "equal"]["net"]),
            "equal_against_fund": against(plain[index, "equal"]["net"], x["rf"], fund),
            "top_tenth_strict_against_fund": against(plain[index, "top_tenth_strict"]["net"], x["rf"], fund),
            "common": common(x, fund, index)}
        out[f"compare_{index}"]["out"] = stands_out(out[f"compare_{index}"]["top_tenth_against_fund"],
                                                    out[f"compare_{index}"]["top_tenth_against_equal"])
    for rid in only:
        one = RERUNS[rid]
        index, bench = one["index"], one["benchmark"] if world.real else toy.BENCH
        runner = books.Runner(rid, team)
        old = world.old(rid)
        found = counts.pairs_by_year(b, index, old)
        keep_days = data.priced_by_old(b, old, found)
        new = data.new_dict(b, index, bench, kind=one["kind"], tables=made)
        cut = data.new_dict(b, index, bench, kind=one["kind"], tables=made, keep=keep_days)
        del old
        columns = new["extra"]["member"].columns
        panels = {"new": open_panel(f"{rid}_new", new), "cut": open_panel(f"{rid}_cut", cut)}
        done, held = {"B": saved(rid, "B")}, None
        for path, side, table in (("C", "new", HEADLINE), ("C_strict", "new", BESIDE), ("C_cut", "cut", HEADLINE)):
            got = runner.run(panels[side], "new", path, table, data.delisting(b, columns, table))
            keep(rid, path, got)
            done[path] = got.daily
            held = got if path == "C" else held
        fund = panels["new"].prices[bench].pct_change(fill_method=None)
        w = {k: within(v, one["span_word"]) for k, v in done.items()}
        whole = within(done["C"], one["span_whole"])
        eq, top = (within(plain[index, n], one["span_whole"])["net"] for n in ("equal", "top_tenth"))
        gap = {k: wave1.paired(w[a], w[z]) for k, a, z in
               (("C_less_B", "C", "B"), ("C_strict_less_B", "C_strict", "B"), ("C_less_C_cut", "C", "C_cut"),
                ("C_cut_less_B", "C_cut", "B"))}
        late = [str((T(one["span_word"][1]) + pd.Timedelta(days=1)).date()), CONFIG["end"]]
        out[rid] = {
            "parent": one["parent"], "spans": {"word": one["span_word"], "whole": one["span_whole"]}, "gaps": gap,
            "headline_years": {"span": one["span_headline"], "C_less_B": wave1.paired(
                within(done["C"], one["span_headline"]), within(done["B"], one["span_headline"]))} if "span_headline" in one else None,
            "seen_4_points": seen(gap["C_less_B"]), "blamed_on_missing_companies": blamed_on_missing(gap),
            "exposure_on_the_first_day": {k: float(w[k]["exposure"].iloc[0]) for k in ("B", "C")},
            "word": word(gap["C_less_B"]), "word_on_the_cautious_side": word(gap["C_strict_less_B"]),
            "higher": higher(gap["C_less_B"]),
            "on_the_word_span": {k: against(v["net"], v["rf"], fund) for k, v in w.items()},
            "old_and_new_after_it": wave1.paired(within(done["C"], late), within(done["B"], late))
            if T(late[0]) < data.END - pd.Timedelta(days=60) else None,
            "whole": {"fund": against(whole["net"], whole["rf"], fund), "equal": against(whole["net"], whole["rf"], eq),
                      "top_tenth": against(whole["net"], whole["rf"], top),
                      "common": common(whole, fund, index), "double_cost_return_a_year": growth(whole["net_2x"]), "strict_return_a_year": growth(
                          within(done["C_strict"], one["span_whole"])["net"]),
                      "exposure": float(whole["exposure"].mean()), "turnover_a_year": float(whole["turnover"].mean() * 252)},
            "first_years": first_years(whole["net"], whole["rf"], fund),
            "names": what_was_held(held, found, b, one, world)}
        out[rid]["lead"] = {k: lead_word(out[rid]["whole"][k]) for k in ("fund", "equal", "top_tenth")}
        out[rid]["out"] = stands_out(out[rid]["whole"]["fund"], out[rid]["whole"]["equal"])
        first = out[rid]["on_the_word_span"]
        out[rid]["lost_the_lead"] = lead_word(first["B"]) == "ahead" != lead_word(first["C"])
        print(f"{rid}: {out[rid]['word']}", flush=True)
    return out


def common(daily: pd.DataFrame, fund: pd.Series, index: str) -> dict:
    """Against the fund from the first day on which every form of the index holds shares."""
    x = daily.loc[T(COMPARE["span_common"][index]) :]
    return against(x["net"], x["rf"], fund)


def what_was_held(got, found: pd.DataFrame, b: data.Bought, one: dict, world) -> dict:
    """Counts: names held, share of the money in names the old source never priced that year, endings by reason."""
    a, z = (T(d) for d in one["span_word"])
    held = got.held.loc[a:z]
    known = {(int(r.year), r.new) for r in found.itertuples()}
    stocks = [c for c in held.columns if c in b.level.columns]
    share, n = [], 0
    for y, part in held[stocks].groupby(held.index.year):
        lacked = [c for c in stocks if (int(y), c) not in known]
        share.append(books.held_share(part, lacked) * len(part))
        n += len(part)
    why = dict(zip(b.ends["column"], b.ends["reason"], strict=True))
    ended = {(d["date"], d["instrument"]) for d in got.diagnostics["delistings"] if a <= T(d["date"]) <= z}
    return {"names_held": int((held[stocks] > 1e-12).any().sum()), "share_of_money_in_names_old_lacked": sum(share) / max(n, 1),
            "ended_while_held": pd.Series([why.get(i, "?") for _, i in ended], dtype=object).value_counts().to_dict()}


# ---------------------------------------------------------------------------------------------- worlds
class Real:
    real = True

    def __init__(self):
        self._old: tuple | None = None
        self._bought = None

    def old(self, rid):
        return books.old_dict(rid)

    def record(self, rid):
        return books.record_daily(rid)

    def bought(self):
        self._bought = self._bought or data.load_bought()
        return self._bought

    def tables(self):
        return books.tables(self.bought())


def private(rid: str, path: str, what: str) -> Path:
    folder = counts.private_dir() / rid
    folder.mkdir(parents=True, exist_ok=True)
    return folder / f"{path}_{what}.parquet"


def keep_real(rid: str, path: str, got) -> None:
    got.daily.to_parquet(private(rid, path, "daily"))
    used = got.held.columns[(got.held != 0).any()]
    got.held[used].astype("float32").to_parquet(private(rid, path, "held"))


# ---------------------------------------------------------------------------------------------- made-up prices
def check(only: list[str], world=None) -> tuple[dict, dict, pd.DataFrame]:
    """The whole program on made-up prices under the rules of the side reads, rows in a throw-away folder."""
    pre, world = prereg.load(ID), world or toy.World()
    sides = {s.name: s for s in pre.side_reads}
    paths: dict[tuple, pd.DataFrame] = {}

    def open_panel(name, values):
        s = sides[name]
        return guard._build(pre, values, kind="side", dataset=s.dataset, start=s.start, end=s.end, ppy=s.ppy)

    def keep(rid, path, got):
        paths[rid, path] = got.daily

    with rehearse._throw_away_root(ID):
        for p in ("mom_div", "ndx_leaders", "slope_rank"):          # the parents' costs and grids are read from their plans
            (prereg.prereg_dir() / f"{p}.md").write_bytes(
                (ROOT / "docs/research/next-level/prereg" / f"{p}.md").read_bytes())
        old = run_old(world, open_panel, "rehearsal", keep, only)
        new = run_new(world, open_panel, "rehearsal", keep, lambda r, p: paths[r, p], only)
        rows = registry.read()
    if set(rows["purpose"]) != {"robustness"} or set(rows["candidate"]) != {ID}:
        raise RuntimeError("the rehearsal wrote rows with a wrong purpose or id")
    return old, new, rows


# ---------------------------------------------------------------------------------------------- gates
def codes_missing(pre) -> list[str]:
    text = " ".join(s.dataset for s in pre.side_reads)
    return [c for c in [*CONFIG["data_versions"].values(), CONFIG["panel_meta"]] if c not in text]


def git(*a: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)


def full(c: str) -> str:
    x = git("rev-parse", "--verify", "--quiet", f"{c}^{{commit}}")
    return x.stdout.strip() if len(c or "") >= 7 and x.returncode == 0 else ""


def released(commit: str | None) -> str:
    """The head's word, as in rerun_d1.py: the commit is on this branch, the committed table names it in the latest row of
    this id, and every file of the run is still that commit's."""
    want = full(commit or "")
    if not want or git("merge-base", "--is-ancestor", want, "HEAD").returncode:
        raise SystemExit("REFUSED: the bought prices are closed. --released needs the commit the head has released.")
    marks = git("show", f"HEAD:{RELEASED}")
    rows = [r for r in csv.DictReader(marks.stdout.splitlines()) if r.get("id") == ID]
    if not rows or not (rows[-1].get("by") or "").strip() or full(rows[-1].get("commit") or "") != want:
        raise SystemExit(f"REFUSED: no line for {ID} and {want[:12]} in the committed {RELEASED}.")
    changed = git("diff", "--name-only", want, "--", *CODE)
    if changed.returncode or changed.stdout.strip():
        raise SystemExit(f"REFUSED: the code is not the released one: {changed.stdout.split()[:5]}")
    return want


def same_as_old(old: dict, plan: str, commit: str) -> None:
    """The old paths must come from the same plan and the same code as the new ones, and hold all reruns."""
    if old["prereg_sha256"] != plan or set(old["reruns"]) != set(RERUNS):
        raise SystemExit("REFUSED: the old paths belong to another plan or are not complete: run --old again")
    changed = git("diff", "--name-only", old["code"]["commit"], commit, "--", *CODE)
    if changed.returncode or changed.stdout.strip():
        raise SystemExit(f"REFUSED: the code changed since --old: {changed.stdout.split()[:5]}")


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    g = p.add_mutually_exclusive_group(required=True)
    for name in ("check", "probe", "old", "new"):
        g.add_argument(f"--{name}", action="store_true")
    p.add_argument("--released", help="with --new: the commit in prereg/released.csv")
    p.add_argument("--only", default=",".join(RERUNS))
    p.add_argument("--cuts", type=int, default=4)
    p.add_argument("--team", default="momentum-r09")
    a = p.parse_args(argv)
    only, began = a.only.split(","), time.time()
    if a.check:
        old, new, rows = check(only)
        print(f"--check ok: {len(rows)} register rows in the rehearsal, {time.time() - began:.0f} s; words on made-up "
              f"prices: {[new[r]['word'] for r in only]}")
        return
    versions = data.require_versions()
    world = Real()
    if a.probe:
        probe(world, only, a.cuts)
        return
    pre, frozen = prereg.require_frozen(ID)
    state = reader.code_state(CODE)
    if state["uncommitted"] or codes_missing(pre):
        raise SystemExit(f"nothing was run: uncommitted {state['uncommitted']}, not named {codes_missing(pre)}")
    head = {"id": ID, "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"], "code": state, "data_versions": versions}
    target = counts.private_dir()

    def open_panel(name, values):
        return guard.side_panel(ID, name, lambda start, end: values)

    if a.old:
        if (target / "old.json").exists():
            raise SystemExit("REFUSED: the old paths were run already (old.json)")
        out = run_old(world, open_panel, a.team, keep_real, only)
        reader.write_json(target / "old.json", json_safe({**head, "reruns": out}))
        for rid, x in out.items():
            print(rid, json.dumps(json_safe({"days": x["days_compared"], "drift": x["drift"] and x["drift"]["points_a_year"],
                                             "explain first": x["drift_to_explain_first"]})))
        return
    if set(only) != set(RERUNS):
        raise SystemExit("REFUSED: the bought prices are opened once, for all reruns together (no --only)")
    commit = released(a.released)
    if not (target / "old.json").exists():
        raise SystemExit("REFUSED: run --old first")
    same_as_old(json.loads((target / "old.json").read_text()), pre.sha256, commit)
    if (target / "new_started").exists():
        raise SystemExit("REFUSED: the bought prices were opened already (new_started); only the head may allow another run")
    (target / "new_started").write_text(f"{registry.utc_now()} {commit}\n")
    out = run_new(world, open_panel, a.team, keep_real, lambda r, q: pd.read_parquet(private(r, q, "daily")), only)
    old = json.loads((target / "old.json").read_text())["reruns"]
    result = json_safe({**head, "released": commit, "old": old, "new": out, "best_of_ten": best_of(out)})
    reader.write_json(target / "result.json", result)
    reader.write_json(registry.research_dir() / "results" / ID / "result.json", result)
    print(f"done in {time.time() - began:.0f} s")


def summed(cells: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """All cells of a rule in one table: an order that moves in any of them moves the sum."""
    days = sorted(set().union(*(w.index for w in cells.values())))
    return sum(w.reindex(days).fillna(0.0) for w in cells.values()) / len(cells)


def probe(world, only: list[str], cuts: int) -> list[dict]:
    """Change everything after a day and see whether earlier orders move. Weights only, on panels no engine takes."""
    from bench.panel import synthetic_panel

    b, made, out = world.bought(), world.tables(), []
    for rid in only:
        one = RERUNS[rid]
        bench = one["benchmark"] if world.real else toy.BENCH
        new = data.new_dict(b, one["index"], bench, kind=one["kind"], tables=made)
        code = {c: f"SYN{k:04d}" for k, c in enumerate(new["prices"].columns)} | {bench: toy.BENCH}
        extra = {k: v.rename(columns=code) if isinstance(v, pd.DataFrame) and k not in ("factors",) else v
                 for k, v in new["extra"].items()}
        panel = synthetic_panel(new["prices"].rename(columns=code), new["rf"], extra=extra, eval_start=one["span_whole"][0])
        got = probes.lookahead(lambda q, r=rid: summed(books.orders(r, q, "new")), panel, {}, cuts=cuts, seed=0)
        out.append({"rerun": rid, "ok": got.ok, "message": got.message()})
        print(rid, "ok" if got.ok else got.message(), flush=True)
    return out


if __name__ == "__main__":
    main()
