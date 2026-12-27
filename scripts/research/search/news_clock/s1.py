# ruff: noqa  (exploratory search code)
"""NC01, NC03 to NC07 as fixed in the plan."""
from nc import *
d = load(); print("rows", len(d), round(d.memory_usage().sum() / 1e6), "MB")
f10 = (d.m_earn < 30) | (d.m_oth < 30); none10 = ~f10 & ~d.prev8k
print("== NC01 decided 10:00")
up, dn, ov = d.gap >= 1, d.gap <= -1, d.P_1000 > d.open
study(d, "NC01", "A gap up held, filing", up & ov & f10, "1000"); study(d, "NC01", "B gap up held, no filing", up & ov & none10, "1000"); study(d, "NC01", "C gap down, no filing, bought", dn & none10, "1000")
tab = {}
for a, qa in (("up", up), ("down", dn)):
    for b, qb in (("held", ov if a == "up" else ~ov), ("turned", ~ov if a == "up" else ov)):
        for c, qc in (("earnings", d.m_earn < 30), ("other 8-K", (d.m_oth < 30) & (d.m_earn >= 30)), ("none", none10)):
            x = d[qa & qb & qc & ~d.nofile]; m, t = ct(x.xr1000_3, x.date); m0, t0 = ct(x.xr1000_0, x.date); tab[f"{a} {b} {c}"] = (len(x), round(m0, 1), round(t0, 1), round(m, 1), round(t, 1))
print(pd.DataFrame(tab, index=["n", "D", "t", "D+3", "t3"]).T); write("NC01", "table: gap x held x filing, 10:01 to close of D and D+3, less list (n, bp, t, bp, t)", str(tab))
# hindsight only: how many 'empty' gaps get a filing within the next sessions
r15 = d.R_1530 >= 2
earn, oth = d.m_earn < 360, (d.m_oth < 360) & (d.m_earn >= 360); none = (d.m_earn >= 360) & (d.m_oth >= 360) & ~d.prev8k
A = up & (d.P_1530 > d.open) & (d.pos1530 >= .8) & r15
B = up & (d.P_1530 < d.open) & (d.pos1530 <= .4) & r15
C = (d.e1530 >= 1) & (d.pos1530 >= .8) & (d.P_1530 > d.W_1530) & r15
for i, nm, q in (("NC03", "earnings", earn), ("NC04", "8-K without earnings", oth), ("NC05", "no filing", none)):
    print("==", i, nm); r = {}
    for v, s, l in (("A", A, "gap up, strong close"), ("B", B, "gap up, faded"), ("C", C, "up 1 ATR, strong close")): r[v] = study(d, i, f"{v} {l}, {nm}", q & s)
    a, b = r["A"], r["B"]; z = pd.concat([a[2], -b[2] * len(a[2]) / len(b[2])]); dt_ = pd.concat([a[1].date, b[1].date]); w = z.groupby(dt_).sum(); se = np.sqrt((pd.concat([a[2] - a[2].mean(), -(b[2] - b[2].mean()) * len(a[2]) / len(b[2])]).groupby(dt_).sum()**2).sum()) / len(a[2])
    df = a[2].mean() - b[2].mean(); print("   A less B", round(df, 1), "t", round(df / se, 1)); write(i, "A less B", f"{df:.1f} (t {df / se:.1f})")
print("== NC04 items"); tab = {}
for l, c in (("1.01 contracts", "m_101"), ("5.02 managers", "m_502"), ("7.01/8.01", "m_fd")):
    x = d[C & oth & (d[c] < 360) & ~d.nofile]; m, t = ct(x.xr1530_3, x.date); tab[l] = (len(x), round(m, 1), round(t, 1), round(float(np.nanmean(cost(x, 361))), 1))
print(tab); write("NC04", "table of C by item (n, ex bp, t, cost)", str(tab))
print("== NC06"); R10 = d.R_1000 >= 3
study(d, "NC06", "A earnings gap down, bought back by 15:30", dn & earn & r15 & (d.P_1530 > d.open) & (d.pos1530 >= .8)); study(d, "NC06", "B earnings gap down, over its open at 10:00", dn & (d.m_earn < 30) & R10 & ov, "1000"); study(d, "NC06", "C as A, 8-K without earnings", dn & oth & r15 & (d.P_1530 > d.open) & (d.pos1530 >= .8))
print("== NC07, held to D+5"); u = d.e1530 >= .5
study(d, "NC07", "A Friday evening", u & oth & (d.m_fri < 9999), h=5); study(d, "NC07", "B other evenings", u & oth & (d.m_eve < 9999) & (d.m_fri == 9999), h=5); study(d, "NC07", "C before the open", u & oth & (d.m_eve == 9999) & (d.m_oth < 0), h=5)
print("== splits of NC03 A and C: evening against morning")
for l, s in (("A", A), ("C", C)):
    for k, q in (("evening", d.m_earn < -570), ("morning", (d.m_earn >= -570) & (d.m_earn < 0))):
        study(d, "NC03", f"split of {l}: results {k}", earn & s & q, full=False)
