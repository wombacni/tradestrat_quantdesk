"""Department review PDF. Reads the teams' chart CSVs; prints HTML, then Chrome makes the PDF."""
from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from kit import (BLUE, GREEN, GREY, INK, LINE, RED, SOFT, css, dots, esc, forest, hbars, heat, lines, num, page, timeline, vbars)  # noqa: E402

T = Path("<teams>")
OUT_DIR = (Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent).resolve()
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


def rows(path: str) -> list[dict]:
    with open(T / path, newline="") as fh:
        return list(csv.DictReader(fh))


def yf(date: str) -> float:
    y, m, d = (int(x) for x in date[:10].split("-"))
    return y + (m - 1) / 12 + (d - 1) / 365


NAMES = {
    "portfolio_core": "Core book (momentum + reversal)",
    "meanrev_etf_opt_1540": "Index reversal, 15:40 decision",
    "meanrev_etf_opt": "Index reversal, lag 1",
    "mom_rot_ndx100": "Momentum, Nasdaq-100",
    "mom_rot_sp500": "Momentum, S&P 500",
    "vix_term_regime": "VIX term-structure regime",
    "portfolio_multi": "Multi book (hindsight parts)",
    "orb_dax_futures": "DAX opening range",
}
pages: list[str] = []

# ---------------------------------------------------------------- 1 cover
pages.append(f"""<section class="page cover">
<p class="kicker">QuantDesk · Department review · 22 December 2026</p>
<h1>Keep the method.<br>Change the hunting ground.</h1>
<p class="lead">Eight research teams reviewed the desk's best strategies, its December programme and five
new directions. No strategy is proven. The most promising thing the desk owns is a diversified premia book,
and the search for timing rules in large US stocks and index funds should end.</p>
<div class="meta">
<div><b>0 / 43</b>strategies pass the desk's own bar</div>
<div><b>~70%</b>of the core book's excess return is market exposure</div>
<div><b>27 yrs</b>of paper trading to prove the best single rule's alpha</div>
<div><b>8 teams</b>about 430 exploratory tests; new ideas on data to 2021 only</div>
</div></section>""")

# ---------------------------------------------------------------- 2 summary
pages.append(page(f"""
<p class="kicker">Executive summary</p>
<h1>What the department found</h1>
<p class="lead">The research process is sound and has already paid for itself. What it is pointed at is the
problem: daily price rules on liquid US stocks and index funds, judged by a bar that a realistic edge can
hardly clear.</p>
<div class="tiles">
<div class="tile accent"><div class="v">0.86</div><div class="l">Core book Sharpe 2010–26, against 0.78 for simply holding SPY</div></div>
<div class="tile"><div class="v">0.41</div><div class="l">Core book Sharpe once SPY exposure is hedged out [−0.02, 0.85]</div></div>
<div class="tile"><div class="v">16%</div><div class="l">Chance that a true Sharpe of 0.5 passes the desk's top tier (own calibration)</div></div>
<div class="tile"><div class="v">~4%</div><div class="l">Red team's estimate that this search space holds a rule good enough to pass</div></div>
</div>
<div class="cols">
<div>
<h2>1. Which strategies are most promising?</h2>
<p>Ranked by how much of the evidence survives stress:</p>
<table>
<tr><th>Strategy</th><th>Standing</th></tr>
<tr><td><b>Diversified premia book</b> (multi_premium, rb_core)</td><td>Closest miss of all 43. Positive in three samples, about half the drawdown of 60/40. Lowers risk; extra return is not shown.</td></tr>
<tr><td><b>Index reversal, 15:40</b></td><td>Best single rule. Costs are no threat. But 96% of its alpha came in 2020 and 2022, and a two-minute shift of the decision moves the Sharpe by 0.2.</td></tr>
<tr><td><b>Core book</b></td><td>Mostly equity exposure with smaller drawdowns. Not distinguishable from a SPY and T-bill blend.</td></tr>
<tr><td><b>Momentum, Nasdaq-100</b></td><td>No proven skill beyond holding QQQ plus the momentum factor (t 0.86). Stock data lacks delisted names.</td></tr>
<tr><td><b>DAX opening range</b></td><td>Thin edge, dies at double cost, not tradable in the current account.</td></tr>
</table>
</div>
<div>
<h2>2. Continue as before, or revise?</h2>
<p><b>Revise the target, keep the method.</b> The audit moved 8 of 30 headline results by 0.2 Sharpe or more and
stopped the desk from paper-trading results that could never have been traded. That discipline stays.</p>
<p>What should stop is the hunt itself. A strategy with a true Sharpe of 0.3 reaches the top tier in 2% of cases,
one with 0.5 in 16%. "Zero of 43" was the likely outcome whether the ideas were good or not, so running the same
search again will say the same thing.</p>
<h2>3. Did the new directions pay?</h2>
<p><b>No new direction produced a profitable finding.</b> Option selling, the VIX roll, carry through funds,
overnight holding and calendar effects all fail after costs on data to 2021. Three areas earn a next step:
small-cap quality on survivorship-free data, futures trend and carry as a diversifier, and a short data probe
on closed-end fund discounts.</p>
</div></div>
<div class="card dark" style="margin-top:3mm">
<h3>Recommended decision</h3>
<p style="font-size:10.5pt;line-height:1.4">Run the desk as a pre-registered, low-cost premia allocator judged on
drawdown, cost and tracking against a stated benchmark mix. Keep a small, capped budget for tests in niches where a
small account has a reason to be paid. Close the family of daily price rules on US large caps and index funds for 2027.</p>
</div>
<h2>Team verdicts at a glance</h2>
<div class="cols">
<table>
<tr><td><b>A</b> Evidence</td><td>None proven; mostly market exposure</td></tr>
<tr><td><b>B</b> Programme</td><td>The bar rarely passes a modest edge</td></tr>
<tr><td><b>C</b> Execution</td><td>Reversal with changes, DAX no</td></tr>
<tr><td><b>D</b> Portfolio</td><td>Best place to work, no edge shown</td></tr>
</table>
<table>
<tr><td><b>E</b> Volatility, carry</td><td>No better-paid premium found</td></tr>
<tr><td><b>F</b> Sessions</td><td>No research line; costs take it</td></tr>
<tr><td><b>G</b> Scan</td><td>Niches; settle market access first</td></tr>
<tr><td><b>H</b> Red team</td><td>Keep the method, stop the hunt</td></tr>
</table>
</div>
""", 2))

# ---------------------------------------------------------------- 3 best records
a = {r["id"]: r for r in rows("A_evidence/chart_sharpe_ci.csv")}
cred = {r["id"]: r for r in rows("A_evidence/credibility.csv")}
order = ["meanrev_etf_opt_1540", "orb_dax_futures", "portfolio_core", "portfolio_multi", "mom_rot_ndx100",
         "mom_rot_sp500", "meanrev_etf_opt", "vix_term_regime"]
frows = [(NAMES[i], float(a[i]["sharpe"]), float(a[i]["lo"]), float(a[i]["hi"]), INK, float(a[i]["sharpe_2022on"])) for i in order]
stats = {"meanrev_etf_opt_1540": ("2.0% (1.6)", "−5%", "71%"), "orb_dax_futures": ("6.2% (1.9)", "−22%", "65%"),
         "portfolio_core": ("3.9% (1.7)", "−22%", "21%"), "portfolio_multi": ("0.45% (2.4)", "−2%", "23%"),
         "mom_rot_ndx100": ("6.5% (1.2)", "−45%", "25%"), "mom_rot_sp500": ("7.0% (1.4)", "−65%", "30%"),
         "meanrev_etf_opt": ("2.2% (1.1)", "−17%", "41%"), "vix_term_regime": ("1.5% (0.7)", "−34%", "27%")}
trs = "".join(
    f'<tr><td>{i+1}</td><td>{esc(NAMES[k])}</td><td class="n">{stats[k][0]}</td><td class="n">{stats[k][1]}</td>'
    f'<td class="n">{stats[k][2]}</td><td class="n">{round(float(cred[k]["P_AR3"])*100)}%</td>'
    f'<td class="n"><b>{round(float(cred[k]["P_AR3_stress"])*100)}%</b></td></tr>' for i, k in enumerate(order))
pages.append(page(f"""
<p class="kicker">Team A · Statistical evidence</p>
<h1>The best eight records, and how much to believe them</h1>
<p class="lead">Every record has a positive Sharpe ratio. Most of that is the stock market: SPY alone scored 0.78
over the core book's window.</p>
<h3>Sharpe above T-bills, full period, with 95% interval</h3>
{forest(frows, width=560, lo=-0.25, hi=1.6, label_w=165, ref=0.78)}
<p class="cap">Filled dot: full period, net of costs, tradable timing. Hollow dot: 2022 onwards. Dashed blue line: SPY over the
core book's window (0.78). Source: Team A re-analysis of the published daily returns; matches all 16 record windows within 0.002.</p>
<h2>Ranked by credibility of skill beyond market exposure</h2>
<table>
<tr><th>#</th><th>Record</th><th class="n">Alpha a year (t)</th><th class="n">Worst drawdown</th><th class="n">Profit from best 10 days</th><th class="n">P(skill)</th><th class="n">P(skill), stressed</th></tr>
{trs}</table>
<p class="cap">P(skill) = probability that alpha divided by residual volatility exceeds 0.3, from a sceptical prior centred on zero.
Stressed = double cost, pre-2022 years at half weight, 2.5 points a year off the stock momentum books for missing delisted stocks.
The stresses were chosen after seeing the data, and the probabilities move a lot with the prior (21% to 62% for the top rank).</p>
<div class="cols" style="margin-top:3mm">
<div class="card fill"><h3>Two years carry the reversal</h3><p>The 15:40 reversal earned 96% of its alpha in 2020 and 2022. Without
them its alpha is 0.06% a year (t 0.07). The lead reproduced this figure independently from the record.</p></div>
<div class="card fill"><h3>The bar after 5,015 trials</h3><p>With 16 years of data a record needs a Sharpe of about 1.3 to be
credible after counting every trial the desk has run. The best record reaches 0.95.</p></div>
</div>
""", 3))

# ---------------------------------------------------------------- 4 power + beta
pw = {r["id"]: r for r in rows("A_evidence/chart_power.csv")}
prow = [(NAMES[k], float(pw[k]["years_alpha_at_point"])) for k in order]
books = {r["book"]: r for r in rows("D_portfolio/chart_books.csv")}
bsel = [("QQQ", "QQQ"), ("portfolio_core", "Core book"), ("50/50 SPY/QQQ", "50/50 SPY and QQQ"), ("60/40", "60/40"),
        ("SPY", "SPY"), ("SPY vol target 10%", "SPY, 10% volatility target")]
brow = [(lab, float(books[k]["sharpe"]), float(books[k]["lo"]), float(books[k]["hi"]), BLUE if k == "portfolio_core" else GREY,
         float(books[k]["sharpe_2022on"])) for k, lab in bsel]
roll = rows("A_evidence/chart_rolling.csv")
rser = [(lab, [(yf(r["date"]), float(r["rolling_3y_sharpe"])) for r in roll if r["id"] == k], col)
        for k, lab, col in (("portfolio_core", "Core book", BLUE), ("mom_rot_ndx100", "Momentum NDX", INK), ("meanrev_etf_opt_1540", "Reversal 15:40", GREEN))]
pages.append(page(f"""
<p class="kicker">Teams A and D · Power and market exposure</p>
<h1>The paper test cannot settle the question</h1>
<p class="lead">Twelve months of paper trading can detect a Sharpe ratio of about 2.5. None of the six books is
near that, so the forward test measures execution, not edge.</p>
<div class="cols">
<div>
<h3>Years of forward data to prove alpha (80% power, if the estimate is exactly right)</h3>
{hbars(prow, width=270, label_w=128, lo=0, hi=230, fmt=lambda v: f"{v:.0f}")}
<p class="cap">Four times as long if the true effect is half the estimate. Source: Team A.</p>
</div>
<div>
<h3>Core book against books anyone can hold, 2010–26</h3>
{forest(brow, width=270, lo=0, hi=1.5, label_w=96, value_w=76)}
<p class="cap">Sharpe above T-bills with 95% interval; hollow dot 2022 onwards. Source: Team D.</p>
</div>
</div>
<div class="cols" style="margin-top:2mm">
<div>
<h2>What the core book is</h2>
<table>
<tr><th>Core book, 2010–26</th><th class="n">Value</th></tr>
<tr><td>Beta to SPY</td><td class="n">0.65</td></tr>
<tr><td>Excess return explained by SPY</td><td class="n">69%</td></tr>
<tr><td>Alpha against SPY (t)</td><td class="n">3.9% (1.7)</td></tr>
<tr><td>Alpha against QQQ (t)</td><td class="n">2.7% (1.3)</td></tr>
<tr><td>Sharpe of the SPY-hedged residual</td><td class="n">0.41 [−0.02, 0.85]</td></tr>
<tr><td>Worst drawdown, core / matched SPY blend</td><td class="n">−22% / −31%</td></tr>
<tr><td>Independent bets in its three parts</td><td class="n">1.9</td></tr>
</table>
<p class="cap">The book's real merit is a smaller drawdown: 2020 Q1 −7% against −19% for SPY, 2022 −6% against −18%.</p>
</div>
<div>
<h2>Rules proposed for the six paper books</h2>
<ul>
<li><b>Execution, monthly:</b> pause and repair if slippage is more than twice the assumed cost after 30 fills.</li>
<li><b>Tripwire:</b> suspend at a 12-month drawdown beyond the record's 1% bootstrap level (core −27%, Nasdaq-100 momentum −55%).</li>
<li><b>Futility, yearly:</b> stop if the forward alpha t is below −1.</li>
<li><b>Promotion:</b> only if the forward alpha t exceeds 2.33 after at least two years.</li>
</ul>
<p class="small">These rules are weak by construction: a book with no alpha is stopped only 28% of the time within three
years. Continuing a book is therefore a judgement. Fix in writing now that a good 2027 for momentum is not evidence of edge.</p>
</div>
</div>
<h3 style="margin-top:4mm">Rolling three-year Sharpe above T-bills</h3>
{lines(rser, width=560, height=150, zero=True, pad_r=70)}
<p class="cap">Monthly points. The level moves between about zero and two within one record, which is why a single year of forward
data says so little. Source: Team A.</p>
""", 4))

# ---------------------------------------------------------------- 5 execution
dm = rows("C_execution/chart_ibs_decision_minute.csv")
series = [("Sharpe", [(-float(r["minutes_before_close"]), float(r["sharpe_dev"])) for r in dm], BLUE)]


def minute_chart() -> str:
    pts = series[0][1]
    w, h, pl, pr, pt, pb = 270, 150, 26, 10, 8, 22
    X = lambda v: pl + (v + 60) / 58 * (w - pl - pr)
    Y = lambda v: pt + (1 - v / 1.6) * (h - pt - pb)
    out = [f'<svg viewBox="0 0 {w} {h}" width="100%">']
    for g in (0, 0.4, 0.8, 1.2, 1.6):
        out.append(f'<line x1="{pl}" y1="{Y(g):.1f}" x2="{w-pr}" y2="{Y(g):.1f}" stroke="{LINE}" stroke-width=".6"/>')
        out.append(f'<text x="{pl-4}" y="{Y(g)+2.5:.1f}" font-size="7" fill="{SOFT}" text-anchor="end">{g:.1f}</text>')
    for m, lab in ((-60, "15:00"), (-40, "15:20"), (-10, "15:50")):
        out.append(f'<text x="{X(m):.1f}" y="{h-8}" font-size="6.6" fill="{SOFT}" text-anchor="middle">{lab}</text>')
    out.append(f'<rect x="{X(-10):.1f}" y="{pt}" width="{X(-2)-X(-10):.1f}" height="{h-pt-pb}" fill="{RED}" opacity=".08"/>')
    out.append(f'<text x="{X(-6):.1f}" y="{pt+8}" font-size="6.2" fill="{RED}" text-anchor="middle">too late</text>')
    d = " ".join(f'{"M" if i == 0 else "L"}{X(x):.1f},{Y(y):.1f}' for i, (x, y) in enumerate(pts))
    out.append(f'<path d="{d}" fill="none" stroke="{BLUE}" stroke-width="1.3"/>')
    for m, col in ((-22, INK), (-20, BLUE)):
        y = dict(pts)[m]
        out.append(f'<circle cx="{X(m):.1f}" cy="{Y(y):.1f}" r="3" fill="{col}"/>')
    out.append(f'<line x1="{X(-22):.1f}" y1="{Y(0.60)+3:.1f}" x2="{X(-22):.1f}" y2="{Y(0.22):.1f}" stroke="{INK}" stroke-width=".5"/>')
    out.append(f'<text x="{X(-22):.1f}" y="{Y(0.22)+8:.1f}" font-size="6.6" fill="{INK}" text-anchor="middle">live job, 15:38: 0.60</text>')
    out.append(f'<text x="{X(-20)-2:.1f}" y="{Y(0.805)-7:.1f}" font-size="6.6" fill="{BLUE}" text-anchor="end">record, 15:40: 0.80</text>')
    out.append("</svg>")
    return "".join(out)


dec = [r for r in rows("C_execution/chart_ibs_decomp.csv") if r["window"] == "2016-2026"]
dlab = {"lag0_same_close": "Same close (impossible)", "decision_1540": "Decided 15:40, filled at close", "lag1": "Lag 1 (yesterday's bar)"}
drow = [(dlab[r["variant"]], float(r["sharpe"]), float(r["ci_lo"]), float(r["ci_hi"]), GREY if r["variant"].startswith("lag0") else INK) for r in dec]
iby = [r for r in rows("C_execution/chart_ibs_by_year.csv") if r["series"] == "decision_1540_spy_qqq"]
yrow = [(r["year"], float(r["avg_trade_bp"])) for r in iby]
pages.append(page(f"""
<p class="kicker">Team C · Execution and microstructure</p>
<h1>Can the best records be traded as tested?</h1>
<p class="lead">The reversal survives realistic timing and costs, yet it is noisy enough that two minutes change the
answer. The paper account cannot measure the one thing it was meant to: closing-auction fills.</p>
<div class="cols">
<div>
<h3>Index reversal on SPY and QQQ, 2016–26, by fill timing</h3>
{forest(drow, width=270, lo=0, hi=1.6, label_w=118, value_w=70)}
<p class="cap">Net Sharpe above T-bills. The 15:40 lead over lag 1 is not proven: 0.24 [−0.44, 0.86].</p>
</div>
<div>
<h3>Sharpe by decision time, 2016–21</h3>
{minute_chart()}
<p class="cap">Orders must be in by 15:50 ET. Seen after 30 tries, so the late peak is not a finding.</p>
</div>
</div>
<table style="margin-top:3mm">
<tr><th>Family</th><th>Verdict</th><th>Expected net result (team's judgement)</th><th>Most valuable experiment</th></tr>
<tr><td><b>Index-ETF reversal</b></td><td><span class="tag wait">tradable with changes</span></td><td>Sharpe 0.4 to 0.6, mostly market exposure</td><td>Pre-register one next-open entry and shadow it beside the live book</td></tr>
<tr><td><b>Momentum rotations</b></td><td><span class="tag wait">tradable as tested</span></td><td>IR 0.2 to 0.3 against the index, unproven</td><td>Rerun with delisted stocks included</td></tr>
<tr><td><b>DAX opening range</b></td><td><span class="tag no">not tradable</span></td><td>Unknown on the future; break-even 4.3 points a round trip</td><td>Test on real futures bars, or stop</td></tr>
</table>
<div class="cols" style="margin-top:4mm">
<div>
<h2>Findings on the reversal</h2>
<ul>
<li><b>Costs are not the risk.</b> Break-even is 17.5 bp a side against 2 bp charged.</li>
<li><b>The gain comes in the next day's session, not overnight.</b> Buying the close and selling the open gives a Sharpe of 0.08.
Keep the close exit.</li>
<li><b>A simpler form exists.</b> Reading the official bar after the close and entering at the next open gives 0.79 [0.00, 1.71]
in 2016–21. It needs no 15:38 snapshot and no IEX feed.</li>
<li><b>Ten days carry it.</b> Without the ten best days the 2016–26 gain falls from 44% to 13%.</li>
</ul>
</div>
<div>
<h2>Limits of the paper account</h2>
<ul>
<li>Alpaca paper orders fill at the current quote, not in the closing auction, and about 10% are partially filled at random.</li>
<li>The daily IBS check compares a 15:38 value with the official closing bar. Timing alone flips 23% of symbol-days, so the
check would wrongly blame the data feed.</li>
<li>Eight fields should be logged from now on, among them quote and time at the decision, order status times, the official
auction price and the backtest's return for the same trade.</li>
</ul>
</div>
</div>
<h3 style="margin-top:1mm">Reversal decided at 15:40, SPY and QQQ: net gain per trade by year, basis points</h3>
{vbars(yrow, width=560, height=92, lo=-34)}
<p class="cap">No decay is visible, and no year but 2018 lost. 2020 stands out; 2026 runs to 11 December. Source: Team C.</p>
""", 5))

# ---------------------------------------------------------------- 6 portfolio
eq = rows("D_portfolio/chart_equity.csv")
lab = {"portfolio_core": "Core book", "SPY": "SPY", "SPY/cash vol-matched": "SPY blend", "best fixed rule (core3+dec4 ERC)": "Risk parity 7",
       "1/N of the same seven": "Equal weight 7"}
cols = {"portfolio_core": BLUE, "SPY": INK, "SPY/cash vol-matched": GREY, "best fixed rule (core3+dec4 ERC)": GREEN, "1/N of the same seven": "#8a63d2"}
ser = []
for k in lab:
    pts = [(yf(r["date"]), float(r["equity"])) for r in eq if r["book"] == k]
    ser.append((lab[k], pts, cols[k], "3 2" if k == "SPY/cash vol-matched" else None))
corr = {(r["id_a"], r["id_b"]): float(r["corr_monthly"]) for r in rows("D_portfolio/chart_corr.csv")}
hid = ["portfolio_core", "mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt_1540", "rb_core", "xa_trend", "tsy_eom", "crypto_trend", "muni_cef_january", "orb_dax_futures"]
hlab = ["Core book", "Mom. NDX", "Mom. S&P", "Reversal 15:40", "Risk-bal. core", "Broad trend", "Tsy m-end", "Crypto trend", "Muni Jan.", "DAX range"]
mat = [[corr.get((i, j), corr.get((j, i))) for j in hid] for i in hid]
pages.append(page(f"""
<p class="kicker">Team D · Portfolio construction and risk</p>
<h1>Combining lowers drawdowns. It does not create alpha.</h1>
<p class="lead">The portfolio layer is the most sensible place to work. Thirty-two fixed-rule books were built; the one
that looked best on data to 2021 fell from a Sharpe of 1.64 to 0.49 afterwards.</p>
<div class="c64">
<div>
<h3>Growth of 1, month-end, log scale</h3>
{lines(ser, width=330, height=190, log=True, yfmt=lambda v: f"{v:g}", pad_r=64)}
<p class="cap">Risk parity 7 = core book plus broad trend, Treasury month-end, crypto trend and muni January, chosen on data
to 2021. It runs at 2% volatility, so it earns about 4% a year. Its 2022–26 result is semi-out-of-sample.</p>
</div>
<div>
<h3>Monthly correlations, 2010–26</h3>
<div style="padding-right:7mm">{heat(hlab, mat, width=230, label_w=62)}</div>
</div>
</div>
<div class="cols" style="margin-top:2mm">
<div>
<h2>Fixed-rule books</h2>
<table>
<tr><th>Book</th><th class="n">2010–21</th><th class="n">2022–26</th><th class="n">Max DD</th><th class="n">Beta</th></tr>
<tr><td>Core book</td><td class="n">0.99</td><td class="n">0.53</td><td class="n">−22%</td><td class="n">0.65</td></tr>
<tr><td>Risk parity seven</td><td class="n">1.64</td><td class="n">0.49</td><td class="n">−4%</td><td class="n">0.06</td></tr>
<tr><td>Equal weight seven</td><td class="n">1.29</td><td class="n">0.66</td><td class="n">−14%</td><td class="n">0.44</td></tr>
<tr><td>Five live singles</td><td class="n">0.93</td><td class="n">0.51</td><td class="n">−24%</td><td class="n">0.69</td></tr>
</table>
<p class="cap">Ranking on 2010–21 said little about 2022–26 (rank correlation 0.13 over 24 variants). A volatility target
lowered the Sharpe in all 12 pairs. The streams were picked after their results were known.</p>
</div>
<div>
<h2>Realistic expectation after shrinkage</h2>
<table>
<tr><th>Book</th><th class="n">Sharpe</th><th class="n">3-yr drawdown, median / 1 in 20</th></tr>
<tr><td>Core book</td><td class="n">0.30</td><td class="n">−18% / −32%</td></tr>
<tr><td>Risk parity seven</td><td class="n">0.40</td><td class="n">−2% / −4%</td></tr>
<tr><td>Equal weight seven</td><td class="n">0.35</td><td class="n">−13% / −22%</td></tr>
</table>
<p class="cap">Team's judgement: 5% equity premium, residual Sharpe shrunk toward zero, then halved for selection.</p>
<p><b>The hurdle decides the verdict.</b> "Beat SPY" is the wrong test for a book with a beta of 0.65 or less. Judge each sleeve on
its beta-hedged residual and the whole book against a SPY and T-bill blend of equal exposure.</p>
</div>
</div>
<div class="cols" style="margin-top:3mm">
<div>
<h3>Chance of a drawdown within three years</h3>
<table>
<tr><th>Core book</th><th class="n">Over 20%</th><th class="n">Over 30%</th></tr>
<tr><td>At its estimated Sharpe (0.86)</td><td class="n">21%</td><td class="n">2%</td></tr>
<tr><td>At half that Sharpe</td><td class="n">34%</td><td class="n">6%</td></tr>
<tr><td>Half Sharpe, 1.5 times leverage</td><td class="n">79%</td><td class="n">34%</td></tr>
<tr><td>SPY, estimated / halved</td><td class="n">35% / 46%</td><td class="n">13% / 17%</td></tr>
</table>
<p class="cap">10,000 simulated paths. Financing is cheap; the drawdown is what rules leverage out.</p>
</div>
<div>
<h3>Which records pass under which goal, 2010–26</h3>
<table>
<tr><th>Goal</th><th>Pass</th><th>Lean</th></tr>
<tr><td>Beat SPY outright</td><td>Momentum NDX</td><td>Momentum S&amp;P</td></tr>
<tr><td>Uncorrelated, positive residual</td><td>DAX range, Treasury month-end, crypto trend</td><td>Reversal 15:40, muni funds, risk-balanced core</td></tr>
<tr><td>Equity-like, calmer than SPY blend</td><td>none</td><td>Core book, equal weight seven</td></tr>
</table>
<p class="cap">A screen on known data without a trial-count correction. No official verdict changes.</p>
</div>
</div>
""", 6))

# ---------------------------------------------------------------- 7 december programme
pr = rows("B_programme/chart_programme.csv")
pn = {"multi_premium": "Diversified premium portfolio", "crypto_trend": "Crypto trend", "tsy_eom": "Month-end Treasuries",
      "rb_core": "Risk-balanced core", "xa_trend": "Broad trend", "index_reversal_live": "Reversal before the close",
      "ind_trend": "Industry trend", "mom_div": "Broad stock momentum", "muni_cef_january": "Muni funds in January",
      "stockbond_flow": "Rebalancing flows", "loser_eom": "Month-end losers", "eq_composite": "Ten stock signals",
      "xs_premia": "Market-neutral premia"}
pr.sort(key=lambda r: -float(r["locked_sharpe"]))
prow2 = [(pn[r["id"]], float(r["locked_sharpe"]), float(r["lo"]), float(r["hi"]), INK, float(r["dev_sharpe"])) for r in pr]
pages.append(page(f"""
<p class="kicker">Team B · Autopsy of the December programme</p>
<h1>"Nothing passes" mostly means "not shown"</h1>
<p class="lead">The 13 pre-registered ideas are fair evidence that no large edge sits among them. They are not evidence
that the ideas have none: the bar passes a real but modest edge only rarely.</p>
<div class="c64">
<div>
<h3>Locked-period Sharpe with 95% interval; hollow dot = development period</h3>
{forest(prow2, width=330, lo=-1.2, hi=1.7, label_w=112, value_w=74, row_h=16)}
<p class="cap">All ten ideas with a positive development Sharpe were lower in the locked period (median ratio 0.73).
Source: result files of the programme, compiled by Team B.</p>
</div>
<div>
<h3>Chance of reaching the top tier, by true Sharpe</h3>
<table>
<tr><th>True Sharpe</th><th class="n">Uncorrelated</th><th class="n">0.6 corr. with market</th></tr>
<tr><td>0.5</td><td class="n">11%</td><td class="n">4%</td></tr>
<tr><td>0.6</td><td class="n">21%</td><td class="n">10%</td></tr>
<tr><td>0.7</td><td class="n">34%</td><td class="n">20%</td></tr>
<tr><td>No edge</td><td class="n">0.0%</td><td class="n">0.3%</td></tr>
</table>
<p class="cap">Team B simulation, upper bounds (no decay, simplified deflated Sharpe). The desk's own calibration gives 16% at 0.5.</p>
<h3 style="margin-top:4mm">Where alpha was positive, old and new</h3>
<table>
<tr><th>Group</th><th class="n">n</th><th class="n">Alpha &gt; 0</th><th class="n">Median alpha</th></tr>
<tr><td>Single stocks</td><td class="n">15</td><td class="n">3</td><td class="n">−0.4%</td></tr>
<tr><td>ETF, index, futures</td><td class="n">14</td><td class="n">7</td><td class="n">+0.4%</td></tr>
<tr><td>Combined books</td><td class="n">2</td><td class="n">2</td><td class="n">+2.1%</td></tr>
</table>
</div>
</div>
<div class="cols3" style="margin-top:4mm">
<div class="card"><h3>Lesson 1</h3><p><b>Risk reduction repeats, extra return does not.</b> Trend, inverse-volatility weights and
mixing cut drawdowns. The gain over the natural benchmark was 0.0 to 0.3 Sharpe, with intervals mostly including zero.</p></div>
<div class="card"><h3>Lesson 2</h3><p><b>Calendar effects exist but are small.</b> Month-end losers replicated (t 2.7 and 2.5) and
costs ate the result. Month-end Treasuries earn about 1% a year recently.</p></div>
<div class="card"><h3>Lesson 3</h3><p><b>Long/short fails in a retail account.</b> All three such candidates failed, as did the older
pairs, residual reversal and parabolic short. Borrow costs and no interest on short proceeds.</p></div>
</div>
<h2>Near misses</h2>
<table>
<tr><th>Idea</th><th>What was missing</th><th>Weak spot</th></tr>
<tr><td><b>Diversified premium portfolio</b></td><td>Alpha t 1.75 against 60/40, needed 2.0</td><td>Locked period not blind; 0.60 without gold; earned less money than 60/40</td></tr>
<tr><td><b>Month-end Treasuries</b></td><td>Non-US pooled t 1.15, needed 1.5</td><td>Locked Sharpe 0.13 at double cost; nothing in US futures 1979–89</td></tr>
<tr><td><b>Risk-balanced core</b></td><td>Alpha t 1.83 (2.0), deflated Sharpe 0.93 (0.95)</td><td>Calmer than 60/40, not better per unit of risk</td></tr>
<tr><td><b>Crypto trend</b></td><td>Locked 0.54, needed 0.79</td><td>Simply holding the coins did almost as well (0.45)</td></tr>
</table>
""", 7))

# ---------------------------------------------------------------- 8 new directions I
sess = [r for r in rows("F_sessions/chart_sessions.csv") if r["period"] == "2010-2021" and r["asset"] in ("SPY", "QQQ", "IWM")]
def seg(asset, s):
    return next(float(r["ann_return"]) * 100 for r in sess if r["asset"] == asset and r["segment"] == s)
srow = []
for asset in ("SPY", "QQQ", "IWM"):
    srow.append((f"{asset} overnight", seg(asset, "overnight"), BLUE))
    srow.append((f"{asset} intraday", seg(asset, "intraday"), GREY))
vrow = [("1993–2007", 116, BLUE), ("2013–2017", 83, BLUE), ("2018–2021", 0.1, RED)]
dax = rows("F_sessions/chart_dax_last_half_hour_years.csv")
daxrow = [(r["dt"], float(r["net_sr_1.5pt"])) for r in dax]
pages.append(page(f"""
<p class="kicker">Teams E and F · New directions explored</p>
<h1>Volatility, carry and the timing of returns</h1>
<p class="lead">Two corners outside the desk's usual scope were tested on data to the end of 2021. Neither offers a
better-paid premium that a retail account can reach.</p>
<div class="cols">
<div>
<h2>Volatility and carry <span class="tag no">not worth it</span></h2>
<h3>Variance premium: implied minus realised variance, points</h3>
{hbars(vrow, width=270, label_w=70, lo=0, hi=135, fmt=lambda v: f"{v:g}")}
<p class="cap">VIX squared minus the next 21 days' realised variance. The median stayed positive; the tail took it back.</p>
<table style="margin-top:2mm">
<tr><th>Tested</th><th class="n">Sharpe</th><th class="n">Alpha a year (t)</th></tr>
<tr><td>Buy-write fund PBP, 2007–21</td><td class="n">0.32</td><td class="n">−2.8% (−1.7)</td></tr>
<tr><td>Buy-write fund XYLD, 2013–21</td><td class="n">0.62</td><td class="n">−3.8% (−1.9)</td></tr>
<tr><td>Short VIX fund in contango, capped 5%</td><td class="n">0.74</td><td class="n">+0.25% (0.4)</td></tr>
<tr><td>Same, 2018–21</td><td class="n">0.38</td><td class="n">−0.7% (−0.6)</td></tr>
<tr><td>G10 currency carry, from 2010</td><td class="n">0.18</td><td class="n">not significant</td></tr>
<tr><td>Carry with six currency funds</td><td class="n">−0.28</td><td class="n">(−2.7)</td></tr>
</table>
<p class="cap">SPY scored 0.58 and 0.88 over the first and third windows. In February and March 2020 the buy-write fund
lost 33%, an equal-beta SPY blend 24%. Held outright, the inverse VIX fund lost 88% on 5 and 6 February 2018.</p>
<p class="small"><b>Not tested:</b> the Cboe option-strategy indices and VIX futures. The desk's data index keeps both on hold
until the owner decides, and the team respected that. A rerun takes about half a day and is expected to confirm.</p>
</div>
<div>
<h2>Sessions and calendar <span class="tag no">no research line</span></h2>
<h3>Return a year before costs, 2010–21, %</h3>
{hbars(srow, width=270, label_w=84, lo=-2, hi=17, fmt=lambda v: f"{v:.1f}")}
<p class="cap">The overnight premium is real before costs. Two auctions a day at 2 bp cost about 10% a year: SPY break-even is
1.9 bp a side, net Sharpe −0.06 against 0.88 for buy and hold.</p>
<table style="margin-top:2mm">
<tr><th>Effect, SPY 2010–21</th><th class="n">bp a day</th><th class="n">Other days</th><th class="n">t</th></tr>
<tr><td>Turn of the month</td><td class="n">8.0</td><td class="n">5.5</td><td class="n">0.5</td></tr>
<tr><td>FOMC day</td><td class="n">15.9</td><td class="n">5.6</td><td class="n">1.0</td></tr>
<tr><td>Jobs report day</td><td class="n">12.0</td><td class="n">5.6</td><td class="n">0.7</td></tr>
<tr><td>CPI day</td><td class="n">−1.8</td><td class="n">6.3</td><td class="n">−1.0</td></tr>
<tr><td>Option-expiry week</td><td class="n">3.1</td><td class="n">6.8</td><td class="n">−0.9</td></tr>
</table>
<p class="cap">265 tests plus 30 follow-ups. Of 231 tradable tests, none has a net return that passes the multiple-testing line.
The FOMC-day return fell from 26.9 bp (2010–15) to 4.7 bp (2016–21).</p>
<p class="small"><b>One candidate:</b> DAX direction of the day held over the last 30 minutes, net Sharpe 0.83 [0.10, 1.55] at 1.5
points a round trip and −0.07 at 3 points. Picked after 15 variants, on broker CFD prices, and it needs futures.</p>
</div>
</div>
<div class="card fill" style="margin-top:3mm"><h3>What these two teams add to the existing books</h3>
<p>The reversal earns its money in the next session, so the close-to-close exit stays. Whether auction costs are nearer 0.5 bp
or 2 bp decides the overnight result and matters for every close-traded book; real fills against the official close would settle it.</p></div>
<div class="cols" style="margin-top:2mm">
<div>
<h3>The one candidate: DAX last half hour, net Sharpe by year</h3>
{vbars(daxrow, width=270, height=110, fmt=lambda v: num(v, 1))}
<p class="cap">At 1.5 points a round trip, development years only. Three of nine years lose; at 3 points the rule earns nothing.</p>
</div>
<div>
<h3>Holding only overnight, 2010–21</h3>
<table>
<tr><th></th><th class="n">Net Sharpe, 2 bp</th><th class="n">At 0.5 bp</th><th class="n">Buy and hold</th></tr>
<tr><td>SPY</td><td class="n">−0.06</td><td class="n">0.63</td><td class="n">0.88</td></tr>
<tr><td>QQQ</td><td class="n">0.30</td><td class="n">0.92</td><td class="n">1.05</td></tr>
<tr><td>IWM</td><td class="n">0.30</td><td class="n">0.88</td><td class="n">0.63</td></tr>
</table>
<p class="cap">Cost per side. The 2 bp figure is the protocol's assumption, not a measurement.</p>
</div>
</div>
""", 8))

# ---------------------------------------------------------------- 9 scan
sc = rows("G_scan/chart_scan.csv")[:9]
short = {"Futures trend + carry (micro contracts)": "Futures trend and carry", "Small-cap quality / profitability, long-only": "Small-cap quality, long-only",
         "Crypto funding / cash-and-carry": "Crypto carry", "Closed-end fund discounts, tenders, rights": "Closed-end fund discounts",
         "Insider purchases (Form 4)": "Insider purchases", "Short interest / borrow fee as a long-only exclusion": "Short-interest filter",
         "Odd-lot tenders, small corporate actions": "Odd-lot tenders", "FX carry (G10)": "FX carry",
         "Post-earnings drift, earnings-day effects": "Earnings drift", "Micro-cap anomalies in general (<200m USD)": "Micro-cap anomalies",
         "Merger arbitrage": "Merger arbitrage"}
strs = "".join(
    f'<tr><td>{esc(short.get(r["area"], r["area"]))}</td>' + "".join(f'<td>{dots(int(r[k]))}</td>' for k in ("evidence", "decay", "reachability", "data", "fit", "independence"))
    + f'<td class="n"><b>{r["total"]}</b></td></tr>' for r in sc)
ft = rows("G_scan/chart_factor_themes.csv")[:7]
frow = [(r["theme"].replace("_", " ").capitalize(), float(r["sharpe_long_only_excess_mkt"]), BLUE if r["theme"] == "quality" else GREY) for r in ft]
pages.append(page(f"""
<p class="kicker">Team G · Opportunity scan</p>
<h1>Where a small, patient account could be paid</h1>
<p class="lead">Being small helps where capacity is the limit, not where speed or information is. Seventeen areas were scored;
the differences between 17 and 20 points are inside the uncertainty of the scores.</p>
<table>
<tr><th>Area</th><th>Evidence</th><th>Low decay</th><th>Reachable</th><th>Data</th><th>Fit</th><th>Independent</th><th class="n">of 30</th></tr>
{strs}</table>
<p class="cap">Scores are the team's judgement, 1 to 5 each. Not shown: micro-cap anomalies (17), merger arbitrage (17), spin-offs (17), index changes (16), commodity spreads (16),
ETF flows (13), analyst revisions (13), prediction markets (13).</p>
<div class="cols" style="margin-top:3mm">
<div>
<h3>Published factor themes, long leg minus market, Sharpe 2005–21</h3>
{hbars(frow, width=270, label_w=96, lo=0, hi=0.8)}
<p class="cap">Top tercile of 13 themes of published portfolios, gross, not a tradable backtest. Quality is the best of 13
(t 2.7), which is not significant once the choice is counted, and a second source disagrees: 5 of 176 top deciles beat the
market, about what chance gives. A hypothesis for new data, not a finding.</p>
</div>
<div>
<div class="card dark"><h3>Access from Germany comes first</h3>
<ul>
<li>EU retail clients generally cannot buy US-listed ETFs. This would block the desk's existing ETF books if they ever went live.</li>
<li>Futures may be sold to German retail clients only without further payment obligations, or for hedging.</li>
<li>Alpaca offers no crypto shorting or margin, so carry needs a second venue.</li>
<li>Not confirmed: whether Alpaca opens live accounts for German residents.</li>
</ul></div>
<p class="small">Base rate: if 15% of ideas are real and 20 years of data exist, one true pass needs about 25 ideas at a true
Sharpe of 0.3, or 11 at 0.5. The desk's bar has more gates, so the real number is higher.</p>
</div>
</div>
<div class="cols" style="margin-top:1mm">
<div><h2>Fund next</h2>
<p><span class="tag go">1</span> <b>Small-cap quality on survivorship-free data.</b> The data purchase also repairs the desk's largest known bias.</p>
<p><span class="tag go">2</span> <b>Futures trend plus carry, long and short.</b> The most independent source. Expect a diversifier: the desk's own checks gave 0.41 and 0.38.</p>
<p><span class="tag go">3</span> <b>Closed-end fund discounts, data probe only.</b> Stop if no history with dead funds exists.</p></div>
<div><h2>Do not fund</h2>
<p><span class="tag no">×</span> <b>Prediction markets.</b> The team reports that the German regulator prohibits taking part.</p>
<p><span class="tag no">×</span> <b>Index-change and ETF-flow trades.</b> The effect is nearly gone or needs intraday speed.</p>
<p><span class="tag no">×</span> <b>Large-cap earnings drift and analyst revisions.</b> Faded since the 2000s.</p></div>
</div>
""", 9))

# ---------------------------------------------------------------- 10 red team
ef = [("Testing ideas", 49), ("Infrastructure, data, dashboard", 27), ("Method and corrections", 14), ("Generated output", 7), ("Paper trading", 3)]
op = rows("H_redteam/chart_options.csv")
olab = {"A": "A · Stay the course", "B": "B · Same method, new premia, bought data", "C": "C · Premia allocator + small moonshot", "D": "D · Allocator + niche moonshot + clean stock data"}
otr = "".join(
    f'<tr><td><b>{esc(olab[r["option"]])}</b></td><td class="n">{round(float(r["p_pass_6m"])*100)}%</td>'
    f'<td class="n">{round(float(r["p_useful_running_book_6m"])*100)}%</td><td class="n">{r["effort_days"]}</td>'
    f'<td class="n">{r["data_cost_usd_month"]}</td></tr>' for r in op)
pages.append(page(f"""
<p class="kicker">Team H · Red team</p>
<h1>The method is good. The target is wrong.</h1>
<p class="lead">An independent team argued the owner's question both ways from the project's own files, then decided:
keep the method, stop the hunt, change the product.</p>
<div class="cols">
<div>
<h3>Where December's effort went, % of 350 commits</h3>
{hbars([(a, b, BLUE if i == 0 else GREY) for i, (a, b) in enumerate(ef)], width=270, label_w=128, lo=0, hi=60, fmt=lambda v: f"{v:.0f}%")}
<p class="cap">All branches, classified by file path. Thirteen ideas went from frozen protocol to verdict in 10.8 hours.
Labour is not the scarce resource; unseen data is.</p>
<h2>What the machinery caught</h2>
<p>The five largest corrections (−0.73, −0.71, −0.61, −0.50, −0.48 Sharpe) share one cause: trading at the close that gave
the signal. Without the audit the desk would be paper-trading results that could never have been traded.</p>
</div>
<div>
<h2>Why "zero of 43" was built in</h2>
<p>No shortlisted idea had a prior Sharpe above 0.5. With the desk's own pass rates, the expected number of top-tier passes among
the 12 ranked ideas was 0.5 at most, and the chance of zero passes was 59% to 74% even if every prior had been true.</p>
<h2>What is used up</h2>
<ul>
<li>2022 onwards has been read for the four main families; 6 of 13 new locked periods were not blind.</li>
<li>25% of index members have no prices in 2005–21, which flatters every stock result.</li>
<li>The test now running in the other session (tech_momentum) develops on the most biased window and locks a period three earlier
ideas already read. A pairs test finished today failed all three of its falsifiers.</li>
</ul>
</div>
</div>
<h2>Four options</h2>
<table>
<tr><th>Option</th><th class="n">P(top-tier pass in 6 months)</th><th class="n">P(book worth running)</th><th class="n">Effort, days</th><th class="n">Data, USD a month</th></tr>
{otr}</table>
<p class="cap">All probabilities are the red team's judgement. "Book worth running" means meeting a bar fixed in advance on tracking,
cost, volatility and drawdown. About one in five top-tier passes under option A would be luck.</p>
<div class="cols" style="margin-top:3mm">
<div class="card fill"><h3>Posterior on the current search space</h3><p>That price-only daily rules on liquid US stocks and index funds,
with free data and retail costs, hold a rule with a true net Sharpe of 0.8: <b>about 4%</b> (2% to 8%). That they hold some real edge
of 0.2 to 0.5: about 55%. The second cannot be proven with the data that exists.</p></div>
<div class="card fill"><h3>The six paper books</h3><p>They are about two bets. One year can neither confirm nor reject any of them.
What they can measure within 60 days: slippage against the official close, signal agreement between feeds, and tracking between
model and account. The red team suggests cutting to three books; that is the owner's call.</p></div>
</div>
""", 10))

# ---------------------------------------------------------------- 11 recommendation
pages.append(page(f"""
<p class="kicker">Department lead · Recommendation</p>
<h1>What to do next</h1>
<p class="lead">The teams worked independently and agree on the main point. Where they differed, the lead's ruling is given
below. Nothing here changes a paper book: every item is a proposal for the owner.</p>
<div class="c64">
<div>
<h2>Proposed plan for the first quarter of 2027</h2>
<div class="step"><div class="i">01</div><div><b>Settle what can be traded live.</b> US-listed ETFs, futures and crypto shorting are
each restricted for a German retail account. One day of checking decides the instrument set for everything after it.</div></div>
<div class="step"><div class="i">02</div><div><b>Write the paper book's purpose down.</b> An implementation test until 31 March 2027;
performance read once, on 31 December 2027, against a band stated now. Add the eight missing log fields.</div></div>
<div class="step"><div class="i">03</div><div><b>Pre-register the allocator.</b> The frozen diversified premia design, with a beta budget:
market exposure held as an index and T-bill blend, sleeves sized on hedged residual risk, momentum counted once, no leverage, no
volatility target. Judged against a blend of equal exposure on drawdown, cost and tracking.</div></div>
<div class="step"><div class="i">04</div><div><b>Close the price-rule family.</b> Let the three frozen technical tests finish. If none
passes, no new daily price rule on US large caps or index funds in 2027.</div></div>
<div class="step"><div class="i">05</div><div><b>Buy survivorship-free stock data before any further stock test.</b> Two vendors were
named at about 630 USD a year and 69 USD a month; neither price is verified. Check delisted coverage first.</div></div>
<div class="step"><div class="i">06</div><div><b>Cap the moonshot.</b> At most three pre-registered tests a quarter, each with a power
line written first. Order: small-cap quality, one next-open reversal form, closed-end fund probe, futures trend and carry if step 1 allows it.</div></div>
<div class="step"><div class="i">07</div><div><b>Add two gates for future tests only.</b> "Allocation" (beats its benchmark mix on drawdown and
Sharpe point estimate) beside the existing "alpha" tier, so a diversifier is not judged as a stock-picker.</div></div>
</div>
<div>
<div class="card dark"><h3>Decisions for the owner</h3>
<ul>
<li>Change the desk's goal from "beat SPY" to a diversified book against a stated benchmark mix?</li>
<li>Release the Cboe option indices and VIX futures for one confirming run?</li>
<li>Spend on survivorship-free stock data?</li>
<li>Keep six paper books or cut to three?</li>
<li>Adopt the stop rules and the 2027 kill criteria?</li>
</ul></div>
<h2>Where the teams differed</h2>
<p class="small"><b>Reversal at the open.</b> One team proposes entering at the next open, another warns against exiting there. Both
rest on the same finding: the gain comes in the day session. Ruling: one pre-registered next-open <i>entry</i>, close exit unchanged.</p>
<p class="small"><b>Futures trend.</b> Ranked first in the scan, low priority for the carry team, and the desk's own broad-trend test
did not improve a stock portfolio after 2008. Ruling: a diversifier inside the allocator, after the access check, not an alpha line.</p>
<p class="small"><b>Pass bar.</b> One team finds it too strict for diversifiers, the red team wants it kept. Ruling: keep it for alpha,
add the allocation gate, never apply either backwards.</p>
</div>
</div>
<div class="card fill" style="margin-top:4mm"><h3>What a good June 2027 looks like</h3>
<p>The allocator has run for five months within its stated bar on tracking, cost and volatility. The paper books have a measured
slippage figure. Clean stock data is in the store, and up to six capped tests have been read once each. Whether or not any of them
passes, the desk then knows what it is.</p></div>
""", 11))

# ---------------------------------------------------------------- 12 calendar and kill criteria
pages.append(page(f"""
<p class="kicker">Department lead · Dates and stop rules</p>
<h1>A calendar that ends things</h1>
<p class="lead">Each line of work gets a date and a result that closes it. The dates below are the red team's proposal and
take effect only if the owner adopts them.</p>
{timeline([("31 Dec 2026", "Frozen tests report", "price-rule family|closes if none passes"), ("15 Jan", "Allocator frozen", "pre-registration|and bar"),
      ("31 Jan", "Stock data", "bought and checked,|or stock work stops"), ("1 Feb", "Allocator starts", "in the paper|account"),
      ("31 Mar", "Paper books", "implementation|verdict"), ("30 Jun", "Alpha question", "allocator with a log|if nothing passes"),
      ("31 Dec 2027", "Performance read", "once, against|the stated band")])}
<h2>Kill criteria proposed by the red team</h2>
<table>
<tr><th>Line of work</th><th>Ends when</th></tr>
<tr><td>Daily price rules, US large caps and index funds</td><td>The frozen tests report by 31 Dec 2026. If none is top tier, no new pre-registration in this family in 2027.</td></tr>
<tr><td>Stock-level tests</td><td>None until a survivorship-free panel passes the data checks. If not bought by 31 Jan 2027, stock research stops for the year.</td></tr>
<tr><td>Paper book, implementation</td><td>31 Mar 2027: a book that fails its slippage, feed-agreement or tracking threshold stops the next day.</td></tr>
<tr><td>Allocator</td><td>Frozen by 15 Jan, paper start by 1 Feb. Back to design if tracking exceeds 0.5% a month, costs twice the assumption, or volatility leaves 0.5 to 1.5 times target.</td></tr>
<tr><td>Moonshot</td><td>If six tests by 30 Jun 2027 give no top or second tier, the budget goes to zero for the year.</td></tr>
<tr><td>The alpha question</td><td>If there is no top-tier pass from any source by 30 Jun 2027, the plan states that the desk is an allocator with a research log.</td></tr>
</table>
<div class="cols" style="margin-top:4mm">
<div class="card"><h3>Why dates matter here</h3><p>The desk can test an idea in hours, so there is always one more variant to try.
Each extra look spends unseen data, which is the one resource that cannot be bought back.</p></div>
<div class="card"><h3>What stays whatever is decided</h3><p>Pre-registration, tradable timing, the trial register, the independent
re-implementation and the audit habit. They are why the desk knows its real position.</p></div>
</div>
""", 12))

# ---------------------------------------------------------------- 13 method
pages.append(page(f"""
<p class="kicker">Appendix</p>
<h1>How this review was done, and its limits</h1>
<div class="cols">
<div>
<h2>Teams</h2>
<table>
<tr><th>Team</th><th>Remit</th><th class="n">Own tests</th></tr>
<tr><td>A</td><td>Statistical evidence, power, shrinkage</td><td class="n">0 variants</td></tr>
<tr><td>B</td><td>December programme, pass criteria</td><td class="n">simulation only</td></tr>
<tr><td>C</td><td>Execution, timing, costs</td><td class="n">50</td></tr>
<tr><td>D</td><td>Portfolio construction and risk</td><td class="n">32 books</td></tr>
<tr><td>E</td><td>Volatility premium, VIX roll, carry</td><td class="n">10 rules</td></tr>
<tr><td>F</td><td>Overnight, intraday, calendar</td><td class="n">295</td></tr>
<tr><td>G</td><td>Opportunity scan, factor themes</td><td class="n">42 + 329 signals</td></tr>
<tr><td>H</td><td>Red team on direction and process</td><td class="n">0</td></tr>
</table>
<h2>Rules every team worked under</h2>
<ul>
<li>The project was read-only. Nothing was committed, no trial register or locked-read log was touched, no paper book changed.</li>
<li>Tradable timing only: signals on data to the previous close, or a price seen before the order cutoff. Costs included.</li>
<li>New ideas were computed on data to 31 December 2021 only, so a later pre-registered run still has unseen years.</li>
<li>Everything the teams computed is exploratory. Every variant tried is counted, and no best-of-several is reported as a result.</li>
</ul>
<h2>Checks by the lead</h2>
<p>Recomputed from the records: the core book's Sharpe before 2022, after and overall (0.99, 0.53, 0.86), SPY over the same
windows (0.96, 0.39, 0.78), the core book's alpha (3.9%, t 1.7) and the reversal's alpha with and without 2020 and 2022
(2.0%, t 1.6; 0.06%, t 0.07). All agree with Team A. The other teams' figures were read for consistency, not recomputed.</p>
</div>
<div>
<h2>What limits these conclusions</h2>
<ul>
<li><b>Probabilities are judgements.</b> Team A's credibility figures depend on the prior; Team H's option probabilities and Team D's
forward Sharpe ratios are stated opinions, not estimates from data.</li>
<li><b>One holdout slip.</b> A stress run by Team C printed a 2016–26 Sharpe for a new variant. It is disclosed and not used.</li>
<li><b>Substitutes for held data.</b> Option selling was judged on buy-write funds and the VIX roll on exchange-traded products,
because the Cboe files are on hold.</li>
<li><b>Web sources.</b> Most papers were read as abstracts or search excerpts, not in full. Vendor prices and the legal points on
access from Germany were not verified at the source.</li>
<li><b>Scores.</b> The opportunity scan's scores and the single failure class per idea are judgements.</li>
<li><b>Semi-out-of-sample.</b> Every 2022–26 figure for an existing record comes from years already read.</li>
<li><b>Data.</b> Stock records lack delisted names before 2026. Opening prices look unreliable before 2010. DAX tests use broker
CFD quotes, not the future.</li>
</ul>
<h2>Main outside sources cited by the teams</h2>
<p class="small">McLean and Pontiff (2016) on post-publication decay · Hou, Xue and Zhang (2020) and Jensen, Kelly and Pedersen (2023)
on replication · Novy-Marx and Velikov (2016) and Chen and Velikov (2023) on costs · Dew-Becker and Giglio (2025) on option alphas ·
Boyarchenko, Larsen and Whelan (2026) on the overnight drift · Kurov, Wolfe and Gilbert (2021) on the pre-FOMC drift ·
Baltussen et al. (2021) on intraday momentum · Koijen et al. (2018) on carry · Suhonen et al. (2017) on live decay.</p>
<h2>Where the detail is</h2>
<p class="small">Each team's full report, figures file, chart data and scripts are in the <span class="mono">teams/</span> folder beside this
document. This is a research assessment of a paper-trading project, not investment advice.</p>
</div>
</div>
""", 13))

html_doc = f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>QuantDesk department review</title><style>{css()}</style></head><body>{"".join(pages)}</body></html>'
OUT_DIR.mkdir(parents=True, exist_ok=True)
hp = OUT_DIR / "QuantDesk-Department-Review-2026-12-22.html"
pp = OUT_DIR / "QuantDesk-Department-Review-2026-12-22.pdf"
hp.write_text(html_doc)
subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={pp}", hp.as_uri()],
               check=True, capture_output=True, timeout=120)
print(pp, pp.stat().st_size)
