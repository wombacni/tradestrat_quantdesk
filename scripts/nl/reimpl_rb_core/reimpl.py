"""Independent re-implementation of the frozen rule ``rb_core``, development period only.

Written from ``docs/research/next-level/prereg/rb_core.md`` (with ``prereg/README.md``,
``CLARIFICATIONS.md`` C2, PROTOCOL sections 3 and 4 and the "Conventions" of the bench design),
without the developer's code, without any result and without the bench. Own day loop, pandas and
numpy only. Prices and rates are cut at 2018-12-31 right after loading.

Decisions on points the text leaves open:

1. ``four`` takes DBC from the first fill at which DBC has 252 own returns through F-1, in all
   three volatility cells (also ``sd_63``). The three other assets must always have 252.
2. ``sd_n`` uses the last min(n, available) own returns; C2.1 says this for 756, for 63 and 252
   it is the same as the last n because at least 252 exist.
3. The result series starts on the first fill day 2005-12-01. That day earns the T-bill on cash
   and pays the cost of the first purchase, so its excess return is minus the cost.
4. On a fill day the old book earns the day's return, drifts, and is then traded to the target;
   cost = sum |target - drifted weight| x bps, net = (1 + pre)(1 - cost) - 1.
5. After the trade the weights are the target as fractions of NAV (the cost is not financed by a
   separate cash line).
6. Grid average = equal mean of the six cells' daily returns (not six buy-and-hold accounts).
7. Sessions are the dates with a SPY price; a fill day is the first session of a calendar month.
8. 60/40 is 60% SPY and 40% IEF with the same fill days and the same costs per fund.
9. The registered extras (60% SPY with 40% T-bills, versions without gold) are not run here.

Run: ``python scripts/nl/reimpl_rb_core/reimpl.py``
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

MAIN = Path(".")
RATES = MAIN / "data" / "store" / "meta" / "rates.csv"
OUT = MAIN / "data" / "store" / "nl_results" / "rb_core"

DEV_START = pd.Timestamp("2005-12-01")
DEV_END = pd.Timestamp("2018-12-31")
ASSETS = ["SPY", "IEF", "GLD", "DBC"]
BPS = {"SPY": 2.0, "IEF": 5.0, "GLD": 2.0, "DBC": 5.0}
UNIVERSES = {"three": ["SPY", "IEF", "GLD"], "four": ["SPY", "IEF", "GLD", "DBC"]}
OPTIONAL = {"DBC"}
WINDOWS = [63, 252, 756]
MIN_OBS = 252
BENCH = {"SPY": 0.6, "IEF": 0.4}
PPY = 252


def load_prices(end: pd.Timestamp = DEV_END) -> pd.DataFrame:
    """Total-return prices on the SPY calendar, cut at ``end``."""
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "data"))
    from loaders_xasset import load_etf_panel

    p = load_etf_panel("adj_close", ASSETS)
    p = p[p.index <= end]
    p = p[p["SPY"].notna()][ASSETS]
    for a in ASSETS:
        x = p[a].loc[p[a].first_valid_index():]
        if x.isna().any() or (x <= 0).any():
            raise ValueError(f"{a}: missing or non-positive price inside its history")
    return p


def load_rates(end: pd.Timestamp = DEV_END) -> pd.Series:
    """DTB3 in percent a year by observation date, cut at ``end``."""
    d = pd.read_csv(RATES, parse_dates=["date"]).set_index("date")["dtb3"]
    d = pd.to_numeric(d, errors="coerce").dropna().sort_index()
    return d[d.index <= end]


def tbill_returns(rate: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    """Return of day t: last rate on or before the previous session, calendar days / 360."""
    prev = days[:-1]
    pos = rate.index.searchsorted(prev, side="right") - 1
    seen = np.where(pos >= 0, rate.to_numpy()[np.maximum(pos, 0)], np.nan)
    gap = (days[1:] - prev).days.to_numpy()
    out = seen / 100.0 * gap / 360.0
    return pd.Series(np.concatenate([[np.nan], out]), index=days, name="rf")


def simple_returns(prices: pd.DataFrame) -> pd.DataFrame:
    return prices / prices.shift(1) - 1.0


def fill_days(days: pd.DatetimeIndex, start: pd.Timestamp, end: pd.Timestamp
              ) -> pd.DatetimeIndex:
    """First session of each calendar month inside [start, end]."""
    month = days.year * 12 + days.month
    first = np.concatenate([[True], month[1:] != month[:-1]])
    f = days[first]
    return f[(f >= start) & (f <= end)]


def inverse_vol(history: pd.DataFrame, assets: list[str], n: int) -> dict[str, float]:
    """Inverse-volatility weights from the returns in ``history`` (all rows are usable)."""
    inv = {}
    for a in assets:
        own = history[a].to_numpy()
        own = own[~np.isnan(own)]
        if len(own) < MIN_OBS:
            if a in OPTIONAL:
                continue
            raise ValueError(f"{a}: only {len(own)} returns, {MIN_OBS} needed")
        inv[a] = 1.0 / np.std(own[-min(n, len(own)):], ddof=1)
    total = sum(inv.values())
    return {a: inv.get(a, 0.0) / total for a in assets}


def cell_targets(rets: pd.DataFrame, fills: pd.DatetimeIndex, assets: list[str], n: int
                 ) -> pd.DataFrame:
    """Target weights by fill day F, volatilities from returns through the session before F."""
    rows = []
    for f in fills:
        i = rets.index.get_loc(f)
        w = inverse_vol(rets.iloc[:i], assets, n)  # iloc[:i] ends at F-1
        rows.append([w.get(a, 0.0) for a in ASSETS])
    return pd.DataFrame(rows, index=fills, columns=ASSETS)


def simulate(rets: pd.DataFrame, rf: pd.Series, targets: pd.DataFrame,
             bps: dict[str, float]) -> pd.DataFrame:
    """Day loop: drift, fill at the close, cost on |target - drifted|, idle cash at T-bill."""
    cols = list(targets.columns)
    r_all = rets[cols].to_numpy()
    rf_all = rf.reindex(rets.index).to_numpy()
    rate = np.array([bps[a] for a in cols]) / 1e4
    goal = {d: targets.loc[d].to_numpy() for d in targets.index}
    w = np.zeros(len(cols))
    out = []
    for i, day in enumerate(rets.index):
        held = w != 0
        r = np.where(held, r_all[i], 0.0)
        if np.isnan(r).any() or np.isnan(rf_all[i]):
            raise ValueError(f"missing return or rate on {day.date()}")
        long = w.sum()
        if long > 1.0 + 1e-9:
            raise ValueError(f"leverage {long} on {day.date()}")
        pre = float(w @ r) + max(0.0, 1.0 - long) * rf_all[i]
        drifted = w * (1.0 + r) / (1.0 + pre)
        turnover = cost = 0.0
        if day in goal:
            turn = np.abs(goal[day] - drifted)
            turnover = float(turn.sum())
            cost = float(turn @ rate)
            w = goal[day].copy()
        else:
            w = drifted
        net = (1.0 + pre) * (1.0 - cost) - 1.0
        out.append((net, net - rf_all[i], rf_all[i], cost, turnover, day in goal))
    return pd.DataFrame(out, index=rets.index,
                        columns=["net", "excess", "rf", "cost", "turnover", "fill"])


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(PPY))


def run(prices: pd.DataFrame, rate: pd.Series, start: pd.Timestamp, end: pd.Timestamp):
    """All six cells, their equal mean and 60/40. Returns daily frame, weights, fill counts."""
    rets = simple_returns(prices)
    rf = tbill_returns(rate, prices.index)
    fills = fill_days(prices.index, start, end)
    window = rets[(rets.index >= start) & (rets.index <= end)]

    books = {}
    for uni, assets in UNIVERSES.items():
        for n in WINDOWS:
            books[f"{uni}_sd_{n}"] = cell_targets(rets, fills, assets, n)
    bench = pd.DataFrame([[BENCH.get(a, 0.0) for a in ASSETS]] * len(fills),
                         index=fills, columns=ASSETS)

    sims = {name: simulate(window, rf, t, BPS) for name, t in books.items()}
    sims["60_40"] = simulate(window, rf, bench, BPS)

    daily = {}
    for name in books:
        daily[f"net_{name}"] = sims[name]["net"]
        daily[f"excess_{name}"] = sims[name]["excess"]
    daily["net_grid_average"] = sum(sims[n]["net"] for n in books) / len(books)
    daily["excess_grid_average"] = sum(sims[n]["excess"] for n in books) / len(books)
    daily["net_60_40"] = sims["60_40"]["net"]
    daily["excess_60_40"] = sims["60_40"]["excess"]
    daily["rf"] = sims["60_40"]["rf"]
    daily = pd.DataFrame(daily)
    daily.index.name = "date"

    weights = pd.concat([t.assign(cell=name) for name, t in books.items()])
    weights = weights[["cell", *ASSETS]]
    weights.index.name = "date"
    return daily, weights, sims


def self_test() -> None:
    """Hand-computed toy cases; any failure raises AssertionError."""
    close = np.testing.assert_allclose

    # 1. T-bill: 3.6% observed Thursday 4 Jan, used for Friday (1 day) and Monday (3 days).
    days = pd.DatetimeIndex(["2001-01-04", "2001-01-05", "2001-01-08", "2001-01-09"])
    rate = pd.Series([3.6, 7.2], index=pd.DatetimeIndex(["2001-01-04", "2001-01-08"]))
    rf = tbill_returns(rate, days)
    close(rf.iloc[1:].to_numpy(), [0.036 * 1 / 360, 0.036 * 3 / 360, 0.072 * 1 / 360])

    # 2. Inverse volatility: B moves exactly twice as much as A, so weights are 2/3 and 1/3.
    a = np.tile([0.01, -0.01], 150)
    hist = pd.DataFrame({"SPY": a, "IEF": 2 * a})
    w = inverse_vol(hist, ["SPY", "IEF"], 63)
    close([w["SPY"], w["IEF"]], [2 / 3, 1 / 3])

    # 3. DBC needs 252 own returns: 251 leave it out, 252 bring it in (equal vol, 1/2 each).
    for count, expect in ((251, 0.0), (252, 0.5)):
        h = pd.DataFrame({"SPY": a, "DBC": np.r_[np.full(len(a) - count, np.nan),
                                                 a[-count:]]})
        close(inverse_vol(h, ["SPY", "DBC"], 252)["DBC"], expect, atol=1e-12)

    # 4. sd_756 takes all available returns when fewer exist; sd_252 only the last 252.
    calm_then_wild = np.r_[np.tile([0.01, -0.01], 100), np.tile([0.02, -0.02], 126)]
    steady = np.tile([0.01, -0.01], 226)
    h = pd.DataFrame({"SPY": steady, "IEF": calm_then_wild})
    sd_all = np.std(calm_then_wild, ddof=1)
    close(inverse_vol(h, ["SPY", "IEF"], 756)["IEF"],
          (1 / sd_all) / (1 / sd_all + 1 / np.std(steady, ddof=1)))
    close(inverse_vol(h, ["SPY", "IEF"], 252)["IEF"], 1 / 3)

    # 5. Fill days are the first session of each month.
    cal = pd.DatetimeIndex(["2001-01-30", "2001-01-31", "2001-02-02", "2001-02-05",
                            "2001-03-01"])
    got = fill_days(cal, cal[1], cal[-1])
    assert list(got) == [pd.Timestamp("2001-02-02"), pd.Timestamp("2001-03-01")]

    # 6. Day loop: purchase from cash, one drift day, rebalance.
    d = pd.DatetimeIndex(["2001-01-02", "2001-01-03", "2001-01-04"])
    rets = pd.DataFrame({"SPY": [0.05, 0.01, 0.02], "IEF": [0.05, -0.02, 0.01]}, index=d)
    rfs = pd.Series([0.0001, 0.0001, 0.0001], index=d)
    tg = pd.DataFrame({"SPY": [0.6, 0.5], "IEF": [0.4, 0.5]}, index=d[[0, 2]])
    s = simulate(rets, rfs, tg, {"SPY": 2.0, "IEF": 5.0})
    day0 = 1.0001 * (1 - (0.6 * 2 + 0.4 * 5) / 1e4) - 1  # cash earns rf, then buy
    day1 = 0.6 * 0.01 + 0.4 * -0.02  # = -0.002, the 5% of day 0 is not earned
    wa, wb = 0.6 * 1.01 / 0.998, 0.4 * 0.98 / 0.998
    pre = wa * 0.02 + wb * 0.01
    ea, eb = wa * 1.02 / (1 + pre), wb * 1.01 / (1 + pre)
    day2 = (1 + pre) * (1 - (abs(0.5 - ea) * 2 + abs(0.5 - eb) * 5) / 1e4) - 1
    close(s["net"].to_numpy(), [day0, day1, day2])
    close(s["excess"].to_numpy(), np.array([day0, day1, day2]) - 0.0001)
    close(s["turnover"].iloc[0], 1.0)

    # 7. No look-ahead: changing returns from F on leaves the weights of fill F unchanged.
    idx = pd.bdate_range("2001-01-01", periods=420)
    g = np.random.default_rng(0)
    r = pd.DataFrame(g.normal(0, 0.01, (420, 4)), index=idx, columns=ASSETS)
    f = fill_days(idx, idx[300], idx[-1])
    before = cell_targets(r, f[:2], ASSETS, 63)
    changed = r.copy()
    changed.loc[f[1]:] *= 7.0
    after = cell_targets(changed, f[:2], ASSETS, 63)
    pd.testing.assert_frame_equal(before, after)
    changed = r.copy()
    changed.iloc[idx.get_loc(f[1]) - 1] += 0.2  # the session before F is inside the window
    assert not np.allclose(cell_targets(changed, f[1:2], ASSETS, 63), before.iloc[1:2])


def truncation_probe(prices: pd.DataFrame, rate: pd.Series, daily: pd.DataFrame,
                     weights: pd.DataFrame) -> None:
    """Runs on data cut early must reproduce the full development run up to the cut."""
    for cut in ("2007-03-01", "2012-06-29", "2015-09-15"):
        t = pd.Timestamp(cut)
        d, w, _ = run(prices[prices.index <= t], rate[rate.index <= t], DEV_START, t)
        pd.testing.assert_frame_equal(d, daily[daily.index <= t])
        pd.testing.assert_frame_equal(
            w.reset_index().sort_values(["cell", "date"], ignore_index=True),
            weights[weights.index <= t].reset_index().sort_values(["cell", "date"],
                                                                 ignore_index=True))


def main() -> None:
    self_test()
    prices = load_prices()
    rate = load_rates()
    assert prices.index.max() <= DEV_END and rate.index.max() <= DEV_END
    daily, weights, sims = run(prices, rate, DEV_START, DEV_END)
    truncation_probe(prices, rate, daily, weights)

    OUT.mkdir(parents=True, exist_ok=True)
    daily.to_parquet(OUT / "reimpl_dev.parquet")
    weights.to_parquet(OUT / "reimpl_dev_weights.parquet")

    print(f"self test and truncation probe passed; {len(daily)} days "
          f"{daily.index[0].date()} to {daily.index[-1].date()}")
    print("\nexcess Sharpe (mean/sd x sqrt(252)) and fill days")
    for name in [c[len("excess_"):] for c in daily.columns if c.startswith("excess_")]:
        fills = int(sims[name]["fill"].sum()) if name in sims else "-"
        print(f"  {name:14s} {sharpe(daily[f'excess_{name}']):8.4f}  fills {fills}")
    for day in ("2005-12-01", "2007-02-01", "2007-03-01"):
        print(f"\ntarget weights at fill {day}")
        print(weights.loc[[pd.Timestamp(day)]].to_string(index=False, float_format="%.4f"))
    first_dbc = weights[weights["DBC"] > 0].index.min()
    print(f"\nfirst fill with DBC: {first_dbc.date()}")


if __name__ == "__main__":
    main()
