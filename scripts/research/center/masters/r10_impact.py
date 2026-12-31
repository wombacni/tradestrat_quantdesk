"""masters-r10: the price the traders of GMX got against Binance in the same five minutes,
by quarter, and the open positions. Sums over all accounts only, months to 2024-12."""

import zipfile

import numpy as np
import pandas as pd
from r10_bill import HERE, LEFT_OUT, MONTHS, UM, rows


def five(contract):
    parts = []
    for month in MONTHS:
        path = UM / "klines" / contract / "5m" / f"{contract}-5m-{month}.zip"
        if not path.exists():
            continue
        with zipfile.ZipFile(path) as z:
            raw = pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False)
        raw = raw[pd.to_numeric(raw[0], errors="coerce").notna()].astype(float)
        parts.append(
            pd.DataFrame(
                {
                    "open": raw[1].to_numpy(),
                    "close": raw[4].to_numpy(),
                    "mid": raw[[1, 2, 3, 4]].mean(axis=1).to_numpy(),
                },
                pd.to_datetime(raw[0].astype("int64"), unit="ms"),
            )
        )
    return pd.concat(parts).sort_index()


def main():
    d = rows()
    names = pd.read_csv(HERE / "follow/markets.csv").set_index("market")
    when = pd.to_datetime(d.timestamp, unit="s")
    d["q"], d["bar"] = when.dt.to_period("Q"), when.dt.floor("5min")
    out = []
    for market, g in d.groupby("market"):
        if market not in names.index:
            continue
        p = five(names.contract[market]).reindex(g.bar)
        scale = 10.0 ** np.round(
            np.nanmedian(np.log10(g.executionPrice.to_numpy() / p.mid.to_numpy()))
        )
        row = {"q": g.q.to_numpy(), "size": g.paid.abs().to_numpy()}
        second = g.timestamp.to_numpy() % 300
        p["line"] = p.open + (p.close - p.open) * second / 300
        # only trades within ten seconds of a bar's edge, against the price at that edge
        p["edge"] = np.where(second < 10, p.open, np.where(second >= 290, p.close, np.nan))
        row["at_edge"] = np.where(p.edge.notna(), row["size"], 0.0)
        for c in p:  # what the traders paid more than at Binance, dollars
            row[c] = g.paid.to_numpy() - g.tok.to_numpy() * p[c].to_numpy() * scale / 1e30
        out.append(pd.DataFrame(row))
    t = pd.concat(out)
    print("paid above Binance, million dollars, by the bar's open, close, middle")
    print((t.groupby("q").sum() * LEFT_OUT / 1e6).round(2).to_string())
    s = t.groupby("q").sum()
    share = pd.DataFrame(
        {
            "edge_bp": s.edge / s.at_edge * 1e4,
            "edge_share_of_size": s.at_edge / s["size"],
            "line_bp": s.line / s["size"] * 1e4,
        }
    )
    share["edge_million"] = share.edge_bp / 1e4 * s["size"] * LEFT_OUT / 1e6
    e = t[t.edge.notna()]
    share["error_bp"] = (e.edge**2).groupby(e.q).sum() ** 0.5 / s.at_edge * 1e4
    print(share.round(3).to_string())
    # open positions, daily mean by quarter
    d["day"] = when.dt.floor("D")
    d["group"] = d.groupby(["account", "market", "isLong"]).ngroup()
    d["before"] = d.groupby("group").sizeInUsd.shift(1).fillna(0)
    step = (d.sizeInUsd - d.before).groupby([d.isLong, d.day]).sum().unstack(0).fillna(0).cumsum()
    print("open positions at entry size, million dollars: short, long")
    print((step.groupby(step.index.to_period("Q")).mean() * LEFT_OUT / 1e6).round(1).to_string())


main()
