# ruff: noqa: E501, B905
"""cross_asset-r08: shares held for the one day on which their dividend is paid out.

    python pay_day.py trial             signs scrambled by day: chance that the rules pass a true gain; no signed mean of the data is printed
    python pay_day.py run <commit>      the look, once; refuses unless plan, settings, program and tests equal the released commit

Output: notes/cross_asset-r08_pay_day.txt and <store>/nl_results/center/cross_asset/pay_day/cases.parquet (never in git).
"""
import glob
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = yaml.safe_load((ROOT / "config/research/ca_pay_day.yaml").read_text())
NOTE = ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r08_pay_day.txt"
FROZEN = ["config/research/ca_pay_day.yaml", "scripts/research/center/cross_asset/pay_day.py", "scripts/research/center/cross_asset/test_pay_day.py",
          "docs/research/center/departments/cross_asset/rounds/cross_asset-r08.md"]
LAST = pd.Timestamp(CFG["days"][1])


# ---------------------------------------------------------------- the rule, on plain tables

def grid(p: pd.DataFrame) -> dict:
    """p: date, sec, ret, price, usd, mark, primary. Sessions x shares; no row is a gap."""
    p = p[p.date <= LAST]
    out = {"ses": pd.DatetimeIndex(np.sort(p.date.unique()))}
    for c in ("ret", "price", "usd", "mark", "primary"):
        out[c] = p.pivot(index="date", columns="sec", values=c).reindex(out["ses"])
    out["secs"] = out["ret"].columns
    out = {k: (v.to_numpy(dtype=float) if isinstance(v, pd.DataFrame) else v) for k, v in out.items()}
    u = pd.DataFrame(out["usd"])
    adv = u.rolling(CFG["adv_sessions"], min_periods=CFG["adv_least"]).mean().shift(2).to_numpy()
    back = lambda a, k: np.vstack([np.full((k, a.shape[1]), np.nan), a[:-k]])  # noqa: E731
    p2, m1, pr2 = back(out["price"], 2), back(out["mark"], 1), back(out["primary"], 2)
    traded = np.isfinite(m1) & ((np.nan_to_num(m1).astype(int) & CFG["no_volume_bit"]) == 0)
    out.update(adv=adv, p2=p2, traded=traded, ok=(adv >= CFG["usd_min"]) & (p2 >= CFG["price_min"]) & (pr2 == 1) & traded)
    return out


def dividends(g: dict, a: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """a: sec, ex, pay (may be missing), rate, special (bool). Positions of ex and pay session; the count of what falls out."""
    ses, col = g["ses"], pd.Series(np.arange(len(g["secs"])), index=g["secs"])
    n = {"rows of the feed": len(a)}
    a = a.drop_duplicates(["sec", "ex", "pay", "rate"])
    n["same row twice"] = n["rows of the feed"] - len(a)
    a = a[a.sec.isin(col.index)].assign(j=lambda x: x.sec.map(col).astype(int))
    a["e"] = ses.searchsorted(a.ex)
    pay = a.pay.fillna(ses[0])
    late = np.busday_count(np.datetime64(ses[-1], "D"), pay.to_numpy().astype("datetime64[D]"))     # beyond the last session: weekdays, dates only
    a["d"] = np.where(a.pay.isna(), -1, np.where(pay > ses[-1], len(ses) - 1 + np.maximum(late, 1), ses.searchsorted(pay)))
    a = a[(a.e >= 1) & (a.e < len(ses))]
    a["yex"] = a.rate / g["price"][a.e - 1, a.j]
    return a.sort_values(["j", "e", "d"]), n


def cuts(g: dict, a: pd.DataFrame) -> dict:
    """The cut for a quarter: quantile of the yields of regular dividends with an ex-day in the quarter before."""
    r = a[~a.special & (a.yex > 0) & (a.yex <= CFG["yield_max"])]
    r = r[g["ok"][r.e, r.j]]
    q = pd.PeriodIndex(g["ses"][r.e], freq="Q")
    c = r.groupby(q).yex.quantile(CFG["yield_top"])
    return {k + 1: v for k, v in c.items()}


def like(g: dict, a: pd.DataFrame, cut: dict) -> np.ndarray:
    """Shares of the same kind that neither pay within three sessions nor go ex on the day."""
    ses, t, k = g["ses"], len(g["ses"]), CFG["clear"]
    y, known = np.full(g["ok"].shape, np.nan), np.zeros(g["ok"].shape, bool)
    for r in a[~a.special].itertuples():        # later rows overwrite: the last ex-day before the day decides
        end = ses.searchsorted(ses[r.e] + pd.Timedelta(days=CFG["like_age_days"]), side="right")
        y[r.e + 1:end, r.j] = r.rate
        known[r.e + 1:end, r.j] = r.d >= 0
    pay = np.zeros(g["ok"].shape, bool)
    for r in a[a.d >= 0].itertuples():
        pay[max(0, r.d - k):min(t, r.d + k + 1), r.j] = True
    ex = np.zeros(g["ok"].shape, bool)
    ex[a.e, a.j] = True
    lim = np.array([cut.get(x, np.nan) for x in pd.PeriodIndex(ses, freq="Q")])[:, None]
    with np.errstate(invalid="ignore"):
        rel = y / g["p2"]
        return g["ok"] & known & ~pay & ~ex & (rel >= lim) & (rel <= CFG["yield_max"]) & np.isfinite(g["ret"])


def cases(g: dict, a: pd.DataFrame, ends: pd.DataFrame, n: dict) -> pd.DataFrame:
    ses, days = g["ses"], [pd.Timestamp(x) for x in CFG["days"]]
    cut = cuts(g, a)
    lk = like(g, a, cut)
    r = np.where(lk, g["ret"], np.nan)
    cnt = lk.sum(1)
    with np.errstate(invalid="ignore", divide="ignore"):
        lm = np.where(cnt >= CFG["like_least"], np.nansum(np.nan_to_num(r), 1) / cnt, np.nan)
    c = a[(a.d >= 0) & (a.d < len(ses))]
    c = c[(ses[c.d] >= days[0]) & (ses[c.d] <= days[1])]
    n["pay days in the years"] = len(c)
    n["of these special dividends"] = int(c.special.sum())
    bad = c[c.special][["j", "d"]].drop_duplicates()
    keep = c[~c.special].groupby(["j", "d"]).agg(rate=("rate", "sum"), e=("e", "max")).reset_index()
    keep = keep.merge(bad.assign(sp=1), on=["j", "d"], how="left")

    def out(mask, why):
        nonlocal keep
        n[why] = int(mask.sum())
        keep = keep[~mask]

    out(keep.sp.notna(), "falls out: special dividend on the same day")
    out(keep.e >= keep.d, "falls out: ex-day not before the pay day")
    keep["y"] = keep.rate / g["p2"][keep.d, keep.j]
    out(~g["ok"][keep.d, keep.j], "falls out: price, dollars, second line of a company or no trade on the day of the purchase")
    out(keep.y > CFG["yield_max"], "falls out: yield above ten per cent")
    q = pd.PeriodIndex(ses[keep.d], freq="Q")
    out(pd.Series([cut.get(x, np.nan) for x in q], index=keep.index).isna(), "falls out: no cut from the quarter before")
    lim = np.array([cut[x] for x in pd.PeriodIndex(ses[keep.d], freq="Q")])
    n["other four fifths"] = int((keep.y < lim).sum())
    keep = keep[keep.y >= lim]
    ex = np.zeros(g["ok"].shape, bool)
    ex[a.e, a.j] = True
    out(pd.Series(ex[keep.d, keep.j], index=keep.index), "falls out: next ex-day on the pay day")
    out(pd.Series(np.isnan(lm[keep.d]), index=keep.index), "falls out: fewer than ten like shares")
    keep["ret"] = g["ret"][keep.d, keep.j]
    end = ends.set_index("sec").reindex(g["secs"][keep.j])
    gone = keep.ret.isna().to_numpy() & (pd.DatetimeIndex(end.book) == ses[keep.d])
    keep.loc[gone, "ret"] = end.value.to_numpy()[gone]
    n["ended on the pay day, booked by its reason"] = int(gone.sum())
    out(keep.ret.isna(), "falls out: no price on the pay day")
    keep["day"], keep["sec"] = ses[keep.d], g["secs"][keep.j]
    keep["n_like"], keep["lead"] = cnt[keep.d], keep.ret - lm[keep.d]
    co = CFG["cost"]
    keep["cost"] = np.maximum(co["floor"], co["base"] + co["root"] * np.sqrt(CFG["place_usd"] / g["adv"][keep.d, keep.j] * 100)) / 1e4
    keep = keep.sort_values(["d", "y", "sec"], ascending=[True, False, True])
    keep["rank"] = keep.groupby("d").cumcount() + 1
    # windows beside: same share, neither pay day within three sessions nor ex-day within one
    pays = {j: np.array(x.d[x.d >= 0]) for j, x in a.groupby("j")}
    exs = {j: np.array(x.e) for j, x in a.groupby("j")}

    def other(d, j, clear):
        if not 0 <= d < len(ses) or not np.isfinite(g["ret"][d, j]) or np.isnan(lm[d]) or not g["traded"][d, j]:
            return np.nan
        if clear and (np.abs(pays[j] - d).min() <= CFG["clear"] or np.abs(exs[j] - d).min() <= 1):
            return np.nan
        if lk[d, j]:                # the share is no yardstick for itself
            return (g["ret"][d, j] - lm[d]) * cnt[d] / (cnt[d] - 1)
        return g["ret"][d, j] - lm[d]

    for k in CFG["beside"]:
        keep[f"b{k}"] = [other(d + k, j, True) for d, j in zip(keep.d, keep.j)]
    for k in (1, 2, 3):
        keep[f"after{k}"] = [other(d + k, j, False) for d, j in zip(keep.d, keep.j)]
    return keep.reset_index(drop=True)


# ---------------------------------------------------------------- figures

def cases_equal(x: np.ndarray, day: np.ndarray) -> tuple[float, float]:
    x = np.asarray(x, float)
    s = pd.Series(x - x.mean()).groupby(np.asarray(day)).sum()
    return x.mean(), np.sqrt((s ** 2).sum()) / len(x)


def days_equal(x: np.ndarray, day: np.ndarray) -> tuple[float, float]:
    m = pd.Series(np.asarray(x, float)).groupby(np.asarray(day)).mean()
    return m.mean(), m.std(ddof=1) / np.sqrt(len(m))


def judge(c: pd.DataFrame) -> tuple[dict, dict]:
    """The head's conditions; c: the rule's own cases with lead, cost, day, b-10, b10."""
    d, f = CFG["drop"], {}
    net = c.lead - c.cost
    calm = ~c.day.between(*[pd.Timestamp(x) for x in CFG["special_calm"]])
    for name, m in (("all", calm | True), ("calm", calm), ("2021", c.day.dt.year == 2021)):
        f[name] = {"cases": cases_equal(net[m], c.day[m]), "days": days_equal(net[m], c.day[m]), "n": int(m.sum())}
    f["beside"] = {}
    for k in CFG["beside"]:         # each window against the pay day of the same cases
        b = c.dropna(subset=[f"b{k}"])
        f["beside"][k] = {"n": len(b), "lead": b.lead.mean(), "other": b[f"b{k}"].mean(), "error": cases_equal(b.lead - b[f"b{k}"], b.day)[1]}
    s = net.groupby(c.day).sum().sort_values(ascending=False)
    f["best"] = s.head(d["best_days"]).sum() / s.sum() if s.sum() > 0 else np.inf
    t = lambda k: min(f[k][w][0] / f[k][w][1] for w in ("cases", "days"))  # noqa: E731
    rules = {
        "1 lead after cost, t at least 1.645, both ways": t("all") >= d["t"],
        "2 at least 10 bp after cost, cases equal": f["all"]["cases"][0] >= d["net_bp"] / 1e4,
        "3 half of the lead better than ten sessions earlier and later": all(v["lead"] > 0 and v["lead"] - v["other"] >= d["lead_share"] * v["lead"] for v in f["beside"].values()),
        "4 above zero in 2021, both ways": min(f["2021"][w][0] for w in ("cases", "days")) > 0,
        "5 ten best days at most half of the gain": f["best"] <= d["best_share"],
        "6 rule 1 without 15 February to 30 April 2020": t("calm") >= d["t"],
    }
    return f, rules


def even_share(c: pd.DataFrame, worlds: int = 500) -> float:
    """95% point of the part in the ten best days, if the measured mean came evenly on every case and the rest had scrambled signs."""
    net = c.lead - c.cost
    k = pd.factorize(c.day)[0]
    rest, count = np.bincount(k, net - net.mean()), np.bincount(k)
    if net.mean() <= 0:
        return np.nan
    rng = np.random.default_rng(CFG["seed"])
    x = rest * rng.choice([-1, 1], (worlds, len(rest))) + count * net.mean()
    t = x.sum(1)
    part = np.where(t > 0, np.sort(x, 1)[:, -CFG["drop"]["best_days"]:].sum(1) / np.where(t > 0, t, 1), np.inf)
    return float(np.quantile(part, 0.95))


def words(f: dict, rules: dict, even: float = np.nan) -> str:
    m, e = f["all"]["cases"]
    top = (m + 1.645 * e) * 1e4
    low = min(f["all"][w][0] / f["all"][w][1] for w in ("cases", "days"))
    missed = [k[0] for k, v in rules.items() if not v]
    failed = ", ".join(missed)
    goes_on = "plans that reinvest still lift the price on the pay day by more than a trade costs, in the open years. Next is a frozen plan for 2022 to 2026, on the head's order; until then it is no strategy."
    if not missed:
        return "PASS: " + goes_on
    if missed == ["5"] and CFG["even_gain_exception"] and f["best"] <= even:
        return f"PASS BY THE EXCEPTION WRITTEN BEFORE THE LOOK (rule 5 missed, but the ten best days hold {f['best']:.2f} of the gain and an even gain of this size up to {even:.2f}): " + goes_on
    if m <= 0:
        return f"MISS (rules {failed}): no gain after cost is seen on the pay day; up to {max(top, 0):.0f} bp a case after cost is not excluded."
    if low < CFG["drop"]["t"]:
        return f"NOT TOLD APART FROM NOTHING (rules {failed}): {m * 1e4:.0f} bp after cost, up to {top:.0f} not excluded. Dropped; 2022 to 2026 are not opened for it."
    return f"BETWEEN (rules {failed}): a lead of {m * 1e4:.0f} bp after cost was seen and does not meet what was asked. Dropped; 2022 to 2026 are not opened for it."


def account(c: pd.DataFrame, factor: float, ses: pd.DatetimeIndex) -> tuple[pd.Series, pd.Series]:
    r = ((c.ret - factor * c.cost) / CFG["places"]).groupby(c.day).sum().reindex(ses, fill_value=0.0)
    return r, (1 + r).cumprod()


def yearly(v: pd.Series) -> float:
    return v.iloc[-1] ** (365.25 / ((v.index[-1] - v.index[0]).days + 1)) - 1


def largest_loss(v: pd.Series) -> float:
    w = np.r_[1.0, v.to_numpy()]
    return (1 - w / np.maximum.accumulate(w)).max()


# ---------------------------------------------------------------- the store

def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "ext"


def load() -> tuple[dict, pd.DataFrame, pd.DataFrame, dict]:
    st = store()
    li = pd.read_parquet(st / "sharadar/panel/lines.parquet")
    li = li[li.common & ~li.blank_cheque & ~li.unit]
    p = pd.concat([pd.read_parquet(st / f"sharadar/panel/days/{y}.parquet", columns=["date", "sec", "ret", "price", "usd", "mark", "primary"]) for y in (2019, 2020, 2021)])
    p["date"] = pd.to_datetime(p.date)
    p = p[p.sec.isin(li.sec) & (p.date <= LAST)]
    tk = pd.read_parquet(st / "sharadar/clean/tickers.parquet", columns=["table", "ticker", "permaticker"])
    sec = tk[tk.table == "stocks"].drop_duplicates("ticker").set_index("ticker").permaticker
    a = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(str(st / "alpaca_daily/actions/*.parquet")))])
    a = a[a["type"] == "cash_dividends"]
    a = pd.DataFrame({"sec": a.symbol.map(sec), "ex": pd.to_datetime(a.ex_date), "pay": pd.to_datetime(a.payable_date), "rate": pd.to_numeric(a.rate), "special": a.special.astype(str).str.lower() == "true"})
    a = a[a.sec.isin(li.sec) & (a.ex >= "2019-01-02") & (a.ex <= LAST) & (a.rate > 0)].astype({"sec": int})
    ac = pd.read_parquet(st / "sharadar/clean/actions.parquet", columns=["date", "action", "ticker", "value"])
    ac = ac.assign(sec=ac.ticker.map(sec), date=pd.to_datetime(ac.date)).dropna(subset=["sec"])
    ok = confirmed(a, ac[(ac.action == "dividend") & (ac.date >= "2018-12-01") & (ac.date <= "2022-01-31")], ac[ac.action == "split"])
    n = {"dividends unknown to the second vendor near that ex-day (fall out)": int((ok == 0).sum()), "dividends with another amount there, over 3% (fall out)": int((ok == 1).sum())}
    a = a[ok == 2]
    p = p[p.sec.isin(a.sec)]
    en = pd.read_parquet(st / "sharadar/panel/ends.parquet", columns=["sec", "book", "sharadar_reason_v1"]).rename(columns={"sharadar_reason_v1": "value"})
    en["book"] = pd.to_datetime(en.book)
    return grid(p), a, en[en.book <= LAST], n


def confirmed(a: pd.DataFrame, div: pd.DataFrame, split: pd.DataFrame) -> np.ndarray:
    """0 no dividend of the share within three days in the second vendor's list, 1 another amount, 2 the same within 3%.
    His amounts are on today's split basis: undone with the splits after the ex-day (dates and factors, no price)."""
    dv = {k: (x.date.to_numpy(), x.value.to_numpy(float)) for k, x in div.groupby("sec")}
    sp = {k: (x.date.to_numpy(), x.value.to_numpy(float)) for k, x in split.groupby("sec")}
    total = a.drop_duplicates(["sec", "ex", "pay", "rate"]).groupby(["sec", "ex"]).rate.sum()
    out = []
    for s, x, rate in zip(a.sec, a.ex, a.rate):
        d, v = dv.get(s, (np.array([], "datetime64[ns]"), np.array([])))
        v = v[np.abs(d - np.datetime64(x)) <= np.timedelta64(3, "D")]
        if not len(v):
            out.append(0)
            continue
        if s in sp:
            v = v * sp[s][1][sp[s][0] > np.datetime64(x)].prod()
        same = (np.abs(np.r_[v, v.sum()] / rate - 1) <= 0.03).any() or abs(v.sum() / total[(s, x)] - 1) <= 0.03
        out.append(2 if same else 1)
    return np.array(out)


def build() -> tuple[dict, pd.DataFrame, dict]:
    g, a, en, n = load()
    a, m = dividends(g, a)
    n.update(m)
    c = cases(g, a, en, n)
    n["cases, all"], n["cases of the rule (at most ten a day)"] = len(c), int((c["rank"] <= CFG["places"]).sum())
    return g, c, n


def spy(ses: pd.DatetimeIndex) -> pd.Series:
    import pyarrow.compute as pc
    import pyarrow.dataset as ds
    f = (ds.field("ticker") == "SPY") & (ds.field("date") >= pc.scalar(pd.Timestamp("2019-09-01").date())) & (ds.field("date") <= pc.scalar(LAST.date()))
    t = ds.dataset(store() / "sharadar/clean/funds.parquet").to_table(columns=["date", "closeadj"], filter=f).to_pandas()
    return t.assign(date=pd.to_datetime(t.date)).set_index("date").closeadj.sort_index().pct_change().reindex(ses)


def auction(c: pd.DataFrame, g: dict) -> pd.Series:
    """Return from official closing auction to closing auction (S&P 1500 names); NaN where a print is missing."""
    tk = pd.read_parquet(store() / "sharadar/clean/tickers.parquet", columns=["table", "ticker", "permaticker"])
    sec = tk[tk.table == "stocks"].drop_duplicates("ticker").set_index("ticker").permaticker
    parts = []
    for f in glob.glob(str(store() / "alpaca_auctions/raw/*.parquet")):
        t = pd.read_parquet(f, columns=["label", "date", "side", "p", "s", "c"])
        t = t[(t.side == "c") & t.c.isin(["6", "M"]) & (t.date.astype(str) >= "2019-09-01")]
        parts.append(t.assign(sec=t.label.map(sec)))
    t = pd.concat(parts).dropna(subset=["sec"])
    t = t.assign(date=pd.to_datetime(t.date)).sort_values(["c", "s"], ascending=[True, False]).drop_duplicates(["sec", "date"])
    px = t.set_index([t.sec.astype(int), t.date]).p
    now = px.reindex(pd.MultiIndex.from_arrays([c.sec, c.day])).to_numpy()
    was = px.reindex(pd.MultiIndex.from_arrays([c.sec, g["ses"][c.d - 1]])).to_numpy()
    return pd.Series(now / was - 1, index=c.index)


def frozen(commit: str) -> str:
    def git(*a: str) -> bytes:
        return subprocess.run(["git", "-C", str(ROOT), *a], check=True, capture_output=True).stdout
    if len(commit) < 8 or not all(x in "0123456789abcdef" for x in commit):
        raise SystemExit("name the released commit by its number, at least eight places")
    full = git("rev-parse", "--verify", commit + "^{commit}").decode().strip()
    changed = [f for f in FROZEN if git("show", f"{full}:{f}") != (ROOT / f).read_bytes()]
    if changed:
        raise SystemExit(f"not as released in {commit}: {changed}")
    return full


def trial() -> None:
    """Chance that the six rules pass a true gain, on the real cases with signs scrambled by day."""
    _, c, n = build()
    c = c[c["rank"] <= CFG["places"]].copy()
    for k, v in n.items():
        print(f"{v:7d}  {k}")
    print("cases by year", c.groupby(c.day.dt.year).size().to_dict(), "| days", c.day.nunique(), "| with a window earlier, later", c["b-10"].notna().sum(), c["b10"].notna().sum(), "| cost mean", round(c.cost.mean() * 1e4, 1), "bp | like shares, median", c.n_like.median())
    rng = np.random.default_rng(CFG["seed"])
    ud = np.sort(c.day.unique())
    cols = ["lead", "b-10", "b10"]
    mean = {k: c[k].mean() for k in cols}
    for gross in (0, 10, 17.5, 25, 35, 50):
        hit, t1, says = [], [], []
        for _ in range(500):
            z = c.copy()
            for k in cols:
                z[k] = (c[k] - mean[k]) * c.day.map(pd.Series(rng.choice([-1, 1], len(ud)), index=ud)) + (gross / 1e4 if k == "lead" else 0)
            f, r = judge(z)
            says.append(words(f, r, even_share(z, 200)).split(" (")[0].split(":")[0])
            hit.append(list(r.values()))
            t1.append(all(r.values()))
        h = np.array(hit).mean(0)
        print(f"true gain {gross:4} bp before cost: all six rules {100 * np.mean(t1):5.1f} of 100; each alone " + " ".join(f"{100 * x:.0f}" for x in h), "| words", (pd.Series(says).value_counts(normalize=True) * 100).round(0).astype(int).to_dict())
    f, _ = judge(c.assign(**{k: (c[k] - mean[k]) * c.day.map(pd.Series(rng.choice([-1, 1], len(ud)), index=ud)) for k in cols}))
    print("error of the mean, bp: cases equal", round(f["all"]["cases"][1] * 1e4, 1), "days equal", round(f["all"]["days"][1] * 1e4, 1), "| calm", round(f["calm"]["cases"][1] * 1e4, 1), round(f["calm"]["days"][1] * 1e4, 1), "| 2021", round(f["2021"]["cases"][1] * 1e4, 1))


def line(name: str, x: pd.Series, day: pd.Series) -> str:
    if len(x) < 2:
        return f"  {name}: n {len(x)}"
    (a, b), (e, h) = cases_equal(x, day), days_equal(x, day)
    return f"  {name}: n {len(x)}; cases equal {a * 1e4:.1f} bp (error {b * 1e4:.1f}, t {a / b:.2f}); days equal {e * 1e4:.1f} ({h * 1e4:.1f}, {e / h:.2f})"


def run(commit: str) -> None:
    out = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/cross_asset/pay_day"
    if NOTE.exists() or (out / "cases.parquet").exists():
        raise SystemExit("the look was made; there is no second run")
    full = frozen(commit)
    g, whole, n = build()
    c = whole[whole["rank"] <= CFG["places"]].reset_index(drop=True)
    f, rules = judge(c)
    net = c.lead - c.cost
    even = even_share(c)
    w = [f"cross_asset-r08, the pay day, {CFG['days'][0]} to {CFG['days'][1]}, released commit {full}", "", words(f, rules, even), ""]
    w += [f"{'met   ' if v else 'MISSED'} {k}" for k, v in rules.items()]
    lo, hi = (f["all"]["cases"][0] + s * 1.645 * f["all"]["cases"][1] for s in (-1, 1))
    w += ["", f"range 5 to 95%, cases equal, after cost: {lo * 1e4:.1f} to {hi * 1e4:.1f} bp; smallest effect seen 80 times in 100: {2.49 * max(f['all']['cases'][1], f['all']['days'][1]) * 1e4:.0f} bp after cost",
          line("lead before cost", c.lead, c.day), line("lead after cost", net, c.day), line("after twice the cost", c.lead - 2 * c.cost, c.day)]
    calm = ~c.day.between(*[pd.Timestamp(x) for x in CFG["special_calm"]])
    w += [line("after cost without spring 2020", net[calm], c.day[calm]), line("spring 2020 alone", net[~calm], c.day[~calm])]
    w += [line(f"after cost {y}", net[c.day.dt.year == y], c.day[c.day.dt.year == y]) for y in (2019, 2020, 2021)]
    w += [""] + [f"ten sessions {'earlier' if k < 0 else 'later'}, {b['n']} cases, before cost: {b['other'] * 1e4:.1f} bp against {b['lead'] * 1e4:.1f} on their pay day (error of the difference {b['error'] * 1e4:.1f})" for k, b in f["beside"].items()]
    w += [f"ten best days: {f['best']:.2f} of the gain; an even gain of this size up to {even:.2f} (95 in 100 worlds)"]
    w += [line(f"session {k} after the pay day", c[f"after{k}"].dropna(), c.day[c[f"after{k}"].notna()]) for k in (1, 2, 3)]
    w += ["", "shown, decides nothing"]
    w += [line("all cases, not only ten a day, after cost", whole.lead - whole.cost, whole.day)]
    w += [f"  middle case {net.median() * 1e4:.1f} bp, above zero {100 * (net > 0).mean():.0f} of 100, worst {net.min():.3f}, best {net.max():.3f}"]
    first = pd.Series(np.arange(len(g["ses"])), index=g["ses"]).groupby(g["ses"].to_period("M")).agg(["min", "max"])
    mm = first.reindex(c.day.dt.to_period("M"))
    edge = (c.d.to_numpy() - mm["min"].to_numpy() <= 1) | (mm["max"].to_numpy() - c.d.to_numpy() <= 1)
    mid = c.day.dt.day.between(14, 16).to_numpy()
    w += [line(k, net[m], c.day[m]) for k, m in (("first and last two sessions of a month", edge), ("14th to 16th", mid & ~edge), ("other days", ~edge & ~mid))]
    if net[~edge & ~mid].mean() <= 0 and words(f, rules, even).startswith("PASS"):
        w[2] += " BUT NOTHING IS LEFT ON THE OTHER DAYS: it is called an effect of the month's edge and the 15th."
    auc = auction(c, g)
    ok = auc.notna() & ((auc - c.ret).abs() < 0.05)
    w += [f"  cases with both official auction prints: {int(ok.sum())} (set aside for a gap over 5%: {int((auc.notna() & ~ok).sum())}); lead before cost by the table {c.lead[ok].mean() * 1e4:.1f}, by the auctions {(c.lead + auc - c.ret)[ok].mean() * 1e4:.1f} bp; gap a case, middle of the size {(auc - c.ret)[ok].abs().median() * 1e4:.1f} bp"]
    ses = g["ses"][(g["ses"] >= CFG["days"][0])]
    s = (1 + spy(ses).fillna(0)).cumprod()
    w += ["", f"account of ten places, fully paid, the market in it, idle money without interest, {len(c)} cases on {c.day.nunique()} of {len(ses)} sessions"]
    for k in (1, 2):
        _, v = account(c, k, ses)
        w += [f"  cost {'once' if k == 1 else 'twice'}: {yearly(v) * 100:.1f}% a year, largest loss {largest_loss(v) * 100:.1f}%; 10,000 become {v.iloc[-1] * 10000:,.0f}"]
    w += [f"  SPY held: {yearly(s) * 100:.1f}% a year, largest loss {largest_loss(s) * 100:.1f}%; 10,000 become {s.iloc[-1] * 10000:,.0f}", "", "what fell out"]
    w += [f"  {v:7d}  {k}" for k, v in n.items()]
    w += ["", *[f"input {x} sha256 {hashlib.sha256((store() / x).read_bytes()).hexdigest()}" for x in ("sharadar/panel/days/2019.parquet", "sharadar/panel/days/2020.parquet", "sharadar/panel/days/2021.parquet", "sharadar/panel/lines.parquet")]]
    out.mkdir(parents=True, exist_ok=True)
    whole.to_parquet(out / "cases.parquet")
    NOTE.write_text("\n".join(w) + "\n")
    print("\n".join(w))


if __name__ == "__main__":
    if sys.argv[1:] == ["trial"]:
        trial()
    elif len(sys.argv) == 3 and sys.argv[1] == "run":
        run(sys.argv[2])
    else:
        raise SystemExit(__doc__)
