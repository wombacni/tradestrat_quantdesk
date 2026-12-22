---
id: rb_core
title: Unlevered risk-balanced core of stocks, Treasuries and gold
team: 1C proposal
published_evidence:
  - "Asness, Frazzini, Pedersen 2012, Leverage aversion and risk parity, FAJ 68(1)"
  - "Anderson, Bianchi, Goldberg 2012, Will my risk parity strategy outperform?, FAJ 68(6), https://escholarship.org/content/qt23t2s950/qt23t2s950.pdf"
role: diversifier
universe: [SPY, IEF, GLD, DBC]
dataset: ext/etf_daily
dev_start: 2005-12-01
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-18
replication:
  - name: us_before_etfs
    dataset: "ext/french daily market and T-bill, ext/futures_proxies US20, US10 and GOLD"
    start: 1979-07-02
    end: 2004-12-31
    reason: bond and gold futures and this combination were never used in the project
  - name: uk
    dataset: "ext/futures_proxies FTSE100, GILT, GOLD"
    start: 1985-06-03
    end: 2024-03-28
    reason: UK futures were never loaded in this project
benchmark: 60% SPY and 40% IEF, rebalanced on the same days
factors: []
headline: grid_average
grid: {assets: [three, four], vol: [sd_63, sd_252, sd_756]}
costs: {bps: {SPY: 2, GLD: 2, IEF: 5, DBC: 5}, borrow_bps: 50, financing_spread: 0.015}
cash: tbill
sizing: weights proportional to one over volatility, sum 1, no leverage
falsified_if:
  - excess Sharpe not above 60/40 in either replication set
  - excess Sharpe interval in development plus locked includes zero
mix: {rule: inverse_vol}
---
# rb_core: risk-balanced core, 1x

**Prior: 0.85 that the excess return is positive, 0.50 that the Sharpe beats 60/40 from now on; net Sharpe 0.45 (0.25 to 0.65).** Rank 4. This is a **core allocation and a
yardstick**, not a discovery. It is on the list because every sleeve has to earn its place next to it, and because it is the cheapest real improvement for a book that is mostly equity risk.

**Mechanism.** Three premia with different drivers. Investors who cannot borrow pay up for risky assets, so low-risk assets give more return per unit of risk. That argues for the
unlevered mix; gold and commodities are held for low correlation, not because someone pays a premium.

**Evidence.**
- US stocks and bonds 1926-2010: Sharpe 0.52 unlevered risk parity against 0.41 for 60/40 [F, Table 1 panel C of Anderson et al.: 60/40 0.40, unlevered 0.50, levered 0.25 after financing and trading costs].
- Against: 2022, when stocks and bonds fell together; falling rates 1981-2021 flatter every sample; broad commodities (DBC) returned about 2% a year since 2006 [f, https://totalrealreturns.com/n/DBC,GLD,IEF,SPY];
  gold has a real long-run return near zero (Erb, Harvey 2013 [f]) and its strong 2006-2026 return is hindsight. Therefore report every result also **without gold**.
- **No leverage.** Alpaca charges 6.75% (page read by the lead, https://docs.alpaca.markets/us/docs/margin-and-short-selling.md) against T-bills near 4.3%: a spread of about 2.4 points, more than the 1.5 of the protocol.

**Exact rule.** First fill 2005-12-01, no rows before. Fill at the close of the first session of each month; volatilities from daily total returns through the session before. `three` = SPY, IEF, GLD; `four` adds DBC (from 2007-03, when it has 252 returns; before that
the cell equals `three`). w_i = (1/sd_n,i) / sum_j (1/sd_n,j), n = 63, 252 or 756 (three years, as in the classic papers; use the longest available history of at least 252 until 756 exist).
Drift between fills. Benchmark 60/40 with the same fills and costs. Second benchmark: 60% SPY and 40% T-bills, same fills.

**Replication, exact.** `three` only, n as above, futures returns as excess returns (French market minus T-bill for US stocks), bond = one spliced return series, US20 through 1982-08-31, US10 after, volatility on the spliced series; calendar of the French file; all legs are excess returns, so `cash: zero` and rf = 0; 5 bp for the market, futures as in the README. The UK set: FTSE100, GILT, GOLD; 60/40 of FTSE100 and GILT as its benchmark.
**Reported extra, not headline.** Results by regime 1978-81, 1982-2001, 2022-23.
**Correlation prior.** SPY 0.6 to 0.7, stock momentum 0.4, index reversal 0.2.
**Power.** Against 60/40 the difference is expected near +0.03: not detectable. It is judged as a portfolio component only.
**Implementation.** Three or four orders a month, turnover below 1 a year (guess), whole shares fine.

---

## Rulings of the main session (22 Dec 2026, frozen with this file, before any run)

- Text above taken over from team 1C without changes, unless a ruling here says otherwise.
- Developer, reader of the locked period and re-implementer are three different agents. The developer never sees locked or replication results before the freeze.
- Headline is the average over the grid. No cell is picked, now or later. All cells are shown.
- "Not blind" locked periods are a check, not evidence; then the replication set carries the weight.
- This candidate is one of 13 in the programme's Benjamini-Hochberg correction, whatever happens to it.
