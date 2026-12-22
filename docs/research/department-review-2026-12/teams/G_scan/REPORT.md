# Team G: opportunity scan

**Verdict: revise the focus. Move spending from new price rules on large US stocks to better data and to independent bets, and expect small results.**

## Question
Where could a small, patient, low-frequency account have a real advantage, outside what the desk has tested, with data that is free or below 100 USD a month?

## What we did
- Scored 17 areas on six criteria (`chart_scan.csv`, `scan.py`). Scores are judgements. Reasons, test designs and sources are in `APPENDIX.md`. Options belong to Team E.
- Described published factor portfolios for 2005 to 2021 (`factor_themes.py`). This is **exploratory, not a tradable backtest**: gross, filled at the signal close, small stocks included, and the short leg would need borrow.
  Looked at: 13 JKP themes and 8 OSAP categories, two legs each (42 theme-level results), plus 153 and 176 single signals.
- No 2022+ data were used by us. The desk had already read JKP to 2025 in `eq_composite`.

## Findings

**1. Being small helps where capacity is the limit, not where speed or information is.** That means small stocks, closed-end funds and small corporate actions. Costs and access use up much of it.

| Area | Score of 30 | Why |
|---|---|---|
| Futures trend and carry, micro contracts | 23 | long evidence, independent of stocks |
| Small-cap quality, long-only | 20 | only theme that held up in step 3; keeps stock-market risk |
| Crypto carry | 19 | above 10% a year on average in the past, 3 to 5% in 2026, about the T-bill |
| Closed-end fund discounts, insider purchases, short-interest filter, odd-lot tenders, FX carry | 18 each | each has one serious gap |
| Earnings drift, micro-caps, merger arbitrage, spin-offs | 17 each | faded, costly or hard to source |

The gaps between 17 and 20 are inside the uncertainty of the scores.

**2. After publication, one of 13 factor themes still stood out: quality** (JKP, US, computed by `factor_themes.py`, `chart_factor_themes.csv`).

| Theme | Long-short Sharpe (t) | Long leg minus market, Sharpe (t) |
|---|---|---|
| Quality | 0.62 (2.5) | 0.65 (2.7), +1.6% a year |
| Accruals | 0.43 (1.8) | 0.48 (2.0) |
| Seasonality | 0.42 (1.7) | 0.45 (1.9) |
| Profitability | 0.28 (1.2) | 0.41 (1.7) |
| Momentum | 0.13 (0.5) | 0.18 (0.7) |
| Value | 0.08 (0.3) | 0.12 (0.5) |

- The long leg here is the top **tercile**. JKP publishes no deciles.
- A t of 2.5 as the best of 13 is not significant once the choice is counted.
- The second source disagrees. In OSAP value-weighted **deciles**, the median top decile trailed the market (Sharpe -0.04), and 5 of 176 beat it with t of 2 or more. That is about what chance gives.
- The desk's own `eq_composite` saw the same split between the sources and failed (`results/eq_composite/RESULT.md`). Quality is a hypothesis for new data, not a finding.

**3. Access from Germany removes several ideas.**
- **US funds:** EU retail clients generally cannot buy US-listed ETFs, because the required information document is missing. Closed-end funds probably fall under the same rule (not confirmed). This also affects the desk's **existing ETF books** if they ever go live.
- **Futures:** since January 2023, brokers may sell futures to German retail clients only if further payment obligations are excluded, or for hedging.
- **Crypto:** Alpaca offers no crypto shorting or margin, so carry needs a second venue. ESMA said in February 2026 that perpetuals probably fall under the CFD rules.
- **Prediction markets:** the German regulator says these bets cannot be licensed and taking part is prohibited.
- We could not confirm that Alpaca opens live accounts for German residents.

**4. Base rates are poor.**
- 65% of 452 anomalies fail the usual hurdle and 82% fail a stricter one (Hou, Xue, Zhang 2020). Jensen, Kelly, Pedersen (2023) are more positive: about 82% replicate, before costs.
- Returns fall 26% out of sample and 58% after publication (McLean, Pontiff 2016).
- After costs, few signals with more than 50% monthly turnover survive (Novy-Marx, Velikov 2016). The average anomaly keeps about 4 basis points a month (Chen, Velikov 2023).
- Using the Chen-Zimmermann signals, the median outside micro-caps after 2005 is 7 basis points a month before costs (Chen, Welch 2026).

**What this means for the desk:** if 15% of ideas are real and 20 years of data are available, one true pass needs about **25 ideas at a true Sharpe of 0.3**, or 11 at 0.5 (`scan.py`; assumed inputs, t-test only). The desk's bar has more gates, so the real number is higher. Zero of 13 is what one should expect.
At a Sharpe of 0.3, about a third of the passes on that test would be false.

## Verdict

**Fund next**
1. **Small-cap quality on survivorship-free data:** the data purchase repairs the desk's largest known bias and also serves insider and earnings tests.
2. **Futures trend plus carry, long and short:** the most independent return source. Expect a diversifier: the desk's related futures checks gave 0.41 and 0.38, the second only 0.15 at double cost.
3. **Closed-end fund discounts, data probe only:** the best capacity-limited case, but it stops if no history with dead funds exists.

**Do not fund**
1. **Prediction markets:** not legally open to a German resident.
2. **Index-change and ETF-flow trades:** the effect has shrunk to almost nothing or needs intraday speed.
3. **Large-cap earnings drift and analyst revisions:** faded since the 2000s, and estimate history is probably above the budget (price not checked).

Crypto carry goes on a watch list: look again if the basis stays well above the T-bill.

## Recommended next steps
Effort figures are rough judgements in working days.

| Rank | Step | Effort | Data cost |
|---|---|---|---|
| 1 | Decide which markets the owner could trade live, before more ETF research | 1 | none |
| 2 | Sharadar bundle: check delisted coverage, then pre-register small-cap quality | 10 to 15 | 69 USD a month |
| 3 | Pre-register futures trend plus carry; find data after March 2024 | 10 to 15 | free to 2024-03, then price not checked |
| 4 | Closed-end fund data probe with a stop rule | 2 to 3 | free |

**Files:** `chart_scan.csv` (scores), `chart_factor_themes.csv` (JKP themes), `chart_osap_categories.csv` (OSAP deciles by data type), `figures.json`.
