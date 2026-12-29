# ruff: noqa: E501
"""Counts for masters-r03: cases by year, spread and scatter in small US companies. No mean return is computed for printing.

Every excess return is centred within its calendar year before its spread is taken; no price after 2021 is loaded.
    QUANTDESK_STORE=... python scripts/research_center.py run -- python scripts/research/center/masters/r03_count.py
"""
import glob
import os
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import us_panel

EXT = Path(os.environ["QUANTDESK_STORE"]) / "ext"
END = pd.Timestamp("2021-12-31")
rng = np.random.default_rng(3)


def chance(effect, se):
    """Chance in 100 to pass a one-sided 5% test."""
    return 50 * (1 + erf((effect / se - 1.645) / sqrt(2)))


def error(e, key):
    """Error of the mean case, cases of one key as one cluster, each year's mean out."""
    x = e.x - e.groupby(e.day.dt.year).x.transform("mean")
    s = x.groupby(e[key]).sum()
    return sqrt((s**2).sum() * len(s) / max(len(s) - 1, 1)) / len(e), x.std(), len(e), len(s)


def words(se, gross, cost):
    net = gross - cost
    return f"at {gross:.2%} before cost {chance(gross, se):.0f}, half {chance(gross / 2, se):.0f}; after cost {cost:.2%}: {chance(net, se):.0f}, half {chance(gross / 2 - cost, se):.0f}"


class World:
    def __init__(self):
        p = us_panel.load(["sp400", "sp600", "r2000"], start="2017-01-04", end="2021-12-31", fields=["high", "low"], extra=["IWM"])
        assert p.close.index[-1] <= END
        self.p, self.cal, self.lab = p, p.close.index, list(p.close.columns)
        self.col = {k: i for i, k in enumerate(self.lab)}
        self.c = p.close.ffill(limit=5).to_numpy()
        self.dv = p.dollar_volume.rolling(60, min_periods=30).median().to_numpy()
        self.px, self.mem = p.price.to_numpy(), p.member.to_numpy()
        with np.errstate(all="ignore"):
            r = self.c[1:] / self.c[:-1] - 1
        self.r = np.vstack([np.full((1, r.shape[1]), np.nan), r])
        # like stocks: members of the same tier of dollar volume, equal weight, daily
        self.tier = np.where(self.dv < 1e6, 0, np.where(self.dv < 5e6, 1, np.where(self.dv < 2e7, 2, 3)))
        self.tier[~np.isfinite(self.dv)] = -1
        self.bench = np.full((len(self.cal), 4), 0.0)
        for t in range(4):
            ok = self.mem & (self.tier == t) & (self.px >= 2)
            ok = np.vstack([np.zeros((1, ok.shape[1]), bool), ok[:-1]])
            x = np.where(ok, np.clip(self.r, -0.9, 2.0), np.nan)
            self.bench[:, t] = np.nan_to_num(np.nanmean(x, axis=1))
        self.level = np.cumprod(1 + self.bench, axis=0)
        # Abdi and Ranaldo: spread of a stock and month from close, high, low
        lp, lh, ll = (np.log(f.to_numpy()) for f in (p.close, p.more["high"], p.more["low"]))
        m = (lh + ll) / 2
        q = 4 * (lp[:-1] - m[:-1]) * (lp[:-1] - m[1:])
        self.ar = pd.DataFrame(np.vstack([q, np.full((1, q.shape[1]), np.nan)]))

    def spread(self, i, j):
        x = self.ar.iloc[max(i - 42, 0):i - 1, j].mean()
        return sqrt(x) if x > 0 else 0.0

    def cases(self, ev, hold, lag=1):
        """ev: (label, session i on which it is public at the close or before). Bought at the close of i+lag."""
        out = []
        for lab, i, *_ in ev:
            j, s, e = self.col[lab], i + lag, i + lag + hold
            if e >= len(self.cal):
                continue
            last = np.where(np.isfinite(self.c[s:e + 1, j]))[0]
            if not len(last) or last[0] != 0:
                continue
            e2 = s + last[-1]
            t = self.tier[i, j]
            x = self.c[e2, j] / self.c[s, j] - self.level[e2, t] / self.level[s, t]
            out.append((lab, self.cal[i], x))
        d = pd.DataFrame(out, columns=["label", "day", "x"])
        d["week"], d["month"] = d.day.dt.strftime("%G-%V"), d.day.dt.strftime("%Y-%m")
        return d

    def book(self, ev, hold, lag=1):
        """Error of a year's lead of the book that holds every open case at equal weight; each year's mean out, Newey-West 20."""
        s, n = np.zeros(len(self.cal)), np.zeros(len(self.cal))
        for lab, i, *_ in ev:
            j, a = self.col[lab], i + lag
            for d in range(a + 1, min(a + hold + 1, len(self.cal))):
                if np.isfinite(self.r[d, j]):
                    s[d] += self.r[d, j] - self.bench[d, self.tier[i, j]]
                    n[d] += 1
        k = n >= 5
        x = pd.Series(s[k] / n[k], index=self.cal[k])
        x = (x - x.groupby(x.index.year).transform("mean")).to_numpy()
        v = (x @ x + 2 * sum((1 - g / 21) * (x[g:] @ x[:-g]) for g in range(1, 21))) / len(x)
        return sqrt(v / len(x)) * 252, x.std() * sqrt(252), float(np.median(n[k])), float(k.mean())


def labels(w):
    m = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet", columns=["label", "cik", "date"])
    m = m[(m.date <= END) & m.label.isin(w.col) & m.cik.notna()].drop_duplicates(["label", "cik"])
    g = {}
    for lab, cik in zip(m.label, m.cik, strict=True):
        g.setdefault(int(cik), []).append(lab)
    return g


def place(w, g, cik, session):
    """The company's line that was a member and traded on that session, the most traded one."""
    best = [(w.dv[session, w.col[k]], k) for k in g.get(int(cik), []) if w.mem[session, w.col[k]] and np.isfinite(w.px[session, w.col[k]]) and np.isfinite(w.dv[session, w.col[k]])]
    return max(best)[1] if best else None


def session_of(w, t):
    """First session whose close comes after the filing was public (New York time)."""
    ny = t.dt.tz_convert("America/New_York")
    d = ny.dt.tz_localize(None).dt.normalize()
    late = (ny.dt.hour * 60 + ny.dt.minute) >= 950
    d = d + pd.to_timedelta(late.astype(int), unit="D")
    return w.cal.searchsorted(d.to_numpy())


def report(w, name, ev, hold, gross, year_gross):
    ev = [e for e in ev if e[1] + 1 < len(w.cal)]
    y = pd.Series([w.cal[e[1]].year for e in ev]).value_counts().sort_index()
    print(f"\n-- {name}\n   cases by year {y.to_dict()}, sum {len(ev)}, companies {len({e[0] for e in ev})}")
    if len(ev) < 40:
        return
    sp = np.array([w.spread(e[1], w.col[e[0]]) for e in ev])
    cost = float(np.mean(sp)) + 0.0005
    print(f"   round trip by Abdi and Ranaldo: median {np.median(sp):.2%}, mean {np.mean(sp):.2%}; median dollars a day {np.median([w.dv[e[1], w.col[e[0]]] for e in ev]) / 1e6:.1f} million")
    c = w.cases(ev, hold)
    for key in ("week", "month"):
        se, sd, n, k = error(c, key)
        print(f"   {hold} sessions, clusters by {key}: {n} cases, {k} clusters, scatter {sd:.0%}, error {se:.2%}, 80 of 100 see {2.487 * se:.1%} | {words(se, gross, cost)}")
    ex = c[c.day.dt.strftime('%Y-%m').isin(['2020-02', '2020-03', '2020-04']) == False]  # noqa: E712
    se, sd, n, k = error(ex, "month")
    print(f"   without February to April 2020: {n} cases, error {se:.2%} | {words(se, gross, cost)}")
    se, sd, held, share = w.book(ev, hold)
    print(f"   as a book: middle day {held:.0f} held, {share:.0%} of days with five or more, swing beside like stocks {sd:.0%}, error of a year's lead over these years {se:.1%}, over ten years {se / sqrt(2):.1%} | a year {words(se, year_gross, cost * 252 / hold)} | ten years {words(se / sqrt(2), year_gross, cost * 252 / hold)}")


def insiders(w, g):
    t = pd.read_parquet(EXT / "sec_insider_trading/clean/open_market_trades.parquet",
                        columns=["knowledge_date", "transaction_date", "ticker", "issuer_cik", "insider_cik", "is_director", "is_officer", "transaction_code", "price", "transaction_value", "is_10b5_1", "quality_flags", "form_type"],
                        filters=[("transaction_code", "==", "P")])
    t["knowledge_date"] = pd.to_datetime(t.knowledge_date, utc=True)
    inside = t.is_officer.astype(str).eq("True") | t.is_director.astype(str).eq("True")
    t = t[(t.knowledge_date >= "2016-11-01") & (t.knowledge_date < "2021-12-31") & (t.form_type == "4") & inside]
    t = t[(t.quality_flags.map(len) == 0) & (t.is_10b5_1.astype(str) != "True")]
    t["cik"] = pd.to_numeric(t.issuer_cik, errors="coerce")
    t = t[t.cik.notna()]
    print("\n== Insider purchases. Officers and directors, code P, filed Nov 2016 to 2021, all companies:", len(t), "lines,", t.cik.nunique(), "companies")
    # one line per insider, company and filing day; at least 10,000 dollars together
    d = t.groupby(["cik", "insider_cik", "knowledge_date"], as_index=False).agg(value=("transaction_value", "sum"), price=("price", "median"), ticker=("ticker", "first"))
    d = d[d.value >= 10_000].sort_values("knowledge_date").reset_index(drop=True)
    d["i"] = session_of(w, d.knowledge_date)
    d = d[d.i < len(w.cal)]
    wide = {}
    single, pair, three = [], [], []
    for cik, q in d.groupby("cik"):
        last = {"s": -999, "p": -999, "t": -999}
        kd, who = q.knowledge_date.to_numpy(), q.insider_cik.to_numpy()
        for r in range(len(q)):
            i = int(q.i.iat[r])
            n = len(set(who[(kd <= kd[r]) & (kd > kd[r] - np.timedelta64(30, "D"))]))
            if n >= 2:
                y = w.cal[i].year
                if last.get("w", -999) < i - 60:
                    wide[y] = wide.get(y, 0) + 1
                    last["w"] = i
            lab = place(w, g, cik, i)
            if lab is None:
                continue
            j = w.col[lab]
            # placements: price paid more than 15% from the market that day; cheap shares out
            if not (w.px[i, j] >= 2 and abs(q.price.iat[r] / w.px[i, j] - 1) < 0.15):
                continue
            for k, need, box in (("s", 1, single), ("p", 2, pair), ("t", 3, three)):
                if n >= need and last[k] < i - 60:
                    box.append((lab, i, w.tier[i, j]))
                    last[k] = i
    print("   clusters of two or more, all companies with or without a price here, by year:", wide)
    lo = lambda b: [e for e in b if e[2] in (0, 1)]  # noqa: E731
    print("   of the clusters of two in our lists, by tier (under 1, 1 to 5, 5 to 20, over 20 million dollars a day):", [sum(e[2] == k for e in pair) for k in range(4)])
    report(w, "any purchase, under 5 million a day", lo(single), 60, 0.020, 0.082)
    report(w, "two or more within 30 days, under 5 million a day", lo(pair), 60, 0.030, 0.12)
    report(w, "three or more within 30 days, under 5 million a day", lo(three), 60, 0.030, 0.12)
    report(w, "two or more, 5 to 20 million a day (seen by ev02 in part)", [e for e in pair if e[2] == 2], 60, 0.030, 0.12)


def results(w, g):
    f = sorted(glob.glob(str(EXT / "sec_fundamentals/raw/ZipLime__sec-8k-events/data/items/*.parquet")))
    x = pd.concat([pd.read_parquet(k, columns=["cik", "accession_no", "item_code", "accepted_at", "knowledge_estimated", "is_amendment"]) for k in f])
    x = x[(x.accepted_at >= "2016-12-01") & (x.accepted_at < "2021-12-31") & ~x.is_amendment]
    x["cik"] = pd.to_numeric(x.cik, errors="coerce")
    x = x[x.cik.isin(list(g))]
    e = x[x.item_code.astype(str).str.contains("2.02", regex=False)].drop_duplicates("accession_no")
    e = e.assign(i=session_of(w, e.accepted_at)).sort_values("accepted_at")
    rows, last = [], {}
    for cik, i in zip(e.cik, e.i, strict=True):
        if i >= len(w.cal) or i < 1 or last.get(cik, -99) > i - 30:
            continue
        lab = place(w, g, cik, i)
        if lab is None or not w.px[i, w.col[lab]] >= 2:
            continue
        last[cik] = i
        j = w.col[lab]
        rows.append((lab, i, w.tier[i, j], w.r[i, j] - w.bench[i, max(w.tier[i, j], 0)]))
    d = pd.DataFrame(rows, columns=["label", "i", "tier", "rx"]).dropna()
    print("\n== Results (8-K item 2.02), first session after the filing; tiers:", d.tier.value_counts().sort_index().to_dict())
    lo = d[d.tier.isin([0, 1])].copy()
    # top fifth against the reactions of the year before, known at the time
    lo["top"] = [r >= np.quantile(b, 0.8) if len(b := lo.rx[(lo.i < i) & (lo.i >= i - 252)]) >= 200 else False for r, i in zip(lo.rx, lo.i, strict=True)]
    ev = list(lo[lo.top][["label", "i", "tier"]].itertuples(index=False, name=None))
    report(w, "best fifth of reactions, under 5 million a day, five sessions from the close a day later", ev, 5, 0.0135, 0.0135 * 50)
    report(w, "the same, 60 sessions", ev, 60, 0.020, 0.08)
    # sale of own shares, a stand-in: agreement and other event in one filing, and a fall of 5% or more that session
    s = x.groupby("accession_no").agg(cik=("cik", "first"), t=("accepted_at", "first"), items=("item_code", lambda v: set(map(str, v))))
    s = s[s["items"].map(lambda v: any("1.01" in a for a in v) and any("8.01" in a for a in v) and not any("2.02" in a or "2.01" in a for a in v))].sort_values("t")
    s["i"] = session_of(w, s.t)
    ev, last, alln = [], {}, 0
    for cik, i in zip(s.cik, s.i, strict=True):
        if i >= len(w.cal) or i < 1:
            continue
        lab = place(w, g, cik, i)
        if lab is None or w.tier[i, w.col[lab]] < 0:
            continue
        alln += 1
        j = w.col[lab]
        if w.r[i, j] - w.bench[i, w.tier[i, j]] <= -0.05 and last.get(cik, -999) < i - 252:
            ev.append((lab, i, w.tier[i, j]))
            last[cik] = i
    print("\n== Own shares sold, stand-in (items 1.01 and 8.01 in one filing):", alln, "filings of members; below: with a fall of 5% that session, one a company and year")
    report(w, "short for 120 sessions, all sizes", ev, 120, 0.07, 0.143)


def russell(w):
    m = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet", columns=["index", "date", "label"])
    m = m[m["index"].eq("Russell 2000") & (m.date <= END)]
    q = {d: set(k.label) for d, k in m.groupby("date")}
    r1 = pd.read_parquet(EXT / "us_smid_universe/clean/membership.parquet", columns=["index", "date", "label"])
    r1 = {d: set(k.label) for d, k in r1[r1["index"].eq("Russell 1000") & (r1.date <= END)].groupby("date")}
    print("\n== Russell 2000, new from below in June, twenty sessions, against like stocks")
    sd, tot = [], {}
    for y in range(2017, 2022):
        a, b = pd.Timestamp(y, 3, 31), pd.Timestamp(y, 6, 30)
        new = [k for k in q[b] - q[a] - r1[a] if k in w.col]
        tot[y] = len(new)
        i0 = int(w.cal.searchsorted(pd.Timestamp(y, 6, 25)))
        for shift in (-190, -160, -130, -100, -70, 40, 70, 100):   # other windows of the same names, not the event
            s = i0 + shift
            if s < 0 or s + 20 >= len(w.cal):
                continue
            j = [w.col[k] for k in new if np.isfinite(w.c[s, w.col[k]]) and np.isfinite(w.c[s + 20, w.col[k]])]
            if len(j) >= 20:
                sd.append((y, np.mean(w.c[s + 20, j] / w.c[s, j]) - w.level[s + 20, 1] / w.level[s, 1]))
    d = pd.DataFrame(sd, columns=["y", "x"])
    s = (d.x - d.groupby("y").x.transform("mean")).std() * sqrt(len(d) / (len(d) - d.y.nunique()))
    print("   new names by June (with a price):", tot, f"| scatter of one date's basket {s:.1%} ({len(d)} stand-in windows)")
    for n in (5, 11):
        se = s / sqrt(n)
        print(f"   {n} dates: error {se:.2%}, 80 of 100 see {2.487 * se:.1%} | {words(se, 0.0235, 0.01)}")


def main():
    w = World()
    g = labels(w)
    n = pd.DataFrame({"day": w.cal}).groupby(w.cal.year).day.last()
    print("Members by tier of dollars a day (under 1, 1 to 5, 5 to 20, over 20 million) at year end:")
    for y, d in n.items():
        i = w.cal.get_loc(d)
        print("  ", y, [int((w.mem[i] & (w.tier[i] == k)).sum()) for k in range(4)])
    insiders(w, g)
    results(w, g)
    russell(w)


if __name__ == "__main__":
    main()
