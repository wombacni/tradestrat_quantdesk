"""One read of a European small-company fund behind three market filters, January 2022 to November
2026 (docs/research/next-level/prereg/europe_smallcap_filter.md; config/research/<id>.yaml).

    python scripts/nl/tests_europe_smallcap_filter/run.py --stage check
    python scripts/nl/tests_europe_smallcap_filter/run.py --stage run --reader <name>

``check`` sees nothing after 2021 and finds the development figures again. ``run`` reads once
through ``guard.locked_panel``, which refuses a plan that is not frozen, a second read, and the
developer as reader; it is the only path that fetches later prices. They stay in the store:
only statistics are written here."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT, ROOT / "scripts" / "nl"):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry  # noqa: E402

from tests_europe_smallcap_filter import claims, funds, rules  # noqa: E402

ID = "europe_smallcap_filter"
CFG = funds.CFG
SIGNAL, FUND, CASH = funds.CORE
FORMS = CFG["forms"]  # primary, second, third
UNIT, DOUBLE = CFG["costs"]["unit"], CFG["costs"]["double"]
_HERE = "scripts/nl/tests_europe_smallcap_filter"
CODE = (
    f"{_HERE}/run.py",
    f"{_HERE}/claims.py",
    f"{_HERE}/rules.py",
    f"{_HERE}/funds.py",
    f"config/research/{ID}.yaml",
    "quantdesk/providers/yahoo.py",
)


# ------------------------------------------------------------------------------- the figures
def book_of(returns, signal, line, form, a, z, bps=UNIT, days=rules.DAYS):
    """(held fund, cash, share held, net book) of one line from ``a`` to ``z``."""
    b = returns[line].loc[a:z].dropna()
    c = returns[CASH].reindex(b.index).fillna(0.0)
    e = rules.exposure(signal, form, days).reindex(b.index).ffill()
    return b, c, e, rules.book(b, c, e, bps)


def one_form(returns, signal, form, a, z) -> dict:
    """The claim's figures of one form on the fund of the claims, and what stands beside it."""
    b, c, e, net = book_of(returns, signal, FUND, form, a, z)
    m = claims.measure(b, net)
    const = e.mean() * b + (1 - e.mean()) * c
    gain, _, lo, hi = claims.boot(claims.months(net - const), **CFG["bootstrap"])
    s = rules.spells(rules.parts(signal, form).reindex(b.index).ffill(), b, c)
    done, n = s[~s["open"]], rules.years(b.index)
    high, low = rules.loss_dates(net)
    twice = book_of(returns, signal, FUND, form, a, z, DOUBLE)[3]
    return {
        **m,
        "reading": claims.reading(m),
        "loss_from": str(high.date()),
        "loss_to": str(low.date()),
        "share": float(e.mean()),
        "same_share": {
            "points": gain,
            "lo": lo,
            "hi": hi,
            "growth": rules.cagr(const),
            "loss": rules.largest_loss(const),
        },
        "exits_a_year": float(s["weight"].sum() / n),
        "order_days_a_year": float((e.diff().abs() > 1e-9).sum() / n),
        "back_higher": float(
            done.loc[done["fund"] > 0, "weight"].sum() / max(done["weight"].sum(), 1e-9)
        ),
        "double_cost": claims.measure(b, twice),
        "by_year": {int(y): float((1 + x).prod() - 1) for y, x in net.groupby(net.index.year)},
        "sharpe": float((net - c).mean() / (net - c).std(ddof=1) * 252**0.5),
    }


def evaluate(returns: pd.DataFrame, signal: pd.Series, a, z) -> dict:
    """Everything the plan reports. ``signal`` holds the warm-up; figures count from ``a``."""
    held = returns[FUND].loc[a:z].dropna()
    high, low = rules.loss_dates(held)
    out = {
        "forms": {f: one_form(returns, signal, f, a, z) for f in FORMS.values()},
        "held": {
            "growth": rules.cagr(held),
            "loss": rules.largest_loss(held),
            "loss_from": str(high.date()),
            "loss_to": str(low.date()),
            "by_year": {
                int(y): float((1 + x).prod() - 1) for y, x in held.groupby(held.index.year)
            },
        },
        "days": len(held),
        "period": [str(held.index[0].date()), str(held.index[-1].date())],
    }
    out["lines"] = {}
    for line in returns:
        if line not in (CASH, FUND) and returns[line].loc[a:z].notna().sum() > 250:
            out["lines"][line] = {}
            for f in FORMS.values():
                b, _, _, net = book_of(returns, signal, line, f, a, z)
                out["lines"][line][f] = claims.measure(b, net)
    out["other_days"] = []
    for shift in range(1, 5):  # the quarters moved by 1 to 4 days
        days = tuple((k - shift) if k else 20 - shift for k in rules.DAYS)
        b, _, _, net = book_of(returns, signal, FUND, "present", a, z, days=days)
        out["other_days"].append(claims.measure(b, net))
    return out


def made_up(first="2019-01-01", last="2026-11-30", seed=0) -> tuple[pd.DataFrame, pd.Series]:
    """Returns of the same form without any market behind them, for tests and the rehearsal."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range(first, last)
    market = pd.Series(rng.normal(0.0003, 0.011, len(days)), days)
    r = pd.DataFrame({t: market + rng.normal(0, 0.003, len(days)) for t in CFG["funds"]})
    r[SIGNAL], r[CASH] = market, 0.0001
    return r, market


# ---------------------------------------------------------------------------------- the data
def warm(r: pd.DataFrame) -> pd.Series:
    """The signal index: the published market in front of the fund's first day, then the fund."""
    market = r[SIGNAL].dropna()
    before = funds.published(funds.DEV_END)["market"]
    return pd.concat([before[before.index < market.index[0]], market])


def fetch(start, end) -> dict:
    """Called by the guard after the read is logged: later prices are fetched here and only here.
    To 2021 the pinned development prices stand; the days after come from the new download."""
    table, dropped = funds.repaired(funds.raw(funds.fetch_judged(end), end), funds.dollars(end))
    new = table.pct_change(fill_method=None)
    old = funds.development()[0].pct_change(fill_method=None)
    r = pd.concat([old, new[new.index > funds.DEV_END].reindex(columns=old.columns)])
    r = r[r.index <= pd.Timestamp(end)]
    both = old.index.intersection(new.index)
    apart = (old.loc[both, FUND] - new.loc[both, FUND]).abs()
    note = pd.DataFrame(
        {
            "days_apart": [int((apart > 0.005).sum())],
            "dropped_after_2021": [sum(d > funds.DEV_END for v in dropped.values() for d in v)],
        }
    )
    r = r.dropna(subset=list(funds.CORE))
    level = (1 + r[[FUND, SIGNAL]]).cumprod()
    return {
        "prices": level,
        "rf": r[CASH],
        "extra": {"returns": r, "note": note},
        "static": ("note",),
    }


def preflight() -> None:
    """The provider still serves every core line as pinned, asked with the 2021 end only."""
    with tempfile.TemporaryDirectory() as where:
        funds.fetch_development(Path(where))
        now = funds.repaired(funds.raw(Path(where), funds.DEV_END), funds.dollars(funds.DEV_END))[0]
    then = funds.development()[0]
    for t in funds.CORE:
        days = then.index.intersection(now.index)
        a, b = (x.loc[days, t].pct_change(fill_method=None) for x in (then, now))
        far = int(((a - b).abs() > 0.005).sum())
        if len(days) < 0.98 * len(then) or far > 10:
            raise SystemExit(
                f"{t}: the provider now serves another history ({far} days differ, "
                f"{len(days)} of {len(then)} days): nothing later was fetched"
            )


# -------------------------------------------------------------------------------- the stages
def results_dir() -> Path:
    return registry.research_dir() / "results" / ID


def stage_check() -> dict:
    funds.check_files()
    r = funds.development()[0].pct_change(fill_method=None)
    if r.index.max() > funds.DEV_END:
        raise SystemExit("a day after 2021 in the development data")
    signal, found = warm(r), {}
    for span, want in CFG["development"].items():
        a, z = span.split("-")
        out = evaluate(r, signal, a, z)
        have = {"held": out["held"], **out["forms"]}
        for name, figures in want.items():
            got = [round(100 * have[name]["growth"], 1), round(100 * have[name]["loss"], 1)]
            print(
                f"{span} {name}: growth {got[0]:+.1f}% a year, largest loss {got[1]:.1f}%",
                "" if name == "held" else f"| {have[name]['reading']} by the plan's bounds",
            )
            if got != figures:
                raise SystemExit(f"{span} {name}: {figures} was not found again")
        found[span] = out
    page({**evaluate(*made_up(), "2022", "2026"), **LABELS})
    print("the whole path ran on made-up returns; no price after 2021 was fetched or loaded")
    return found


def unchanged_since(commit: str) -> None:
    """The code that runs is the code that was frozen."""
    for name in CODE:
        done = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{commit}:{name}"], capture_output=True
        )
        if done.returncode != 0 or done.stdout != (ROOT / name).read_bytes():
            raise SystemExit(f"{name} is not the file of the frozen commit {commit[:8]}")


def stage_run(reader: str) -> dict:
    out = results_dir()
    if (out / "result.json").exists():
        raise SystemExit(f"{out}/result.json exists: the years are read once")
    pre, frozen = prereg.require_frozen(ID)  # refuses before any data is opened
    unchanged_since(frozen["commit"])
    funds.check_files()
    page({**evaluate(*made_up(), "2022", "2026"), **LABELS})  # a fault must show before the read
    preflight()
    panel = guard.locked_panel(ID, pre.sha256, fetch, reader)
    r = panel.extra["returns"]
    result = evaluate(r, warm(r), panel.eval_start, panel.eval_end)
    note, period = panel.extra["note"].iloc[0], (panel.eval_start, panel.eval_end)
    info = {"team": reader, "candidate": ID}
    registry.record_many(
        [
            (
                engine.RunInfo(
                    hypothesis_id=role,
                    params={"form": form},
                    purpose="robustness" if role == "third" else "locked",
                    **info,
                ),
                panel.dataset,
                period,
                result["forms"][form]["sharpe"],
                f"net, lag 1, over the money fund; reading {result['forms'][form]['reading']}",
            )
            for role, form in FORMS.items()
        ]
    )
    result |= {
        "id": ID,
        "reader": reader,
        "prereg_sha256": pre.sha256,
        "commit": frozen["commit"],
        "written": registry.utc_now(),
        "complete": panel.eval_end >= pd.Timestamp(pre.locked_end) - pd.Timedelta(5, "D"),
        "days_apart_to_2021": int(note["days_apart"]),
        "bad_prints_dropped": int(note["dropped_after_2021"]),
    }
    out.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(result, indent=1) + "\n")
    (out / "RESULT.md").write_text(page(result))
    print(page(result))
    return result


LABELS = {
    "reader": "nobody",
    "written": "made up",
    "complete": True,
    "days_apart_to_2021": 0,
    "bad_prints_dropped": 0,
}
NAMES = {
    "present": "present filter (down over 12 months and 1 month)",
    "ema_10_50": "owner's daily filter (10-day against 50-day exponential mean)",
    "partial": "desk's other form (half out on 12 months, all on both)",
}
MEANING = {
    "PASS": "the insurance worked at a bearable price",
    "NOT SHOWN": "neither shown nor refuted",
    "AGAINST": "it insured next to nothing, or cost more than twice the bearable price",
}


def page(r: dict) -> str:
    """The figures as a page, without comment beyond the fixed readings."""
    f, held = r["forms"], r["held"]
    first = f[FORMS["primary"]]

    def pct(x):
        return f"{100 * x:+.1f}%"

    def row(name, m):
        return (
            f"| {name} | {pct(m['growth'])} | {m['behind']:.1f} | {pct(m['loss'])} | "
            f"{m['ratio']:.2f} |"
        )

    lines = [
        f"# {ID}: result of the one read",
        "",
        f"Pre-registration `prereg/{ID}.md`, {r['period'][0]} to {r['period'][1]}, reader "
        f"{r['reader']}, {r['written']}."
        + ("" if r["complete"] else " **The prices end before the planned last month.**"),
        "",
        f"**{first['reading']}** (primary claim, the present filter): {MEANING[first['reading']]}.",
        "",
        f"- Second claim, the owner's daily filter: **{f[FORMS['second']]['reading']}**. It "
        "does not change the verdict.",
        f"- Third line, outside the verdict: {f[FORMS['third']]['reading']}.",
        "",
        "## The three forms side by side",
        "",
        "Xtrackers MSCI Europe Small Cap in euro, after costs. The held fund: "
        f"{pct(held['growth'])} a year, largest loss {pct(held['loss'])} "
        f"({held['loss_from']} to {held['loss_to']}).",
        "",
        "| | Growth a year | Points behind the fund | Largest loss | Share of the fund's loss | "
        "Exits a year | Order days a year | Back at a higher price | Share held | Reading |",
        "|---|---|---|---|---|---|---|---|---|---|",
        *(
            row(NAMES.get(k, k), m) + f" {m['exits_a_year']:.1f} | {m['order_days_a_year']:.1f} | "
            f"{m['back_higher']:.0%} | {m['share']:.0%} | {m['reading']} |"
            for k, m in f.items()
        ),
        "",
        "## Beside it, no pass rule",
        "",
        "| Against the fund held at the same average share | Points a year (95%) | Largest loss of "
        "that mix |",
        "|---|---|---|",
        *(
            f"| {k} | {m['same_share']['points']:+.1f} ({m['same_share']['lo']:+.1f} to "
            f"{m['same_share']['hi']:+.1f}) | {pct(m['same_share']['loss'])} |"
            for k, m in f.items()
        ),
        "",
        "| Year | Fund held | " + " | ".join(f) + " |",
        "|" + "---|" * (2 + len(f)),
        *(
            f"| {y} | {pct(v)} | " + " | ".join(pct(m["by_year"][y]) for m in f.values()) + " |"
            for y, v in held["by_year"].items()
        ),
        "",
        "| Line, form | Growth a year | Points behind | Largest loss | Share of its loss |",
        "|---|---|---|---|---|",
        *(row(f"{k}, double cost", m["double_cost"]) for k, m in f.items()),
        *(row(f"{t}, {k}", m) for t, x in r["lines"].items() for k, m in x.items()),
        *(
            row(f"present filter, its days {i} earlier", m)
            for i, m in enumerate(r["other_days"], 1)
        ),
        "",
        f"Data: {r['bad_prints_dropped']} bad prints dropped after 2021; "
        f"{r['days_apart_to_2021']} days to 2021 differ by more than half a point between the "
        "pinned and the new download.",
        "",
    ]
    return "\n".join(lines)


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
