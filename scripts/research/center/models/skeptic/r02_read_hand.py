# ruff: noqa: E501
"""models-r02, the skeptic on the read, third attack of the head: four positions followed by hand from the raw zip files, and 60 drawn
symbol-months of bars against the joined tables. The raw files are read with Python's zipfile and csv alone; nothing of
scripts/data/crypto_archive.py is used. On the head's order. Prices go to the scratch folder only.
python r02_read_hand.py <folder of r02_read_build.py>"""
import csv
import datetime as dt
import io
import random
import sys
import zipfile
from pathlib import Path
from statistics import median

from r02_read_common import Built, np, pd, st

RAW = Path("ext/crypto_archive/raw/data")
UTC = dt.UTC
SEED = 20261229


def rows(path):
    """Lines of the one csv in a zip, without its header if it has one."""
    with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as f:
        out = list(csv.reader(io.TextIOWrapper(f, "utf-8")))
    return out[1:] if not out[0][0].lstrip("-").isdigit() else out


def when(stamp):
    """(time, digits of the stamp): 13 digits are milliseconds, 16 microseconds."""
    n = int(stamp)
    return dt.datetime.fromtimestamp(n / (1e6 if len(stamp) == 16 else 1e3), UTC).replace(tzinfo=None), len(stamp)


def month_file(market, symbol, kind, month):
    base = st.store() / RAW / ("futures/um" if market == "um" else "spot") / "monthly"
    if kind == "funding":
        return base / "fundingRate" / symbol / f"{symbol}-fundingRate-{month}.zip"
    return base / "klines" / symbol / kind / f"{symbol}-{kind}-{month}.zip"


def bars(market, symbol, kind, months):
    """open time -> line of the file."""
    out = {}
    for m in months:
        p = month_file(market, symbol, kind, m)
        if p.exists():
            out |= {when(r[0])[0]: r for r in rows(p)}
    return out


def months(a, z):
    return [str(m) for m in pd.period_range(a, z, freq="M")]


def spread_by_hand(symbol, upto):
    """Half-spread known at ``upto`` from 5-minute bars: the larger of the median of 30 ended days and of the last 12 bars."""
    b = bars("um", symbol, "5m", months(upto - dt.timedelta(days=32), upto))

    def gap(r):
        q, v, bb, bq, c = float(r[7]), float(r[5]), float(r[9]), float(r[10]), float(r[4])
        return (bq / bb - (q - bq) / (v - bb)) / 2 / c if bb > 0 and v - bb > 1e-9 * v else None
    days, midnight = [], dt.datetime(upto.year, upto.month, upto.day)
    for k in range(30, 0, -1):
        a = midnight - dt.timedelta(days=k)
        own = [b[t] for t in (a + dt.timedelta(minutes=5 * i) for i in range(288)) if t in b and int(b[t][8]) > 0]
        if not own:
            continue
        g = [x for x in map(gap, own) if x is not None]
        p = sorted({np.float32(x) for r in own for x in r[1:5]})
        d = [float(q) - float(o) for o, q in zip(p, p[1:], strict=False) if float(q) - float(o) > 1e-7 * float(p[-1])]
        days.append(max(median(g) if g else 0, (min(d) if d else 0) / 2 / float(own[-1][4]), 0.5e-4))
    last = [gap(b[t]) for t in (upto - dt.timedelta(minutes=5 * i) for i in range(1, 13)) if t in b and int(b[t][8]) > 0]
    last = [x for x in last if x is not None]
    return max(median(days), median(last) if last else 0, 0.5e-4)


def one(R, deal, account, note):
    m, b, s = R.get("market"), R.book(), R.get("steps")
    o = R.get("stakes")["orders"][int(deal["part"])]
    c, h = int(deal["coin"]), m.times[o.row].to_pydatetime()
    symbol, side = m.names[c].split("/")[0], "long" if deal["units"] > 0 else "short"
    # the forecast
    f = np.load(st.store() / "nl_results/center/ml_coin_week_rank_v2/read/forecasts.npz")
    d = int(pd.DatetimeIndex(f["times"]).get_loc(h))
    j = int(np.flatnonzero(s["pick"][d] == c)[0])
    row = np.flatnonzero((f["m"] == d) & (f["i"] == j))
    ok = s["step4"][d]
    place = int((s["score"]["final"][d][ok] > s["score"]["final"][d, j]).sum()) + 1
    n = len(o.long if side == "long" else o.short)
    # the bars
    fill, out = h + dt.timedelta(hours=1), h + dt.timedelta(hours=1 + 168)
    k = bars("um", symbol, "1h", months(h, out))
    p0, p1 = float(k[fill][1]), float(k[out][1])
    money = R.book().money[int(deal["part"])] / n
    units = account * money / p0 * (1 if side == "long" else -1)
    share = float(deal["units"]) * account / units
    units *= share                                        # below 1: free money did not reach for the whole part
    price = units * (p1 - p0)
    paid, stamps = 0.0, 0
    for mo in months(h, out):
        for r in rows(month_file("um", symbol, "funding", mo)):
            t = when(r[0])[0]
            t = (t + dt.timedelta(minutes=30)).replace(minute=0, second=0, microsecond=0)
            if fill < t <= out:
                paid -= units * float(k[t - dt.timedelta(hours=1)][4]) * float(r[2])
                stamps += 1
    hs0, hs1 = spread_by_hand(symbol, fill), spread_by_hand(symbol, out)
    cost = abs(units) * (p0 * (5e-4 + hs0) + p1 * (5e-4 + hs1))
    # the engine
    g = we_gain(m, deal, account)
    a, z = int(deal["entry"]), int(deal["exit"])
    own = abs(units) * (deal["entry_price"] * (5e-4 + m.hs[a - 1, c]) + deal["exit_price"] * (5e-4 + m.hs[z - 1, c]))
    note.write(f"{symbol} {side} {h} fill {fill} {p0} out {out} {p1} units {units}\n")
    print(f"{symbol} {side}: signal {h} UTC, forecast rows {len(row)}, values {[round(float(f[q][row[0]]), 4) for q in ('M0', 'M1', 'M2')]}, place {place} of {int(ok.sum())}, {n} coins a side")
    print(f"   fill: bar opens {fill}, engine row ends {m.times[a]}; open equal {np.float32(p0) == np.float32(deal['entry_price'])}; exit: bar opens {out}, engine row ends {m.times[z]}; open equal {np.float32(p1) == np.float32(deal['exit_price'])}; share of the part {share:.4f}")
    print(f"   half-spread by hand {hs0 * 1e4:.3f} and {hs1 * 1e4:.3f} bp, table {m.hs[a - 1, c] * 1e4:.3f} and {m.hs[z - 1, c] * 1e4:.3f}")
    print(f"   with {account:,} dollars at the start: stake {abs(units) * p0:.2f}, price {price:+.2f} by hand, {g['price']:+.2f} engine; funding {paid:+.2f} ({stamps} stamps), {g['funding']:+.2f} engine; cost if traded alone {cost:.2f}, {own:.2f}")
    assert np.isclose(b.equity[0], 1.0)


def we_gain(m, deal, account):
    c, a, z = int(deal["coin"]), int(deal["entry"]), int(deal["exit"])
    u = float(deal["units"]) * account
    return {"price": u * (deal["exit_price"] - deal["entry_price"]), "funding": -u * float((np.nan_to_num(m.mark[a:z, c]).astype(float) * m.funding[a:z, c]).sum())}


def tables_against_raw(R, rng):
    """40 perpetuals and 20 spot coins, each a month of 2025 or 2026 with a bar in the tables."""
    folder = st.store() / "nl_results/center/ml_coin_week_rank_v2/read/tables"
    for market, n in (("um", 40), ("spot", 20)):
        coins = pd.read_csv(folder / f"{market}_coins.csv", dtype=str, keep_default_na=False)
        t = {k: np.load(folder / f"{market}_{k}.npy", mmap_mode="r") for k in ("open", "high", "low", "close", "trades")}
        times = pd.date_range("2025-01-01 01:00", periods=t["open"].shape[1], freq="h")
        month = np.asarray(times - pd.Timedelta(hours=1)).astype("datetime64[M]").astype(str)
        there = [(i, mo) for i in range(len(coins)) for mo in np.unique(month[np.asarray(t["trades"][i]) > 0])]
        cells = bad = missing = extra = 0
        digits, names = {}, []
        for i, mo in rng.sample(there, n):
            symbol = coins["symbol"][i]
            got = rows(month_file(market, symbol, "1h", mo))
            names.append(f"{symbol} {mo}")
            on = {}
            for r in got:
                w, d = when(r[0])
                digits[d] = digits.get(d, 0) + 1
                if int(r[8]) > 0:
                    on[w] = r
            col = np.flatnonzero(month == mo)
            same_symbol = np.flatnonzero((coins["symbol"] == symbol).to_numpy())
            for q in col:
                w = (times[q] - pd.Timedelta(hours=1)).to_pydatetime()
                have = [x for x in same_symbol if t["trades"][x, q] > 0]
                if w in on and have:
                    for a, k in enumerate(("open", "high", "low", "close"), 1):
                        cells += 1
                        bad += np.float32(on[w][a]) != t[k][have[-1], q]
                elif w in on:
                    missing += 1
                elif have:
                    extra += 1
        print(f"{market}: {n} symbol-months, {cells} prices, different {bad}; hours only in the file {missing}, only in the tables {extra}; digits of the stamps {digits}")
        print("   ", ", ".join(names))


def main(folder):
    R, rng = Built(folder, "read"), random.Random(SEED)
    d, m = R.book().deals, R.get("market")
    d = d[d["why"] == "due"].reset_index(drop=True)
    year = np.array([m.times[k].year for k in d["entry"]])
    with (Path(folder) / "hand.txt").open("w") as note:
        for y in (2025, 2026):
            for sign in (1, -1):
                k = np.flatnonzero((year == y) & (np.sign(d["units"].to_numpy(float)) == sign) & (m.times[d["entry"].to_numpy(int)] >= R.a))
                one(R, d.iloc[k[rng.randrange(len(k))]], 100_000, note)
    tables_against_raw(R, rng)


if __name__ == "__main__":
    main(sys.argv[1])
