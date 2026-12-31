# ruff: noqa: E501
"""events_flow-r08: how many pauses after falls could there be at most? The conditions of the finder are loosened one by one. A check of the gate, not a new definition; no price after a reopening.
Run: python r08_loose.py > docs/research/center/departments/events_flow/notes/events_flow-r08_loose.txt"""

import r08_count as c

if __name__ == "__main__":
    h = c.pauses()
    k = ~h.mw & (h.b < 950) & (h.end == 960) & ~c.spring(h.date) & (h.side < 0)
    z = h["size"] / h.band
    vol = h.re_vol >= 3 * h.med_vol

    def show(name, m):
        q = h[m]
        print(f"  {name:88s} {len(q):6d} on {q.date.nunique():4d} days; first of the share that day {len(q.drop_duplicates(['date', 'label'])):5d}")

    print("falls outside February to April 2020, 2016 to 2021 (gate: 300 on 100 days)")
    p5, g = h["last"] >= 5, h.gap.between(4, 29)
    show("as defined", k & p5 & g & (h.lively >= .9) & (h.quiet <= 1) & (z >= .7))
    show("price from 1 dollar", k & g & (h.lively >= .9) & (h.quiet <= 1) & (z >= .7))
    show("move from half the band", k & p5 & g & (h.lively >= .9) & (h.quiet <= 1) & (z >= .5))
    show("share traded in 6 of 10 minutes, no rule for the ten minutes before", k & p5 & g & (z >= .7))
    show("the same, reopening bar at least three times the middle minute", k & p5 & g & (z >= .7) & vol)
    show("the same, exactly 4 or 5 empty minutes", k & p5 & h.gap.between(4, 5) & (z >= .7) & vol)
    show("everything loosened: 1 dollar, 6 of 10 minutes, half the band, large reopening bar", k & g & (z >= .5) & vol)
    t = h[h.pause & (h.date >= "2020-02-24") & (h.date.dt.year == 2020)]
    u = h[h.pause & (h.date.dt.year == 2021)]
    print("both sides, any price, for the operators' report (Tier 1 shares: roughly 1,400 from 24 Feb to 31 Dec 2020, roughly 75 in 2021, about 1,000 names):", "S&P 500 and Nasdaq-100", int((t.grp == 1).sum()), int((u.grp == 1).sum()), "; S&P 400", int((t.grp == 2).sum()), int((u.grp == 2).sum()), "; S&P 600", int((t.grp == 3).sum()), int((u.grp == 3).sum()))
