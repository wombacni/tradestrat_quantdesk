# ruff: noqa: E501
"""momentum-r10: how far the prices of the later years flatter a short sale, measured on 2017 to 2021 where the auctions are known; and what sources the later years have, by count."""

import numpy as np
import pandas as pd
import r10_build as B
from r08_look import Z, groups, two


def main():
    z = pd.read_parquet(B.OUT / "frame_old.parquet")
    p = B.prices("old", z)
    p.to_parquet(B.OUT / "prices_old_standin.parquet", index=False)
    g = groups(p)
    close = (p.closing / p.exit - 1) * 1e4
    print("LEAN in our favour, bp a case: opening used too high plus closing used too low. Cases of 2017 to 2021; exchange as the bought data name it today")
    print(f"{'price':10s} {'exchange':8s} {'':18s} {'n':>5s}  cases equal (error) upper | days equal (error) upper")
    x = p[g["case"]]
    rows = [(s, e, w) for s in ("bought", "first_bar") for e in ("NYSE", "Nasdaq") for w in ("no exchange price",)] + [(s, e, w) for s in ("bought", "first_bar") for e in ("NYSE", "Nasdaq") for w in ("all", "on time", "from 9:32")] + [("exchange", "Nasdaq", "all")]
    for s, e, w in rows:
        q = x[(x.exchange == e) & (x[s + "_px"] > 0)]
        q = q[q.o_min >= 572] if w == "from 9:32" else q[q.o_min < 572] if w == "on time" else q[~(q.exchange_px > 0)] if w == "no exchange price" else q
        if len(q) < 20:
            continue
        r = two((q[s + "_px"] / q.o_px - 1) * 1e4 - close[q.index], q.date)
        print(f"{s:10s} {e:8s} {w:18s} {len(q):5d}  " + " | ".join(f"{r[k][0]:6.1f} ({r[k][1]:.1f}) {r[k][0] + Z * r[k][1]:6.1f}" for k in ("cases", "days")))
    r = two(-close[x.index], x.date)
    print(f"closing alone, all cases: {r['cases'][0]:.2f} ({r['cases'][1]:.2f}) | {r['days'][0]:.2f} ({r['days'][1]:.2f}); official closing unknown {int(x.c_px.isna().sum())}")
    q = p[g["pool"] & p.opening.notna() & p.o_px.notna()]
    v = ((q.opening / q.o_px - 1) * 1e4 - close[q.index]).clip(-500, 500)
    d = v.groupby(q.date).mean()
    print(f"like shares, all lists: mean of days {d.mean():.2f} (error {d.std() / len(d) ** .5:.2f}), {len(q)} share-days")
    print("\nSOURCES, by count")
    for w in ("old", "later"):
        f = pd.read_parquet(B.OUT / f"frame_{w}.parquet")
        c = f[groups(f)["case"]].reset_index(drop=True)
        b, k = B.same_company(c, B.bought(w).assign(there=True), .02), B.same_company(c, B.crosses(w).assign(there=True), .02)
        print(w, "fingerprint of the cases:", B.fingerprint(c))
        ex = b.exch.where(b.exch.isin(["NYSE", "Nasdaq"]), "unknown")
        src = np.where(k.there.eq(True) & k.has.eq(True), "exchange", np.where(b.there.eq(True), "bought", "first bar"))
        loose = B.same_company(c, B.bought(w).assign(there=True), 9.)
        print(w, len(c), "cases:", pd.crosstab(src, ex).to_string(), "\n   a line of the same letters or number exists but its close of the day before is over 2% off:", int((loose.there.eq(True) & ~b.there.eq(True)).sum()),
              "; matched by number and not by letters:", int((b.there.eq(True) & (b.ticker != c.label.str.split("@").str[0])).sum()))


if __name__ == "__main__":
    main()
