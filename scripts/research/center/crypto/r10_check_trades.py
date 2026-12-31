"""Independent check of crypto-r10: would the resting bids have been served, from single trades.

Written from the data request and config only. Choices where they leave something open:
- price grid: greatest common divisor of all prices of the bid day's cut file; our price is the bid
  rounded DOWN to it, "below our price" is strictly below that level;
- order stands for trades with H+5s <= time < H+1h;
- sale and purchase: exactly 10,000 dollars (the last trade counts only with the part needed);
  "at most 60 seconds" is time < start+60s;
- a bar agrees if low and dollars are both within 0.1% of the five-minute table.
"""

import json
import math
import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
R10 = STORE / "nl_results/center/crypto/r10"
BARS = STORE / "nl_results/crypto_base/dev/um_5"
CUT = STORE / "ext/cr_low_bid_trades/cut"
DRAW = Path("docs/research/center/departments/crypto/notes/crypto-r10_draw.csv")
OUT = Path("/private/tmp/claude-501/s/873273256953/scratchpad/crypto/checker2")

T0 = int(pd.Timestamp("2020-01-01", tz="UTC").value // 10**6)
BAR_MS = 300_000
SIZES = (1_000, 10_000, 100_000)
SEED, DRAWS = 20261231, 2000

names = json.loads((BARS / "done.json").read_text())["names"]
LOW, OPEN, QUOTE, CLOSE = (
    np.load(BARS / f"{f}.npy", mmap_mode="r") for f in ("low", "open", "quote", "close")
)
_cache: dict = {}


def trades(symbol, day):
    key = (symbol, day)
    if key not in _cache:
        t = pd.read_parquet(CUT / f"{symbol}-{day}.parquet").sort_values(["id"])
        assert day < "2025" and t.id.is_unique
        _cache[key] = t.reset_index(drop=True)
    return _cache[key]


def window(t, a, b):
    """Trades with a <= time < b."""
    return t[(t.time >= a) & (t.time < b)]


def tick_of(t):
    units = np.unique(np.rint(t.price.to_numpy() * 1e8).astype(np.int64))
    return int(np.gcd.reduce(units)), len(units)


def bar_check(t, row, bar):
    """Relative gaps (trades against table) of low and dollars of one bar."""
    w = window(t, T0 + bar * BAR_MS, T0 + (bar + 1) * BAR_MS)
    low, quote = float(LOW[row, bar]), float(QUOTE[row, bar])
    if len(w) == 0:
        both_empty = not quote > 0
        return (0.0, 0.0) if both_empty else (math.inf, -1.0)
    dollars = float((w.price * w.quantity).sum())
    low_gap = w.price.min() / low - 1 if low > 0 else math.inf
    quote_gap = dollars / quote - 1 if quote > 0 else math.inf
    return float(low_gap), float(quote_gap)


def market_price(t, start, hurried_seller, amount=10_000, seconds=60):
    """Mean by dollars of hurried trades from start; returns (price, dollars found, note)."""
    side = t[(t.buyer_is_maker == hurried_seller) & (t.time >= start)]
    inside = side[side.time < start + seconds * 1000]
    if len(inside) == 0:
        if len(side) == 0:
            return math.nan, 0.0, "no trade in cut"
        return float(side.price.iloc[0]), 0.0, "first after 60 s"
    usd = (inside.price * inside.quantity).to_numpy()
    before = np.cumsum(usd) - usd
    take = np.clip(amount - before, 0, usd)
    price = float((take * inside.price.to_numpy()).sum() / take.sum())
    return price, float(take.sum()), "" if take.sum() > amount - 1e-6 else "under amount"


def one(d, look):
    hour_ms = int(pd.Timestamp(d.hour_utc, tz="UTC").value // 10**6)
    hbar = (hour_ms - T0) // BAR_MS
    m = look[(look.hour == hbar) & (look["name"].str.split("/").str[0] == d.symbol)]
    assert len(m) == 1, (d.symbol, d.hour_utc, len(m))
    f = m.iloc[0]
    row = names.index(f["name"])
    t = trades(d.symbol, d.day)
    bar, sale = int(f.bar), int(f.sale)

    ref = float(CLOSE[row, hbar - 2])
    hit = [
        k for k in range(hbar, hbar + 12)
        if LOW[row, k] <= f.bid * 0.995 and QUOTE[row, k] >= 100_000
    ]
    out = dict(
        group=d.group, half=d.half, hour=d.hour_utc, symbol=d.symbol, bar_in_hour=bar - hbar,
        winner=bool(f.net >= 0), net=float(f.net), late=int(f.late), ended=bool(f.ended),
        ref_gap=ref / f.ref - 1, bid_gap=f.bid / (0.85 * f.ref) - 1,
        fill_bar_ok=bool(hit and hit[0] == bar), sale_off=sale - bar - 49,
    )

    gaps = [bar_check(t, row, hbar + k) for k in range(12)]
    bad = [k for k, (a, b) in enumerate(gaps) if abs(a) > 1e-3 or abs(b) > 1e-3]
    out["bars_ok"] = not bad
    out["bad_bars"] = ";".join(f"{k}:low{gaps[k][0]:+.4%}/usd{gaps[k][1]:+.4%}" for k in bad)
    hw = window(t, hour_ms - 600_000, hour_ms + 3_900_000)
    out["id_holes_hour"] = int((hw.id.diff().fillna(1) - 1).sum())
    out["edge_start_s"] = (hw.time.min() - (hour_ms - 600_000)) / 1000
    out["edge_end_s"] = (hour_ms + 3_900_000 - hw.time.max()) / 1000
    side = [bar_check(t, row, hbar + k) for k in (-2, -1, 12)]
    s = trades(d.symbol, d.sale_day)
    side += [bar_check(s, row, sale + k) for k in range(3)]
    out["other_bars_bad"] = sum(abs(a) > 1e-3 or abs(b) > 1e-3 for a, b in side)

    tick, levels = tick_of(t)
    bid_units = f.bid * 1e8
    ours = math.floor(bid_units / tick + 1e-6) * tick
    price_units = np.rint(t.price.to_numpy() * 1e8).astype(np.int64)
    arrive = hour_ms + 5_000
    live = (t.time >= arrive) & (t.time < hour_ms + 3_600_000)
    hits = t[live & (price_units < ours) & t.buyer_is_maker]
    cum = (hits.price * hits.quantity).cumsum().to_numpy()
    out.update(tick=tick / 1e8, levels=levels, round_down=1 - ours / bid_units,
               usd_below=float(cum[-1]) if len(cum) else 0.0)
    fill_end = T0 + (bar + 1) * BAR_MS
    for size in SIZES:
        i = int(np.searchsorted(cum, size - 1e-6))
        when = int(hits.time.iloc[i]) if i < len(cum) else None
        out[f"served_{size}"] = bool(when is not None and when < fill_end)
        out[f"served_later_{size}"] = bool(when is not None and when >= fill_end)
        out[f"sec_{size}"] = (when - hour_ms) / 1000 if when is not None else math.nan
    early = price_units[t.time.to_numpy() < arrive]
    out["below_at_arrival"] = bool(len(early) and early[-1] < ours)
    under = t[live & (price_units < ours)]
    if len(under) and out["served_10000"]:
        out["sec_first_to_served"] = out["sec_10000"] - (under.time.iloc[0] - hour_ms) / 1000
    out["low_vs_ours"] = float(window(t, arrive, fill_end).price.min() / (ours / 1e8) - 1)

    for label, src, start, hurried, ref_bar in (
        ("sale", s, T0 + sale * BAR_MS + 5_000, True, sale),
        ("buy", t, fill_end + 5_000, False, bar + 1),
    ):
        price, usd, note = market_price(src, start, hurried)
        opening = float(OPEN[row, ref_bar])
        first = window(src, T0 + ref_bar * BAR_MS, T0 + (ref_bar + 1) * BAR_MS)
        out[label] = price / opening - 1
        out[f"{label}_usd"] = usd
        out[f"{label}_note"] = note
        out[f"{label}_open_gap"] = first.price.iloc[0] / opening - 1 if len(first) else math.nan
    return out


def falling_seconds(table):
    """Dollar share of buyer_is_maker=True in seconds with a fast move, all drawn bid hours."""
    rows = []
    for d in table.drop_duplicates(["symbol", "hour"]).itertuples():
        hour_ms = int(pd.Timestamp(d.hour, tz="UTC").value // 10**6)
        t = window(trades(d.symbol, d.hour[:10]), hour_ms - 600_000, hour_ms + 3_900_000)
        t = t.assign(usd=t.price * t.quantity, sec=t.time // 1000)
        t["maker_usd"] = t.usd * t.buyer_is_maker
        g = t.groupby("sec").agg(first=("price", "first"), last=("price", "last"),
                                 usd=("usd", "sum"), maker=("maker_usd", "sum"))
        g["move"] = g["last"] / g["first"] - 1
        rows.append(g[["move", "usd", "maker"]])
    g = pd.concat(rows)
    res = {}
    for label, pick in (("fall_1pct", g.move <= -0.01), ("fall_0.3pct", g.move <= -0.003),
                        ("rise_0.3pct", g.move >= 0.003), ("rise_1pct", g.move >= 0.01),
                        ("all", g.move.notna())):
        x = g[pick]
        res[label] = dict(seconds=len(x), maker_share=float(x.maker.sum() / x.usd.sum()),
                          seconds_maker_over_half=float((x.maker > 0.5 * x.usd).mean()))
    return res


def shares(x, col):
    """Pooled share with 5-95% from drawing the hours again."""
    g = x.groupby("hour")[col].agg(["sum", "count"])
    hours = sorted(CROWD_HOURS)
    g = g.reindex(hours, fill_value=0).to_numpy(float)
    pick = np.random.default_rng(SEED).integers(0, len(hours), (DRAWS, len(hours)))
    tot = g[pick].sum(axis=1)
    boot = tot[:, 0] / tot[:, 1]
    lo, hi = np.nanquantile(boot, [0.05, 0.95])
    return f"{int(x[col].sum())}/{len(x)} = {x[col].mean():.1%} ({lo:.1%} to {hi:.1%})"


def diagnose(table, looks):
    """Why bars disagree, what the unserved and the five hand-picked fills did."""
    print("== bad bars: dollars gap of the bar, of its neighbours, of all 12, trades within 1 s")
    for r in table[~table.bars_ok].itertuples():
        hour_ms = int(pd.Timestamp(r.hour, tz="UTC").value // 10**6)
        hbar = (hour_ms - T0) // BAR_MS
        look = looks[r.half]
        row = names.index(look[(look.hour == hbar)
                               & look["name"].str.startswith(r.symbol + "/")]["name"].iloc[0])
        t = trades(r.symbol, r.hour[:10])
        usd = t.price * t.quantity
        diff, table_usd = [], []
        for k in range(-2, 13):
            a = T0 + (hbar + k) * BAR_MS
            diff.append(usd[(t.time >= a) & (t.time < a + BAR_MS)].sum() - QUOTE[row, hbar + k])
            table_usd.append(QUOTE[row, hbar + k])
        bad = [int(x.split(":")[0]) for x in r.bad_bars.split(";")]
        near = {k: round(float(usd[((t.time - (T0 + (hbar + k) * BAR_MS)).abs() < 1000)].sum()))
                for k in bad if r.group != "fault_may"}
        print(r.symbol, r.hour, "usd diff bars", {k: round(float(diff[k + 2])) for k in bad},
              "| all 12:", f"{sum(diff[2:14]) / sum(table_usd[2:14]):+.4%}",
              "| near start", near)
        if r.id_holes_hour:
            w = window(t, hour_ms - 600_000, hour_ms + 3_900_000)
            step = w.id.diff() - 1
            at = w.time[step > 0]
            gap = w.time.diff()
            print("    holes between", pd.to_datetime([at.min(), at.max()], unit="ms").strftime(
                "%H:%M:%S").tolist(), "longest pause s", gap.max() / 1000, "ending",
                pd.to_datetime(w.time.loc[gap.idxmax()], unit="ms").strftime("%H:%M:%S"))


def story(table, key):
    """One fill in words: times in seconds after the hour, levels in per cent of our price."""
    r = table[(table.symbol == key[0]) & (table.hour == key[1])].iloc[0]
    hour_ms = int(pd.Timestamp(r.hour, tz="UTC").value // 10**6)
    t = trades(r.symbol, r.hour[:10])
    tick = r.tick
    look = LOOKS[r.half]
    hbar = (hour_ms - T0) // BAR_MS
    f = look[(look.hour == hbar) & look["name"].str.startswith(r.symbol + "/")].iloc[0]
    ours = math.floor(f.bid / tick + 1e-6) * tick
    w = window(t, hour_ms + 5_000, hour_ms + 3_600_000)
    below = w[w.price < ours - tick / 2]
    hits = below[below.buyer_is_maker]
    print(r.group, r.symbol, r.hour, "winner" if r.winner else "loser", f"net {r.net:+.2%}")
    if len(below) == 0:
        print("    no trade below; low vs ours", f"{w.price.min() / ours - 1:+.3%}")
        return
    print(f"    first below {(below.time.iloc[0] - hour_ms) / 1000:.1f}s, last below "
          f"{(below.time.iloc[-1] - hour_ms) / 1000:.1f}s, trades {len(below)}, hurried sells "
          f"{len(hits)}, usd {(hits.price * hits.quantity).sum():,.0f}, deepest "
          f"{below.price.min() / ours - 1:+.2%}, fill bar {r.bar_in_hour}, served at "
          f"{r.sec_1000:.0f}/{r.sec_10000:.0f}/{r.sec_100000:.0f}s, sale {r.sale:+.2%}")


LOOKS: dict = {}


if __name__ == "__main__":
    draw = pd.read_csv(DRAW)
    looks = {h: pd.read_parquet(R10 / f"look{h}.parquet") for h in (1, 2)}
    LOOKS.update(looks)
    table = pd.DataFrame([one(d, looks[d.half]) for d in draw.itertuples()])
    table.to_csv(OUT / "mine.csv", index=False)
    crowd = table[table.group == "crowd"]
    CROWD_HOURS = set(crowd.hour)

    pd.set_option("display.width", 250)
    print("== inputs", dict(
        ref_gap=table.ref_gap.abs().max(), bid_gap=table.bid_gap.abs().max(),
        fill_bar_ok=int(table.fill_bar_ok.sum()), n=len(table),
        sale_off=int((table.sale_off != 0).sum()), late=int((table.late > 0).sum()),
        edge_start=table.edge_start_s.max(), edge_end=table.edge_end_s.max(),
        min_levels=int(table.levels.min()), max_round_down=table.round_down.max()))
    print("== bars")
    for g, x in table.groupby("group"):
        other = int((x.other_bars_bad > 0).sum())
        print(g, "agree", int(x.bars_ok.sum()), "of", len(x), "| id holes",
              int((x.id_holes_hour > 0).sum()), "| other bars bad", other)
    cols = ["group", "hour", "symbol", "bar_in_hour", "id_holes_hour", "bad_bars"]
    print(table[~table.bars_ok][cols].to_string(index=False))
    print("== crowd served")
    sets = {"winners": crowd[crowd.winner], "losers": crowd[~crowd.winner], "all": crowd}
    for label, x in sets.items():
        for size in SIZES:
            print(label, size, shares(x, f"served_{size}"),
                  "| served only after fill bar", int(x[f"served_later_{size}"].sum()))
        print(label, "agreeing bars only", shares(x[x.bars_ok], "served_10000"),
              "| below at arrival", int(x.below_at_arrival.sum()))
    for h, x in crowd.groupby("half"):
        print("half", h, "winners", shares(x[x.winner], "served_10000"),
              "losers", shares(x[~x.winner], "served_10000"))
    by = crowd.groupby(["hour", "winner"])[[f"served_{s}" for s in SIZES]].sum()
    by["n"] = crowd.groupby(["hour", "winner"]).size()
    print(by.to_string())
    print("== other groups")
    for g, x in table[table.group != "crowd"].groupby("group"):
        print(g, {s: (int(x[f"served_{s}"].sum()), len(x)) for s in SIZES},
              "W", (int(x[x.winner].served_10000.sum()), int(x.winner.sum())),
              "L", (int(x[~x.winner].served_10000.sum()), int((~x.winner).sum())))
    nofault = table[~table.group.str.startswith("fault")]
    print("all but fault", int(nofault.served_10000.sum()), len(nofault))
    print("== aggressor", json.dumps(falling_seconds(table), indent=1))
    print("== sale and buy against opening price (crowd), per cent")
    for label, x in sets.items():
        for col in ("sale", "buy"):
            v = x[col] * 100
            worst = v.min() if col == "sale" else v.max()
            print(label, col, f"mean {v.mean():+.3f} median {v.median():+.3f} worst {worst:+.3f}",
                  f"n {v.count()}", x[f"{col}_note"].value_counts().to_dict())
    print("open gap sale/buy", table.sale_open_gap.abs().max(), table.buy_open_gap.abs().max())
    print("== fewest dollars below")
    show = ["group", "hour", "symbol", "bar_in_hour", "usd_below", "served_1000", "served_10000",
            "served_100000", "sec_10000", "low_vs_ours", "net", "sale", "buy", "round_down"]
    print(crowd.sort_values("usd_below")[show].head(6).to_string(index=False))
    print("unserved crowd")
    print(crowd[~crowd.served_10000][show].to_string(index=False))
    print(crowd.sort_values("sale")[show].head(3).to_string(index=False))
    print("median usd_below", crowd.usd_below.median(), "median sec", crowd.sec_10000.median(),
          "median first-to-served", crowd.sec_first_to_served.median())
    diagnose(table, looks)
    print("== unserved, fault hours")
    cols = ["group", "hour", "symbol", "bar_in_hour", "usd_below", "served_1000", "served_10000",
            "served_later_10000", "low_vs_ours", "bars_ok", "winner"]
    print(table[~table.served_10000][cols].to_string(index=False))
    may = table[(table.group == "fault_may")]
    print(may.groupby("hour")[["served_1000", "served_10000", "served_100000"]].sum(),
          may.groupby("hour").size())
    print("may 13h served at 10000:", may[may.hour.str.endswith("13:00")].served_10000.sum())
    print("== five by hand")
    for key in (("UNFIUSDT", "2021-05-21 14:00"), ("FTMUSDT", "2021-09-07 14:00"),
                ("BATUSDT", "2021-09-07 15:00"), ("LDOUSDT", "2024-04-13 19:00")):
        story(table, key)
    u = table[~table.served_10000 & table.group.eq("fault_may")].iloc[0]
    story(table, (u.symbol, u.hour))
    under = crowd[crowd.sale_note == "under amount"]
    print("sale under amount", len(under), under.sale_usd.describe().round(0).to_dict())
    print("sale mean/median full only", crowd[crowd.sale_note == ""].sale.agg(["mean", "median"])
          .mul(100).round(3).to_dict())
    print("below at arrival", table[table.below_at_arrival][["group", "symbol", "hour"]]
          .to_string(index=False))
    print("usd100k later", crowd[crowd.served_later_100000].symbol.count())
