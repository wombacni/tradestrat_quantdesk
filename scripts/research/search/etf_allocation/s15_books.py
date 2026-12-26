# ruff: noqa: E501
"""Part d: EA36 beside the desk's records and the two-part book of the portfolio area, 2008-03 to 2018 (their development).

python s15_books.py dump <dir>   (reads the portfolio area's code, writes the daily series to a scratch folder)
python s15_books.py test <dir>"""
import sys
from pathlib import Path

mode, out = sys.argv[1], Path(sys.argv[2])
if mode == "dump":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "portfolio"))
    import combine
    import lib as plib
    import pandas as pd
    import yaml

    cfg = yaml.safe_load((plib.HERE / "books.yaml").read_text())
    d = {k: combine.build(cfg["books"][k], cfg["window"])[0] for k in ("two_part", "two_part_filter")}
    d |= {k: plib.load(k) for k in ("xa_trend", "rb_core", "ndx5", "sp5")}
    z = pd.DataFrame(d).loc["2008-03-03":"2018-12-31"]
    z["calm"] = z[["rb_core", "xa_trend"]].mean(axis=1)
    z.to_parquet(out / "books.parquet")
    print(z.describe().loc[["count", "mean", "std"]])
else:
    import pandas as pd
    from lib import alpha_t, cagr, maxdd, sharpe, trial
    from s14_sceptic import book, boot, sets, weights

    Z = pd.read_parquet(out / "books.parquet")
    for lab, q, f, a, b, st in sets():
        x, _, _ = book(weights(q, a, b), q, f, st)
        d = Z.index.intersection(x.index)
        z, x = Z.loc[d], x.loc[d]
        rf = f.reindex(d)
        mon = lambda s: (1 + s).groupby(s.index.to_period("M")).prod() - 1  # noqa: E731
        bad = (1 + q.S.fillna(0)).cumprod()
        bad = (bad < bad.rolling(200).mean()).shift(1).reindex(d).fillna(False).astype(bool)
        print("==", lab, d[0].date(), d[-1].date(), f"EA36 ret {cagr(x):.1%} SR {sharpe(x, rf):.2f} dd {maxdd(x):.0%}")
        for k in ("xa_trend", "rb_core", "ndx5", "two_part_filter"):
            al, t, be = alpha_t(x, z[k], rf, 21)
            print(f"   {k:16s} ret {cagr(z[k]):.1%} SR {sharpe(z[k], rf):.2f} dd {maxdd(z[k]):.0%} | correlation daily {x.corr(z[k]):.2f} monthly {mon(x).corr(mon(z[k])):.2f} stress days {x[bad].corr(z[k][bad]):.2f} | EA36 on it: alpha {al:.1%} t {t:.1f} beta {be:.2f}")
            trial("EA36", f"sceptic {lab}: beside {k}", dict(start=str(d[0].date()), end=str(d[-1].date()), sr=sharpe(x, rf), b_sr=sharpe(z[k], rf), alpha=al, t=t), "2008-2018, alpha on the record")
        al, t, _ = alpha_t(x, pd.concat([q.S.reindex(d), z[["xa_trend", "rb_core", "ndx5"]]], axis=1), rf, 21)
        print(f"   EA36 on stocks, xa_trend, rb_core and ndx5 together: alpha {al:.1%} t {t:.1f}")
        two = z.two_part_filter
        mom = 2 * two - z.calm  # the momentum half with its filter, month-end resets ignored
        for nm, y in [("two thirds book, a third EA36", 2 / 3 * two + x / 3), ("EA36 in place of the calm half", .5 * mom + .5 * x), ("two thirds book, a third 60/40", 2 / 3 * two + (.6 * q.S + .4 * q.BOND).reindex(d) / 3)]:
            (r1, r2), (s1, s2) = boot(y, two, rf)
            print(f"   {nm:32s} ret {cagr(y):.1%} SR {sharpe(y, rf):.2f} dd {maxdd(y):.0%} against the book {cagr(two):.1%} {sharpe(two, rf):.2f} {maxdd(two):.0%}: SR difference [{s1:+.2f}, {s2:+.2f}]")
            trial("EA36", f"sceptic {lab}: {nm}", dict(start=str(d[0].date()), end=str(d[-1].date()), ret=cagr(y), sr=sharpe(y, rf), mdd=maxdd(y), b_sr=sharpe(two, rf), b_mdd=maxdd(two)), "against pf_two_part_filter; daily reset, no cost between parts")
