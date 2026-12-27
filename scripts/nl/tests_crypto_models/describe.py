"""What stands beside the tests, without verdicts (plan, section 8), and the daily books: what they
make against holding, how often they trade, and which of them meet the owner's measure."""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from crypto_base import stats
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import World
from tests_crypto_map import books as sister
from tests_crypto_map.middle_long import Bench
from tests_crypto_map.settings import CONFIG as MAP

from . import evaluate as ev
from .features import Grid, Perp, Sums, past, ranks, share
from .search import correlation
from .settings import CONFIG, HOURS

CLASSES, OWNER, STATES = BASE["classes"]["names"], CONFIG["owner"], MAP["states"]


# --------------------------------------------------------------------------------- other readings
class Beside:
    """Outcome tables that are shown and never tested, on the decisions of one grid."""

    def __init__(self, g: Grid):
        self.g, w, b = g, g.w, g.b
        btc = b.col(w.code(BASE["bitcoin"]))
        beta = g.u.beta_btc[g.day]
        self.bitcoin = {h: g.f[h] - beta * g.f[h][:, [btc]] for h in HOURS}
        self.market = {h: g.f[h] - rd.market_mean(g.f[h], g.use)[:, None] for h in HOURS}
        self.perp_e1, self.perp_eb, self.perp_hs, self.perp_use = {}, {}, None, None
        if w.um is not None:
            p, out = Perp(w, g.rows), rd.Outcomes(w.um, "middle")
            for h in HOURS:
                table = out.fills.forward(out.form.offset, h, out.paid_from)
                f = p.at(lambda r, table=table: table[r]).astype(np.float32)
                use = g.use & np.isfinite(f)
                self.perp_e1[h], self.perp_eb[h] = rd.e1(f, use, g.cls), rd.eb(f, use, g.beta)
                self.perp_use = use if self.perp_use is None else self.perp_use
            self.perp_hs = np.nan_to_num(p.at(lambda r: w.um.hs[np.minimum(r + 1, len(w.um.hs)
                                                                             - 1)]))
        # 7 days, filled at the close of the next daily bar
        d = w.days_of(b)
        self.late = rd.Outcomes(d, "long").f(7)[g.day]
        level = d.level[:, d.col(w.code(BASE["bitcoin"]))]
        change = np.full(len(level), np.nan)
        change[STATES["days"]:] = level[STATES["days"]:] / level[:-STATES["days"]] - 1
        self.state = change[g.day]
        # decisions that are not in the two hours after a standstill of the exchange
        self.calm = np.isin(g.rows, rd.signal_rows(b, "middle", start=g.times[0], calm=True))


def mean_after_costs(g: Grid, h: int, k, held, e, fee: float, hs=None) -> float:
    """Mean over the decisions of any reading of the coins held, after costs."""
    x = ev.mean_of(e, held)
    w = held / np.maximum(held.sum(axis=1, keepdims=True), 1)
    slices, day, before, paid = CONFIG["slices"][h], g.day[k], {}, np.zeros(len(k))
    hs = g.hs[k] if hs is None else hs
    for t in range(len(k)):
        s = day[t] % slices
        paid[t] = (np.abs(w[t] - before.get(s, 0.0)) * (fee + hs[t])).sum()
        before[s] = w[t]
    return _mean(x - paid)


def _mean(x) -> float:
    x = np.asarray(x, dtype=float)
    return float(np.nanmean(x)) if np.isfinite(x).any() else np.nan


def overview(j: ev.Judge, beside: Beside, schedule: str, draws: int) -> pd.DataFrame:
    """One line for each model and holding time."""
    g, out = j.g, []
    for h in HOURS:
        k, kind = j.k[h], CONFIG["unit"][h]
        use, e1 = g.use[k], g.e1[h][k]
        for m in j.z:
            s, b = j.spread(m, h), j.book(m, h)
            a, n = ev.read(g, s, kind, draws), ev.read(g, b.readings["e1"], kind, draws)
            z = ev.ordered(j.forecast(m, h), use, 1)
            top, low = rd.outer(z, use)
            line = {"schedule": schedule, "model": m, "horizon": h, "decisions": len(k)}
            line |= {f"spread_{word}": _mean(ev.spread(g, k, j.flat[m, h], x[k]).x) for word, x in (
                ("size_class", g.e1[h]), ("same_volatility", g.e_vol[h]),
                ("net_of_market", beside.market[h]), ("net_of_bitcoin", beside.bitcoin[h]))}
            line |= {f"spread_{x}": a[x] for x in ("estimate", "low", "high", "t")}
            line |= {f"spread_{c}": a[c] for c in CLASSES}
            line |= {f"book_{x}": n[x] for x in ("estimate", "low", "high", "t", *CLASSES)}
            line |= {
                "book_net_of_beta": _mean(b.readings["eb"].x),
                "book_same_volatility": _mean(b.readings["e_vol"].x),
                "book_net_of_market": mean_after_costs(g, h, k, b.held, beside.market[h][k],
                                                       ev.FEE),
                "book_net_of_bitcoin": mean_after_costs(g, h, k, b.held, beside.bitcoin[h][k],
                                                        ev.FEE),
                "book_before_costs": _mean(b.gross["e1"].x), "traded_a_decision": _mean(b.traded),
                "coins_held": _mean(b.held.sum(axis=1)),
                "book_without_band": _mean(j.book(m, h, band=False).readings["e1"].x),
                **{f"book_fee_{f}": _mean(j.book(m, h, fee=rd.fee(f)).readings["e1"].x)
                   for f in BASE["fees_bps"]},
                "top_fifth_before_costs": _mean(ev.mean_of(e1, top)),
                "short_worst_fifth_before_costs": -_mean(ev.mean_of(e1, low)),
                "rank_correlation_neutral": _mean(correlation(j.flat[m, h], g.eb[h][k], use))}
            if beside.perp_use is not None:
                own = b.held & beside.perp_use[k]
                line["book_on_perpetuals"] = mean_after_costs(
                    g, h, k, own, beside.perp_e1[h][k], rd.fee("perpetual"), beside.perp_hs[k])
                line["spread_on_perpetuals"] = _mean(ev.spread(
                    g, k, np.where(beside.perp_use[k], j.flat[m, h], np.nan),
                    beside.perp_eb[h][k], beside.perp_use[k]).x)
            if h == 168:
                late = beside.late[k]
                line["book_filled_a_day_later"] = mean_after_costs(
                    g, h, k, b.held, rd.e1(late, use, g.cls[k]), ev.FEE)
                line["spread_filled_a_day_later"] = _mean(ev.spread(
                    g, k, j.flat[m, h], rd.eb(late, use, g.beta[k])).x)
            state = beside.state[k]
            line["spread_calm_after_standstill"] = _mean(s.x[beside.calm[k]])
            line["book_calm_after_standstill"] = _mean(b.readings["e1"].x[beside.calm[k]])
            for name, on in (("rising", state > STATES["up"]), ("falling", state < STATES["down"]),
                             ("between", (state <= STATES["up"]) & (state >= STATES["down"]))):
                line[f"spread_{name}"] = _mean(s.x[on])
                line[f"book_{name}"] = _mean(b.readings["e1"].x[on])
            for r, word in ((a, "spread"), (n, "book")):
                line |= {f"{word}_{y}": v for y, v in r.items() if y.startswith("year_")}
            out.append(line)
    return pd.DataFrame(out)


# ------------------------------------------------------------------------- what a model leans on
def leanings(g: Grid, k: np.ndarray, h: int) -> dict[str, np.ndarray]:
    """Volatility, size, the past return over the same time, the share bought by takers over it,
    beta: decisions x coins."""
    r = g.rows[k]
    return {"volatility": g.vol[k], "size": g.u.median_day[g.day[k]],
            "past_return": past(g.b.level, r, h), "bought_by_takers": share(
                Sums(g.b.buy).at(r, h), Sums(g.b.quote).at(r, h)), "beta": g.beta[k]}


def uses(j: ev.Judge) -> pd.DataFrame:
    """Mean rank correlation of every forecast with each of these, and the neutral spread once each
    of them, and then all together, is taken out as well."""
    g, out = j.g, []
    for h in HOURS:
        k = j.k[h]
        use, e = g.use[k], g.eb[h][k]
        lean = {n: ranks(x, use) for n, x in leanings(g, k, h).items()}
        base = ev.usual_takes(g, k, use)
        for m in j.z:
            z = j.forecast(m, h)
            line = {"model": m, "horizon": h, "spread": _mean(j.spread(m, h).x),
                    "spread_as_made": _mean(ev.spread(g, k, ev.ordered(z, use), e).x)}
            for n, x in lean.items():
                line[f"goes_with_{n}"] = _mean(correlation(z, x, use))
            more = {n: [x] for n, x in lean.items() if n not in ("volatility", "beta")}
            more["all"] = [x for v in more.values() for x in v]
            for n, x in more.items():
                line[f"spread_without_{n}"] = _mean(ev.spread(
                    g, k, ev.neutral(z, use, base + x), e).x)
            out.append(line)
    return pd.DataFrame(out)


def importance(g: Grid, t, f, j: ev.Judge) -> pd.DataFrame:
    """How much of the neutral spread at 00:00 UTC is lost when one group of inputs comes from
    another coin (fits of January). The dealt inputs of a network went through seed 1 alone, so its
    own forecast is that of seed 1 as well, not the mean of the seeds."""
    out = []
    for m, groups in f.mixed.items():
        own = f.seeds.get("yearly", {}).get((m, 1), f.z["yearly"][m])
        for c, h in enumerate(HOURS):
            k = g.moments(24)
            whole = t.spread(own[:, c], g.use.shape)[k]
            k = k[np.isfinite(whole).any(axis=1)]
            use, e = g.use[k], g.eb[h][k]
            takes = ev.usual_takes(g, k, use)

            def value(z, k=k, use=use, e=e, takes=takes):
                return _mean(ev.spread(g, k, ev.neutral(z, use, takes), e).x)
            full = value(t.spread(own[:, c], g.use.shape)[k])
            for name, z in groups.items():
                got = value(t.spread(z[:, c], g.use.shape)[k])
                out.append({"model": m, "horizon": h, "group": name, "spread": full,
                            "spread_when_dealt": got, "lost": full - got})
    return pd.DataFrame(out)


def changes(log: pd.DataFrame) -> pd.DataFrame:
    """How often the choices of January changed."""
    own = log[log["schedule"] == "yearly"].assign(
        form=lambda x: x["setting"].str.replace(r', "loss": [^}]*', "", regex=True))
    return own.groupby("model").agg(fits=("form", "size"), different=("form", "nunique"),
                                    rows=("rows", "max"), seconds=("seconds", "sum")).reset_index()


# --------------------------------------------------------------------------------- the daily books
class Shop:
    """Turns what is held into a daily path and compares it with holding all coins."""

    def __init__(self, w: World, start=None, draws: int = 10000):
        self.w, self.draws = w, draws
        self.bench = Bench(w, "spot", "middle", start=start or CONFIG["walk"]["first_test"])
        self.four = sister.four_books(w, "spot", "middle")

    def path(self, g: Grid, h: int, k: np.ndarray, held: np.ndarray, end=None) -> sister.Path:
        rows, step = g.rows[k], 4 if h < 24 else 24
        first = int(np.argmax(np.diff(rows) == step))         # the grid of the book starts on it
        return sister.bench_path(self.bench, rows[first:], held[first:], h, False, end)

    def judge(self, h: int, path: sister.Path) -> dict:
        lags = CONFIG["passing"]["newey_west"][h]
        books = {n: p for n, p in self.four.items() if n != "basket"}
        level = "long" if lags == MAP["verdict"]["newey_west"]["long"] else "middle"
        before, after = (sister.regress(path, books, level, x) for x in (False, True))
        gap = stats.interval(path.net() - path.compare, MAP["verdict"]["block_days"][level],
                             self.draws, 1)
        hold = pd.Series(self.four["all_coins"].net(), index=self.four["all_coins"].days).reindex(
            path.days).fillna(0.0).to_numpy()
        own = sister.owner_measure(path.net(), hold, self.draws)
        chance = sister.chances(path)
        out = {"over_classes_a_day": gap["mean"], "over_classes_low": gap["low"],
               "over_classes_high": gap["high"], "pays": bool(gap["low"] > 0),
               "alpha_t_before": before["t"], "alpha_t_after": after["t"],
               # np.minimum keeps a missing t missing; min() would drop it and pass on the other
               "adds": bool(np.minimum(before["t"], after["t"]) >= CONFIG["passing"]["alpha_t"]),
               **sister.concentration(path), **chance, **{f"owner_{n}": v for n, v in own.items()}}
        return out | self.in_dollars(path) | owners_measure(out)

    def larger_orders(self, g: Grid, k: np.ndarray, held: np.ndarray) -> float:
        return sister.larger_orders(self.bench, g.rows[k], held)

    def in_dollars(self, path: sister.Path) -> dict:
        """The book with USDT turned into dollars, and without the days on which it was off par."""
        if self.w.usdt is None:
            return {}
        u, net = self.w.usdt.reindex(path.days).ffill(), path.net()
        par = ((u - 1).abs() <= BASE["quote_usd"]["off_par"]).to_numpy()
        change = u.pct_change().fillna(0.0).to_numpy()
        return {"net_in_dollars_a_year": float((net + change).mean() * 365),
                "net_without_days_off_par_a_year": float(net[par].mean() * 365)}


def owners_measure(r: dict) -> dict:
    """The owner's four conditions for a rule that may be proposed."""
    got = {"return_ok": bool(r.get("owner_return_rule", np.nan) >= r.get("owner_return_hold",
                                                                          np.nan)),
           "loss_ok": bool(r.get("owner_largest_loss_rule", np.nan)
                           <= OWNER["loss_share"] * r.get("owner_largest_loss_hold", np.nan)),
           "often_enough": bool(r["round_trips_a_year"] >= OWNER["round_trips"]),
           "never_long_flat": bool(r["longest_flat_days"] <= OWNER["flat_days"])}
    return got | {"owners_measure": all(got.values())}


def waiting(w: World, g: Grid, h: int, k: np.ndarray, held: np.ndarray) -> dict:
    """The waiting order on the entries of a book, against buying at once."""
    slices = CONFIG["slices"][h]
    before = np.vstack([np.zeros((slices, held.shape[1]), bool), held[:-slices]])
    t, i = np.nonzero(held & ~before)
    got = sister.waiting(w.fine_spot, g.b, g.u, "middle", (g.rows[k][t] + 1) * 12 - 1, i, h * 60)
    return {f"waiting_{n}": v for n, v in got.items()}
