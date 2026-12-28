# ruff: noqa: E501
"""Stage 2, CONFIRM: one look at everything that passed (route A), at the 20 best that did not (route B), then books after cost.

    python confirm.py look | models | books | neighbours
"""

import json
import sys

import numpy as np
import pandas as pd
from book import Books, by_list, summary
from dlib import BOTTOM, CONFIRM, DISCOVER, LEVELS, OUT, TOP, Judge, bh, log
from plan import LEADS, RATE
from work import matrix, model_scores, month_list, pair_code, slim, stage

PERIOD = "2019-01 to 2020-06"


def turn_code(c, end):
    """Code whose top tenth is the wanted end."""
    return c if end == "top" else np.where(c == 255, 255, LEVELS - 1 - c).astype(np.uint8)


def candidates() -> pd.DataFrame:
    d = pd.read_pickle(OUT / "discover_singles.pkl")
    rows = [dict(route="A", kind="single", name=r.feature, end=r.end, h=r.h, mean=r.mean, t=r.t, p=r.p) for r in d[d["passed"]].itertuples()]
    rest = d[~d["passed"]].sort_values("p").drop_duplicates("feature")
    rest = rest[~rest["feature"].isin(d[d["passed"]]["feature"])].head(LEADS)
    rows += [dict(route="B", kind="single", name=r.feature, end=r.end, h=r.h, mean=r.mean, t=r.t, p=r.p) for r in rest.itertuples()]
    q = pd.read_pickle(OUT / "discover_pairs.pkl")
    rows += [dict(route="A", kind="pair", name=r.pair, end=json.dumps([json.loads(r.a), json.loads(r.b)]), h=r.h, mean=r.mean, t=r.t, p=r.p) for r in q[q["passed"]].itertuples()]
    m = pd.read_pickle(OUT / "discover_models.pkl")
    rows += [dict(route="A", kind="model", name=r.model, end="top", h=r.h, mean=r.mean, t=r.t, p=r.p) for r in m[m["passed"]].itertuples()]
    return pd.DataFrame(rows)


def code_of(p, folder, r, tag):
    if r["kind"] == "single":
        return turn_code(np.load(folder / f"{r['name']}.npy"), r["end"])
    if r["kind"] == "pair":
        a, b = json.loads(r["end"])
        return pair_code(p, folder, tuple(a), tuple(b))
    return p.code(np.load(OUT / f"score_{tag}_{r['name']}_{r['h']}.npy").astype(float))


def main(what):
    if what == "models":
        m = pd.read_pickle(OUT / "discover_models.pkl")
        go = m[m["passed"]]
        print(len(go), "model scores to confirm")
        if len(go):
            p, folder, feats = stage("confirm")
            j = Judge(p, DISCOVER)
            y = {h: np.where(p.di >= 0, j.f[h][1], np.nan) for h in sorted(go["h"].unique())}
            slim(p)
            x = matrix(folder, feats)
            for kind in sorted(go["model"].unique()):
                s = model_scores(p, x, y, month_list("2019-01", "2020-06"), kinds=(kind,), horizons=tuple(int(h) for h in go[go["model"] == kind]["h"]))
                for (k, h), v in s.items():
                    np.save(OUT / f"score_confirm_{k}_{h}.npy", v)
        return
    p, folder, _ = stage("confirm")
    if what == "look":
        c = candidates()
        j = Judge(p, CONFIRM)
        rows = []
        for r in c.to_dict("records"):
            code = code_of(p, folder, r, "confirm")
            s = j.stat(j.cohorts((code >= TOP) & (code < LEVELS), r["h"])[0])
            rows.append({**r, "c_mean": s["mean"], "c_t": s["t"], "c_p": s["p"], "months": s["months"]})
        c = pd.DataFrame(rows)
        c["half"] = c["c_mean"] >= 0.5 * c["mean"]
        c["held"] = c["half"] & (c["c_mean"] > 0)
        b = c["route"] == "B"
        c.loc[b, "held"] &= bh(c.loc[b, "c_p"], RATE)
        c.to_pickle(OUT / "confirm_look.pkl")
        c.round(4).to_csv("confirm_look.csv", index=False)
        log([dict(idea="C1", variant=f"route {r.route} {r.kind}: {r.name} {r.end if r.kind == 'single' else ''}, {r.h} sessions", period=PERIOD, kind="confirmation", figure=f"{r.c_mean:+.1f} bp (t {r.c_t:.2f}, p {r.c_p:.3f}) after {r.mean:+.1f} in DISCOVER; {'held' if r.held else 'not held'}") for r in c.itertuples()])
        for k, g in c.groupby(["route", "kind"]):
            print(k, "looked at", len(g), "same sign", int((g["c_mean"] > 0).sum()), "half size", int(g["half"].sum()), "held", int(g["held"].sum()), "p<0.05", int((g["c_p"] < 0.05).sum()), "median ratio", round(float((g["c_mean"] / g["mean"]).median()), 2))
        print(c.assign(end=c["end"].str.slice(0, 40)).round({"mean": 1, "t": 2, "p": 5, "c_mean": 1, "c_t": 2, "c_p": 4}).sort_values(["route", "c_t"], ascending=[True, False]).to_string(index=False))
    if what == "books":
        c = pd.read_pickle(OUT / "confirm_look.pkl")
        c = c[c["held"]]
        out = []
        bk = {"DISCOVER": Books(p, DISCOVER), "CONFIRM": Books(p, CONFIRM)}
        for r in c.to_dict("records"):
            code = code_of(p, folder, r, "confirm")
            if r["kind"] == "model":                                     # scores of 2017 and 2018 come from the first stage
                q, f0, _ = stage("discover")
                old = code_of(q, f0, r, "discover")
                key = pd.Series(old, index=pd.MultiIndex.from_arrays([q.di, q.names[q.sj]]))
                now = pd.MultiIndex.from_arrays([p.di, p.names[p.sj]])
                z = key.reindex(now).to_numpy()
                code = np.where(p.days[p.di] < pd.Timestamp("2019-01-01"), np.where(np.isfinite(z), z, 255), code).astype(np.uint8)
            for per, b in bk.items():
                if r["kind"] == "model" and per == "DISCOVER":
                    b = Books(p, ("2017-01-03", DISCOVER[1]))
                for weeks in ((4, 1) if r["h"] == 5 else (4,)):
                    s = summary(b.run(code, weeks))
                    lists = by_list(b, code) if weeks == 4 else {}
                    out.append({**r, "period": per, "weeks": weeks, **s, "lists": lists})
                    log([dict(idea="C2", variant=f"book {r['kind']}: {r['name']} {r['end'] if r['kind'] == 'single' else ''} ({r['h']}), {weeks}-week tranches", period=per, kind="book after cost",
                              figure=f"a year against the same lists: before cost {s['gross']:+.1%}, cost {s['cost']:.1%}, after {s['net']:+.1%} (t {s['t']:.2f}), double {s['double']:+.1%}; without best month {s['without_best']:+.1%}; turnover {s['turn']:.1f}; names {s['names']:.0f}; loss {s['loss']:.0%} against {s['loss_same']:.0%}; beta {s['beta']:.2f}, alpha {s['alpha']:+.1%} (t {s['alpha_t']:.2f}); lists {lists}")])
            print(r["name"], r["end"][:30], r["h"], [(x["period"], x["weeks"], round(x["net"], 3), round(x["t"], 2)) for x in out[-(4 if r["h"] == 5 else 2):]], flush=True)
        pd.DataFrame(out).to_pickle(OUT / "confirm_books.pkl")


if __name__ == "__main__":
    main(sys.argv[1])
assert BOTTOM == 25
