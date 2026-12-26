# ruff: noqa: E501, B023, I001
"""LT32 and LT28 (US key abroad). Docstring written BEFORE any figure was seen (26 Dec 2026). Development only, cut at 2021-12-31.

Frame as pf_gates_mix: quarters decided on sessions 5, 10, 15 and the last; signal through t-1, traded at the close of t; 5 bp
(published winners and foreign indices 10), double beside. Yardstick: the same book at the rule's own average share, rest in bills.

LT32, three variants (the scout's):
  A credit   out = price under its 10-month mean AND Baa less 10-year yield in the top fifth of its own past (monthly averages
             from 1953, expanding)
  B curve    out = price under AND 10-year less 3-month negative in any of the last 12 months
  C spread   out = spread in the top fifth AND not yet down from its six-month high by 2/6.5 of that threshold (Harris's
             6.5 and 2 points on high yield, carried over to Baa as a ratio; the high-yield series starts 2023 in the store)
A month's average counts from the 6th day of the next month (market yields, never revised).
Beside them on the same days: trend alone, turning point, unemployment gate. Books: US market, published winners (1961-04-17),
desk books N5, S5.
LT28, one form: out = the country's index under its own 10-month mean AND the US unemployment rate (first prints) above its
12-month mean; the 27 indices of set L, pooled as pf_gates_abroad.
Evidence unit: calendar windows of three years (bootstrap), falls of 20% as in gates_abroad (US books: the falls of the US market)."""

import common  # first: it puts the portfolio area on the path

import check_turn as ct
import gates_abroad as ga
import lib
import lit
import numpy as np
import pandas as pd
from stagger import stagger

END = pd.Timestamp("2021-12-31")
START = pd.Timestamp("1961-04-17")


def monthly_macro(cut=None):
    """Spread and curve by the day they are known."""
    d = pd.read_parquet(lib.STORE / "ext/fx_rates/clean/fred.parquet")
    d = d[d.index <= (cut or END)]
    s = lambda n: d[d.series == n]["value"].dropna().sort_index()  # noqa: E731
    ten = s("IRLTLT01USM156N")
    spread = (s("BAA") - ten).dropna()
    bill = s("DTB3").resample("MS").mean()
    curve = (ten - bill).dropna()
    thr = spread.expanding(60).quantile(0.8)
    high = spread >= thr
    out = pd.DataFrame({"high": high.astype(float).where(thr.notna()), "inv": (curve < 0).rolling(12).max(),
                        "fresh": ((spread.rolling(6).max() - spread) < 2 / 6.5 * thr).astype(float)})
    out.index = out.index + pd.offsets.MonthBegin(1) + pd.Timedelta(days=5)
    return out


def states(idx, u, M):
    under = lit.price_under(idx)
    m = M.reindex(M.index.union(idx.index)).ffill().reindex(idx.index)
    ux = u.reindex(u.index.union(idx.index)).ffill().reindex(idx.index) == 1
    out = lambda x: 1.0 - x.astype(float)  # noqa: E731
    return {"trend": out(under), "turn": ct.turn(idx, "turn_out"), "unemp": out(under & ux),
            "A credit": out(under & (m.high == 1)), "B curve": out(under & (m.inv == 1)), "C spread": out((m.high == 1) & (m.fresh == 1))}


def one(b, rf, e, bps, falls_in):
    o, net = lit.judge(b, rf, e, bps)
    const = lib.blend(b, rf, e.mean())
    fall = []
    for hi, lo in falls_in:
        q = (b.index > hi) & (b.index <= lo)
        if not q.any():
            continue
        L = lambda x: float(np.log1p(x[q]).sum() * 100)  # noqa: E731
        fall.append({"low": lo, "held": L(b), "rule": L(net), "const": L(const)})
    o["orders_a"] = float((e.diff().abs() > 1e-9).sum() / (len(e) / 252))
    return o, pd.DataFrame({"gain": net - const, "net": net, "const": const, "book": b, "rf": rf}), pd.DataFrame(fall)


def wboot(frame, col, scale=1.0, windows_of="index"):
    w = ga.window(frame.index if windows_of == "index" else frame[windows_of])
    k = frame.groupby(w)[col].agg(["sum", "size"])
    return ga.boot(k["sum"] * scale, k["size"]), k


def saved_text(fall, label):
    f = fall.assign(saved=fall["rule"] - fall["const"])
    res, k = wboot(f, "saved", windows_of="low")
    res2, _ = wboot(f[ga.window(f.low) != 2007], "saved", windows_of="low")
    return f"{label} loss saved per fall {ga.fmt(res)}; without 2007-09 {res2[0]:+.1f} ({res2[1]:+.1f} to {res2[2]:+.1f}); falls {len(f)} won {int((f.saved > 0).sum())}, windows won {int((k['sum'] > 0).sum())}/{len(k)}"


def lt32():
    mk = lib.market()["mkt"]
    n5, s5 = lit.desk()
    u = lit.unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
    M = monthly_macro()
    mfalls = ga.falls(mk.loc[START:])
    print("US market falls of 20% from 1961:", [(str(a.date()), str(b.date())) for a, b in mfalls])
    books = {"market": (mk, mk, 5), "W": (lit.winners(), mk, 10), "N5": (n5, lib.fund("QQQ"), 5), "S5": (s5, lib.fund("SPY"), 5)}
    rows, log = [], []
    for tag, (b, idx, bps) in books.items():
        b = b.loc[START:]
        rf = lib.tbill(b.index)
        S = states(idx, u, M)
        R = {g: one(b, rf, stagger(s).reindex(b.index).fillna(1.0), bps, mfalls) for g, s in S.items()}
        for g, (o, day, fall) in R.items():
            res, _ = wboot(day, "gain", 25200)
            row = {"book": tag, "gate": g, **{k: o[k] for k in ("plain_cagr", "plain_mdd", "cagr", "cagr_2x", "mdd", "const_cagr", "const_mdd", "gain", "t", "avg", "sharpe", "plain_sharpe", "orders_a")}}
            row["gain_lo"], row["gain_hi"] = res[1], res[2]
            for lab, a, z in (("g1961_86", "1961", "1986"), ("g1987_2012", "1987", "2012"), ("g2013_21", "2013", "2021")):
                x = day.gain.loc[a:z]
                row[lab] = x.mean() * 25200 if len(x) > 500 else np.nan
            d = day.gain.groupby(day.index.year).sum() * 100
            row["best_year"] = f"{d.idxmax()} {d.max():.0f} of {d.sum():.0f}"
            rows.append(row)
            st = saved_text(fall, "")
            print(f"{tag} {g}: {st}")
            log.append(("LT32", g, tag, f"{b.index[0].date()} {b.index[-1].date()}", f"cagr {o['cagr']:.3f}, mdd {o['mdd']:.2f}, gain {o['gain']:.2f} ({res[1]:.2f} to {res[2]:.2f});{st}"))
        for g in ("turn", "unemp", "A credit", "B curve", "C spread"):
            d = (R[g][1].gain - R["trend"][1].gain).to_frame("d")
            res, _ = wboot(d, "d", 25200)
            a, c = R[g][2], R["trend"][2]
            q = pd.DataFrame({"low": a.low, "d": (a["rule"] - a["const"]) - (c["rule"] - c["const"]), "raw": a["rule"] - c["rule"]})
            r2, _ = wboot(q, "d", windows_of="low")
            r3, _ = wboot(q, "raw", windows_of="low")
            s = f"minus trend: gain {res[0]:+.2f} ({res[1]:+.2f} to {res[2]:+.2f}); loss saved against own share per fall {r2[0]:+.1f} ({r2[1]:+.1f} to {r2[2]:+.1f}); raw fall {r3[0]:+.1f} ({r3[1]:+.1f} to {r3[2]:+.1f})"
            print(f"{tag} {g} {s}")
            log.append(("LT32", f"{g} minus trend", tag, "same", s))
    d = pd.DataFrame(rows)
    d.to_csv(common.HERE / "lt32.csv", index=False, float_format="%.4f")
    print(d.round(3).to_string(index=False))
    common.log(log)
    lookahead(mk, u, M)


def lookahead(mk, u, M):
    T = pd.Timestamp("1995-06-30")
    z = mk.copy()
    z[z.index > T] = np.random.default_rng(1).normal(0, 0.02, (z.index > T).sum())
    M2 = M.copy()
    M2[M2.index > T] = 1 - M2[M2.index > T]
    u2 = u.copy()
    u2[u2.index > T] = 1 - u2[u2.index > T]
    a, b = states(mk, u, M), states(z, u2, M2)
    for g in a:
        assert stagger(a[g]).loc[:T].equals(stagger(b[g]).loc[:T]), g
    print("look-ahead test passed")


def lt28():
    L = ga.local_set()
    mk = lib.market()["mkt"]
    u = lit.unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
    M = monthly_macro()
    days, falls, rows = [], [], []
    for c, (r, rf, _) in L.items():
        S = states(r, u, M)
        d = r.index[ga.WARM:]
        b, f = r.loc[d], rf.loc[d]
        fs = ga.falls(b)
        for g in ("trend", "turn", "unemp"):
            e = stagger(S[g]).loc[d]
            o, day, fall = one(b, f, e, 10, fs)
            days.append(day.assign(country=c, gate=g))
            falls.append(fall.assign(country=c, gate=g))
            rows.append({"country": c, "gate": g, **{k: o[k] for k in ("plain_cagr", "plain_mdd", "cagr", "cagr_2x", "mdd", "const_cagr", "const_mdd", "gain", "t", "avg")}})
    rows, day, fall = pd.DataFrame(rows), pd.concat(days), pd.concat(falls)
    rows.to_csv(common.HERE / "lt28.csv", index=False, float_format="%.4f")
    rows["loss_ok"] = rows.mdd > rows.const_mdd
    rows["gain_pos"] = rows.gain > 0
    print(rows.groupby("gate")[["plain_cagr", "plain_mdd", "cagr", "cagr_2x", "mdd", "const_cagr", "const_mdd", "gain", "avg"]].mean().round(3).to_string())
    print(rows.groupby("gate")[["loss_ok", "gain_pos"]].sum())
    print(rows[rows.gate == "unemp"].round(3).to_string(index=False))
    log = [("LT28", "unemp US key", f"set L {x.country}", "to 2021", f"cagr {x.cagr:.3f}, mdd {x.mdd:.2f}, gain {x.gain:.2f} t {x.t:.2f}") for x in rows[rows.gate == "unemp"].itertuples()]
    G = {g: day[day.gate == g] for g in ("trend", "turn", "unemp")}
    F = {g: fall[fall.gate == g] for g in G}
    for g in G:
        res, _ = wboot(G[g], "gain", 25200)
        s = f"gain {ga.fmt(res)}; " + saved_text(F[g], "")
        w = ga.window(G[g].index)
        res_x, _ = wboot(G[g][w != 2007], "gain", 25200)
        s += f"; gain without 2007-09 {res_x[0]:+.1f} ({res_x[1]:+.1f} to {res_x[2]:+.1f})"
        for lab, a, z in (("to 1994", "1900", "1994-12-31"), ("1995 to 2013-05", "1995-01-01", "2013-05-31"), ("2013-06 to 2021", "2013-06-01", "2021-12-31")):
            s += f"; {lab} {G[g].gain[(G[g].index >= a) & (G[g].index <= z)].mean() * 25200:+.2f}"
        print(g, s)
        log.append(("LT28", f"{g} pooled", "set L", "to 2021", s))
    for other in ("trend", "turn"):
        a, c = (day[day.gate == g].set_index("country", append=True) for g in ("unemp", other))
        d = pd.DataFrame({"g": a.gain - c.gain, "n": np.log1p(a.net) - np.log1p(c.net)}).reset_index("country")
        res, _ = wboot(d, "g", 25200)
        res_n, _ = wboot(d, "n", 25200)
        a, c = F["unemp"], F[other]
        assert (a.country.to_numpy() == c.country.to_numpy()).all()
        q = pd.DataFrame({"low": a.low.to_numpy(), "d": ((a["rule"] - a["const"]).to_numpy() - (c["rule"] - c["const"]).to_numpy()), "raw": a["rule"].to_numpy() - c["rule"].to_numpy()})
        r2, _ = wboot(q, "d", windows_of="low")
        r3, _ = wboot(q, "raw", windows_of="low")
        s = f"gain {res[0]:+.2f} ({res[1]:+.2f} to {res[2]:+.2f}); growth {res_n[0]:+.2f} ({res_n[1]:+.2f} to {res_n[2]:+.2f}); loss saved against own share per fall {r2[0]:+.1f} ({r2[1]:+.1f} to {r2[2]:+.1f}); raw fall {r3[0]:+.1f} ({r3[1]:+.1f} to {r3[2]:+.1f})"
        piv = rows.pivot(index="country", columns="gate", values=["mdd", "cagr", "gain"])
        s += f"; countries better: growth {(piv.cagr.unemp > piv.cagr[other]).sum()}, smaller loss {(piv.mdd.unemp > piv.mdd[other]).sum()}, gain {(piv.gain.unemp > piv.gain[other]).sum()} of {len(piv)}"
        print("unemp minus", other, s)
        log.append(("LT28", f"unemp minus {other}", "set L", "to 2021", s))
    common.log(log)


if __name__ == "__main__":
    lt32()
    lt28()
