# Portfolio draft at the end of the strategy search

First draft, 26 December 2026. **Nothing here is live, tested or pre-registered.** All figures are screened, in-sample, on
development years only (stocks and funds to 31 December 2021, two of the calm sleeves to 2018, coins used here to 2021).
Weights and forward assumptions were written into `scripts/research/search/portfolio/draft.yaml` before any combined figure was computed.

**In short.** The proposal is a filtered momentum book on half the money and three small rules on the other half. In 2008 to 2021 it made
14.5% a year with a largest loss of 19%, against 11.8% and 51% for the S&P 500. That is after picking from about 250 ideas. If each part
delivers only what its critic expects (for two small rules: my own cut, section 2), it makes **about 4 points a year above T-bills, against 5.4 for the S&P 500 and 4.8 for a plain
60/40 mix**, with roughly half of the S&P 500's loss. So: somewhat less return than holding, clearly less loss, regular trading, and
**no expected advantage over 60/40**. Whether it beats either depends on one open question: does the momentum half earn more than the market?

## 1. The proposal

### Portfolio A: close to holding, less loss (the proposed one)

| Part | Share of the money | What it does | When it trades |
|---|---|---|---|
| Momentum, filtered (`pf_stagger`) | 50% | 5 Nasdaq-100 and 5 S&P 500 stocks with the best return over six months, the last month left out. A quarter of the book is judged each week: it goes to T-bills only if the S&P 500 lost over 12 months **and** over the last month | stocks monthly; filter checked weekly |
| Treasury calendar (`ev20`) | 12.5% | long Treasuries from the monthly 30-year auction to month end, else T-bills | two orders a month |
| Newsy months (`ev25`) | 10% | the S&P 500 or T-bills, by how the last four reporting months went | about 5 switches a year |
| Breadth washout (`IN42`) | 27.5% | buys the S&P 500 for 3 days when 8 of 9 sectors are weak in an uptrend; in T-bills about 90% of the time | in clusters, looked at every evening |

Halves are fixed. Inside the second half each part carries the same risk (money in inverse proportion to its volatility, to the
nearest 5%). Reset once a month.

| March 2008 to 2021 | Return a year | Volatility | Sharpe | Largest loss | Worst year |
|---|---|---|---|---|---|
| **Portfolio A** | **14.5%** | 13.8% | 1.01 | **-19%** | -7% (2008) |
| The momentum half with T-bills only | 10.9% | 12.4% | 0.86 | -18% | -6% (2011) |
| S&P 500 (SPY) | 11.8% | 20.5% | 0.62 | -51% | -31% (2008) |
| Nasdaq-100 (QQQ) | 18.5% | 22.1% | 0.86 | -49% | -31% (2008) |
| 60/40 (SPY, IEF) | 9.1% | 11.1% | 0.79 | -32% | -15% (2008) |
| SPY and T-bills at A's market exposure (0.44) | 5.9% | 9.0% | 0.62 | -25% | -13% (2008) |

- 95% intervals (blocks of six months): return 7.6 to 21.4%, Sharpe 0.56 to 1.45, largest loss 14 to 31%. Return less SPY's: -3.4 to +9.3
  points. Sharpe less 60/40's: -0.22 to +0.59. **Not shown to be better than either.**
- The period is under 14 years with one long fall. The Treasury rule starts in 2009; before that its share is in T-bills. From
  January 2009, after the crash, A made 16.2% and SPY 15.9%.
- **Trading:** orders on about 74 sessions a year, in about three weeks of four; about 5 orders a week, two thirds of them the monthly
  stock orders. T-bill fund orders come on top.
- **Capital:** about 40,000 dollars with whole shares (20,000 of it for the ten stocks). With fractional shares much less.

Monthly correlations:

| | Momentum | Treasury calendar | Newsy months | Washout | SPY |
|---|---|---|---|---|---|
| Momentum | 1 | -0.09 | 0.60 | 0.32 | 0.65 |
| Treasury calendar | -0.09 | 1 | -0.28 | -0.12 | -0.22 |
| Newsy months | 0.60 | -0.28 | 1 | 0.30 | 0.83 |
| Washout | 0.32 | -0.12 | 0.30 | 1 | 0.30 |

Only the Treasury calendar is a real counterweight. "Newsy months" is a second stock holding (it lost 34% in 2020), not a calm part.

### Portfolio B: balanced two-part book

Half the same momentum book; the other half at equal risk: `rb_core` 10%, trend funds `xa_trend` 25%, Treasury calendar 5%, hedged small
companies `US39 b` 10%. The development of `rb_core` and `xa_trend` ends in 2018, `US39 b` starts in July 2017. **All parts exist together for only 18
months**; before that the missing part is in T-bills. "B, German form" leaves out the two parts that cannot be run from Germany
(section 4): momentum 50%, `rb_core` 32.5%, Treasury calendar 17.5%.

| March 2008 to 2018 | Return a year | Volatility | Sharpe | Largest loss | Worst year |
|---|---|---|---|---|---|
| **Portfolio B** | 10.7% | 12.0% | 0.87 | -16% | -6% (2008) |
| **B, German form** | 12.6% | 12.2% | 1.00 | -15% | -7% (2008) |
| Portfolio A, same days | 12.5% | 13.0% | 0.94 | -18% | -7% (2008) |
| SPY | 8.2% | 20.1% | 0.47 | -51% | -31% (2008) |
| QQQ | 13.6% | 21.2% | 0.69 | -49% | -31% (2008) |
| 60/40 | 6.8% | 10.8% | 0.63 | -32% | -15% (2008) |

- In the 18 months with all parts B made 3.2% a year (loss -14%), SPY 4.1% (-19%), 60/40 3.1% (-11%). That says nothing either way.
- 95% intervals: B 3.7 to 17.8%, German form 5.2 to 20.2%. The German form and A cannot be told apart (difference -1.6 to +1.9 points).
- **Trading:** B roughly 16 orders a week, most of them small trend funds and small stocks; German form about 5 a week, bunched on about 27
  sessions a year. That suits the owner less than A. (Counted from the areas' order figures, not simulated.)
- **Capital:** B needs well over 100,000 dollars in whole shares (28 trend funds, 80 small stocks on a tenth of the money). German form about 40,000.

| Monthly correlation | Momentum | `rb_core` | `xa_trend` | Treasury calendar | SPY |
|---|---|---|---|---|---|
| `rb_core` | 0.26 | 1 | 0.70 | 0.24 | 0.44 |
| `xa_trend` | 0.28 | 0.70 | 1 | 0.29 | 0.26 |
| `US39 b` (18 months only) | -0.23 | -0.16 | -0.27 | 0.49 | -0.39 |

### Portfolio C: an "interesting" one? Not proposed

The rule fixed beforehand: show it only if it differs from A by more than 1 point of return or 3 points of loss.

- **10% in `EA03`** (2x fund in an uptrend): 14.9%, loss -19%. No real difference, and it is the same trend premium as the filter. Dropped.
- **5% in `co09`** (Bitcoin and Ether with the loss limiter), April 2016 to 2021: 21.7% against 15.9% for A on the same days, loss -19% in both.
  Different, but all of it is the rise of the coins in those years. The rule limits losses and no forecast for coins exists. It waits for the crypto programme.
- `EA52` is a slightly better bond holding; none of the portfolios has a bond leg for it. Not used.

## 2. Honest expectation

Each part keeps its days, volatility and correlations; only its average return is lowered to the forward figure of its area file. The market
is given its long-run 7.3 points a year above T-bills (1963 to 2021), Treasuries 2.2.

| Part | Development, points above T-bills | Expected | Low case | Where the expectation comes from |
|---|---|---|---|---|
| Momentum, filtered | 21.8 | 6.7 | 3.6 | "since 2000 the winners earned about the market's return"; no gain from the filter |
| Treasury calendar | 11.7 | 6.7 | 4.4 | Sharpe 0.4 to 0.8 after counting looks: middle, lower end |
| Newsy months | 9.7 | 6.0 | 2.7 | market at 68% plus 1 point (my cut from about 2, unproven since 2000), or nothing |
| Washout | 3.9 | 1.5 | 0 | the area gives no forward figure; half is my cut |
| `rb_core`, `xa_trend` | 3.9, 1.3 | 4.1, 1.2 | half | the records' own later Sharpe ratios, 0.65 and 0.46 |
| `US39 b` | 3.8 (own years) | 1.0 | 0 | US23 c: 0 to 2 points over its universe, about 1 |

Growth a year above T-bills, side by side. "Low case" also gives the market only 4 points and Treasuries 1.

| | Development | **Expected** | Low case | Largest loss, same days, expected | Largest loss in ten years: middle, bad case (1 in 20) |
|---|---|---|---|---|---|
| **Portfolio A** (2008-21) | 14.0 | **4.0** | 1.4 | -23% | -26%, -43% |
| Momentum half with T-bills | 10.4 | 2.3 | 0.8 | -22% | -25%, -42% |
| SPY | 11.3 | 5.4 | 1.9 | -54% | -43%, -67% |
| 60/40 | 8.6 | 4.8 | 2.2 | -34% | -25%, -42% |
| SPY and T-bills at A's exposure | 5.4 | 2.9 | 1.4 | -27% | -20%, -35% |
| **Portfolio B** (2008-18) | 10.3 | **3.5** | 1.4 | -19% | -24%, -41% |
| **B, German form** (2008-18) | 12.3 | **4.8** | 2.2 | -19% | -23%, -38% |

Reading:

- **A is expected to trail SPY by about 1.4 points a year with 40 to 60% of its loss, and to trail 60/40 by about 0.8 points
  with a similar loss** (smaller on the same days, the same in resampled decades). The
  owner's wish (at least the return of holding, at most two thirds of the loss) was met in 74% of resampled histories in development, but is met in
  only 26% of ten-year histories at the expected figures (60/40: 38%).
- The case for 60/40 leans on Treasuries as they were from 1963 to 2021, mostly years of falling yields. It is an easy comparison to lose to on
  paper and may be a kinder one in future. That cannot be settled with this data.
- **Break-even:** the momentum stocks must earn about 1.5 points a year more than the market for A to match 60/40, and about 2.6 to match SPY.
  The desk's own estimate of their extra return is 4.2 points with a t of 0.9: it could be true and it could be nothing. At 4.2 A would make 6.2.
- The German form of B has the best expected line, because more money sits in `rb_core` and the Treasury calendar. This was seen after the fact,
  the gap is inside chance, and the forward figure for `rb_core` comes from years with good gold and stock markets.

**Which part carries the result.** Momentum. It gives about 11 of A's 14 points in development.

| Portfolio A | Return a year | Largest loss | Expected growth above T-bills |
|---|---|---|---|
| complete | 14.5% | -19% | 4.0 |
| without momentum (its half in T-bills) | 3.9% | -4% | 1.7 |
| without the Treasury calendar | 13.0% | -20% | 3.1 |
| without newsy months | 13.6% | -17% | 3.5 |
| without the washout | 13.4% | -19% | 3.6 |
| SPY held in place of the momentum stocks | 9.8% | -32% | 4.7 (loss -34%) |

Without momentum it is a quiet book of small rules, expected to earn 1.7 points above T-bills with very small losses. In the expected case those
rules supply over a third of A's return, because the momentum figure shrinks most. And if momentum earns only the market's return, simply
holding SPY in that half would grow faster (its swings are smaller) but lose about a third in a crash instead of a quarter: what the momentum half
then buys is the filter's smaller loss, not return.

Comparison line only: with the unemployment gate (`pf_lt05`) in place of the filter, A shows 16.4% and -21%. This is not a reason to switch: the gate rests on 11 falls,
four carry its gain, and foreign evidence is mixed to negative (`literature.md`, second scout).

## 3. Weaknesses

1. **Selection.** About 250 ideas and more than 2,000 logged looks stand behind these sleeves. The intervals above ignore that. The settings of the momentum books were
   chosen on these same years, and before August 2016 companies that later disappeared are missing from their data.
2. **The filter's benefit is one episode.** Without it A made 15.2% with a loss of -33%. All of the difference in loss is 2008. From 2009 on the filter cost 1.9 points a year
   for a slightly smaller loss. It did not help in 2011 (momentum half -34%) or in spring 2020 (A's largest loss, -19% in four weeks).
3. **The Treasury calendar may already be fading.** Half of it is the month-end effect, which fell from a Sharpe of 0.71 to 0.44 in later years. New York Fed work and a 2026
   paper, read by the second literature scout after my assumptions were fixed, find the auction half weaker or gone. The low figure (0.4) is then the fairer one: 0.3 points a year less for A.
4. **Concentration.** Ten stocks carry half the money, mostly large US technology in these years. All of it is in dollars; for a euro investor the currency adds risk
   (A 2015 to 2021: volatility 15.4% in euro, 13.6% in dollars).
5. **Idle money.** About a third of A sits in T-bills on average, mostly in the washout part. Equal risk gives it much money and little to do. With equal
   money in the three small parts A would show 15.2% and -21% (a check, not a proposal).
6. **Small sleeves are hard to prove.** The washout is one of 21 variants looked at in its batch and is not shown to beat the plain dip rule.
7. **Not modelled:** taxes, broker fees, spreads of the European funds, netting of orders, missed days.

## 4. What the owner can run from Germany

From `areas/executable_eu.md`. Nothing on brokers or taxes was researched; he must check each product with his broker.

| Part | From Germany | What changes |
|---|---|---|
| Momentum stocks and filter | yes | US shares; money that is out goes into a dollar T-bill fund (IB01) |
| Treasury calendar | yes | IS04 instead of TLT. Xetra closes before the auction result, so bought one day later. Cost nothing in 2015 to 2021 (Sharpe 0.76 against 0.74) |
| Newsy months, washout | yes | SXR8 instead of SPY, filled at the next Xetra close. The US funds are only read as signals, not bought |
| `rb_core` | yes | four European funds; about the same return, noisier prices |
| `xa_trend` | **no** | no complete European set for the 28 funds |
| `US39 b` | **only on paper** | needs the S&P 500 and Russell 2000 sold short (no ordinary way known) and a daily feed of company filings the desk does not run |

**Portfolio A can be run completely; B as written cannot.** I ran A once with the European funds, April 2015 to 2021: 13.2% a year, loss -19%, against 13.4%
and -19% with US funds. In euro 12.4%, loss -20% (SPY in euro 14.5%, -34%). At Alpaca's paper account the US funds serve as stand-ins.

Daily routine: one look each evening after the US close; fund orders into the next Xetra close; stock orders for the New York close at month end and when the filter changes.

## 5. What would have to be tested first

In this order. "Can show" is the yearly difference that five years (2022 to 2026) would detect in 4 of 5 cases. No pre-registration was written; that needs the owner's word first.

| # | Test, one claim each | Can show | Expected | What it can settle | What is not blind |
|---|---|---|---|---|---|
| 1 | **Treasury calendar**, frozen form in `events.md`: earns more than TLT held at the same share; the auction half reported apart | 8 points (development 8.6) | about 5, or less | The only sleeve a read can really hurt. A clear failure would show; a pass at the lower expectation is a coin toss | the month-end half was read by `tsy_eom` to 2026; the bond fall of 2022 is common knowledge. Blind: auction day to the sixth-last session |
| 2 | **Momentum with the filter in quarters**: smaller largest loss than the same book held at the filter's average share | return: 11 points (against SPY 20) | 0 | Hardly anything on return. On loss it is close to a coin toss (50% in resampled five-year periods), and it needs a long fall to say anything | the momentum books and the S&P 500 were read from 2022 on; the filter's path follows from public prices. Least read: published winners of Europe, Japan and Asia-Pacific from 2022 |
| 3 | **European funds**: same rules in IS04 and SXR8, spreads measured | not a return question | | Whether A can be run as described. Cheap, and no locked return is needed if only fills are compared | |
| 4 | **Washout**, form A, against T-bills, plain dip rule beside | 6 points | 1.5 | Only a large failure. Better: other countries' sector indices, if the store has them | the S&P 500's path is known and `index_reversal_live` read a related signal; the breadth signal was never computed after 2021 |
| 5 | **Newsy months**: freeze, do not read | 11 points | 1 | Nothing in five years (expected t about 0.7). A panel of countries is the real test | US market known; the rule's own positions never computed |
| 6 | **Portfolio A as a whole**, weights frozen | against SPY 17, 60/40 12 | -2.5 and -0.4 on simple averages | Not its return. "At most two thirds of SPY's loss" passes in about half of the cases even if all is as expected, and plain SPY at 44% passes it always, so that claim must not be the test. Compare with 60/40 and with SPY and T-bills at equal exposure | the sum of the lines above |

- Not worth a test now: `US39 b` and US23 c (five years detect 6 points, about 1 is expected), `xa_trend` and `rb_core` (their later years are read),
  the unemployment gate (one fall in about 5.5 years), `EA03`, `EA52`. `co09` waits for the crypto programme.
- Six reads on the same five years are six chances to be lucky. The plan must fix them together and say how many may fail.
- **After the reads only forward paper trading is new evidence, and it proves execution, not profit.** One year of A will not separate it from 60/40.

## 6. For the lead and the owner to decide

1. Is a book with somewhat less expected return than the S&P 500, about half its loss and regular trading what he wants, knowing that 60/40 is expected to do as well?
   If not, the search has not found a better one.
2. If yes: A (trades most weeks) or the German form of B (calmer, trades about twice a month)? The figures do not decide this.
3. Whether `rb_core` may be shown to 2021. Its record ends development in 2018; I did not extend it.
4. The momentum half without the filter is already in the paper account as two of the six books (`mom_rot_ndx100`, `mom_rot_sp500`). Adding A would count momentum again.

## How it was made

`draft.yaml` (rules and assumptions), `draft_series.py` (each sleeve rebuilt with its area's code; every one reproduces its area's headline, except `co09`, which
comes out at 96% and -43% to 2024 with the daily code of the area's own check, against 101% and -45% hourly), `draft_book.py` (books, intervals, expectation), `draft_extra.py` (European funds, orders, detectable sizes, checks). Tables:
`draft_*.csv`, statistics only. 85 rows were added to `trials.csv`, most of them comparison lines. `ev25` is traded in SPY here, its record is on the published US market.
Costs are those of the areas plus 5 bp for the monthly reset; doubling the latter changes nothing visible. Added after the first run and marked as such in the code: A on B's days.
No locked return was read. Later figures of old records are quoted from the area files.

## 7. After the crypto programme (27 December 2026)

Added after the three crypto tests had run. Sections 1 to 6 are unchanged. No price was read for this section: the figures come from the three
write-ups, the rest is arithmetic on them and marked so.

**In short.** Coins change nothing in the proposal. One rule could become a small sleeve, but its extra return over a plain trend on Bitcoin is not shown. At 5% of the money
it would add about 0.4 points a year if it holds up as well as the desk's last coin trend rule did, and nothing if it does not.

### What the three results add

| Result | What it offers | Why it is not more |
|---|---|---|
| **28-day trend on coins** ([`crypto_map`](../../../next-level/results/crypto_map/CRYPTO_MAP.md)) | 24% a year with a largest loss of 35%, 2018 to 2024 (2020 to 2024 alone: positive in four of five years, -29% in 2022). Bitcoin 30% and 81% | a narrow pass; alpha t 1.0 against Bitcoin held together with its own 28-day trend; the gain is about half as large since 2022; up to two and a half years below an old high |
| **Learned models** ([`crypto_models`](../../../next-level/results/crypto_models/CRYPTO_MODELS.md)) | trees, network and mix pass their plan one day ahead: 7 bp a day over coins of the same size | the books lost 11% to 14% a year with a loss above 70%, while Bitcoin made 26%. Nothing is left at double costs or at 25 bp a side |
| **Chart engine** ([`crypto_engine`](../../../next-level/results/crypto_engine/CRYPTO_ENGINE.md)) | nothing for a portfolio | none of 52 price tests passes |

So only the trend rule can be discussed as a sleeve. `co09 b`, the loss limiter that waited for this programme, was not tested by it. Its nearest relatives, the drawdown rules of the map, all failed.

### Portfolio A with a small coin sleeve: what to expect

The sleeve would take its money from the washout part, which sits in T-bills most of the time.

| | 5% of the money | 10% |
|---|---|---|
| Development figure of the rule, times the share (24% a year) | +1.2 points | +2.4 |
| **Expected:** the Sharpe ratio shrinks as that of `crypto_trend` did (1.57 to 0.54), so 0.84 becomes 0.29, or about 8 points a year above cash | **+0.4 points** | +0.8 |
| Low case: the rule earns nothing | 0 | 0 |
| Its largest loss so far (35%), as a cost to the whole book | -1.7 points | -3.5 |
| Twice that loss | -3.5 points | -7 |

- **A is then expected to make about 4.4 points a year above T-bills instead of 4.0.** The S&P 500 stays at 5.4, 60/40 at 4.8. The gap is far inside the error of
  every one of these figures.
- I did not compute how the sleeve moves with the other parts, since that needs prices. In a sudden fall of everything it may lose together with the momentum half.
- **It does not fit a small account as tested.** The rule holds about 100 coins in parts of a few tenths of a percent and makes three round trips a day. 5% of 40,000 dollars are 2,000 dollars,
  so a position would be a few dollars.
- **The simple form is a 28-day trend on Bitcoin alone:** about 15 round trips a year, 36% a year with a loss of 65% in the same years. That was not a planned test. The desk already knows that trend on Bitcoin and Ether lost against T-bills in 2025 and 2026.
- At the 25 bp a side of a private account the tested rule keeps most of its return (its average return falls from 26 to 23 points a year), because it trades slowly for its size.

**My advice:** leave A without coins. If the owner wants some, the honest reason is to hold a little Bitcoin with a brake, not a found edge. Then at most 5%, in the simple form, beside a paper account of the tested rule.

### What would need a plan first, and what only the owner can order

| Step | Needs |
|---|---|
| Paper account: the tested rule beside a plain 28-day trend on Bitcoin | the owner's word and a frozen rule with version and size. The trend rule must have this period before any proposal, by the plan of the map |
| A coin sleeve inside portfolio A (share, form, reset) | a pre-registration, fixed together with the tests of section 5: it is a new claim about the whole book |
| Trend on Bitcoin alone, or on a handful of coins | a pre-registration of its own. All its years are read, so only forward months count |
| A slower or cheaper learned model | a new plan and a new noise check. The advice of the result is against it at private costs |
| **The one read of 2025 and 2026 for coins** | **the owner alone.** The advice of all three results is not now: for the trend rule it confirms a true effect of the tested size in about 64 of 100 cases, of the recent size in 28 |
| **The locked years of stocks and funds (2022 on)** | **the owner alone,** as in section 5 |
