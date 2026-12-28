"""The marking viewer: 240 charts in one local page, their origin in a separate file.

    python scripts/nl/tests_crypto_engine2/mark/build.py

By seed, in random order: 6 of the second version's own calls for each kind (spread over their
quality, taken from the fresh audit, so that the owner can be compared with that reading), 18
patterns that are only forming, first-version signals the first audit rejected, and windows in
which the second version sees nothing. ``viewer.html`` does not say where a chart comes from, nor
the coin or the date; ``key.json`` beside it does and is read by ``marks_report.py``.

This made the first round (27 December 2026) and is kept as its record; its calls came from the
rules of stage 1 (``ENGINE2_RULES=stage1``). The second round: ``build2.py``.
"""

from __future__ import annotations

import hashlib
import json
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tests_crypto_engine2 import coins as ck  # noqa: E402
from tests_crypto_engine2 import detect2 as d2  # noqa: E402
from tests_crypto_engine2 import first_version as fv  # noqa: E402
from tests_crypto_engine2 import fresh, measure, sheets  # noqa: E402
from tests_crypto_engine2.audit.data import CHART  # noqa: E402
from tests_crypto_engine2.mark import german as de  # noqa: E402

FOLDER = ck.STORE / "nl_results" / "crypto_engine2" / "mark"
CHARTS, OWN, FORMING, NOTHING = 240, 6, 18, 60


def item(x: d2.Item, side: int) -> dict:
    state = "ok" if x.met else "open" if x.open_ else "no"
    return {"t": de.turned(de.RULES[x.key], side), "s": state, "need": x.needed}


def cell_of(drawn: dict, c: d2.Call, kind: str) -> dict:
    return drawn | {
        "kind": kind, "name": de.NAMES[c.name], "side": c.side, "k": c.k, "n": c.n,
        "step": de.step(c.step, c.side), "others": [de.NAMES[n] for n, _ in c.others],
        "items": [item(x, c.side) for x in c.items]}


def cell(s: d2.Series, c: d2.Call, kind: str) -> dict:
    return cell_of(sheets.of_call(s, c), c, kind)


def closed(c: d2.Call) -> d2.Call:
    """A signal of the first engine is said to be complete: nothing is open."""
    c.step, c.items = "break", [replace(x, open_=False) for x in c.items]
    return c


def key(c: d2.Call | None, **more) -> dict:
    """What the page does not say. ``items``: state, value and grade of every condition."""
    return more | ({} if c is None else {
        "name": c.name, "side": c.side, "quality": c.quality, "k": c.k, "n": c.n,
        "items": [[x.key, bool(x.met), bool(x.open_ and not x.met), x.needed, x.value, x.grade]
                  for x in c.items]})


def own_calls(rng) -> list:
    f = fresh.marks() if (fresh.FOLDER / "eye").exists() else pd.read_parquet(
        fresh.FOLDER / "sample.parquet").assign(eye=None)
    rows = {(s, r["i"], r["t"]): r["call"] for s in ("h4", "d1") for r in measure.load(s)}
    out = []
    for name in d2.KINDS:
        own = f[(f["from"] == "v2") & (f["name"] == name)].sort_values("quality")
        for part in np.array_split(np.arange(len(own)), min(OWN, len(own))):
            if len(part):
                r = own.iloc[rng.choice(part)]
                a, s = ck.piece_at(r["size"], int(r["i"]), int(r["t"]))
                same = {} if r["eye"] is None else {"eye": r["eye"]}
                c = min((q for (z, i, t), q in rows.items() if z == r["size"] and i == r["i"]
                         and t == r["t"] and q.name == name), key=lambda q: -q.quality)
                out.append((cell(s, c, "found"), key(c, source="v2", size=r["size"], i=int(r["i"]),
                                                    t=int(r["t"]), **same)))
    return out


def bars_at_random(rng, size: str):
    use = ck.panel(size).get("use")
    t, i = np.nonzero(use)
    while True:
        k = int(rng.integers(len(t)))
        got = ck.piece_at(size, int(i[k]), int(t[k]))
        if i[k] % 2 == 1 and got is not None and t[k] - got[0] > d2.K["warm"] + 20:
            yield int(i[k]), int(t[k]), *got


def seen_now(s: d2.Series, t: int, breaking: bool) -> list:
    out = []
    for turned in (False, True):
        c = d2.View(s.turned() if turned else s, t)
        got = d2.at_bar(c, turned, breaking)
        if got:
            out.append(d2._call(c, got[0], got[1:], turned, breaking))
    return out


def forming_and_nothing(rng) -> tuple[list, list, dict]:
    """Random bars: those with a forming pattern (at most two of a name), and those without a call
    in the last ten bars, without a forming pattern and without a signal of the first engine."""
    forming, nothing, names, looked, some = [], [], {}, 0, 0
    walkers = {s: bars_at_random(rng, s) for s in ("h4", "d1")}
    broke = {s: {} for s in walkers}
    for s in walkers:
        for r in measure.load(s):
            broke[s].setdefault(r["i"], []).append(r["t"])
    while len(forming) < FORMING or len(nothing) < NOTHING:
        size = ("h4", "d1")[looked % 2]
        i, t, a, s = next(walkers[size])
        looked += 1
        recent = any(0 <= t - q <= 10 for q in broke[size].get(i, []))
        now = seen_now(s, t - a, False)
        some += bool(now)
        if now and not recent and len(forming) < FORMING:
            c = max(now, key=lambda q: q.quality)
            if names.get(c.name, 0) < 2:
                names[c.name] = names.get(c.name, 0) + 1
                forming.append((cell(s, c, "forming"), key(c, source="v2 forming", size=size, i=i,
                                                           t=t)))
        if not now and not recent and len(nothing) < NOTHING:
            p = ck.panel(size)
            if not any(p.hit(n)[t - 5: t + 1, i].any() for n in CHART if n != "base"):
                nothing.append((sheets.chart(s, t - a) | {"kind": "none"},
                                key(None, source="none", size=size, i=i, t=t)))
    return forming, nothing, {"random_bars": looked, "with_a_forming_pattern": some}


def rejected(rng, n: int) -> list:
    f = fv.audited()
    f = f[f["eye"] == "not"]
    out = []
    groups = [list(g.sample(frac=1, random_state=ck.SEED + 1).itertuples())
              for _, g in f.groupby("name")]
    while len(out) < n and any(groups):
        for g in groups:
            while g and len(out) < n:
                r = g.pop()
                a, s = ck.piece_at(r.size, r.i, r.t) or (0, None)
                c = fv.as_call(s, r, a) if s is not None and r.t - a > d2.K["warm"] else None
                if c is not None:
                    c = closed(c)
                    out.append((cell(s, c, "found"), key(
                        c, source="v1", size=r.size, i=int(r.i), t=int(r.t), eye="not",
                        why=r.why)))
                    break
    return out


def build() -> None:
    rng = np.random.default_rng(ck.SEED + 7)
    own = own_calls(rng)
    forming, nothing, share = forming_and_nothing(rng)
    old = rejected(rng, CHARTS - len(own) - len(forming) - len(nothing))
    all_ = [*own, *forming, *nothing, *old]
    assert len(all_) == CHARTS, len(all_)
    order = rng.permutation(CHARTS)
    charts, hidden = [], {}
    for n, k in enumerate(order):
        c, h = all_[k]
        p = ck.panel(h["size"])
        begin = p.days[h["t"]] - pd.Timedelta(hours={"h4": 4, "d1": 24}[h["size"]])
        assert begin.year <= 2024, "a bar of the locked years"
        id_ = f"c{n + 1:03d}"
        charts.append({"id": id_} | c)
        hidden[id_] = h | {"coin": p.coin(h["i"]), "last_bar_begins": str(begin)}
    data = {"set": hashlib.sha256(json.dumps(charts).encode()).hexdigest()[:12],
            "charts": charts, "names": [[k, de.NAMES[k]] for k in d2.KINDS],
            "folder": str(FOLDER.resolve())}
    FOLDER.mkdir(parents=True, exist_ok=True)
    page = (Path(__file__).parent / "page.html").read_text()
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    (FOLDER / "viewer.html").write_text(page.replace("/*DATA*/null", body), encoding="utf-8")
    (FOLDER / "key.json").write_text(json.dumps(
        {"set": data["set"], "rules": measure.rules(), "forming": share, "charts": hidden},
        indent=1))
    print({s: sum(h["source"] == s for h in hidden.values()) for s in
           ("v2", "v2 forming", "v1", "none")}, share,
          f"{(FOLDER / 'viewer.html').stat().st_size / 1e6:.1f} MB",
          "last bar:", max(h["last_bar_begins"] for h in hidden.values()))


if __name__ == "__main__":
    build()
