"""masters-r05: the band's saved series at the cost rule with the margin M at 0, H, 0.5 and 1 bp.

Arithmetic on saved traded value by fund and day; no rule is run.
"""
import pandas as pd
import r05_fade as fade
import r05_list as cost_rule

if __name__ == "__main__":
    d, p = fade.load(), cost_rule.prices()
    rows = []
    for label, m in (("none", 0.0), ("H", None), ("0.5 bp", 0.5), ("1 bp", 1.0)):
        net, paid, traded = 0.0, 0.0, 0.0
        for f in ("SPY", "QQQ"):
            bp = cost_rule.cost(p, f, "day", m).sum(axis=1).reindex(d.index)
            net = net + (d[f] - d[f"traded_{f}"] * bp / 1e4) / 2
            paid, traded = paid + d[f"traded_{f}"] * bp, traded + d[f"traded_{f}"]
        for a, b in (("2016", "2021"), ("2022", "2026"), ("2024-05-01", "2026")):
            x = net[a:b]
            rows.append([label, a, round(paid[a:b].sum() / traded[a:b].sum(), 2),
                         round(fade.sharpe(x), 2), round(x.mean() * 252e2, 2)])
    t = pd.DataFrame(rows, columns=["M", "from", "bp a side", "ratio", "% a year"])
    print(t.to_string(index=False))
