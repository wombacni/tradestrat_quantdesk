# ruff: noqa: E501
"""events_flow-r05, the head's second question, counts only: how many addresses use a coin, how many are new, on the drawn days. Same-day and past price at most, no later return.
Active = addresses that sent the coin that day. New = received it that day and did not appear with it on the earlier days of the block (four days cannot know more: an upper bound).
Left out in both: exchange wallets, their deposit addresses (90% of all they sent went to exchanges), addresses with 100 or more partners, the zero address."""
import numpy as np
import pandas as pd
from r05_flows import DAYS, OUT, STORE, ZERO, block, contracts, market, rank_r2, wallets


def main() -> None:
    days = (OUT / DAYS).read_text().split()
    c, X, M = contracts(), wallets(), market()
    t = pd.read_csv(STORE / "ext/cr_coinmetrics/ticker_map.csv").set_index("symbol").asset
    cm = pd.read_parquet(STORE / "ext/cr_coinmetrics/daily.parquet", columns=["asset", "day", "CapMrktEstUSD", "AdrActCnt"])
    cm["day"] = pd.to_datetime(cm.day).dt.tz_localize(None)
    cap, act = (cm.pivot_table(index="day", columns="asset", values=k) for k in ("CapMrktEstUSD", "AdrActCnt"))
    year_ago = np.log(M["px"].shift(1) / M["px"].shift(365))
    rows, pairs, per_day = [], set(), []
    for b in range(0, len(days), 4):
        x = block(days[b:b + 4], c)
        partners = pd.concat([x[["from", "to"]].set_axis(["a", "b"], axis=1), x[["to", "from"]].set_axis(["a", "b"], axis=1)]).drop_duplicates().groupby("a").size()
        sent = x.groupby(["from", "coin"]).amount.agg(["sum"])
        toex = x[x["to"].isin(set(X))].groupby(["from", "coin"]).amount.sum()
        dep = set((toex / sent["sum"].reindex(toex.index)).loc[lambda s: s >= .9].index.get_level_values(0))
        drop = set(X) | dep | set(partners.index[partners >= 100]) | {ZERO}
        both = pd.concat([x[["n", "coin", "from"]].set_axis(["n", "coin", "a"], axis=1), x[["n", "coin", "to"]].set_axis(["n", "coin", "a"], axis=1)]).drop_duplicates()
        first = both.groupby(["coin", "a"]).n.min()
        new_here = {(k[0], hash(k[1])) for k in first.index}
        per_day.append((days[b], len(both) / 4, len(new_here), len(new_here - pairs)))
        pairs |= new_here
        s = x[["n", "coin", "from"]].drop_duplicates()
        raw = s.groupby(["n", "coin"]).size()
        clean = s[~s["from"].isin(drop)].groupby(["n", "coin"]).size()
        r = x[["n", "coin", "to"]].drop_duplicates()
        r = r[~r["to"].isin(drop)]
        r["first"] = first.reindex(pd.MultiIndex.from_frame(r[["coin", "to"]])).to_numpy()
        new = r[r["first"] == r.n].groupby(["n", "coin"]).size()
        for n in (1, 2, 3):
            day = pd.Timestamp(days[b + n])
            for s_ in raw.loc[n].index:
                if s_ not in M["ok"].columns or not M["ok"].at[day, s_]:
                    continue
                a = t.get(s_)
                rows.append((day, days[b], n, s_, raw.get((n, s_), 0), clean.get((n, s_), 0), new.get((n, s_), 0), cap[a].get(day, np.nan) if a in cap else np.nan, act[a].get(day, np.nan) if a in act else np.nan, M["med"].at[day, s_], M["past"].at[day, s_], M["sd"].at[day, s_], M["ret"].at[day, s_], M["trade"].at[day, s_], year_ago.at[day, s_], int(M["ok"].loc[day].sum())))
    d = pd.DataFrame(rows, columns=["day", "block", "n", "coin", "raw", "active", "new", "cap", "cm", "med", "past", "sd", "ret", "trade", "year_ago", "list"])
    d.loc[d.cap <= 0, "cap"] = np.nan
    y = d.day.dt.year
    print("coins on the list a day, by year:", d.groupby("day").list.first().groupby(lambda q: q.year).mean().round(0).to_dict(), "| with a market value that day:", d[d.cap.notna()].groupby("day").size().groupby(lambda q: q.year).mean().round(0).to_dict(), "| and 20 or more active senders:", d[d.cap.notna() & (d.active >= 20)].groupby("day").size().groupby(lambda q: q.year).mean().round(0).to_dict())
    print("active senders a coin and day, quarter, middle, upper quarter:", {k: np.nanquantile(g.active, [.25, .5, .75]).round(0).tolist() for k, g in d.groupby(y)}, "| new in the block on its last day, middle:", d[d.n == 3].groupby(y).new.median().to_dict())
    print(f"senders left after exchanges, deposit addresses and hubs are taken out: {d.active.sum() / d.raw.sum():.0%}; middle coin {(d.active / d.raw).median():.0%}")
    z = d[d.cm > 0]
    print("against Coin Metrics' active addresses (senders and receivers):", z.coin.nunique(), "coins, rank correlation with the senders here", round(z[["raw", "cm"]].corr("spearman").iloc[0, 1], 2), "| ratio, middle", round((z.raw / z.cm).median(), 2))
    d["value"], d["fresh"] = d.active / d.cap, d.new / d.cap
    for k in ("value", "fresh"):
        w = d.pivot_table(index="block", columns=["n", "coin"], values=k)
        lag = [(i, j, np.nanmean([w.loc[q, i].corr(w.loc[q, j], method="spearman") for q in w.index])) for i, j in ((1, 2), (2, 3), (1, 3))]
        m = d[d.n == 1].pivot_table(index="block", columns="coin", values=k)
        far = [m.iloc[i].corr(m.iloc[i + 1], method="spearman") for i in range(len(m) - 1)]
        r2, sp = [], []
        for _, g in d.groupby("day"):
            q = g.assign(y=g[k], busy=g.trade / g.med, turn=g.med / g.cap)[["y", "med", "past", "sd", "ret", "busy"]].dropna()
            q2 = g.assign(y=g[k], turn=g.med / g.cap)[["y", "cap", "turn", "year_ago", "past", "sd"]].dropna()
            if len(q) >= 25:
                r2.append((rank_r2(q), rank_r2(q2) if len(q2) >= 25 else np.nan))
                sp.append(g.assign(y=g[k], turn=g.med / g.cap)[["y", "cap", "turn", "year_ago", "past", "sd", "ret"]].corr("spearman")["y"].drop("y"))
        r2 = np.nanmean(np.array(r2), axis=0)
        print(f"{k}: rank correlation from one day to the next {lag[0][2]:.2f}, {lag[1][2]:.2f}, over two days {lag[2][2]:.2f}, from block to block {np.nanmean(far):.2f} | explained by price and trade {r2[0]:.2f}, with market value, turnover and the past year {r2[1]:.2f} | rank correlations:", pd.DataFrame(sp).mean().round(2).to_dict())
    p = pd.DataFrame(per_day, columns=["block", "pairs a day", "pairs in the block", "not seen in an earlier block"])
    print("\npairs of address and coin\n" + p.to_string(index=False))
    print("different pairs on all drawn days:", len(pairs), "| at 12 bytes each, megabytes:", round(len(pairs) * 12 / 1e6, 1))


if __name__ == "__main__":
    main()
