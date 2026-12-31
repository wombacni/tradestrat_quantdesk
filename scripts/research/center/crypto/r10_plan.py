# ruff: noqa: E501, B905
"""crypto-r10: numbers for the draft plan of 2025 and 2026, from the saved fills of 2021 to 2024 alone. No later year is
opened. python r10_plan.py > notes/crypto-r10_plan_numbers.txt

1 the account by day (results booked on the day of the sale), against the bill rate, for P2 to P4 of A17; 2 how often the
draft's lines would hold in 23 months, whole events of 2021 to 2024 drawn again, the mean result scaled."""
import numpy as np
import pandas as pd
import r10_after as after
import r10_look as r

LATER = 699 / 365.25                          # 1 January 2025 to 30 November 2026
STAKE, ACC = r.CFG["stake"], r.CFG["account"]


def sharpe(x: np.ndarray) -> np.ndarray:
    return x.mean(-1) / x.std(-1, ddof=1) * 365**0.5


def table(h: int) -> tuple[pd.DataFrame, list]:
    start, stop = (r.at(x) for x in r.CFG["halves"][h])
    w = r.world(stop)
    g, _, may, hours = r.gather(w, start, stop)
    g = r.add_sales(g, w, stop)
    picks = r.lots(g, may, start, r.CFG["draws"], r.CFG["seed"] + h)
    f = after.others(w, pd.read_parquet(r.OUT / f"look{h}.parquet"), may, hours, start)
    price = np.array([after.first_open(w["bars"](i)[0], b + 1, stop) for i, b in zip(f.coin, f.bar)])
    f["next_net"] = (1 + f.gross) * f.bid / price - 1 - f.cost
    f["other_net"] = np.where(f.others >= 5, f.other_close - f.cost, 0)          # fewer than five others: the stake lies idle
    day, days = (f.sale.to_numpy() - start) // 288, (stop - start) // 288
    bills = r.bill_rate(h) / 100 / 365
    b = w["bars"](w["btc"])[0]["close"][start - 1 : stop : 288].astype(float)
    btc = b[1:] / b[:-1] - 1
    out = {}
    for name, x in (("bid", f.net), ("bid, cost twice", f.net - f.cost), ("next open", f.next_net), ("next open, cost twice", f.next_net - f.cost), ("others", f.other_net)):
        x = x.to_numpy()
        out[name] = np.stack([np.bincount(day[p], x[p], days) for p in picks]) * STAKE / ACC - bills
    print(f"half {h}: Sharpe ratio above bills, middle of the lots (one in twenty below): " + "; ".join(f"{k} {np.median(sharpe(v)):.2f} ({np.quantile(sharpe(v), .05):.2f})" for k, v in out.items()) + f"; Bitcoin held {sharpe(btc - bills):.2f}")
    y = out["bid"].mean(0)
    for k, z in (("Bitcoin held", btc - bills), ("the others", out["others"].mean(0))):
        beta = np.cov(y, z)[0, 1] / z.var(ddof=1)
        print(f"   mean account against {k}: beta {beta:.2f}, left {365 * (y.mean() - beta * z.mean()):.1%} a year; difference of the sums {365 * (y - z).mean():.1%}")
    SERIES[h] = out | {"Bitcoin held": btc - bills}
    return f.assign(half=h), picks


def whole() -> None:
    """2021 to 2024 as one account: lot k of the first half followed by lot k of the second. P2 to P4 of A17."""
    s = {k: np.concatenate([SERIES[1][k], SERIES[2][k]], axis=-1) for k in SERIES[1]}
    print("\n2021 to 2024 as one, Sharpe ratio above bills, middle of the lots (one in twenty below): " + "; ".join(f"{k} {np.median(sharpe(v)):.3f}" + ("" if v.ndim == 1 else f" ({np.quantile(sharpe(v), .05):.2f})") for k, v in s.items()))
    y = s["bid"]
    for k in ("others", "Bitcoin held"):
        z = s[k]
        left = [365 * (a.mean() - np.cov(a, b)[0, 1] / b.var(ddof=1) * b.mean()) for a, b in zip(y, z if z.ndim == 2 else [z] * len(y))]
        print(f"   middle lot, left over beyond {k}: {np.median(left):.1%} a year")


SERIES: dict = {}


def event_sums(f: pd.DataFrame, picks: list, col: str) -> pd.DataFrame:
    n, D = int(f.event.max()) + 1, len(picks)
    ev = f.event.to_numpy()
    a, q = r.per_event(f[col].to_numpy(), ev, picks, n)
    count = np.bincount(np.concatenate(picks), minlength=len(f)) / D
    b, _ = r.per_event(f.other_net.to_numpy(), ev, picks, n)
    crowd = pd.Series(f.in_hour.to_numpy() > r.CFG["crowd"]).groupby(ev).any().to_numpy()
    return pd.DataFrame({"a": a / D, "q": q / D, "n": np.bincount(ev, count, n), "usd": STAKE * np.bincount(ev, count * f[col].to_numpy(), n), "other": b / D, "other_usd": STAKE * np.bincount(ev, count * f.other_net.to_numpy(), n), "crowd": crowd})


def chances(e: pd.DataFrame, years: float, k: float, col: str, bills: float = 0.04, n: int = 4000) -> dict:
    """k: share of the mean result that is left (fills and events shifted by the same amount); lines of the draft."""
    rng = np.random.default_rng(1)
    shift = (1 - k) * e.a.sum() / e.q.sum()
    shift_fill = (1 - k) * e.usd.sum() / e.n.sum()
    a, usd = e.a - shift * e.q, e.usd - shift_fill * e.n
    v = {x: y.to_numpy() for x, y in {"a": a, "q": e.q, "usd": usd, "other": e.other - shift * e.q, "ousd": e.other_usd - shift_fill * e.n}.items()}
    crowd, hit = e.crowd.to_numpy(), {}
    for _ in range(n):
        i = rng.integers(0, len(e), rng.poisson(len(e) / years * LATER))
        A, Q, U = v["a"][i], v["q"][i], v["usd"][i]
        mean, best = A.sum() / Q.sum(), np.sort(A)[::-1]
        rest = np.argsort(-A)[5:]
        m = rng.multinomial(len(i), np.full(len(i), 1 / len(i)), 400)
        low, lowusd = np.quantile((m @ A) / (m @ Q), .05), np.quantile(m @ U, .05)
        line = {"1 mean per event 1%": mean >= 0.01, "2 without the five best": A[rest].sum() > 0, "3 above the others": mean > v["other"][i].sum() / Q.sum() and U.sum() > v["ousd"][i].sum(),
                "4 dollars above bills": U.sum() > bills * ACC * LATER, "5 dollars without the two best crowd events": U.sum() - np.sort(U[crowd[i]])[::-1][:2].sum() > 0}
        every = all(line.values())
        line |= {"all five": every, "all, and both lower ends above zero, six crowd events": every and low > 0 and lowusd > 0 and crowd[i].sum() >= 6,
                 "AGAINST (event or dollars not above zero)": mean <= 0 or U.sum() <= 0, "fewer than six crowd events": crowd[i].sum() < 6}
        for x, y in line.items():
            hit[x] = hit.get(x, 0) + bool(y) / n
        del best
    return hit


def main() -> None:
    t = {h: table(h) for h in (1, 2)}
    whole()
    for col, name in (("net", "resting bid"), ("next_net", "next open")):
        e = pd.concat([event_sums(*t[h], col) for h in (1, 2)], ignore_index=True)
        print(f"\n{name}: 2021 to 2024 together {e.a.sum() / e.q.sum():.2%} an event, {e.usd.sum() / e.n.sum() / STAKE:.2%} a fill, {e.usd.sum() / 4:.0f} dollars a year; crowd events {int(e.crowd.sum())} in 4 years; in 23 months one lot meets about {e.q.sum() / 4 * LATER:.0f} events, {e.crowd.sum() / 4 * LATER:.0f} with a crowd hour")
        got = {k: chances(e, 4.0, k, col) for k in (1.0, 0.5, 0.25, 0.0)}
        print(pd.DataFrame(got).rename(columns=lambda k: f"{k:.0%} left").map(lambda x: f"{x:.0%}").to_string())


if __name__ == "__main__":
    main()
