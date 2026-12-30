# ruff: noqa: E501
"""events_flow-r03: independent recomputation of form A of the screen on takeovers seen in the price.

Written from "Plan of the screen" (rounds/events_flow-r03.md) and `signals()` of r03_count.py as wording.
Nothing after 31 December 2009 is read. Prints statistics only; daily series go to the local store.

    QUANTDESK_STORE=... PYTHONPATH=. python scripts/research/center/events_flow/check_deal_pins.py
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from numpy.lib.stride_tricks import sliding_window_view

STORE = Path(os.environ["QUANTDESK_STORE"])
PANEL = STORE / "ext/sharadar/panel"
OUT = STORE / "nl_results/center/ef_deal_pins_check"
LAST = pd.Timestamp("2009-12-31")
HEAD = dict(days=15, collapse=0.25, rng=0.03)
NO_SALE_COST = ("paid", "deal_terms_unknown", "deal_pattern")


def load() -> dict:
    lines = pd.read_parquet(PANEL / "lines.parquet", columns=["sec", "common", "unit"])
    secs = np.sort(lines.sec[lines.common & ~lines.unit].to_numpy())
    parts = []
    for year in range(1998, LAST.year + 1):
        x = pq.read_table(PANEL / "days" / f"{year}.parquet",
                          columns=["date", "sec", "ret", "usd", "price", "mark", "primary"])
        x = x.to_pandas(date_as_object=False)
        x = x[np.isin(x.sec, secs)]
        dates = np.unique(x.date.to_numpy())
        r = np.searchsorted(dates, x.date.to_numpy())
        c = np.searchsorted(secs, x.sec.to_numpy())
        out = {}
        for key, fill, dtype in (("ret", np.nan, np.float32), ("usd", np.nan, np.float32),
                                 ("price", np.nan, np.float32), ("mark", 8, np.uint8),
                                 ("primary", False, bool)):
            a = np.full((len(dates), len(secs)), fill, dtype)
            a[r, c] = x[key].to_numpy()
            out[key] = a
        parts.append((dates, out))
    d = {k: np.concatenate([p[1][k] for p in parts]) for k in parts[0][1]}
    d["dates"] = pd.DatetimeIndex(np.concatenate([p[0] for p in parts]))
    assert d["dates"].max() <= LAST
    d["secs"] = secs
    d["main"] = d["primary"] & ((d["mark"] & 16) == 0)
    with np.errstate(all="ignore"):
        share = np.where(d["main"] & (d["price"] >= 1), np.clip(d["ret"], -0.5, 0.5), np.nan)
        d["market"] = np.nanmedian(share, axis=1).astype(np.float64)
    d["jumped"] = (d["ret"] - d["market"][:, None]) >= 0.10
    # the last session with a row, per line
    has = ~np.isnan(d["price"])
    d["last"] = np.where(has.any(0), len(has) - 1 - np.argmax(has[::-1], axis=0), -1)
    return d


def jumps(d: dict) -> list[tuple]:
    """Days that qualify as the first day of a deal: (line, day, past swing)."""
    out = []
    for j, c in zip(*np.nonzero(d["jumped"] & d["main"]), strict=True):
        if j < 61:
            continue
        pre = d["ret"][j - 60:j, c].astype(np.float64)
        if np.isnan(pre).any():
            continue
        if not d["usd"][j, c] >= 3.0 * float(np.median(d["usd"][j - 60:j, c])):
            continue
        out.append((int(c), int(j), float(pre.std())))
    return out


def pins(d: dict, found: list[tuple], days: int, collapse: float, rng: float) -> pd.DataFrame:
    """First calm close of each jump; `again` marks a line that signalled less than 250 sessions before."""
    n = len(d["dates"])
    rows = []
    for c, j, sd0 in found:
        first, stop = j + 1 + days, min(j + 61, n)
        if first >= stop:
            continue
        lo = first - days + 1
        w = sliding_window_view(d["ret"][lo:stop, c].astype(np.float64), days)
        t = np.arange(first, stop)
        broken = np.isnan(w).any(1) | (np.cumsum(d["jumped"][j + 1:stop, c]) > 0)[first - j - 1:]
        end = int(np.argmax(broken)) if broken.any() else len(t)
        if not end:
            continue
        w, t = w[:end], t[:end]
        path = np.cumprod(1 + w, axis=1)
        calm = (path.max(1) / path.min(1) - 1 <= rng) & (w.std(1) <= collapse * sd0)
        for k in np.flatnonzero(calm):
            s = int(t[k])
            window = slice(s - days + 1, s + 1)
            if not d["main"][s, c] or (d["mark"][window, c] & 8).any() or d["price"][s, c] < 3.0:
                continue
            usd = float(np.median(d["usd"][window, c]))
            if usd < 1e6:
                continue
            rows.append((c, j, s, usd, float(w[k].std())))
            break
    x = pd.DataFrame(rows, columns=["c", "j", "t", "usd", "sd"]).sort_values(["c", "t"], ignore_index=True)
    again = (x.c == x.c.shift()) & (x.t - x.t.shift() < 250)
    x["year"] = d["dates"].year.to_numpy()[x.t.to_numpy()]
    x = x[~again & (x.year >= 1999) & (x.year <= 2009)]
    return x.reset_index(drop=True)


def endings(d: dict, how: str) -> dict:
    """line -> (return on the session after the last price, sale charged)."""
    e = pq.read_table(PANEL / "ends.parquet", filters=[("last", "<=", LAST.to_pydatetime())]).to_pandas()
    col = {s: i for i, s in enumerate(d["secs"])}
    out = {}
    for row in e.itertuples():
        if row.sec not in col:
            continue
        r = float(row.sharadar_strict_v1)
        if how in ("headline", "takeover_last") and row.reason == "paid":
            known = row.payment == "known" and abs(row.paid_share - 1) <= 0.05
            r = float(row.paid_share) - 1 if known else 0.0
        if how == "takeover_last" and row.reason in ("paid", "deal_terms_unknown"):
            r = 0.0
        if how == "reason_v1":
            r = float(row.sharadar_reason_v1)
        if how == "last_price":
            r = 0.0
        out[col[row.sec]] = (r, row.reason not in NO_SALE_COST, row.reason)
    return out


def side_cost(date: pd.Timestamp, double: bool) -> float:
    return (0.0016 if date.year <= 2002 else 0.0011) * (2 if double else 1)


def account(d: dict, x: pd.DataFrame, ends: dict, rf: np.ndarray, double: bool = False,
            next_day: bool = False) -> tuple:
    """Form A day by day. Returns daily values from the first session of 1999 and one row a case.

    `next_day`: place and money of a sale at the 250th session are free only from the next session, and
    a share that does not trade on that day is sold at its next trade (the quant's reading)."""
    dates, ret, mark, last = d["dates"], d["ret"], d["mark"], d["last"]
    start = int(np.searchsorted(dates, np.datetime64("1999-01-01")))
    orders: dict[int, list] = {}
    for i, row in enumerate(x.itertuples()):
        orders.setdefault(row.t + 1, []).append((row.t, -row.usd, row.c, i, 0))
    cash, value, open_ = 100_000.0, 100_000.0, {}
    values, invested, nheld, cases = [], [], [], {}
    for day in range(start, len(dates)):
        cost = side_cost(dates[day], double)
        cash *= 1 + rf[day]
        sold = 0.0
        for i in list(open_):
            p = open_[i]
            c = p["c"]
            if day > last[c]:                       # booked ending
                r, charged, reason = ends[c]
                got = p["v"] * (1 + r)
                cash += got * (1 - cost * charged)
                cases[i].update(exit=day, how=reason, received=got, sale_cost=got * cost * charged,
                                booked=p["v"] * r)
                del open_[i]
                continue
            p["v"] *= 1 + float(ret[day, c])
            due = day - p["buy"] == 250
            if next_day:
                due = day - p["buy"] >= 250 and not mark[day, c] & 8
            if due and next_day:
                sold += p["v"] * (1 - cost)
                p["sold"] = True
            elif due:
                cash += p["v"] * (1 - cost)
                cases[i].update(exit=day, how="250th", received=p["v"], sale_cost=p["v"] * cost, booked=0.0)
                del open_[i]
            if due and next_day:
                cases[i].update(exit=day, how="250th", received=p["v"], sale_cost=p["v"] * cost, booked=0.0)
        for t, neg_usd, c, i, tried in sorted(orders.pop(day, [])):
            tradable = day <= last[c] and not mark[day, c] & (8 | 16)
            if not tradable:
                if day < last[c] and tried < 4:      # sessions t+1 to t+5
                    orders.setdefault(day + 1, []).append((t, neg_usd, c, i, tried + 1))
                continue
            stake = min(value / 20, cash / (1 + cost))
            if len(open_) >= 20 or stake <= 1e-6:
                continue
            cash -= stake * (1 + cost)
            open_[i] = dict(c=c, buy=day, v=stake)
            cases[i] = dict(i=i, c=c, t=t, buy=day, stake=stake, share=stake / value, buy_cost=stake * cost,
                            exit=-1, how="open", received=np.nan, sale_cost=0.0, booked=0.0)
        for i in [i for i, p in open_.items() if p.get("sold")]:
            del open_[i]
        cash += sold
        held = sum(p["v"] for p in open_.values())
        value = cash + held
        assert cash > -1e-6 and np.isfinite(value)
        values.append(value)
        invested.append(held / value)
        nheld.append(len(open_))
    for i, p in open_.items():
        cases[i].update(received=p["v"])
    k = pd.DataFrame(cases.values())
    daily = pd.DataFrame({"value": values, "invested": invested, "held": nheld}, index=dates[start:])
    return daily, k


def monthly(series: pd.Series) -> pd.Series:
    return (1 + series).groupby(series.index.to_period("M")).prod() - 1


def newey_west(y: np.ndarray, x: np.ndarray, lags: int = 3) -> tuple[np.ndarray, np.ndarray]:
    x = np.column_stack([np.ones(len(y)), x])
    b = np.linalg.lstsq(x, y, rcond=None)[0]
    u = x * (y - x @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(x.T @ x)
    return b, np.sqrt(np.diag(inv @ s @ inv))


def measures(daily: pd.DataFrame, french: pd.DataFrame) -> dict:
    v = daily.value
    r = v / v.shift(fill_value=100_000.0) - 1
    f = french.loc[:LAST]
    bills = monthly(f.rf.loc[r.index])
    excess = monthly(r) - bills
    market = monthly(f.mkt_rf + f.rf) - monthly(f.rf)
    both = np.column_stack([market.loc[excess.index], market.shift(1).loc[excess.index]])
    b, se = newey_west(excess.to_numpy(), both)
    peak = np.maximum(v.cummax(), 100_000.0)
    error = excess.std() / np.sqrt(len(excess))
    return dict(months=len(excess), mean_pct=100 * excess.mean(), error_pct=100 * error,
                t=excess.mean() / error, sharpe=excess.mean() / excess.std() * np.sqrt(12),
                intercept_pct=100 * b[0], intercept_error_pct=100 * se[0], beta0=b[1], beta1=b[2],
                end_value=float(v.iloc[-1]), largest_loss_pct=100 * float((v / peak - 1).min()),
                mean_2002_2009_pct=100 * excess[excess.index.year >= 2002].mean(),
                invested_pct=100 * float(daily.invested.mean()), held=float(daily.held.mean()))


def calm_comparison(d: dict, x: pd.DataFrame, ends: dict, cases: pd.DataFrame) -> dict:
    """Point 7. Every signal that could be bought, over its own days, whether it found a place or not."""
    ret, mark, last, main, price = d["ret"], d["mark"], d["last"], d["main"], d["price"]
    n = len(d["dates"])
    placed = set(cases.i)
    rows = []
    for i, row in enumerate(x.itertuples()):
        t, c = row.t, row.c
        buy = next((b for b in range(t + 1, min(t + 6, n)) if b <= last[c] and not mark[b, c] & 24), None)
        if buy is None:
            continue
        if last[c] < n - 1 and last[c] + 1 <= buy + 250:
            exit_, sold = int(last[c]) + 1, True
        elif buy + 250 <= n - 1:
            exit_, sold = buy + 250, True
        else:
            exit_, sold = n - 1, False

        def gain(col: int, buy=buy, exit_=exit_, sold=sold) -> float:
            stop = int(min(exit_, last[col]))
            g = float(np.prod(1 + ret[buy + 1:stop + 1, col].astype(np.float64)))
            charged = sold
            if last[col] < exit_:
                r, charged, _ = ends[col]
                g *= 1 + r
            return (g * (1 - side_cost(d["dates"][exit_], False) * charged) - 1
                    - side_cost(d["dates"][buy], False))

        window = slice(t - 14, t + 1)
        cand = np.flatnonzero(main[t] & (price[t] >= 3) & ~((mark[window] & 8) != 0).any(0)
                              & ~d["jumped"][t - 74:t + 1].any(0))
        cand = cand[cand != c]
        usd = np.median(d["usd"][window][:, cand], axis=0)
        keep = usd >= 1e6
        cand, usd = cand[keep], usd[keep]
        sd = ret[window][:, cand].astype(np.float64).std(0)
        keep = ~np.isnan(sd) & (last[cand] >= buy) & ((mark[buy, cand] & 24) == 0)
        cand, usd, sd = cand[keep], usd[keep], sd[keep]
        rank_sd = pd.Series(np.append(sd, row.sd)).rank().to_numpy()
        rank_usd = pd.Series(np.append(usd, row.usd)).rank().to_numpy()
        dist = np.abs(rank_sd[:-1] - rank_sd[-1]) + np.abs(rank_usd[:-1] - rank_usd[-1])
        five = cand[np.argsort(dist, kind="stable")[:5]]
        rows.append((i in placed, gain(c), float(np.mean([gain(int(k)) for k in five])), len(five)))
    k = pd.DataFrame(rows, columns=["placed", "pin", "calm", "n"])
    out = {}
    for name, part in (("all", k), ("placed", k[k.placed])):
        diff = part.pin - part.calm
        out[name] = dict(cases=len(part), pin_pct=100 * part.pin.mean(), calm_pct=100 * part.calm.mean(),
                         difference_pct=100 * diff.mean())
    return out


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    d = load()
    french = pd.read_parquet(STORE / "ext/french/daily.parquet", columns=["mkt_rf", "rf"],
                             filters=[("date", "<=", LAST)]).loc["1998-01-01":]
    rf = french.rf.reindex(d["dates"])
    assert not rf[d["dates"] >= "1999-01-01"].isna().any()
    rf = rf.fillna(0.0).to_numpy()
    found = jumps(d)
    x = pins(d, found, **HEAD)
    res = dict(pins=len(x), pins_by_year=x.year.value_counts().sort_index().to_dict())
    print("pins", res["pins"], res["pins_by_year"], flush=True)

    ends = endings(d, "headline")
    daily, cases = account(d, x, ends, rf)
    res["places_filled"] = len(cases)
    res["filled_below_1pct_stake"] = int((cases.share < 0.01).sum())
    res["headline"] = measures(daily, french)
    pnl = (cases.received - cases.sale_cost - cases.stake - cases.buy_cost) / cases.stake
    res["mean_gain_a_case_pct"] = 100 * float(pnl.mean())
    res["ends"] = cases.how.value_counts().to_dict()
    res["booked_beyond_last_price_dollars"] = float(cases.booked.sum())
    daily.to_parquet(OUT / "daily_A.parquet")
    d2, _ = account(d, x, ends, rf, double=True)
    res["double_cost"] = measures(d2, french)
    for how in ("takeover_last", "believed_30", "reason_v1", "last_price"):
        other, _ = account(d, x, endings(d, how), rf)
        res[how] = measures(other, french)
    print(json.dumps(res, indent=1, default=float), flush=True)

    # the quant's reading of the sale at the 250th session, in place of mine
    other, kn = account(d, x, ends, rf, next_day=True)
    res["next_day"] = measures(other, french) | dict(filled=len(kn))
    for how in ("takeover_last", "believed_30", "reason_v1", "last_price"):
        res["next_day_" + how] = measures(account(d, x, endings(d, how), rf, next_day=True)[0], french)
    res["next_day_double"] = measures(account(d, x, ends, rf, double=True, next_day=True)[0], french)
    res["next_day_calm"] = calm_comparison(d, x, ends, kn)
    other.to_parquet(OUT / "daily_A_next_day.parquet")

    near = []
    for days in (10, 15, 20):
        for collapse in (0.25, 1 / 3):
            for rng in (0.02, 0.03, 0.05):
                if (days, collapse, rng) == (15, 0.25, 0.03):
                    continue
                y = pins(d, found, days, collapse, rng)
                dn, kn = account(d, y, ends, rf)
                m = measures(dn, french)
                m2 = measures(account(d, y, ends, rf, next_day=True)[0], french)
                near.append(dict(days=days, collapse=round(collapse, 3), rng=rng, pins=len(y),
                                 filled=len(kn), mean_pct=m["mean_pct"], sharpe=m["sharpe"],
                                 next_day_pct=m2["mean_pct"]))
    near = pd.DataFrame(near)
    res["neighbours"] = near.to_dict("records")
    res["neighbour_mean_pct"] = float(near.mean_pct.mean())
    res["neighbour_by_days_pct"] = near.groupby("days").mean_pct.mean().to_dict()
    res["neighbour_mean_next_day_pct"] = float(near.next_day_pct.mean())
    print(near.round(4).to_string(index=False))
    print("neighbour mean", res["neighbour_mean_pct"], res["neighbour_by_days_pct"],
          "next day", res["neighbour_mean_next_day_pct"], flush=True)
    print(json.dumps({k: v for k, v in res.items() if k.startswith("next_day")}, indent=1, default=float))

    res["calm"] = calm_comparison(d, x, ends, cases)
    print("calm", res["calm"])
    (OUT / "figures.json").write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
