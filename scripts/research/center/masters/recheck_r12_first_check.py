"""Independent recomputation of masters-r12, first check, part one (plan draft 3, section 4).

Written from the plan, the four config files and the data sheet alone. It reads prices of
2000 to 2014 and reports counted from October 1992 and printed by the end of 2014, nothing else.
Gains are counted on days of the seven closed years only. No price is printed.
"""

import argparse
import os
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
CFG = ROOT / "config" / "research"
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext" / "futures_proxies" / "clean"

RULE = yaml.safe_load((CFG / "ma_positions_rule.yaml").read_text())
GROUND = yaml.safe_load((CFG / "ma_positions_ground.yaml").read_text())["goods"]
COSTS = pd.read_csv(CFG / "ma_positions_costs.csv").set_index("good")
GOODS = [g for g in GROUND if COSTS.thin[g] == 0]
R = RULE["rule"]
YEARS = RULE["first_check"]["counted_years"]
PRICE_FROM, PRICE_TO = pd.Timestamp("2000-01-01"), pd.Timestamp("2014-12-31")
REPORT_FROM = pd.Timestamp("1992-10-01")
FIRST_PART = pd.Timestamp(R["first_report"])
NW_LAGS = 4


def load_prices():
    """Weekday rows, last of a date, cut while loading."""
    p = pd.read_parquet(
        STORE / "carver_multiple.parquet",
        filters=[("date", ">=", PRICE_FROM), ("date", "<=", PRICE_TO), ("market", "in", GOODS)],
    ).reset_index()
    p = p.sort_values(["market", "date"], kind="stable")
    p["day"] = p.date.dt.normalize()
    p = p[p.day.dt.day_of_week < 5]
    p = p.groupby(["market", "day"], sort=False).tail(1)
    assert p.day.min() >= PRICE_FROM and p.day.max() <= PRICE_TO
    out = {}
    for g in GOODS:
        x = p[p.market == g].set_index("day").sort_index()
        prev = x.shift(1)
        ret = pd.Series(np.nan, index=x.index)
        same = x.price_contract == prev.price_contract
        ret[same] = x.price[same] / prev.price[same] - 1
        rolled = prev.price_contract.notna() & ~same
        link = rolled & (prev.forward_contract == x.price_contract)
        ret[link] = x.price[link] / prev.forward[link] - 1
        c = COSTS.loc[g]
        rt = c.spread_ticks * c.tick / x.price + c.fee_usd / (x.price * c.multiplier)
        rel = rt * 1e4 / c.round_trip_bp
        low, high = R["cost_guard"]
        if not rel.dropna().between(low, high).all():
            raise SystemExit(f"cost guard: {g}")
        both = x.price.notna() & x.carry.notna()
        years = (
            x.carry_contract.str[:4].astype(float) - x.price_contract.str[:4].astype(float)
        ) + (x.carry_contract.str[4:6].astype(float) - x.price_contract.str[4:6].astype(float)) / 12
        slope = np.log(x.price / x.carry) / years.where(years != 0)
        out[g] = {
            "ret": ret,
            "log": np.log1p(ret),
            "rt_before": rt.shift(1),
            "roll": rolled,
            "slope": slope[both].dropna(),
        }
    return out


def load_reports():
    """The joined series of each good, with the change q and its size against the usual."""
    codes = [c for g in GOODS for c in GROUND[g]["codes"]]
    r = pd.read_parquet(
        STORE / "cot_legacy.parquet",
        filters=[
            ("report_date", ">=", REPORT_FROM),
            ("available", "<=", PRICE_TO),
            ("market_code", "in", codes),
        ],
    ).reset_index()
    assert r.report_date.min() >= REPORT_FROM and r.available.max() <= PRICE_TO
    out = {}
    for g in GOODS:
        order = GROUND[g]["codes"]
        parts = []
        for i, code in enumerate(order):
            x = r[r.market_code == code]
            later = r[r.market_code.isin(order[i + 1 :])]
            if len(later):
                x = x[x.report_date < later.report_date.min()]
            parts.append(x)
        x = pd.concat(parts).sort_values("report_date").reset_index(drop=True)
        assert not x.report_date.duplicated().any()
        x["net"] = x.comm_long - x.comm_short
        gap = (x.report_date - x.report_date.shift()).dt.days
        low, high = R["report_gap_days"]
        ok = (x.market_code == x.market_code.shift()) & gap.between(low, high)
        x["q"] = ((x.net - x.net.shift()) / x.open_interest.shift()).where(ok)
        before = x.q.abs().expanding(min_periods=1).mean().shift()
        count = x.q.notna().cumsum().shift()
        x["usual"] = before.where(count >= R["usual_size_least"])
        x["part1"] = x.q / x.usual.where(x.usual > 0)
        x["before"] = x.report_date.shift()
        x["net_before"] = x.net.shift()
        x["oi_before"] = x.open_interest.shift()
        out[g] = x.set_index("report_date")
    return out


def build_signals(prices, reports):
    """One row for each good and report counted from 2001: the numbers that are ranked."""
    rows = []
    for g in GOODS:
        log = prices[g]["log"]
        known = log.dropna()
        slope = prices[g]["slope"]
        for day, rep in reports[g].iterrows():
            if day < FIRST_PART:
                continue
            row = {"good": g, "report": day, "available": rep.available}
            row.update({k: rep[k] for k in ("part1", "q", "usual", "net", "net_before")})
            row["oi_before"] = rep.oi_before
            window = log[(log.index > rep.before) & (log.index <= day)]
            hist = known[known.index <= day].tail(R["scale_days"])
            scale = hist.std() if len(hist) >= R["scale_least"] else np.nan
            move = window.sum() if len(window) and window.isna().sum() < 2 else np.nan
            row["move"], row["scale"] = move, scale
            row["part2"] = move / scale
            row["trend"] = hist.sum() / scale
            s = slope[slope.index <= day]
            row["slope"] = s.iloc[-1] if len(s) else np.nan
            later = log.index[log.index > rep.available]
            row["fill"] = later[0] if len(later) else pd.NaT
            rows.append(row)
    return pd.DataFrame(rows)


def scaled_rank(v):
    """Rank from -1 (lowest) to +1 (highest), ties shared."""
    r = pd.Series(np.round(v, 12)).rank(method="average").to_numpy()
    return 2 * (r - 1) / (len(r) - 1) - 1


def quarter_weights(score):
    """Long the highest quarter, short the lowest; tied goods share the places left."""
    score = np.round(score, 9)
    n = len(score)
    k = round(n * R["share"])
    w = np.zeros(n)
    for sign in (1, -1):
        left = k
        for value in np.sort(np.unique(score))[::-sign]:
            tied = score == value
            take = min(left, tied.sum())
            w[tied] += sign * take / tied.sum() / k
            left -= take
            if left <= 0:
                break
    return w


class Book:
    """The union calendar, the returns on it and the days on which each report's part goes on."""

    def __init__(self, prices, signals):
        cal = sorted(set().union(*[prices[g]["ret"].index for g in GOODS]))
        self.cal = pd.DatetimeIndex(cal)

        def frame(key):
            return pd.DataFrame({g: prices[g][key] for g in GOODS}).reindex(self.cal)

        self.ret = frame("ret")
        self.r0 = self.ret.fillna(0).to_numpy()
        self.roll = frame("roll").fillna(False).astype(bool).to_numpy()
        # price of the last row of the good before each calendar day
        rt_same = pd.DataFrame({g: prices[g]["rt_before"].shift(-1) for g in GOODS})
        self.rt_trade = rt_same.reindex(self.cal).ffill().shift(1).fillna(0).to_numpy()
        self.rt_roll = frame("rt_before").fillna(0).to_numpy()
        self.reports = []
        for day, x in signals.groupby("report", sort=True):
            ranked = x[x.part1.notna() & x.part2.notna()]
            if len(ranked) < R["least_goods"]:
                ranked = ranked.iloc[0:0]
                i = self.cal.searchsorted(x.available.max(), side="right")
                on = i if i < len(self.cal) else None
            else:
                on = None
                if ranked.fill.notna().all():
                    on = self.cal.get_loc(ranked.fill.max())
            idx = np.array([GOODS.index(g) for g in ranked.good], dtype=int)
            self.reports.append({"day": day, "on": on, "x": ranked, "idx": idx})
        # for each calendar day the three newest (by day of count) parts that have been put on
        n = len(self.reports)
        self.held = np.full((len(self.cal), R["parts"]), n, dtype=int)
        arrivals = {}
        for j, rep in enumerate(self.reports):
            if rep["on"] is not None:
                arrivals.setdefault(rep["on"], []).append(j)
        have = []
        for t in range(len(self.cal)):
            have = sorted(have + arrivals.get(t, []), reverse=True)[: R["parts"]]
            self.held[t, : len(have)] = have
        years = self.cal.year
        self.counted = np.isin(years, YEARS)

    def run(self, part_fn):
        """Daily gain before cost and cost of the book whose parts part_fn makes."""
        parts = np.zeros((len(self.reports) + 1, len(GOODS)))
        for j, rep in enumerate(self.reports):
            if len(rep["idx"]):
                idx, w = part_fn(j, rep)
                parts[j, idx] = w
        weights = parts[self.held].sum(axis=1) / R["parts"]
        before = np.vstack([np.zeros(len(GOODS)), weights[:-1]])
        gross = (before * self.r0).sum(axis=1)
        trade = np.abs(weights - before) * self.rt_trade / 2
        roll = np.abs(before) * self.rt_roll * self.roll
        cost = (trade + roll).sum(axis=1)
        return {"gross": gross, "cost": cost, "weights": weights, "parts": parts}


def rule_part(j, rep):
    x = rep["x"]
    return rep["idx"], quarter_weights(scaled_rank(x.part1) + scaled_rank(x.part2))


def price_part(j, rep):
    return rep["idx"], quarter_weights(scaled_rank(rep["x"].part2))


def column_part(col):
    def fn(j, rep):
        have = rep["x"][col].notna().to_numpy()
        if have.sum() < R["least_goods"]:
            return rep["idx"], np.zeros(len(rep["idx"]))
        return rep["idx"][have], quarter_weights(scaled_rank(rep["x"][col][have]))

    return fn


def lot_part(rng):
    def fn(j, rep):
        x = rep["x"]
        past, first = scaled_rank(x.part2), scaled_rank(x.part1)
        tie = (first * past).sum() / (past * past).sum()
        made = tie * past + rng.permutation(first - tie * past)
        return rep["idx"], quarter_weights(scaled_rank(made) + past)

    return fn


def figures(book, daily):
    """Gain a year, swing, ratio, largest loss and gain by year on the counted days."""
    d = daily[book.counted]
    n_years = len(YEARS)
    gain = d.sum() / n_years
    swing = d.std(ddof=1) * np.sqrt(len(d) / n_years)
    path = np.concatenate([[0.0], np.cumsum(d)])
    loss = (np.maximum.accumulate(path) - path).max()
    by_year = pd.Series(d, index=book.cal[book.counted]).groupby(lambda t: t.year).sum()
    return {"gain": gain, "swing": swing, "ratio": gain / swing, "loss": loss, "years": by_year}


def weekly(book, daily):
    s = pd.Series(daily[book.counted], index=book.cal[book.counted])
    return s.groupby(s.index.to_period("W-SUN")).sum()


def newey_west(x, y, lags=NW_LAGS):
    """Least squares with Bartlett weights; no small sample correction."""
    b = np.linalg.lstsq(x, y, rcond=None)[0]
    u = x * (y - x @ b)[:, None]
    s = u.T @ u
    for lag in range(1, lags + 1):
        g = u[lag:].T @ u[:-lag]
        s += (1 - lag / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(x.T @ x)
    return b, np.sqrt(np.diag(inv @ s @ inv))


def one_week(book, prices, signals, rule):
    """One report of May 2008 by hand: one good long, one short, one not held."""
    day = pd.Timestamp("2008-05-13")
    j = next(i for i, rep in enumerate(book.reports) if rep["day"] == day)
    rep = book.reports[j]
    x = rep["x"].copy()
    x["rank1"], x["rank2"] = scaled_rank(x.part1), scaled_rank(x.part2)
    x["score"] = x.rank1 + x.rank2
    x["stake"] = quarter_weights(x.score.to_numpy())
    full = x.stake.abs().max()
    picks = [
        x[x.stake >= full - 1e-9].iloc[0],
        x[x.stake <= -full + 1e-9].iloc[0],
        x[x.stake == 0].iloc[0],
    ]
    on = rep["on"]
    in_book = np.where((book.held == j).any(axis=1))[0]
    assert in_book[0] == on
    off = in_book[-1] + 1
    print(
        f"\nONE WEEK BY HAND: report {day.date()} (printed {picks[0].available.date()}), "
        f"{len(x)} goods ranked, part put on {book.cal[on].date()}, "
        f"leaves at the close of {book.cal[off].date()}"
    )
    for p in picks:
        g = GOODS.index(p.good)
        share = p.stake / R["parts"]
        span = slice(on + 1, off + 1)
        gain = share * book.r0[span, g].sum()
        enter = abs(share) * book.rt_trade[on, g] / 2
        leave = abs(share) * book.rt_trade[off, g] / 2
        rolls = abs(share) * (book.rt_roll[span, g] * book.roll[span, g]).sum()
        print(
            f"  {p.good}: net {int(p.net_before)} then {int(p.net)}, open interest before "
            f"{int(p.oi_before)}; change {p.q:+.5f}; usual size {p.usual:.5f}; "
            f"first part {p.part1:+.3f}; past move {p.move:+.5f}; scale {p.scale:.5f}; "
            f"second part {p.part2:+.3f}"
        )
        print(
            f"    rank positions {p.rank1:+.4f}, rank past {p.rank2:+.4f}, score "
            f"{p.score:+.4f}, stake {p.stake:+.3f} of a unit ({share:+.4f} in the book); own "
            f"filling day of the good {p.fill.date()}; gain of the weekly part "
            f"{100 * gain:+.4f}% of a unit, its cost {100 * (enter + leave + rolls):.3f}% "
            f"(rolls while held: {int(book.roll[span, g].sum())})"
        )
    print("  all ranked goods, score and stake:")
    for _, p in x.sort_values("score", ascending=False).iterrows():
        print(f"    {p.good:10s} {p.rank1:+.3f} {p.rank2:+.3f} {p.score:+.3f} {p.stake:+.3f}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", help="folder for the daily series (scratch)")
    ap.add_argument("--seeds", type=int, nargs="+", default=[20270101, 555, 90210])
    args = ap.parse_args()

    prices = load_prices()
    reports = load_reports()
    signals = build_signals(prices, reports)
    book = Book(prices, signals)

    n_counted = int(book.counted.sum())
    sizes = pd.Series(
        [len(r["idx"]) for r in book.reports if r["day"].year in YEARS],
    )
    print(
        f"goods {len(GOODS)}; counted days {n_counted}; reports in counted years {len(sizes)}, "
        f"without a part {(sizes == 0).sum()}, goods ranked median {sizes[sizes > 0].median()}, "
        f"least {sizes[sizes > 0].min()}"
    )

    rule = book.run(rule_part)
    price = book.run(price_part)
    stats = {}
    for name, b in (("rule", rule), ("price alone", price)):
        for label, mult in (("before cost", 0), ("after cost", 1), ("twice cost", 2)):
            f = figures(book, b["gross"] - mult * b["cost"])
            stats[name, label] = f
            print(
                f"{name:12s} {label:12s} gain {100 * f['gain']:+.2f}% a year, swing "
                f"{100 * f['swing']:.2f}%, ratio {f['ratio']:+.3f}, largest loss "
                f"{100 * f['loss']:.2f}%"
            )
            print("    by year " + ", ".join(f"{y} {100 * v:+.2f}" for y, v in f["years"].items()))
    changes = np.abs(np.diff(rule["weights"], axis=0, prepend=0))[book.counted]
    print(
        f"rule: changes of a share {int((changes > 1e-12).sum())}, turnover "
        f"{changes.sum() / len(YEARS):.1f} units a year, cost "
        f"{100 * rule['cost'][book.counted].sum() / len(YEARS):.3f}% a year"
    )

    per_year = len(weekly(book, rule["gross"])) / len(YEARS)
    print(f"\nweeks {len(weekly(book, rule['gross']))}")
    for label, mult in (("before cost", 0), ("after cost", 1)):
        d = weekly(book, rule["gross"] - mult * rule["cost"]) - weekly(
            book, price["gross"] - mult * price["cost"]
        )
        b, se = newey_west(np.ones((len(d), 1)), d.to_numpy())
        print(
            f"lead over price alone {label}: {100 * d.sum() / len(YEARS):+.2f} points a year, "
            f"error {100 * se[0] * per_year:.2f}"
        )

    others = {
        "past move": price["gross"],
        "trend 250": book.run(column_part("trend"))["gross"],
        "slope": book.run(column_part("slope"))["gross"],
        "all long": book.ret.mean(axis=1).fillna(0).to_numpy(),
    }
    y = weekly(book, rule["gross"]).to_numpy()
    x = np.column_stack([np.ones(len(y))] + [weekly(book, v).to_numpy() for v in others.values()])
    b, se = newey_west(x, y)
    left, err = b[0] * per_year, se[0] * per_year
    print(
        f"\nleft over beside four books: {100 * left:+.2f}% a year, error {100 * err:.2f}, "
        f"{left / err:+.2f} errors"
    )
    print("    slopes " + ", ".join(f"{k} {v:+.3f}" for k, v in zip(others, b[1:], strict=True)))

    print()
    own = {lab: stats["rule", lab]["ratio"] for lab in ("before cost", "after cost")}
    share = {}
    for seed in args.seeds:
        rng = np.random.default_rng(seed)
        got = {lab: [] for lab in own}
        for _ in range(R["draws"]):
            d = book.run(lot_part(rng))
            got["before cost"].append(figures(book, d["gross"])["ratio"])
            got["after cost"].append(figures(book, d["gross"] - d["cost"])["ratio"])
        for lab, v in got.items():
            v = np.array(v)
            share[seed, lab] = 100 * (own[lab] >= v).mean()
            print(
                f"lot seed {seed} {lab}: rule as good or better than {share[seed, lab]:.1f} of "
                f"100; middle of draws {np.median(v):+.3f} (mean {v.mean():+.3f}, 10th "
                f"{np.quantile(v, 0.1):+.3f}, 90th {np.quantile(v, 0.9):+.3f})"
            )

    main_seed = args.seeds[0]
    net = stats["rule", "after cost"]
    twice = stats["rule", "twice cost"]

    def met(ok):
        return "MET" if ok else "MISSED"

    print(f"\nline 1  ratio after cost {net['ratio']:.3f} >= 0.4: {met(net['ratio'] >= 0.4)}")
    for lab in own:
        v = share[main_seed, lab]
        print(f"line 2a ({lab}) {v:.1f} of 100 >= 90: {met(v >= 90)}")
    print(f"line 2b left over {left / err:+.2f} errors > 1: {met(left > err)}")
    up = twice["gain"]
    print(f"line 3  gain at twice the cost {100 * up:+.2f}% > 0: {met(up > 0)}")

    one_week(book, prices, signals, rule)

    if args.out:
        out = Path(args.out)
        pd.DataFrame(
            {
                "rule_gross": rule["gross"],
                "rule_cost": rule["cost"],
                "price_gross": price["gross"],
                "price_cost": price["cost"],
                **{k.replace(" ", "_"): v for k, v in others.items()},
            },
            index=book.cal,
        )[book.counted].to_csv(out / "daily.csv")


if __name__ == "__main__":
    main()
