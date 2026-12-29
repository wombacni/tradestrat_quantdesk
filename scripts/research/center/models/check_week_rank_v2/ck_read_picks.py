"""Steps 1 to 5 of the plan on 2025 and 2026, own code: which perpetuals each decision buys and
sells. No return is computed here."""

import json

import numpy as np
import pandas as pd
from ck_read_common import FIRST_DECISION, LAST_DECISION, SCRATCH, forecast_file, joined

BITCOIN_SEED = 20261225  # crypto_base: seed of the drawing of equal scores


def rank_row(x, use):
    """Rank among the used, finite values of one row, -1 to 1, equal values the mean rank."""
    out = np.full(len(x), np.nan, dtype=np.float32)
    k = np.flatnonzero(use & np.isfinite(x))
    if len(k) > 1:
        out[k] = 2 * (pd.Series(x[k]).rank(method="average").to_numpy() - 1) / (len(k) - 1) - 1
    elif len(k) == 1:
        out[k] = 0.0
    return out


def rolling(x, n, how, least=None):
    r = pd.DataFrame(x).rolling(n, min_periods=n if least is None else least)
    return getattr(r, how)().to_numpy()


def ordinal_ranks(x):
    """0.. by value, equal values in the order they stand, column by column."""
    order = np.argsort(x, axis=0, kind="stable")
    out = np.empty(x.shape)
    np.put_along_axis(
        out, order, np.broadcast_to(np.arange(len(x), dtype=float)[:, None], x.shape), axis=0
    )
    return out


def market_days(j, market):
    """Daily values of one market and rules 1 to 3 (history, volume, silence, trades)."""
    quote = np.nan_to_num(j.get(market, "quote")).T.astype(float)
    trades = np.nan_to_num(j.get(market, "trades")).T.astype(float)
    days = len(j.times) // 24
    traded = trades > 0
    cut = (days, 24, quote.shape[1])
    d_on = traded[: days * 24].reshape(cut).any(axis=1)
    d_quote = quote[: days * 24].reshape(cut).sum(axis=1)
    d_trades = trades[: days * 24].reshape(cut).sum(axis=1)
    volume, count = rolling(d_quote, 30, "median"), rolling(d_trades, 30, "median")
    silent = rolling((~traded).astype(float), 720, "sum")[23::24][:days]
    with np.errstate(invalid="ignore"):
        ok = (
            (rolling(d_on.astype(float), 30, "sum") == 30)
            & traded[23::24][:days]
            & (volume >= 5_000_000)
        )
        ok &= (silent <= 0.02 * 720) & (count >= 5000)
    return {
        "on": d_on,
        "quote": d_quote,
        "trades": d_trades,
        "volume": volume,
        "ok": ok,
        "hourly_quote": quote,
        "traded": traded,
    }


def level_of(close):
    return pd.DataFrame(close.astype(float)).ffill(limit=120).to_numpy()


def eligibility(j, say):
    """Day x spot coin: eligible at the midnight that ends the day, and that day's beta."""
    spot, um = market_days(j, "spot"), market_days(j, "um")
    assets = sorted(set(j.coins["spot"]["asset"]) | set(j.coins["um"]["asset"]))
    code = {a: i for i, a in enumerate(assets)}
    days, n_assets = len(spot["on"]), len(assets)
    total, some, above = (
        np.zeros((days, n_assets)),
        np.zeros((days, n_assets), bool),
        np.zeros((days, n_assets), bool),
    )
    for m, d in (("spot", spot), ("um", um)):
        for i, a in enumerate(j.coins[m]["asset"]):
            total[:, code[a]] += d["quote"][:, i]
            some[:, code[a]] |= d["on"][:, i]
            above[:, code[a]] |= d["ok"][:, i]
    med = rolling(np.where(some, total, np.nan), 90, "median", 30)
    med = np.where(above, med, np.nan)
    order = np.argsort(np.where(np.isfinite(med), -med, np.inf), axis=1, kind="stable")
    rank = np.empty((days, n_assets), int)
    np.put_along_axis(rank, order, np.broadcast_to(np.arange(n_assets), (days, n_assets)), axis=1)
    cls_asset = np.where(~np.isfinite(med), -1, np.where(rank < 20, 0, np.where(rank < 60, 1, 2)))
    mine = np.array([code[a] for a in j.coins["spot"]["asset"]])
    ok, volume = spot["ok"], spot["volume"]
    cls = np.where(ok, cls_asset[:, mine], -1)
    say("floor and classes")
    level = level_of(j.get("spot", "close").T)
    size = np.zeros(level.shape, np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        size[1:] = np.nan_to_num(np.abs(level[1:] / level[:-1] - 1))
    quote = spot["hourly_quote"].astype(np.float32)
    odd = np.zeros(ok.shape, bool)
    m, scale = (720 - 1) / 2, 720 * (720 * 720 - 1) / 12
    for t in range(29, days):
        cols = np.flatnonzero(np.isfinite(volume[t]) & (volume[t] >= 1_000_000))
        end = 24 * t + 24
        if not len(cols) or end < 720:
            continue
        a = ordinal_ranks(quote[end - 720 : end][:, cols]) - m
        b = ordinal_ranks(size[end - 720 : end][:, cols]) - m
        odd[t, cols] = (a * b).sum(axis=0) / scale < 0.10
    say("hourly volume against hourly move")
    with np.errstate(invalid="ignore", divide="ignore"):
        each = np.where(spot["trades"] > 0, spot["quote"] / spot["trades"], np.nan)
    usual = rolling(each, 30, "median")
    own = np.where(ok & (cls == 2), usual, np.nan)
    some_small = np.isfinite(own).any(axis=1)
    mid = np.full(days, np.nan)
    mid[some_small] = np.nanmedian(own[some_small], axis=1)
    with np.errstate(invalid="ignore"):
        rel = own / mid[:, None]
        odd |= (rel > 5) | (rel < 1 / 5)
    priced = np.isfinite(j.get("spot", "hs").T[23::24][:days])
    eligible = ok & priced & ~(ok & odd)
    # beta: 60 days of 4-hour returns against the mean coin that was eligible the day before
    four = level[3::4].astype(np.float32)
    r4 = np.full(four.shape, np.nan, np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        r4[1:] = four[1:] / four[:-1] - 1
    before = np.vstack([np.zeros((1, ok.shape[1]), bool), eligible[:-1]]).repeat(6, axis=0)
    usable = before[: len(r4)] & np.isfinite(r4[: len(before)])
    count = usable.sum(axis=1)
    with np.errstate(invalid="ignore"):
        market = np.where(
            count > 0,
            np.where(usable, r4[: len(before)], 0).sum(axis=1) / np.maximum(count, 1),
            np.nan,
        )
    y = r4[: len(before)].astype(float)
    pair = np.isfinite(y) & np.isfinite(market)[:, None]
    yy, xx = np.where(pair, y, 0.0), np.where(pair, np.nan_to_num(market)[:, None], 0.0)

    def window(v):
        c = np.vstack([np.zeros((1, v.shape[1])), np.cumsum(v, axis=0, dtype=float)])
        end = np.arange(days) * 6 + 5
        return c[end + 1] - c[np.maximum(end + 1 - 360, 0)]

    n, sx, sy, sxy, sxx = (window(v) for v in (pair.astype(float), xx, yy, xx * yy, xx * xx))
    with np.errstate(invalid="ignore", divide="ignore"):
        b = (sxy - sx * sy / n) / (sxx - sx * sx / n)
    b = np.where((n >= 120) & np.isfinite(b), b, 1.0)
    b = np.clip(b, 0.0, 3.0)
    beta = (b + 0.25 * (1 - b)).astype(np.float32)
    say("beta")
    return eligible, beta, level


def main():
    def say(x):
        print(x, flush=True)

    j = joined()
    times, names, z, ndim = forecast_file()
    keep = (times >= FIRST_DECISION) & (times <= LAST_DECISION)
    assert keep.all()
    say(
        f"forecast file: {len(times)} decisions, {len(names)} coins (values {ndim}-d); "
        f"tables {len(j.times)} hours, "
        f"holes {len(j.holes)}, jumps {len(j.jumps)}"
    )
    eligible, beta, level = eligibility(j, say)
    rows = j.times.get_indexer(times)
    assert (rows >= 0).all()
    day = (rows + 1) // 24 - 1
    # own volatility: hourly log returns of 30 days
    with np.errstate(invalid="ignore", divide="ignore"):
        lr = np.full(level.shape, np.nan)
        lr[1:] = np.log(level[1:]) - np.log(level[:-1])
    fin = np.isfinite(lr)
    c1 = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(np.where(fin, lr, 0), axis=0)])
    c2 = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(np.where(fin, lr * lr, 0), axis=0)])
    cn = np.vstack([np.zeros((1, lr.shape[1])), np.cumsum(fin, axis=0, dtype=float)])
    s1, s2, k = (c[rows + 1] - c[rows + 1 - 720] for c in (c1, c2, cn))
    with np.errstate(invalid="ignore", divide="ignore"):
        vol = np.where(
            k >= 240, np.sqrt(np.maximum(s2 - s1 * s1 / k, 0) / (k - 1)) * np.sqrt(24), np.nan
        )
    at = pd.Series(np.arange(len(j.coins["spot"])), j.coins["spot"]["coin"])[names].to_numpy()
    mine = eligible[day] & np.isfinite(vol)  # all spot coins of the tables
    file_use = np.isfinite(z["M0"]) & np.isfinite(z["M1"]) & np.isfinite(z["M2"])
    wide = np.zeros(mine.shape, bool)
    wide[:, at] = file_use
    elig = {
        "rows_in_file": int(file_use.sum()),
        "own_eligible": int(mine.sum()),
        "only_file": int((wide & ~mine).sum()),
        "only_own": int((mine & ~wide).sum()),
        "decisions_that_differ": int((wide != mine).any(axis=1).sum()),
        "coins_that_differ": int((wide != mine).any(axis=0).sum()),
    }
    say(f"eligibility against the forecast rows: {elig}")
    use = file_use
    vol, beta_d = vol[:, at], beta[day][:, at]
    # perpetuals of each coin, in the order of the table
    um_asset = j.coins["um"]["asset"].to_numpy()
    spot_asset = j.coins["spot"]["asset"].to_numpy()[at]
    um = j.filled()
    on = np.cumsum(np.nan_to_num(um["trades"]) > 0, axis=1)
    live = (on[:, rows] - on[:, rows - 24]) > 0  # perp x decision: traded in the 24 hours to h
    priced = np.isfinite(um["hs"][:, rows])
    pick = np.full(use.shape, -1)
    for c, a in enumerate(spot_asset):
        for p in np.flatnonzero(um_asset == a):
            free = (pick[:, c] < 0) & live[p] & use[:, c]
            pick[free, c] = p
    step4 = np.zeros(use.shape, bool)
    d, c = np.nonzero(pick >= 0)
    step4[d, c] = priced[pick[d, c], d]
    # steps 2 and 3
    noise = np.random.default_rng([BITCOIN_SEED, 77, 0]).random(use.shape)
    mix = np.full(use.shape, np.nan, np.float32)
    final = np.full(use.shape, np.nan, np.float32)
    top, low = np.zeros(use.shape, bool), np.zeros(use.shape, bool)
    tied = 0
    for t in range(len(times)):
        u = use[t]
        ranks = [rank_row(z[m][t], u) for m in ("M0", "M1", "M2")]
        mix[t] = np.mean(ranks, axis=0)
        k = np.flatnonzero(u)
        y = rank_row(mix[t], u)[k].astype(float) + 1e-5 * (noise[t, k] - 0.5)
        v = rank_row(vol[t], u)
        a = np.column_stack(
            [
                np.ones(len(k)),
                np.nan_to_num(v[k]),
                np.nan_to_num(v[k]) ** 2,
                np.nan_to_num(rank_row(beta_d[t], u)[k]),
            ]
        )
        coef = np.linalg.lstsq(a, y, rcond=None)[0]
        final[t, k] = y - a @ coef
        four = np.flatnonzero(step4[t])
        n = len(four)
        if n >= 20:
            order = np.argsort(final[t, four], kind="stable")
            place = np.empty(n, int)
            place[order] = np.arange(n)
            tile = place * 5 // n
            if (tile == 4).sum() >= 5 and (tile == 0).sum() >= 5:
                top[t, four[tile == 4]], low[t, four[tile == 0]] = True, True
            # equal mixed scores on both sides of a fifth: the drawing may decide there
            chosen = tile + 0
            for edge in (0, 4):
                inside = mix[t, four[chosen == edge]]
                outside = mix[t, four[chosen != edge]]
                if np.isin(inside, outside).any():
                    tied += 1
                    break
    perp_top = np.full(use.shape, -1)
    say(
        f"steps 1 to 4: {len(times)} decisions, {int(step4.sum())} coins of step 4; empty parts "
        f"{int((top.sum(axis=1) == 0).sum())}; "
        f"coins a side {top.sum(1).mean():.2f} / {low.sum(1).mean():.2f}; "
        f"decisions with equal mixed scores across a fifth's edge: {tied}"
    )
    del perp_top
    np.savez_compressed(
        SCRATCH / "read_picks.npz",
        times=times.to_numpy(),
        rows=rows,
        top=top,
        low=low,
        pick=pick,
        step4=step4,
        use=use,
        final=final,
        mix=mix,
        vol=vol.astype(np.float32),
        beta=beta_d,
        at=at,
    )
    (SCRATCH / "read_picks.json").write_text(
        json.dumps(
            {
                "eligibility": elig,
                "decisions": len(times),
                "step4": int(step4.sum()),
                "tied_edges": tied,
                "empty": int((top.sum(axis=1) == 0).sum()),
                "side_mean": float(top.sum(1).mean()),
            },
            indent=1,
        )
    )


if __name__ == "__main__":
    main()
