---
id: tech_momentum
title: Technical momentum on three time frames, large US stocks, long or cash
team: technical team
published_evidence:
  - "Jegadeesh, Titman 1993, JF; Asness, Frazzini, Israel, Moskowitz 2014, Fact, fiction and momentum investing, JPM"
  - "Avramov, Kaplanski, Subrahmanyam 2021, Moving average distance as a predictor of equity returns, Review of Financial Economics"
  - "Cai, Li, Keasey 2026, Trended momentum, JFQA"
  - "Against: Sullivan, Timmermann, White 1999, JF; Bajgrowicz, Scaillet 2012, JFE"
role: alpha
universe: S&P 500 members as of each date, raw close above 5 USD, 60-session median traded dollar volume above 20M USD, at least 273 closes
dataset: data/store daily stocks and meta/sp500_membership.csv
dev_start: 2005-01-03
dev_end: 2018-12-31
locked_start: 2019-01-02
locked_end: 2026-12-11
replication:
  - name: large_stocks_five_countries
    dataset: "ext/intl_stocks, members as of each date of FTSE 100, DAX, CAC 40, Nikkei 225, S&P/TSX 60, daily bars"
    start: 2009-01-05
    end: 2026-12-18
    reason: single stocks outside the US were never loaded in this project
    costs: text
    cash: text
benchmark: SPY, and the equal weight of all eligible stocks
factors: [mkt_rf, smb, hml, rmw, cma, mom]
headline: grid_average
grid: {speed: [wide, slow], n: [20, 40], rank: [momentum, momentum_quality]}
costs: {bps: 5, borrow_bps: 50, financing_spread: 0.025}
cash: tbill
sizing: n equal slots, empty slots in T-bills, no leverage, no risk layer (that is tested in risk_layer)
falsified_if:
  - net excess Sharpe not above plain 12-1 momentum with the same number of names, in development and in the foreign set (both needed)
  - net excess Sharpe not above the index with a 10-month average filter, in development and in the foreign set (both needed)
  - foreign set, return above the equal weight of the same stocks at the same exposure is not positive
---
# tech_momentum

**Prior.** Net excess Sharpe 0.45 (0.20 to 0.70); measured figures will look about 0.1 better because failed companies are missing. Alpha against SPY about 0 to +1% a year. **Largest loss about -30% (-20 to -42) where the equal weight lost about 55%.**
Probability: above plain momentum in development 0.55, in both sets 0.35; above the filtered index in both sets 0.30; no falsifier met 0.20; alpha t of 2 or more 0.05; **Tier A 0.02, Tier B 0.08.** The likely outcome is a calmer momentum book, not a better one.

**What is new.** Three time frames that really differ (measured, `../EVIDENCE.md` section D), a brake on stretched purchases, path quality among winners, and a sale when the middle trend turns. No published test of such an alignment rule was found, so nobody knows. The parts have weak to fair support.

**Not blind.** `mom_div` read momentum on the same stocks for 2005 to 2026 (Sharpe 0.50 and 0.37, SPY 0.55 and 0.39), several studies read the years from 2022, two failed swing studies used daily triggers on the same names. The locked period is a check. **The weight lies on the foreign set.** Even there the published
size and momentum portfolios of Europe, Japan and Asia Pacific were read (big winners after 2010: -0.55% a year after costs), but no single stock.

**Why US stocks are the headline and not ETFs.** The owner asks for stocks; path quality and ranking need many names (about 350 eligible, 40 ETFs give 5 candidates a week); ETF trend was tested three times here (`xa_trend`, `dual_momentum_etf`, `mom_rot_sectors`). Price of this choice: missing failed companies before 2019. That bias
is shared by the benchmarks "equal weight" and "plain momentum", which is why the falsifiers use the second and criterion 3 the first. The ETF version runs as a registered extra and can never rescue the headline.

## Exact rule

**Calendar.** Week = Monday to Friday. Fill day F = first NYSE session of a week (planned calendar). All signals use data through F-1, the last session of the week before. The weights row is dated F-1, `lag=1`.
A *weekly close* is the last close of a completed week, a *monthly close* the last close of a calendar month whose last planned session is on or before F-1. An unfinished week or month is never used.

**Prices.** Total-return adjusted open, high, low, close with the verified corrections of C5.1; bad price ranges out; dollar volume as traded (C11). P(k) = adjusted close k sessions before F-1; P(0) = close of F-1. Every window counts the stock's own rows that have a close (rows without one are taken out first); it needs a close at F-1. Weekly and monthly closes: `scripts/tech/measures.py`, `completed_closes` with the planned exchange calendar.

**Indicators.** EMA(n) = recursion with weight 2/(n+1), started at the first close in the store (`ewm(span=n, adjust=False)`), valid from n values on.

| Name | Formula | `speed: wide` | `speed: slow` |
|---|---|---|---|
| M, slow trend | last monthly close > mean of the last m monthly closes, that one included | m = 10 | m = 12 |
| W, middle trend | EMA(a) > EMA(b) of weekly closes | 4, 13 | 5, 15 |
| D, short trend | EMA(p) > EMA(q) of daily closes | 5, 20 | 10, 20 |
| R, momentum | P(21) / P(252) - 1; percentile = average rank / number of eligible stocks | same | same |
| Q, path quality | R squared of the straight line through ln P over the 231 closes P(251) to P(21), times the sign of the slope | same | same |
| E, stretch | (P(0) - mean of the last 50 closes) / (A x P(0)), A = mean over 20 sessions of true range / previous close. In code: `risk_metrics.distance_to_ma_atr(close, atr_pct(high, low, close, 20), 50)` | same | same |

**Rank score.** Among eligible stocks with an R percentile of at least 2/3 ("top third"): `momentum`: R percentile. `momentum_quality`: mean of the percentile ranks of R and of Q inside the top third. Ties by ticker.

**Every fill day, in this order**
1. **Sell** a held stock if one of these holds: M is off; W is off; R percentile below 0.50; no longer eligible.
2. **Buy** into free slots, best score first, stocks that are not held and have M, W and D on, are in the top third, and have E of at most 3.5.
3. **Size.** n slots of 1/n. A purchase gets 1/n. A held position is reset to 1/n only if its drifted weight is more than 25% (of 1/n) away from it. If the row would add up to more than 1, the new purchases are scaled down together. Empty slots stay in T-bills. No row on a fill day without an order.

So a stock is bought when all three trends agree and it is not stretched, and it is kept through short setbacks until the middle or slow trend turns or it falls out of the stronger half. The day trend only times purchases: as an exit it would switch about 11 times a year per stock.
Drift for the band as in the conventions of the README (costs ignored, C4.2). Missing prices `hold`; delisting -30%, 0% beside it. First orders on 3 January 2005. The locked run is the same run continued, counted from 2 January 2019. Eight cells as equal sub-accounts; the average is the headline.

**Where the numbers come from.** Bar lengths: from the correlation table (no returns), everything textbook-near. Top third and stronger half: round numbers, a wide gap keeps turnover low (Novy-Marx, Velikov). 3.5: blocks about the upper quarter of otherwise eligible weeks. n = 20 and 40: `mom_div` used 30 to 100, the live book 5.
Expected from counts: slots 97% full, 80% in 2008 and 2009; about 3 purchases per slot and year, 10 to 14 weeks held, cost about 0.35% a year.

## Benchmarks

| | Rule | Cost |
|---|---|---|
| B1 | SPY, total return | 0 |
| B2 | equal weight of all eligible stocks, reset on the same fill days, lag 1 | 0 |
| B3 | plain momentum: first fill day of each month, the n best by R, equal weight, no trend rule, mean of n = 20 and 40 | 5 bp |
| B4 | SPY if its last monthly close is above the mean of its last 10, else T-bills; changes on the first fill day after a month is complete | 2 bp |
| B5 | B2 held at the strategy's gross exposure of the same day, rest in T-bills: "same calm without choosing stocks" | 0 |

Criterion 3: lower alpha t of B1 and B2 (as C5.4). Falsifiers use point values, intervals beside them. B5, alpha against B3, and six factors are reported.

## Replication, exact

Rule, grid and weekly timing unchanged, on each country's own sessions, prices in local currency. Universe per country: index members as of F-1 with a price; no price or money filter, at most 10% of the last 60 sessions with zero volume, 273 closes. Ranks inside each country. A hole of more than 20 sessions in a series (excluded range, new share after insolvency) starts a new series: indicators never look across it, 273 closes are needed again, and a position held into it is closed at the last price before it, return 0. n per country = n/5 (4 and 8). Each country is one fifth, reset on
the first fill day of each quarter. Weeks and months are finished by the country's own exchange calendar, taken from the dataset. DAX and CAC have about 9 names in the top third, so slots stay empty there: that is the rule. Costs 10 bp a side. Cash: call money rate of the country (FRED `IRSTCI01` GB, DE for Germany and France, JP, CA) with the loader's publication lag. Statistics on the pooled daily excess return; a closed market returns 0.
B3 and B5 as above per country; B4 = the country's equal-weight basket above or below its own 10-month average.
- *Counts for criterion 6 only if both have t of at least 1.5:* the net excess return, and the net return minus B5. A long-only book of survivors would pass the first alone.
- Shown: each country, 2009 to 2017 and 2018 to 2026, with UK stamp duty and the French transaction tax on purchases (rates and dates in the data sheet `intl_stocks.md`, from official pages).
- **Bias, named.** Yahoo has no delisted company: 79%, 84% and 91% of members priced at the end of 2008, 2013 and 2018 (UK worst: 62%, 66%, 80%). Levels are too high. Against the equal weight of the same stocks most of it cancels. Membership of the FTSE is stale in 2014 and 2015, Nikkei and TSX come from page histories.
- The dataset was built and checked **before** the freeze, with its list of excluded series; no strategy or average return was computed (`docs/research/next-level/data/intl_stocks.md`).

## Registered extras: what does each part add?

Four cells each (`speed: wide`, both n, both ranks) unless said, compared with the same four cells of the grid; a part that is "off" counts as always fulfilled, everything else (limit on E included) stays; same costs; development by the developer, locked and foreign once by the reader. Never headline, all count as trials.

| | Change | Question |
|---|---|---|
| X1 | W and D off, only M | is one slow trend enough? |
| X2 | D off | does the day trigger help the purchase? |
| X3 | M, W and D off, only ranks | what does trend add to momentum? |
| X4 | no limit on E | does waiting help? |
| X5 | mean of the four `momentum_quality` cells against the four `momentum` cells (from the grid) | does path quality help? |
| X6 | textbook bars: month 10, week 10/30, day 20/50 | does separating the horizons matter? |
| X7 | the owner's example alone: buy when day EMA 20 is above EMA 50, sell when below; ranks by R; no M, W, E | is a single crossing enough? |
| X8 | also sell when E is above 6 (exhaustion exit) | does selling into strength pay? Expected: no |
| X9 | purchase needs 5 to 63-session volume of at least 1 (`risk_metrics.relative_volume`, as-traded share volume corrected for splits only) | does volume confirm? Expected: no |
| X11 | fill on the second, third, fourth, fifth session of the week, week bars unchanged | luck of the weekday |
| X12 | **ETF version:** SPY IWM QQQ EFA EEM EWJ EWG EWU EWZ EWC EWA EWH EWY EWT EWW XLK XLF XLE XLV XLY XLP XLI XLU XLB VNQ IEI IEF TLT TIP LQD HYG EMB GLD SLV DBC DBB DBA USO UUP FXE; n = 6 and 12; R divided by the 252-session volatility, because bonds and shares are ranked together; all eight cells; from January 2007; 2 bp for SPY IWM QQQ TLT GLD, else 5 | does it work without missing failures? |
| X13 | lag 0, labelled upper bound | cost of the day's delay |

**The time-frame claim** ("three horizons are better than one") may only be made if the headline beats X1 in development **and** in the foreign set. Otherwise the result says that the slow trend did the work, whatever the tier.

## Reading of the outcome

**The result starts with plain answers to the owner's questions** (ruling of the main session): does lining up three time frames add anything over one slow trend (headline against X1)? Does a moving-average crossing alone work (X7 against B2, B3 and B4)? The third, whether cutting losses sooner pays, is answered in `risk_layer`.

- Falsifiers strictly, both sets, C16 applies: any one met is Tier C.
- Criterion 8 on the average book of the eight cells at 100,000 USD in whole shares, the n = 20 cells beside it. Order count per week shown.
- If it only lowers risk against B3 with a paired interval above zero, it is reported as a risk finding next to the tier (C22), with the share of B3 plus T-bills that would have been as calm.
- **Power.** Fourteen years detect a Sharpe of about 0.75; the difference to B3 (correlation about 0.85) about 0.4. True gains of 0.05 to 0.1 stay invisible.
- **Correlation prior.** SPY 0.8, `mom_div` 0.9, five-name book 0.7, index reversal 0.2.

## For the developer

Code `scripts/tech/tests_tech_momentum/`, parameters in `config/research/tech_momentum.yaml`, bench `scripts/nl/bench` (engine lag 1, guard, probes), stock panel of `scripts/nl/tests_mom_div/stockpanel.py` extended by adjusted high and low. Look-ahead probe before any figure, plus unit tests: an unfinished week or month
changes nothing; scrambling data after F-1 changes nothing; holiday weeks (F on Tuesday, week of Good Friday); a hand-made path that must be bought, held through a D switch, and sold on a W switch. Metrics from `quantdesk/risk_metrics.py` where the table names them.

## Rulings of the main session (22 Dec 2026, 12:02, before any run)

- Development to 2018, locked from 2019; benchmarks and falsifiers as above; ADX extra dropped, the numbering of the others stays; taxes beside the foreign result, not in it.
- Second Benjamini-Hochberg table for `tech_momentum`, `risk_layer` and `pairs_vecm`, with the joint figure for all 16 beside it.
- `quantdesk/risk_metrics.py` is pinned by hash in `scripts/tech/tests/test_measures.py`; a later change of that file is ruled on before it is used.
- Developer, re-implementer and reader are three agents; re-implementation before the read; one reader does all locked and foreign reads of both candidates. PROTOCOL.md with amendments A1 to A11 applies.
