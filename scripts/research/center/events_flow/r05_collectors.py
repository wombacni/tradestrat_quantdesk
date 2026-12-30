# ruff: noqa: E501
"""events_flow-r05: does the wallet list miss exchanges? Collectors found from the transfers alone, per block of four days: an address that is filled by 30 or more
pass-through addresses (each got tokens in the block, sent at least 90% of all it sent to this one address, and has at most 5 partners). Dollars at the block's prices; no return."""
import pandas as pd
from r05_flows import DAYS, OUT, block, contracts, market, wallets


def main() -> None:
    days = (OUT / DAYS).read_text().split()
    c, X, M = contracts(), wallets(), market()
    mult = {s: 1_000_000 if s.startswith("1000000") else 1000 if s.startswith("1000") else 1 for s in c.symbol}
    out, first = [], {}
    for b in range(0, len(days), 4):
        x = block(days[b:b + 4], c)
        p = M["px"].loc[pd.Timestamp(days[b + 1])]
        x["usd"] = x.amount * x.coin.map(p) / x.coin.map(mult)
        x = x.dropna(subset=["usd"])
        pairs = x.groupby(["from", "to"], as_index=False).usd.sum()
        tot = pairs.groupby("from").usd.sum()
        fan = pairs.groupby("from").size() + pairs.groupby("to").size().reindex(pairs["from"].unique()).fillna(0)
        q = pairs[(pairs.usd >= .9 * pairs["from"].map(tot)) & (pairs.usd > 0) & pairs["from"].isin(set(x["to"])) & (pairs["from"].map(fan) <= 5)]
        k = q.groupby("to").agg(n=("from", "size"), usd=("usd", "sum"))
        k = k[k.n >= 30]
        lab = k.index.isin(set(X))
        out.append((int(days[b][:4]), len(k), lab.sum(), k.usd.sum(), k.usd[lab].sum(), k.n.sum(), k.n[lab].sum()))
        for a in k.index[~lab]:
            first.setdefault(a, []).append((days[b], int(k.n[a]), float(k.usd[a])))
    r = pd.DataFrame(out, columns=["year", "collectors", "labelled", "usd", "usd_labelled", "senders", "senders_labelled"]).groupby("year").sum()
    r["money on the list, %"], r["senders on the list, %"] = (r.usd_labelled / r.usd * 100).round(1), (r.senders_labelled / r.senders * 100).round(1)
    print(r.round(0).drop(columns=["usd_labelled", "senders_labelled"]).to_string())
    big = sorted(((sum(v[2] for v in w), len(w), a, w[0][0], w[-1][0], max(v[1] for v in w)) for a, w in first.items()), reverse=True)[:15]
    print("largest collectors without a label: dollars, blocks seen, address, first and last block, most senders")
    for z in big:
        print(f"  {z[0]:>14,.0f} {z[1]:>3} 0x{z[2]} {z[3]} {z[4]} {z[5]}")


if __name__ == "__main__":
    main()
