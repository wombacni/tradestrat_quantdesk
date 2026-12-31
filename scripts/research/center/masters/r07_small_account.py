# ruff: noqa: E501
"""masters-r07: how much of the ratio is left when only whole contracts can be held. Arithmetic, no return of the rule.

Every market is taken to earn in proportion to signal times swing (the source's claim, same for all large-step markets). The gain is
then known from the stakes alone; prices serve only for the swing of the whole book, with each year's mean taken out.
Contract values are those of the last price of 2021; days 2010 to 2021; costs: half the quoted spread of today's file and a fee.
"""
import numpy as np
import pandas as pd
from r07_count import DAYS, FIRST, SOURCE, load, noyear, signal

chg, px, tk, info = load()
ok = info[(info.half_spread < 0.06) & (info.still < 0.10) & info.step.notna()]
mid = ok[ok.source].step.median()
L = [m for m in SOURCE if m in ok.index and ok.step[m] > mid]
# value of one point of the smallest contract named by a source (search summaries of the exchanges' own pages, not opened: marked s), else the full one
FULL = pd.read_csv(__import__("r07_count").ROOT / "raw/carver/csvconfig/instrumentconfig.csv").set_index("Instrument")
SMALL = {"CORN": (5, "micro, Feb 2025, s"), "WHEAT": (5, "micro, Feb 2025, s"), "SOYBEAN": (5, "micro, Feb 2025, s"), "SOYMEAL": (10, "micro, Feb 2025, s"), "SOYOIL": (60, "micro, Feb 2025, s"),
         "AUD": (10000, "micro, in the file"), "CAD": (10000, "micro, in the file"), "CHF": (12500, "micro, in the file"), "NIKKEI": (10, "micro, May 2023, s"), "BUND": (250, "mini, Sep 2025, s"),
         "JGB": (100000, "mini, in the file"), "BTP": (250, "mini, Sep 2025, not certain"), "US10U": (100, "micro, Mar 2024, s"), "US30": (100, "micro, Mar 2024, s")}
FX = {"USD": 1, "EUR": 1.137, "GBP": 1.353, "JPY": 1 / 115.1, "CAD": 0.791, "CHF": 1.096, "KRW": 1 / 1189, "SGD": 0.741, "AUD": 0.726, "HKD": 0.128, "CNH": 0.157}
tab = pd.DataFrame({"cls": ok.cls[L]})
tab["full"] = [px[m].dropna().iloc[-1] * FULL.Pointsize[m] * FX[FULL.Currency[m]] for m in L]
tab["small"] = [px[m].dropna().iloc[-1] * SMALL[m][0] * FX[FULL.Currency[m]] if m in SMALL else tab.full[m] for m in L]
tab["which"] = [SMALL[m][1] if m in SMALL else "" for m in L]
own = lambda x: pd.DataFrame({m: x[m].reindex(chg[m].dropna().index).shift(2) for m in L}).reindex(chg.index).ffill(limit=5)  # noqa: E731
both = {m: signal(chg[m].dropna()) for m in L}
sg = pd.DataFrame({m: v[1] for m, v in both.items()}).reindex(chg.index)
s = own(pd.DataFrame({m: v[0] for m, v in both.items()}).reindex(chg.index))
vol = (sg / px[L].abs()).pipe(own)  # a day's swing in parts of the price, two of the market's own days old
ret = pd.DataFrame({m: chg[m].dropna() / px[m].reindex(chg[m].dropna().index).abs().shift(1) for m in L}).reindex(chg.index)
tab["swing"] = (vol[FIRST:].mean() * DAYS**0.5).round(3)
tab["half_bp"] = [1e4 * ok.half_spread[m] * chg[m][FIRST:].std() / px[m].dropna().iloc[-1] for m in L]
E = lambda x: x[FIRST:].where(px[L][FIRST:].notna()).fillna(0)  # noqa: E731
S, V, R = E(s), E(vol), ret[FIRST:].apply(noyear).fillna(0)
V = V.where(V > 0)
RAW = (S / V).fillna(0)
FEE = 1.0  # dollars a side for small contracts, 2.5 for full ones


def book(cols, account, whole, lev=1.0, swing=None):
    """Stakes in dollars: fully paid (never more than lev x account in the market) or sized to a yearly swing."""
    f = RAW[cols]
    if swing is None:
        k = 0.8 * lev / f.abs().sum(axis=1).mean()
    else:
        g = (f * R[cols]).sum(axis=1)
        k = swing / (g.std() * DAYS**0.5)
    f = f * k
    f = f.div((f.abs().sum(axis=1) / lev).clip(lower=1), axis=0) * account
    c = tab.small[cols]
    pos = (f / c).round() * c if whole else f
    if whole:  # rounding must not break the cap
        over = pos.abs().sum(axis=1) > lev * account
        pos[over] = np.trunc(f[over] / c) * c
    dev = (pos * R[cols]).sum(axis=1).std() * DAYS**0.5
    edge = (S[cols] * V[cols].fillna(0) * pos).sum(axis=1).mean() * DAYS  # gain a year for an edge of 1 per unit of signal and swing
    tr = pos.diff().abs().sum()
    hb = tab.half_bp[cols] * np.where(c < tab.full[cols], 2, 1)  # small contracts are quoted in coarser steps: twice the spread
    fee = np.where(c < tab.full[cols], FEE, 2.5) / c
    cost = float((tr * (hb / 1e4 + (fee if whole else 0))).sum()) / 12
    roll = float((pos.abs().mean() * 2 * ROLLS[cols] * (hb / 1e4 + (fee if whole else 0))).sum())
    return edge, dev, cost + roll, (pos != 0).sum(axis=1).mean(), pos.abs().sum(axis=1).mean() / account


def loss(ratio, sw, years=10, n=2000):
    """Largest loss of a made-up normal walk of ten years: middle case and one in ten. Real ones are larger."""
    x = np.random.default_rng(6).normal(ratio * sw / 252, sw / 252**0.5, (n, 252 * years)).cumsum(axis=1)
    x = np.exp(x)
    d = (x / np.maximum.accumulate(np.maximum(x, 1), axis=1) - 1).min(axis=1)
    return np.median(d), np.quantile(d, 0.1)


ROLLS = pd.Series({m: {"Bond": 4, "Equity": 4, "FX": 4}.get(ok.cls[m], 5) for m in L})
if __name__ == "__main__":
    pd.set_option("display.width", 200)
    print(tab.sort_values(["cls", "small"]).round({"full": -2, "small": -2, "half_bp": 1}).to_string())
    for nm, cols in (("without bonds (headline)", [m for m in L if ok.cls[m] != "Bond"]), ("with bonds", L)):
        e0, d0, c0, _, _ = book(cols, 1e6, False)
        ea, da, _, _, _ = book(L, 1e6, False)
        unit = 1.05 * da / ea  # one edge for every market: all 35 held in parts of contracts earn the source's 1.05 before costs
        print(f"\n=== {nm}: {len(cols)} markets; parts of contracts allowed: swing {d0 / 1e6:.1%}, ratio {unit * e0 / d0:.2f} before and {(unit * e0 - c0) / d0:.2f} after costs")
        top, bot = (unit * e0 - c0) / d0, (unit * e0 / 2 - c0) / d0
        for form, kw in (("fully paid", {}), ("on margin, swing 10%", dict(lev=20, swing=0.10))):
            for acc in (1e4, 2.5e4, 5e4, 1e5, 2e5, 1e6):
                best = None
                order = (tab.small[cols] * tab.swing[cols]).sort_values().index
                for n in range(1, len(cols) + 1):
                    sub = list(order[:n])
                    e, d, c, held, gross = book(sub, acc, True, **kw)
                    if d == 0:
                        continue
                    r = (unit * e - c) / d
                    if best is None or r > best[0]:
                        best = (r, n, unit * e / d, (unit * e / 2 - c) / d, d / acc, held, gross, (unit * e - c) / acc, (unit * e / 2 - c) / acc)
                if best is None:
                    print(f"{form:22s} {acc:>9,.0f}  nothing can be held")
                    continue
                r, n, rg, rh, sw, held, gross, mo, mh = best
                r0, h0 = top, bot
                mid_, bad = loss(r, sw)
                print(f"{form:22s} {acc:>9,.0f}  best {n:2d} markets, {held:4.1f} held a day, in the market {gross:4.0%} | ratio {r:5.2f} of {r0:.2f} ({r / r0:4.0%}), half size {rh:5.2f} of {h0:.2f} | swing {sw:5.1%} | a year above bills {mo:5.1%}, half {mh:5.1%} | largest loss {mid_:.0%}, 1 in 10 {bad:.0%}")
