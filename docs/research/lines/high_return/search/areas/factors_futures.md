# Area factors_futures: factor momentum and timing, trend and carry across futures

State: 27 Dec 2026, first agent. Everything is **screened, in-sample**, on data cut at 2021-12-31. No locked period was
read. Code, the variant list fixed beforehand (`plan.yaml`) and 182 looks (`trials.csv`):
`scripts/research/search/factors_futures/`. **No candidate**: what screens well cannot be held by the owner.

## All ideas

| Id | Idea | Status | Headline (to 2021) |
|---|---|---|---|
| `ff_t2` | Time-series carry on 52 futures | **interesting, not executable** | 2009-21: 8.0% a year over T-bills at 10% volatility, Sharpe 0.81 (long everything 0.26), loss -16%; 1980-2008 0.76, -44% |
| `ff_f5` | What is left of anomalies after publication (a measurement) | **done, use it** | long-short 8.3% a year in sample, 3.7% after (44%); long leg over the market 5.7% to 1.5% (26%) |
| `ff_t1` | Trend on 52 futures | interesting as insurance, not a return source | 2009-21 Sharpe 0.59 monthly (0.34 without 2014), 0.31 weekly, 0.50 weekly long or out |
| `ff_t3` | Trend book as the calm half | interesting, does not beat the existing half | book 12.9% a year, loss -19%, against 14.5%, -19% |
| `ff_f4a` | Volatility-managed factors (Moreira and Muir) | interesting on paper, not holdable | 13 themes, 1964-2021: Sharpe 2.27 against 1.31 at the same volatility, gross long-short |
| `ff_f2` | Factor momentum in 22 countries | V1, V2 dropped; V3 (1 month) a curiosity | V3 1991-2021: alpha 1.4% a year (t 3.1) at 1.6% volatility, gross long-short |
| `ff_f1` | Factor momentum, 13 US themes | dropped | Sharpe 0.35 to 0.67 against 1.31 for holding all themes (1964-2021) |
| `ff_f3a` | Factor momentum long-only, on the long legs | dropped | against holding all long legs: -0.4 to +0.3 points a year |
| `ff_f3b` | Factor momentum with factor funds | dropped | 2014-21: 12.7% to 13.4% a year, equal funds 13.8%, SPY 15.0% |
| `ff_f4b` | Factor timing by value spread, 5-year reversal, own trend | dropped | HML by its spread: Sharpe 0.23 against 0.33; themes long or out: no alpha (t -0.1, 1.3) |

## What I learned (read this first)

1. **Factor momentum does not survive translation.** In this data it loses to holding all factors, and long-only it
   adds nothing over holding all long legs.
2. **Published stock anomalies are a small thing for a long-only account.** After publication the long leg of the
   value-weighted deciles earned -0.2% a year against the market (176 predictors). Profitability held up best; value
   partly; accounting, momentum, investment, frictions and reversal lost most of it.
3. **Time-series carry is the one new result**, and it needs a futures account and capital the owner does not have
   (`lines/futures_trend_carry/EVIDENCE.md`: about USD 200,000 for one sleeve). Commodity carry is flat after 2009;
   the money came from equity indices and bonds, which had a long bull market.
4. **Funds do not deliver the backtest.** AQMIX has 0.74 monthly correlation with my trend book and a Sharpe of 0.03
   against 0.34 on the same months.
5. 2014 is a third to a half of the trend result since 2009.

## The data sets (step 1)

| Set | What it is | From | Frequency | Terms |
|---|---|---|---|---|
| `ext/french` (443 tables) | US and regional factors and sorts | 1926 (regions 1990) | daily and monthly | no redistribution |
| `ext/osap` | 212 published predictors as original-paper, decile and filtered portfolios; publication and sample years | 1926, to 2025-12 | monthly; some daily | CC BY 4.0 |
| `ext/jkp` | 153 factors and 13 themes by country and region, tercile portfolios (US), in USD over T-bills | 1926 US, about 1986 elsewhere, to 2025-12 | daily and monthly | CC BY-NC (non-commercial) |
| `ext/aqr` | trend, value and momentum, quality, low-beta series | 1877 to 1985 by file | monthly; some daily | proprietary, local use only |
| `ext/futures_proxies` | **real futures by contract** (pysystemtrade: 252 markets, held, carry and next contract), EIA energy, CFTC positions, Yahoo `=F` | 1969 to 2024-03 | daily samples | price rights unclear, private only |
| `ext/futures_ext` | 40 markets of the same form to 2025-09; 395 dated Yahoo contracts (snapshot, expired ones missing) | 1975 | daily | no licence |

The "proxies" are not funds or spot indices: they are contract prices. Returns are taken within one contract, rolls
explicit (`loaders_xasset.roll_safe_returns`). **Carry can be computed** (held against carry contract, annualised by the
months between them). Yahoo `=F` is unfit for returns (splices). Limits: today's liquid markets only; last intraday
sample, not settlement.

## Entries

### ff_t2: time-series carry on futures            status: interesting, not proven, not executable
- Group:        carry
- Thesis:       long a market while its futures curve pays the holder, short while it charges.
- Edge:         paid by hedgers and by those who need the asset now; loses when carry positions unwind together.
- Evidence:     Koijen, Moskowitz, Pedersen, Vrugt (2018), from memory. Desk: `xs_premia` and `x_futures_premia_check`
  tested the cross-sectional form (faded, as V2 here); `EA20` commodity carry dropped.
- Instruments:  futures long and short, monthly. No broker route today (Alpaca has none); about USD 200,000.
- Data:         `futures_proxies`, 52 markets in six classes with equal risk, inverse volatility, 10% target, lag 1.
  Costs a side: 2 bp financial, 5 metals and energy, 8 farm (**assumed**; `cost_check` has no futures), rolls charged.
- Screen:       returns over T-bills; comparison is long every market at the same risk weights.

  | Variant | 1980-2008: a year, SR, loss | 2009-21 | 2013-21 SR | SR 2009-21 at double cost | Alpha 2009-21 (t) |
  |---|---|---|---|---|---|
  | V1 sign of the 63-day carry, month end | 7.4%, 0.76, -44% | 8.0%, 0.81, -16% | 0.97 | 0.61 | 9.1% (3.5) |
  | V2 top against bottom third in each class | 4.5%, 0.49, -46% | -0.3%, 0.02, -37% | -0.27 | -0.22 | -1.3% (-0.7) |
  | V3 half V1, half weekly trend | 13.4%, 1.25, -15% | 8.1%, 0.79, -21% | 0.92 | 0.51 | 9.2% (2.9) |
  | long every market | 5.5%, 0.58, -56% | 2.2%, 0.26, -47% | -0.08 | | |

  V1: cost 1.55% a year, gross exposure 3.8 times. Without 2014: 0.63; 2015-21: 0.54. Filled one day earlier: 0.78.
  By class 2009-21 (SR, 1980-2008 in brackets): equity 0.84 (-0.04), bonds 0.64 (0.49), currencies 0.26 (0.68), metals
  -0.06, energy -0.03, farm 0.10. Correlation with trend V1 0.26. Truncation test of the signals: no look-ahead.
- Reading:      a known premium; since 2009 mostly long bonds and, with rates near zero, long equity indices.
- Verdict:      **interesting, not proven**: positive in both halves, but the class that paid changed, and he cannot trade it.
- Next step:    only if futures become possible: pre-register V1 on 2022 to 2024-03 (one question: Sharpe above zero
  there); too short to settle it. Seasonal adjustment of commodity carry was not tried.

### ff_t1: trend on futures            status: interesting as insurance
- Group:        trend
- Thesis / edge: Moskowitz, Ooi, Pedersen (2012): a market's own past year predicts its sign; hedgers and slow money pay.
- Evidence:     desk `line_futures_trend_carry` (published Sharpe 0.13 for 2009-2022, 43 markets), `xa_trend` (funds).
- Instruments:  futures; or a managed-futures fund (UCITS DBMF sibling on Xetra or Euronext, DBMF at Alpaca).
- Screen:       as above, 10% volatility.

  | Variant | 1980-2008: SR, loss | 2009-21: a year, SR, loss | 2013-21 SR | Double cost | Without 2014 | Cost a year |
  |---|---|---|---|---|---|---|
  | V1 12 months, month end | 1.18, -20% | 5.7%, 0.59, -21% | 0.80 | 0.44 | 0.34 | 1.25% |
  | V2 1, 3, 12 months, weekly | 1.23, -14% | 2.8%, 0.31, -35% | 0.41 | 0.06 | 0.10 | 2.33% |
  | V3 as V2, long or out | 1.18, -27% | 4.8%, 0.50, -20% | 0.43 | 0.29 | - | 1.76% |

  V2 by class 2009-21: bonds 0.43, energy 0.47, equity 0.16, currencies -0.10, metals -0.16, farm -0.01 (all 0.39 to
  0.86 before). AQR's published series has Sharpe 0.23 on 2009-21 (V1 correlates 0.86 with it): **my market list is
  today's liquid one and flatters; take the lower figure.**
  Funds, over T-bills to 2021: AQMIX (2010) -0.2% a year, loss -31%; RYMTX (2007) -1.1%, -37%; WTMF (2011) -1.8%, -35%;
  FMF (2013) -0.8%, -26%; DBMF (2019-05) +8.0%, -11%. Monthly correlation with V2: 0.36 to 0.74.
- Reading:      the published trend premium, much smaller since 2009; **weekly decisions are worse than monthly here**.
- Verdict:      interesting as insurance (positive in the worst stock months), no return case.
- Next step:    none for an own book; a fund is the only route.

### Which of the 52 markets has a fund he could hold (from memory, not checked with a broker)
Equity indices and government bonds: UCITS ETFs, long only. Gold, silver, platinum,
palladium, copper, oil, gas, farm goods: ETCs, long only, with the roll inside. Currencies: few ETCs. The short side and
the sizing of a trend book have no fund equivalent except a managed-futures fund as a whole.

### ff_t3: the trend book as the calm half            status: interesting, not better
Half the money in the draft's filtered momentum book, half in the calm half, reset monthly, March 2008 to 2021, total
returns (T-bills added to the futures book). Variants fixed beforehand: the weekly trend book, half and half, AQMIX.

| Calm half | Book: a year, vol, SR, loss | Correlation with SPY | Mean of the book in SPY's 17 worst months | 2008-03 to 2009-03 | 2018-Q4 | 2020 Feb-Mar |
|---|---|---|---|---|---|---|
| existing (`ev20`, `ev25`, `in42`) | 14.5%, 13.8%, 1.01, -19% | 0.69 | -4.0% | -10% | -14% | -17% |
| V1 weekly trend | 12.9%, 13.6%, 0.93, -19% | 0.49 | -2.3% | -1% | -13% | -5% |
| V2 half existing, half trend | 13.8%, 13.3%, 1.00, -19% | 0.61 | -3.2% | -6% | -14% | -11% |
| V3 AQMIX (from 2010-02; existing on the same days 15.7%, 1.11, -19%) | 11.9%, 13.9%, 0.85, -19% | 0.62 | -4.3% | - | -16% | -12% |
| T-bills | 10.9%, 12.4%, 0.86, -18% | 0.65 | -3.5% | -7% | -13% | -14% |
| IEF | 13.0%, 11.9%, 1.04, -15% | 0.57 | -2.6% | -4% | -12% | -11% |
| SPY itself | | 1 | -8.3% | -48% | -19% | -34% |

The trend half alone: 3.8% a year, loss -33%, correlation with SPY -0.14; +14%, +1% and +20% in the three episodes (the
existing half -5%, -1%, -5%). **It protects better and earns less; plain Treasuries did as well.**
Added after the first look (not choices): the calm half as carry V1 gives 16.2%, SR 1.13, loss -15%; trend and carry
16.0%, 1.11, -16%; monthly trend 13.9%, 0.96, -19%.

### ff_f5: decay after publication (measurement)            status: done
OSAP, predictors only, at least 5 years in sample and 3 after publication, to 2021; means across predictors, a year.
"Left" = after publication as a share of in sample. Full table: `decay.csv`.

| Portfolios | n | Long-short: in sample, after, left | 2005-21 | Long leg less market: in, after, left | 2005-21 |
|---|---|---|---|---|---|
| as published | 205 | 8.3%, 3.7%, 44% | 3.4% | 5.7%, 1.5%, 26% | 0.5% |
| value-weighted deciles | 176 | 6.5%, 2.0%, 31% | 1.9% | 2.8%, -0.2%, none | -0.4% |
| without small caps (NYSE 20th percentile) | 203 | 6.1%, 2.6%, 42% | 2.1% | 3.9%, 0.8%, 21% | 0.3% |
| price above 5 dollars | 206 | 6.8%, 2.4%, 36% | 2.1% | 4.3%, -0.1%, none | -0.6% |

Long-short left, as published / value-weighted deciles: profitability 80% / 103% (10 signals), value 60% / 27%, investment
and issuance 45% / 9%, momentum 32% / 31%, accounting 30% / 56%, frictions and risk 28% / 17%, reversal 58% / none.
Gross of costs, so the long leg carries **nothing after costs in liquid names**. McLean and Pontiff (2016, from memory)
report a fall of 58% after publication; this copy says 56% to 69%. Not new for 2005-on (`x_published_single_signals`);
new is the split by publication date and family.

### ff_f4a: volatility-managed factors            status: interesting on paper
- Screen: 13 US themes (JKP, capped value weights), each scaled monthly by the last 21 days, same volatility as
  unmanaged, lag 1, gross. V1 1/variance: 1964-2021 SR 2.27 against 1.31, alpha 4.4% (t 6.8); 1928-63 1.71 against 0.64;
  2016-21 0.83 against 0.34; better in 11 of 13 themes. V2 1/volatility: 2.22, 12 of 13. V3 capped: 2.34, 11 of 13.
  Momentum theme 2005-21: 0.56 against 0.11; value: -0.17 against 0.06.
- Reading: large, but these are long-short books of hundreds of stocks, rescaled with high turnover (not costed); part
  may be slow prices of small stocks. Published replications find the gain does not survive costs or real time (Barroso
  and Detzel 2021; Cederburg and others 2020; from memory). Long-only with a cash account the desk found nothing
  (`pf_vol_size`, `pf_lt03`).
- Verdict: no vehicle for him; **not a candidate**.

### ff_f2: factor momentum in 22 developed countries            status: V3 a curiosity
Long-short themes in each country, averaged; against always long at the same volatility, 1991-2021, gross.
V1 (12 months) SR 0.68 against 0.93; V2 (cross-section) 0.56; better Sharpe in 2 and 1 of 22 countries. V3 (1 month,
Gupta and Kelly): 0.76 against 0.86, but beta 0.00 and alpha 1.4% (t 3.1; 2016-21 0.5%, t 0.9). Not holdable.

### ff_f1: factor momentum, US themes            status: dropped
1964-2021, gross, at the volatility of holding all themes: V1 SR 0.64, V2 0.35, V3 0.67, against 1.31; alpha t 1.3,
0.7, 2.2. After publication (2019-21) 0.18 to 0.36 against 0.01: three years, no weight. Before the papers' samples
(1928-63): level or below. Momentum across factors adds little to owning them.

### ff_f3a, ff_f3b: factor momentum one can hold            status: dropped
- Long legs (JKP top terciles, 153 factors in 7 published groups, daily, month end, 10 bp a side, 1964-2021): V1 13.8%,
  V2 14.2%, V3 13.3% a year; **all long legs held equally 13.9%**; market 11.5%. The 2.6-point margin over the market is
  holding many factor tilts and small names (1.4 points from 2005), gross of the trading inside the legs, not timing.
- Funds (MTUM, VLUE, QUAL, USMV, IJR, May 2014-2021, 5 bp): 12.8%, 12.7%, 13.4% a year; equal mix 13.8%; SPY 15.0%.
  Eight years. A German account would need UCITS counterparts (not checked).

### ff_f4b: factor timing by cheapness or own trend            status: dropped
V1 HML weighted by its book-to-market spread (French, one month skipped): 1964-2021 SR 0.23 against 0.33, alpha -0.3%.
V2 themes while their 5-year return is below its average: alpha -0.1% (t -0.1). V3 themes while their past year is up:
alpha 0.6% (t 1.3), 2016-21 0.1%. Only HML has a true spread in the store.
