"""Independent recount of masters-r13, built from notes/masters-r13_words.md only.

Returns are formed for holding months in `learning` half years alone (see `forward`); past prices
enter as traits of day t. Prints statistics only. Choices where the words are open are marked
CHOICE. Cached matrices and single cases go to the scratch folder, never into the repository.
"""

from __future__ import annotations

import os
import pickle
import re
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.dataset as ds

STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
SHARP = STORE / "sharadar" / "clean"
FORMS = STORE / "sec_insider_trading" / "raw" / "data"
SCRATCH = Path("/private/tmp/claude-501/s/873273256953/scratchpad/ma13/recheck")
HALVES = Path(__file__).with_name("r13_halves.csv")

GROUPS = {
    "Money": ["Banking", "Insurance", "Trading"],
    "Property": ["Real Estate", "Construction", "Construction Materials"],
    "Energy": ["Petroleum and Natural Gas", "Coal"],
    "Utilities": ["Utilities"],
    "Telecom and media": ["Communication", "Entertainment", "Printing and Publishing",
                          "Recreation"],
    "Software and services": ["Business Services", "Personal Services"],
    "Hardware": ["Computers", "Electronic Equipment", "Measuring and Control Equipment"],
    "Drugs": ["Pharmaceutical Products"],
    "Health": ["Medical Equipment", "Healthcare"],
    "Shops": ["Retail", "Wholesale", "Restaraunts Hotels Motels", "Apparel"],
    "Consumer": ["Food Products", "Candy & Soda", "Beer & Liquor", "Tobacco Products",
                 "Consumer Goods", "Agriculture", "Textiles"],
}
GROUP = {k: g for g, v in GROUPS.items() for k in v}

SIGNS = {"silent": 1, "control": 1, "buy": 1, "kept": 1, "free_sale": -1, "sold_early": -1,
         "gift": -1, "silent_buyer": -1, "short_plan": -1, "quiet": -1}
NINE = [s for s in SIGNS if s != "control"]


def mi(year: int, month: int) -> int:
    return year * 12 + month - 1


def day(x) -> np.ndarray:
    return np.asarray(x, dtype="datetime64[D]")


# ---------------------------------------------------------------------------------- calendar
def calendar():
    d = ds.dataset(str(SHARP / "stocks.parquet")).to_table(
        columns=["date"],
        filter=(ds.field("date") >= pa.scalar(pd.Timestamp("2005-01-01").date()))
        & (ds.field("date") <= pa.scalar(pd.Timestamp("2021-12-31").date()))).column("date")
    vc = pc.value_counts(d).to_pylist()
    ses = day(sorted(r["values"] for r in vc if r["counts"] > 1000))
    ym = ses.astype("datetime64[M]").astype(int) + mi(1970, 1)
    t_of, s4_of = {}, {}
    for m in np.unique(ym):
        k = np.flatnonzero(ym == m)
        t_of[int(m)] = int(k[2])
        s4_of[int(m)] = int(k[3])
    return ses, t_of, s4_of


def learning_months() -> list[int]:
    h = pd.read_csv(HALVES)
    out = []
    for block, half in zip(h.block_from, h.half, strict=True):
        if half != "learning":
            continue
        y, m = map(int, block.split("-"))
        out += [mi(y, m) + k for k in range(6) if mi(y, m) + k <= mi(2021, 11)]
    return sorted(out)


# ---------------------------------------------------------------------------------- prices
def prices(ses):
    cache = SCRATCH / "prices.pkl"
    if cache.exists():
        return pickle.loads(cache.read_bytes())
    t = pd.read_parquet(SHARP / "tickers.parquet")
    t = t[(t.table == "stocks") & t.category.fillna("").str.startswith("Domestic Common Stock")]
    t = t.assign(cik=t.secfilings.str.extract(r"CIK=(\d+)")[0]).dropna(subset=["cik"])
    t = t.drop_duplicates("ticker")
    names = t.ticker.to_numpy()
    tab = ds.dataset(str(SHARP / "stocks.parquet")).to_table(
        columns=["ticker", "date", "close", "volume", "closeadj", "closeunadj"],
        filter=(ds.field("date") >= pa.scalar(pd.Timestamp(str(ses[0])).date()))
        & (ds.field("date") <= pa.scalar(pd.Timestamp(str(ses[-1])).date()))
        & ds.field("ticker").isin(list(names)))
    col = pc.index_in(tab.column("ticker"), value_set=pa.array(names)).to_numpy()
    dates = day(tab.column("date").to_numpy())
    row = np.searchsorted(ses, dates)
    ok = (row < len(ses)) & (ses[np.minimum(row, len(ses) - 1)] == dates)
    out = {"tickers": names, "cik": t.cik.astype(np.int64).to_numpy(),
           "group": np.array([GROUP.get(f, "Industry") for f in t.famaindustry])}
    close = tab.column("close").to_numpy(zero_copy_only=False)
    vol = tab.column("volume").to_numpy(zero_copy_only=False)
    for name, v in (("adj", tab.column("closeadj").to_numpy(zero_copy_only=False)),
                    ("raw", tab.column("closeunadj").to_numpy(zero_copy_only=False)),
                    ("dv", close * vol)):
        a = np.full((len(ses), len(names)), np.nan)
        a[row[ok], col[ok]] = v[ok]
        out[name] = a
    cache.write_bytes(pickle.dumps(out, protocol=5))
    return out


def place(x: np.ndarray) -> np.ndarray:
    r = pd.Series(x).rank().to_numpy() - 1
    return r / max(len(x) - 1, 1)


def universe(P, t_of, months):
    """Per decision month: above the line, one share a company, with the places of the traits."""
    adj, raw, dv = P["adj"], P["raw"], P["dv"]
    U = {}
    for m in months:
        t = t_of[m]
        if t < 252:
            continue
        with np.errstate(all="ignore"):
            med = pd.DataFrame(dv[t - 62:t + 1]).median().to_numpy()
        keep = (med > 1e6) & (raw[t] >= 5) & np.isfinite(adj[t - 252]) & np.isfinite(adj[t])
        k = np.flatnonzero(keep)
        df = pd.DataFrame({"col": k, "cik": P["cik"][k], "med": med[k]})
        df = df.sort_values(["med", "col"], ascending=[False, True]).drop_duplicates("cik")
        k = df.col.to_numpy()
        k = np.sort(k)
        a = adj[t - 252:t + 1][:, k]
        with np.errstate(all="ignore"):
            r = a[1:] / a[:-1] - 1
            sd = np.nanstd(r, axis=0, ddof=1)
            traits = {"dv": med[k], "r1": a[-22] / a[0] - 1, "r2": a[-1] / a[-127] - 1,
                      "r3": a[-1] / a[-22] - 1, "sd": sd}
        u = {"col": k, "cik": P["cik"][k], "group": P["group"][k], "sdraw": sd}
        for n, v in traits.items():
            u[n] = place(np.nan_to_num(v, nan=np.nanmedian(v)))
        u["pos"] = {int(c): i for i, c in enumerate(u["cik"])}
        U[m] = u
    return U


# ---------------------------------------------------------------------------------- forms
def forms():
    cache = SCRATCH / "forms.pkl"
    if cache.exists():
        return pd.read_pickle(cache)
    cols = ["logical_transaction_id", "accepted_at", "filing_date", "transaction_date",
            "transaction_code", "acquired_disposed", "shares", "price", "shares_owned_after",
            "derivative_owned_after", "ownership_type", "indirect_ownership_nature",
            "security_title",
            "is_derivative", "conversion_or_exercise_price", "expiration_date", "footnote_text",
            "insider_cik", "is_director", "is_officer", "issuer_cik", "accession_number",
            "filing_transaction_index", "is_10b5_1"]
    parts = []
    for y in range(2006, 2022):
        x = ds.dataset(str(FORMS / "transactions" / f"knowledge_year={y}"),
                       partitioning="hive").to_table(columns=cols).to_pandas()
        acc = x.accepted_at.dt.tz_convert("America/New_York").dt.tz_localize(None)
        x["acc"] = acc.dt.normalize()
        x["accepted_at"] = acc
        # the footnote is reduced to flags at once
        f = x.footnote_text.fillna("").str.lower()
        said = x.is_10b5_1.astype("boolean").fillna(False)
        x["f_plan"] = f.str.contains(r"10\s*b\s*-?\s*5") | said
        x["f_tax"] = f.str.contains(r"\btax|withh")
        fam = f.str.contains(r"trust|family|spouse|children|partnership|estate plan")
        x["f_family"] = fam & ~f.str.contains(r"charit|foundation|donat")
        x["adopt"] = [adoption(s) if p else () for s, p in zip(f, x.f_plan, strict=True)]
        parts.append(x.drop(columns=["footnote_text", "is_10b5_1"]))
    x = pd.concat(parts, ignore_index=True)
    x = x[x.acc <= pd.Timestamp("2021-12-31")]
    order = ["accepted_at", "accession_number", "filing_transaction_index"]
    x = x.sort_values(order, kind="stable")
    x = x.drop_duplicates("logical_transaction_id", keep="first")
    # officers and directors; joint filings take the first such owner
    joint = x.insider_cik.isna() | (x.insider_cik == "")
    own = ds.dataset(str(FORMS / "owners"), partitioning="hive").to_table(
        columns=["accession_number", "reporting_owner_index", "reporting_owner_cik",
                 "is_director", "is_officer"],
        filter=ds.field("accession_number").isin(list(x.accession_number[joint].unique()))).to_pandas()
    own = own[own.is_director.fillna(False) | own.is_officer.fillna(False)]
    own = own.sort_values("reporting_owner_index").drop_duplicates("accession_number")
    first = dict(zip(own.accession_number, own.reporting_owner_cik, strict=True))
    x.loc[joint, "insider_cik"] = x.accession_number[joint].map(first)
    od = x.is_director.fillna(False) | x.is_officer.fillna(False)
    x = x[(joint & x.insider_cik.notna()) | (~joint & od)]
    td = pd.to_datetime(x.transaction_date, errors="coerce")
    fd = pd.to_datetime(x.filing_date)
    good = td.notna() & (td >= pd.Timestamp("1995-01-01")) & (td <= fd)
    x = x[good].copy()
    x["td"] = td[good]
    # CHOICE: business days are weekdays, from trade day to filing day
    x["lag"] = np.busday_count(day(x.td), day(fd[good]))
    x["cik"] = pd.to_numeric(x.issuer_cik, errors="coerce")
    x = x.dropna(subset=["cik", "insider_cik"])
    x["cik"] = x.cik.astype(np.int64)
    x["pk"] = x.groupby(["cik", "insider_cik"], sort=False).ngroup()
    x["exp"] = pd.to_datetime(x.expiration_date, errors="coerce")
    x = x.drop(columns=["logical_transaction_id", "accepted_at", "filing_date", "transaction_date",
                        "issuer_cik", "expiration_date"]).reset_index(drop=True)
    x.to_pickle(cache)
    return x


MONTH = (r"(?:jan(?:uary|\.)?|feb(?:ruary|\.)?|mar(?:ch|\.)?|apr(?:il|\.)?|may|june?\.?|july?\.?|"
         r"aug(?:ust|\.)?|sep(?:tember|t\.?|\.)?|oct(?:ober|\.)?|nov(?:ember|\.)?|dec(?:ember|\.)?)")
DATE = rf"(\b{MONTH}\s*\d{{1,2}}(?:st|nd|rd|th)?\s*,?\s*\d{{4}}|\b\d{{1,2}}/\d{{1,2}}/\d{{2,4}})"
AFTER = re.compile(r"(?:adopt|enter|establish|dated).{0,80}?" + DATE)
BEFORE = re.compile(DATE + r".{0,60}?(?:adopted|entered into)")


def adoption(text: str) -> tuple:
    """CHOICE: any full date standing shortly after (or before) adopt/enter/establish/dated."""
    out = []
    for hit in AFTER.findall(text) + BEFORE.findall(text):
        s = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", hit).replace("sept", "sep").replace(".", " ")
        d = pd.to_datetime(s, errors="coerce")
        if pd.notna(d):
            out.append(np.datetime64(d, "D"))
    return tuple(out)


# ---------------------------------------------------------------------------------- signs
def signs(x, ses, t_of, U, P):
    months = sorted(m for m in t_of if m >= mi(2006, 1))
    tdays = ses[[t_of[m] for m in months]]

    def month_of(dates):
        i = np.searchsorted(tdays, day(dates))
        return np.where(i < len(months), months[0] + i, 10**9)

    x = x.assign(acc=day(x.acc))
    x["fm"] = month_of(x.acc)
    x["tym"] = x.td.dt.year * 12 + x.td.dt.month - 1
    tval = {m: ses[t_of[m]] for m in months}
    acc_all, td_all = day(x.acc), day(x.td)
    S = {s: defaultdict(set) for s in SIGNS}
    cases = {s: [] for s in SIGNS}          # (month, cik, pk) for the hand checks

    def add(name, m, cik, pk=-1):
        S[name][int(m)].add(int(cik))
        cases[name].append((int(m), int(cik), int(pk)))

    window = (x.lag >= 0) & (x.lag <= 10)
    nd = ~x.is_derivative.fillna(False).astype(bool)
    trade = x[window & nd & x.transaction_code.isin(["P", "S"])]
    # habit: per person-company and trade month, the first day each kind of trade was on file
    hist = {}
    for code in ("P", "S"):
        g = trade[trade.transaction_code == code].groupby(["pk", "tym"]).acc.min()
        hist[code] = {k: np.datetime64(v, "D") for k, v in g.items()}

    def on_file(code, pk, ym, when):
        return any((d := hist[c].get((pk, ym))) is not None and d <= when for c in code)

    def habit(code, pk, ym, n, when):
        return all(on_file(code, pk, ym - 12 * k, when) for k in range(1, n + 1))

    # holdings: every non-derivative line with a count
    hx = x[nd & x.shares_owned_after.notna()].copy()
    title = hx.security_title.fillna("").str.lower().str.strip()
    nature = hx.indirect_ownership_nature.fillna("").str.lower().str.strip()
    hx["pot"] = title + "|" + hx.ownership_type.fillna("") + "|" + nature
    hx = hx.sort_values(["pk", "td", "acc", "filing_transaction_index"], kind="stable")
    want = set(trade.pk[trade.transaction_code == "S"])
    hx = hx[hx.pk.isin(want)]
    H = {k: (day(g.acc), g.pot.to_numpy(), g.shares_owned_after.to_numpy())
         for k, g in hx.groupby("pk", sort=False)}

    def holding(pk, when):
        if pk not in H:
            return None
        acc, pot, held = H[pk]
        last = {p: h for a, p, h in zip(acc, pot, held, strict=True) if a <= when}
        return sum(last.values()) if last else None

    # exercises by person-company
    isex = x.transaction_code.isin(["M", "X"])
    E = {k: (day(g.td), day(g.acc)) for k, g in x[isex].groupby("pk", sort=False)}

    def after_exercise(pk, d, when):
        if pk not in E:
            return False
        ed, ea = E[pk]
        gap = (d - ed).astype(int)
        return bool(np.any((gap >= 0) & (gap <= 10) & (ea <= when)))

    # ---- price on the trade day, of the company's most traded share that day
    by_cik = defaultdict(list)
    for j, c in enumerate(P["cik"]):
        by_cik[int(c)].append(j)
    raw, dv = P["raw"], P["dv"]

    def price_at(cik, d):
        i = np.searchsorted(ses, d, side="right") - 1
        cols = [j for j in by_cik.get(cik, []) if i >= 0 and np.isfinite(raw[i, j])]
        if not cols:
            return np.nan
        return raw[i, max(cols, key=lambda j: np.nan_to_num(dv[i, j]))]

    # ---- buy
    b = trade[(trade.transaction_code == "P") & ~trade.f_plan & (trade.price > 0)
              & (trade.shares > 0) & (trade.fm < 10**9) & trade.cik.isin(by_cik)]
    ref = np.array([price_at(c, d) for c, d in zip(b.cik.to_numpy(), day(b.td), strict=True)])
    b = b[(np.abs(b.price.to_numpy() / ref - 1) <= 0.2)]
    free = [not habit(("P", "S"), pk, ym, 3, tval[m])
            for pk, ym, m in zip(b.pk, b.tym, b.fm, strict=True)]
    b = b[np.array(free, bool)]
    g = b.assign(v=b.shares * b.price).groupby(["fm", "cik", "pk"]).v.sum()
    for (m, c, pk), v in g.items():
        if v >= 1e4:
            add("buy", m, c, pk)

    # ---- free sale
    s = trade[(trade.transaction_code == "S") & ~trade.f_plan & ~trade.f_tax & (trade.price > 0)
              & (trade.shares > 0) & (trade.fm < 10**9) & trade.cik.isin(by_cik)]
    ok = [not habit(("P", "S"), pk, ym, 3, tval[m]) and not after_exercise(pk, d, tval[m])
          for pk, ym, m, d in zip(s.pk, s.tym, s.fm, day(s.td), strict=True)]
    s = s[np.array(ok, bool)]
    g = s.assign(v=s.shares * s.price).groupby(["fm", "cik", "pk"])[["v", "shares"]].sum()
    for (m, c, pk), r in g.iterrows():
        if r.v >= 1e5:
            h = holding(pk, tval[m])
            if h is not None and r.shares >= 0.2 * (r.shares + h):
                add("free_sale", m, c, pk)

    # ---- kept and sold_early
    ex = x[window & x.is_derivative.fillna(False).astype(bool) & isex
           & (x.conversion_or_exercise_price > 0) & (x.shares > 0) & x.exp.notna()]
    ex = ex.assign(life=(ex.exp - ex.td).dt.days, v=ex.shares * ex.conversion_or_exercise_price)
    dis = x[nd & x.transaction_code.isin(["S", "F", "D", "G"]) & (x.acquired_disposed == "D")]
    D = {k: (day(g.td), day(g.acc)) for k, g in dis.groupby("pk", sort=False)}
    sx = trade[(trade.transaction_code == "S") & ~trade.f_plan]
    SX = {k: (day(g.td), day(g.acc), g.shares.to_numpy()) for k, g in sx.groupby("pk", sort=False)}
    for name, life in (("kept", 365), ("sold_early", 6 * 365.25)):
        g = ex[ex.life > life].groupby(["pk", "cik", "td"]).agg(v=("v", "sum"), n=("shares", "sum"),
                                                               acc=("acc", "max"))
        for (pk, c, d), r in g[g.v >= 1e4].iterrows():
            d = np.datetime64(d, "D")
            known = max(d + 14, np.datetime64(r.acc, "D"))
            m = int(month_of([known])[0])
            if m >= 10**9:
                continue
            when = tval[m]
            if name == "kept":
                if pk in D:
                    dd, da = D[pk]
                    gap = (dd - d).astype(int)
                    if np.any((gap >= 0) & (gap <= 10) & (da <= when)):
                        continue
            else:
                if pk not in SX:
                    continue
                sd_, sa, sn = SX[pk]
                gap = (sd_ - d).astype(int)
                sold = np.nansum(sn[(gap >= 0) & (gap <= 10) & (sa <= when)])
                if sold < 0.9 * r.n:
                    continue
            add(name, m, c, pk)

    # ---- gift
    gf = x[nd & (x.transaction_code == "G") & (x.acquired_disposed == "D") & ~x.f_family
           & (x.lag >= 3) & (x.lag <= 60) & (x.shares > 0) & (x.fm < 10**9)]
    g = gf.groupby(["fm", "cik", "pk"]).shares.sum()
    for (m, c, pk), n in g.items():
        u = U.get(m)
        if u is not None and c in u["pos"] and n * raw[t_of[m], u["col"][u["pos"][c]]] >= 1e5:
            add("gift", m, c, pk)

    # ---- short plan
    sp = trade[(trade.transaction_code == "S") & trade.f_plan & (trade.fm < 10**9)]
    for m, c, pk, d, ad in zip(sp.fm, sp.cik, sp.pk, day(sp.td), sp.adopt, strict=True):
        if any(0 <= int((d - a).astype(int)) <= 59 for a in ad):
            add("short_plan", m, c, pk)

    # ---- the habit, silent and its control, silent buyer
    allacc = {k: np.sort(day(g)) for k, g in x.groupby("pk", sort=False).acc}
    pkcik = dict(zip(x.pk, x.cik, strict=True))
    for code, name in (("S", "silent"), ("P", "silent_buyer")):
        keys = hist[code]
        cand = [(pk, ym + 12) for (pk, ym) in keys if (pk, ym - 12) in keys]
        for pk, ym in cand:          # ym: the calendar month before t, this year
            m = ym + 1
            if m not in tval or m < mi(2008, 1):
                continue
            when = tval[m]
            if not habit((code,), pk, ym, 2, when):
                continue
            if on_file((code,), pk, ym, when):
                if name == "silent":
                    add("control", m, pkcik[pk], pk)
                continue
            # a form of his after the tenth of the month after last year's trade
            nm = ym - 12 + 1
            tenth = np.datetime64(f"{nm // 12}-{nm % 12 + 1:02d}-10")
            a = allacc[pk]
            i = np.searchsorted(a, tenth, side="right")
            if i >= len(a) or a[i] > when:
                continue
            if name == "silent":
                h = holding(pk, when)
                if h is None or h <= 0:
                    continue
            add(name, m, pkcik[pk], pk)

    # ---- quiet (company)
    anyf = x[x.fm < 10**9].groupby("fm").cik.agg(set).to_dict()
    ps = x[x.transaction_code.isin(["P", "S"]) & nd & (x.fm < 10**9)]
    ps = ps.groupby("fm").cik.agg(set).to_dict()
    for m in months:
        if m < mi(2008, 1):
            continue
        some = set().union(*[anyf.get(m - k, set()) for k in range(12)])
        traded = set().union(*[ps.get(m - k, set()) for k in range(6)])
        for c in some - traded:
            add("quiet", m, c)
    del acc_all, td_all
    return S, cases


# ---------------------------------------------------------------------------------- returns
def forward(P, ses, s4_of, learn):
    """Holding-month returns, formed for learning months only."""
    a = pd.read_parquet(SHARP / "actions.parquet", columns=["date", "action", "ticker"])
    a = a[a.action.isin(["bankruptcyliquidation", "regulatorydelisting", "voluntarydelisting",
                         "acquisitionby", "mergerto", "acquisitioncash", "acquisitionstock",
                         "acquisitionelectcash", "acquisitionelectstock"])]
    why = {k: (day(g.date), g.action.to_numpy()) for k, g in a.groupby("ticker")}
    out = {}
    for h in learn:
        i, j = s4_of[h], s4_of[h + 1]
        w = P["adj"][i:j + 1]
        here = np.isfinite(w)
        start, end = w[0], w[-1]
        r = end / start - 1
        for c in np.flatnonzero(np.isfinite(start) & ~np.isfinite(end)):
            k = np.flatnonzero(here[:, c])[-1]
            last, d = w[k, c], ses[i + k]
            r[c] = last / start[c] - 1
            dd, act = why.get(P["tickers"][c], (day([]), np.array([])))
            gap = (dd - d).astype(int) if len(dd) else np.array([], int)
            got = set(act[(gap >= -10) & (gap <= 30)])
            if "bankruptcyliquidation" in got:
                r[c] = -1.0
            elif "regulatorydelisting" in got:
                r[c] = last * 0.45 / start[c] - 1
            elif not got and last / start[c] <= 0.5:
                r[c] = last * 0.70 / start[c] - 1
        out[h] = r
    return out


# ---------------------------------------------------------------------------------- matching
def like(u, who, pool, loose):
    """For each index in `who`, the 20 nearest of the same group among `pool` (bool array)."""
    cols = ["dv", "sd"] if loose else ["dv", "r1", "r2", "r3", "sd"]
    X = np.column_stack([u[c] * (2 if c == "dv" else 1) for c in cols])
    out = {}
    for g in np.unique(u["group"][who]) if len(who) else []:
        cand = np.flatnonzero(pool & (u["group"] == g))
        mine = who[u["group"][who] == g]
        if not len(cand):
            continue
        d = ((X[mine][:, None, :] - X[cand][None, :, :]) ** 2).sum(-1)
        n = min(20, len(cand))
        near = np.argpartition(d, n - 1, axis=1)[:, :n]
        for i, row in zip(mine, near, strict=True):
            out[int(i)] = cand[row]
    return out


def excess(u, r, i, peers):
    own = r[u["col"][i]]
    pr = r[u["col"][peers]]
    pr = pr[np.isfinite(pr)]
    return own - pr.mean() if np.isfinite(own) and len(pr) else np.nan


def stat(series: dict, sign=1):
    """Points a year and its error, neighbours of one and two months weighted 2/3 and 1/3."""
    m = np.array(sorted(series))
    v = np.array([series[k] for k in m])
    e = dict(zip(m, v - v.mean(), strict=True))
    s = sum(x * x for x in e.values())
    for lag, wt in ((1, 2 / 3), (2, 1 / 3)):
        s += 2 * wt * sum(e[k] * e[k - lag] for k in e if k - lag in e)
    return 1200 * sign * v.mean(), 1200 * np.sqrt(s) / len(v), len(v)


def single(name, S, U, R, learn):
    tr = {}
    series, sizes = {}, []
    for h in learn:
        tranches = []
        for m in (h, h - 1, h - 2):
            if m not in tr:
                u = U[m]
                who = np.array(sorted(u["pos"][c] for c in S[name][m] if c in u["pos"]), int)
                shown = S[name][m] | S[name].get(m - 1, set()) | S[name].get(m - 2, set())
                pool = np.array([int(c) not in shown for c in u["cik"]])
                tr[m] = (who, like(u, who, pool, False))
            who, peers = tr[m]
            x = [excess(U[m], R[h], i, peers[i]) for i in who if i in peers]
            x = [v for v in x if np.isfinite(v)]
            if len(x) >= 5:
                tranches.append(np.mean(x))
                sizes.append(len(x))
        if tranches:
            series[h] = float(np.mean(tranches))
    return series, float(np.median(sizes)) if sizes else 0


def score(S, U, m):
    u = U[m]
    sc = np.zeros(len(u["cik"]))
    for name in NINE:
        shown = S[name].get(m, set()) | S[name].get(m - 1, set()) | S[name].get(m - 2, set())
        sc += SIGNS[name] * np.array([int(c) in shown for c in u["cik"]])
    return sc


def price_book(u, sc):
    """Same counts and weights as the signs' book, ordered by place of past year less last month."""
    order = np.lexsort((u["cik"], -(u["r1"] - u["r3"])))
    out = np.zeros(len(sc))
    up = np.sort(sc[sc > 0])[::-1]
    down = np.sort(sc[sc < 0])          # most negative first
    out[order[:len(up)]] = up
    out[order[::-1][:len(down)]] = down
    return out


def book(U, R, learn, scores, loose):
    bought, sold, both = {}, {}, {}
    for h in learn:
        u, sc = U[h], scores[h]
        who = np.flatnonzero(sc != 0)
        peers = like(u, who, sc == 0, loose)
        side = {}
        for sgn in (1, -1):
            idx = [i for i in who if np.sign(sc[i]) == sgn and i in peers]
            x = np.array([excess(u, R[h], i, peers[i]) for i in idx])
            w = np.abs(sc[idx])
            ok = np.isfinite(x)
            side[sgn] = float((w[ok] * x[ok]).sum() / w[ok].sum())
        bought[h], sold[h], both[h] = side[1], -side[-1], side[1] - side[-1]
    return {"bought": bought, "sold": sold, "both": both}


def freed(both, U, R, learn):
    a, b = [], []
    for h in learn:
        u = U[h]
        r = R[h][u["col"]]
        ok = np.isfinite(r) & np.isfinite(u["sdraw"])
        r, sd = r[ok], u["sdraw"][ok]
        o = np.argsort(sd, kind="stable")
        n = len(o) // 5
        a.append(r.mean())
        b.append(r[o[-n:]].mean() - r[o[:n]].mean())
    y = np.array([both[h] for h in learn])
    X = np.column_stack([np.ones(len(learn)), a, b])
    coef = np.linalg.lstsq(X, y, rcond=None)[0]
    left = {h: y[k] - coef[1] * a[k] - coef[2] * b[k] for k, h in enumerate(learn)}
    return stat(left), coef[1:]


def main():
    SCRATCH.mkdir(parents=True, exist_ok=True)
    ses, t_of, s4_of = calendar()
    learn = learning_months()
    print("sessions", ses[0], ses[-1], len(ses), "learning months", len(learn))
    P = prices(ses)
    print("shares", len(P["tickers"]))
    U = universe(P, t_of, range(mi(2007, 6), mi(2021, 12) + 1))
    mid = mi(2015, 6)
    sizes = [len(u["cik"]) for m, u in U.items() if m >= mi(2009, 1)]
    print("above line, median month", int(np.median(sizes)))
    x = forms()
    print("lines", len(x), "persons-at-companies", x.pk.nunique())
    S, cases = signs(x, ses, t_of, U, P)
    (SCRATCH / "signs.pkl").write_bytes(pickle.dumps(({k: dict(v) for k, v in S.items()}, cases)))
    span = range(mi(2009, 1), mi(2021, 12) + 1)
    print("\nCASES above the line 2009-2021: company-months, person-company-months")
    for s in SIGNS:
        n = sum(len(S[s].get(m, set()) & set(U[m]["pos"])) for m in span)
        p = len({(m, c, pk) for m, c, pk in cases[s] if m in span and c in U[m]["pos"]})
        print(f"  {s:13s} {n:8d} {p:8d}")
    R = forward(P, ses, s4_of, learn)
    print("\nSINGLE signs, points a year in the sign's direction (error), months, median tranche")
    for s in SIGNS:
        series, size = single(s, S, U, R, learn)
        v, e, n = stat(series, SIGNS[s])
        print(f"  {s:13s} {v:7.2f} ({e:.2f})  n={n}  tranche={size:.0f}")
    scores = {m: score(S, U, m) for m in U if m >= mi(2009, 1)}
    order = sorted(scores)
    nb = [int((scores[m] > 0).sum()) for m in order]
    ns = [int((scores[m] < 0).sum()) for m in order]
    mm = learn[len(learn) // 2]
    for label, m in (("middle learning month", mm), ("June 2015", mid)):
        print(f"\nJOINT companies bought / sold, {label}:",
              int((scores[m] > 0).sum()), int((scores[m] < 0).sum()))
    print("JOINT companies bought / sold, median month 2009-2021:", np.median(nb), np.median(ns))
    pb = {m: price_book(U[m], scores[m]) for m in scores}
    books = (("joint", scores, False), ("price book", pb, True), ("joint loose", scores, True))
    for label, sc, loose in books:
        res = book(U, R, learn, sc, loose)
        print(f"\n{label}")
        for k, series in res.items():
            v, e, n = stat(series)
            print(f"  {k:7s} {v:7.2f} ({e:.2f})  n={n}")
        if label == "joint":
            (v, e, n), coef = freed(res["both"], U, R, learn)
            print(f"  freed {v:7.2f} ({e:.2f})  shares: market {coef[0]:+.3f}, wild {coef[1]:+.3f}")


if __name__ == "__main__":
    main()
