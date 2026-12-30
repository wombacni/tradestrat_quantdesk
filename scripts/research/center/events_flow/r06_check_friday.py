# ruff: noqa: E501
"""events_flow-r06 checker: looks C and D, built from the round page alone. Months 2021-01 to 2023-12; with --d-2024, look D on BTC 2024 and nothing else."""
import io
import math
import os
import sys
import zipfile
from datetime import UTC, date, datetime, timedelta

ROOT = os.path.join(os.environ["QUANTDESK_STORE"], "ext/crypto_archive/raw/data/futures/um/monthly/klines")
YEARS = (2021, 2022, 2023)
STEP = 300_000  # 5 minutes in ms
MARKS = {"0700": 7 * 60, "0800": 8 * 60, "0805": 8 * 60 + 5, "0930": 9 * 60 + 30}


def load(sym, years=YEARS):
    """{open time ms: (open, volume, trades)}; the first row of a stamp counts."""
    bars, twice = {}, 0
    for y in years:
        for m in range(1, 13):
            with zipfile.ZipFile(f"{ROOT}/{sym}/5m/{sym}-5m-{y}-{m:02d}.zip") as z:
                for line in io.TextIOWrapper(z.open(z.namelist()[0])):
                    f = line.split(",")
                    if not f[0].isdigit():
                        continue
                    t = int(f[0])
                    if t in bars:
                        twice += 1
                        continue
                    bars[t] = (float(f[1]), float(f[5]), int(f[8]))
    return bars, twice


def price(bars, day, minute, note):
    t = int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp() * 1000) + minute * 60_000
    for k in range(7):  # the bar itself and up to 30 minutes later
        b = bars.get(t + k * STEP)
        if b is not None and (b[1] == 0) != (b[2] == 0):
            note["vol_count_disagree"] += 1
        if b is not None and b[1] > 0:
            if k:
                note["substituted"].append((day.isoformat(), minute, k * 5))
            return b[0]
    note["no_price"].append((day.isoformat(), minute))
    return None


def build(bars, note, years=YEARS):
    """one record a calendar day: rule returns in bp (None: day not in that look), move 07-08 in bp."""
    out, d = [], date(years[0], 1, 1)
    while d <= date(years[-1], 12, 31):
        p = {k: price(bars, d, v, note) for k, v in MARKS.items()}
        r = {"day": d, "C": None, "D": None, "move": None}
        if p["0700"] and p["0800"]:
            r["move"] = (p["0800"] / p["0700"] - 1) * 1e4
        if p["0805"] and p["0930"]:
            r["C"] = (p["0930"] / p["0805"] - 1) * 1e4
            if r["move"] is not None:
                if p["0800"] == p["0700"]:
                    note["no_move"].append(d.isoformat())
                else:
                    r["D"] = -r["C"] if p["0800"] > p["0700"] else r["C"]
        out.append(r)
        d += timedelta(days=1)
    return out


def stats(x):
    n = len(x)
    mean = sum(x) / n
    return n, mean, math.sqrt(sum((v - mean) ** 2 for v in x) / (n - 1))


def compare(recs, look):
    fri = [r[look] for r in recs if r["day"].weekday() == 4 and r[look] is not None]
    oth = [r[look] for r in recs if r["day"].weekday() < 4 and r[look] is not None]
    a, b = stats(fri), stats(oth)
    err = math.sqrt(a[2] ** 2 / a[0] + b[2] ** 2 / b[0])
    return a, b, a[1] - b[1], err, (a[1] - b[1]) / err


def money(x, cost):
    run = top = fall = 0.0
    top2, fall2 = None, 0.0  # other reading: height starts at the first trade, not at zero
    for v in x:
        run += v - cost
        top = max(top, run)
        fall = max(fall, top - run)
        top2 = run if top2 is None else max(top2, run)
        fall2 = max(fall2, top2 - run)
    return run / 100, fall / 100, fall2 / 100


def fmt(v):
    return f"n={len(v)} mean {sum(v) / len(v):.2f}"


def main():
    for sym in ("BTCUSDT", "ETHUSDT"):
        note = {"substituted": [], "no_price": [], "no_move": [], "vol_count_disagree": 0}
        bars, twice = load(sym)
        recs = build(bars, note)
        nfri = sum(r["day"].weekday() == 4 for r in recs)
        noth = sum(r["day"].weekday() < 4 for r in recs)
        print(f"== {sym} days {len(recs)} Fridays {nfri} MonThu {noth} bars {len(bars)} twice {twice}")
        print("  substituted", note["substituted"], "\n  no price", note["no_price"], "\n  no move", note["no_move"], "vol/count disagree", note["vol_count_disagree"])
        for look in "CD":
            a, b, diff, err, ratio = compare(recs, look)
            print(f" look {look}: Fri n={a[0]} mean {a[1]:.4f} sd {a[2]:.4f} | MonThu n={b[0]} mean {b[1]:.4f} sd {b[2]:.4f}")
            print(f"   diff {diff:.4f} err {err:.4f} ratio {ratio:.4f} | mean>=22 {a[1] >= 22} ratio>=1.96 {ratio >= 1.96} PASS {a[1] >= 22 and ratio >= 1.96}")
            if sym != "BTCUSDT":
                continue
            fr = [r for r in recs if r["day"].weekday() == 4 and r[look] is not None]
            for y in YEARS:
                print(f"   {y}: Fri {fmt([r[look] for r in fr if r['day'].year == y])} | MonThu {fmt([r[look] for r in recs if r['day'].year == y and r['day'].weekday() < 4 and r[look] is not None])}")
            last = [r[look] for r in fr if (r["day"] + timedelta(days=7)).month != r["day"].month]
            rest = [r[look] for r in fr if (r["day"] + timedelta(days=7)).month == r["day"].month]
            print(f"   last Friday {fmt(last)} | other Fridays {fmt(rest)}")
            x = [r[look] for r in fr]
            top3 = sorted(range(len(x)), key=lambda i: x[i])[-3:]
            print(f"   without best three {fmt([v for i, v in enumerate(x) if i not in top3])}; best three {[(fr[i]['day'].isoformat(), round(x[i], 2)) for i in top3]}")
            for w, name in ((5, "Saturday"), (6, "Sunday")):
                print(f"   {name} {fmt([r[look] for r in recs if r['day'].weekday() == w and r[look] is not None])}")
            for cost in (11.0, 22.0):
                tot, fall, fall2 = money(x, cost)
                print(f"   cost {cost:.0f}: money {tot:.4f}% of stake (a year {tot / 3:.4f}%), largest loss {fall:.4f}% (height from first trade: {fall2:.4f}%)")
        if sym == "BTCUSDT":
            for name, days in (("Friday", (4,)), ("MonThu", (0, 1, 2, 3))):
                print(f"  move 07-08 signed {name} {fmt([r['move'] for r in recs if r['day'].weekday() in days and r['move'] is not None])}")


def look_d_2024():
    """Plan rule D on 2024, opened after the line VERDICT 2021 to 2023 named D as passed."""
    note = {"substituted": [], "no_price": [], "no_move": [], "vol_count_disagree": 0}
    bars, twice = load("BTCUSDT", (2024,))
    recs = build(bars, note, (2024,))
    fr = [r for r in recs if r["day"].weekday() == 4 and r["D"] is not None]
    x = [r["D"] for r in fr]
    y = [r["D"] for r in recs if r["day"].weekday() < 4 and r["D"] is not None]
    a, b = stats(x), stats(y)
    err = math.sqrt(a[2] ** 2 / a[0] + b[2] ** 2 / b[0])
    nfri = sum(r["day"].weekday() == 4 for r in recs)
    print(f"2024 days {len(recs)} Fridays {nfri} bars {len(bars)} twice {twice}")
    print("  substituted", note["substituted"], "\n  no price", note["no_price"], "\n  no move", note["no_move"], "vol/count disagree", note["vol_count_disagree"])
    print(f"D Friday n={a[0]} mean {a[1]:.4f} sd {a[2]:.4f} | above zero {a[1] > 0} at least 11 {a[1] >= 11}")
    print(f"MonThu n={b[0]} mean {b[1]:.4f} sd {b[2]:.4f} | diff {a[1] - b[1]:.4f} err {err:.4f} ratio {(a[1] - b[1]) / err:.4f}")
    top3 = sorted(range(len(x)), key=lambda i: x[i])[-3:]
    print(f"without best three {fmt([v for i, v in enumerate(x) if i not in top3])}; best three {[(fr[i]['day'].isoformat(), round(x[i], 2)) for i in top3]}")
    for cost in (11.0, 22.0):
        tot, fall, _ = money(x, cost)
        print(f"cost {cost:.0f}: money {tot:.4f}% of stake, largest loss {fall:.4f}%")
    r = fr[0]
    print(f"first Friday {r['day']} move {r['move']:.4f} D {r['D']:.4f}")


if __name__ == "__main__":
    if sys.argv[1:] == ["--d-2024"]:
        look_d_2024()
    elif not sys.argv[1:]:
        main()
    else:
        sys.exit("usage: r06_check_friday.py [--d-2024]")
