# ruff: noqa
"""masters-r08: one table of every saved row on single US shares and US funds outside the four largest, from the trial
files, and the rule of choice of the round page applied to it. Reads saved figures only; no price and no return is loaded.

  python scripts/research/center/masters/r08_table.py [out.csv]

A row that does not parse is kept as "no figure" with its file and line, so that nothing disappears."""
from __future__ import annotations
import csv, math, re, sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
S = ROOT / "scripts/research/search"
C = ROOT / "scripts/research/center"
RES = ROOT / "docs/research/next-level/results"
NUM = r"[-+]?\d+(?:\.\d+)?"
rows: list[dict] = []


def f(x):
    try:
        v = float(str(x).replace("+", "").replace("%", ""))
        return None if math.isnan(v) else v
    except (TypeError, ValueError):
        return None


def kv(s):
    return dict(p.split("=", 1) for p in s.split("; ") if "=" in p)


def yrs(s):
    """'25/16/6/21/34' to a list; empty cells are left out."""
    return [v for v in (f(p) for p in str(s or "").split("/")) if v is not None]


def add(src, line, idea, variant, period, market="share", kind="rule", **k):
    rows.append(dict(src=src, line=line, idea=idea, variant=variant, period=period, market=market, kind=kind, **k))


def read(p):
    with open(p, newline="") as h:
        r = list(csv.reader(h))
    return [(i + 2, x) for i, x in enumerate(r[1:]) if x]


def kind_of(text):
    t = text.lower()
    if "void" in t:
        return "void"
    if t.startswith(("table", "measure", "cut", "check", "split", "groups")) or "without 2020" in t or "without the " in t \
            or "without tsla" in t or "check" in t:
        return "cut"
    return "rule"


# ---- per case, minute bars
def intraday_stocks():
    p = "search/intraday_stocks"
    for n, r in read(S / "intraday_stocks/trials.csv"):
        d = kv(r[3]); g = f(d.get("gross"))
        if g is None:
            add(p, n, r[0], r[1], r[2], kind="none", text=r[3][:200]); continue
        o, ot = f(d.get("others")), f(d.get("over_others_t"))
        if o is None and "placebo" in d:
            o, ot = f(d["placebo"]), f(d.get("over_placebo_t"))
        yard = "like shares" if "others" in d else "random later entry" if "placebo" in d else "none"
        if yard == "none" and (m := re.search(rf"random entry on all selected days ({NUM})", r[4] or "")):
            o, yard = f(m[1]), "random entry, same shares"
        if yard == "none" and r[0] == "IS01":          # the wide list has no draw of its own; that of the same rule is on the page
            o, yard = 3.2, "random entry, same rule on the members"
        lead = g - (o or 0)
        se = abs(g / f(d["t"])) if f(d.get("t")) else None
        c = f(d["cost"])
        k = "cut" if "least in play" in r[1] or "paper sizing" in r[1] else kind_of(r[1])
        add(p, n, r[0], r[1], r[2], kind=k, n_year=f(d.get("n_year")), lead=lead, plain=g, yard=yard,
            t=ot if ot is not None else (lead / se if se else None), cost=c, net=lead - c,
            t_net=(lead - c) / se if se else None, years=yrs(d.get("gross_by_year")), years_of="plain gain")


def pressure():
    p = "search/pressure"
    for n, r in read(S / "pressure/trials.csv"):
        d = kv(r[3]); g = f(d.get("excess"))
        if g is None:
            add(p, n, r[0], r[1], r[2], kind="none", market="fund" if r[0] == "P12" else "share", text=r[3][:200]); continue
        later = "; ".join(f"{k}={d[k]}" for k in ("excess_open", "excess_0936", "excess_1001", "excess_close1", "excess_first5") if k in d)
        add(p, n, r[0], r[1] + (" [short]" if (r[4] or "").startswith("short") else ""), r[2], kind=kind_of(r[1]), n_year=f(d["n_year"]), lead=g,
            plain=f(d["gross"]), yard="like shares", t=f(d["t_excess"]), cost=f(d["cost"]), net=f(d["net_excess"]),
            t_net=f(d["t_net_excess"]), years=yrs(d["excess_by_year"]), years_of="lead", between=later)


def news_clock():
    p = "search/news_clock"
    for n, r in read(S / "news_clock/trials.csv"):
        if len(r) < 4:
            continue
        d = kv(r[3]); c = f(d.get("cost")); g = f(d.get("ex"))
        if g is not None and "net_by_year" in d:
            add(p, n, r[0], r[1], r[2], kind=kind_of(r[1]), n_year=f(d["n_year"]), lead=g, plain=f(d.get("gross")), yard="like shares",
                t=f(d["t"]), cost=c, net=f(d["net"]), t_net=f(d["t_net"]), years=[y + c for y in yrs(d["net_by_year"])],
                years_of="lead", between="less list to the close of D, D+1, D+2, D+3, D+5: " + d.get("path", ""))
        elif r[0] == "NC09" and "at_10" in d:
            add(p, n, r[0], r[1], r[2], n_year=f(d["n_year"]), lead=f(d["close_ex"]), plain=f(d["close"]), yard="like shares", t=f(d["t"]),
                years=yrs(d["by_year"]), years_of="plain gain", between=f"by the open {d['open']}, by 10:00 {d['at_10']}")
        elif r[0] == "NC09" and "net_ex" in d:
            g = f(d.get("gross")); short = "mirror" in r[1]
            add(p, n, r[0], r[1], r[2], kind="cut", n_year=f(d["n_year"]), lead=f(d["net_ex"]), plain=g,
                yard="like shares, after exit cost", t=f(d.get("t_net") or d["t"]), net=f(d["net_ex"]), t_net=f(d.get("t_net") or d["t"]),
                years=yrs(d["by_year"]), years_of="after exit cost", note="entry spread not charged" + ("; short" if short else ""))
        elif r[0] == "NC10" and r[3].startswith("D+0"):
            for h in ("D+0", "D+1", "D+3", "D+5", "D+20"):
                m = re.search(rf"{re.escape(h)}=({NUM}) \(t ({NUM})\)", r[3])
                add(p, n, r[0], f"{r[1]} {h}", r[2], n_year=f(d["n_year"]), lead=f(m[1]), yard="like shares", t=f(m[2]),
                    years=yrs(d["D+5 by year"]) if h == "D+5" else [], years_of="lead")
        elif r[0] == "NC01" and r[1].startswith("table"):
            for nm, d0, t0, d3, t3 in re.findall(rf"'([^']+)': \(\d+, ({NUM}), ({NUM}), ({NUM}), ({NUM})\)", r[3]):
                for h, a, b in (("to the close of D", d0, t0), ("to D+3", d3, t3)):
                    add(p, n, r[0], f"cell: {nm} {h}", r[2], kind="cut", lead=f(a), yard="like shares", t=f(b), cost=17., net=f(a) - 17, t_net=0., years=[], note="cost as in the other rows of the idea")
        elif r[0] == "NC04" and r[1].startswith("table"):
            for nm, k, a, b, c1 in re.findall(rf"'([^']+)': \((\d+), ({NUM}), ({NUM}), ({NUM})\)", r[3]):
                add(p, n, r[0], f"cell: {nm}", r[2], kind="cut", n_year=int(k) / 5, lead=f(a), yard="like shares", t=f(b), cost=f(c1), net=f(a) - f(c1), t_net=0., years=[])
        else:
            add(p, n, r[0], r[1], r[2], kind="none", text=r[3][:200])


def intraday():
    p = "search/intraday"
    shares = {"IN05", "IN06", "IN30"}
    big4 = {"IN04", "IN02", "IN08", "IN09", "IN14", "IN16", "IN21", "IN10", "IN11", "IN17", "IN18", "IN19", "IN22", "IN24", "IN25", "IN26", "IN27",
            "IN28", "IN31", "IN32", "IN33", "IN34", "IN37", "IN38", "IN39", "IN42", "IN35"}
    for n, r in read(S / "intraday/trials.csv"):
        i, v = r[0], r[1]
        mk = "share" if i in shares or (i == "IN07" and "stocks" in v) or (i in ("IN20", "IN15") and "stock" in v.lower()) else "four funds" if i in big4 or "SPY" in v else "fund"
        d = kv(r[3]); g, t, yard = None, None, "none"
        if f(d.get("bp_day_held")) is not None:
            other = f(d.get("bp_all_days")) if "bp_all_days" in d else f(d.get("spy_bp_all_days"))
            g, t, yard = f(d["bp_day_held"]) - (other or 0), f(d.get("t_held_vs_other") or d.get("t_held")), "same funds, all days"
        elif f(d.get("gross_bp_vs_group")) is not None and f(d.get("t_vs_group")) is not None:
            g, t, yard = f(d["gross_bp_vs_group"]), f(d["t_vs_group"]), "like shares"
        elif f(d.get("gross_bp")) is not None:
            g, t = f(d["gross_bp"]), f(d.get("t_gross") or d.get("t_by_day"))
            if f(d.get("always_session_bp")) is not None:
                g, yard = g - f(d["always_session_bp"]), "same funds, all sessions"
        elif f(d.get("against_all_300")) is not None:
            g, t, yard = f(d["against_all_300"]), f(d["t_against"]), "like shares"
        elif f(d.get("bp")) is not None:
            g, t = f(d["bp"]), f(d.get("t"))
        if g is None:
            add(p, n, i, v, r[2], market=mk, kind="none", text=r[3][:160]); continue
        c = f(d.get("cost_round_trip_bp"))
        if c is None and f(d.get("sharpe")) is not None and f(d.get("sharpe_2x")) is not None and f(d.get("turnover_y")) and f(d.get("vol")):
            c = (f(d["sharpe"]) - f(d["sharpe_2x"])) * f(d["vol"]) / f(d["turnover_y"]) * 1e4 / 100 * 2
        m = re.match(r"(\d+)/(\d+)", d.get("yrs_pos", ""))
        add(p, n, i, v, r[2], market=mk, kind=kind_of(v + " " + (r[4] or "")), n_year=(f(d["turnover_y"]) / 2 if f(d.get("turnover_y")) else None),
            lead=g, yard=yard, t=t, cost=c, net=g - c if c is not None else None, t_net=f(d.get("alpha_t")), up=(int(m[1]), int(m[2])) if m else None,
            years_of="after cost", years=[])


# ---- events: per event and as a book
def events():
    p = "search/events"
    single = set("ev01 ev02 ev03 ev04 ev05 ev06 ev07 ev08 ev09 ev10 ev11 ev12 ev13 ev14 ev15 ev16 ev18 ev19 ev23 ev24 ev54 ev55 ev56 ev59".split())
    voided = {}
    allr = read(S / "events/trials.csv")
    for n, r in allr:                                   # ev01 and ev04 were run again after a fault; the first rows are void
        if r[0] in ("ev01", "ev04"):
            voided.setdefault((r[0], r[1]), []).append(n)
    for n, r in allr:
        t = r[3]; mk = "share" if r[0] in single else "fund"
        m = re.search(rf"events (\d+); per event vs size-matched EW ({NUM}) bp \(t ({NUM})\).*vs matched EW ({NUM})%/y \(t ({NUM})\), 2x cost ({NUM})", t)
        if m:
            yrs_n = 5 if r[2].startswith("2017") else 6
            k = "void" if len(voided.get((r[0], r[1]), [])) > 1 and n == voided[(r[0], r[1])][0] else kind_of(r[1])
            net, tn, two = f(m[4]), f(m[5]), f(m[6]); cy = net - two
            se = abs(net / tn) if tn else None
            add(p, n, r[0], r[1], r[2], kind=k, n_year=int(m[1]) / yrs_n, lead=f(m[2]), yard="like shares", t=f(m[3]), t_net=tn, net_year=net, cost_year=cy,
                gross_year=net + cy, t_gross_year=(net + cy) / se if se else None, years=[], note="case from events, after cost from the book, points a year")
            continue
        m = re.search(rf"mean ({NUM}) bp(?:/month)?(?: vs \w+)?,? t ({NUM})", t) or re.search(rf"extra ({NUM}) \(t ({NUM})", t) \
            or re.search(rf"vs SPY ({NUM}) bp \(t ({NUM})\)", t) or re.search(rf"mean ({NUM}) bp t ({NUM})", t)
        if m:
            y = [f(x) for x in re.findall(rf"\d{{4}}: ({NUM})", t)]
            if mk == "fund" and re.search(r"SPY|IWM|SMB|QQQ|placebo|history|1927|1955|market", r[1]):
                mk = "four funds or published series"
            add(p, n, r[0], r[1], r[2], market=mk, kind=kind_of(r[1]), lead=f(m[1]), yard="index or group", t=f(m[2]), years=y, years_of="lead")
        else:
            add(p, n, r[0], r[1], r[2], market=mk, kind="none", text=t[:160])


# ---- books with a lead a year
def books():
    pats = {"us_stocks": (rf"turn ({NUM})x n (\d+); vs EW ({NUM})% \(t ({NUM})\) 2x cost ({NUM})%", "share"),
            "holdings": (rf"turn ({NUM})x n (\d+); vs group ({NUM})% \(t ({NUM})\) 2x cost ({NUM})%", "share"),
            "closed_end_funds": (rf"turn ({NUM})()(?:.*?)vsEW ({NUM})% \(t ({NUM})\)(?:.*?)2x cost ret {NUM}% vsEW ({NUM})%", "closed-end fund")}
    for a, (pat, mk) in pats.items():
        for n, r in read(S / a / "trials.csv"):
            m = re.search(pat, r[3])
            q = re.search(rf"turn ({NUM}) n (\d+); EW {NUM}% excess ({NUM})% \(t ({NUM})\).*?years (\d+)/(\d+)", r[3]) if a == "us_stocks" and not m else None
            if q:                                       # the second agent's format; his cost is not printed: 0.3 points a turn, as in the first agent's rows
                turn, net, tn = f(q[1]), f(q[3]), f(q[4]); cy = .3 * turn; se = abs(net / tn) if tn else None
                add("search/" + a, n, r[0], r[1], r[2], market=mk, kind=kind_of(r[1]), n_year=turn, lead=(net + cy) / turn * 100, yard="like shares", t=(net + cy) / se if se else None,
                    cost=30., net=net / turn * 100, t_net=tn, net_year=net, cost_year=cy, gross_year=net + cy, up=(int(q[5]), int(q[6])), years_of="after cost", years=[],
                    note="case = lead a year / turnover; cost assumed")
                continue
            if not m:
                add("search/" + a, n, r[0], r[1], r[2], market=mk, kind="none", text=r[3][:160]); continue
            turn, net, tn, two = f(m[1]), f(m[3]), f(m[4]), f(m[5]); cy = net - two
            se = abs(net / tn) if tn else None
            y = re.search(r"years (\d+)/(\d+)|yrs\+ (\d+)/(\d+)", r[3])
            up = tuple(int(x) for x in y.groups() if x) if y else None
            add("search/" + a, n, r[0], r[1], r[2], market=mk, kind=kind_of(r[1] + " " + r[3]), n_year=turn, lead=(net + cy) / turn * 100 if turn else None,
                yard="like shares", t=(net + cy) / se if se else None, cost=cy / turn * 100 if turn else None, net=net / turn * 100 if turn else None, t_net=tn,
                net_year=net, cost_year=cy, gross_year=net + cy, up=up, years_of="after cost", years=[], note="case = lead a year / turnover")


def smid():
    p = "search/smid_weekly"
    for n, r in read(S / "smid_weekly/trials.csv"):
        t = r[3]
        m = re.search(rf"gross active ({NUM})%, net active ({NUM})% \(t ({NUM})\).*?turnover ({NUM})x, cost ({NUM})%", t)
        if m:
            g, net, tn, turn, c = (f(x) for x in m.groups()); se = abs(net / tn) if tn else None
            y = [f(b) for a, b in re.findall(rf"(\d{{4}}):({NUM})%", t)]
            add(p, n, r[0], r[1], r[2], kind="void" if "void" in (r[4] if len(r) > 4 else "").lower() else kind_of(r[1]), n_year=turn, lead=g / turn * 100,
                yard="like shares", t=g / se if se else None, cost=c / turn * 100, net=net / turn * 100, t_net=tn, gross_year=g, net_year=net, cost_year=c,
                years=[v + c for v in y], years_of="lead", note="case = lead a year / turnover")
            continue
        m = re.search(rf"net active ({NUM})% \(t ({NUM})\), double cost ({NUM})%.*?turnover ({NUM})x", t)
        if m:
            net, tn, two, turn = (f(x) for x in m.groups()); c = net - two; g = net + c; se = abs(net / tn) if tn else None
            y = [f(b) for a, b in re.findall(rf"(\d{{4}}):({NUM})%", t)]
            add(p, n, r[0], r[1], r[2], kind="cut", n_year=turn, lead=g / turn * 100, yard="like shares", t=g / se if se else None, cost=c / turn * 100, net=net / turn * 100, t_net=tn,
                gross_year=g, net_year=net, cost_year=c, years=[v + c for v in y], years_of="lead", note="case = lead a year / turnover; list chosen after the look")
            continue
        m = re.search(rf"gross active ({NUM})% \(t ({NUM})\)", t)
        if m:                                           # the same books by list and at measured spreads
            for nm, g, tt, c in re.findall(rf"(\w+) ({NUM})% \(t ({NUM}), cost ({NUM})%", t):
                add(p, n, r[0], f"{r[1]}, list {nm}", r[2], kind="none", yard="like shares", t=f(tt), gross_year=f(g), cost_year=f(c), net_year=f(g) - f(c), years=[],
                    lead=None, note="lead a year only")
            continue
        m = re.search(rf"gross ({NUM}) bp a day over the universe \(t ({NUM})\); a round trip costs about ({NUM}) bp", t)
        if m:
            add(p, n, r[0], r[1], r[2], lead=f(m[1]), yard="like shares", t=f(m[2]), cost=f(m[3]), net=f(m[1]) - f(m[3]), t_net=-9,
                years=[f(b) for a, b in re.findall(rf"(\d{{4}}):({NUM})", t)], years_of="lead")
        else:
            mk = "share" if r[0][:4] in ("SW06", "SW07", "SW08", "SW09", "SW11", "SW12", "SW13", "SW14", "SW15", "SW16") else "fund"
            add(p, n, r[0], r[1], r[2], market=mk, kind="none", text=t[:160])


def discovery():
    p = "search/discovery"
    for n, r in read(S / "discovery/trials.csv"):
        m = re.search(rf"({NUM}) bp net of list(?: before cost)? \(t ({NUM})", r[3])
        k = "void" if "void" in (r[4] if len(r) > 4 else "") else "rule" if r[0].startswith(("D", "C1", "F")) else "cut"
        if r[0] in ("NOISE", "AHEAD", "COVER") or not m:
            add(p, n, r[0], r[1], r[2], kind="none" if k != "void" else k, text=r[3][:160]); continue
        h = re.search(r"(\d+) sessions", r[1])
        L, t = f(m[1]), f(m[2]); se = abs(L / t) if t else None
        add(p, n, r[0], r[1], r[2], kind=k, n_year=252 / int(h[1]) if h else None, lead=L, yard="like shares", t=t, cost=30., net=L - 30,
            t_net=(L - 30) / se if se else None, years=[], note="cost by the area's own books (R3: 2.5% a year at 8.4 round trips), not charged in the row")


def etf():
    p = "search/etf_allocation"
    for n, r in read(S / "etf_allocation/trials.csv"):
        vol, sh, al, at, turn, sh2 = f(r[4]), f(r[5]), f(r[9]), f(r[10]), f(r[11]), f(r[12])
        if al is None or at is None:
            add(p, n, r[0], r[1], r[2], market="fund", kind="none"); continue
        c = (sh - sh2) * vol if None not in (sh, sh2, vol) else None
        se = abs(al / at) if at else None
        g = al + c if c is not None else al
        far = int(r[2][:4]) < 1993 or re.search(r"French|Japan|futures|industr|Britain|Germany|corners|long 19|\b19[2-8]\d\b", r[1])
        add(p, n, r[0], r[1], r[2], market="published series, abroad or futures" if far else "fund", kind=kind_of(r[1] + " " + r[13]), n_year=turn / 2 if turn else None, yard="alpha against its yardstick",
            lead=g / (turn / 2) * 1e4 if turn else None, t=g / se if se else None, cost=c / (turn / 2) * 1e4 if c is not None and turn else None,
            net=al / (turn / 2) * 1e4 if turn else None, t_net=at, gross_year=g * 100, net_year=al * 100, cost_year=c * 100 if c is not None else None, years=[],
            note="alpha a year / half the turnover")


def others():
    for a, mk in (("volatility", "volatility fund"), ("exits", "overlay on a finished book"), ("literature", "timing or published"), ("second_looks", "see area"),
                  ("breadth_gates", "timing of an index fund"), ("portfolio", "index and book mixes"), ("risk_budget", "index and book mixes"), ("factors_futures", "published factors, futures"),
                  ("de_stocks", "outside the US"), ("europe_momentum", "outside the US"), ("executable_eu", "outside the US"), ("crypto_other", "coins")):
        for n, r in read(S / a / "trials.csv"):
            m = re.search(rf"alpha ({NUM})%? \(?t ({NUM})", r[3]) or re.search(rf"({NUM})% a year \(t ({NUM})\)", r[3])
            m2 = mk
            if a == "literature" and r[0] in ("LT33", "LT42", "LT43"):
                m2 = "share"
            if a == "second_looks" and r[0] in ("AVOID", "HO11", "US39 b"):
                m2 = "share"
            if a == "second_looks" and r[0] in ("AVOID", "cf01 c") and (q := re.search(rf"([-+]\d+\.\d+)%(?: a year)? \(t ({NUM})\)", r[3])):
                add("search/" + a, n, r[0], r[1], r[2], market="share" if r[0] == "AVOID" else "closed-end fund", kind="rule", net_year=f(q[1]), t_net=f(q[2]),
                    forced="not killed by cost" if abs(f(q[2])) >= 2 else "t under 2", note="after cost, points a year; an addition to a finished book" if r[0] == "AVOID" else "after cost, points a year")
                continue
            add("search/" + a, n, r[0], r[1], r[2] if a != "exits" else r[3], market=m2, kind="none", text=(r[4] if a in ("exits", "portfolio", "risk_budget", "literature") else r[3])[:200],
                t_net=f(m[2]) if m else None)


def center():
    share = {"ef_results_fall_short", "ef_gap_auction", "ef_deal_pins", "ef_deal_pairs", "ef_pins_fall_together", "ef_close_limit", "ef_close_late_fall", "ef_close_leavers",
             "mo_narrow_or_wide", "mo_semis_close", "ml_signal_crowd", "ca_fall_without_news", "ca_pref_sisters", "ma_famous_new_buys", "ma_step_trial_shares"}
    for d in ("events_flow", "momentum", "models", "cross_asset", "masters", "crypto"):
        for n, r in read(C / d / "trials.csv"):
            if len(r) < 9:
                continue
            idea, v, res = r[3], r[4], r[8]
            mk = "share" if any(s in idea for s in share) or idea.startswith("ml_us") else "fund" if "fund" in idea or "ca_stacked" in idea else "coins, futures, other"
            k = kind_of(v); lead = t = c = net = tn = None
            if r[7] in ("engine check", "counts", "count", "data", "data check", "check", "recomputation", "attack, no variant"):
                k = "cut" if k == "rule" else k
            if m := re.search(rf"lead over others ({NUM}) \(error ({NUM}), t ({NUM})\)", res):
                lead, t = f(m[1]), f(m[3]); q = re.search(rf"after 7 bp ({NUM}) \(error {NUM}, t ({NUM})\)", res); c = 7.; net, tn = f(q[1]), f(q[2])
            elif m := re.search(rf"before cost ({NUM}), net ({NUM}), error ({NUM}), t ({NUM})", res):
                lead, net, tn = f(m[1]), f(m[2]), f(m[4]); t = lead / f(m[3]); c = lead - net
            elif m := re.search(rf"({NUM}) bp, error ({NUM}), t ({NUM})", res):
                lead, t = f(m[1]), f(m[3])
            add("center/" + d, n, idea, v, r[6], market=mk, kind=k if lead is not None else "none", lead=lead, t=t, cost=c, net=net, t_net=tn, yard="like shares", years=[], text=res[:200])


# ---- saved maps with a gain per holding period
def maps():
    for n, r in enumerate(csv.DictReader(open(RES / "chart_patterns/rules.csv")), 2):
        e, lo, hi = f(r["e1"]), f(r["low"]), f(r["high"]); se = (hi - lo) / 3.92 if None not in (lo, hi) else None
        after = f(r["after_round_trip"])
        if e is None:
            add("results/chart_patterns", n, r["family"], r["test"], "2017 to 2021", kind="none"); continue
        s = 1 if r["sided"] != "-1" else 1
        add("results/chart_patterns", n, r["family"], r["test"], "2017 to 2021", n_year=f(r["events"]) / 5, lead=s * e * 1e4, yard="like shares", t=e / se if se else None,
            cost=(e - after) * 1e4 if after is not None else None, net=after * 1e4 if after is not None else None, t_net=after / se if None not in (after, se) and se else None,
            years=[f(r[f"year_{y}"]) * 1e4 for y in range(2017, 2022) if f(r[f"year_{y}"]) is not None], years_of="lead")
    for nm, key in (("x_rs_short_map", "cell"), ("x_rs_smid_map", "cell")):
        for n, r in enumerate(csv.DictReader(open(RES / nm / "tests.csv")), 2):
            e = f(r["mean"]); lo, hi = f(r.get("low") or r.get("wide_low")), f(r.get("high") or r.get("wide_high"))
            se = f(r.get("error")) or ((hi - lo) / 3.92 if None not in (lo, hi) else None)
            if e is None:
                add("results/" + nm, n, r.get("family") or r.get("test"), r[key], "2017 to 2021", kind="none"); continue
            add("results/" + nm, n, r.get("family") or r.get("test"), f"{r[key]} {r['reading']}", "2017 to 2021", n_year=f(r["events"]) / 5, lead=e * 1e4, yard="like shares",
                t=e / se if se else None, cost=21., net=e * 1e4 - 21, t_net=(e * 1e4 - 21) / (se * 1e4) if se else None,
                years=[f(r[f"year_{y}"]) * 1e4 for y in range(2017, 2022) if f(r[f"year_{y}"]) is not None], years_of="lead",
                note="difference of two groups; cost as charged in chart_patterns on the same shares, not in the row")
    for nm in ("x_rs_filter_map", "x_rs_onset_map"):
        for n, r in enumerate(csv.DictReader(open(RES / nm / "tests.csv")), 2):
            e = f(r.get("mean_all") or r.get("mean")); lo = f(r.get("low_all") or r.get("low")); hi = f(r.get("high_all") or r.get("high"))
            if None in (e, lo, hi) or hi == lo or r.get("reading") in ("best", "precision"):      # these two are shares of winners, not gains
                add("results/" + nm, n, r.get("family", ""), r.get("cell", ""), "2005 to 2021", kind="none"); continue
            add("results/" + nm, n, r.get("family", ""), f"{r.get('cell','')} {r.get('reading','')} {r.get('horizon','')}", "2005 to 2021", lead=e * 1e4, yard="like shares",
                t=e / ((hi - lo) / 3.92), years=[], note="no cost charged; months of holding")


CLOSED_ROWS = ("IS02 C", "IS02 table", "P05 mirror down", "P05 cut: down", "NC10 ", "NC09 B", "NC09 D down", "NC09 D check: down")   # bad results sold short: momentum-r08


# Entries of the knowledge base whose failure is laid to cost or fill, read one by one; the rest follow from their failure class.
KB_HAND = {
    "pairs_distance": ("no lead of 10 bp", "Sharpe -0.89 once, -1.23 twice the cost: -0.55 before cost"),
    "pairs_coint": ("t under 2", "Sharpe 0.03 once, -0.19 twice: about 0.25 before cost over 22 years, t 1.2; pairs, not one share"),
    "resid_reversal_sp500": ("t under 2", "Sharpe -0.49 once, -1.30 twice: about 0.32 before cost over 15 years, t 1.2"),
    "loser_eom": ("t under 2", "Sharpe -0.11 once, -0.28 twice in the later years: about 0.06 before cost"),
    "band_stocks": ("no lead of 10 bp", "1.4 and 2.4% a year before cost at 975 turns; the same shares held at equal exposure 7.3 and 8.3%"),
    "orb_in_play": ("no lead of 10 bp", "0.0 and 4.8% a year before cost; needs the break of a range, no auction"),
    "night_day": ("no lead of 10 bp", "night part less session part of winners against members 19 to 24 points a year = 7.5 to 9.7 bp a night; before cost no better than held all day"),
    "x_overnight_only": ("no lead of 10 bp", "10.0 to 14.6% a year by night = 4 to 6 bp"),
    "qm_episodic_pivot": ("no lead of 10 bp", "Sharpe -0.21 once, -0.31 twice: -0.11 before cost"),
    "qm_parabolic_short": ("t under 2", "Sharpe -0.06 once, -0.26 twice: 0.14 before cost over 20 years; 0.38 at the close of the signal"),
    "stockbond_flow": ("t under 2", "Sharpe 0.15 and -0.05 once, -0.45 twice in the later years: about 0.35 before cost over 3.7 years"),
    "tsy_eom": ("not killed by cost", "Treasury funds; 0.71 and 0.44 after cost, about 0.75 before cost in the later years; spread under 1 bp, see the page"),
    "meanrev_etf_book": ("t under 2", "Sharpe -0.02 once, -0.38 twice: about 0.34 before cost over 19 years, t 1.5, settings chosen on them"),
    "meanrev_etf_fresh": ("t under 2", "same funds as meanrev_etf_book"),
    "reversal_open_funds": ("years", "before cost 16% a year over cash to 2021, 2.2% from 2022: the gain itself went"),
    "earn_react_intraday": ("no lead of 10 bp", "0.5 bp before cost in the years it was built on; measured against another fill"),
    "ml_signal_crowd": ("years", "book of about 180 published signals; Sharpe 0.73 before cost, two years give 18 of 30 points, 2017 to 2020 lost"),
    "ef_results_fall_short": ("PASS (closed)", "bad results sold short: momentum-r08"),
    "best_stock_d1": ("not killed by cost", "half-year holding"),
}
KB_CLASS = {"no_gross_edge": "no lead of 10 bp"}


def kb():
    import yaml
    for n, x in enumerate(yaml.safe_load(open(ROOT / "docs/research/knowledge_base.yaml"))["entries"], 1):
        a = str(x["asset_class"]).lower(); i = x["id"]
        if x["status"] == "idea" or i.startswith("search_"):
            continue
        own = re.search(r"us[- ].*(stock|share)|etf|fund|semiconductor|s&p", a) and not re.search(r"coin|crypto|futures|dax|european|german|currenc", a)
        if not own or i in ("meanrev_etf_opt", "meanrev_etf_opt_1540", "meanrev_index_etf", "index_reversal_live", "intraday_band", "open_us_orb", "dip_overlay") or "index etf" in a and "stock" not in a:
            add("knowledge base", n, i, x["title"], str(x.get("period"))[:40], market="outside", kind="none", text=x["failure_class"]); continue
        if i in ("tsy_eom", "x_overnight_only"):        # Treasury funds with a spread under 1 bp; the large index funds
            add("knowledge base", n, i, x["title"], str(x.get("period"))[:40], market="outside", kind="none", text=KB_HAND[i][1]); continue
        g, why = KB_HAND.get(i, (KB_CLASS.get(x["failure_class"], "entry names another cause than cost"), "failure class " + x["failure_class"] + "; not judged by figures"))
        add("knowledge base", n, i, x["title"], str(x.get("period"))[:40], market="share" if "stock" in a or "share" in a else "fund", kind="rule", forced=g, note=why)


CLOSED = {"ef_results_fall_short": "momentum-r08", "ef_gap_auction": "gaps without results, tested", "ef_close_limit": "ef_close_limit",
          "ef_close_late_fall": "ef_close_limit", "ef_close_leavers": "ef_close_limit"}


def judge(r):
    """The rule of the round page. Returns the group and the four answers (y, n, ?)."""
    if r["market"] not in ("share", "fund", "closed-end fund"):
        return "outside", ""
    if r.get("forced"):
        return r["forced"], "by hand"
    if r["kind"] == "void":
        return "void", ""
    if r["kind"] == "none" or r.get("lead") is None and r.get("gross_year") is None:
        return "no figure", ""
    L, t = r.get("lead"), r.get("t")
    s = -1 if (L or r.get("gross_year") or 0) < 0 else 1
    a1 = "?" if L is None else "y" if s * L >= 10 else "n"
    a2 = "?" if t is None else "y" if s * t >= 2 else "n"
    c, net, tn = r.get("cost"), r.get("net"), r.get("t_net")
    if s > 0:
        a3 = "?" if net is None and tn is None else "y" if (net is not None and net <= 0) or (tn is not None and tn < 2) or (r.get("net_year") or 0) < 0 else "n"
    else:                                               # the opposite trade pays the cost as well
        if c is not None and t:
            m = -L - c; a3 = "y" if m <= 0 or m / abs(L / t) < 2 else "n"
        elif r.get("cost_year") is not None and r.get("net_year") is not None and tn:
            m = -r["gross_year"] - r["cost_year"]; a3 = "y" if m <= 0 or m / abs(r["net_year"] / tn) < 2 else "n"
        else:
            a3 = "?"
    y = r.get("years") or []
    if y:
        a4 = "y" if sum(1 for v in y if s * v > 0) >= len(y) - 1 else "n"
    elif r.get("up"):
        u, k = r["up"]; u = u if s > 0 else k - u
        a4 = "y" if u >= k - 1 else "n" if s > 0 or r.get("cost") is None else "?"
    else:
        a4 = "?"
    a = a1 + a2 + a3 + a4
    if "n" in a:
        g = "no lead of 10 bp" if a1 == "n" else "t under 2" if a2 == "n" else "not killed by cost" if a3 == "n" else "years"
    else:
        g = "PASS" if "?" not in a else "open"
    r["side"] = "opposite" if s < 0 else "as run"
    if s < 0 and L is not None and c is not None:       # what the opposite trade keeps, without loan fee and interest
        r["net"] = -L - c; r["t_net"] = (-L - c) / abs(L / t) if t else None
    return g, a


def main():
    for fn in (intraday_stocks, pressure, news_clock, intraday, events, books, smid, discovery, etf, others, center, maps, kb):
        fn()
    seen = set()
    for r in rows:
        r["group"], r["answers"] = judge(r)
        key = (r["src"], r["idea"], r["variant"], r["period"], r.get("lead"), r.get("t"), r.get("cost"))
        if r.get("lead") is not None and key in seen:
            r["group"] = "repeat of a row above"
        seen.add(key)
        why = next((v for k, v in CLOSED.items() if k in r["idea"]), None) or (f"{r['idea']} {r['variant']}".startswith(CLOSED_ROWS) and "momentum-r08")
        if why and r["group"] in ("PASS", "open"):
            r["group"] += " (closed)"
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "docs/research/center/departments/masters/notes/masters-r08_table.csv"
    cols = "src line idea variant period market kind group answers side n_year lead yard t cost net t_net gross_year net_year cost_year years up years_of between note text".split()
    with open(out, "w", newline="") as h:
        w = csv.writer(h); w.writerow(cols)
        for r in rows:
            if r["group"] == "outside":                 # counted below, not listed: indices, coins, futures, abroad, the four largest funds
                continue
            r["text"] = str(r.get("text") or "")[:90]
            v = []
            for c in cols:
                x = r.get(c)
                if c == "years" and x:
                    x = "/".join(f"{q:.0f}" for q in x)
                elif isinstance(x, float):
                    x = round(x, 2)
                elif isinstance(x, tuple):
                    x = f"{x[0]} of {x[1]}"
                v.append("" if x in (None, []) else x)
            w.writerow(v)
    print("rows", len(rows), "->", out)
    print("by source and group")
    c = Counter((r["src"].split(":")[0], r["group"]) for r in rows)
    for k in sorted(c):
        print(f"  {k[0]:28s} {k[1]:24s} {c[k]}")
    print(Counter(r["group"] for r in rows))
    luck()


def luck():
    """How many rows would pass if none of them were worth anything: each row keeps its own error, the lead is drawn around zero,
    five years draw independently. Rows with all four figures on record only; both directions count, as in judge()."""
    import random
    random.seed(8)
    for nm, pick in (("shares and funds, lead, t and years on record", lambda r: r.get("years") and len(r["years"]) >= 4),):
        z = [r for r in rows if r["market"] in ("share", "fund") and r["kind"] == "rule" and r.get("lead") is not None and r.get("t") and not r.get("forced")
             and r["group"] != "repeat of a row above" and r.get("cost") is not None and pick(r)]
        exp, best = [], []
        for _ in range(400):
            k, b = 0, 0
            for r in z:
                se = abs(r["lead"] / r["t"]); n = len(r["years"]); y = [random.gauss(0, se * n ** .5) for _ in range(n)]; m = sum(y) / n; t = m / se; s = 1 if m > 0 else -1
                b = max(b, abs(t))
                c = r.get("cost") or 0
                if abs(m) >= 10 and se > 0 and abs(t) >= 2 and sum(s * v > 0 for v in y) >= n - 1 and (abs(m) - c) / se < 2:
                    k += 1
            exp.append(k); best.append(b)
        exp.sort(); best.sort()
        got = sum(1 for r in z if r["group"].startswith("PASS"))
        print(f"luck: {nm}: {len(z)} rows; would pass if all were worthless: mean {sum(exp)/len(exp):.1f}, 5 to 95 of 100: {exp[20]} to {exp[380]}; passed {got}")
        print(f"      best t among them if worthless and independent: middle {best[200]:.1f}, one in twenty {best[380]:.1f}; seen {max(abs(r['t']) for r in z if not str(r.get('yard')).startswith(('none', 'random'))):.1f} over like shares")
    d = [r for r in rows if r["src"] == "search/discovery" and r["idea"] == "D1" and r["group"] not in ("void", "no figure")]
    print(f"discovery, first period: {len(d)} rows, |t| of 2 or more in {sum(abs(r['t']) >= 2 for r in d)} ({100*sum(abs(r['t']) >= 2 for r in d)/len(d):.1f} in 100)")


if __name__ == "__main__":
    main()
