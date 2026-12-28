# ruff: noqa: E501
"""Fourth pass, one more look: the trees' best third of the 20 largest coins, only while Bitcoin is above its price of 28 days ago.
Form: ``q3_gate`` in p4_variants.yaml. Writes p4_gate.csv; --log appends the looks to trials.csv."""
import sys

import numpy as np
import p3_lib as p
import p4_large as g
import pandas as pd
from base import log, nw, tables

H = pd.Timedelta(hours=1)
Z1 = g.FORECAST["M1"]


def gate(rows: np.ndarray, days: int) -> np.ndarray:
    """Rule a of the third pass for trades one hour after the decisions ``rows``: known a full day before the trade."""
    trade = g.TIME[rows] + H
    at = p.T.searchsorted(trade - 24 * H, side="right") - 1
    assert (p.T[at] <= trade - 24 * H).all() and (p.T[at] > trade - 31 * H).all()
    x = p.past(days)[at, p.BTC]
    assert np.isfinite(x).all()
    return x > 0


def held(rows: np.ndarray, n: int, cut: float) -> np.ndarray:
    """As ``p4_large.band``, in at the best ``cut`` of the ``n`` largest, stays while in the better half."""
    q = g.share(np.where(g.SIZE <= n, Z1, np.nan))[rows]
    now, out = np.zeros(q.shape[1], bool), np.zeros(q.shape, bool)
    for t in range(len(q)):
        with np.errstate(invalid="ignore"):
            now = np.isfinite(q[t]) & ((q[t] > 1 - cut) | (now & (q[t] > 0.5)))
        out[t] = now
    return out


def book(what: str, n: int = 20, cut: float = 1 / 3, days: int | None = 28, times: float = 1.0) -> dict:
    got, on = [], []
    for h in range(0, 24, 4):
        rows = np.flatnonzero(g.TIME.hour == h)
        if what == "btc":
            w = np.zeros((len(rows), len(g.NAMES)))
            w[:, g.BTC] = 1
        else:
            w = g.parts_of((held(rows, n, cut) if what == "best" else g.SIZE[rows] <= n) * 1.0)
        if days:
            w = w * gate(rows, days)[:, None]
        got.append(g.simulate(w, rows, times))
        s = pd.Series(w.sum(axis=1), g.TIME[rows] + H)
        on.append(s[~s.index.duplicated()].reindex(g.HOUR).ffill().fillna(0))
    mid = np.flatnonzero(g.HOUR.hour == 0)
    r = np.stack([b["value"][mid][1:] / b["value"][mid][:-1] - 1 for b in got]).mean(axis=0)
    expo = pd.concat(on, axis=1).mean(axis=1).iloc[6:]                    # without the first hours, before all six are placed
    flat = expo.to_numpy() < 1e-9
    run = best = 0
    for f in flat:
        run = run + 1 if f else 0
        best = max(best, run)
    return {"r": pd.Series(r, g.HOUR[mid][:-1]), "flat": best / 24, "expo": expo.mean()} | {k: float(np.mean([b[k] for b in got])) for k in ("trips", "turn", "paid")}


def main():
    out, texts = [], []
    index = book("btc", days=None)["r"].index
    starts = pd.date_range("2022-04-01", periods=10, freq="3MS")
    draws = {b: p.months(index, b) for b in (1, 3)}
    for times in (1.0, 2.0):
        hold = book("btc", days=None, times=1.0)["r"]                    # holding buys once: its cost is no matter
        hr, hd = g.figures(hold)
        base = {d: book("all", days=d, times=times) for d in (28, 21, 56)}
        base10 = book("all", 10, times=times)
        btc_trend = book("btc", times=times)
        rows = [("gated best third", book("best", times=times), base[28]), ("Bitcoin held", book("btc", days=None), None), ("Bitcoin, same gate", btc_trend, None), ("20 largest, same gate", base[28], None),
                ("best third, no gate", book("best", days=None, times=times), book("all", days=None, times=times)),
                ("neighbour: 10 coins", book("best", 10, times=times), base10), ("neighbour: best quarter", book("best", cut=1 / 4, times=times), base[28]),
                ("neighbour: 21 days", book("best", days=21, times=times), base[21]), ("neighbour: 56 days", book("best", days=56, times=times), base[56])]
        for name, b, c in rows:
            r = b["r"]
            ret, dd = g.figures(r)
            row = {"rule": name, "costs": times, "ret": ret, "dd": dd, "trips": b["trips"], "flat": b["flat"], "invested": b["expo"], "paid": b["paid"]}
            row |= {str(y): np.prod(1 + r[r.index.year == y]) - 1 for y in (2022, 2023, 2024)}
            money = ret >= hr and dd >= hd * 2 / 3
            row |= {"return_ok": ret >= hr, "loss_ok": dd >= hd * 2 / 3, "owner": bool(money and b["trips"] >= 24 and b["flat"] <= 60)}
            for k, a in draws.items():
                s = p.resampled(r.to_numpy(), {"btc": hold.to_numpy()}, a)["btc"]
                row |= {f"both_{k}m": s[0], f"ret_{k}m": s[1], f"loss_{k}m": s[2]}
            ok = np.array([(g.figures(r[s:])[0] >= g.figures(hold[s:])[0], g.figures(r[s:])[1] >= g.figures(hold[s:])[1] * 2 / 3) for s in starts])
            row |= {"starts_ret": ok[:, 0].sum(), "starts_loss": ok[:, 1].sum(), "starts_both": ok.all(axis=1).sum()}
            for tag, o in (("basket", None if c is None else c["r"]), ("btc", hold), ("btc_gate", btc_trend["r"])):
                if o is None or name in ("Bitcoin held", "Bitcoin, same gate" if tag == "btc_gate" else ""):
                    continue
                d = r - o
                i = g.interval(d.to_numpy(), d.index)
                a, t = nw(r.to_numpy(), o.to_numpy())
                m = d.groupby(d.index.to_period("M"))
                j = m.sum().idxmax()
                row |= {f"{tag}_bp": i["mean"] * 1e4, f"{tag}_low": i["low"] * 1e4, f"{tag}_high": i["high"] * 1e4, f"{tag}_p": i["p"], f"{tag}_sd": i["sd"] * 1e4, f"{tag}_alpha": a[0] * 1e4, f"{tag}_alpha_t": t[0],
                        f"{tag}_no_best_month": (d.sum() - m.sum()[j]) / (len(d) - m.size()[j]) * 1e4}
                row |= {f"{tag}_{y}": d[d.index.year == y].mean() * 1e4 for y in (2022, 2023, 2024)}
            m = r.groupby(r.index.to_period("M"))
            j = m.apply(lambda x: np.prod(1 + x)).idxmax()
            row |= {"ret_no_best_month": g.figures(r[r.index.to_period("M") != j])[0], "best_month": str(j)}
            out.append(row)
    f = pd.DataFrame(out)
    f.round(4).to_csv(tables.Path(__file__).with_name("p4_gate.csv"), index=False)
    pd.set_option("display.width", 250, "display.max_columns", 20, "display.max_rows", 200)
    print(f.round(3).T.to_string())
    s0 = int(np.flatnonzero(p.T == pd.Timestamp("2022-01-01"))[0])
    b = p.book(p.single(p.BTC, p.past(28)[:, p.BTC] > 0), p.D, start=s0)
    texts.append(("third pass's own book of rule a from 2022-01", "net {:.1%} dd {:.0%}".format(*g.figures(b["r"])) + f" trips {b['trips']:.0f} flat {p.flat_days(b['expo']):.0f}"))
    print(texts)
    if "--log" in sys.argv:
        for q in f.to_dict("records"):
            more = "" if pd.isna(q.get("basket_bp", np.nan)) else f"; against its basket {q['basket_bp']:.1f} bp a day ({q['basket_low']:.1f} to {q['basket_high']:.1f}) p {q['basket_p']:.3f}"
            log("p4-q3", f"{q['rule']} costs x{q['costs']:.0f}", "2022..2024", f"net {q['ret']:.1%} dd {q['dd']:.0%} flat {q['flat']:.0f} d owner {q['owner']}{more}")
        for n, t in texts:
            log("p4-q3", n, "2022..2024", t)


if __name__ == "__main__":
    main()
