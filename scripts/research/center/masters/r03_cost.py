# ruff: noqa: E501
"""masters-r03, step 1: what getting in and out costs in small companies bought by two or more insiders.

It rebuilds the 1,441 clusters of ``r03_count.py``, looks up the closing auction and the minute bars of the entry
day and of the exit day, and applies the seven steps of the plan (``rounds/masters-r03.md``, "Plan of step 1").

It computes NO return: a price is only ever compared with another price of the same company on the same day. No
output holds a price of one day beside a price of another. No price after 31 December 2021 is loaded.

Readings chosen before the run where the plan can be read in two ways (the dearer one each time):
 R1 step 5, the ratio of the daily estimates is taken side by side, each at least one (class-wide ratio beside it);
 R2 step 6 is applied to the covered sides before their mean is handed to step 5, and to every side again after it;
 R3 a side with an auction of ten stakes or more but no trade in the last 30 minutes goes to step 4;
 R4 an auction without minute bars is uncovered: there is nothing to compare it with;
 R5 "without March 2020" drops a case only if its entry lies there (without either side beside it).

    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/masters/r03_cost.py OUT
"""

import contextlib
import io
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
import r03_count as count

from quantdesk import minute_store, store, us_panel

NAME = "two or more within 30 days, under 5 million a day"
HOLD, END = 60, pd.Timestamp("2021-12-31")
STAKES = (170, 1700)
EDGES, CLASSES = [0, 5e5, 1e6, 2e6, 5e6], ["under 0.5", "0.5 to 1", "1 to 2", "2 to 5"]
LISTS = {"sp400": "S&P MidCap 400", "sp600": "S&P SmallCap 600", "r2000": "Russell 2000"}
TIMES, LEAST_MINUTES, LEAST_SIDES = 10, 3, 30
HALF_CENT, COMMISSION = 0.005, 0.0035
MINUTE = pd.Timedelta(minutes=1)


# ------------------------------------------------------------------------------------------------ 1: the cases
def clusters(w, g):
    """The list of the count with the time of the filing that made it, checked against the count's own list."""
    kept, seen = {}, {}
    plain_report, plain_place = count.report, count.place
    count.report = lambda _w, name, ev, *_: kept.__setitem__(name, [e for e in ev if e[1] + 1 < len(w.cal)])
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            count.insiders(w, g)
        trades = purchases(w)
        for cik, q in trades.groupby("cik"):
            last, kd, who = -999, q.knowledge_date.to_numpy(), q.insider_cik.to_numpy()
            for r in range(len(q)):
                i = int(q.i.iat[r])
                if len(set(who[(kd <= kd[r]) & (kd > kd[r] - np.timedelta64(30, "D"))])) < 2 or last >= i - 60:
                    continue
                lab = plain_place(w, g, cik, i)
                if lab is None:
                    continue
                px = w.px[i, w.col[lab]]
                if px >= 2 and abs(q.price.iat[r] / px - 1) < 0.15:
                    seen[(lab, i, w.tier[i, w.col[lab]])] = q.knowledge_date.iat[r]
                    last = i
    finally:
        count.report = plain_report
    want = kept[NAME]
    assert len(want) == len(set(want)) == 1441 and set(want) <= set(seen), "not the list of the count"
    return [(lab, i, seen[(lab, i, t)]) for lab, i, t in want]


def purchases(w):
    """The purchase lines exactly as ``r03_count.insiders`` makes them."""
    t = pd.read_parquet(count.EXT / "sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["knowledge_date", "ticker", "issuer_cik", "insider_cik", "is_director", "is_officer",
                                 "price", "transaction_value", "is_10b5_1", "quality_flags", "form_type"],
                        filters=[("transaction_code", "==", "P")])
    t["knowledge_date"] = pd.to_datetime(t.knowledge_date, utc=True)
    inside = t.is_officer.astype(str).eq("True") | t.is_director.astype(str).eq("True")
    t = t[(t.knowledge_date >= "2016-11-01") & (t.knowledge_date < "2021-12-31") & (t.form_type == "4") & inside]
    t = t[(t.quality_flags.map(len) == 0) & (t.is_10b5_1.astype(str) != "True")]
    t["cik"] = pd.to_numeric(t.issuer_cik, errors="coerce")
    d = t[t.cik.notna()].groupby(["cik", "insider_cik", "knowledge_date"], as_index=False).agg(
        value=("transaction_value", "sum"), price=("price", "median"), ticker=("ticker", "first"))
    d = d[d.value >= 10_000].sort_values("knowledge_date").reset_index(drop=True)
    d["i"] = count.session_of(w, d.knowledge_date)
    return d[d.i < len(w.cal)]


def case_list(w, g):
    ends = {k: (pd.Timestamp(d), r) for k, d, r in w.p.ends[["label", "last", "reason"]].itertuples(index=False)}
    m = pd.read_parquet(count.EXT / "us_smid_universe/clean/membership.parquet",
                        columns=["index", "date", "label", "known_from"])
    spans = us_panel.member_days(m[m["index"].isin(LISTS.values())], w.cal)
    on = {k: {lab: list(zip(q.start, q.stop, strict=True)) for lab, q in spans[v].groupby("label")}
          for k, v in LISTS.items()}
    rows = []
    for lab, i, filed in clusters(w, g):
        day = filed.tz_convert("America/New_York").tz_localize(None).normalize()
        a = int(w.cal.searchsorted(day, side="right"))
        traded = np.where(np.isfinite(w.px[:, w.col[lab]]))[0]
        assert a in (i, i + 1) and a in traded, (lab, a, i)
        end, reason = ends.get(lab, (None, ""))
        last = w.cal.get_loc(end) if end is not None else len(w.cal) + HOLD
        b = min(a + HOLD, last)
        out = b if b < len(w.cal) else None
        assert out is None or out in traded, (lab, out)
        rows.append({"case": len(rows), "label": lab, "filed": filed.isoformat(), "signal": w.cal[i],
                     "entry": w.cal[a], "exit": w.cal[out] if out is not None else pd.NaT,
                     "early_end": reason if out is not None and b < a + HOLD else "",
                     "vanished_by_2021": end is not None, "dollars": w.dv[i, w.col[lab]],
                     "lists": " ".join(k for k in LISTS if any(s <= i < e for s, e in on[k].get(lab, [])))})
    c = pd.DataFrame(rows)
    c["cls"] = pd.cut(c.dollars, EDGES, labels=CLASSES, right=False).astype(str)
    return c


# ------------------------------------------------------------------------------------- 2: what the sets hold
class Sets:
    """Closing prints and minute bars by label and day; same company and same raw close under another label."""

    def __init__(self, w, g):
        self.w = w
        files = sorted((count.EXT / "alpaca_auctions/raw").glob("*.parquet"))
        p = pd.concat([pd.read_parquet(f, columns=["label", "date", "x", "p", "s", "c"],
                                       filters=[("side", "==", "c"), ("c", "in", ["6", "M"])]) for f in files])
        p["date"] = pd.to_datetime(p.date)
        assert p.date.max() <= END
        p = p.assign(r=(p.c == "6").astype(int)).sort_values(["r", "s"])
        p = p.drop_duplicates(["label", "date"], keep="last")
        self.prints = {(a, b): (x, y, z) for a, b, x, y, z in p[["label", "date", "p", "s", "x"]].itertuples(index=False)}
        self.auction_labels = set(p.label)
        self.bar_labels = {store.file_to_ticker(f.name) for f in (count.EXT / "alpaca_minutes/bars").iterdir()
                           if not f.name.startswith(".")}
        self.cal = minute_store.sessions(end=END, source="alpaca")
        self.kin = {}
        for labs in g.values():
            for a in labs:
                self.kin.setdefault(a, set()).update(k for k in labs if k != a)

    def names(self, lab, day):
        """The label itself, then labels of the same company with the same raw close that day."""
        i, px = self.w.cal.get_loc(day), self.w.px
        return [lab] + sorted(k for k in self.kin.get(lab, ()) if px[i, self.w.col[k]] == px[i, self.w.col[lab]])

    def bars(self, lab, day):
        for k in self.names(lab, day):
            if k in self.bar_labels:
                b = minute_store.read_bars(k, day, day, "regular", adjusted=False, source="alpaca")
                if len(b):
                    return b, k
        return None, ""

    def print_of(self, lab, day):
        for k in self.names(lab, day):
            if (k, day) in self.prints:
                return self.prints[(k, day)]
        return None


# ------------------------------------------------------------------------- 3: the steps, side by side of a day
def bounce(c):
    """Mean absolute change from one traded minute to the next; NaN under three traded minutes."""
    c = np.asarray(c, float)
    return float(np.mean(np.abs(c[1:] / c[:-1] - 1))) if len(c) >= LEAST_MINUTES else np.nan


def side(sets, lab, day):
    """Everything the steps need from one day of one company."""
    w, close = sets.w, sets.cal.loc[day, "close"]
    i, j = w.cal.get_loc(day), w.col[lab]
    a, (b, used) = sets.print_of(lab, day), sets.bars(lab, day)
    out = {"label": lab, "day": day, "has_print": a is not None, "has_bars": b is not None, "bars_label": used,
           "auction_usd": a[0] * a[1] if a else np.nan, "exchange": a[2] if a else "",
           "ar": w.spread(i, j), "distance": np.nan, "distance5": np.nan, "minutes": np.nan, "how4": "",
           "late_minutes": 0, "print_to_close": abs(a[0] / w.px[i, j] - 1) if a else np.nan}
    price = w.px[i, j]
    if b is not None:
        ref = b.close[(b.index >= close - 30 * MINUTE) & (b.index < close)]
        late = b.close[(b.index >= close - 60 * MINUTE) & (b.index < close - 10 * MINUTE)]
        out["late_minutes"] = len(late)
        x = bounce(late)
        out["how4"] = "last hour" if np.isfinite(x) else ""
        if not np.isfinite(x):
            x = bounce(b.close)
            out["how4"] = "whole day" if np.isfinite(x) else ""
        out["minutes"] = x
        if len(ref) and a:
            out["distance"] = abs(a[0] / ref.iloc[-1] - 1)
            out["distance5"] = abs(a[0] / ref.iloc[-5:].mean() - 1)
    out["floor"], out["commission"] = HALF_CENT / price, COMMISSION / price
    return out


def price_sides(s, stake, distance="distance", rest="side"):
    """Steps 3 to 6. ``rest``: how step 5 is read ("side" R1, "class" one ratio a class, "half" half the estimate)."""
    big = s.auction_usd >= TIMES * stake
    how = np.where(big & s[distance].notna(), "auction", np.where(s.minutes.notna(), "minutes", "none"))
    c = np.select([how == "auction", how == "minutes"], [s[distance], s.minutes], np.nan)
    c = pd.Series(np.fmax(c, np.where(how == "none", np.nan, s.floor)), index=s.index)        # R2
    for _, q in s.groupby("cls"):
        k, u = q.index[how[q.index] != "none"], q.index[how[q.index] == "none"]
        if rest == "half" or len(k) < LEAST_SIDES:
            c[u] = q.ar[u] / 2
        else:
            r = q.ar[u] / q.ar[k].mean() if rest == "side" else q.ar[u].mean() / q.ar[k].mean()
            c[u] = c[k].mean() * np.maximum(r, 1)
    return np.maximum(c, s.floor), pd.Series(how, index=s.index)


def round_trips(s, cost):
    """Step 7, by case; a case without an exit side pays its entry side twice."""
    x = (cost + s.commission).groupby(s.case)
    return x.sum() * 2 / x.size()


# ------------------------------------------------------------------------------------------------- the report
def pct(x):
    return f"{x:.2%}"


def table(title, d):
    print(f"\n{title}\n{d.to_string()}")


def coverage(c, s):
    s = s.assign(both=s.has_print & s.has_bars, print_only=s.has_print & ~s.has_bars,
                 bars_only=~s.has_print & s.has_bars, neither=~s.has_print & ~s.has_bars, year=s.day.dt.year)
    s["fate"] = np.where(s.vanished_by_2021, "gone by end of 2021", "alive at end of 2021")
    cols = ["has_print", "has_bars", "both", "print_only", "bars_only", "neither"]
    print(f"\n== Coverage: {len(c)} cases, {len(s)} sides; exit after 2021 (entry side twice): {int(c.exit.isna().sum())};"
          f" ended early: {int((c.early_end != '').sum())}")
    print("all:", s[cols].sum().to_dict())
    for k in ("side", "year", "cls", "lists", "fate"):
        g = s.groupby(k)
        table(f"by {k}", g[cols].sum().assign(sides=g.size(), share_neither=g.neither.mean().round(3)))
    table("share with neither, by class and fate", s.pivot_table(index="cls", columns="fate", values="neither", aggfunc=["mean", "size"]).round(3))
    print("cases bought one session earlier than in the count:", int((c.entry == c.signal).sum()))
    g = s.groupby("neither").dollars
    table("median dollars a day, neither or not", g.describe(percentiles=[0.1, 0.5, 0.9]).round(0))


def main(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    w = count.World()
    g = count.labels(w)
    c = case_list(w, g)
    c.assign(dollars=c.dollars.round(0)).to_csv(out / "cases.csv", index=False)
    sets = Sets(w, g)
    todo = [(r.case, k, r.label, d) for r in c.itertuples() for k, d in (("entry", r.entry), ("exit", r.exit))
            if pd.notna(d)]
    s = pd.DataFrame([{"case": n, "side": k, **side(sets, lab, d)} for n, k, lab, d in todo])
    s = s.merge(c[["case", "cls", "dollars", "lists", "vanished_by_2021"]], on="case")
    coverage(c, s)
    labels_by_hand(c, s, sets, w)

    a = s[s.has_print]
    print("\n== Closing auction in dollars (sides with a print)")
    q = a.groupby("cls").auction_usd.quantile([0.5, 0.1, 0.05]).unstack()
    q.loc["all"] = a.auction_usd.quantile([0.5, 0.1, 0.05])
    table("median, lowest tenth, lowest twentieth", q.round(0).assign(sides=[*a.groupby("cls").size(), len(a)]))
    for stake in STAKES:
        print(f"stake {stake}: share of sides on which it is more than",
              {f"{k:.0%}": pct((stake / a.auction_usd > k).mean()) for k in (0.01, 0.05, 0.10)})

    figures(c, s, out)
    far(s)
    instrument(w, sets)


def labels_by_hand(c, s, sets, w):
    miss = s[~s.has_print & ~s.has_bars]
    bare = {"".join(x for x in k if x.isalnum()): k for k in sets.bar_labels | sets.auction_labels}
    names = sorted(set(miss.label))
    print("\n== Missing labels:", len(names), "| written differently in the other sets:",
          [(k, bare[k]) for k in names if k in bare],
          "| other label of the same company used:",
          sorted({(a, b) for a, b in zip(s.label, s.bars_label, strict=True) if b and a != b}))
    print("sides with bars missing though the label has bars:",
          int((s.label.isin(sets.bar_labels) & ~s.has_bars).sum()))
    p = s[s.has_print & ~s.has_bars]
    print("prints without bars:", p.label.value_counts().to_dict())
    top = c[c.label.isin(names)].label.value_counts().head(10)
    m = pd.read_parquet(count.EXT / "us_smid_universe/clean/membership.parquet", columns=["label", "ticker", "name", "date"])
    m = m[m.date <= END].sort_values("date").drop_duplicates("label", keep="last").set_index("label")
    for k, n in top.items():
        print(f"   {k}: {n} cases, ticker {m.ticker[k]}, {m.loc[k, 'name']},"
              f" lists {sorted(set(c[c.label == k].lists))}, in bars {k in sets.bar_labels}, in auctions {k in sets.auction_labels}")


def figures(c, s, out):
    year = c.set_index("case").entry.dt.year
    runs = {"main, 1700": (1700, "distance", "side"), "stake 170": (170, "distance", "side"),
            "upper, uncovered at half the estimate": (1700, "distance", "half"),
            "reference five minutes": (1700, "distance5", "side"),
            "step 5 with one ratio a class (R1 the other way)": (1700, "distance", "class")}
    trips, keep = {}, s.drop(columns=["print_to_close"]).copy()
    for name, a in runs.items():
        cost, how = price_sides(s, *a)
        trips[name] = round_trips(s, cost)
        keep[f"cost, {name}"], keep[f"how, {name}"] = cost, how
    keep.to_csv(out / "sides.csv", index=False)
    t = pd.DataFrame(trips)
    t.assign(year=year).to_csv(out / "case_costs.csv")
    table("== Round trip, all cases", t.describe(percentiles=[0.1, 0.5, 0.9, 0.99]).T.map(lambda x: round(x, 5)))

    main_name = "main, 1700"
    cost, how = keep[f"cost, {main_name}"], keep[f"how, {main_name}"]
    s = s.assign(cost=cost, how=how)
    m, none = t[main_name], (how == "none").groupby(s.case).sum()
    size = s.groupby("case").size()
    kind = pd.Series(np.where(none == 0, "covered", np.where(none == size, "uncovered", "one side")), index=none.index)
    print("\nsides by step:", how.value_counts().to_dict(), "| uncovered share of sides", pct((how == "none").mean()))
    print("why uncovered:", {"no bars": int((~s.has_bars & (how == "none")).sum()),
                             "bars, too few minutes": int((s.has_bars & (how == "none")).sum())},
          "| step 4 because: no print", int((~s.has_print & (how == "minutes")).sum()), ", auction too small",
          int(((how == "minutes") & (s.auction_usd < TIMES * 1700)).sum()), ", no late trade",
          int(((how == "minutes") & (s.auction_usd >= TIMES * 1700)).sum()),
          "| whole day used", int(((how == "minutes") & (s.how4 == "whole day")).sum()))
    table("cases by cover", m.groupby(kind).agg(["size", "mean", "median"]).round(5))
    print("upper figure, covered / uncovered / one side:",
          t["upper, uncovered at half the estimate"].groupby(kind).mean().round(5).to_dict())
    table("by year of entry", t.groupby(year).mean().round(5).assign(cases=year.value_counts().sort_index()))
    table("main by class: mean, median", m.groupby(c.set_index("case").cls).agg(["size", "mean", "median"]).round(5))
    x = s.groupby(["cls", "how"]).agg(sides=("cost", "size"), mean=("cost", "mean"), median=("cost", "median"),
                                      ar_mean=("ar", "mean"), ar_zero=("ar", lambda v: (v == 0).mean()),
                                      floor_binds=("floor", lambda v: (v >= s.cost[v.index]).mean()))
    table("one side by class and step (stake 1700)", x.round(5))
    march = s.day.dt.strftime("%Y-%m").eq("2020-03")
    e, b = s[march & (s.side == "entry")].case.unique(), s[march].case.unique()
    print("\nwithout March 2020: entries there out", len(e), pct(m.drop(e).mean()), "| either side there out", len(b),
          pct(m.drop(b).mean()))
    top = m.sort_values(ascending=False)
    n = int(np.ceil(len(m) / 100))
    print(f"dearest 1% ({n} cases): {top.iloc[:n].sum() / m.sum():.1%} of the sum; mean without them {pct(top.iloc[n:].mean())}")
    print("commission inside the main figure", pct(round_trips(s, s.cost * 0).mean()))
    print("AR zero: share of sides", pct((s.ar == 0).mean()), "| of uncovered", pct((s.ar[how == "none"] == 0).mean()))

    table("dearest cases", pd.DataFrame({"cost": top.iloc[:n].round(4)}).join(c.set_index("case")[["label", "entry", "cls"]]).join(kind.rename("cover")))
    low = c.set_index("case").cls == CLASSES[0]
    print("part of the main figure from the class under 0.5 million:", pct(m[low].sum() / len(m)), "of", pct(m.mean()), "| mean of the other classes", pct(m[~low].mean()))
    u = how == "none"
    up = keep["cost, upper, uncovered at half the estimate"]
    print("uncovered sides on which the upper figure is below the main one:", pct((up[u] < s.cost[u] - 1e-12).mean()))
    meas = s[~u].groupby("cls").agg(sides=("cost", "size"), measured=("cost", "mean"), half_estimate=("ar", lambda v: v.mean() / 2))
    table("covered sides: measured cost against half the daily estimate", meas.assign(times=meas.half_estimate / meas.measured).round(4))

    rng = np.random.default_rng(3)
    who = s.label.unique()
    rows = dict(tuple(s.groupby("label")))
    boot = {main_name: [], "upper": [], "covered": []}
    for _ in range(500):
        z = pd.concat([rows[k].assign(case=rows[k].case + 10_000 * n) for n, k in enumerate(rng.choice(who, len(who)))],
                      ignore_index=True)
        k, h = price_sides(z, 1700)
        r = round_trips(z, k)
        boot[main_name].append(r.mean())
        boot["covered"].append(r[(h == "none").groupby(z.case).sum() == 0].mean())
        boot["upper"].append(round_trips(z, price_sides(z, 1700, rest="half")[0]).mean())
    print("95% interval, companies drawn 500 times:",
          {k: [pct(x) for x in np.quantile(v, [0.025, 0.975])] for k, v in boot.items()})


def far(s):
    d = s[s.distance > 0.10].sort_values("distance", ascending=False)
    print(f"\n== Distance auction to reference over 10%: {len(d)} sides")
    for r in d.itertuples():
        print(f"   {r.label} {r.day.date()} distance {r.distance:.1%}, against the mean of five minutes {r.distance5:.1%},"
              f" print to raw daily close {r.print_to_close:.1%}, exchange {r.exchange}, auction usd {r.auction_usd:.0f}")
    print("over 2%:", int((s.distance > 0.02).sum()), "over 1%:", int((s.distance > 0.01).sum()),
          "| print over 1% from the raw daily close:", int((s.print_to_close > 0.01).sum()))


def instrument(w, sets, want=200):
    """Steps 3 and 4 on shares whose quoted half-spread at the close is known (median 6.2 bp)."""
    rng = np.random.default_rng(3)
    m = pd.read_parquet(count.EXT / "us_smid_universe/clean/membership.parquet",
                        columns=["index", "date", "label", "known_from"])
    spans = pd.concat(us_panel.member_days(m[m["index"].isin([LISTS["sp400"], LISTS["sp600"]])], w.cal).values())
    on = np.zeros(w.mem.shape, bool)
    for a, b, lab in zip(spans.start, spans.stop, spans.label, strict=True):
        if lab in w.col:
            on[a:b, w.col[lab]] = True
    before = np.vstack([np.full((1, w.dv.shape[1]), np.nan), w.dv[:-1]])
    ok = on & (before >= 5e6) & (before < 15e6) & (w.px >= 5) & np.asarray(w.cal >= "2018-01-01")[:, None]
    i, j = np.where(ok)
    rows, drawn = [], 0
    for k in rng.permutation(len(i)):
        drawn += 1
        r = side(sets, w.lab[j[k]], w.cal[i[k]])
        if np.isfinite(r["distance"]) and np.isfinite(r["minutes"]):
            rows.append(r)
        if len(rows) == want:
            break
    d = pd.DataFrame(rows)
    x = pd.DataFrame({"step 3, distance": d.distance, "step 3, five minutes": d.distance5, "step 4, minutes": d.minutes,
                      "step 3 with step 6": np.maximum(d.distance, d.floor), "step 4 with step 6": np.maximum(d.minutes, d.floor),
                      "half the daily estimate": d.ar / 2}) * 1e4
    print(f"\n== Instrument test: {len(d)} sides from {drawn} drawn, S&P 400 and 600, 5 to 15 million a day, 2018 to 2021")
    table("bp a side (quoted half-spread: median 6.2, 75th 11.0, 90th 19.4)",
          x.describe(percentiles=[0.5, 0.75, 0.9]).T.round(1))
    print("median auction usd", round(d.auction_usd.median()), "| AR zero", pct((d.ar == 0).mean()))


def made_up():
    """Known answers: a price that only jumps between bid and offer must give half the spread, a still one nothing."""
    rng = np.random.default_rng(0)
    x = bounce(10 * (1 + 0.005 * rng.choice([-1, 1], 200_000)))
    assert abs(x - 0.005) < 0.0001 and bounce([10, 10, 10]) == 0 and np.isnan(bounce([10, 11])), x
    s = pd.DataFrame({"case": [0, 0, *range(1, 41)], "cls": "1 to 2", "auction_usd": [np.nan] * 2 + [1e6] * 40,
                      "distance": [np.nan] * 2 + [0.002] * 40, "minutes": np.nan, "ar": [0.02, 0.0] + [0.01] * 40,
                      "floor": 0.0005, "commission": 0.0001})
    c, how = price_sides(s, 1700)
    assert np.allclose(c[:3], [0.004, 0.002, 0.002]) and list(how[:3]) == ["none", "none", "auction"]
    assert np.allclose(price_sides(s, 1700, rest="half")[0][:2], [0.01, 0.0005])
    assert np.allclose(round_trips(s, c)[:2], [0.0062, 0.0042])
    assert set(price_sides(s, 2e5)[1]) == {"none"}
    print("made-up data: steps 4 to 7 give the known answers")


if __name__ == "__main__":
    warnings.filterwarnings("ignore", category=RuntimeWarning)
    made_up()
    main(sys.argv[1])
