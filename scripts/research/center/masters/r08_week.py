# ruff: noqa: E501
"""One look of masters-r08 at `ma_week_a_year_ago`: last year's losers of the same five sessions, close to close.

Plan (binding): docs/research/center/departments/masters/notes/masters-r08_plan.md. Settings: config/research/ma_week_a_year_ago.yaml.
Readings of the plan: notes/masters-r08_build.md. Statistics only are printed; the daily series of the lead stays in the store.

    r08_week.py count    who is eligible and chosen, cells, days, marks, industry. No return after a signal.
    r08_week.py step0    once, with the head's word: the rule on the months already seen. L, error, t, pass or fail.
    r08_week.py look     once, with the head's word and after a passed step 0: conditions, verdict, what the plan shows.

The head's word is the environment variable HEAD_WORD, the SHA-256 of the plan file. All functions between `measures` and
`report` take matrices (sessions x lines) and know no file:
  ret, usd, price, mark, primary   as in the panel; a day without a row has price NaN and the mark "nobody traded"
  end_day, end_ret, end_strict     per line: the session on which its ending is booked (-1: none) and what it pays
  sec, sic, known                  per line: number, first two digits of the SIC code (-1: none), company number known
  ex, rep                          ex-dividend days; sessions that answer to a report of results
"""
from __future__ import annotations

import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.compute as pc
import pyarrow.parquet as pq
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NOTES = ROOT / "docs/research/center/departments/masters/notes"
PLAN = NOTES / "masters-r08_plan.md"
SETTINGS = ROOT / "config/research/ma_week_a_year_ago.yaml"
CFG = yaml.safe_load(SETTINGS.read_text())
SPIKE, HUGE, NO_VOLUME, OTC = 2, 4, 8, 16                  # bits of `mark`, config/research/sharadar_panel.yaml
NEEDS = 600                                                # calendar days loaded before a span: 276 sessions and room


# ------------------------------------------------------------------------------------------------ data, cut at the loader
def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def result_folder() -> Path:
    return store() / "nl_results/center/ma_week_a_year_ago"


def load(span: str, cfg: dict = CFG) -> dict:
    """The matrices of one span, from about 600 days before it to its last day. Nothing later is read."""
    sys.path.insert(0, str(ROOT))
    from scripts.research.sharadar import panel
    first, last = (pd.Timestamp(v) for v in cfg["spans"][span])
    if last > pd.Timestamp(cfg["last"]) or last > pd.Timestamp("2021-12-31"):
        raise ValueError("later days are closed")
    start = max(pd.Timestamp(cfg["panel_from"]), first - pd.Timedelta(days=NEEDS))
    lines = pd.read_parquet(panel.folder() / "lines.parquet", columns=["sec", "symbol", "company", "common", "sic", "blank_cheque", "unit"])
    lines = lines[lines.common & ~lines.unit & ~lines.blank_cheque].sort_values("sec", ignore_index=True)
    secs = lines.sec.to_numpy()
    kinds = {"ret": (np.nan, np.float32), "usd": (np.nan, np.float32), "price": (np.nan, np.float32), "mark": (NO_VOLUME, np.uint8), "primary": (False, bool)}
    parts = []
    for y in range(start.year, last.year + 1):
        x = panel.load(list(kinds), str(max(start, pd.Timestamp(f"{y}-01-01")).date()), str(min(last, pd.Timestamp(f"{y}-12-31")).date()))
        x = x[np.isin(x.sec, secs)]
        dates = np.unique(x.date.to_numpy())
        r, c = np.searchsorted(dates, x.date.to_numpy()), np.searchsorted(secs, x.sec.to_numpy())
        out = {}
        for k, (fill, tp) in kinds.items():
            out[k] = np.full((len(dates), len(secs)), fill, tp)
            out[k][r, c] = x[k].to_numpy()
        parts.append((dates, out))
        del x
    d = {}
    for k in kinds:
        d[k] = np.concatenate([p[1].pop(k) for p in parts])
    d["dates"] = np.concatenate([p[0] for p in parts]).astype("datetime64[D]")
    if d["dates"][-1] > np.datetime64(last, "D"):
        raise ValueError("a day after the span was read")
    alive = np.isfinite(d["price"]).any(0)                             # lines without a day here only cost memory
    for k in kinds:
        d[k] = d[k][:, alive]
    lines = lines[alive].reset_index(drop=True)
    d["sec"] = lines.sec.to_numpy()
    d["sic"] = two_digits(lines.sic)
    d["known"] = lines.company.str.startswith("c").to_numpy()
    e = pq.read_table(panel.folder() / "ends.parquet", columns=["sec", "last", "book", cfg["ending"], "sharadar_strict_v1"], filters=[("book", "<=", last)]).to_pandas()
    d.update(book_endings(d, e, cfg["ending"]))
    d["ex"], d["rep"] = ex_days(d, lines, last), report_days(d, lines, last)
    return d


def two_digits(sic: pd.Series) -> np.ndarray:
    """First two digits of the four; a code written with three has lost its leading zero."""
    s = pd.to_numeric(sic, errors="coerce")
    return np.where(s > 0, s // 100, -1).astype(int)


def book_endings(d: dict, e: pd.DataFrame, table: str) -> dict:
    """Endings booked inside the data, on the session after the last row of the line."""
    n, w = d["price"].shape
    day, pay, strict = np.full(w, -1), np.zeros(w), np.zeros(w)
    there = np.isfinite(d["price"])
    z = n - 1 - np.argmax(there[::-1], axis=0)
    e = e[e.sec.isin(d["sec"])]
    c = np.searchsorted(d["sec"], e.sec.to_numpy())
    at = np.searchsorted(d["dates"], e.book.to_numpy().astype("datetime64[D]"))
    if (z[c] + 1 != at).any() or (e["last"].to_numpy().astype("datetime64[D]") != d["dates"][z[c]]).any():
        raise ValueError("an ending on another day than the one after the last price")
    day[c], pay[c], strict[c] = at, e[table].to_numpy(), e["sharadar_strict_v1"].to_numpy()
    if not (np.isfinite(pay).all() and np.isfinite(strict).all()):
        raise ValueError("an ending without a return")
    return {"end_day": day, "end_ret": pay, "end_strict": strict, "stops": int(((z < n - 1) & (day < 0)).sum())}


def ex_days(d: dict, lines: pd.DataFrame, last: pd.Timestamp) -> np.ndarray:
    a = pq.read_table(store() / "ext/sharadar/clean/actions.parquet", columns=["date", "ticker"],
                      filters=[("action", "==", "dividend"), ("date", "<=", last.date()), ("date", ">=", pd.Timestamp(d["dates"][0]).date())]).to_pandas()
    c = pd.Series(np.arange(len(lines)), index=lines.symbol).reindex(a.ticker).to_numpy()
    at = np.searchsorted(d["dates"], pd.to_datetime(a.date).to_numpy().astype("datetime64[D]"))
    ok = np.isfinite(c) & (at < len(d["dates"]))
    x = np.zeros(d["price"].shape, bool)
    x[at[ok], c[ok].astype(int)] = True
    return x


def answer_day(accepted: pd.Series, dates: np.ndarray) -> np.ndarray:
    """The session that answers to a report: the next one after an evening, the same one before the open; -1 for the hours of trading."""
    t = pd.to_datetime(accepted, utc=True).dt.tz_convert("America/New_York")
    hour, day = (t.dt.hour + t.dt.minute / 60).to_numpy(), t.dt.tz_localize(None).to_numpy().astype("datetime64[D]")
    return np.where(hour >= 16, np.searchsorted(dates, day, "right"), np.where(hour < 9.5, np.searchsorted(dates, day, "left"), -1))


def report_days(d: dict, lines: pd.DataFrame, last: pd.Timestamp) -> np.ndarray:
    lo, hi = (pd.Timestamp(v).tz_localize("America/New_York").tz_convert("UTC") for v in (d["dates"][0], last + pd.Timedelta(days=1)))
    got = []
    for f in sorted((store() / "ext/sec_fundamentals/raw/ZipLime__sec-8k-events/data/items").glob("*.parquet")):
        got.append(pq.read_table(f, columns=["cik", "accepted_at"], filters=(pc.field("item_code") == "2.02") & ~pc.field("is_amendment") & (pc.field("accepted_at") >= lo) & (pc.field("accepted_at") < hi)).to_pandas())
    a = pd.concat(got, ignore_index=True)
    a["at"] = answer_day(a.accepted_at, d["dates"])
    a = a[(a["at"] >= 0) & (a["at"] < len(d["dates"]))]
    number = pd.to_numeric(a.cik).astype(np.int64)
    x = np.zeros(d["price"].shape, bool)
    who = lines.company.where(lines.company.str.startswith("c")).str[1:].astype("Int64")
    who = pd.DataFrame({"cik": who, "c": np.arange(len(lines))}).dropna().astype(np.int64)         # classes of one company all get the day
    m = pd.DataFrame({"cik": number, "at": a["at"].to_numpy()}).merge(who, on="cik")
    x[m["at"], m.c] = True
    return x


def market(first: np.datetime64, last: np.datetime64) -> pd.Series:
    f = pq.read_table(store() / "ext/french/daily.parquet", columns=["mkt_rf", "rf", "date"], filters=[("date", ">=", pd.Timestamp(first)), ("date", "<=", pd.Timestamp(last))]).to_pandas()
    f = f.set_index("date") if "date" in f.columns else f
    return f.mkt_rf + f.rf


# ------------------------------------------------------------------------------------------------ rule
def draw_of(sec: np.ndarray, seed: int) -> np.ndarray:
    """A fixed random number per line, from its number alone (splitmix64), so it does not hang on which lines are loaded."""
    with np.errstate(over="ignore"):
        z = np.asarray(sec, np.uint64) + np.uint64(seed) * np.uint64(0x9E3779B97F4A7C15)
        z = (z ^ (z >> np.uint64(30))) * np.uint64(0xBF58476D1CE4E5B9)
        z = (z ^ (z >> np.uint64(27))) * np.uint64(0x94D049BB133111EB)
    return (z ^ (z >> np.uint64(31))).astype(np.float64) / 2.0 ** 64


def measures(d: dict, cfg: dict) -> dict:
    """Known at the close of t: money (middle of 63 sessions), swing, and who is eligible (rule 1)."""
    e = cfg["eligible"]
    with np.errstate(all="ignore"):
        money = pd.DataFrame(d["usd"]).rolling(e["window"], min_periods=e["at_least"]).median().to_numpy(np.float32)
        swing = pd.DataFrame(d["ret"]).rolling(e["window"], min_periods=e["at_least"]).std().to_numpy(np.float32)
        ok = d["primary"] & traded(d) & (d["price"] >= e["price"]) & (money >= e["dollars"]) & np.isfinite(swing)
    return {"money": money, "swing": swing, "ok": ok}


def traded(d: dict) -> np.ndarray:
    """Somebody traded, and on an exchange."""
    return np.isfinite(d["price"]) & ((d["mark"] & (NO_VOLUME | OTC)) == 0)


def signal(d: dict, cfg: dict, shift: int = 0) -> np.ndarray:
    """Total return of the sessions t-250-shift .. t-246-shift; NaN if one of them or the day before is missing or marked."""
    s = cfg["signal"]
    n = len(d["ret"])
    bad = ~np.isfinite(d["price"]) | ((d["mark"] & (SPIKE | HUGE | NO_VOLUME)) != 0)
    out = np.full(d["ret"].shape, np.nan)
    back = s["near"] + s["days"] + shift                              # the day before the five
    if n <= back:
        return out
    v = np.ones((n - back, d["ret"].shape[1]))
    for k in range(s["days"]):
        g = s["near"] + shift + k
        v *= 1 + d["ret"][back - g: n - g].astype(np.float64)
    hurt = np.zeros(v.shape, bool)
    for k in range(s["days"] + 1):
        g = s["near"] + shift + k
        hurt |= bad[back - g: n - g]
    out[back:] = np.where(hurt, np.nan, v - 1)
    return out


def place(v: np.ndarray, g: np.ndarray, tie: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Place from 0 and size inside each group."""
    o = np.lexsort((tie, v, g))
    gg = g[o]
    start = np.flatnonzero(np.r_[True, gg[1:] != gg[:-1]]) if len(gg) else np.zeros(0, int)
    size = np.diff(np.r_[start, len(gg)])
    p, n = np.empty(len(v), int), np.empty(len(v), int)
    p[o], n[o] = np.arange(len(gg)) - np.repeat(start, size), np.repeat(size, size)
    return p, n


def below(p: np.ndarray, n: np.ndarray, share: float) -> np.ndarray:
    return (p + 0.5) / np.maximum(n, 1) < share


def choice(d: dict, m: dict, sig: np.ndarray, first: int, last: int, cfg: dict) -> dict:
    """All eligible shares with a signal on the days first..last (inclusive), their cell, and who is chosen (rule 3)."""
    q = cfg["cells"]
    t, c = np.nonzero(m["ok"][first:last + 1] & np.isfinite(sig[first:last + 1]))
    t = t + first
    tie = draw_of(d["sec"], cfg["error"]["seed"])[c]
    cell = np.zeros(len(t), int)
    for k, parts in (("money", q["size"]), ("swing", q["swing"])):
        p, n = place(m[k][t, c], t, tie)
        cell = cell * parts + (2 * p + 1) * parts // (2 * np.maximum(n, 1))
    group = t * q["size"] * q["swing"] + cell
    p, n = place(sig[t, c], group, tie)
    full = n >= q["least"]
    return {"t": t, "c": c, "cell": cell, "group": group, "size": n, "full": full,
            "low": full & below(p, n, cfg["share"]), "high": full & below(n - 1 - p, n, cfg["share"])}


# ------------------------------------------------------------------------------------------------ outcome
def held(d: dict, table: str = "end_ret") -> np.ndarray:
    """What a holder gets each session: the return on file, the ending on the session after the last price, then cash."""
    h = np.nan_to_num(d["ret"].astype(np.float64))
    c = np.flatnonzero(d["end_day"] >= 0)
    h[d["end_day"][c], c] = d[table][c]
    return h


def forward(h: np.ndarray, hold: int) -> np.ndarray:
    """Return from the close of t+1 to the close of t+1+hold, NaN where the data stop before."""
    n = len(h)
    out = np.full(h.shape, np.nan)
    if n > hold + 1:
        v = np.ones((n - hold - 1, h.shape[1]))
        for k in range(2, hold + 2):
            v *= 1 + h[k: n - hold - 1 + k]
        out[: n - hold - 1] = v - 1
    return out


def outcome(r: dict, f: np.ndarray, buy: np.ndarray) -> np.ndarray:
    """Return of each row, NaN if it could not be bought at the close of t+1."""
    return np.where(r["full"] & buy[r["t"] + 1, r["c"]], f[r["t"], r["c"]], np.nan)


def mean_by(v: np.ndarray, g: np.ndarray, n: int, least: int = 1) -> tuple[np.ndarray, np.ndarray]:
    ok = np.isfinite(v)
    k = np.bincount(g[ok], minlength=n)
    with np.errstate(all="ignore"):
        return np.where(k >= least, np.bincount(g[ok], v[ok], minlength=n) / k, np.nan), k


def against_like(r: dict, v: np.ndarray, cells: int) -> tuple[np.ndarray, np.ndarray]:
    """Each row less the mean of its cell that day (rule 5), and that mean."""
    if not len(v):
        return v, v
    like = mean_by(v, r["group"], (r["t"].max() + 1) * cells)[0][r["group"]]
    return v - like, like


def inside_industry(r: dict, diff: np.ndarray, sic: np.ndarray, others: int) -> np.ndarray:
    """The difference less the mean difference of the other shares of the industry that day; NaN with too few others."""
    i = sic[r["c"]]
    ok = np.isfinite(diff) & (i >= 0)
    g = r["t"] * 100 + np.maximum(i, 0)
    n = np.bincount(g[ok], minlength=g.max() + 1 if len(g) else 1)
    s = np.bincount(g[ok], diff[ok], minlength=len(n))
    with np.errstate(all="ignore"):
        return np.where(ok & (n[g] - 1 >= others), diff - (s[g] - diff) / (n[g] - 1), np.nan)


def any_day(x: np.ndarray, r: dict, a: int, b: int) -> np.ndarray:
    """Whether x holds on one of the sessions t+a .. t+b."""
    out = np.zeros(len(r["t"]), bool)
    for k in range(a, b + 1):
        out |= x[r["t"] + k, r["c"]]
    return out


def bounds(dates: np.ndarray, span: list, hold: int) -> tuple[int, int, int]:
    """First signal day, last signal day whose sale lies inside the span, last session of the span."""
    a = int(np.searchsorted(dates, np.datetime64(str(span[0]))))
    z = int(np.searchsorted(dates, np.datetime64(str(span[1])), "right")) - 1
    return a, z - hold - 1, z


def lead_of_week(d: dict, m: dict, f: np.ndarray, buy: np.ndarray, a: int, b: int, cfg: dict, shift: int = 0) -> tuple[dict, np.ndarray, np.ndarray, np.ndarray]:
    """Rows, their difference to like shares, the like shares' mean, and the lead by day (rule 6) over all sessions of `d`."""
    r = choice(d, m, signal(d, cfg, shift), a, b, cfg)
    diff, like = against_like(r, outcome(r, f, buy), cfg["cells"]["size"] * cfg["cells"]["swing"])
    return r, diff, like, day_lead(r, diff, r["low"], len(d["dates"]), cfg)


def day_lead(r: dict, diff: np.ndarray, who: np.ndarray, n: int, cfg: dict, least: int | None = None) -> np.ndarray:
    return mean_by(diff[who], r["t"][who], n, cfg["least_cases"] if least is None else least)[0]


# ------------------------------------------------------------------------------------------------ error, conditions
def months_of(dates: np.ndarray, a: int, z: int) -> tuple[np.ndarray, int]:
    """Month of each session, counted from the first signal day's, and how many the span has."""
    k = dates.astype("datetime64[M]").astype(int)
    return k - k[a], int(k[z] - k[a]) + 1


def stat(parts: list[tuple[np.ndarray, np.ndarray, int]], cfg: dict) -> dict:
    """Mean in bp, error and t. parts: per span the values, their month and the number of months. Months are drawn in blocks
    inside each span, as `Judge.stat` of the area `discovery` does it for one span; the larger error of the block lengths."""
    e = cfg["error"]
    S, N = [], []
    for v, month, months in parts:
        ok = np.isfinite(v)
        S.append(np.bincount(month[ok], v[ok], minlength=months))
        N.append(np.bincount(month[ok], minlength=months))
    total = sum(n.sum() for n in N)
    used = int(sum((n > 0).sum() for n in N))
    mean = sum(s.sum() for s in S) / total if total else np.nan
    if used < 10:
        return {"mean": mean * 1e4, "error": np.nan, "t": np.nan, "n": int(total), "months": used}
    rng, se = np.random.default_rng(e["seed"]), 0.0
    for k in e["blocks"]:
        s, n = np.zeros(e["draws"]), np.zeros(e["draws"])
        for x, y in zip(S, N, strict=True):
            m = len(x)
            st = rng.integers(0, m, (e["draws"], int(np.ceil(m / k))))
            i = ((st[..., None] + np.arange(k)) % m).reshape(e["draws"], -1)[:, :m]
            s, n = s + x[i].sum(1), n + y[i].sum(1)
        se = max(se, (s[n > 0] / n[n > 0]).std(ddof=1))
    se *= np.sqrt(used / (used - 1))
    return {"mean": mean * 1e4, "error": se * 1e4, "t": mean / se if se > 0 else np.nan, "n": int(total), "months": used}


def more(x: float, bar: float) -> bool:
    """Strictly more; equality (also up to rounding of the machine) and a missing figure are a miss."""
    return bool(x - bar > 1e-9)


def conditions(f: dict, gate: dict) -> list[tuple[str, bool]]:
    """f in bp: L, t, A, B, common (L on the days all five weeks have), C, D, industry."""
    half = gate["old_share"] * f["common"]
    return [(f"1. L {f['L']:.2f} bp more than {gate['lead_bp']:g} and t {f['t']:.2f} more than {gate['t']:g}", more(f["L"], gate["lead_bp"]) and more(f["t"], gate["t"])),
            (f"2. L less {gate['cost_bp']:g} bp: {f['L'] - gate['cost_bp']:.2f} above zero", more(f["L"] - gate["cost_bp"], 0)),
            (f"3. A {f['A']:.2f} and B {f['B']:.2f} above zero", more(f["A"], 0) and more(f["B"], 0)),
            (f"4. other old weeks: L on their days {f['common']:.2f}, C {f['C']:.2f}, D {f['D']:.2f}; L - C {f['common'] - f['C']:.2f} and L - D {f['common'] - f['D']:.2f} more than {half:.2f}",
             more(f["common"] - f["C"], half) and more(f["common"] - f["D"], half)),
            (f"5. inside the industry {f['industry']:.2f} bp more than {gate['industry_bp']:g}", more(f["industry"], gate["industry_bp"]))]


# ------------------------------------------------------------------------------------------------ account by lot
def account(cases: dict[int, np.ndarray], buy: np.ndarray, h: np.ndarray, first: int, last: int, cfg: dict, cost_bp: float, seed: int) -> np.ndarray:
    """Value at each close first..last (draws x days), begun with 1. cases: signal day -> lines chosen. Two a session are drawn
    by lot among the chosen not yet held, bought at the next close with a tenth of the account each, sold five sessions later."""
    q, hold = cfg["account"], cfg["hold"]
    rng = np.random.default_rng(seed)
    n, side = q["draws"], cost_bp / 2e4
    val, line, out = np.zeros((n, q["places"])), np.full((n, q["places"]), -1), np.full((n, q["places"]), -1)
    cash, worth = np.ones(n), np.ones((n, last - first + 1))
    rows = np.arange(n)
    for day in range(first + 1, last + 1):
        val *= 1 + np.where(line >= 0, h[day, line], 0.0)
        sold = out == day
        cash += (val * sold).sum(1) * (1 - side)
        val[sold], line[sold], out[sold] = 0.0, -1, -1
        who = cases.get(day - 1)
        if who is not None and len(who):
            key = rng.random((n, len(who)))
            key[(who[None, :, None] == line[:, None, :]).any(2)] = 2.0
            stake = (cash + val.sum(1)) / q["places"]
            for _ in range(min(q["new_a_day"], len(who))):
                j = key.argmin(1)
                free = line < 0
                ok = (key[rows, j] < 2) & free.any(1) & buy[day, who[j]]
                i, p = rows[ok], free.argmax(1)[ok]
                pay = np.minimum(stake[ok], np.maximum(cash[ok], 0))
                val[i, p], line[i, p], out[i, p] = pay * (1 - side), who[j[ok]], day + hold
                cash[i] -= pay
                key[rows, j] = 2.0
        worth[:, day - first] = cash + val.sum(1)
    return worth


def a_year(worth: np.ndarray) -> np.ndarray:
    return (worth[..., -1] / worth[..., 0]) ** (252 / (worth.shape[-1] - 1)) - 1


def largest_loss(worth: np.ndarray) -> np.ndarray:
    return (worth / np.maximum.accumulate(worth, axis=-1) - 1).min(-1)


# ------------------------------------------------------------------------------------------------ one span
def seen(d: dict, span: list, cfg: dict) -> dict:
    """Step 0: the lead by day and nothing else."""
    a, b, z = bounds(d["dates"], span, cfg["hold"])
    month, months = months_of(d["dates"], a, z)
    lead = lead_of_week(d, measures(d, cfg), forward(held(d), cfg["hold"]), traded(d), a, b, cfg)[3]
    return stat([(lead[a:z + 1], month[a:z + 1], months)], cfg)


def work(d: dict, span: list, cfg: dict) -> dict:
    """Everything of one span the conditions and the plan's "Shown" need: leads by day and by case."""
    a, b, z = bounds(d["dates"], span, cfg["hold"])
    n, near = len(d["dates"]), cfg["signal"]["near"]
    m, buy, h = measures(d, cfg), traded(d), held(d)
    f = forward(h, cfg["hold"])
    r, diff, like, lead = lead_of_week(d, m, f, buy, a, b, cfg)
    out = {"dates": d["dates"], "a": a, "b": b, "z": z, "year": d["dates"].astype("datetime64[Y]").astype(int) + 1970, "lead": lead}
    out["month"], out["months"] = months_of(d["dates"], a, z)
    low = r["low"] & np.isfinite(diff)
    ind = inside_industry(r, diff, d["sic"], cfg["industry"]["others"])
    out["industry"] = day_lead(r, ind, low, n, cfg)
    out["same_cases"] = day_lead(r, np.where(np.isfinite(ind), diff, np.nan), low, n, cfg)
    out["no_industry"] = (int((low & ~np.isfinite(ind)).sum()), int(low.sum()))
    out["high"] = day_lead(r, diff, r["high"], n, cfg)
    out["cells"] = [day_lead(r, diff, low & (r["cell"] == k), n, cfg, 1) for k in range(cfg["cells"]["size"] * cfg["cells"]["swing"])]
    cells = len(out["cells"])
    spike = (d["mark"] & SPIKE) != 0
    v = outcome(r, f, buy)
    clean = np.where(any_day(spike, r, 1, 1) | any_day(spike, r, 1 + cfg["hold"], 1 + cfg["hold"]), np.nan, v)
    out["no_spike"] = day_lead(r, against_like(r, clean, cells)[0], r["low"], n, cfg)
    strict = outcome(r, forward(held(d, "end_strict"), cfg["hold"]), buy)
    out["strict"] = day_lead(r, against_like(r, strict, cells)[0], r["low"], n, cfg)
    # the daily series, for the store only
    out["chosen"], out["count"] = mean_by(v[low], r["t"][low], n, cfg["least_cases"])
    out["like"] = mean_by(like[low], r["t"][low], n, cfg["least_cases"])[0]
    # by case: reports of results, ex-days
    hold_rep, sig_rep = any_day(d["rep"], r, 2, 1 + cfg["hold"]), any_day(d["rep"], r, -(near + cfg["signal"]["days"] - 1), -near)
    named = d["known"][r["c"]]
    out["cases"] = {"x": diff[low], "month": out["month"][r["t"][low]], "hold": hold_rep[low], "sig": sig_rep[low], "named": named[low]}
    got = np.isfinite(diff)
    ex = any_day(d["ex"], r, 2, 1 + cfg["hold"])
    out["ex"] = (int(ex[low].sum()), int(low.sum()), int(ex[got].sum()), int(got.sum()))
    tt, cc = r["t"][r["low"]], r["c"][r["low"]]
    cut = np.searchsorted(tt, np.arange(n + 1))
    chosen = {t: cc[cut[t]:cut[t + 1]] for t in range(a, b + 1)}
    out["worth"] = account(chosen, buy, h, a, z, cfg, cfg["costs_bp"][0], cfg["account"]["seed"])
    del r, diff, like, ind, v, clean, strict
    out["weeks"] = {s: lead_of_week(d, m, f, buy, a, b, cfg, s)[3] for s in cfg["old_weeks"]}
    return out


def figures(w: dict[str, dict], cfg: dict) -> dict:
    """The figures of the conditions, from the spans together, each day once."""
    def of(key, names=("A", "B"), keep=None):
        parts = []
        for k in names:
            x, a, z = w[k], w[k]["a"], w[k]["z"] + 1
            v = key(x)
            if keep is not None:
                v = np.where(keep(x), v, np.nan)
            parts.append((v[a:z], x["month"][a:z], x["months"]))
        return stat(parts, cfg)

    def together(x):
        return np.isfinite(x["lead"]) & np.all([np.isfinite(v) for v in x["weeks"].values()], axis=0)
    f = {"L_": of(lambda x: x["lead"]), "A_": of(lambda x: x["lead"], ("A",)), "B_": of(lambda x: x["lead"], ("B",)), "industry_": of(lambda x: x["industry"]),
         "common_": of(lambda x: x["lead"], keep=together), "weeks_": {s: of(lambda x, s=s: x["weeks"][s], keep=together) for s in cfg["old_weeks"]}}
    f |= {k[:-1]: f[k]["mean"] for k in ("L_", "A_", "B_", "industry_", "common_")} | {"t": f["L_"]["t"]}
    f["C"] = float(np.mean([f["weeks_"][s]["mean"] for s in cfg["old_weeks"]]))
    f["D"] = float(np.mean([f["weeks_"][s]["mean"] for s in cfg["old_weeks"] if s > 0]))
    f["of"] = of
    return f


def line(name: str, s: dict, what: str = "days") -> str:
    return f"  {name:62s} {s['mean']:8.2f} bp  error {s['error']:6.2f}  t {s['t']:6.2f}  {s['n']} {what}"


def report(w: dict[str, dict], index: dict[str, np.ndarray], cfg: dict) -> tuple[list[str], list[tuple[str, str]], dict]:
    """The text in the plan's order, the rows for trials.csv and the figures. index: market's return per session of a span."""
    f = figures(w, cfg)
    of, L = f.pop("of"), f["L"]
    met = conditions(f, cfg["gate"])
    good = all(k for _, k in met)
    say = ["Look at ma_week_a_year_ago, spans A and B together. Lead over like shares in bp a case, before costs. Statistics only.", "",
           line("L", f["L_"]), "", "CONDITIONS (all needed, equality is a miss)"]
    say += [f"  {'met   ' if k else 'MISSED'} {s}" for s, k in met]
    say += ["", "VERDICT: " + ("goes on" if good else "dropped"), "", "SHOWN, chosen from never"]
    rows = [("the rule, conditions 1 to 5", f"L {L:.2f} bp, error {f['L_']['error']:.2f}, t {f['t']:.2f}; A {f['A']:.2f}, B {f['B']:.2f}; other weeks C {f['C']:.2f}, D {f['D']:.2f} against {f['common']:.2f}; inside the industry {f['industry']:.2f}; met " + " ".join(str(i + 1) for i, (_, k) in enumerate(met) if k) + ("; goes on" if good else "; dropped"))]

    def show(name, s, what="days", row=True):
        say.append(line(name, s, what))
        if row:
            rows.append((name, f"lead {s['mean']:.2f} bp, error {s['error']:.2f}, t {s['t']:.2f}, {s['n']} {what}"))
    say.append("  after costs of " + ", ".join(f"{c:g} bp: {L - c:.2f}" for c in cfg["costs_bp"]))
    show("span A", f["A_"], row=False)
    show("span B", f["B_"], row=False)
    for y in sorted({int(v) for x in w.values() for v in x["year"][x["a"]:x["b"] + 1]}):
        show(f"signals of {y}", of(lambda x: x["lead"], keep=lambda x, y=y: x["year"] == y), row=False)
    for s, v in f["weeks_"].items():
        show(f"old week {52 + s // 5} ({s:+d} sessions), days all five have", v)
    show("L on those days", f["common_"], row=False)
    show("highest tenth", of(lambda x: x["high"]))
    for k in range(len(w["A"]["cells"])):
        show(f"cell money {k // cfg['cells']['swing'] + 1}, swing {k % cfg['cells']['swing'] + 1} (1 = lowest; a day counts from one case)", of(lambda x, k=k: x["cells"][k]), row=False)
    top = np.sort(np.concatenate([x["lead"][np.isfinite(x["lead"])] for x in w.values()]))
    say.append(f"  without the ten best days: {top[:-10].mean() * 1e4 if len(top) > 10 else np.nan:.2f} bp")
    show("no share whose purchase or sale falls on a spike", of(lambda x: x["no_spike"]))
    show("strict endings", of(lambda x: x["strict"]))
    show("inside the industry", f["industry_"])
    show("the same cases without the industry rule", of(lambda x: x["same_cases"]))
    left, had = (sum(x["no_industry"][i] for x in w.values()) for i in (0, 1))
    say.append(f"  cases without an industry or with too few others, left out there: {left} of {had}")

    def group(name, pick):
        show(name, stat([(x["cases"]["x"][pick(x["cases"])], x["cases"]["month"][pick(x["cases"])], x["months"]) for x in w.values()], cfg), "cases")
    group("cases that report results in t+2 to t+6", lambda q: q["named"] & q["hold"])
    group("the other cases", lambda q: q["named"] & ~q["hold"])
    group("cases whose signal week held a report", lambda q: q["named"] & q["sig"])
    say.append(f"  cases without a company number, in none of the three: {sum(int((~x['cases']['named']).sum()) for x in w.values())}")
    e = [sum(x["ex"][i] for x in w.values()) for i in range(4)]
    say.append(f"  ex-dividend day in t+2 to t+6: chosen {100 * e[0] / max(e[1], 1):.2f}%, like shares {100 * e[2] / max(e[3], 1):.2f}%")
    lo, hi = (np.datetime64(str(v)) for v in cfg["crash_echo"])
    show("L without signals of 20 February to 30 April 2021", of(lambda x: x["lead"], keep=lambda x: (x["dates"] < lo) | (x["dates"] > hi)))
    q = cfg["account"]
    say.append(f"  account of {q['places']} places, {q['new_a_day']} new a session by lot, {q['draws']} draws, {cfg['costs_bp'][0]:g} bp a case, idle money earns nothing:")
    for k, x in w.items():
        idx = np.cumprod(np.r_[1.0, 1 + index[k]])
        r, dd = a_year(x["worth"]), largest_loss(x["worth"])
        s = (f"span {k}: middle return {100 * np.median(r):.1f}% a year (tenth to ninetieth in 100 draws {100 * np.quantile(r, .1):.1f} to {100 * np.quantile(r, .9):.1f}), "
             f"largest loss {100 * np.median(dd):.1f}% in the middle draw; market {100 * a_year(idx):.1f}% a year, largest loss {100 * largest_loss(idx):.1f}%")
        say.append("    " + s)
        rows.append((f"account by lot, span {k}", s))
    f["met"], f["goes_on"] = [k for _, k in met], good
    f["weeks_"] = {str(k): v for k, v in f["weeks_"].items()}
    return say, rows, f


# ------------------------------------------------------------------------------------------------ counts without a return after a signal
def counts(d: dict, span: list, cfg: dict) -> dict:
    a, b, z = bounds(d["dates"], span, cfg["hold"])
    m, buy, n = measures(d, cfg), traded(d), len(d["dates"])
    sig = signal(d, cfg)
    r = choice(d, m, sig, a, b, cfg)
    by = lambda who: np.bincount(r["t"][who], minlength=n)[a:b + 1]  # noqa: E731
    ok = m["ok"][a:b + 1]
    can = r["full"] & buy[r["t"] + 1, r["c"]]
    low = r["low"] & can
    # industry: others that could be bought, in a full cell
    i = d["sic"][r["c"]]
    g = r["t"] * 100 + np.maximum(i, 0)
    k = np.bincount(g[can & (i >= 0)], minlength=g.max() + 1)
    few = low & (i >= 0) & (k[g] - 1 < cfg["industry"]["others"])
    marks = {}
    for name, bit in (("spike", SPIKE), ("huge", HUGE), ("no_volume", NO_VOLUME)):
        x = (d["mark"] & bit) != 0
        if name == "no_volume":
            x &= np.isfinite(d["price"])
        marks[name] = sum(int((x[a - g:b + 1 - g] & ok).sum()) for g in range(cfg["signal"]["near"], cfg["signal"]["near"] + cfg["signal"]["days"] + 1))
    size = np.bincount(r["group"], minlength=(b + 1) * 9)[a * 9:(b + 1) * 9]
    weeks = {s: choice(d, m, signal(d, cfg, s), a, b, cfg) for s in cfg["old_weeks"]}
    enough = [by(low) >= cfg["least_cases"]]
    for q in weeks.values():
        x = q["low"] & buy[q["t"] + 1, q["c"]]
        enough.append(np.bincount(q["t"][x], minlength=n)[a:b + 1] >= cfg["least_cases"])
    near = cfg["signal"]["near"]
    hold, old = any_day(d["rep"], r, 2, 1 + cfg["hold"]), any_day(d["rep"], r, -(near + cfg["signal"]["days"] - 1), -near)
    ex = any_day(d["ex"], r, 2, 1 + cfg["hold"])
    end = d["end_day"][r["c"]]
    ends = (end >= r["t"] + 2) & (end <= r["t"] + 1 + cfg["hold"])
    unseen = np.isfinite(d["price"]) & ~np.isfinite(d["ret"])
    pct = lambda x, of: round(100 * float(x[of].mean()), 2) if of.any() else np.nan  # noqa: E731
    return {"sessions loaded": n, "first and last session loaded": f"{d['dates'][0]} {d['dates'][-1]}", "lines": d["ret"].shape[1],
            "first and last signal": f"{d['dates'][a]} {d['dates'][b]}", "last sale": str(d["dates"][b + 1 + cfg["hold"]]), "signal days": b - a + 1, "months": months_of(d["dates"], a, z)[1],
            "eligible a day, middle and least": (int(np.median(ok.sum(1))), int(ok.sum(1).min())), "with a signal": (int(np.median(by(np.ones(len(r["t"]), bool)))), int(by(np.ones(len(r["t"]), bool)).min())),
            "eligible without a signal, %": round(100 * (1 - len(r["t"]) / ok.sum()), 2), "marks in the six days of eligible shares (spike, huge, nobody traded)": tuple(marks.values()),
            "smallest and middle cell": (int(size.min()), int(np.median(size))), "cells under 20 names": int((size < cfg["cells"]["least"]).sum()), "chosen a day, middle and least": (int(np.median(by(r["low"]))), int(by(r["low"]).min())),
            "chosen in all": int(r["low"].sum()), "chosen that cannot be bought": int((r["low"] & ~can).sum()), "days with five cases": int(enough[0].sum()), "days all five weeks have": int(np.all(enough, axis=0).sum()),
            "industry: cases left out, no code and too few others, %": (pct(i < 0, low), pct(few, low)), "chosen, line ends in the holding week": int((low & ends).sum()), "held days with a price and no return": int(any_day(unseen, r, 2, 1 + cfg["hold"])[can].sum()),
            "nobody trades on the day of sale, line alive, % of cases": pct(~buy[r["t"] + 1 + cfg["hold"], r["c"]] & ~ends, low),
            "report in holding week, signal week, both, % of chosen": (pct(hold, low), pct(old, low), pct(hold & old, low)), "both, % of all": pct(hold & old, can), "ex-day in holding week, % of chosen and of all": (pct(ex, low), pct(ex, can)),
            "chosen without company number, %": pct(~d["known"][r["c"]], low), "lines that stop without an ending on file": d.get("stops", 0)}


# ------------------------------------------------------------------------------------------------ guards, writing
def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def guard(command: str, folder: Path, plan: Path = PLAN, settings: Path = SETTINGS, word: str | None = None) -> None:
    """Stops the program unless the head's word stands, the step was not made yet and the step before it was passed."""
    word = os.environ.get("HEAD_WORD", "") if word is None else word
    if word.strip().lower() != sha(plan):
        raise SystemExit("REFUSED: HEAD_WORD is not the SHA-256 of the plan; only the head opens this step")
    if (folder / f"{command}.json").exists():
        raise SystemExit(f"REFUSED: {command} was made; it is made once")
    if command == "look":
        f = folder / "step0.json"
        if not f.exists():
            raise SystemExit("REFUSED: step 0 has not been made")
        s = json.loads(f.read_text())
        if s.get("passed") is not True:
            raise SystemExit("REFUSED: step 0 was missed; A and B stay closed")
        if s.get("plan") != sha(plan) or s.get("settings") != sha(settings):
            raise SystemExit("REFUSED: plan or settings are not those of step 0")
        if s.get("program") != sha(Path(__file__).resolve()):
            raise SystemExit("REFUSED: the program is not that of step 0")


def keep(folder: Path, name: str, content: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    x = {"at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "plan": sha(PLAN), "settings": sha(SETTINGS), "program": sha(Path(__file__).resolve()), **content}
    (folder / f"{name}.json").write_text(json.dumps(x, indent=1, default=float))


def write_rows(rows: list[tuple[str, str]], period: str, purpose: str, note: str) -> None:
    q = [{"timestamp": time.strftime("%Y-%m-%d"), "round": "masters-r08", "member": "quant", "idea": "ma_week_a_year_ago", "params": p, "dataset": "ext/sharadar/panel", "period": period, "purpose": purpose, "result": r, "note": note} for p, r in rows]
    pd.DataFrame(q).to_csv(HERE / "trials.csv", mode="a", header=False, index=False)


def publish(text: list[str], new: bool) -> None:
    print("\n".join(text), flush=True)
    with (NOTES / "masters-r08_look.txt").open("w" if new else "a") as fh:
        fh.write("\n".join(text) + "\n")


def cost_of_run(start: float) -> str:
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == "darwin" else 1e6)
    return f"{time.time() - start:.0f} seconds, {peak:.1f} GB at most"


def run_count() -> None:
    start, rows = time.time(), []
    for k, span in CFG["spans"].items():
        x = counts(load(k), span, CFG)
        print(f"{k}\n" + "\n".join(f"  {a}: {b}" for a, b in x.items()), flush=True)
        rows.append((f"span {k}, r08_week.py count", "; ".join(f"{a} {x[a]}" for a in ("signal days", "eligible a day, middle and least", "with a signal", "chosen a day, middle and least", "cells under 20 names", "days all five weeks have", "industry: cases left out, no code and too few others, %"))))
    write_rows(rows, "2012-01 to 2021-12", "count", "no return after a signal")
    print(cost_of_run(start))


def run_step0() -> None:
    folder = result_folder()
    guard("step0", folder)
    s = seen(load("step0"), CFG["spans"]["step0"], CFG)
    passed = more(s["mean"], CFG["gate"]["step0_bp"])
    keep(folder, "step0", {"passed": passed, "L": s["mean"], "error": s["error"], "t": s["t"]})
    text = f"L {s['mean']:.2f} bp, error {s['error']:.2f}, t {s['t']:.2f}: {'pass' if passed else 'fail'}"
    publish(["Step 0. " + text], new=True)
    write_rows([("step 0, the months already seen", text)], "2016-12 to 2018-12", "gate", "no evidence: the months the rule was picked on")


def run_look() -> None:
    folder = result_folder()
    guard("look", folder)
    w, index, days = {}, {}, []
    for k in ("A", "B"):
        d = load(k)
        x = w[k] = work(d, CFG["spans"][k], CFG)
        f = market(d["dates"][x["a"] + 1], d["dates"][x["z"]]).reindex(pd.DatetimeIndex(d["dates"][x["a"] + 1:x["z"] + 1]))
        if f.isna().any():
            raise ValueError("a session without the market's return")
        index[k] = f.to_numpy()
        i = slice(x["a"], x["b"] + 1)
        days.append(pd.DataFrame({"date": d["dates"][i], "span": k, "cases": x["count"][i], "chosen": x["chosen"][i], "like": x["like"][i], "lead": x["lead"][i]}))
        del d
    say, rows, f = report(w, index, CFG)
    keep(folder, "look", f)
    pd.concat(days).to_parquet(folder / "lead_by_day.parquet", index=False)
    publish(["", *say], new=False)
    write_rows(rows, "2012-01 to 2016-03, 2020-07 to 2021-12", "first look", "once, after the head's word; statistics only")


if __name__ == "__main__":
    todo = {"count": run_count, "step0": run_step0, "look": run_look}
    if len(sys.argv) != 2 or sys.argv[1] not in todo:
        raise SystemExit("one of: " + ", ".join(todo))
    todo[sys.argv[1]]()
