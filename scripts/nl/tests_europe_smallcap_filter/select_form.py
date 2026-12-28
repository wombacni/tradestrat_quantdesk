"""Choice of the owner's form (daily exponential means) and of the desk's best other form (config,
block ``selection``), on data without European funds, to 2021. Writes ``selection.csv``,
``selection_falls.csv``.   python scripts/nl/tests_europe_smallcap_filter/select_form.py"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[2] / "scripts/research/search/portfolio")]
import gates_abroad as ga  # noqa: E402
import lib  # noqa: E402
from stagger import stagger  # noqa: E402

from tests_europe_smallcap_filter import rules  # noqa: E402

CFG = yaml.safe_load((HERE.parents[2] / "config/research/europe_smallcap_filter.yaml").read_text())
FORMS = ("present", *rules.OWNER, *rules.DESK, "trend")
BPS = CFG["costs"]["unit"]
EPISODES = {
    "1987": ("1987-08-01", "1987-12-31"),
    "2000-03": ("2000-01-01", "2003-04-30"),
    "2007-09": ("2007-06-01", "2009-03-31"),
    "2011": ("2011-04-01", "2011-12-31"),
    "2015-16": ("2015-04-01", "2016-03-31"),
    "2018": ("2018-08-01", "2018-12-31"),
    "2020": ("2020-02-01", "2020-04-30"),
}


def episode(b, e, a, z):
    """Fall of the index from its high in the window to its low, by the first exit after the high,
    by the day half of the book is out (nan: never before the low); book's own fall on that way."""
    lv = (1 + b).cumprod().loc[a:z]
    fall = lv / lv.cummax() - 1
    low = fall.idxmin()
    high = lv.loc[:low].idxmax()
    x = e.loc[high:z]
    out = {"high": high, "low": low, "fall": fall.min()}
    for name, share in (("first", 1.0), ("half", 0.5)):
        hit = x.index[(x < share) if share == 1.0 else (x <= share)]
        day = lv.index[max(lv.index.get_loc(hit[0]) - 1, 0)] if len(hit) else pd.NaT  # sold here
        out |= {
            f"{name}_day": day,
            f"{name}_fall": lv[day] / lv[high] - 1 if len(hit) else np.nan,
            f"{name}_late": bool(len(hit)) and day >= low,
        }
    return out


def one(name, r, rf, days, store):
    b, f = r.loc[days], rf.loc[days]
    fs, years = ga.falls(b), rules.years(b.index)
    for form in FORMS:
        p = rules.parts(r, form)
        e = p.mean(axis=1)
        if form in ("present", "trend"):  # the area's own code, day by day
            theirs = stagger(ga.gate_states(r)["turn" if form == "present" else "trend"])
            assert np.allclose(e, theirs), (name, form)
        e = e.loc[days]
        net, const = rules.book(b, f, e, BPS), e.mean() * b + (1 - e.mean()) * f
        store["day"].append(pd.DataFrame({"series": name, "form": form, "gain": net - const}))
        s = rules.spells(p, b, f)
        done = s[~s["open"]]
        false = done[done["fund"] > done["cash"]]
        higher = done[done["fund"] > 0]
        store["stat"].append(
            {
                "series": name,
                "form": form,
                "cagr": rules.cagr(net),
                "loss": rules.largest_loss(net),
                "held_cagr": rules.cagr(b),
                "held_loss": rules.largest_loss(b),
                "share": e.mean(),
                "moved": e.diff().abs().sum() / years,
                "exits": s["weight"].sum() / years,
                "higher": (higher["weight"].sum() / done["weight"].sum()) if len(done) else np.nan,
                "false_cost": 100
                * ((false["fund"] - false["cash"]) * false["weight"]).sum()
                / years,
                "saved_exits": 100
                * ((done["cash"] - done["fund"]).clip(lower=0) * done["weight"]).sum()
                / years,
                "cost": BPS / 100 * e.diff().abs().sum() / years,
            }
        )
        for hi, lo in fs:
            q = (b.index > hi) & (b.index <= lo)
            store["fall"].append(
                {
                    "series": name,
                    "form": form,
                    "low": lo,
                    "saved": float((np.log1p(net[q]) - np.log1p(const[q])).sum() * 100),
                }
            )
        for tag, (a, z) in EPISODES.items():
            if b.index[0] < pd.Timestamp(a) and b.index[-1] >= pd.Timestamp(z) - pd.Timedelta(
                9, "D"
            ):
                w = net.loc[a:z]
                ep = episode(b, e, a, z)
                q = (w.index > ep["high"]) & (w.index <= ep["low"])
                store["episode"].append(
                    {
                        "series": name,
                        "form": form,
                        "episode": tag,
                        **ep,
                        "book_to_low": np.expm1(np.log1p(w[q]).sum()),
                        "held_window": (1 + b.loc[a:z]).prod() - 1,
                        "book_window": (1 + w).prod() - 1,
                    }
                )


def main():
    store = {k: [] for k in ("day", "stat", "fall", "episode")}
    for c, (r, rf, _) in ga.local_set().items():
        if len(r) >= 2520:
            one(c, r, rf, r.index[ga.WARM :], store)
    m = lib.market()
    one("US", m["mkt"], m["rf"], m.index[ga.WARM :], store)
    day, fall = pd.concat(store["day"]), pd.DataFrame(store["fall"])
    stat, ep = pd.DataFrame(store["stat"]), pd.DataFrame(store["episode"])
    assert day.index.max() <= ga.END
    for d in (day, fall, stat, ep):
        d["set"] = np.where(d["series"] == "US", "US", "27")
    day["w"], fall["w"] = ga.window(day.index), ga.window(fall["low"])
    windows = sorted(set(day["w"]))
    K = np.random.default_rng(28).integers(0, len(windows), (20000, len(windows)))

    def ratio(frame, value, form, kind, scale):
        x = frame[(frame["form"] == form) & (frame["set"] == kind)].groupby("w")[value]
        a = x.agg(["sum", "size"]).reindex(windows).fillna(0.0)
        s, n = a["sum"].to_numpy(float), a["size"].to_numpy(float)
        d = n[K].sum(1)
        return scale * s.sum() / n.sum(), scale * s[K].sum(1) / np.where(d > 0, d, np.nan)

    res, keep = [], {}
    for form in FORMS:
        out = {"form": form}
        for label, frame, value, scale in (
            ("saved", fall, "saved", 1.0),
            ("gain", day, "gain", 25200.0),
        ):
            (a, da), (b, db) = (ratio(frame, value, form, k, scale) for k in ("27", "US"))
            keep[form, label] = ((a + b) / 2, (da + db) / 2)
            diff = keep[form, label][1] - keep["present", label][1]
            out |= {
                f"{label}_27": a,
                f"{label}_us": b,
                label: (a + b) / 2,
                f"{label}_lo": np.nanquantile(keep[form, label][1], 0.025),
                f"{label}_hi": np.nanquantile(keep[form, label][1], 0.975),
                f"d_{label}": out_of(keep, form, label),
                f"d_{label}_lo99": np.nanquantile(diff, 0.005),
                f"d_{label}_hi99": np.nanquantile(diff, 0.995),
            }
        late = day[(day["form"] == form) & (day.index >= "2013-06-01")]
        for kind in ("27", "US"):
            x = (
                stat[(stat["form"] == form) & (stat["set"] == kind)]
                .drop(columns=["series", "form", "set"])
                .mean()
            )
            out |= {f"{k}_{kind}": v for k, v in x.items()}
            out[f"gain_since_2013_{kind}"] = late[late["set"] == kind]["gain"].mean() * 25200
        res.append(out)
    d = pd.DataFrame(res).set_index("form")
    d.to_csv(HERE / "selection.csv", float_format="%.4f")
    num = ep.assign(
        first_late=ep["first_late"].astype(float),
        half_late=ep["half_late"].astype(float),
        never=ep["first_day"].isna().astype(float),
    )
    g = num.groupby(["set", "episode", "form"], sort=False)[
        [
            "fall",
            "first_fall",
            "half_fall",
            "never",
            "first_late",
            "half_late",
            "book_to_low",
            "held_window",
            "book_window",
        ]
    ].mean()
    g["series"] = num.groupby(["set", "episode", "form"], sort=False).size()
    days = ep[ep["set"] == "US"].set_index(["set", "episode", "form"])[
        ["high", "low", "first_day", "half_day"]
    ]
    g = g.join(days)
    g.to_csv(HERE / "selection_falls.csv", float_format="%.4f", date_format="%Y-%m-%d")
    pd.set_option("display.width", 250, "display.max_columns", 60, "display.max_rows", 500)
    n = fall[fall["form"] == "present"].groupby("set").size().to_dict()
    print("windows", len(windows), "falls", n, "from", day.index.min().date())
    print(d.T.round(2).to_string())
    print(g.to_string(float_format="{:.3f}".format))
    for family in (rules.OWNER, rules.DESK):
        c = d.loc[list(family)]
        ok = c[c["saved"] >= d.loc["present", "saved"]]
        win = ok["gain"].idxmax() if len(ok) else c["saved"].idxmax()
        print(
            "eligible",
            list(ok.index),
            "-> chosen:",
            win,
            "| shown better than the present filter:",
            bool(d.loc[win, "d_gain_lo99"] > 0),
        )


def out_of(keep, form, label):
    return keep[form, label][0] - keep["present", label][0]


if __name__ == "__main__":
    main()
