# ruff: noqa: E501
"""pf_gates_abroad (LT29) and pf_gates_mix (LT30): exit gates on country indices. Written BEFORE any figure was seen
(26 Dec 2026, fourth pass). Development only: every series is cut at 2021-12-31 on reading.

Rules, frozen from the US work, no refit:
  trend  out while the index is under the mean of its level that day and the nine month ends before (lit.price_under)
  turn   out while the index lost over 252 sessions AND over 21 sessions (check_turn.turn, "turn_out")
Form: one only, quarters decided on sessions 5, 10, 15 and the last of the month; signal through t-1, traded at the close of t;
10 bp per unit moved (20 beside). Out = local cash. Yardstick: the same index held at the rule's own average share, rest in cash.

Data sets, two, fixed before looking:
  L (headline) one national index per country (its earliest in ext/index_daily), local currency, at least 10 years to 2021.
    Price indices get 2.5% a year for dividends (as in ind_trend); total return: ^GDAXI OBX.OL ^NZ50 ^BVSP.
    Cash: BIS policy rate (euro area rate after joining), before that call money from FRED; Hong Kong before 1998, Taiwan and
    Singapore have none in the store: US T-bill. A country starts after its cash rate (12-month mean) was last above 100%.
  J (second set) JKP country markets, total return, dead companies included, US dollars, US T-bill: every country but the US that
    reaches 50 stocks before 2002 and has a median of at least 50; daily moves clipped at 25% (counted).
Evaluation starts 273 sessions after the first return, same days for both rules.

Pooling: country-days weigh equally. Countries fall together, so the unit of evidence is a CALENDAR window of three years (2007-09,
2004-06, 2001-03, ...), all countries in it together; bootstrap over windows, other window starts beside it.
Falls: at least 20% from a high, over once the index is 30% above its low; dated high to low, assigned to the window of the low.
Reading fixed first: (1) a gate cuts losses abroad if the loss saved in falls against the constant share has a window interval above
zero; (2) it earns more than holding less if the gain has one; (3) turn beats trend if the paired difference in gain has one.
Looks: 2 rules x 2 sets, each also by country; then the mix (LT30), one form: equal parts of the gates."""

import sys

import check_turn as ct
import lib
import lit
import numpy as np
import pandas as pd
from stagger import stagger

END = pd.Timestamp("2021-12-31")
WARM = 273
BPS = 10
RNG = np.random.default_rng(26)
EXT = lib.STORE / "ext"
LOCAL = {  # symbol: (country, cash area, FRED code, joined the euro)
    "^GDAXI": ("Germany", "DE", "DE", 1), "^FTSE": ("Britain", "GB", "GB", 0), "^FCHI": ("France", "FR", "FR", 1), "^IBEX": ("Spain", "ES", None, 1),
    "FTSEMIB.MI": ("Italy", "IT", None, 1), "^AEX": ("Netherlands", "NL", None, 1), "^BFX": ("Belgium", "BE", None, 1), "^ATX": ("Austria", "AT", None, 1),
    "^SSMI": ("Switzerland", "CH", "CH", 0), "^OMX": ("Sweden", "SE", "SE", 0), "OBX.OL": ("Norway", "NO", "NO", 0), "^N225": ("Japan", "JP", "JP", 0),
    "^HSI": ("Hong Kong", "HK", None, 0), "000001.SS": ("China", "CN", "CN", 0), "^AORD": ("Australia", "AU", "AU", 0), "^NZ50": ("New Zealand", "NZ", "NZ", 0),
    "^GSPTSE": ("Canada", "CA", "CA", 0), "^BVSP": ("Brazil", "BR", "BR", 0), "^MXX": ("Mexico", "MX", "MX", 0), "^KS11": ("South Korea", "KR", "KR", 0),
    "^TWII": ("Taiwan", None, None, 0), "^BSESN": ("India", "IN", "IN", 0), "^STI": ("Singapore", None, None, 0), "^JKSE": ("Indonesia", "ID", "ID", 0),
    "^KLSE": ("Malaysia", "MY", None, 0), "^TA125.TA": ("Israel", "IL", "IL", 0), "XU100.IS": ("Turkey", "TR", "TR", 0)}
TOTAL = {"^GDAXI", "OBX.OL", "^NZ50", "^BVSP"}


def local_set():
    d = pd.read_parquet(EXT / "index_daily/clean/daily.parquet", columns=["symbol", "close"])
    d = d[d.index <= END]
    p = pd.read_parquet(EXT / "bis_policy_rates/clean/policy_daily.parquet").assign(date=lambda x: pd.to_datetime(x["date"])).dropna()
    p = p[p["date"] <= END].pivot(index="date", columns="area", values="rate")
    f = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
    f = f[f.index <= END]
    out = {}
    for s, (name, area, code, euro) in LOCAL.items():
        c = d.loc[d["symbol"] == s, "close"].dropna().sort_index()
        r = c.pct_change().dropna() + (0 if s in TOTAL else 0.025 / 252)
        parts, note = [], []
        if code:
            parts.append(f.loc[f["series"] == f"IRSTCI01{code}M156N", "value"].dropna().sort_index())
            note.append("call")
        if area:
            q = p[area].dropna()
            parts.append(q)
            note.append("policy")
            if euro:
                parts.append(p["XM"].dropna())
        k = pd.Series(dtype=float)
        for q in parts:  # later sources replace earlier ones from their first day on
            k = pd.concat([k[k.index < q.index[0]], q]) if len(k) else q
        bill = lib.tbill(r.index)
        rf = (k.reindex(k.index.union(r.index)).ffill().reindex(r.index) / 25200) if len(k) else pd.Series(np.nan, r.index)
        hot = rf.rolling(252, min_periods=20).mean() * 252 > 1.0
        if hot.any():
            a = hot[hot].index[-1]
            r, rf, bill = r[r.index > a], rf[rf.index > a], bill[bill.index > a]
        note = "/".join(note) + ("" if rf.notna().all() else f" US bill on {rf.isna().mean():.0%}")
        out[name] = (r, rf.fillna(bill), note)
    return out


def jkp_set():
    d = pd.read_parquet(EXT / "jkp/clean/all_countries_mkt_daily_vw_cap.parquet", columns=["location", "date", "n_stocks", "ret"]).reset_index(drop=True)
    d["date"] = pd.to_datetime(d["date"])
    d = d[(d["date"] <= END) & (d["location"] != "usa")].dropna().sort_values("date")
    out, clipped = {}, 0
    for loc, x in d.groupby("location"):
        big = x[x.n_stocks >= 50]
        if x.n_stocks.median() < 50 or big.empty or big["date"].iloc[0] > pd.Timestamp("2001-12-31"):
            continue
        s = x[x["date"] >= big["date"].iloc[0]].set_index("date")["ret"]
        rf = lib.tbill(s.index)
        clipped += int((s.abs() > 0.25).sum())
        out[loc] = (s.clip(-0.25, 0.25) + rf, rf, "US bill")
    print("JKP countries", len(out), "daily moves clipped", clipped)
    return out


def gate_states(r):
    return {"trend": 1.0 - lit.price_under(r).astype(float), "turn": ct.turn(r, "turn_out")}


def falls(r, down=0.20, up=0.30):
    """(high day, low day) of every fall of at least `down`, over once the level is `up` above its low."""
    lv, out = (1 + r).cumprod().to_numpy(), []
    hi = lo = 0
    bear = False
    for i, x in enumerate(lv):
        if not bear:
            if x >= lv[hi]:
                hi = i
            elif x <= lv[hi] * (1 - down):
                bear, lo = True, i
        elif x <= lv[lo]:
            lo = i
        elif x >= lv[lo] * (1 + up):
            out.append((r.index[hi], r.index[lo]))
            bear, hi = False, lo + int(np.argmax(lv[lo:i + 1]))
    if bear:
        out.append((r.index[hi], r.index[lo]))
    return out


def window(ix, start=2007):
    y = pd.DatetimeIndex(ix).year.to_numpy()
    return start + (y - start) // 3 * 3


def boot(num, den, n=20000):
    """Ratio of sums over calendar windows: estimate, 95% interval, share at or below zero, t over windows."""
    num, den = np.asarray(num, float), np.asarray(den, float)
    k = RNG.integers(0, len(num), (n, len(num)))
    b = num[k].sum(1) / den[k].sum(1)
    est = num.sum() / den.sum()
    u = num - est * den
    t = est / (np.sqrt((u**2).sum() * len(u) / (len(u) - 1)) / den.sum())
    return est, np.quantile(b, .025), np.quantile(b, .975), float((b <= 0).mean()), t


def fmt(b):
    return f"{b[0]:+.2f} ({b[1]:+.2f} to {b[2]:+.2f}), share<=0 {b[3]:.3f}, t over windows {b[4]:.1f}"


def evaluate(name, data, forms=("trend", "turn"), mix=False):
    rows, day, fall = [], [], []
    for c, (r, rf, note) in data.items():
        st = gate_states(r)
        if mix:
            st["mix"] = None
        days = r.index[WARM:]
        if len(days) < 2520 - WARM:
            print("too short", c, len(days))
            continue
        E = {g: stagger(s) for g, s in st.items() if s is not None}
        if mix:
            E["mix"] = sum(E.values()) / len(E)
        b, f = r.loc[days], rf.loc[days]
        fs = falls(b)
        for g in E:
            e = E[g].loc[days]
            o, net = lit.judge(b, f, e, BPS)
            const = lib.blend(b, f, e.mean())
            day.append(pd.DataFrame({"country": c, "gate": g, "gain": net - const, "net": net, "const": const, "book": b, "rf": f, "e": e}))
            rows.append({"set": name, "country": c, "gate": g, "from": str(days[0].date()), "to": str(days[-1].date()), "cash": note, "falls": len(fs),
                         "exits": int((e.diff() < 0).sum() / 4 + .5), **{k: o[k] for k in ("plain_cagr", "plain_mdd", "cagr", "mdd", "cagr_2x", "const_cagr", "const_mdd", "gain", "t", "avg", "sharpe", "plain_sharpe", "turn_a")}})
            for hi, lo in fs:
                q = (b.index > hi) & (b.index <= lo)
                L = lambda x: float(np.log1p(x[q]).sum() * 100)  # noqa: E731, B023
                fall.append({"country": c, "gate": g, "high": hi, "low": lo, "held": L(b), "rule": L(net), "const": L(const)})
    return pd.DataFrame(rows), pd.concat(day), pd.DataFrame(fall)


def pooled(name, rows, day, fall, gates):
    log = []
    day = day.assign(w=window(day.index))
    print(f"\n===== {name}: {rows.country.nunique()} countries, {day.index.min().date()} to {day.index.max().date()}, windows {day.w.nunique()}")
    one = fall[fall.gate == gates[0]]
    print("falls of 20% or more, all countries:", len(one), "| calendar windows with a fall:", len(set(window(one.low))),
          "| by window of the low", pd.Series(window(one.low)).value_counts().sort_index().to_dict())
    m = rows.groupby("gate").agg(plain=("plain_cagr", "mean"), plain_mdd=("plain_mdd", "mean"), cagr=("cagr", "mean"), mdd=("mdd", "mean"), cagr2=("cagr_2x", "mean"), const=("const_cagr", "mean"),
                                 const_mdd=("const_mdd", "mean"), gain=("gain", "mean"), avg=("avg", "mean"), turn=("turn_a", "mean"), sharpe=("sharpe", "mean"), plain_sharpe=("plain_sharpe", "mean"))
    m["gain>0"] = rows.assign(x=rows.gain > 0).groupby("gate").x.sum()
    m["loss<const"] = rows.assign(x=rows.mdd > rows.const_mdd).groupby("gate").x.sum()
    m["return>=held"] = rows.assign(x=rows.cagr >= rows.plain_cagr).groupby("gate").x.sum()
    print("mean over countries\n", m.round(3).to_string())
    G = {}
    for g in gates:
        x = day[day.gate == g]
        G[g] = x
        a = x.groupby("w").gain.agg(["sum", "size"])
        res = boot(a["sum"] * 25200, a["size"])
        print(g, "gain, points a year:", fmt(res))
        log.append((g, "pooled gain", fmt(res)))
        others = [boot(*(lambda z: (z["sum"] * 25200, z["size"]))(x.groupby(window(x.index, s)).gain.agg(["sum", "size"])))[:3] for s in (2005, 2006)]
        print("   other window starts:", [tuple(np.round(o, 2)) for o in others], "| by window", (a["sum"] / a["size"] * 25200).round(1).to_dict())
        for lab, k in (("without 2007-09", a.index != 2007), ("without 2007-09 and 2001-03", ~a.index.isin([2001, 2007])), ("1995 to 2012", (a.index >= 1995) & (a.index < 2013))):
            print("   ", lab, fmt(boot(a["sum"][k] * 25200, a["size"][k])))
        for lab, lo, hi in (("to 1994", "1900", "1994-12-31"), ("1995 to 2013-05", "1995", "2013-05-31"), ("2013-06 to 2021", "2013-06-01", "2021")):
            y = x[(x.index >= lo) & (x.index <= (hi if len(hi) > 4 else hi + "-12-31"))]
            if len(y):
                print("   ", lab, "gain", round(y.gain.mean() * 25200, 2), "countries", y.country.nunique())
        z = fall[fall.gate == g].assign(saved=lambda q: q.rule - q.const, w=lambda q: window(q.low))
        k = z.groupby("w").saved.agg(["sum", "size"])
        s = boot(k["sum"], k["size"])
        print(g, "loss saved per fall against the constant share, log points:", fmt(s), "| falls", len(z), "won", int((z.saved > 0).sum()), "| windows won", int((k["sum"] > 0).sum()), "of", len(k),
              "| mean held", round(z.held.mean(), 1), "const", round(z.const.mean(), 1), "rule", round(z["rule"].mean(), 1), "| by window", (k["sum"] / k["size"]).round(1).to_dict())
        log.append((g, "loss saved per fall", fmt(s) + f"; {int((z.saved > 0).sum())} of {len(z)} falls"))
        # one book of all countries in equal parts, reset daily (approximation)
        p = x.groupby(level=0)[["net", "const", "book", "rf"]].mean()
        print("   basket: held", round(lib.cagr(p.book), 4), round(lib.max_dd(p.book), 2), "| rule", round(lib.cagr(p.net), 4), round(lib.max_dd(p.net), 2), "| const", round(lib.cagr(p.const), 4), round(lib.max_dd(p.const), 2),
              "| Sharpe held", round(lib.sharpe(p.book, p.rf), 2), "rule", round(lib.sharpe(p.net, p.rf), 2))
    if {"trend", "turn"} <= set(gates):
        a, b = (G[g].set_index("country", append=True) for g in ("turn", "trend"))
        d = pd.DataFrame({"gain": a.gain - b.gain, "net": np.log1p(a.net) - np.log1p(b.net), "w": a.w})
        for col, lab in (("gain", "turn minus trend, gain at own exposure"), ("net", "turn minus trend, growth")):
            k = d.groupby("w")[col].agg(["sum", "size"])
            res = boot(k["sum"] * 25200, k["size"])
            print(lab, fmt(res), "| windows won", int((k["sum"] > 0).sum()), "of", len(k))
            log.append(("turn minus trend", lab, fmt(res)))
        f = fall.pivot_table(index=["country", "low"], columns="gate", values="rule")
        q = (f.turn - f.trend).groupby(window(f.index.get_level_values("low"))).agg(["sum", "size"])
        print("turn minus trend, log points per fall:", fmt(boot(q["sum"], q["size"])))
        piv = rows.pivot(index="country", columns="gate", values=["gain", "mdd", "cagr"])
        print("countries where turn beats trend: gain", int((piv.gain.turn > piv.gain.trend).sum()), "growth", int((piv.cagr.turn > piv.cagr.trend).sum()), "loss", int((piv.mdd.turn > piv.mdd.trend).sum()), "of", len(piv))
    return log


def lookahead(data):
    """Changing every return after day T must leave the exposures to T+1 unchanged (decided through T-1 for T's close)."""
    for r, _, _ in list(data.values())[:3]:
        T = len(r) * 2 // 3
        z = r.copy()
        z.iloc[T:] = np.random.default_rng(1).normal(0, .02, len(z) - T)
        for g in ("trend", "turn"):
            a, b = stagger(gate_states(r)[g]), stagger(gate_states(z)[g])
            assert (a.iloc[:T + 1] == b.iloc[:T + 1]).all(), g
    print("look-ahead test passed")


if __name__ == "__main__":
    pd.set_option("display.width", 320)
    pd.set_option("display.max_columns", 60)
    pd.set_option("display.max_rows", 300)
    mode = sys.argv[1] if len(sys.argv) > 1 else "count"
    sets = {"L": local_set(), "J": jkp_set()}
    if mode == "count":  # inventory only: dates, cash source, falls of the index; no rule is run
        for n, d in sets.items():
            for c, (r, _, note) in d.items():
                print(n, c, r.index[0].date(), r.index[-1].date(), len(r), note, "falls", len(falls(r.iloc[WARM:])), "largest gap in days", int(r.index.to_series().diff().dt.days.max()), "max move", round(r.abs().max(), 2))
        sys.exit()
    lookahead(sets["L"])
    allrows, trials = [], []
    use_mix = mode == "mix"
    for n, d in sets.items():
        rows, day, fall = evaluate(n, d, mix=use_mix)
        gates = ["mix"] if use_mix else ["trend", "turn"]
        for g, k, f in pooled(n, rows, day, fall, gates):
            trials.append({"idea": "pf_gates_mix" if use_mix else "pf_gates_abroad", "variant": f"{g}: {k}", "book": f"set {n} pooled", "period": "to 2021", "figure": f})
        rows = rows[rows.gate.isin(gates)]
        print(rows.drop(columns=["set"]).round(3).to_string(index=False))
        allrows.append(rows)
        trials += [{"idea": "pf_gates_mix" if use_mix else "pf_gates_abroad", "variant": f"{x.gate} quarters", "book": f"{n} {x.country}", "period": f"{x['from']} {x['to']}",
                    "figure": f"cagr {x.cagr:.3f}, mdd {x.mdd:.2f}, gain {x.gain:.2f} t {x.t:.2f}"} for _, x in rows.iterrows()]
    pd.concat(allrows).to_csv(lib.HERE / ("gates_mix_abroad.csv" if use_mix else "gates_abroad.csv"), index=False, float_format="%.4f")
    lib.log_trial(trials)
