# ruff: noqa: E501, B905
"""Checker recomputation of crypto-r09 (counts, sign-free scatter), from the round page alone.

No mean, median or sign of a price move is computed: moves are multiplied by one random sign a day
before any spread is taken, and the error of a mean is the root of the summed squared day sums.
"""

import glob
import io
import json
import os
import zipfile

import numpy as np
import pandas as pd

STORE = os.environ["QUANTDESK_STORE"]
FUND = f"{STORE}/ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"
BARS = f"{STORE}/nl_results/crypto_base/dev/um_5"
T0 = 1577836800000  # 2020-01-01 00:00 UTC in ms
HOUR, BAR, DAY = 3600000, 300000, 86400000
THR = (0.001, 0.002, 0.003, 0.005, 0.01)
WINDOWS = {
    "-5..+5": (0, 1),
    "+5..+15": (2, 3),
    "+5..+35": (2, 7),
    "+5..+65": (2, 13),
    "-30..-5": (-5, -1),
}


def load_funding():
    out = []
    for sym in sorted(os.listdir(FUND)):
        for path in sorted(glob.glob(f"{FUND}/{sym}/*.zip")):
            with zipfile.ZipFile(path) as z:
                df = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
            df["sym"] = sym
            out.append(df)
    return pd.concat(out, ignore_index=True)


def counts(x):
    return f"{len(x):7d} {x.day.nunique():5d} {x.sym.nunique():4d}"


def table(x, label):
    print(f"\n== {label}: |rate| thr, sign: stamps days contracts")
    for t in THR:
        y = x[x.a >= t - 1e-12]
        parts = [("all", y), ("neg", y[y.r < 0]), ("pos", y[y.r > 0])]
        print(f"{t * 100:4.1f}% " + " | ".join(f"{n} {counts(v)}" for n, v in parts))


def main():
    df = load_funding()
    df["hour"] = (df.calc_time + HOUR // 2) // HOUR * HOUR
    off = df.calc_time - df.hour
    print("rows", len(df), "symbols", df.sym.nunique())
    print("symbols with SETTLED", df[df.sym.str.contains("SETTLED")].sym.nunique())
    print("offset ms min/max", off.min(), off.max(), "rows >1 s off", int((off.abs() > 1000).sum()))
    # one stamp per (symbol, hour): keep the row with the larger rate
    df["a"] = df.last_funding_rate.abs()
    df = df.sort_values(["sym", "hour", "a"]).drop_duplicates(["sym", "hour"], keep="last")
    print("rows without copies", len(df))
    df["r"] = df.last_funding_rate
    df["day"] = df.hour // DAY
    df["year"] = pd.to_datetime(df.hour, unit="ms").dt.year
    df = df.sort_values(["hour", "sym"]).reset_index(drop=True)

    dev = df[(df.year >= 2021) & (df.year <= 2024)]
    late = df[df.year >= 2025]
    table(dev, "A 2021-2024")
    table(late, "A 2025-2026")

    meta = json.load(open(f"{BARS}/done.json"))
    names = meta["names"]
    op, cl, qu = (np.load(f"{BARS}/{n}.npy", mmap_mode="r") for n in ("open", "close", "quote"))
    nbar = op.shape[1]
    rows = {}
    for i, n in enumerate(names):
        rows.setdefault(n.split("/")[0], []).append(i)

    # coverage, added after the comparison: full trading days in the bars without any funding row
    have = {s: set((g.hour.to_numpy() - T0) // DAY) for s, g in df[df.year <= 2024].groupby("sym")}
    print("\ncoverage 2021-24: full trading days without a funding row")
    for i, name in enumerate(names):
        full = np.flatnonzero((np.asarray(qu[i]).reshape(-1, 288) > 0).sum(1) == 288)
        miss = [x for x in full[full >= 366] if x not in have.get(name.split("/")[0], set())]
        if miss:
            first, last = (pd.Timestamp(T0 + int(miss[i]) * DAY, unit="ms") for i in (0, -1))
            print(f"  {name}: {len(miss)} days, {first:%Y-%m-%d} to {last:%Y-%m-%d}")

    # every funding row from 2020 to 2024 of a symbol that has bars
    f = df[df.year <= 2024].copy()
    f["k"] = (f.hour - T0) // BAR - 1  # bar that ends at the stamp
    n = len(f)
    q24, qb, qa = np.zeros(n), np.zeros(n), np.zeros(n)
    mv = {w: np.full(n, np.nan) for w in WINDOWS}
    has = np.zeros(n, bool)
    f = f.reset_index(drop=True)
    for sym, g in f.groupby("sym"):
        if sym not in rows:
            continue
        ix = g.index.to_numpy()
        k = g.k.to_numpy()
        o = np.array(op[rows[sym][0]], dtype=float)
        c = np.array(cl[rows[sym][0]], dtype=float)
        q = np.array(qu[rows[sym][0]], dtype=float)
        for j in rows[sym][1:]:  # a relisted symbol: series do not overlap
            o2, c2, q2 = (np.array(m[j], dtype=float) for m in (op, cl, qu))
            use = np.isfinite(o2)
            assert not (use & np.isfinite(o)).any(), sym
            o[use], c[use], q[use] = o2[use], c2[use], q2[use]
        q = np.nan_to_num(q)
        cum = np.concatenate([[0.0], np.cumsum(q)])
        has[ix] = True
        ok = (k >= 0) & (k < nbar)
        q24[ix[ok]] = cum[k[ok] + 1] - cum[np.maximum(k[ok] - 287, 0)]
        qb[ix[ok]] = q[k[ok]]
        ok1 = ok & (k + 1 < nbar)
        qa[ix[ok1]] = q[k[ok1] + 1]
        for w, (first, last) in WINDOWS.items():
            okw = (k + first >= 0) & (k + last < nbar)
            mv[w][ix[okw]] = c[k[okw] + last] / o[k[okw] + first] - 1
    f["q24"], f["qb"], f["qa"] = q24, qb, qa
    for w in WINDOWS:
        f[w] = mv[w]
    f["has"] = has
    f["trad"] = (f.q24 >= 1e6) & (f.qb >= 1e5)

    d = f[(f.year >= 2021) & (f.year <= 2024)]
    big = d[d.a >= 0.001 - 1e-12]
    print(
        "\nstamps >=0.1% 2021-24 whose symbol has no bar row:",
        int((~big.has).sum()),
        "symbols",
        big[~big.has].sym.nunique(),
        sorted(big[~big.has].sym.unique())[:20],
    )
    print(
        "stamps >=0.1% 2021-24 with no dollars in the 24 h before (symbol has a row):",
        int((big.has & (big.q24 == 0)).sum()),
    )
    t = d[d.trad]
    table(t, "B tradable 2021-2024")
    table(d[d.q24 >= 1e6], "B extra: 24 h condition only")
    print("\n== B negative tradable by year: stamps days contracts")
    for thr in THR:
        print(
            f"{thr * 100:4.1f}% "
            + " | ".join(
                f"{y} {counts(t[(t.a >= thr - 1e-12) & (t.r < 0) & (t.year == y)])}"
                for y in range(2021, 2025)
            )
        )
    print("\n== B middle USD in 5 min before / after (tradable)")
    for thr in THR:
        y = t[t.a >= thr - 1e-12]
        print(
            f"{thr * 100:4.1f}% "
            + " | ".join(
                f"{n_} {v.qb.median():,.0f} / {v.qa.median():,.0f}"
                for n_, v in (("all", y), ("neg", y[y.r < 0]), ("pos", y[y.r > 0]))
            )
        )

    rng = np.random.default_rng(20261231)
    days = np.sort(f.day.unique())
    sign = pd.Series(rng.choice([-1.0, 1.0], len(days)), index=days)
    print("\n== C negative tradable: n / days / scrambled sd % / rms % / error of a mean by day %")
    for thr in (0.003, 0.005):
        base = t[(t.r < 0) & (t.a >= thr - 1e-12)]
        cap = (
            base.sort_values(["hour", "a", "sym"], ascending=[True, False, True])
            .groupby("hour")
            .head(5)
        )
        for label, sel in (("all contracts", base), ("max 5", cap)):
            for per, ys in (
                ("2021-23", (2021, 2022, 2023)),
                ("2024", (2024,)),
                ("all", (2021, 2022, 2023, 2024)),
            ):
                s = sel[sel.year.isin(ys)]
                print(
                    f"<= -{thr * 100:.1f}% {label} {per}: stamps {len(s)} days {s.day.nunique()}"
                    f" contracts {s.sym.nunique()}"
                )
                for w in WINDOWS:
                    z = s[np.isfinite(s[w])]
                    x = (
                        z[w].to_numpy() * sign.loc[z.day].to_numpy()
                    )  # negative rate: the long receives
                    err = np.sqrt((pd.Series(x).groupby(z.day.to_numpy()).sum() ** 2).sum()) / len(
                        x
                    )
                    sd = 100 * x.std(ddof=1)
                    print(
                        f"    {w:8s} n {len(x):5d} days {z.day.nunique():4d} sd {sd:6.3f}"
                        f" rms {100 * np.sqrt((x**2).mean()):6.3f} err {100 * err:6.4f}"
                    )

    # D: calm stamp of the same contract at the same hour of the day
    calm = f[f.a <= 0.0002 + 1e-12]
    calm_all = set(zip(calm.sym, calm.hour, strict=False))
    traded = calm[np.isfinite(calm["-5..+5"])]
    calm_bar = set(zip(traded.sym, traded.hour, strict=False))
    calm_trad = set(zip(calm[calm.trad].sym, calm[calm.trad].hour, strict=False))
    y = t[t.a >= 0.002 - 1e-12]
    print("\n== D tradable |rate|>=0.2%:", len(y), "neg", int((y.r < 0).sum()))
    for label, s in (
        ("funding rows 2020-24", calm_all),
        ("... with trades -5..+5", calm_bar),
        ("... itself tradable", calm_trad),
    ):
        found = np.array(
            [
                any((sym, h - i * DAY) in s for i in range(3, 31))
                or any((sym, h + i * DAY) in s for i in range(3, 31))
                for sym, h in zip(y.sym, y.hour, strict=False)
            ]
        )
        print(
            f"  {label}: with calm {int(found.sum())}, neg {int(found[(y.r < 0).to_numpy()].sum())}"
        )


if __name__ == "__main__":
    main()
