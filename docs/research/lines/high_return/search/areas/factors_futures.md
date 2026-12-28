# Area factors_futures: factor momentum and timing, trend and carry across futures

State: 27 Dec 2026, first agent. Everything is **screened, in-sample**, on data cut at 2021-12-31. No locked period was
read. Code, the variant list fixed beforehand (`plan.yaml`) and 182 looks (`trials.csv`):
`scripts/research/search/factors_futures/`. **No candidate**: what screens well cannot be held by the owner.
A second pass (same day, 231 more looks, at the end of this file) asked whether a private account can hold it: **no**.

## All ideas

| Id | Idea | Status | Headline (to 2021) |
|---|---|---|---|
| `ff_t4` | Carry and trend in small contracts, 25,000 to 100,000 dollars | **dropped** as a book for him | 2009-21 Sharpe 0.30, 0.39, 0.73 at 25, 50, 100 thousand against 0.92 on 52 markets; nothing earned in 2016-21 |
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

## Second pass: a futures book a private investor can run

27 Dec 2026. Plan fixed before any figure: `p2_plan.yaml`. Code `p2_*.py`, tables `p2_small.csv`, `p2_contracts.csv`, `p2_calm.csv`.
Data: only `futures_proxies` (its sheet: repository GPL-3.0, rights to the prices unclear, private research only). `futures_ext` was not opened (no
licence). Cut at 2021-12-31. All returns are over T-bills unless said otherwise. The first pass's carry series was rebuilt exactly before use.

**In short.** Since 2009 the carry result is mostly the rise of stocks and bonds, held because short rates were zero. Simply holding both did better.
The 23 markets with small contracts keep about three quarters of the Sharpe ratio, and whole contracts take most of the rest below 100,000
dollars. As a calm half it did no better than 10-year Treasuries. **Dropped as a book for the owner.**

### 1. What is left of the carry result

**Where it comes from** (net contribution a year to the 52-market book at 10% volatility):

| Class | 1980-2008 | 2009-2021 | of which long, short | Long all the class at the same size, 2009-21 | Positions long: before 2009, since |
|---|---|---|---|---|---|
| equity indices | -0.2% | **4.5%** | 4.8%, -0.3% | 5.2% | 18%, **89%** |
| bonds | 2.4% | **2.9%** | 3.8%, -0.9% | 4.9% | 79%, 82% |
| currencies | 2.3% | 1.0% | -0.6%, 1.7% | -2.4% | 57%, 50% |
| metals | 1.6% | -0.4% | 0.5%, -0.9% | 1.2% | 21%, 14% |
| energy | 1.4% | -0.1% | -0.9%, 0.8% | -1.8% | 49%, 37% |
| farm goods | 0.2% | 0.3% | 0.9%, -0.6% | 1.3% | 32%, 33% |

- **Stocks and bonds gave 7.4 of 8.2 points since 2009.** Long stocks and bonds without any signal: Sharpe **1.36** (14.7% a year at the same volatility).
  Carry on the same 20 markets: 1.27. Carry on everything else: **0.15** (0.75 before 2009). The fair comparison is therefore 0.81 against 1.36;
  the first pass's "long everything 0.26" was an easy one, because commodities and currencies fell.
- **Why stocks were held:** the carry of a stock index is its dividend yield less the short rate. With bills near zero it was positive almost everywhere.
  From 1980 to 2008 the same rule was short stocks four fifths of the time and earned nothing on them. In the 28 years with bills above 2% the
  book made 6.6% a year (stocks -0.4%), in the 14 years below 12.4% (stocks 4.8%).
- **Neutral within each class** (first pass's V2, best against worst third) carry made -0.3% a year after costs since 2009. Splitting V1 instead, the
  common direction of each class gave 6.5 of its 10.3 points gross and the choice within classes 3.8 (stocks -0.2, bonds 0.5, the other four 0.5 to 1.0
  each). So a small choice effect may exist before costs, but the tradable neutral form did not collect it.
- Of 10.2 points gross since 2009, 7.2 are the average position of each market held throughout (known only afterwards), 3.1 are timing. Before 2009: 2.3
  and 6.8. Alpha over long-stock and long-bond baskets since 2009: 4.0% a year, **t 1.6** (1980-2008: 5.2%, t 2.4).

**By decade** (Sharpe; long stocks and bonds in brackets): 1980s 0.44 (0.27), 1990s 0.73 (1.06), 2000-08 1.13 (0.72), 2009-12 0.44 (1.88), 2013-21 0.97 (1.17).

**The -44%:** from 10 July 1985 to 16 October 1987, level again in August 1992. Energy cost 29 points, 21 of them in heating oil, then
almost the only energy market in the set (short in autumn 1985, turned long just before the oil price collapsed in early 1986), stocks 12 (short in a bull market), metals 10. Only 23 to 27 markets existed. The second loss, -29% from June 2005
to February 2008, came from metals (-17) and farm goods (-11).

**The list of markets.** Sharpe of 300 random lists of 52 from 108 different markets, same number per class:

| | 1980-2008: own list, middle, 5 to 95% | 2009-2021: own list, middle, 5 to 95% |
|---|---|---|
| Carry | 0.76, 0.71, 0.50 to 0.91 | **0.81, 0.55, 0.31 to 0.87** |
| Trend, 12 months | 1.18, 1.11, 0.92 to 1.25 | 0.59, 0.85, 0.67 to 1.06 |

The first list beat 93% of random lists for carry: **0.55 is the fairer figure.** For trend it beat 2%, but the wide list holds thin markets (coal, steel, milk)
whose costs are understated here and whose prices may move late. All of them are markets that are alive today. AQR's own trend series shows 0.23.

**Costs.** The first pass assumed 2 basis points a side (financial), 5 (metals, energy), 8 (farm). The set also has a recorded half spread and commission per
market, from recent years: middle values 0.5 to 0.9 (financial), about 2 (metals, energy), 3.5 (farm). The entry for the Nordic index OMX is about 141
and looks like a unit error; it was left in. Two sides are charged at every roll.

| Carry, Sharpe | 1980-2008 | 2009-2021 |
|---|---|---|
| assumed, double | 0.76, 0.63 | 0.81, 0.61 |
| recorded, double | 0.82, 0.74 | 0.84, 0.65 |

Costs are not the problem of the 52-market book. For the decades before electronic trading both sets are too low.

**Looks.** The first pass logged 65 rows on futures, 21 of them on carry with three variants. Carry was the best of six futures rules.

**Published.** Koijen, Moskowitz, Pedersen, Vrugt, "Carry" (JFE 2018): accepted manuscript read from the public repository of Copenhagen Business School
([PDF](https://research-api.cbs.dk/ws/files/57294842/lasse_heje_pedersen_et_al_carry_acceptedmanuscript.pdf); data section, Tables 2, 6 and 9, Appendix D).
- Their **timing** form against zero, which is this rule: 0.93 for all classes, gross, 1972 to September 2012. Stocks 0.41, bonds 0.65, commodities 0.40, currencies
  0.78. It includes credit, Treasuries by maturity and options, which no futures book here has. They note that it is close to holding long in some classes.
- Their best-known figure (1.20) is the long-short form, the one that made nothing here after 2009.
- Their worst times: August 1972 to September 1975, March 1980 to June 1982, August 2008 to February 2009 (long-short form).
- **Most of this sample lies inside theirs**; 2013 to 2021 is outside. There this rule made 0.97 (alpha over stocks and bonds 6.2%, t 2.1; over all six
  class baskets 3.1%, t 1.5). So it did not die after the sample, but that is one stretch of zero rates.
- Baltas (2017), 52 futures, 1990 to January 2016: 0.79 to 1.04 gross (only a [summary](https://cxoadvisory.com/value-premium/carry-trade-across-futures-asset-classes) read).

### 2. What a small account can hold

**All contract facts are from memory: the owner must check the contract list of his broker.** Of the 52 markets 23 have a small or low-risk contract:

| Contract | Value at the end of 2021, dollars | Its usual swing in a year, dollars | Share of days held 2009-21 at 25, 50, 100 thousand |
|---|---|---|---|
| Micro S&P 500 (MES), 5 dollars a point | 23,800 | 2,900 | 2%, 26%, 68% |
| Micro Nasdaq-100 (MNQ), 2 dollars | 32,700 | 4,800 | 0, 0, 38% |
| Micro-DAX (FDXS), 1 euro | 18,100 | 2,900 | 0, 4%, 25% |
| 2-year and 5-year Treasury notes, full size | 218,100; 120,900 | up to 4,400; 3,100 | 0; 0; 17% and 26% |
| Micro Ultra 10-Year, Micro Ultra Bond (stand-ins: a tenth of the 10-year and long bond) | 13,000; 16,000 | 600; 1,300 | 50% and 4%; 57% and 41%; 76% and 56% |
| Micro currencies: M6A, MCD, MSF, M6E, M6B, MJY | 7,300 to 14,200 | 550 to 1,000 | 2 to 28%; 39 to 56%; 54 to 87% |
| Micro gold (10 ounces), silver (1,000 ounces), copper (2,500 pounds) | 18,300; 23,400; 11,200 | 2,500; 5,500; 2,300 | 0; 20%, 0, 32%; 40%, 22%, 50% |
| Micro crude oil (100 barrels), micro natural gas (1,000 MMBtu) | 7,500; 3,600 | 2,100; 1,200 | 25%, 65%; 58%, 78%; 80%, 87% |
| Micro corn, wheat, soybeans, meal, oil (**only since 2025**) | 3,000 to 6,700 | 600 to 1,200 | 4 to 49%; 51 to 79%; 65 to 88% |

- Small contracts that were not used: Micro Russell, Micro Dow, Micro Euro Stoxx (near copies, short files); Micro Bitcoin and Ether (files from 2017 and
  2021, no class of their own); micro yield contracts (no history in the set); micro gasoline and heating oil (thin).
- **Only a fund:** the other stock indices and government bonds (ETFs), platinum, palladium, Brent, gasoline, sugar, cotton, cocoa, coffee, cattle and hogs (ETCs); all
  long only, so the short half of the rule is missing. Some of the stock indices also have mini contracts. Peso, New Zealand dollar, krona and krone: neither.
- **The smallest sensible position is one contract.** One Nasdaq micro swings by about as much in a year (4,800 dollars) as the whole 50,000-dollar account is meant to (5,000).

**The unchanged rules in whole contracts.** Decided once a month, each contract worth what it was at the end of 2021 in every year, positions that round to zero are zero.
Costs: recorded half spread (twice that where only the big contract has one) plus commission. Three forms fixed beforehand.

| 2009-2021: a year, Sharpe, largest loss | Carry | Trend, 12 months | **Half and half** | Half and half, double cost |
|---|---|---|---|---|
| 52 markets, fractional | 8.0%, 0.81, -16% | 5.7%, 0.59, -21% | **9.4%, 0.92, -16%** | |
| 23 markets, fractional | 5.2%, 0.55, -24% | 4.3%, 0.46, -32% | **6.7%, 0.69, -23%** | |
| 100,000 dollars | 3.2%, 0.36, -29% | 4.5%, 0.50, -26% | **7.5%, 0.73, -19%** | 0.64 |
| 50,000 dollars | 4.2%, 0.46, -21% | 2.9%, 0.38, -25% | **3.5%, 0.39, -24%** | 0.30 |
| 25,000 dollars | 2.9%, 0.40, -19% | 0.8%, 0.18, -15% | **2.0%, 0.30, -26%** | 0.20 |

| Half and half, 2009-2021 | 25,000 | 50,000 | 100,000 |
|---|---|---|---|
| Markets held, of 23 | 3.6 | 9.2 | 13.4 |
| Tracking error against the fractional 23 (correlation) | 8.1% (0.63) | 5.6% (0.85) | 3.4% (0.95) |
| Margin: average, highest (**assumed** 5 daily swings) | 4%, 14% | 7%, 15% | 9%, 19% |
| Position changes, rolls a year | 19, 22 | 43, 50 | 65, 68 |
| Sharpe if the account is 80 to 120% of the size: lowest, middle, highest | 0.12, 0.35, 0.57 | 0.33, 0.42, 0.64 | 0.48, 0.73, 0.96 |
| Worst day, worst month, dollars | -900, -3,400 | -2,700, -5,800 | -4,400, -12,400 |
| 2016-2021, a year | -2.4% | -0.7% | +0.3% |
| Sharpe 1984-2008 (52 markets: 1.25) | 0.64 | 1.05 | 0.99 |

- **What is lost:** going from 52 to 23 markets costs about 0.23 of the Sharpe ratio (0.92 to 0.69). Rounding costs nothing on average at 100,000, about 0.27
  at 50,000 and 0.34 to 0.39 at 25,000. At 25,000 it is three or four random leftovers of the rule, not the rule.
- **Rounding is luck:** a 50,000-dollar account moved by a fifth gets anything from 0.33 to 0.64.
- **From 2016 to 2021 none of the three sizes earned anything worth naming**, nor did the fractional 23 markets (-0.9% a year); at 25 and 50 thousand the high of
  February 2016 was not reached again by the end of 2021. The 52 markets made 3.0% a year.
- The 23 are not an unlucky pick: 300 random lists of 23 from the 52 have a middle Sharpe of 0.61 for carry and 0.49 for trend.
- With the prices of the time instead of end-2021 values the small accounts look better (half and half 0.69, 0.62, 0.64), because old contracts were smaller. That is not
  today's problem. If contract values have risen since 2021, today's rounding is worse than shown.
- The half-and-half form uses monthly trend, which the first pass had already shown to be the better one: a small head start.
- A test with data cut at 2015-06-30 gave the same contracts before the cut: no look-ahead.

### 3. As the calm half

One fixed form: half momentum, half calm, reset monthly; total returns, with T-bills earned on all cash of the futures account (a broker may pay less).

| March 2008 to 2021, the draft's momentum book | Alone: a year, Sharpe, loss | **Half and half with momentum** | Correlation with momentum |
|---|---|---|---|
| existing calm half | 7.3%, 1.32, -8% | **14.5%, 1.01, -19%** | 0.55 |
| carry and trend, 25,000 | 2.2%, 0.26, -25% | 12.0%, 0.92, -19% | -0.11 |
| carry and trend, 50,000 | 4.1%, 0.40, -23% | 13.1%, 0.96, -17% | -0.18 |
| carry and trend, 100,000 | 7.2%, 0.66, -19% | 14.7%, 1.01, -17% | 0.04 |
| 10-year Treasuries | 3.5%, 0.42, -14% | **12.7%, 1.02, -14%** | -0.23 |
| gold | 3.7%, 0.26, -45% | 13.1%, 0.83, -21% | 0.02 |
| T-bills | 0.5%, -, 0% | 10.9%, 0.86, -18% | |

From 1984 with a stand-in for momentum (published winners, 1% a year charged, the same market filter): book with carry and trend at 50,000 13.7%, Sharpe 0.84,
loss -29%; with Treasuries 11.4%, 0.75, -22%; with gold 9.7%, 0.51, -30%; with T-bills 9.2%, 0.58, -25%. The gain over Treasuries comes from the years before 2009.

**The worst stock months** (the calm half alone):

| | October 1987 | March 2000 to October 2002 | Sept 2008 to Feb 2009 | 4th quarter 2018 | Feb and March 2020 |
|---|---|---|---|---|---|
| US market | -23% | -49% | -42% | -15% | -20% |
| existing calm half | - | - | -6% | 0% | -1% |
| carry and trend, 25,000 | +3% | +21% | 0% | **-12%** | +8% |
| carry and trend, 50,000 | **-8%** | +49% | +4% | **-8%** | +12% |
| carry and trend, 100,000 | -3% | +47% | +1% | **-8%** | +10% |
| the same on 52 markets | +5% | +97% | +11% | -6% | +9% |
| 10-year Treasuries | +6% | +35% | +8% | +4% | +8% |
| gold | +3% | +4% | +12% | +7% | +4% |

- It protects in long falls (2000 to 2002) and did in spring 2020. It **lost together with stocks** in October 1987 (long the
  S&P 500) and at the end of 2018 (natural gas, crude oil and gold; the 50,000 account held no stock index then). Treasuries gained in all five. That is five episodes, all with stocks and bonds moving apart, as they need not do in an inflation.
- On 19 October 1987 the 50,000-dollar account would have lost **14% in one day**, 13.6 points of it from a single S&P 500 contract. The 52-market book lost 4.8%.

### 4. What to expect, and what could be tested

- **My expectation (a judgement, not a measurement):** Sharpe 0.3 to 0.4 for the wide book, about 0.2 to 0.3 at 50,000 dollars, so 2 to 3 points a year above T-bills with a
  10% swing and a loss of 25 to 30% at some point; at 25,000 nearly nothing. Reasons: the fair carry figure is 0.55, trend since 2009 is 0.1 to 0.2 in published series, and
  the part that paid most was the zero short rate. With bills above the dividend yield the same rule is **short US stocks**, as from 1980 to 2008,
  when that earned nothing.
- **A test on the locked years cannot settle it.** The set ends in March 2024, so 27 months. At a true Sharpe of 0.3 the expected t is 0.45, with a 7% chance of passing 1.96 and
  a 33% chance of a loss even if the rule works. With new data to the end of 2026 (60 months): t 0.67, 10%, 25%. A t of 2 at 0.3 needs about 44 years. Only a large
  failure could show. The claim to register would be "carry earns more than long stocks and bonds at equal volatility", and it failed that in development. **I
  recommend not spending the read.** Only the owner can order it.

**What he would do.** Once a month, on the last evening: update about 23 prices and curves, compute the contracts, place about 4 orders the next day (50,000 dollars). About once a week:
move a contract that is about to expire into the next one (50 rolls a year, two trades each). Every day: check that free cash covers the margin.

**What is dangerous for a beginner:**
- **Leverage hides in the contract.** One small contract looks like a 2,000-dollar deposit and moves like 24,000 dollars of stocks. A loss is taken from the account every evening, in cash.
- **Margin calls.** Exchanges raise the deposit exactly when markets are wild. If the cash is short, the broker closes positions at the worst moment, without asking.
- **Jumps.** The Swiss franc rose 16% in one day in January 2015; one short micro contract cost about 2,300 dollars. Stop orders do not help against a jump.
- **Dates.** Forgetting a roll can mean delivery: Treasury notes, currencies, gold and silver are delivered; small stock-index, crude, gas, copper and grain contracts settle in cash (from
  memory). One must leave deliverable contracts before the first notice day. Crude oil traded below zero on 20 April 2020.
- **Germany:** futures are open to private clients only through brokers that rule out extra payments; margin above 50,000 euro counts double at one of them
  (`lines/futures_trend_carry/EVIDENCE.md`). Taxes and currency were not modelled.

### ff_t4: carry and trend in small contracts            status: dropped as a book for the owner
- Group:        carry, trend
- Thesis, edge: as `ff_t1` and `ff_t2`; here only the question whether a private account can collect it.
- Data:         `futures_proxies`, 23 of the 52 markets, 1984 to 2021; three fixed forms, three account sizes.
- Screen:       tables above; 231 rows with idea `P2-1` to `P2-3` in `trials.csv`.
- Reading:      a known premium that since 2009 was mostly long stocks and bonds; the small version keeps the work and the leverage and loses most of the return.
- Verdict:      **dropped**: below 100,000 dollars rounding decides the result; at 100,000 the book matched the existing calm half and Treasuries, did not beat them, and earned nothing in 2016-21.
- Next step:    none. It would be worth another look only with several hundred thousand dollars for this part alone, or if a cheap European fund offers carry and trend together.
