# ruff: noqa: E501
"""models-r02, the skeptic on the read, first attack of the head: the same eight signals made -0.27 in ``coin_neutral`` and 0.45 as the
known part of the read. From her book to ours in steps, on her own panels and functions, days both books have. Every step is a
described check and no form that may be held. python r02_read_sister.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, blocks, np, pd, rd, sr, st, weeks
from tests_crypto_models import evaluate as ev
from tests_crypto_models import features as ft
from wr_sister import cb, cs, filter_open

HOURS = (0, 6, 12, 18)
A, Z = "2025-01-08", "2026-11-30"


def fifths(score, ok):
    """Best and worst fifth in equal amounts, half a unit a side."""
    x, u = score.to_numpy(float), (ok & score.notna()).to_numpy()
    t, lo = rd.outer(np.where(u, x, np.nan), u)
    w = 0.5 * t / np.maximum(t.sum(1, keepdims=True), 1) - 0.5 * lo / np.maximum(lo.sum(1, keepdims=True), 1)
    return pd.DataFrame(w, score.index, score.columns)


def ours_on_hers(s, x, hour, close, symbols):
    """Our table of the last decision at or before ``hour`` on her days and columns; a symbol with several pieces: the one alive."""
    h = hour - hour % 4
    d = np.flatnonzero(s["times"].hour == h)
    d = d[s["times"][d].normalize().isin(close.index)]
    row = close.index.get_indexer(s["times"][d].normalize())
    alive, own = close.notna().to_numpy(), {}
    for i, c in enumerate(close.columns):
        own.setdefault(c.split("#")[0], []).append(i)
    out, lost = np.full(close.shape, np.nan), 0
    a, j = np.nonzero(np.isfinite(x[d]) & (s["pick"][d] >= 0))
    for q, k, v in zip(row[a], s["pick"][d][a, j], x[d][a, j], strict=True):
        c = [i for i in own.get(symbols[k], []) if alive[q, i]]
        if c:
            out[q, c[-1]] = v
        else:
            lost += 1
    return pd.DataFrame(out, close.index, close.columns), lost


def main(folder):
    R, base = Built(folder, "read"), st.store() / "nl_results/coin_neutral"
    s, m = R.get("steps"), R.get("market")
    saved = pd.read_parquet(base / "books.parquet")["neutral"]
    sym = np.array([n.split("/")[0] for n in m.names])
    step = {k: [] for k in ("1 her book", "2 one unit of money instead of her risk target", "3 equal fifths instead of weights", "4 held seven days", "5 our coins instead of her 60", "6 our score (calm and beta taken out by rank)")}
    lost, agree = 0, []
    for h in HOURS:
        P = cs.load(base / "panel" / f"h{h:02d}", "2026-12-24")
        P = {k: v.set_axis(v.index.normalize()) for k, v in P.items()}
        r = cs.returns(P)
        sig, ok, vol, beta, _ = cs.signals(P)
        eq = sum(cs.z(v).fillna(0) for v in sig.values()).where(ok) / len(sig)
        w = cs.weights(eq, vol, beta, ok)
        with filter_open():
            wide, ok2, *_ = cs.signals(P)
        cols = P["close"].columns
        x4, n = ours_on_hers(s, np.where(s["step4"], 1.0, np.nan), h, P["close"], sym)
        lost += n
        among = x4.notna() & P["close"].notna()
        eq2 = sum(cs.z(v.where(among)).fillna(0) for v in wide.values()).where(among) / len(wide)
        # our own step 3 on her signals, on her panel's hour
        u = among.to_numpy()
        ranks = [np.nan_to_num(ft.ranks(v.to_numpy().astype(np.float32), u)) for v in wide.values()]
        known = np.where(u, np.mean(ranks, 0), np.nan).astype(np.float32)
        g = type("G", (), {k: ours_on_hers(s, np.where(s["step4"], s[k], np.nan), h, P["close"], sym)[0].to_numpy() for k in ("vol", "beta")})
        flat = ev.neutral(known, u, ev.usual_takes(g, np.arange(len(u)), u))
        flat = pd.DataFrame(flat, eq2.index, cols)
        old, n = ours_on_hers(s, np.where(s["step4"], s["score"]["known part"], np.nan), h, P["close"], sym)
        if h in (0, 12):
            agree.append(flat.loc[A:Z].corrwith(old.loc[A:Z], axis=1).mean())
        targets = [cb.scaled(w, P, r), w, fifths(eq, ok), None, fifths(eq2, among), fifths(flat, among)]
        targets[3] = targets[2].rolling(7).mean().fillna(0)
        targets[4], targets[5] = (t.rolling(7).mean().fillna(0) for t in targets[4:])
        for k, t in zip(step, targets, strict=True):
            b = cs.book(t, P, r)
            b["gross"] = t.abs().sum(axis=1)
            step[k].append(b)
    out = {k: sum(x.reindex(v[0].index).fillna(0) for x in v) / len(v) for k, v in step.items()}
    gap = (out["1 her book"]["net"] - saved).loc["2025-01-01":"2026-12-21"].abs().max()
    print(f"her book by her functions against her saved series, largest difference a day: {gap:.1e}; places of ours not in her panel: {lost}")
    print(f"our known score made again on her panel against ours, mean correlation over the coins: {np.mean(agree):.4f}")
    whole = saved.loc["2025-01-01":"2026-12-21"]
    print(f"0 her read, 1 January 2025 to 21 December 2026: {whole.mean() * 365:.1%}, Sharpe {sr(whole):.2f}")
    b = R.book("known part")
    f = b.frame()
    out["7 six hours, one net position a coin, fixed units, stakes: the known part"] = pd.DataFrame({"net": f.net, "price": f.price, "funding": f.funding, "cost": f.cost, "turn": f.turn, "gross": f.exposure})
    last, L = None, pd.DataFrame({k: v["net"].loc[A:Z] for k, v in out.items()})
    print("points a year; days", len(L))
    for k, v in out.items():
        v = v.loc[A:Z]
        y = v.mean() * 365 * 100
        by = {q: round(z.mean() * 36500, 1) for q, z in v.net.groupby(v.index.year)}
        print(f"{k:80s} net {y.net:6.1f}  price {y.price:6.1f}  funding {y.funding:5.1f}  cost {y.cost:5.1f}  Sharpe {sr(v.net):5.2f} ({sr(v.net + v.cost):5.2f} before costs)  gross {v.gross.mean():4.2f}  traded a day {v.turn.mean():4.2f}  {by}  with the known part {L[k].corr(L.iloc[:, -1]):.2f}" + ("" if last is None else f"  step {y.net - last:+.1f}"))
        last = y.net
    W = weeks(L)
    at = blocks(len(W), 10000, 4)
    print("weekly correlation with the known part (her parts end their day up to 19 hours after ours, so days fit badly):", W.corr().iloc[-1].round(2).tolist())
    for i in range(1, W.shape[1]):
        d = (W.iloc[:, i] - W.iloc[:, i - 1]).to_numpy()[at].mean(1) * 36500 / 7
        print(f"   step to {W.columns[i][:40]:40s} 95% {np.quantile(d, .025):6.1f} to {np.quantile(d, .975):5.1f} points")
    c = pd.DataFrame({k: v["net"].loc[A:Z] + v["cost"].loc[A:Z] for k, v in out.items()})
    c = weeks(c)
    d = (c.iloc[:, -1] - c.iloc[:, 0]).to_numpy()[at].mean(1) * 36500 / 7
    print(f"known part less her book before costs: {(c.iloc[:, -1] - c.iloc[:, 0]).mean() * 36500 / 7:.1f} points, 95% {np.quantile(d, .025):.1f} to {np.quantile(d, .975):.1f}")
    d = (W.iloc[:, -1] - W.iloc[:, 1] * 0.91).to_numpy()[at].mean(1) * 365 / 7
    print(f"known part less her book at the same money (0.91): {(W.iloc[:, -1] - .91 * W.iloc[:, 1]).mean() * 365 / 7:.1%}, 95% {np.quantile(d, .025):.1%} to {np.quantile(d, .975):.1%}")


if __name__ == "__main__":
    main(sys.argv[1])
