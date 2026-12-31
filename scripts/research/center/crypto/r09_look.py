# ruff: noqa: E501, B905
"""crypto-r09: the one look at the minutes around large negative funding stamps, 2021 to 2023, both forms.

    python r09_look.py list     the cases with rates, dollars, spread; no price move
    python r09_look.py sums     checksums of the input files that no commit holds
    python r09_look.py run <commit>     the look, once; refuses unless plan, settings, program and tests are byte for byte those of the released commit

Plan: docs/research/center/departments/crypto/rounds/crypto-r09.md, versions 1 to 4 (the later word counts).
Output: notes/crypto-r09_look.txt and <store>/nl_results/center/crypto/r09/look.parquet (never in git).
"""
import hashlib
import json
import subprocess
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/cr_funding_minute.yaml").read_text())
FROM, BEFORE = (pd.Timestamp(x) for x in CFG["years"])
MIN = pd.Timedelta("1min")
FROZEN = ["config/research/cr_funding_minute.yaml", "docs/research/center/departments/crypto/rounds/crypto-r09.md"] + [
    f"scripts/research/center/crypto/{x}.py" for x in ("r09_look", "test_r09_look", "r09_known", "r09_scatter", "r09_scatter2")]


# ------------------------------------------------------------------ prices, payment, cost
def read_bars(f: Path) -> pd.DataFrame:
    """Minute bars of one day, by the minute they start in. A file dated 2024 or later is not opened."""
    if pd.Timestamp(f.stem[-10:]) >= BEFORE:
        raise PermissionError(f"{f.name} is set aside")
    with zipfile.ZipFile(f) as z:
        name = z.namelist()[0]
        head = z.open(name).read(1).isdigit()
        t = pd.read_csv(z.open(name), header=None, skiprows=0 if head else 1, usecols=[0, 1, 3, 4, 5, 7])
    t.columns = ["at", "open", "low", "close", "coins", "quote"]
    return t.assign(at=pd.to_datetime(t["at"], unit="ms")).drop_duplicates("at").set_index("at").sort_index()


def clean(b: pd.DataFrame) -> pd.DataFrame:
    b = b[(b.quote > 0) & (b.coins > 0)]
    return b.assign(mean=b.quote / b.coins)


def price(b: pd.DataFrame, at: pd.Timestamp, how: str, leaving: bool) -> tuple[float, bool]:
    """First price ("open") or mean price ("mean") of the minute that starts at `at`; `b` holds only bars with
    trades. Entering: none if that minute has no trade. Leaving: the next minute with one within the hour, else
    the last price before. Second value: was it the asked minute."""
    if at in b.index:
        return float(b.at[at, how]), True
    if not leaving:
        return np.nan, False
    later = b[(b.index > at) & (b.index <= at + 60 * MIN)]
    if len(later):
        return float(later[how].iloc[0]), False
    before = b[b.index < at]
    return (float(before.close.iloc[-1]) if len(before) else np.nan), False


def payment(b: pd.DataFrame, stamps: pd.Series, entry: pd.Timestamp, leave: pd.Timestamp, paid_at: float) -> float:
    """What a long receives, share of the entry value: -rate x price at the stamp / entry price, for every stamp
    with the entry at least a minute before and the exit at least a minute after. `stamps`: rate by stamp."""
    total = 0.0
    for s, rate in stamps[(stamps.index >= entry + MIN) & (stamps.index <= leave - MIN)].items():
        before = b[b.index + MIN <= s]
        total += -rate * float(before.close.iloc[-1]) / paid_at
    return total


def trade(b: pd.DataFrame, stamps: pd.Series, zero: pd.Timestamp, form: tuple[int, int], how: str) -> dict | None:
    """One long from minute form[0] to form[1] about `zero`; bp of the entry value, before costs."""
    entry, leave = zero + form[0] * MIN, zero + form[1] * MIN
    p, _ = price(b, entry, how, False)
    if not np.isfinite(p):
        return None
    q, asked = price(b, leave, how, True)
    low = b.low[(b.index >= entry) & (b.index < leave)].min()
    return {"move": 1e4 * (q / p - 1), "pay": 1e4 * payment(b, stamps, entry, leave, p), "late": not asked, "low": 1e4 * (low / p - 1)}


def costs(hs: pd.Series, form: tuple[int, int], level: bool = True) -> pd.Series:
    """Round trip in bp from the table's half spread (bp)."""
    f = CFG["minute_factor"]
    h = hs.fillna(CFG["half_spread_missing_bp"] / (CFG["table_level"] if level else 1))
    return 2 * CFG["fee_bp"] + h * (CFG["table_level"] if level else 1) * (f[form[0]] + f[form[1]]) + CFG["depth_bp"]


# ------------------------------------------------------------------ figures
def errors(x: np.ndarray, day: np.ndarray, coin: np.ndarray) -> dict:
    """Error of the mean by day, by contract, by both (day + contract - cell), and the largest."""
    r = pd.DataFrame({"r": x - x.mean(), "d": day, "c": coin})
    v = {k: (r.groupby(g).r.sum() ** 2).sum() / len(r) ** 2 for k, g in (("day", "d"), ("contract", "c"), ("cell", ["d", "c"]))}
    out = {"day": v["day"] ** 0.5, "contract": v["contract"] ** 0.5, "both": max(v["day"] + v["contract"] - v["cell"], 0) ** 0.5}
    return out | {"largest": max(out.values())}


def drawn(num: np.ndarray, den: np.ndarray, by: np.ndarray, n: int = 5000) -> tuple[float, float]:
    """5 to 95% range of sum(num) / sum(den) with whole groups drawn again."""
    g = pd.DataFrame({"a": num, "b": den}).groupby(by).sum().to_numpy()
    rng = np.random.default_rng(CFG["seed"])
    w = rng.multinomial(len(g), np.full(len(g), 1 / len(g)), size=n)
    s = w @ g
    lo, hi = np.quantile(s[:, 0] / s[:, 1], [0.05, 0.95])
    return float(lo), float(hi)


def wider(num: np.ndarray, den: np.ndarray, t: pd.DataFrame) -> tuple[float, float]:
    a, b = drawn(num, den, t.date.to_numpy()), drawn(num, den, t.plain.to_numpy())
    return a if a[1] - a[0] >= b[1] - b[0] else b


def largest_loss(net_bp: np.ndarray) -> float:
    path = np.r_[1.0, 1 + (CFG["stake"] * net_bp / 1e4).cumsum()]
    top = np.maximum.accumulate(path)
    return float(((top - path) / top).max())


def best_share(net: np.ndarray, by: np.ndarray, k: int) -> float:
    """Share of the whole gain in the k best groups; infinite if there is no gain."""
    s = pd.Series(net).groupby(by).sum()
    return float(s.nlargest(k).sum() / s.sum()) if s.sum() > 0 else np.inf


def even_share(net: np.ndarray, x: pd.DataFrame, n: int = 2000) -> tuple[float, float]:
    """What an even gain of the same mean would show with these days: (net - mean) times one random sign a day, plus
    the mean; middle of the draws. Infinite if there is no gain."""
    if net.mean() <= 0:
        return np.inf, np.inf
    day, coin = pd.factorize(x.date)[0], pd.factorize(x.plain)[0]
    sign = np.random.default_rng(CFG["seed"]).choice([-1.0, 1.0], (n, day.max() + 1))
    out = []
    for by, k in ((day, 10), (coin, 5)):
        cell = np.zeros((day.max() + 1, by.max() + 1))
        np.add.at(cell, (day, by), net - net.mean())
        s = sign @ cell + np.bincount(by) * net.mean()          # the sums cancel only on average: the whole is the draw's own
        whole = s.sum(axis=1)
        top = np.sort(s, axis=1)[:, -k:].sum(axis=1)
        out.append(float(np.median(np.where(whole > 0, top / np.where(whole > 0, whole, 1), np.inf))))
    return out[0], out[1]


def rules(t: pd.DataFrame, form: str) -> tuple[dict, dict]:
    """The six drop rules of one form: figures, and True where the rule holds (is passed)."""
    d, f = CFG["drop"], {}
    x = t.dropna(subset=[f"{form}_open_gross"]).sort_values(["stamp", "rank"])
    y = t.dropna(subset=[f"{form}_mean_gross"])
    net, net2 = (x[f"{form}_open_gross"] - x[f"{form}_cost"]).to_numpy(), (y[f"{form}_mean_gross"] - y[f"{form}_cost"]).to_numpy()
    e, e2 = errors(net, x.date.to_numpy(), x.plain.to_numpy()), errors(net2, y.date.to_numpy(), y.plain.to_numpy())
    f |= {"n": len(x), "net": net.mean(), "error": e, "t": net.mean() / e["largest"], "net_mean_price": net2.mean(), "t_mean_price": net2.mean() / e2["largest"]}
    f["net_twice"] = (x[f"{form}_open_gross"] - 2 * x[f"{form}_cost"]).mean()
    f["range"] = wider(net, np.ones(len(net)), x)
    lead = {}
    for w in ("before", "after", "chosen"):
        z = x[x.hours.isin(CFG["beside_intervals"])]
        if w == "chosen":
            z = z[z.e135 <= CFG["expected_at_most"]]
            other = z[f"{form}_open_b-2"]
        else:
            other = z[f"{form}_open_b{CFG['beside_hours'][0] if w == 'before' else CFG['beside_hours'][1]}"]
        z = z.assign(b=other).dropna(subset=["b", *([f"{form}_open_b-2", f"{form}_open_b2"] if w != "chosen" else [])])
        g, diff = z[f"{form}_open_gross"].to_numpy(), (z[f"{form}_open_gross"] - z.b).to_numpy()
        lead[w] = {"n": len(z), "gross": g.mean(), "beside": z.b.mean(), "lead": diff.mean(), "error": errors(diff, z.date.to_numpy(), z.plain.to_numpy())["largest"]}
    f["lead"] = lead
    f["years"] = pd.Series(net).groupby(x.stamp.dt.year.to_numpy()).mean().to_dict()
    f["best_days"], f["best_contracts"] = best_share(net, x.date.to_numpy(), 10), best_share(net, x.plain.to_numpy(), 5)
    f["even_days"], f["even_contracts"] = even_share(net, x)
    f["loss"] = largest_loss(net)
    ok = {
        1: f["net"] >= d["net_bp"] and f["t"] >= d["t"] and f["net_mean_price"] >= d["net_bp"] and f["t_mean_price"] >= d["t"],
        2: f["net_twice"] >= 0,
        3: all(v["gross"] > 0 and v["lead"] >= d["lead_share"] * v["gross"] for v in lead.values()),
        4: all(f["years"].get(y, -1) >= 0 for y in (2022, 2023)),
        5: f["best_days"] <= d["best_share"] and f["best_contracts"] <= d["best_share"],
        6: f["loss"] <= d["largest_loss"],
    }
    return f, ok


def words(f: dict, ok: dict, form: str) -> str:
    """The bound words of versions 3 and 4."""
    hi = f["range"][1]
    if all(ok.values()):
        return "PASSED the look: 2024 next, same words, on the head's order"
    if hi < CFG["drop"]["net_bp"]:
        why = "the price gives back too much to pay the cost" if form == "collect" else "too little is left after the rush to pay the cost"
        return f"DROPPED: {why} (net {f['net']:.1f} bp, upper end {hi:.1f})"
    if f["net"] <= 0:
        return f"DROPPED: no gain seen; up to {hi:.0f} bp not excluded"
    failed = ", ".join(str(k) for k, v in ok.items() if not v)
    tail = "; the head decides, 2024 is not opened by itself" if not ok[5] and all(ok[k] for k in (1, 2, 3, 6)) else ""
    return f"DROPPED by rule {failed}; a gain of {f['net']:.1f} bp ({f['range'][0]:.0f} to {hi:.0f}) was seen and is not shown to be real or steady{tail}"


# ------------------------------------------------------------------ the store
def cases() -> pd.DataFrame:
    """The list: expected 15 minutes ahead, dollars, at most five a stamp. Rows from 2024 on are dropped on reading."""
    import r09_scatter as s
    import r09_scatter2 as two

    k = pd.read_parquet(s.OUT / "known.parquet")
    k = k[(k.stamp >= FROM) & (k.stamp < BEFORE) & (k.e15 <= CFG["expected_at_most"]) ]
    k = k[["plain", "stamp", "hours", "rate", "e15"]].reset_index(drop=True)
    k = k[day_dollars(k) >= CFG["dollars_day"]].reset_index(drop=True)
    usd = []
    for sym, g in k.groupby("plain"):
        days = sorted({(x - 20 * MIN).normalize() for x in g.stamp})
        b = bars_of(sym, days).quote
        usd += [(i, b.reindex(pd.date_range(x - 20 * MIN, periods=5, freq="1min")).sum()) for i, x in zip(g.index, g.stamp)]
    k["usd"] = pd.Series(dict(usd))
    k = k[k.usd >= CFG["dollars_five_minutes"]].sort_values(["stamp", "e15", "plain"])
    k["rank"] = k.groupby("stamp").cumcount()
    k = k[k["rank"] < CFG["at_most_a_stamp"]].reset_index(drop=True)
    k["date"], k["hs"] = k.stamp.dt.normalize(), two.spread(k) * 1e4
    k["e135"] = early(k)
    return k


def day_dollars(k: pd.DataFrame) -> np.ndarray:
    """Dollars traded in the 24 hours that end 15 minutes before the stamp, five-minute bars of the store."""
    import r09_scatter as s

    names = {n.split("/")[0]: i for i, n in enumerate(json.loads((s.DEV / "um_5/done.json").read_text())["names"])}
    q = np.load(s.DEV / "um_5/quote.npy", mmap_mode="r")
    pos = ((k.stamp - pd.Timestamp("2020-01-01")) / pd.Timedelta("5min")).astype(int)   # bar pos - 1 ends at the stamp
    return np.array([np.nansum(q[names[a], p - 291 : p - 3]) if a in names else 0.0 for a, p in zip(k.plain, pos)])


def early(k: pd.DataFrame) -> pd.Series:
    """The rate expected 135 minutes ahead, contracts paid every four or eight hours."""
    import r09_known as kn

    out = {}
    for sym, g in k[k.hours.isin(CFG["beside_intervals"])].groupby("plain"):
        p = premium_before(kn, sym)
        for i, x in zip(g.index, g.itertuples()):
            y = p[(p.index > x.stamp - pd.Timedelta(hours=x.hours)) & (p.index <= x.stamp - 135 * MIN)].to_numpy()
            out[i] = kn.settle(y, x.hours, False) if len(y) else np.nan
    return pd.Series(out, dtype=float).reindex(k.index)


def premium_before(kn, sym: str) -> pd.Series:
    """The premium index of a contract; files dated 2024 or later are skipped by their name."""
    parts = []
    for f in sorted((kn.RAW / sym / "1m").glob("*.zip")):
        if pd.Timestamp(f.stem[-10:]) < BEFORE:
            with zipfile.ZipFile(f) as z:
                head = z.open(z.namelist()[0]).read(1).isdigit()
                parts.append(pd.read_csv(z.open(z.namelist()[0]), header=None, skiprows=0 if head else 1, usecols=[0, 1, 2, 3, 4]))
    t = pd.concat(parts)
    p = pd.Series(t[[1, 2, 3, 4]].mean(axis=1).to_numpy(), index=pd.to_datetime(t[0], unit="ms") + MIN)
    return p[~p.index.duplicated()].sort_index()


def bars_of(sym: str, days: list) -> pd.DataFrame:
    import r09_scatter as s

    root = s.STORE / f"ext/cr_funding_minutes/raw/data/futures/um/daily/klines/{sym}/1m"
    files = [root / f"{sym}-1m-{d:%Y-%m-%d}.zip" for d in sorted(set(days)) if d < BEFORE]
    got = [read_bars(f) for f in files if f.exists()]
    return pd.concat(got).sort_index() if got else pd.DataFrame(columns=["open", "low", "close", "coins", "quote"], index=pd.DatetimeIndex([]), dtype=float)


def whole(there: set, zero: pd.Timestamp, form: tuple[int, int]) -> bool:
    """A file for the days of entry, stamp and exit. A missing file is no contract that ended."""
    return {(zero + m * MIN).normalize() for m in (form[0], 0, form[1])} <= there


def beside(b: pd.DataFrame, there: set, stamps: pd.Series, zero: pd.Timestamp, form: tuple[int, int], how: str) -> float:
    """The move alone in a window (b); none if a file is missing or the contract is paid inside the window."""
    if not whole(there, zero, form) or ((stamps.index >= zero + form[0] * MIN) & (stamps.index <= zero + form[1] * MIN)).any():
        return np.nan
    r = trade(b, stamps, zero, form, how)
    return r["move"] if r else np.nan


def moves(k: pd.DataFrame) -> pd.DataFrame:
    """Results of both forms at both prices, the windows beside, the calm stamps. The only place that reads moves."""
    import r09_scatter as s

    paid = pd.read_parquet(s.OUT / "stamps.parquet", columns=["plain", "stamp", "rate"])
    paid = paid[paid.stamp < BEFORE]
    paid = {sym: g.set_index("stamp").rate for sym, g in paid.groupby("plain")}
    calm = pd.read_csv(s.OUT / "controls.csv", parse_dates=["event", "stamp"])
    calm = calm[calm.stamp < BEFORE].set_index(["plain", "event"]).stamp
    k = k.copy()
    for sym, g in k.groupby("plain"):
        still = {i: calm.get((sym, x)) for i, x in zip(g.index, g.stamp)}
        every = [z + h for z in [*g.stamp, *[x for x in still.values() if x is not None]] for h in (-126 * MIN, -6 * MIN, 196 * MIN)]
        raw = bars_of(sym, [d.normalize() for d in every])
        there, b = set(raw.index.normalize()), clean(raw)
        for i, z in zip(g.index, g.stamp):
            for form, at in CFG["forms"].items():
                k.loc[i, f"{form}_no_file"] = float(not whole(there, z, at))
                for how in ("open", "mean"):
                    r = trade(b, paid[sym], z, at, how) if whole(there, z, at) else None
                    if r:
                        k.loc[i, f"{form}_{how}_gross"] = r["move"] + r["pay"]
                        for c in ("move", "pay", "late", "low"):
                            k.loc[i, f"{form}_{how}_{c}"] = float(r[c])
                    for h in CFG["beside_hours"]:
                        k.loc[i, f"{form}_{how}_b{h}"] = beside(b, there, paid[sym], z + h * 60 * MIN, at, how) if k.hours[i] in CFG["beside_intervals"] else np.nan
                if still[i] is not None and whole(there, still[i], at):
                    r = trade(b, paid[sym], still[i], at, "open")
                    k.loc[i, f"{form}_open_calm"] = r["move"] if r else np.nan
    for form, at in CFG["forms"].items():
        k[f"{form}_cost"], k[f"{form}_cost19"] = costs(k.hs, at), costs(k.hs, at, False)
    return k


def frozen(commit: str) -> str:
    """Plan, settings, program and tests are byte for byte those of the released commit; else stop."""
    def git(*a: str) -> bytes:
        return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout

    if len(commit) < 8 or set(commit) - set("0123456789abcdef"):
        raise SystemExit("name the released commit by its number, at least eight places")
    try:
        full = git("rev-parse", "--verify", commit + "^{commit}").decode().strip()
        changed = [f for f in FROZEN if git("show", f"{full}:{f}") != (ROOT / f).read_bytes()]
    except subprocess.CalledProcessError as e:
        raise SystemExit(f"the released commit is unknown or lacks a file: {e.stderr.decode().strip()}") from e
    if changed:
        raise SystemExit(f"not as released in {commit}: {changed}")
    return full


def once(*files: Path) -> None:
    if any(f.exists() for f in files):
        raise SystemExit("the look has been run: it runs once")


def checksums() -> dict:
    import r09_scatter as s

    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in (
        s.OUT / "known.parquet", s.OUT / "stamps.parquet", s.OUT / "controls.csv", s.DEV / "um_60/hs.npy", s.DEV / "coins.csv", s.DEV / "um_5/quote.npy", s.DEV / "um_5/done.json")}


def give_back(k: pd.DataFrame, say) -> None:
    """The answer to the question, before any verdict: how much of the payment the price gives back (form 1)."""
    x = k.dropna(subset=["collect_open_gross"])
    y = x.dropna(subset=["collect_open_b-2", "collect_open_b2"])
    for lab, u, off in (("plain", x, 0.0), ("mean move of the windows two hours before and after taken off", y, y[["collect_open_b-2", "collect_open_b2"]].mean(axis=1))):
        a, p = -(u.collect_open_move - off).to_numpy(), u.collect_open_pay.to_numpy()
        lo, hi = wider(a, p, u)
        say(f"SHARE OF THE PAYMENT THAT THE PRICE GIVES BACK, {lab}: {a.sum() / p.sum():.0%} (5 to 95%: {lo:.0%} to {hi:.0%}), {len(u)} cases")


def report(k: pd.DataFrame, say) -> None:
    give_back(k, say)
    for form, at in CFG["forms"].items():
        f, ok = rules(k, form)
        x = k.dropna(subset=[f"{form}_open_gross"])
        g, c = x[f"{form}_open_gross"], x[f"{form}_cost"]
        say(f"\n=== {form}, minutes {at[0]:+d} to {at[1]:+d}: {words(f, ok, form)}")
        say(f"cases {len(x)} (no price at the entry {int((k[f'{form}_open_gross'].isna() & (k[f'{form}_no_file'] == 0)).sum())}, no file for the day {int(k[f'{form}_no_file'].sum())}, left later than asked {int(x[f'{form}_open_late'].sum())})")
        say(f"bp a case: move {x[f'{form}_open_move'].mean():.1f}, payment {x[f'{form}_open_pay'].mean():.1f}, cost {c.mean():.1f}, NET {f['net']:.1f} (5 to 95%: {f['range'][0]:.1f} to {f['range'][1]:.1f})")
        say("errors: " + ", ".join(f"{a} {b:.1f}" for a, b in f["error"].items()) + f"; t {f['t']:.2f}")
        say(f"mean price of the minute: net {f['net_mean_price']:.1f}, t {f['t_mean_price']:.2f}; without the 0.53: net {(g - x[f'{form}_cost19']).mean():.1f}; twice the cost {f['net_twice']:.1f}")
        for w, v in f["lead"].items():
            say(f"beside, {w}: n {v['n']}, gain before costs {v['gross']:.1f}, there {v['beside']:.1f}, lead {v['lead']:.1f} (error {v['error']:.1f})")
        z = x.dropna(subset=[f"{form}_open_calm"])
        say(f"calm stamps: n {len(z)}, move {z[f'{form}_open_calm'].mean():.1f}, here before costs {z[f'{form}_open_gross'].mean():.1f}")
        say("net by year: " + ", ".join(f"{y} {v:.1f}" for y, v in f["years"].items()) + f"; without 2021 {(g - c)[x.stamp >= '2022'].mean():.1f}")
        say(f"ten best days {f['best_days']:.0%} of the gain (an even gain: {f['even_days']:.0%}), five best contracts {f['best_contracts']:.0%} ({f['even_contracts']:.0%}); largest loss {f['loss']:.1%}")
        say("rules held: " + ", ".join(f"{a} {'yes' if b else 'NO'}" for a, b in ok.items()))
        swap = k.assign(**{f"{form}_open_{c}": k[f"{form}_mean_{c}"] for c in ("gross", "b-2", "b2")})
        f2, ok2 = rules(swap, form)
        say(f"at the mean price of the minute: twice the cost {f2['net_twice']:.1f}, by year " + ", ".join(f"{y} {v:.1f}" for y, v in f2["years"].items()) + f", best days {f2['best_days']:.0%}, best contracts {f2['best_contracts']:.0%}, lead over the windows beside " + ", ".join(f"{v['lead']:.1f}" for v in f2["lead"].values()) + "; rules 2, 3, 4, 5 held: " + ", ".join("yes" if ok2[r] else "NO" for r in (2, 3, 4, 5)))
        n = g - c
        say("shown, decides nothing, no error stands beside these groups:")
        for lab, by in (("expected", pd.cut(x.e15, [-np.inf, -0.01, -0.005, 0], labels=["1% and more", "0.5 to 1%", "0.3 to 0.5%"])),
                        ("at the cap", x.rate - x.e15 >= CFG["cap_gap"]), ("paid every h hours", x.hours)):
            say(f"  by {lab}: " + "; ".join(f"{q}: n {len(v)}, move {x.loc[v.index, f'{form}_open_move'].mean():.0f}, payment {x.loc[v.index, f'{form}_open_pay'].mean():.0f}, net {v.mean():.0f}" for q, v in n.groupby(by, observed=True)))
        low = x[f"{form}_open_low"]
        say(f"deepest price while held: middle {low.median():.0f}, 1 in 100 {low.quantile(.01):.0f}, worst {low.min():.0f}; ten worst cases net: " + ", ".join(f"{v:.0f}" for v in n.nsmallest(10)) + f"; middle case {n.median():.1f}, above zero {(n > 0).mean():.0%} (say nothing about money)")


def main() -> None:
    import r09_scatter as s

    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "list":
        k = cases()
        print(len(k), "cases", k.date.nunique(), "days", k.plain.nunique(), "contracts", k.stamp.nunique(), "moments; chosen 135 minutes ahead", int((k.e135 <= CFG["expected_at_most"]).sum()), "of", int(k.hours.isin(CFG["beside_intervals"]).sum()))
        print("mean cost, bp:", {f: (round(costs(k.hs, a).mean(), 2), round(costs(k.hs, a, False).mean(), 2)) for f, a in CFG["forms"].items()}, "spread missing", int(k.hs.isna().sum()))
        return
    if what == "sums":
        print("\n".join(f"{v}  {n}" for n, v in checksums().items()))
        return
    if what != "run" or len(sys.argv) != 3:
        raise SystemExit(__doc__)
    note = s.NOTE.with_name("crypto-r09_look.txt")
    once(note, s.OUT / "look.parquet")
    lines = [f"crypto-r09, the look on {CFG['years'][0]} to {CFG['years'][1]} (before), released commit {frozen(sys.argv[2])}"]
    lines += [f"input {n} sha256 {v}" for n, v in checksums().items()]
    k = moves(cases())
    k.to_parquet(s.OUT / "look.parquet", index=False)

    report(k, lines.append)
    note.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
