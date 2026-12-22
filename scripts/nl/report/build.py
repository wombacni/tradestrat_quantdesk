# ruff: noqa: E501
"""Builds the public PDF report of the December 2026 strategy research.

    python scripts/nl/report/build.py [output.pdf]

Figures come from the committed result files; those that exist only in a RESULT.md table are typed in ``CANDIDATES`` and
``check()`` asserts that every one of them still stands in that file. Needs Google Chrome for the print step.
"""

from __future__ import annotations

import base64
import html
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
NL = ROOT / "docs" / "research" / "next-level"
OUT = NL / "report" / "QuantDesk-Strategy-Report-2026-12.pdf"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
RUN = "history/snapshots/local-2026-12-22"
BLUE, ORANGE, INK, SOFT, LINE = "#257de0", "#f47230", "#191919", "#666666", "#dcdcdc"

# id: (name, idea, development Sharpe, later years, check elsewhere, why it failed)
CANDIDATES = {
    "multi_premium": ("Diversified premium portfolio", "Six different ideas in one book, budgets fixed in advance",
                      "1.09", "0.78", "Futures 1985-2006: 0.83",
                      "Best result. Steadier than 60/40, but the lead is too small to prove (t 1.75, needed 2.0)"),
    "crypto_trend": ("Crypto trend", "Hold Bitcoin and Ether only in an uptrend", "1.57", "0.54", "Old coins: 0.68",
                     "Losses less than half of holding, but the return edge faded after 2022"),
    "tsy_eom": ("Month-end Treasuries", "Buy long US bonds before index funds must", "0.71", "0.44",
                "Four other countries: 0.18", "Works in the US, not confirmed abroad (t 1.15, needed 1.5)"),
    "rb_core": ("Risk-balanced core", "Stocks, bonds, gold and commodities by risk", "0.75", "0.65",
                "US 1979-2004: 0.35", "Calmer than 60/40, but not better per unit of risk"),
    "xa_trend": ("Broad trend", "31 funds from four asset classes, held in uptrends", "0.56", "0.46",
                 "19 futures 1984-2006: 0.92", "Smaller losses, but did not improve a stock portfolio after 2008"),
    "index_reversal_live": ("Reversal before the close", "Buy index funds near the day's low", "0.75", "0.59",
                            "DAX 2013-2026: -0.27", "Loses on the one market nobody here had tested; ten days carry the profit"),
    "ind_trend": ("Industry trend", "48 US industries, in or out by trend", "0.61", "0.55", "24 countries: 0.94",
                  "One trend rule on the whole market does just as well"),
    "mom_div": ("Broad stock momentum", "30 to 100 winners instead of five", "0.50", "0.37",
                "Non-US from 2010: -0.55% a year", "Did not beat the five-stock rule it was meant to replace"),
    "muni_cef_january": ("January rebound of muni funds", "Buy funds sold for tax reasons in December", "1.10", "0.48",
                         "State funds: 0.65", "January gain fell from 3.1% to 0.6% after 2019"),
    "stockbond_flow": ("Rebalancing flows", "Trade ahead of 60/40 funds", "0.15", "-0.05", "UK, Germany, Japan: 0.40",
                       "Too weak after costs"),
    "loser_eom": ("Month-end losers", "Short weak stocks before month-end", "-0.05", "-0.11",
                  "Other markets: pattern visible", "The pattern earns what the trading costs"),
    "eq_composite": ("Ten stock signals", "Many weak signals, equally weighted", "-0.20", "0.23",
                     "11 countries, before costs: 0.99", "Trails the market in large US stocks"),
    "xs_premia": ("Market-neutral premia", "Value, momentum and yield on 40 funds", "-0.71", "-0.42", "Futures: 0.38",
                  "Loses with exchange-traded funds"),
}
BOOKS = [("mom_rot_ndx100", "Nasdaq-100 momentum"), ("mom_rot_sp500", "S&P 500 momentum"),
         ("mom_rot_sectors", "Sector rotation"), ("dual_momentum_etf", "Dual momentum"),
         ("meanrev_etf_opt_1540", "Index reversal (15:40)"), ("portfolio_core", "Core book")]


def git_json(path: str) -> dict:
    out = subprocess.run(["git", "show", f"origin/main:{path}"], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


def check() -> None:
    for key, row in CANDIDATES.items():
        text = (NL / "results" / key / "RESULT.md").read_text().replace("−", "-")
        for value in (row[2], row[3]):
            assert value in text, f"{key}: {value} is not in RESULT.md"
    multi = (NL / "results" / "multi_premium" / "RESULT.md").read_text()
    for value in ("0.83", "1.75", "7.2%", "9.9%", "-9.6%", "-21.2%", "15.6%", "18.7%", "-31.2%", "4.8%", "5.7%", "0.60", "0.0081"):
        assert value in multi.replace("−", "-"), f"multi_premium: {value}"


def esc(text: object) -> str:
    return html.escape(str(text)).replace("-0.", "−0.").replace(": -", ": −")


def dots() -> str:
    """Development against later years for the 13 ideas."""
    rows, width, left, top, step = list(CANDIDATES.values()), 680, 212, 26, 21
    lo, hi = -0.8, 1.7

    def x(v: float) -> float:
        return left + (v - lo) / (hi - lo) * (width - left - 14)
    h = top + step * len(rows) + 24
    s = [f'<svg viewBox="0 0 {width} {h}" role="img" aria-label="Sharpe ratio by period for 13 ideas">']
    for tick in (-0.5, 0, 0.5, 1.0, 1.5):
        s.append(f'<line x1="{x(tick):.1f}" x2="{x(tick):.1f}" y1="{top - 6}" y2="{h - 22}" stroke="{INK if tick == 0 else LINE}" '
                 f'stroke-width="{1 if tick == 0 else .7}"/><text x="{x(tick):.1f}" y="{h - 8}" text-anchor="middle" class="t">'
                 f'{str(tick).replace("-", "−")}</text>')
    for i, r in enumerate(rows):
        y, a, b = top + step * i + 6, float(r[2]), float(r[3])
        s.append(f'<text x="0" y="{y + 4}" class="l">{esc(r[0])}</text><line x1="{x(a):.1f}" x2="{x(b):.1f}" y1="{y}" y2="{y}" stroke="#b5b5b5" stroke-width="2"/>'
                 f'<circle cx="{x(a):.1f}" cy="{y}" r="4.6" fill="#fff" stroke="{BLUE}" stroke-width="2.2"/>'
                 f'<circle cx="{x(b):.1f}" cy="{y}" r="5" fill="{ORANGE}" stroke="#fff" stroke-width="1.5"/>')
    s.append(f'<circle cx="{left + 6}" cy="8" r="4.6" fill="#fff" stroke="{BLUE}" stroke-width="2.2"/><text x="{left + 16}" y="12" class="t">development years</text>'
             f'<circle cx="{left + 136}" cy="8" r="5" fill="{ORANGE}"/><text x="{left + 146}" y="12" class="t">later years, read once</text></svg>')
    return "".join(s)


def bars(title_rows: list[tuple[str, list[tuple[str, float, str]]]], unit: str) -> str:
    """Grouped horizontal bars; every bar carries its value."""
    width, left, y, s = 680, 176, 4, []
    peak = max(abs(v) for _, g in title_rows for _, v, _ in g)
    for name, group in title_rows:
        s.append(f'<text x="0" y="{y + 12}" class="l b">{esc(name)}</text>')
        for label, value, color in group:
            w = abs(value) / peak * (width - left - 60)
            s.append(f'<text x="{left - 8}" y="{y + 12}" text-anchor="end" class="t">{esc(label)}</text><rect x="{left}" y="{y + 2}" width="{w:.1f}" height="13" rx="3" fill="{color}"/>'
                     f'<text x="{left + w + 6:.1f}" y="{y + 13}" class="t">{value:.1f}{unit}</text>'.replace(">-", ">−"))
            y += 18
        y += 9
    return f'<svg viewBox="0 0 {width} {y}" role="img">' + "".join(s) + "</svg>"


def existing() -> str:
    audit = json.loads((NL / "audit" / "audit.json").read_text())["strategies"]
    rows = []
    order = {"improve": 0, "hold": 1, "retire": 2}
    for a in sorted(audit, key=lambda a: (order[a["verdict"]], -a["probability"]["base"]["p_ir_gt_0"])):
        key = "meanrev_etf_opt_1540" if a["id"] == "meanrev_etf_opt@15:40" else a["id"]
        s = git_json(f"{RUN}/{key}/summary.json")
        p = round(a["probability"]["base"]["p_ir_gt_0"] * 20) * 5
        rows.append(f'<tr><td>{esc(s["name"])}</td><td><span class="tag {a["verdict"]}">{a["verdict"]}</span></td>'
                    f'<td class="n">{"&lt;5" if p < 5 else p}%</td><td class="n">{s["excess_sharpe"]:.2f}</td>'
                    f'<td class="n">{s["alpha_ann"] * 100:+.1f}%</td><td class="n">{s["alpha_t"]:.1f}</td></tr>'.replace(">-0.00<", ">0.00<").replace(">-0.0%<", ">0.0%<").replace(">+0.0%<", ">0.0%<").replace(">-", ">−"))
    assert len(rows) == 31, len(rows)
    return "".join(rows)


def books() -> str:
    rows = []
    for key, name in BOOKS:
        s = git_json(f"{RUN}/{key}/summary.json")
        h = s.get("holdout") or {}
        rows.append(f'<tr><td>{esc(name)}</td><td class="n">{s["excess_sharpe"]:.2f}</td><td class="n">{h["excess_sharpe"]:.2f}</td>'
                    f'<td class="n">{s["alpha_t"]:.1f}</td><td>{esc(NOTE[key])}</td></tr>'.replace(">-", ">−"))
    return "".join(rows)


NOTE = {"mom_rot_ndx100": "Five stocks; about two thirds of the gain since 2022 came from five names",
        "mom_rot_sp500": "Same bet as the Nasdaq book, sensitive to the rebalancing day",
        "mom_rot_sectors": "No advantage left once ordinary momentum is counted",
        "dual_momentum_etf": "In effect a trend rule on the S&P 500",
        "meanrev_etf_opt_1540": "Tested on SPY and QQQ only; loses on the DAX",
        "portfolio_core": "Two of its three parts are the same momentum bet"}


def page(body: str) -> str:
    return f'<section class="page">{body}</section>'


def table(head: list[str], body: str, cls: str = "") -> str:
    cells = "".join(f'<th class="{"n" if h.startswith("#") else ""}">{h.lstrip("#")}</th>' for h in head)
    return f'<table class="{cls}"><thead><tr>{cells}</tr></thead><tbody>{body}</tbody></table>'


def document() -> str:
    font = base64.b64encode((ROOT / "site/assets/fonts/Geist-Variable.woff2").read_bytes()).decode()
    cand = "".join(f'<tr><td><b>{esc(r[0])}</b></td><td class="n">{esc(r[2])}</td><td class="n">{esc(r[3])}</td>'
                   f'<td>{esc(r[4])}</td><td>{esc(r[5])}</td></tr>'.replace(">-", ">−") for r in CANDIDATES.values())
    css = f"""
@font-face{{font-family:Geist;src:url(data:font/woff2;base64,{font}) format('woff2');font-weight:100 900}}
@page{{size:A4;margin:0}}*{{box-sizing:border-box}}body{{margin:0;font:400 9.6pt/1.5 Geist,sans-serif;color:{INK}}}
.page{{width:210mm;height:297mm;padding:17mm 17mm 15mm;page-break-after:always;position:relative;overflow:hidden}}
.page:last-child{{page-break-after:auto}}.foot{{position:absolute;left:17mm;right:17mm;bottom:8mm;font-size:7.6pt;color:{SOFT};display:flex;justify-content:space-between}}
h1{{font-size:27pt;line-height:1.13;letter-spacing:-.025em;margin:0 0 5mm;font-weight:650;max-width:165mm}}h2{{font-size:16pt;letter-spacing:-.015em;line-height:1.2;margin:0 0 3mm;font-weight:640}}
h3{{font-size:10.8pt;margin:5.5mm 0 1.6mm;font-weight:640}}p{{margin:0 0 2.6mm;max-width:172mm}}.lead{{font-size:11.6pt;line-height:1.5;color:#333}}.s{{color:{SOFT};font-size:8.3pt}}
ul{{margin:0 0 3mm;padding-left:4.6mm}}li{{margin-bottom:1.3mm}}table{{border-collapse:collapse;width:100%;font-size:8.4pt;line-height:1.36;margin:2mm 0 3mm}}
th{{text-align:left;font-weight:560;color:{SOFT};border-bottom:1px solid {INK};padding:1.2mm 2mm 1.2mm 0;vertical-align:bottom}}td{{border-bottom:.6px solid {LINE};padding:1.25mm 2mm 1.25mm 0;vertical-align:top}}
.n{{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap;padding-right:4mm}}.tight td{{padding-top:.72mm;padding-bottom:.72mm;font-size:7.9pt}}
.kpis{{display:grid;grid-template-columns:repeat(4,1fr);gap:4mm;margin:7mm 0}}.kpi{{border-top:2px solid {BLUE};padding-top:2.4mm}}.kpi b{{display:block;font-size:21pt;line-height:1.1;letter-spacing:-.02em;font-weight:640}}
.kpi span{{font-size:8.5pt;color:{SOFT};display:block;margin-top:1mm}}.box{{background:#f4f7fb;border-radius:2.5mm;padding:4mm 5mm;margin:4mm 0}}.box p:last-child,.box ul:last-child{{margin-bottom:0}}
svg{{width:100%;height:auto;display:block;margin:2mm 0}}svg text{{font-family:Geist}}.t{{font-size:10px;fill:{SOFT}}}.l{{font-size:10.6px;fill:{INK}}}.b{{font-weight:600}}
.tag{{font-size:7.4pt;border:1px solid #bbb;border-radius:9px;padding:0 2mm}}.improve{{border-color:{BLUE};color:#1b64be}}.retire{{color:{SOFT};border-style:dashed}}
.two{{display:grid;grid-template-columns:1fr 1fr;gap:8mm}}a{{color:#1b64be;text-decoration:none}}.eyebrow{{color:#1b64be;font-weight:560;font-size:9pt;margin-bottom:3mm}}"""
    n = 0

    def foot() -> str:
        nonlocal n
        n += 1
        return f'<div class="foot"><span>QuantDesk strategy report, December 2026. Research, not investment advice.</span><span>{n}</span></div>'
    p1 = f"""<div class="eyebrow">QuantDesk · Strategy report · 22 December 2026</div>
<h1>13 new ideas and 31 existing strategies tested. None has proven an edge.</h1>
<p class="lead">We fixed the rules of the exam before looking at any result, tested on later years and on other markets, and had every new strategy programmed twice. No strategy reached the bar, so nothing new is traded. Three ideas are worth watching.</p>
<div class="kpis"><div class="kpi"><b>0 of 13</b><span>new ideas pass all nine requirements</span></div><div class="kpi"><b>0 of 31</b><span>existing strategies show a proven advantage over the market</span></div>
<div class="kpi"><b>0 of 9,030</b><span>simulated strategies without any edge fooled the test</span></div><div class="kpi"><b>−9.6%</b><span>largest loss of the best idea since 2019, against −21.2% for 60/40</span></div></div>
<h3>What this means</h3><ul>
<li><b>“Not proven” is not “worthless”.</b> A truly good strategy (Sharpe ratio 0.5) passes this exam only 16% of the time with 15 years of data. Markets are too noisy for quick proof.</li>
<li><b>The best result is a mix, not a trick.</b> A diversified portfolio of six ideas ran much calmer than stocks or a 60/40 portfolio. It also earned less money.</li>
<li><b>Several old results were too flattering.</b> They assumed trades that cannot be made in real life. They have been recalculated, and the website now shows the honest figures.</li></ul>
<div class="box"><h3 style="margin-top:0">Three ideas worth watching, without money for now</h3><ul>
<li><b>Diversified premium portfolio:</b> about half the losses of 60/40 since 2019. The lead per unit of risk is small and depends on gold.</li>
<li><b>Month-end Treasuries:</b> positive in the US in both periods, about 1% a year since 2019. Not confirmed in other countries.</li>
<li><b>Crypto trend:</b> a sensible way to hold a small crypto position with less than half the losses. No proven extra return.</li></ul></div>
<p>The six paper-trading books start on 22 December 2026 with play money. They are a real test with an open outcome, not a selection of winners.</p>{foot()}"""
    p2 = f"""<h2>How the test worked</h2><p>Trying many strategies always produces a few that look good by luck. These rules were written down first, so that nobody could bend them later:</p>
<ul><li><b>Realistic trading.</b> Signals use yesterday's closing prices, trades happen at today's close, all costs included, and again with double costs.</li>
<li><b>Development and later years are separate.</b> The later years were read once, after the strategy was frozen.</li>
<li><b>Proof elsewhere.</b> Each idea had to work on other countries, other instruments or older decades.</li>
<li><b>The average counts.</b> Every version of a strategy is averaged. Nobody picks the prettiest one.</li>
<li><b>Two programmers.</b> A second one rebuilt each strategy from the written rules alone. The results matched.</li></ul>
<h3>How often a truly good strategy passes</h3>
{table(["True Sharpe ratio", "#10 years of data", "#15 years", "#25 years"], '<tr><td>0.3 (weak)</td><td class="n">1%</td><td class="n">2%</td><td class="n">4%</td></tr><tr><td>0.5 (good)</td><td class="n">10%</td><td class="n">16%</td><td class="n">30%</td></tr><tr><td>0.8 (very good)</td><td class="n">43%</td><td class="n">59%</td><td class="n">73%</td></tr><tr><td>1.0 (excellent)</td><td class="n">65%</td><td class="n">79%</td><td class="n">85%</td></tr><tr><td><b>0 (no edge at all)</b></td><td class="n" colspan="3"><b>0 of 9,030 passed</b></td></tr>')}
<p class="s">From 54,072 simulated strategies; assumes that the reasoning, tradability and double-programming requirements are met.</p>
<h3>Words used in this report</h3>
{table(["Term", "In plain words"], '<tr><td><b>Sharpe ratio</b></td><td>Return above the safe interest rate, divided by how much the value swings. The S&amp;P 500 has about 0.4 to 0.7 over long periods. Higher is better.</td></tr><tr><td><b>t-value</b></td><td>How clearly a result stands out from chance. Above 2 is commonly called significant, but only if you did not try many things.</td></tr><tr><td><b>Alpha</b></td><td>Return that is left after subtracting what simply holding the market would have earned.</td></tr><tr><td><b>Largest loss</b></td><td>The deepest fall from a high point to the following low.</td></tr><tr><td><b>60/40</b></td><td>60% US stocks, 40% US government bonds. The classic portfolio to beat.</td></tr><tr><td><b>Survivorship bias</b></td><td>Old tests look too good when bankrupt or acquired companies are missing from the data.</td></tr>')}
<div class="box"><p><b>One rule was changed on the way, before any result was known.</b> A check meant to catch cherry-picking rejected 85 to 89% of good simulated strategies, although we never pick. It is now shown but no longer decides. All 13 ideas fail with and without it.</p></div>{foot()}"""
    p3 = f"""<h2>The 13 new ideas: most weakened in the later years</h2><p>Sharpe ratio after costs, in the development years (“before”) and later. A long line to the left means that the idea lost strength once it was tested on years it had not been built on.</p>
{dots()}<p class="s">Later years start between 2019 and 2023, depending on the idea. Ten stock signals and industry trend use published portfolios that cannot be traded directly.</p>
{table(["Idea", "#Before", "#Later", "Check elsewhere", "Why it did not pass"], cand, "tight")}{foot()}"""
    p4 = f"""<h2>The three ideas worth watching</h2>
<h3>Diversified premium portfolio: calmer, but it earns less</h3><p>Risk-balanced core, broad trend, stock momentum, crypto trend and two small calendar ideas. The mix was fixed before any part was tested, and all six parts stayed in although none passed alone.</p>
{bars([("Largest loss", [("premium portfolio", 9.6, BLUE), ("60/40", 21.2, "#b5b5b5")]), ("Return a year", [("premium portfolio", 7.2, BLUE), ("60/40", 9.9, "#b5b5b5")])], "%")}<p class="s">2019 to December 2026, after costs. Loss shown as a positive number.</p>
<ul><li>Per unit of risk it was ahead of 60/40 in all three periods: 1.09 against 0.98, 0.78 against 0.64, and 0.83 against 0.64 with futures from 1985 to 2006. None of these leads is large enough to rule out chance.</li>
<li>Without gold the lead disappears after 2019 (0.60). It beat 60/40 in only 3 of 18 calendar years.</li><li>It needs about 240 small orders a month. A plain 60/40 portfolio with some cash is far simpler.</li></ul>
<h3>Month-end Treasuries: positive in the US, unconfirmed abroad</h3><p>Index funds must buy long government bonds at month-end. Buying a few days earlier earned a Sharpe ratio of 0.71 (2002 to 2018) and 0.44 (2019 to 2026). In the UK, Canada, Japan and Switzerland together the effect was too small. The assumed cost for the Swiss contract decided this and was probably too high. Changing it after seeing the result would be cheating, so the verdict stands. A second chance needs new data.</p>
<h3>Crypto trend: smaller losses, no proven extra return</h3><p>Holding Bitcoin and Ether only in uptrends had a Sharpe ratio of 1.57 up to 2022 and 0.54 afterwards. Since 2023 its largest loss was 15%, against 42% for holding the same coins. At double trading costs it falls behind simple holding.</p>
<div class="box"><p><b>A close call we want to name:</b> broad trend was rejected partly because it did not improve a stock portfolio in the development years. The sign of that result depends on how the first year is treated. It also failed two other requirements, so the verdict does not change, but it is less clear-cut than the others.</p></div>
<h3>What did not work, and why that helps</h3><ul><li><b>Stock momentum</b> with large companies earned less than the market outside the US since 2010.</li><li><b>Buying dips before the close</b> looks good in the US, but loses money on the DAX, even before costs.</li><li><b>Known stock signals</b> have mostly lost their power in large US stocks since 2006.</li></ul>{foot()}"""
    p5 = f"""<h2>The 31 existing strategies</h2><p>Recalculated with trades that are possible in real life. “Chance” is our estimate that a true advantage over the market exists. It rests mostly on published research, not on proof. Among 30 strategies without any skill, the luckiest would be expected to show a t-value of about 2, so a single one near 2 proves nothing.</p>
{table(["Strategy", "Advice", "#Chance", "#Sharpe", "#Alpha a year", "#t-value"], existing(), "tight")}<p class="s">Sharpe ratio and alpha for the development years. The chances were estimated before the reversal lost money on the DAX, which speaks against its 85%. All figures and charts: Strategies page of the website. 18 further tests that used the VIX as a filter lowered the result in most cases and should be closed.</p>{foot()}"""
    p6 = f"""<h2>The six paper-trading books</h2><p>They trade play money from 22 December 2026. Six books sound like six chances, but they behave like about two independent bets, because most of them follow momentum.</p>
{table(["Book", "#Sharpe, development", "#Sharpe, 2022 on", "#Alpha t-value", "Weak point"], books())}
<h3>Together and compared, 2011 to 2026</h3>
{table(["", "#Six books", "#Premium portfolio", "#Half and half", "#S&amp;P 500"], '<tr><td>Sharpe ratio</td><td class="n">0.78</td><td class="n">0.83</td><td class="n">0.84</td><td class="n">0.73</td></tr><tr><td>Return a year</td><td class="n">15.6%</td><td class="n">5.7%</td><td class="n">10.9%</td><td class="n">13.4%</td></tr><tr><td>Swings a year (volatility)</td><td class="n">18.7%</td><td class="n">4.8%</td><td class="n">11.1%</td><td class="n">17.1%</td></tr>')}
<p>The books' settings were chosen with knowledge of the years up to 2021, which flatters them. No fixed mix of the existing strategies was reliably better than its best part.</p>
<h3>Proposal for the index-reversal book</h3><p>Keep it only as a small observation book, take it out of the core book at the next version, and if it stays, trade the averaged version on SPY and QQQ that was fixed before the test. Nothing changes without the owner's yes.</p>
<h2 style="margin-top:8mm">Data</h2><ul><li><b>Added:</b> 15 checked data sets, among them 1,454 exchange-traded funds since their launch, futures of 252 markets, research portfolios back to 1926, 54 stock indices, crypto prices since 2011 and calendars with real release dates. They stay on the local computer.</li>
<li><b>Biggest gap:</b> only 49% of the S&amp;P 500 members of 2000 and 69% of those of 2010 have prices. Tests with single stocks before 2019 are therefore too good by roughly 0.9 to 2.4 percentage points a year.</li>
<li><b>Ways to close it:</b> the Sharadar bundle (499 USD a year on 22 December 2026) covers vanished companies and past index members. Read its terms first. Worth it only if single stocks stay a focus.</li></ul>{foot()}"""
    p7 = f"""<h2>Next steps</h2>{table(["Topic", "Recommendation"], '<tr><td><b>New strategies</b></td><td>Trade none of the 13. Watch the three ideas above on paper only.</td></tr><tr><td><b>Paper books</b></td><td>Let all six run and compare real fills with the official closing price. Judge them after months, not days.</td></tr><tr><td><b>Pairs trading</b></td><td>Started: replication of a 2025 master’s thesis, backtests only.</td></tr><tr><td><b>Technical momentum</b></td><td>Started: several time frames, a few strong indicators, and one common risk module for all strategies.</td></tr><tr><td><b>Data licences</b></td><td>Decide whether the Cboe files and the futures prices may stay. Until then they are used locally or not at all, and never published.</td></tr><tr><td><b>Old public files</b></td><td>Some older result files allow single prices to be worked out. Recommended: remove them.</td></tr>')}
<h2 style="margin-top:7mm">What changed in the project, 21 and 22 December 2026</h2><ul>
<li><b>Website:</b> market overview and ticker, working strategy pages, method explanations, honest labels and an audit verdict per strategy.</li>
<li><b>Data layer:</b> several sources that check each other, refresh every half hour, official sources for interest rates, no waiting on page load.</li>
<li><b>Realism:</b> every test uses trades that can really be placed. Impossible fills are shown only as an upper bound.</li>
<li><b>Paper trading:</b> six books in one Alpaca paper account, start moved to 22 December, symbol and data errors fixed after the first dry run.</li>
<li><b>Timing:</b> a clock starts every job on time, because scheduled jobs had been running hours late.</li>
<li><b>Corrections:</b> 49 results recalculated; a filter that used future dividends, wrong company prices and a wrong VIX value fixed.</li></ul>
<h2 style="margin-top:7mm">Limits</h2><p>Some later years had already been seen in earlier projects or in published results, above all for the premium portfolio, crypto and month-end Treasuries. A final independent review was started but not completed; every new strategy was still programmed twice, and several main figures were recalculated separately. Past results say little about the future.</p>
<h2 style="margin-top:7mm">Main sources</h2><p class="s">Hurst, Ooi, Pedersen (2017), <a href="https://fairmodel.econ.yale.edu/ec439/hurst.pdf">A Century of Evidence on Trend-Following Investing</a> · Hartley, Schwarz (2019), <a href="https://www.kristaschwarz.com/EOM.pdf">Predictable End-of-Month Treasury Returns</a> · Anderson, Bianchi, Goldberg (2012), <a href="https://escholarship.org/content/qt23t2s950/qt23t2s950.pdf">Will My Risk Parity Strategy Outperform?</a> · Blitz, Huij, Martens (2011), <a href="https://repub.eur.nl/pub/22252/ResidualMomentum-2011.pdf">Residual Momentum</a> · Zarattini, Pagani, Barbon (2025), <a href="https://concretumgroup.com/wp-content/uploads/2026/02/Catching-Crypto-Trends.pdf">Catching Crypto Trends</a> · Baltussen, van Bekkum, Da (2019), <a href="https://academicweb.nd.edu/~zda/Indexing.pdf">Indexing and Stock Market Serial Dependence</a> · Harvey, Mazzoleni, Melone (2025), The Unintended Consequences of Rebalancing · Ilmanen and others (2021), <a href="https://www.aqr.com/-/media/AQR/Documents/Journal-Articles/JOIM_How-Do-Factor-Premia-Vary-Over-Time.pdf">How Do Factor Premia Vary Over Time?</a> The full list is in the repository.</p>{foot()}"""
    return (f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>QuantDesk strategy report, December 2026</title><style>{css}</style></head><body>'
            + "".join(page(p) for p in (p1, p2, p3, p4, p5, p6, p7)) + "</body></html>")


def main() -> None:
    check()
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else OUT
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp) / "report.html"
        source.write_text(document())
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={tmp}/p",
                        f"--print-to-pdf={out}", source.as_uri()], check=True, capture_output=True, timeout=90)
    print(out.name, out.stat().st_size // 1024, "KB")


if __name__ == "__main__":
    main()
