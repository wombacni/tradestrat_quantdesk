"""The checker's own book: steps 6 to 13 and the safe form, hour by hour over the perpetual rows."""

import numpy as np
import pandas as pd

HOUR = pd.Timedelta(hours=1)
LAST_DECISION = pd.Timestamp("2024-12-31 20:00")
JUDGE = (pd.Timestamp("2022-01-08"), pd.Timestamp("2024-12-31"))


class Market:
    def __init__(self, data):
        self.times = data.times
        um = data.um
        self.n, self.T = um["close"].shape
        self.traded = um["trades"] > 0
        self.open = um["open"].astype(float)
        self.high = um["high"].astype(float)
        self.low = um["low"].astype(float)
        close = pd.DataFrame(np.where(self.traded, um["close"], np.nan).T.astype(float))
        self.close = close.ffill().to_numpy().T  # last close carried
        self.hs = um["hs"].astype(float)
        self.funding = um["funding"].astype(float)
        self.last = np.where(
            self.traded.any(axis=1), self.T - 1 - np.argmax(self.traded[:, ::-1], axis=1), -1
        )
        day = (self.times - HOUR).normalize()
        self.t0 = self.times.get_loc(pd.Timestamp("2022-01-01 00:00"))
        self.days = pd.date_range("2022-01-01", "2024-12-31", freq="D")
        self.day_no = ((day - self.days[0]) // pd.Timedelta(days=1)).to_numpy()
        self.ends = {}
        for t in np.flatnonzero((self.last >= 0) & (self.last < self.T - 1)):
            self.ends.setdefault(self.last[t] + 1, []).append(t)


def new_entry(n0, p0, du, price):
    """Net units and mean entry price after a fill of ``du`` at ``price``."""
    n1 = n0 + du
    n1 = np.where(np.abs(n1) <= 1e-9 * (np.abs(n0) + np.abs(du)), 0.0, n1)
    grown = (np.sign(n1) == np.sign(n0)) & (np.abs(n1) > np.abs(n0))
    flipped = np.sign(n1) != np.sign(n0)
    with np.errstate(invalid="ignore", divide="ignore"):
        avg = (np.abs(n0) * p0 + (np.abs(n1) - np.abs(n0)) * price) / np.abs(n1)
    p1 = np.where(grown, avg, p0)
    p1 = np.where(flipped | ((n0 == 0) & (n1 != 0)), price, p1)
    p1 = np.where(n1 == 0, 0.0, p1)
    return n1, np.where(du == 0, p0, p1)


def run(
    mk: Market,
    picks: dict,
    frac: float = 1 / 42,
    fee_bp: float = 5.0,
    hs_mult: float = 1.0,
    delay: int = 0,
    cap: bool = False,
    forced: bool = False,
    scale: bool = False,
    parts_of: bool = False,
) -> dict:
    """``picks``: decision time -> (best contracts, worst contracts)."""
    n, fee = mk.n, fee_bp * 1e-4
    units, entry, last_price = np.zeros(n), np.zeros(n), np.zeros(n)
    equity = 1.0
    living, pending = [], {}
    nd = len(mk.days)
    daily = {k: np.zeros(nd) for k in ("gross", "cost", "fund", "traded")}
    contrib = np.zeros((nd, n))
    eq_start, eq_end = np.zeros(nd), np.zeros(nd)
    closings, scaled_days, margin_share, largest_short = [], set(), [], 0.0
    last_row = mk.times.get_loc(LAST_DECISION)
    safe = cap or forced or scale
    cur_day = -1
    by_row = {}
    for t_dec, v in picks.items():
        by_row[mk.times.get_loc(t_dec)] = v

    def decide(t):
        if t > last_row or t not in by_row:
            return
        top, low = by_row[t]
        m_top = np.full(len(top), equity * frac / len(top))
        m_low = np.full(len(low), equity * frac / len(low))
        if cap:
            net = units.copy()
            for p in living:
                if p["exit"] == t + 2 + delay:
                    np.subtract.at(net, p["idx"], p["units"])
            value = net[low] * mk.close[low, t]
            allowed = np.clip(0.04 * equity + np.nan_to_num(value), 0.0, m_low)
            cut = float((m_low - allowed).sum())
            m_low = allowed
            m_top = np.maximum(m_top - cut / len(top), 0.0)
        pending.setdefault(t + 2 + delay, []).append(
            {
                "idx": np.concatenate([top, low]),
                "money": np.concatenate([m_top, -m_low]),
                "e": equity,
            }
        )

    decide(mk.t0)
    for t in range(mk.t0 + 1, mk.T):
        d = mk.day_no[t]
        if d != cur_day:
            cur_day = d
            eq_start[d] = equity
        cost = np.zeros(n)
        value = np.zeros(n)
        prev = mk.close[:, t - 1]
        pnl = np.zeros(n)
        # a coin whose last trade was in the row before: closed once, net, at that close
        for c in mk.ends.get(t, ()):
            if units[c] != 0:
                h = mk.hs[c, t - 1]
                h = h if np.isfinite(h) else 20e-4
                value[c] += abs(units[c]) * prev[c]
                cost[c] += 3 * (fee + hs_mult * h) * abs(units[c]) * prev[c]
                units[c] = entry[c] = 0.0
                for p in living:
                    p["units"][p["idx"] == c] = 0.0
        tr = mk.traded[:, t]
        price = np.where(tr, mk.open[:, t], prev)
        held = units != 0
        pnl[held] = units[held] * (price[held] - prev[held])
        # exits that are due, entries of the parts that fill here
        du_out = np.zeros(n)
        keep = []
        for p in living:
            if p["exit"] <= t:
                m = tr[p["idx"]] & (p["units"] != 0)
                np.subtract.at(du_out, p["idx"][m], p["units"][m])
                p["units"][m] = 0.0
                if not p["units"].any():
                    continue
            keep.append(p)
        living = keep
        entering = pending.pop(t, [])
        du_in = np.zeros(n)
        new_parts = []
        for q in entering:
            m = tr[q["idx"]]
            idx = q["idx"][m]
            u = q["money"][m] / mk.open[idx, t]
            new_parts.append({"idx": idx, "units": u, "exit": t + 168, "e": q["e"]})
            np.add.at(du_in, idx, u)
        if scale and new_parts:
            limit = 0.9 * new_parts[0]["e"]

            def margin(k):
                # called at once, within this pass of the loop
                n1, p1 = new_entry(units, entry, du_out + k * du_in, price)  # noqa: B023
                return 0.4 * float(np.sum(np.abs(n1) * p1))

            if margin(1.0) > limit:
                grid = np.linspace(0.0, 1.0, 1001)
                ok = [k for k in grid if margin(k) <= limit]
                k = max(ok) if ok else 0.0
                if ok and k < 1.0:
                    lo, hi = k, min(k + 0.001, 1.0)
                    for _ in range(40):
                        mid = (lo + hi) / 2
                        lo, hi = (mid, hi) if margin(mid) <= limit else (lo, mid)
                    k = lo
                du_in *= k
                for p in new_parts:
                    p["units"] = p["units"] * k
                scaled_days.add(d)
        du = du_out + du_in
        moved = du != 0
        if moved.any():
            h = np.where(np.isfinite(mk.hs[:, t - 1]), mk.hs[:, t - 1], 20e-4)
            v = np.abs(du[moved]) * price[moved]
            value[moved] += v
            cost[moved] += v * (fee + hs_mult * h[moved])
            if safe:
                n1, entry = new_entry(units, entry, du, price)
                units = n1
            else:
                units = units + du
                units[np.abs(units) < 1e-15] = 0.0
            for p in new_parts:
                got = p["idx"][p["units"] != 0]  # a part the cap left at nothing takes no coin
                last_price[got] = mk.open[got, t]
        living.extend(new_parts)
        held = units != 0
        close = mk.close[:, t]
        pnl[held] += units[held] * (close[held] - price[held])
        if forced:
            with np.errstate(invalid="ignore"):
                short = (units < 0) & tr & (mk.high[:, t] >= 1.36 * entry)
                long_ = (units > 0) & tr & (mk.low[:, t] <= 0.64 * entry)
            for c in np.flatnonzero(short | long_):
                x = entry[c] * (1.4 if units[c] < 0 else 0.6)
                pnl[c] += units[c] * (x - close[c])
                recent = (
                    (mk.high[c, t] >= 1.36 * last_price[c])
                    if units[c] < 0
                    else (mk.low[c, t] <= 0.64 * last_price[c])
                )
                closings.append(
                    {
                        "time": str(mk.times[t]),
                        "contract": int(c),
                        "short": bool(units[c] < 0),
                        "lost": float(0.4 * abs(units[c]) * entry[c] / equity),
                        "also_from_last_price": bool(recent),
                        "judged": bool(mk.days[d] >= JUDGE[0]),
                    }
                )
                units[c] = entry[c] = 0.0
                for p in living:
                    p["units"][p["idx"] == c] = 0.0
                for queue in pending.values():
                    for q in queue:
                        keep_ = q["idx"] != c
                        q["idx"], q["money"] = q["idx"][keep_], q["money"][keep_]
        held = units != 0
        fund = np.zeros(n)
        fund[held] = -units[held] * close[held] * mk.funding[held, t]
        pnl = np.nan_to_num(pnl)
        contrib[d] += pnl + fund - cost
        daily["gross"][d] += pnl.sum() + fund.sum()
        daily["fund"][d] += fund.sum()
        daily["cost"][d] += cost.sum()
        daily["traded"][d] += value.sum()
        equity += pnl.sum() + fund.sum() - cost.sum()
        eq_end[d] = equity
        if safe and mk.days[d] >= JUDGE[0]:
            margin_share.append(0.4 * float(np.sum(np.abs(units) * entry)) / equity)
        if cap or forced:
            sv = -units * np.nan_to_num(close)
            if mk.days[d] >= JUDGE[0]:
                largest_short = max(largest_short, float(sv.max()) / equity)
        decide(t)

    index = mk.days
    out = pd.DataFrame({k: v / eq_start for k, v in daily.items()}, index=index)
    out["net"] = eq_end / eq_start - 1
    assert np.allclose(out["net"], out["gross"] - out["cost"], atol=1e-9)
    extra = {}
    if safe:
        j = [c for c in closings if c["judged"]]
        extra = {
            "closings": len(closings),
            "closings_judged": len(j),
            "closings_short_judged": sum(c["short"] for c in j),
            "money_lost_judged_sum_of_equity": float(sum(c["lost"] for c in j)),
            "closings_judged_not_from_last_price": sum(not c["also_from_last_price"] for c in j),
            "scaled_days": len(scaled_days),
            "margin_share_max": float(max(margin_share)) if margin_share else None,
            "margin_share_mean": float(np.mean(margin_share)) if margin_share else None,
            "largest_short": largest_short,
        }
    contrib = pd.DataFrame(contrib / eq_start[:, None], index=index) if parts_of else None
    return {"daily": out, "contrib": contrib, "extra": extra}


def metrics(daily: pd.DataFrame, a=JUDGE[0], b=JUDGE[1]) -> dict:
    from bench.stats import mean_t

    x = daily.loc[a:b]
    r = x["net"]

    def sr(v):
        return float(v.mean() / v.std() * 365**0.5)

    eq = np.r_[1.0, np.cumprod(1 + r.to_numpy())]
    out = {
        "days": len(r),
        "ret": float(r.mean() * 365),
        "vol": float(r.std() * 365**0.5),
        "sharpe": sr(r),
        "loss": float((1 - eq / np.maximum.accumulate(eq)).max()),
        "before_costs": float(x["gross"].mean() * 365),
        "cost": float(x["cost"].mean() * 365),
        "funding": float(x["fund"].mean() * 365),
        "traded_day": float(x["traded"].mean()),
        "t_nw10": float(mean_t(r.to_numpy(), 10)["t"]),
    }
    for y, v in r.groupby(r.index.year):
        out[f"sharpe_{y}"] = sr(v)
        out[f"ret_{y}"] = float(v.mean() * 365)
    return out
