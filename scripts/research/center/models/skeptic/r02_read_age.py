# ruff: noqa: E501
"""models-r02, the skeptic on the read: the return by the age of the contract, in the read and in 2022 to 2024.
python r02_read_age.py <folder of r02_read_build.py>"""
import sys

from r02_read_common import Built, blocks, correlation, np, pd, rd, weeks

EDGES = ((0, 90), (90, 180), (180, 365), (365, 9999))


def first_of(R):
    """First hour of each perpetual with a trade: from the list of coins."""
    return pd.to_datetime(R.get("coins")["um"]["first"]).to_numpy()


def main(folder):
    for which in ("check", "read"):
        R = Built(folder, which)
        s, first = R.get("steps"), first_of(R)
        print("=====", which)
        for form in ("stakes", "rest book", "known part"):
            if which == "check" and form != "stakes":
                continue
            b = R.book(form)
            on, y = R.on(b), 365 / R.on(b).sum()
            each, (side, days) = b.by_coin()[on], R.sides(form)
            age = (days.to_numpy()[:, None] - first[None]) / np.timedelta64(1, "D")
            gross = np.abs(each) > 0
            for a, z in EDGES:
                x = (age >= a) & (age < z)
                print(f"{form}: contracts {a} to {z} days old: net {each[x].sum() * y * 100:6.2f} points a year (long parts {side[:, 0][x].sum() * y * 100:6.1f}, short {side[:, 1][x].sum() * y * 100:6.1f}), coin-days {gross[x].sum()}")
            for yr in np.unique(days.year):
                k = days.year == yr
                x = age[k] < 365
                print(f"   {yr}: under a year {each[k][x].sum() * 365 / k.sum() * 100:.1f}, older {each[k][~x].sum() * 365 / k.sum() * 100:.1f}; mean contracts held {gross[k].sum(1).mean():.0f}, of them under a year {(gross[k] & x).sum(1).mean():.0f}")
            old = pd.Series(np.where(age >= 365, each, 0).sum(1), days)
            new = pd.Series(np.where(age < 365, each, 0).sum(1), days)
            wo, wn = weeks(old).to_numpy(), weeks(new).to_numpy()
            at = blocks(len(wo), 10000, 4)
            print("   older, 95% interval points a year", (np.quantile(wo[at].mean(1), (.025, .975)) * 365 / 7 * 100).round(1), "; under a year", (np.quantile(wn[at].mean(1), (.025, .975)) * 365 / 7 * 100).round(1))
        x, when = R.by_coin(), pd.Series(pd.to_datetime(R.get("coins")["um"]["first"]).to_numpy(), R.assets()).groupby(level=0).min()
        young = [a for a in x if (x[a] != 0).any() and when[a] >= R.a.replace(month=1, day=1)]
        print(f"coins whose first perpetual came within the span: {len(young)}, {x[young].sum().sum() * 36500 / len(x):.1f} of {x.sum().sum() * 36500 / len(x):.1f} points")
        # what the coins themselves did, and the ranking inside each group
        pick, st4 = s["pick"], s["step4"]
        agec = np.where(pick >= 0, (s["times"].to_numpy()[:, None] - first[np.maximum(pick, 0)]) / np.timedelta64(1, "D"), np.nan)
        judged = s["times"] >= R.a - pd.Timedelta(days=7)
        score, eb = s["score"]["final"], s["eb"]
        top, low = rd.outer(np.where(st4, score, np.nan), st4)
        for nm, g in (("under a year", agec < 365), ("older", agec >= 365)):
            u = st4 & g & np.isfinite(eb) & judged[:, None]
            rc = correlation(score, np.where(u, eb, np.nan), u)
            print(f"{nm}: share of ranked coins {u.sum() / (st4 & judged[:, None]).sum():.0%}, of best fifth {(u & top).sum() / (top & judged[:, None]).sum():.0%}, of worst fifth {(u & low).sum() / (low & judged[:, None]).sum():.0%}; mean week less beta: all {eb[u].mean() * 1e4:.0f} bp, best {eb[u & top].mean() * 1e4:.0f}, worst {eb[u & low].mean() * 1e4:.0f}; rank correlation inside {np.nanmean(rc):.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
