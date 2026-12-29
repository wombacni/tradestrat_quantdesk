# ruff: noqa: E501
"""Plan `cr_new_perp_short`: the figures, the two gates of step 1, the four words of step 2, the page and the files.

`Run` works on any market, made up or real; `step` is the only way to real outcomes and asks the locks of build.py first. Files go to the store (json, cases without prices,
daily series of the account), the page to docs/research/center/departments/crypto/notes, one row for every form looked at to the register.
"""

from __future__ import annotations

import json
from functools import cached_property
from types import SimpleNamespace

import build
import numpy as np
import pandas as pd
from book import (
    FC,
    STRESSED,
    UNKNOWN,
    A,
    Account,
    Result,
    account,
    crash_rows,
    jumps,
    largest_loss,
    outcome,
    to_days,
)
from cases import CFG, HOLD, PLAN, Case, Market, Period, find, period
from scipy.stats import t as student

E = CFG["evidence"]
YEAR, ZERO = 365, 1e-12
CRASH_DAY = pd.Timestamp("2025-10-10")
STEP1_SAYS = "These years chose the idea; a pass is no evidence."                                # fixed sentences of the page
WATCHING_SAYS = "This is no proof."
ACCOUNT_SAYS = "It holds only a part of the judged cases; its figure is not the claim."
NO_NAME = "no find, no name"
TWICE = {"fee": 2.0, "spread": 2.0, "impact": 2.0}


# ------------------------------------------------------------------ statistics

def by_week(x: np.ndarray, week: np.ndarray) -> dict:
    """Mean, error clustered by week with G / (G - 1), one-sided p against t with G - 1 degrees of freedom."""
    x = np.asarray(x, float)
    g = np.unique(week, return_inverse=True)[1] if len(x) else np.zeros(0, int)
    n, k = len(x), int(g.max()) + 1 if len(x) else 0
    if k < 2:
        return {"n": n, "weeks": k, "mean": float(x.mean()) if n else np.nan, "error": np.nan, "t": np.nan, "p": 1.0}
    m = x.mean()
    e = float(np.sqrt((np.bincount(g, x - m) ** 2).sum() * k / (k - 1)) / n)
    t = float(m / e) if e > 0 else float(np.sign(m) * np.inf) if abs(m) > ZERO else 0.0
    return {"n": n, "weeks": k, "mean": float(m), "error": e, "t": t, "p": float(student.sf(t, k - 1))}


def without_best(x: np.ndarray, n: int = E["watching_without_best"]) -> float:
    return float(np.sort(x)[:-n].mean()) if len(x) > n else np.nan


def word(s: dict, without: float) -> str:
    """The first that matches."""
    if s["mean"] > ZERO and s["p"] <= E["confirmed_p"]:
        return "CONFIRMED"
    if s["mean"] > ZERO and s["p"] <= E["watching_p"] and without > ZERO:
        return "WORTH WATCHING"
    if not s["mean"] > ZERO:
        return "AGAINST"
    return "NOT SHOWN"


def gates(net: dict, lead: dict) -> dict[str, bool]:
    return {"D1 mean net result above zero": net["mean"] > ZERO, "D2 mean above that of the same coins four weeks later": lead["mean"] > ZERO}


def name_of_a_find(later: dict, like: dict) -> str:
    a, b = later["mean"] > ZERO, like["mean"] > ZERO
    if a and b:
        if max(later["p"], like["p"]) <= E["confirmed_p"]:
            return "a short on new perpetuals"
        return "a short on new perpetuals paid; whether that is more than a short on young coins (busy days) is not shown"
    return " and ".join(x for x, no in (("a short on young coins", not a), ("a short on busy days", not b)) if no)


# ------------------------------------------------------------------ one period

class Run:
    def __init__(self, M: Market, P: Period):
        if M.real:                                                                             # prices of the archive: no outcome without the locks
            build.gate(M.real)
            M.allowed = True
        self.M, self.P, self.F = M, P, find(M, P)
        self.main = self.results()
        self.keep = [n for n, r in self.main.items() if r is not None]
        self.day = pd.DatetimeIndex([M.day(self.F.cases[n].k) for n in self.keep])
        self.week = (self.day - pd.to_timedelta(self.day.day_of_week, unit="D")).to_numpy()
        self.net = self.column(self.main)

    def results(self, cases: dict[int, Case] | None = None, **kw) -> dict[int, Result | None]:
        return {n: outcome(self.M, c, **kw) for n, c in (dict(enumerate(self.F.cases)) if cases is None else cases).items()}

    def column(self, R: dict, what=lambda r: r.net()) -> np.ndarray:
        """One value for each case of `keep`; nan where this form has none."""
        return np.array([what(R[n]) if R.get(n) is not None else np.nan for n in self.keep])

    def stat(self, x: np.ndarray, among: np.ndarray | None = None) -> dict:
        m = np.isfinite(x) & (True if among is None else among)
        return by_week(x[m], self.week[m])

    # -------------------------------------------------------------- the claim and the two leads
    @cached_property
    def later(self) -> dict:
        return self.results(self.F.later)

    @cached_property
    def like(self) -> dict:
        return self.results(self.F.like)

    def lead(self, other: dict) -> np.ndarray:
        return self.column(self.main, lambda r: r.before()) - self.column(other, lambda r: r.before())

    @cached_property
    def claim(self) -> dict:
        return self.stat(self.net)

    @cached_property
    def lead_later(self) -> dict:
        return self.stat(self.lead(self.later))

    @cached_property
    def lead_like(self) -> dict:
        return self.stat(self.lead(self.like))

    def word(self) -> str:
        return word(self.claim, without_best(self.net))

    def gates(self) -> dict[str, bool]:
        return gates(self.claim, self.lead_later)

    # -------------------------------------------------------------- every other line
    def of(self, what) -> np.ndarray:
        return np.array([what(self.F.cases[n]) for n in self.keep])

    def lines(self) -> dict[str, dict]:
        M, x = self.M, self.net
        known = self.of(lambda c: M.known[c.i]).astype(bool)
        weeks, g = np.unique(self.week, return_inverse=True)
        best = weeks[int(np.argmax(np.bincount(g, x)))] if len(x) else None
        opened = self.day + pd.Timedelta(hours=1)
        crash = (opened < CRASH_DAY + pd.Timedelta(days=1)) & (opened + pd.Timedelta(hours=HOLD) > CRASH_DAY)
        file = self.column(self.main, lambda r: float(r.lost_file)) > 0
        late = self.of(lambda c: M.late[c.i]).astype(bool)
        bitcoin = self.results(against=np.array([M.btc]))
        return {"known coins": self.stat(x, known), "new coins": self.stat(x, ~known), "costs twice": self.stat(self.column(self.main, lambda r: r.net(**TWICE))),
                "10 bp and twice the spread": self.stat(self.column(self.main, lambda r: r.net(**STRESSED))), "before costs": self.stat(self.column(self.main, lambda r: r.before())),
                "fill a day later": self.stat(self.column(self.results(later=24))), "without the week that adds most": self.stat(x, self.week != best),
                "without the cases open on 10 October 2025": self.stat(x, ~crash), "short alone": self.stat(self.column(self.main, lambda r: r.short_alone())),
                "against Bitcoin alone": self.stat(self.column(bitcoin)), "maintenance margin 10%": self.stat(self.column(self.results(maintenance=FC["maintenance_shown"]))),
                "without the cases that lack a funding file": self.stat(x, ~file), "names first seen to November 2025": self.stat(x, ~late)}

    def split(self) -> dict[str, float]:
        c = self.column
        return {"price of the short": float(np.mean(c(self.main, lambda r: r.price_short()))), "price of the ten": float(np.mean(c(self.main, lambda r: r.price_long()))),
                "funding": float(np.mean(c(self.main, lambda r: r.funding()))), "costs": -float(np.mean(c(self.main, lambda r: r.costs())))}

    # -------------------------------------------------------------- the account
    @cached_property
    def usd(self) -> dict[int, float]:
        return {n: c.usd for n, c in enumerate(self.F.cases)}

    @cached_property
    def accounts(self) -> dict[str, Account]:
        M, s = self.M, A["stake_usd"]
        crash = crash_rows(M)
        self.crash = crash
        harsh = self.results(crash=crash) if len(crash) else self.main
        return {"as planned": account(M, self.main, self.usd), "costs twice": account(M, self.main, self.usd, costs=TWICE),
                "10 bp and twice the spread": account(M, self.main, self.usd, costs=STRESSED),
                "maintenance margin 10%": account(M, self.results(maintenance=FC["maintenance_shown"]), self.usd),
                "crash hour, shorts closed before it": account(M, harsh, self.usd),
                "twice the stake with a loan": account(M, self.results(margin=FC["margin_with_loan"], order=2 * s), self.usd, stake=2 * s, own=s)}

    def daily(self, a: Account) -> pd.DataFrame:
        """gain: dollars of the day over 25,000; ret: change of the marked account over its value the evening before."""
        eq = to_days(self.M, a.equity(), "end")
        before = eq.shift(1).fillna(float(A["usd"]))
        d = pd.DataFrame({"gain": (eq - before) / A["usd"], "ret": np.where(before > 0, eq / before - 1, np.nan), "equity": eq / A["usd"], "loss": to_days(self.M, largest_loss(a.equity()), "end"),
                          "exposure": to_days(self.M, a.gross, "mean"), "worst": pd.Series(largest_loss(a.equity())[: 24 * self.M.K].reshape(-1, 24).min(axis=1), eq.index)})
        return d.loc[self.P.first : self.P.end]

    def account_figures(self, a: Account) -> dict:
        d = self.daily(a)
        years = len(d) / YEAR
        v = float(d.gain.std(ddof=1) * YEAR**0.5)
        r = float(d.gain.mean() * YEAR)
        s = r / v if v > 0 else np.nan
        e = ((1 + s * s / YEAR / 2) / years) ** 0.5 if v > 0 else np.nan                     # Lo (2002), daily figures
        return {"a year": r, "deviation": v, "sharpe": s, "sharpe from": s - 1.96 * e, "sharpe to": s + 1.96 * e, "largest loss": float(d.worst.min()), "time in the market": float((d.exposure > 0).mean()),
                "mean exposure": float(d.exposure.mean()), "turnover a year": a.trades / A["usd"] / years, "cases taken": len(a.taken), "cases without a place": len(a.skipped), "to pay in, dollars": -a.booked_low}

    # -------------------------------------------------------------- tables
    def cases_table(self) -> pd.DataFrame:
        """One row a case, no price: shares of the stake only."""
        rows, taken = [], set(self.accounts["as planned"].taken)
        for n, day, week in zip(self.keep, self.day, self.week, strict=True):
            r, c = self.main[n], self.F.cases[n]
            a, b = self.later.get(n), self.like.get(n)
            rows.append({"contract": self.M.symbols[c.i], "decision": f"{day:%Y-%m-%d}", "week": str(week)[:10], "kind": "known" if self.M.known[c.i] else "new", "net": r.net(), "before costs": r.before(),
                         "price of the short": r.price_short(), "price of the ten": r.price_long(), "funding": r.funding(), "costs": -r.costs(), "short alone": r.short_alone(), "ended by": r.short.why,
                         "four weeks later, before costs": a.before() if a else np.nan, "like day": f"{self.M.symbols[b.case.i]} {self.M.day(b.case.k):%Y-%m-%d}" if b else "", "like day, before costs": b.before() if b else np.nan,
                         "in the account": n in taken, "no funding file": r.lost_file, "notes": "; ".join(r.notes + jumps(self.M, r) + ["fill at the last price, a hole"] * (c.fill == "hole"))})
        return pd.DataFrame(rows)

    def years(self) -> pd.DataFrame:
        d, y = self.daily(self.accounts["as planned"]), self.day.year
        out = {}
        for q in sorted(set(d.index.year)):
            x, k = self.net[y == q], self.of(lambda c: self.M.known[c.i]).astype(bool)[y == q]
            out[q] = {"cases": len(x), "known": int(k.sum()), "account: money": d.gain[d.index.year == q].sum(), "account: largest loss": d.worst[d.index.year == q].min(),
                      "mean net": x.mean() if len(x) else np.nan, "median": np.median(x) if len(x) else np.nan, "won": (x > 0).mean() if len(x) else np.nan}
        return pd.DataFrame(out).T

    def figures(self) -> dict:
        """Everything the page shows, for the json."""
        t = np.array([n in set(self.accounts["as planned"].taken) for n in self.keep], bool)
        return {"claim": self.claim, "without the three best": without_best(self.net), "median": float(np.median(self.net)), "won": float((self.net > 0).mean()), "lead over the same coins four weeks later": self.lead_later,
                "lead over old coins on a like day": self.lead_like, "split": self.split(), "lines": self.lines(), "cases the account took": self.stat(self.net, t),
                "account": {k: self.account_figures(a) for k, a in self.accounts.items()}, "years": self.years().to_dict("index"),
                "ended by": pd.Series([self.main[n].short.why for n in self.keep]).value_counts().to_dict(), "crash hours": [str(self.M.t0 + pd.Timedelta(hours=int(r) + 1)) for r in self.crash]}


# ------------------------------------------------------------------ the page

def pct(x: float, n: int = 1) -> str:
    return f"{100 * x:+.{n}f}%" if np.isfinite(x) else "-"


def show(name: str, s: dict) -> str:
    return f"   {name:46s} {pct(s['mean'], 2):>8s} a case  error {pct(s['error'], 2)[1:]:>6s}  t {s['t']:+5.2f}  p {s['p']:.3f}  cases {s['n']}, weeks {s['weeks']}"


def page(R: Run, f: dict, step: str) -> str:
    out: list[str] = []
    say = out.append
    if step == "step1":
        say(STEP1_SAYS + "\n")
    P, T = R.P, R.cases_table()
    say(f"{PLAN}, {step}: decisions {P.first} to {P.last}. Every figure of a case is a share of the stake of one leg; the account has {A['usd']:,} dollars, {A['stake_usd']:,} a leg, five places.\n")
    say("BY YEAR (money of the account over 25,000 dollars, and the largest distance in that year from the highest point so far)")
    y = R.years()
    say(y.assign(**{c: y[c].map(pct) for c in y if c not in ("cases", "known")}, cases=y.cases.astype(int), known=y.known.astype(int)).to_string())
    for nm, d in (("TEN LARGEST GAINS", T.sort_values("net", ascending=False)), ("TEN LARGEST LOSSES", T.sort_values("net"))):
        say(f"\n{nm}")
        for r in d.head(10).itertuples():
            say(f"   {r.contract:18s} {r.decision}  {r.kind:5s} {pct(r.net):>8s}  {r[12]}")
    say("\nTHE CLAIM: mean net result of a case above zero")
    say(show("net, all costs", f["claim"]))
    say(f"   median {pct(f['median'])}, won {f['won']:.0%} (decide nothing); without the three best cases {pct(f['without the three best'], 2)}")
    say("   split: " + ", ".join(f"{k} {pct(v, 2)}" for k, v in f["split"].items()))
    hs = np.array([R.main[n].short.opened[1] for n in R.keep])
    say(f"   half-spread at the fill: mean {hs.mean() * 1e4:.1f} bp, booked with 10 bp or that value for want of a measure {int((hs == UNKNOWN).sum())} times; a stored book at the fill {sum(np.isfinite(R.M.book(R.main[n].short.i, R.main[n].r0, -1)) for n in R.keep)} times, else 48,000 dollars")
    say("\nTHE LEADS, before costs (price and funding of both legs)")
    say(show("over the same coins four weeks later", f["lead over the same coins four weeks later"]))
    say(show("over old coins on a like day", f["lead over old coins on a like day"]))
    say("\nBESIDE IT, no verdict")
    for k, s in f["lines"].items():
        say(show(k, s))
    say(show("the cases the account took", f["cases the account took"]))
    say("\nTHE ACCOUNT, marked every hour; idle money earns nothing")
    say(f"   {ACCOUNT_SAYS}")
    for k, a in f["account"].items():
        say(f"   {k:36s} {pct(a['a year']):>8s} a year, largest loss {pct(a['largest loss']):>7s}, deviation {pct(a['deviation'])[1:]}, ratio {a['sharpe']:+.2f} ({a['sharpe from']:+.2f} to {a['sharpe to']:+.2f}), "
            f"cases {a['cases taken']}, without a place {a['cases without a place']}, days invested {a['time in the market']:.0%}, turnover {a['turnover a year']:.0f}, to pay in to keep five places full {a['to pay in, dollars']:,.0f} dollars")
    say(f"   hours in which the mean coin fell by {CFG['stress_hour_fall']:.0%} or more: {', '.join(f['crash hours']) or 'none'}")
    say(f"\nEnded by: {f['ended by']}")
    say("\nCASES WITH A HOLE, A PAUSE, AN END OR ANOTHER REMARK")
    out += [f"   {r.contract:18s} {r.decision}  {r.notes}" for r in T[T.notes != ""].itertuples()] or ["   none"]
    say("CASES WITHOUT A FUNDING FILE (counted with what there is): " + (", ".join(f"{r.contract} {r.decision}" for r in T[T["no funding file"]].itertuples()) or "none"))
    for nm, d in (("later", R.later), ("like", R.like)):
        z = [f"{R.M.symbols[r.case.i]} {R.M.day(r.case.k):%Y-%m-%d} ({'; '.join(r.notes + jumps(R.M, r))})" for r in d.values() if r is not None and r.notes + jumps(R.M, r)]
        say(f"REMARKS IN THE COMPARISON {nm}: " + (", ".join(z) or "none"))
    say("CASES THAT COULD NOT BE FILLED: " + (", ".join(f"{R.M.symbols[c.i]} {R.M.day(c.k):%Y-%m-%d}" for n, c in enumerate(R.F.cases) if R.main[n] is None) or "none"))
    say("CASES WITHOUT A COMPARISON")
    out += [f"   {a:18s} {b}  {c}" for a, b, c in R.F.left] or ["   none"]
    say("NAMES THAT ARE NO CASE")
    out += [f"   {a:18s} first bar {b}  {c}" for a, b, c in R.F.out] or ["   none"]
    return "\n".join(out) + "\n"


# ------------------------------------------------------------------ the steps on real outcomes

def verdict(R: Run, step: str) -> dict:
    """Step 1: the two conditions. Step 2: the word, and a name only for a find."""
    if step == "step1":
        g = R.gates()
        return {"passed": all(g.values()), "result": "goes on" if all(g.values()) else "stopped in step 1", "conditions": g}
    w = R.word()
    return {"passed": w == "CONFIRMED", "result": w, "conditions": {}, "name of a find": name_of_a_find(R.lead_later, R.lead_like) if w in ("CONFIRMED", "WORTH WATCHING") else NO_NAME}


def register(R: Run, f: dict, step: str) -> list[tuple]:
    """One row for every form looked at; the ratio is that of the account where the form has one."""
    purpose, span, data = "dev" if step == "step1" else "locked", (R.P.first, R.P.end), "ext/crypto_archive: Binance USD-margined perpetuals"
    forms = {"main": (f["claim"], f["account"]["as planned"]["sharpe"]), "four weeks later": (f["lead over the same coins four weeks later"], None), "old coins on a like day": (f["lead over old coins on a like day"], None)}
    own = {"costs twice", "10 bp and twice the spread", "maintenance margin 10%"}
    forms |= {k: (s, f["account"][k]["sharpe"] if k in own else None) for k, s in f["lines"].items()}
    forms |= {k: (None, a["sharpe"]) for k, a in f["account"].items() if k not in own | {"as planned"}}
    out = []
    for k, (s, ratio) in forms.items():
        note = f"{step}; mean {s['mean']:+.4f} a case, p {s['p']:.3f}, {s['n']} cases" if s else f"{step}; account only"
        info = SimpleNamespace(team="center/crypto", candidate=PLAN, hypothesis_id=PLAN, params={"form": k}, purpose=purpose if k == "main" else "robustness", note=note)
        out.append((info, data, span, ratio))
    return out


def write(R: Run, step: str, folder, extra: dict | None = None, stem: str | None = None) -> tuple[dict, str]:
    """The three files of a step (json, cases, daily series) and its page. No price is in any of them."""
    f, v, stem = R.figures(), verdict(R, step), stem or step
    text = page(R, f, step) + "\n" + "\n".join(f"   {'yes' if x else 'NO ':3s} {k}" for k, x in v["conditions"].items()) + f"\n{step}: {v['result']}\n"
    if v["result"] == "WORTH WATCHING":
        text += WATCHING_SAYS + "\n"
    if step == "step2":
        text += f"how it may be named: {v['name of a find']}\n"
    folder.mkdir(parents=True, exist_ok=True)
    R.cases_table().round(6).to_csv(folder / f"{stem}_cases.csv", index=False)
    a, b = R.daily(R.accounts["as planned"]), R.daily(R.accounts["costs twice"])
    pd.DataFrame({"net": a.ret, "net_2x": b.ret, "gain": a.gain, "gain_2x": b.gain, "exposure": a.exposure}).to_csv(folder / f"{stem}_daily.csv", index_label="date")
    (folder / f"{stem}.json").write_text(json.dumps(v | {"plan": PLAN, "step": step, "figures": f} | (extra or {}), indent=1, default=float))
    return v | {"figures": f}, text


def carry_out(M: Market, P: Period, step: str, folder, notes, *, stem: str | None = None, head: str = "", extra: dict | None = None) -> None:
    """From the tables to every file: the one way of step 1, step 2 and the dry run."""
    R = Run(M, P)
    v, text = write(R, step, folder, extra, stem)
    (notes / f"crypto-r02_newperp_{stem or step}.txt").write_text(head + text)
    print(head + text)
    from bench import registry
    registry.record_many(register(R, v["figures"], step))


def step(name: str) -> None:
    """Step 1 or step 2 on real outcomes, once. `gate` has refused before if plan, settings, names or program are not the frozen ones."""
    which = {"step1": "dev", "step2": "read"}[name]
    build.gate(which)
    if had := build.traces(name):
        raise build.Locked(f"{name} has been run; it runs once. It has left: {', '.join(had)}")
    mended = build.repaired() if build.changed() else ""                                       # the gate lets nothing else through
    head = f"build.py WAS MENDED AFTER THE FREEZE, before a figure of the read was printed: sha256 {mended}, see {build.REPAIR}\n\n" if mended else ""
    carry_out(build.load(which), period(which), name, build.home(), build.NOTES, head=head, extra={"frozen": build.last_freeze(), "build.py mended": mended})
