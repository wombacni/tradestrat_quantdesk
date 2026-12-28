"""The second marking round: 240 new charts, twelve of them shown twice, with one question more.

    python scripts/nl/tests_crypto_engine2/mark/build2.py

Same mix as the first round, by seed: 114 calls of the engine as it stands after the first round
(six of each kind over all qualities; among them the two new sorts, long flags and triangles or
wedges broken against the books), 18 forming patterns, 48 signals of the first engine that the audit
rejected, 60 windows in which the engine sees nothing. All from coins and dates that were not in the
first round; the engine's own from odd coins only, on which no rule was set. The page asks, beside
the mark, which way he expects the price to go. That answer is kept as it was before the engine's
view (checklist, impulse, gauge, zones) was shown. ``key.json`` holds origin and the engine's own
reading of the direction; what came later is in neither file.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import context as cx  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import first_version as fv  # noqa: E402
from tests_crypto_engine2 import measure, sheets  # noqa: E402
from tests_crypto_engine2.audit.data import CHART  # noqa: E402
from tests_crypto_engine2.mark import build as one  # noqa: E402
from tests_crypto_engine2.mark import german as de  # noqa: E402

FOLDER = one.FOLDER.parent / "mark2"
EACH, FORMING, OLD, NOTHING, TWICE = 6, 18, 48, 60, 12
APART = 45                                                     # days between two charts of a coin
SEED = ck.SEED + 70
NEW = {"long flag": lambda c: c.name in ("flag", "bear_flag") and pause(c) > 20,
       "against the books": lambda c: against(c)}


def pause(c: d2.Call) -> int:
    return c.t - 1 - next(k for w, k, _ in c.points if w == "top")


def against(c: d2.Call) -> bool:
    return c.complete and c.name in (*d2.AGAINST, *d2.AGAINST.values()) and (
        c.side != d2.usual_side(c.name))


def kind(c: d2.Call) -> str:
    return next((k for k, f in NEW.items() if f(c)), "triple" if c.name.startswith("triple")
                else c.name)


def tape_at(size: str, i: int, t: int) -> tuple[int, cx.Tape]:
    """(row of the first bar, tape) of the unbroken stretch of coin ``i`` that holds row ``t``."""
    p = ck.panel(size)
    a, s = ck.piece_at(size, i, t)
    w = slice(a, a + len(s))
    return a, cx.Tape(s, *(np.nan_to_num(p.get(k)[w, i].astype(float))
                           for k in ("quote", "buy", "late")))


# ------------------------------------------------------------------------------ what the page says
def around(s: d2.Series, t: int, r: dict, shift: int) -> dict:
    """The context in the page's units: prices against the last close in usual ranges."""
    u, now = float(s.unit[t]), float(s.close[t])

    def y(v):
        return round((float(v) - now) / u, 3)
    q, legs = r["impulse"], None
    if q is not None:
        a, b, up = q["start"], q["end"], q["way"] > 0
        legs = [a - shift, y((s.low if up else s.high)[a]), b - shift,
                y((s.high if up else s.low)[b])]
    return {"words": de.around(r), "book": de.book(r), "leg": legs,
            "gauge": {k: r["gauge"].get(k) for k in ("gauge", "pressure", "divergence",
                                                     "absorption", "last_push")},
            "zones": [{"at": y(z["mid"]), "turns": z["turns"], "strength": z["strength"]}
                      for z in r["zones"] if z["strength"] >= 60][:5]}


def cell(tape: cx.Tape, c: d2.Call, what: str) -> tuple[dict, dict]:
    s = tape.s
    r = cx.of_call(tape, c)
    q = sheets.chart(s, c.t, c.points, c.lines, c.start, wide=True)
    out = one.cell_of(q, c, what) | {
        "around": around(s, c.t, r, q["from"]), "against": against(c)}
    if not c.complete:
        edge = next(x for x in c.lines if x["b"] == c.t and x["what"] in (
            ("neck",) if any(x["what"] == "neck" for x in c.lines) else ("upper", "lower"))
            and (x["what"] != "lower"))
        g = (edge["pb"] - edge["pa"]) / max(edge["b"] - edge["a"], 1)
        level = edge["pb"] + g + c.side * d2.K["break"]["beyond"] * s.unit[c.t]
        out["confirm"] = {"at": round((level - s.close[c.t]) / s.unit[c.t], 3),
                          "pct": round(100 * float(np.expm1(level - s.close[c.t])), 2)}
    return out, {k: r[k] for k in ("class", "expects", "strong", "impulse", "before", "now",
                                   "dries", "volume")} | {"gauge": r["gauge"]["gauge"]}


def bare(tape: cx.Tape, t: int) -> tuple[dict, dict]:
    """A window without a call: gauge of the last 30 bars, trend and zones only."""
    s = tape.s
    q = sheets.chart(s, t, wide=True)
    g, now = cx.gauge(tape, t - 30, t - 1), cx.trend(s, t - 1)
    r = {"impulse": None, "gauge": g, "zones": cx.zones(s, t - 1), "now": now, "class": None,
         "expects": 0}
    return q | {"kind": "none", "around": around(s, t, r, q["from"])}, {
        "class": None, "expects": 0, "now": now, "gauge": g["gauge"]}


# ------------------------------------------------------------------------------------- the sample
class Taken:
    """Coins of the first round are out; two charts of a coin lie far apart. For a kind with too
    few calls in other coins a coin of the first round may serve, half a year from its chart."""

    def __init__(self):
        old = json.loads((one.FOLDER / "key.json").read_text())["charts"].values()
        self.coins, self.at, self.first = {h["i"] for h in old}, {}, {}
        self.old = {(h["size"], h["i"], h["t"]) for h in old}
        for h in old:
            self.first.setdefault(h["i"], []).append(self.day(h["size"], h["t"]))

    @staticmethod
    def day(size: str, t: int) -> float:
        return t / {"h4": 6, "d1": 1}[size]

    def free(self, size: str, i: int, t: int, rare: bool = False) -> bool:
        d = self.day(size, t)
        new = i not in self.coins or rare and all(abs(d - k) >= 180 for k in self.first[i])
        return new and all(abs(d - k) >= APART for k in self.at.get(i, []))

    def take(self, size: str, i: int, t: int) -> None:
        self.at.setdefault(i, []).append(self.day(size, t))


def own_calls(rng, taken: Taken) -> list:
    rows, out = {}, []
    for size in ("h4", "d1"):
        for r in measure.load(size):
            if r["i"] % 2 == 1:
                rows.setdefault(kind(r["call"]), []).append(r)
    for name in sorted(rows):
        own = [r for r in rows[name] if r["i"] not in taken.coins]
        rare = len(own) < 2 * EACH
        own = sorted((r for r in (rows[name] if rare else own)
                      if taken.free(r["size"], r["i"], r["t"], rare)),
                     key=lambda r: r["call"].quality)
        for n, part in enumerate(np.array_split(np.arange(len(own)), EACH)):
            some = [own[k] for k in rng.permutation(part)]
            # both bar sizes in turn, as far as there are any
            some.sort(key=lambda r, n=n: r["size"] != ("h4", "d1")[n % 2])
            r = next((r for r in some if taken.free(r["size"], r["i"], r["t"], rare)), None)
            if r is None:
                continue
            taken.take(r["size"], r["i"], r["t"])
            _, tape = tape_at(r["size"], r["i"], r["t"])
            q, more = cell(tape, r["call"], "found")
            out.append((q, one.key(r["call"], source="v2", sort=name, size=r["size"], i=r["i"],
                                   t=r["t"], context=more)))
    return out


def forming_and_nothing(rng, taken: Taken) -> tuple[list, list, dict]:
    forming, nothing, names, looked, some = [], [], {}, 0, 0
    walkers = {s: one.bars_at_random(rng, s) for s in ("h4", "d1")}
    broke = {s: {} for s in walkers}
    for s in walkers:
        for r in measure.load(s):
            broke[s].setdefault(r["i"], []).append(r["t"])
    while len(forming) < FORMING or len(nothing) < NOTHING:
        size = ("h4", "d1")[looked % 2]
        i, t, a, s = next(walkers[size])
        looked += 1
        if not taken.free(size, i, t):
            continue
        recent = any(0 <= t - q <= 10 for q in broke[size].get(i, []))
        now = one.seen_now(s, t - a, False)
        some += bool(now)
        _, tape = tape_at(size, i, t)
        where = {"size": size, "i": i, "t": t}
        if now and not recent and len(forming) < FORMING:
            c = max(now, key=lambda q: q.quality)
            if names.get(c.name, 0) < 2:
                names[c.name] = names.get(c.name, 0) + 1
                q, more = cell(tape, c, "forming")
                forming.append((q, one.key(c, source="v2 forming", context=more, **where)))
                taken.take(size, i, t)
        if not now and not recent and len(nothing) < NOTHING:
            p = ck.panel(size)
            if not any(p.hit(n)[t - 5: t + 1, i].any() for n in CHART if n != "base"):
                q, more = bare(tape, t - a)
                nothing.append((q, one.key(None, source="none", context=more, **where)))
                taken.take(size, i, t)
    return forming, nothing, {"random_bars": looked, "with_a_forming_pattern": some}


def rejected(rng, n: int, taken: Taken) -> list:
    """Signals of the first engine that the audit rejected; none of the first round's."""
    f = fv.audited()
    new = [k not in taken.old for k in zip(f["size"], f["i"], f["t"], strict=True)]
    f = f[(f["eye"] == "not") & np.array(new)]
    f = f.assign(old=f["i"].isin(taken.coins)).sample(frac=1, random_state=SEED).sort_values(
        "old", kind="stable", ascending=False)                 # popped from the end: new first
    groups, out = [list(g.itertuples()) for _, g in f.groupby("name")], []
    while len(out) < n and any(groups):
        for g in groups:
            while g and len(out) < n:
                r = g.pop()
                a, s = ck.piece_at(r.size, r.i, r.t) or (0, None)
                c = fv.as_call(s, r, a) if s is not None and r.t - a > d2.K["warm"] else None
                if c is None:
                    continue
                c = one.closed(c)
                _, tape = tape_at(r.size, r.i, r.t)
                q, more = cell(tape, c, "found")
                out.append((q, one.key(c, source="v1", size=r.size, i=int(r.i), t=int(r.t),
                                       eye="not", why=r.why, context=more)))
                break
    return out


def in_order(all_: list, rng) -> list[tuple[dict, dict, int | None]]:
    """Dealt at random; twelve of the first hundred come again among the last hundred."""
    deck = [(*all_[k], None) for k in rng.permutation(len(all_))]
    for k in sorted(rng.choice(100, TWICE, replace=False).tolist()):
        at = int(rng.integers(len(deck) - 90, len(deck)))
        deck.insert(at, (deck[k][0], deck[k][1], k))
    return deck


def build() -> None:
    rng, taken = np.random.default_rng(SEED), Taken()
    own = own_calls(rng, taken)
    forming, nothing, share = forming_and_nothing(rng, taken)
    old = rejected(rng, one.CHARTS - len(own) - len(forming) - len(nothing), taken)
    all_ = [*own, *forming, *nothing, *old]
    assert len(all_) == one.CHARTS, len(all_)
    charts, hidden = [], {}
    for n, (c, h, again) in enumerate(in_order(all_, rng)):
        p = ck.panel(h["size"])
        begin = p.days[h["t"]] - pd.Timedelta(hours={"h4": 4, "d1": 24}[h["size"]])
        assert begin.year <= 2024, "a bar of the locked years"
        id_ = f"d{n + 1:03d}"
        charts.append({"id": id_} | {k: v for k, v in c.items() if k != "from"})
        hidden[id_] = h | {"coin": p.coin(h["i"]), "last_bar_begins": str(begin),
                           "again": None if again is None else f"d{again + 1:03d}"}
    data = {"set": hashlib.sha256(json.dumps(charts).encode()).hexdigest()[:12], "charts": charts,
            "names": [[k, de.NAMES[k]] for k in d2.KINDS], "folder": str(FOLDER.resolve())}
    FOLDER.mkdir(parents=True, exist_ok=True)
    page = (Path(__file__).parent / "page2.html").read_text(encoding="utf-8")
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"), allow_nan=False).replace(
        "</", "<\\/")
    (FOLDER / "viewer.html").write_text(page.replace("/*DATA*/null", body), encoding="utf-8")
    (FOLDER / "key.json").write_text(json.dumps(
        {"set": data["set"], "rules": measure.rules(), "forming": share, "charts": hidden},
        indent=1))
    f = pd.DataFrame(hidden.values())
    print(f["source"].value_counts().to_dict(), "twice:", int(f["again"].notna().sum()), share)
    print(f[f["again"].isna()].groupby(["source", "size"]).size().to_dict())
    print(f[f["source"] == "v2"]["sort"].value_counts().to_dict())
    print("coins", f["i"].nunique(), "of the first round", f[f["i"].isin(taken.coins)].groupby(
        "source")["i"].nunique().to_dict(),
          "last bar", f["last_bar_begins"].max(),
          f"{(FOLDER / 'viewer.html').stat().st_size / 1e6:.1f} MB")


if __name__ == "__main__":
    build()
