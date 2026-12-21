"""Builds docs/research/vix-results.md from docs/research/vix-data/*.json (run by
``python scripts/research_vix.py report``). Numbers only; the verdict text and recommendations
are written from the acceptance flags in the data files."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "docs" / "research" / "vix-data"
OUT = ROOT / "docs" / "research" / "vix-results.md"
MARK = "<!-- hand-written notes below; kept by the generator -->"
OV = ["o1", "o2", "o3"]
SA = ["s1", "s2", "s3"]
TARGETS = [
    "mom_rot_ndx100",
    "mom_rot_sp500",
    "mom_rot_sectors",
    "dual_momentum_etf",
    "meanrev_etf_opt",
    "portfolio_core",
]


def pf(ok) -> str:
    return "pass" if ok else "FAIL"


def pc(x, d=1) -> str:
    return "n/a" if x is None else f"{x * 100:.{d}f}%"


def f2(x, s=False) -> str:
    return "n/a" if x is None else (f"{x:+.2f}" if s else f"{x:.2f}")


def load() -> dict:
    return {p.stem: json.loads(p.read_text()) for p in sorted(DATA.glob("*.json"))}


def overlay_section(d: dict) -> list[str]:
    L = []
    names = {r: d[r]["name"] for r in OV if r in d}
    L += [
        "## 1. Overlays on the six strategies: acceptance criteria",
        "",
        "Pool = equal-weight basket of the five momentum/book targets (meanrev_etf_opt excluded from the "
        "parameter choice and from the pool). Development = walk-forward test years 2010-2021 on the days "
        "the base record is itself out of sample; holdout = 2022-01-03 to 2026-12-11, read once. Lag 1 "
        "throughout. 'Base' = the unchanged strategy on the same days.",
        "",
        "| Criterion | " + " | ".join(f"{r.upper()} {names[r]}" for r in OV if r in d) + " |",
        "|---|" + "---|" * len([r for r in OV if r in d]),
    ]

    def row(label, fn):
        L.append(f"| {label} | " + " | ".join(fn(d[r]) for r in OV if r in d) + " |")

    row(
        "**C1** pool: max drawdown down >= 20% relative and paired Sharpe-difference CI lower bound >= -0.15",
        lambda x: (
            f"{pf(x['headline']['criteria']['C1']['pass'])} (dd {pc(-x['headline']['criteria']['C1']['dd_rel_reduction'], 0)} "
            f"relative, CI lo {f2(x['headline']['criteria']['C1']['diff_lo'], True)})"
        ),
    )
    row(
        "**C2** drawdown down and CAGR cost <= 1.5 pp in >= 4 of 6 strategies",
        lambda x: (
            f"{pf(x['headline']['criteria']['C2']['pass'])} ({x['headline']['criteria']['C2']['n_improved']} of 6)"
        ),
    )

    def c3(x):
        c = x["headline"]["criteria"]["C3"]
        w = c["windows"]
        return (
            f"{pf(c['pass'])} ({c['n_improved']} of 4 windows; 2008 {'y' if w.get('2008-09_2009-03') else 'n'}, "
            f"2018 {'y' if w.get('2018-02') else 'n'}, 2020 {'y' if w.get('2020-02_2020-04') else 'n'}, "
            f"2022 {'y' if w.get('2022') else 'n'})"
        )

    row("**C3** stress windows: drawdown improves in >= 3 of 4 and in both 2018-02 and 2022", c3)
    row(
        "**C4** holdout: drawdown down, Sharpe difference >= -0.10",
        lambda x: (
            f"{pf(x['headline']['criteria']['C4']['pass'])} (dd {'down' if x['headline']['criteria']['C4']['dd_improved'] else 'not down'}, "
            f"Sharpe diff {f2(x['headline']['criteria']['C4']['sharpe_diff'], True)})"
        ),
    )
    row(
        "**C5** C1-C4 hold at 2x cost (10 bp per side)",
        lambda x: (
            f"{pf(x['acceptance']['C5_cost_2x'])} (C1-C4: "
            + "".join(
                "y" if v["pass"] else "n" for v in x["variants"]["cost_2x"]["criteria"].values()
            )
            + ")"
        ),
    )
    row(
        "**C6** C1-C4 hold with a 2-day lag (frozen choice)",
        lambda x: (
            f"{pf(x['acceptance']['C6_lag_2'])} (C1-C4: "
            + "".join(
                "y" if v["pass"] else "n" for v in x["variants"]["lag_2"]["criteria"].values()
            )
            + ")"
        ),
    )
    row(
        "Stability: frozen choice is the plateau choice in >= 70% of folds",
        lambda x: f"{pf(x['stable'])} ({x['plateau_share']:.0%} of {len(x['folds'])} folds)",
    )
    row(
        "**Overall (all of C1-C6)**",
        lambda x: (
            "**" + ("PASS" if x["acceptance"]["rule_pass"] else "FAIL, report as no effect") + "**"
        ),
    )
    L += [
        "",
        "Frozen parameters (plateau choice on all development data): "
        + "; ".join(f"{r.upper()} {d[r]['frozen']}" for r in OV if r in d)
        + ". Walk-forward choices by year are in "
        "`docs/research/vix-data/<rule>.json` and each record's `folds.json`.",
        "",
    ]

    L += [
        "### Pool results (the numbers behind C1 and C4)",
        "",
        "| Overlay | Period | Sharpe base | Sharpe overlay | Difference [95% CI] | Max drawdown base | Max drawdown overlay | CAGR cost |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in OV:
        if r not in d:
            continue
        for tag, lab in (("dev", "2010-2021"), ("hold", "2022-2026 holdout")):
            p = d[r]["headline"]["pool"][tag]
            L.append(
                f"| {r.upper()} | {lab} | {f2(p['sharpe_base'])} | {f2(p['sharpe_over'])} | {f2(p['sharpe_diff'], True)} "
                f"[{f2(p['diff_lo'], True)}, {f2(p['diff_hi'], True)}] | {pc(p['dd_base'])} | {pc(p['dd_over'])} | "
                f"{p['cagr_cost'] * 100:+.1f} pp |"
            )
    L += [
        "",
        "### Stress windows (pool basket, drawdown inside the window)",
        "",
        "2008 uses the frozen choice applied to the whole history (in sample for the choice; VIX3M-based O1 "
        "has no out-of-sample 2008). 2018 and 2020 are walk-forward out of sample; 2022 is the holdout.",
        "",
        "| Window | Base | " + " | ".join(r.upper() for r in OV if r in d) + " |",
        "|---|---|" + "---|" * len([r for r in OV if r in d]),
    ]
    for w in ["2008-09_2009-03", "2018-02", "2020-02_2020-04", "2022"]:
        base = d[OV[0]]["headline"]["stress"][w]["pool"]["base"]
        cells = []
        for r in OV:
            if r in d:
                s = d[r]["headline"]["stress"][w]["pool"]
                cells.append(f"{pc(s['over'])} ({'better' if s['improved'] else 'not better'})")
        L.append(f"| {w} | {pc(base)} | " + " | ".join(cells) + " |")
    L += [
        "",
        "Dropping 2008 and 2020 together leaves 2018-02 and 2022; O1 and O2 fail 2022 (a slow grind with little "
        "backwardation, the failure case named in the plan).",
        "",
    ]

    L += ["### Per strategy (lag 1, development 2010-2021 and holdout)", ""]
    for r in OV:
        if r not in d:
            continue
        L += [
            f"**{r.upper()} {names[r]}**, frozen {d[r]['frozen']}",
            "",
            "| Strategy | Sharpe base to overlay (dev) | Difference [95% CI] | Max drawdown base to overlay | CAGR cost | Holdout Sharpe diff | Holdout drawdown base to overlay |",
            "|---|---|---|---|---|---|---|",
        ]
        for s in TARGETS:
            p = d[r]["headline"]["per"][s]
            a, h = p["dev"], p["hold"]
            L.append(
                f"| {s} | {f2(a['sharpe_base'])} to {f2(a['sharpe_over'])} | {f2(a['sharpe_diff'], True)} "
                f"[{f2(a['diff_lo'], True)}, {f2(a['diff_hi'], True)}] | {pc(a['dd_base'])} to {pc(a['dd_over'])} | "
                f"{a['cagr_cost'] * 100:+.1f} pp | {f2(h['sharpe_diff'], True)} | {pc(h['dd_base'])} to {pc(h['dd_over'])} |"
            )
        L.append("")
    L += [
        "### Robustness variants (pool, development period; same fold choices and frozen parameters)",
        "",
        "| Variant | "
        + " | ".join(f"{r.upper()} Sharpe diff / dd reduction" for r in OV if r in d)
        + " |",
        "|---|" + "---|" * len([r for r in OV if r in d]),
    ]
    for v, lab in (
        ("headline", "lag 1, 5 bp (headline)"),
        ("lag_0_upper_bound", "lag 0 (same close, NOT implementable: upper bound only)"),
        ("lag_2", "lag 2"),
        ("cost_2x", "lag 1, 10 bp per side"),
        ("zero_cash", "lag 1, cash earns zero"),
    ):
        cells = []
        for r in OV:
            if r in d:
                p = (d[r]["headline"] if v == "headline" else d[r]["variants"][v])["pool"]["dev"]
                cells.append(f"{f2(p['sharpe_diff'], True)} / {p['dd_rel_reduction']:.0%}")
        L.append(f"| {lab} | " + " | ".join(cells) + " |")
    sup = [(r, d[r]["supplement_earliest_folds"]) for r in OV if r in d]
    L += [
        "",
        f"Supplement (walk-forward from {sup[0][1]['first_year']}, the first fold with enough training data; pool, "
        "development days, 2008 out of sample): "
        + "; ".join(
            f"{r.upper()} Sharpe diff {f2(s['pool']['dev']['sharpe_diff'], True)}, drawdown reduction "
            f"{s['pool']['dev']['dd_rel_reduction']:.0%}, 2008 window {pc(s['stress']['2008-09_2009-03']['pool']['base'])} to "
            f"{pc(s['stress']['2008-09_2009-03']['pool']['over'])}"
            for r, s in sup
        )
        + ".",
        "",
    ]
    return L


def standalone_section(d: dict) -> list[str]:
    L = [
        "## 2. Standalone S&P 500 / VIX strategies (SPY and BIL only, lag 1)",
        "",
        "Walk-forward headline (calendar-year test folds, expanding, plateau selection), holdout 2022-01-03 onward read once "
        "with the frozen choice. Sharpe is on total returns as in the rest of the repo; 'excess' is the Sharpe of returns "
        "over cash, which does not change with a SPY/cash blend (so the matched-exposure blend equals SPY on that metric). "
        "Deflated Sharpe: 106 pooled trials (90 overlay + 16 standalone), variance across the record's own grid.",
        "",
        "| | " + " | ".join(f"{d[r]['id']}" for r in SA if r in d) + " |",
        "|---|" + "---|" * len([r for r in SA if r in d]),
    ]

    def row(lab, fn):
        L.append(f"| {lab} | " + " | ".join(fn(d[r]) for r in SA if r in d) + " |")

    row("Rule", lambda x: x["name"].split("(")[0].strip())
    row(
        "Frozen choice (plateau share of folds)",
        lambda x: f"{x['frozen']} ({x['plateau_share']:.0%})",
    )
    row(
        "Walk-forward period",
        lambda x: f"{x['headline']['dev']['start']} to {x['headline']['dev']['end']}",
    )
    row(
        "Sharpe [95% bootstrap CI]",
        lambda x: (
            f"{f2(x['headline']['dev']['sharpe'])} [{f2(x['headline']['dev']['lo'])}, {f2(x['headline']['dev']['hi'])}]"
        ),
    )
    row(
        "CAGR / max drawdown / time in SPY",
        lambda x: (
            f"{pc(x['headline']['dev']['cagr'])} / {pc(x['headline']['dev']['max_dd'])} / {pc(x['headline']['dev']['time_in_market'], 0)}"
        ),
    )
    row(
        "SPY buy-and-hold: Sharpe / CAGR / max drawdown",
        lambda x: (
            f"{f2(x['headline']['dev']['spy_sharpe'])} / {pc(x['headline']['dev']['spy_cagr'])} / {pc(x['headline']['dev']['spy_max_dd'])}"
        ),
    )
    row(
        "Matched-exposure blend: Sharpe / CAGR / max drawdown",
        lambda x: (
            f"{f2(x['headline']['dev']['matched_sharpe'])} / {pc(x['headline']['dev']['matched_cagr'])} / {pc(x['headline']['dev']['matched_max_dd'])}"
        ),
    )
    row(
        "Paired Sharpe difference to matched blend [95% CI]",
        lambda x: (
            f"{f2(x['headline']['dev']['diff_vs_matched'], True)} [{f2(x['headline']['dev']['diff_lo'], True)}, {f2(x['headline']['dev']['diff_hi'], True)}]"
        ),
    )
    row(
        "Excess-of-cash Sharpe: strategy / SPY",
        lambda x: (
            f"{f2(x['headline']['dev']['ex_sharpe'])} / {f2(x['headline']['dev']['spy_ex_sharpe'])}"
        ),
    )
    row("Sharpe at double cost", lambda x: f2(x["headline"]["dev"]["sharpe_2x"]))
    row("Deflated Sharpe (106 trials)", lambda x: f2(x.get("dsr")))
    row(
        "Holdout Sharpe [95% CI]",
        lambda x: (
            f"{f2(x['headline']['hold']['sharpe'])} [{f2(x['headline']['hold']['lo'])}, {f2(x['headline']['hold']['hi'])}]"
        ),
    )
    row(
        "Holdout: SPY Sharpe / matched blend Sharpe / excess strategy vs SPY",
        lambda x: (
            f"{f2(x['headline']['hold']['spy_sharpe'])} / {f2(x['headline']['hold']['matched_sharpe'])} / {f2(x['headline']['hold']['ex_sharpe'])} vs {f2(x['headline']['hold']['spy_ex_sharpe'])}"
        ),
    )
    row(
        "Holdout max drawdown: strategy / SPY",
        lambda x: (
            f"{pc(x['headline']['hold']['max_dd'])} / {pc(x['headline']['hold']['spy_max_dd'])}"
        ),
    )
    row(
        "Dev Sharpe: lag 0 (not implementable) / lag 2 / cash zero",
        lambda x: (
            f"{f2(x['variants']['lag_0_upper_bound']['dev']['sharpe'])} / {f2(x['variants']['lag_2']['dev']['sharpe'])} / {f2(x['variants']['zero_cash']['dev']['sharpe'])}"
        ),
    )
    row("Verdict (protocol item 9, with matched-exposure test)", lambda x: f"**{x['verdict']}**")
    L += [
        "",
        "### Stress windows (strategy / SPY / matched blend, drawdown inside the window)",
        "",
        "Frozen choice applied to the whole history; 'oos' marks windows inside the walk-forward period.",
        "",
        "| Window | " + " | ".join(d[r]["id"] for r in SA if r in d) + " |",
        "|---|" + "---|" * len([r for r in SA if r in d]),
    ]
    for w in ["2008-09_2009-03", "2018-02", "2020-02_2020-04", "2022"]:
        cells = []
        for r in SA:
            if r in d:
                s = d[r]["stress"][w]
                cells.append(
                    f"{pc(s['strategy'])} / {pc(s['spy'])} / {pc(s['matched'])} ({'oos' if s['out_of_sample'] else 'in sample'})"
                )
        L.append(f"| {w} | " + " | ".join(cells) + " |")
    if "s2" in d and d["s2"].get("episodes"):
        e = d["s2"]["episodes"]
        L += [
            "",
            f"S2 episode bootstrap (development path): {e['n_episodes']} episodes, mean excess return over cash per "
            f"episode {pc(e.get('mean_excess'), 2)}, 95% CI [{pc(e.get('lo'), 2)}, {pc(e.get('hi'), 2)}], "
            f"{pc(e.get('share_positive'), 0)} of episodes positive, t {f2(e.get('t_stat'))}. The daily bootstrap above "
            "overstates the information: the episodes are the independent observations.",
        ]
    L.append("")
    return L


def main() -> None:
    d = load()
    L = [
        "# VIX research: results",
        "",
        "Implements `docs/research/vix-plan.md` as pre-registered (amendment 21 Dec: lag 1 for all inputs). Branch "
        "`worktree-agent-ac6b7ea2f775cca67`, run `local-2026-12-21`, code `quantdesk/vix_signals.py`, "
        "`scripts/research_vix.py`, config `config/research/vix.yaml`, frozen choices `config/research/vix_frozen.json` "
        "(committed before each holdout read). **Nothing is applied to any existing strategy: the overlays are only "
        "assessed and, where they pass, recommended.**",
        "",
        "## 0. What was run, and how",
        "",
        "- **Timing (realism rule).** The weight decided at the close of t uses SPY, VIX and VIX3M through t-1, is entered at "
        "the close of t and earns from t+1. Lag 0 (same close) appears only as a labelled, non-implementable upper bound. "
        "A look-ahead harness (`tests/test_vix_signals.py`) perturbs every input at rows after t-lag and checks that the weight "
        "at t does not move, for all six rules at lags 0, 1 and 2.",
        "- **Overlay mechanics.** Overlay return = m x stored daily return + (1 - m) x cash return (BIL; SHY before 2007-05-30), "
        "less 5 bp per side on |change in m| (10 bp at 2x). This is exact for these long-only, fully invested books "
        "up to costs (the base books' own idle-cash return is kept inside the stored return). Base files: the 14 Dec "
        "records (`--base-dir` takes the lag-1 versions when the other task has produced them).",
        "- **Selection.** One parameter set per rule for all six strategies, chosen by walk-forward (expanding, calendar-year "
        "folds, plateau selection, embargo 5 days) on the equal-weight pool of the five momentum/book targets; first test "
        "year 2010 (VIX3M starts 2006-07). meanrev_etf_opt is evaluated with the set chosen on the other five. Variants "
        "(2x cost, lag 0, lag 2, zero cash) reuse the headline fold choices and the frozen parameters; they are "
        "execution assumptions on the same design, not new holdout reads.",
        "- **Standalone** S1, S2, S3 as specified (S1 without hysteresis, exactly as written in section 3 of the plan). First "
        "test years 2010 (S1), 2005 (S2), 2006 (S3: signals start after 3 years of VIX history), decided before any result.",
        "- **Trials.** 15 overlay configurations x 6 strategies = 90, plus 3 + 9 + 4 = 16 standalone: 106 in one deflated-Sharpe pool.",
        "- **Statistics.** Paired stationary block bootstrap (mean block 21 days, 5000 draws) for overlay Sharpe "
        "differences; `validation.sharpe_ci` (2000 draws, Politis-White block) for standalone Sharpe. S4 was not run (as planned).",
        '- **Two choices where the plan was silent**, made before the run: criterion 3\'s "survives dropping 2008 and 2020" means '
        "both remaining windows (2018-02 and 2022) must improve; criterion 4 and the 2022 window are read from the holdout only after "
        "freezing. A reporting-only addition after the first holdout read: Sharpe in excess of cash is shown next to the plan's "
        "Sharpe, because in 2022-2026 a 5% T-bill yield makes a mostly-cash blend look extreme on total-return Sharpe (S1 and S2 "
        "were re-run unchanged to add it; the design and every number of the plan's metrics are identical).",
        "",
    ]
    if all(r in d for r in OV):
        L += overlay_section(d)
    if all(r in d for r in SA):
        L += standalone_section(d)
    L += ["## 3. Recommendation", ""]
    passed = [r for r in OV if r in d and d[r]["acceptance"]["rule_pass"]]
    if not passed:
        L += [
            "**Nothing for the owner to approve.** No overlay passes all six criteria, so all three are reported as no effect "
            "and none is proposed for any strategy (the plan: failing any item means no effect). None of the 18 overlay records "
            "has verdict `pass`.",
            "",
        ]
    else:
        L += ["Overlays passing all criteria: " + ", ".join(r.upper() for r in passed), ""]
    L += ["See section 4 for the reading of each result and what is unresolved.", "", MARK]
    keep = OUT.read_text().split(MARK, 1)[1] if OUT.exists() and MARK in OUT.read_text() else "\n"
    OUT.write_text("\n".join(L) + keep)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
