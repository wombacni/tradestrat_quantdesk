"""The sister books marked hourly, the regression, rank correlations, the money check, days and
coins left out."""

import json

import crypto_books as cb
import crypto_signals as cs
import numpy as np
import pandas as pd
from bench.stats import newey_west_alpha
from common import BETA_SEED, DEV, SCRATCH
from engine import JUDGE, Market
from prep import apply_fill, holes
from select_coins import Data

HOUR = pd.Timedelta(hours=1)


def raw_filled():
    """Hourly close (carried), funding of all 395 contracts on the filled tables."""
    coins = pd.read_csv(DEV / "coins.csv")
    cu, cq = coins[coins.market == "um"], coins[coins.market == "spot"]
    code = {a: n for n, a in enumerate(sorted(coins["asset"].unique()))}
    um = {
        n: np.load(DEV / f"um_60/{n}.npy").astype(np.float32)
        for n in ("open", "high", "low", "close", "trades", "hs", "funding")
    }
    spot = {
        n: np.load(DEV / f"spot_60/{n}.npy", mmap_mode="r")
        for n in ("open", "high", "low", "close", "trades")
    }
    um_times = pd.date_range("2020-01-01 01:00", "2025-01-01 00:00", freq="h")
    spot_times = pd.date_range(end="2025-01-01 00:00", periods=spot["close"].shape[1], freq="h")
    spec, found = holes(
        um["close"],
        um["trades"],
        spot["close"],
        spot["trades"],
        np.array([code[a] for a in cu.asset]),
        np.array([code[a] for a in cq.asset]),
        um_times,
        spot_times,
    )
    assert found == [48, 49]
    apply_fill(spec, um, spot)
    close = (
        pd.DataFrame(np.where(um["trades"] > 0, um["close"], np.nan).T.astype(float))
        .ffill()
        .to_numpy()
    )
    return um_times, list(cu.coin), close, um["funding"].T.astype(float)


def hourly_book(w, P, hour, times, names, close, funding):
    """One part of a sister book, hour by hour: hourly net as a share of capital, and its daily
    check."""
    w = w.reindex(columns=names).fillna(0.0)
    days = w.index
    has = P["close"].reindex(columns=names).notna().to_numpy()
    side = 5e-4 + P["hs"].reindex(columns=names).ffill(limit=5).fillna(20e-4).to_numpy()
    wv = w.to_numpy()
    rows = times.get_indexer(days + pd.Timedelta(hours=hour + 1))
    price, fund, cost = (np.zeros(len(times)) for _ in range(3))
    before = None
    for d in range(len(days)):
        f0 = rows[d]
        if f0 < 0:
            break
        f1 = rows[d + 1] if d + 1 < len(days) and rows[d + 1] >= 0 else len(times) - 1
        if before is not None:
            cost[f0] += float(np.nansum(np.abs(wv[d] - before) * side[d]))
        before = wv[d]
        held = np.flatnonzero((wv[d] != 0) & has[d])
        if f1 > f0:
            step = (close[f0 + 1 : f1 + 1][:, held] - close[f0:f1][:, held]) / close[f0, held]
            price[f0 + 1 : f1 + 1] += np.nan_to_num(step) @ wv[d, held]
            fund[f0 + 1 : f1 + 1] -= (
                funding[f0 + 1 : f1 + 1][:, np.flatnonzero(wv[d])] @ wv[d, np.flatnonzero(wv[d])]
            )
    return price, fund, cost, rows


def sisters(times, names, close, funding):
    out, check = {}, 0.0
    for hour in (0, 6, 12, 18):
        P = cs.load(SCRATCH / f"panel_filled_{hour}", "2024-12-31")
        R = cs.returns(P)
        W, _ = cb.raw_weights(P)
        for k, raw in W.items():
            w = cb.scaled(raw, P, R)
            price, fund, cost, rows = hourly_book(w, P, hour, times, names, close, funding)
            ref = cs.book(w, P, R)
            for d in range(400, len(w) - 3):  # hourly sums against her daily book
                a, b = rows[d], rows[d + 1]
                got = price[a + 1 : b + 1].sum() + fund[a + 1 : b + 1].sum() - cost[a]
                check = max(check, abs(got - ref.net.iloc[d]))
            net = pd.Series(price + fund - cost, index=(times - HOUR).normalize())
            out.setdefault(k, []).append(net.groupby(level=0).sum())
    return {k: sum(v) / 4 for k, v in out.items()}, check


def outcome(mk, contracts, row):
    """Fill to fill seven days later less funding, per contract; NaN without entry. None beyond
    the tables."""
    if row + 170 >= mk.T:
        return None
    f = np.full(len(contracts), np.nan)
    for n, c in enumerate(contracts):
        if not mk.traded[c, row + 2]:
            continue
        x = row + 170
        while x < mk.T and not mk.traded[c, x]:
            x += 1
        end = mk.open[c, x] if x < mk.T else mk.close[c, -1]
        stop = x if x < mk.T else mk.last[c] + 1  # no funding after the last trade of an ended coin
        f[n] = end / mk.open[c, row + 2] - 1 - mk.funding[c, row + 2 : stop].sum()
    return f


def spearman(a, b):
    ok = np.isfinite(a) & np.isfinite(b)
    return pd.Series(a[ok]).rank().corr(pd.Series(b[ok]).rank())


def main():
    out = {}
    times, names, close, funding = raw_filled()
    books, check = sisters(times, names, close, funding)
    out["sister_hourly_against_daily_largest_gap"] = check
    main_daily = pd.read_parquet(SCRATCH / "series_main.parquet")["3 main"]
    net = main_daily.net.loc[JUDGE[0] : JUDGE[1]]

    data = Data()
    mk = Market(data)
    at = {t: n for n, t in enumerate(data.dec)}
    coin = []
    for day in net.index:
        n = at[day]
        r0 = data.row[n]
        r1 = r0 + 24
        cc = data.chosen[n][data.step4[n]]
        coin.append(
            np.mean(
                mk.close[cc, r1] / mk.close[cc, r0]
                - 1
                - mk.funding[cc, r0 + 1 : r1 + 1].sum(axis=1)
            )
        )
    coin = pd.Series(coin, index=net.index)
    X = pd.DataFrame(
        {
            "neutral": books["neutral"].reindex(net.index),
            "trend": books["trend"].reindex(net.index),
            "mean_coin": coin,
        }
    )
    assert not X.isna().any().any()
    week = net.index - pd.to_timedelta(net.index.dayofweek, unit="D")
    whole = pd.Series(1, index=week).groupby(level=0).sum()
    whole = whole[whole == 7].index
    y = net.groupby(week).sum().loc[whole]
    Xw = X.groupby(week).sum().loc[whole]
    fit = newey_west_alpha(y, Xw, lags=4, ppy=52)
    alpha_year = fit["alpha_per_period"] * 365 / 7
    out["regression"] = {
        "weeks": len(y),
        "first": str(whole[0].date()),
        "constant_week": fit["alpha_per_period"],
        "constant_year": alpha_year,
        "t": fit["t_alpha"],
        "betas": fit["betas"],
        "t_betas": fit["t_betas"],
        "r2": fit["r2"],
        "share_of_main": alpha_year / (net.mean() * 365),
    }
    gross = main_daily.gross.loc[JUDGE[0] : JUDGE[1]]
    out["own_beta"] = float(np.cov(gross, coin)[0, 1] / coin.var())

    def sr(v):
        return float(v.mean() / v.std() * 365**0.5)

    btc = list(data.g["um_names"]).index(
        next(c for c in data.g["um_names"] if c.startswith("BTCUSDT/"))
    )
    bc = pd.Series(
        [
            mk.close[btc, data.row[at[d]] + 24] / mk.close[btc, data.row[at[d]]] - 1
            for d in net.index
        ],
        index=net.index,
    )
    for name, v in (
        ("neutral", X.neutral),
        ("trend", X.trend),
        ("mean_coin", coin),
        ("bitcoin", bc),
    ):
        out[f"beside_{name}"] = {
            "ret": float(v.mean() * 365),
            "sharpe": sr(v),
            "corr_main": float(v.corr(net)),
        }

    # ---- ten best days, three best coins
    ten = net.sort_values(ascending=False).iloc[10:]
    out["without_ten_days"] = float(ten.mean() * 365)
    contrib = pd.read_parquet(SCRATCH / "contrib_main.parquet").loc[JUDGE[0] : JUDGE[1]]
    asset = data.g["assets"][data.g["um_asset"]]
    by = contrib.T.groupby(asset).sum().T
    assert np.allclose(by.sum(axis=1), net, atol=1e-9)
    best = by.sum().sort_values(ascending=False).head(3)
    left = net - by[best.index].sum(axis=1)
    out["three_coins"] = {
        "names": list(best.index),
        "sum_of_their_daily": [float(v) for v in best],
        "ret_without": float(left.mean() * 365),
        "share_of_main": float(left.mean() / net.mean()),
    }

    # ---- ranking by year and the rank test
    final = np.load(SCRATCH / "final.npy")
    pr = np.load(SCRATCH / "trees_score.npy")
    common = np.load(SCRATCH / "common.npy")
    rho, pair = {}, {}
    for n, when in enumerate(data.dec):
        js = np.flatnonzero(data.step4[n])
        f = outcome(mk, data.chosen[n, js], data.row[n])
        if f is None:
            continue
        y_ = f - data.g["beta"][n, js] * np.nanmean(f)
        rho[when] = spearman(final[n, js], y_)
        if when.hour == 0 and pd.Timestamp("2022-01-08") <= when <= pd.Timestamp("2024-12-29"):
            sel = common[n, js] & np.isfinite(pr[n, js])
            if sel.sum() >= 3:
                pair[when] = (
                    spearman(data.g["mix_yearly"][n, js][sel], y_[sel]),
                    spearman(pr[n, js][sel], y_[sel]),
                )
    rho = pd.Series(rho)
    out["rank_by_year"] = {int(k): float(v.mean()) for k, v in rho.groupby(rho.index.year)}
    out["rank_decisions"] = len(rho)
    p = pd.DataFrame(pair, index=["ours", "hers"]).T
    d = p.ours - p.hers
    wk = d.groupby(d.index - pd.to_timedelta(d.index.dayofweek, unit="D")).mean().to_numpy()
    rng = np.random.default_rng(BETA_SEED)
    k = int(np.ceil(len(wk) / 4))
    starts = rng.integers(0, len(wk), size=(10000, k))
    idx = ((starts[:, :, None] + np.arange(4)) % len(wk)).reshape(10000, -1)[:, : len(wk)]
    means = wk[idx].mean(axis=1)
    out["rank_test"] = {
        "ours": float(p.ours.mean()),
        "hers": float(p.hers.mean()),
        "weeks": len(wk),
        "difference": float(wk.mean()),
        "p": float((means <= 0).mean()),
    }

    # ---- parts against the published outcome (00:00, unfilled)
    raw = Data(filled=False)
    mkr = Market(raw)
    picks_top = raw.fifths(final, raw.step4)
    from crypto_base import readings as rd

    top, low = rd.outer(final, raw.step4 & np.isfinite(final))
    mid = {int(k_): m for m, k_ in enumerate(raw.g["mid"])}
    f_pub = raw.g["f_perp_mid"]
    gaps, gaps_filled = [], []
    count = {"parts": 0, "coin_parts": 0, "unfilled": 0, "late_exits": 0, "ended": 0}
    for n, when in enumerate(raw.dec):
        if when.hour or raw.row[n] + 170 >= mkr.T or when not in picks_top:
            continue
        r = raw.row[n]
        gain, pub, gain_f, pub_f = 0.0, 0.0, 0.0, 0.0
        for sign, mask in ((1, top[n]), (-1, low[n])):
            js = np.flatnonzero(mask)
            g_, filled = np.zeros(len(js)), np.zeros(len(js), dtype=bool)
            for i, j in enumerate(js):
                c = raw.chosen[n, j]
                count["coin_parts"] += 1
                if not mkr.traded[c, r + 2]:
                    count["unfilled"] += 1
                    continue
                x = r + 170
                while x < mkr.T and not mkr.traded[c, x]:
                    x += 1
                if x > r + 170:
                    count["ended" if x >= mkr.T else "late_exits"] += 1
                end = mkr.open[c, x] if x < mkr.T else mkr.close[c, -1]
                o = mkr.open[c, r + 2]
                stop = x if x < mkr.T else mkr.last[c] + 1
                g_[i] = (
                    end / o
                    - 1
                    - float(mkr.close[c, r + 2 : stop] @ mkr.funding[c, r + 2 : stop]) / o
                )
                filled[i] = True
            f = f_pub[mid[n], js].astype(float)
            gain += sign * g_.sum() / len(js)
            pub += sign * np.nanmean(f)
            gain_f += sign * g_[filled].mean()
            pub_f += sign * np.nanmean(f[filled])
        count["parts"] += 1
        gaps.append(gain - pub)
        gaps_filled.append(gain_f - pub_f)
    g_, gf = np.array(gaps), np.array(gaps_filled)
    out["money"] = count | {
        "signed_mean_bp_day": float(np.nanmean(g_) / 7 * 1e4),
        "mean_size_bp_day": float(np.nanmean(np.abs(g_)) / 7 * 1e4),
        "largest_bp_day": float(np.nanmax(np.abs(g_)) / 7 * 1e4),
        "filled_only_signed_bp_day": float(np.nanmean(gf) / 7 * 1e4),
    }
    print(json.dumps(out, indent=1))
    (SCRATCH / "rest.json").write_text(json.dumps(out))
    pd.DataFrame({"neutral": X.neutral, "trend": X.trend, "mean_coin": coin}).to_parquet(
        SCRATCH / "regressors.parquet"
    )


if __name__ == "__main__":
    main()
