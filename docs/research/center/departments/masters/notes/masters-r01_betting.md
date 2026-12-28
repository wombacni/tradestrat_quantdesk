# masters-r01, scout A: long shots on event contracts (working note, 28 Dec 2026)

Desk knowledge search (kalshi/polymarket/longshot): nothing tested before; only the unrelated `idea_w2_14`.
Reading depth is given per source. "From chart" = read by eye off a published figure, about +-2 points.

## 1. What is measured

### S1. Bürgi, Deng, Whelan, "Makers and Takers: The Economics of the Kalshi Prediction Market"
CESifo WP 12122, version January 2026. https://www.ifo.de/DocDL/cesifo1_wp12122.pdf . Read: most in full (model
section skimmed); figures rendered and read by eye. Earlier version (Sept 2025) at karlwhelan.com/Papers/Kalshi.pdf, not re-read.
- Data: Kalshi's own API (authors registered for a key), market start 2021 to April 2025. Kept: volume >= $1,000, final spread <= 20c,
  open >= 24 h (hourly crypto/index markets excluded). 12,403 events, 46,282 Yes contracts, 156,986 Yes prices (last trade and
  daily snapshots up to 10 days back), 313,972 with the No side. Events with 3.7 traded contracts each on average.
  About two thirds of all prices are below 10c or above 90c.
- Pre-fee: a 5c-type longshot loses; under 10c more than 60% lost; above 50c small gain. All contracts: -20% before, -22% after fees.
- Fee modelled: taker 0.07*p*(1-p) per contract, rounded up (on 100 lots); at the time of the sample the paper charges both sides the same
  fee in its return formula (equation 3).
- Average post-fee return: Makers -11.99%, Takers -31.46%. Makers buying >= 50c: +2.6% pre-fee, +1.9% post-fee per contract;
  standard deviation of that return 33% (section 6.2, p.44).
- Post-fee return by price bucket, FROM CHART (Figure 11, p.38; 95% bands are drawn; no numeric table exists in the paper):

| bucket (c) | 1-10 | 11-20 | 21-30 | 31-40 | 41-50 | 51-60 | 61-70 | 71-80 | 81-90 | 91-99 |
|---|---|---|---|---|---|---|---|---|---|---|
| Taker | -73% | -32% | -23% | -10% | -7% | -3% | -2% | -0.5% | +1% | +0.7% |
| Maker | -39% | -16% | -9% | -5% | -5% | +0.5% | +1% | +4% | +4% | +1.5% |

  Makers' share of contracts bought: 43.5% of the 1-10c, 56.5% of the 91-99c (Table 10, p.36): the split is by role, not two kinds of people.
- Days before close (Figures 12, 13, pp.39-40, from chart): at 2-10 days the Maker's >=50c returns are within a few points of zero and mostly
  not significant; the large Maker profit (about +10 to +18% at 55-85c) exists only in the LAST TRADED price (day 0). The paper itself says the
  Maker gain at high prices is generally not replicated away from the close (p.37).
  => The headline Maker table is partly a last-trade effect. Time of the close is not known in advance for markets that stop early when the
  outcome is settled, so a day-0 price cannot be chosen ex ante (my reading, not the authors').
- Pre-fee regression of (outcome - price) in cents on price in cents, with standard errors:
  - All (Table 4): slope 0.034 (0.005), constant -1.736 (0.153).
  - By year (Table 9): 2021 0.041 (0.015); 2022 0.023 (0.011); 2023 0.036 (0.009); 2024 0.048 (0.006); 2025 (Jan-Apr) 0.021 (0.011, only 10% level),
    constant -1.851 (0.253).
  - My arithmetic on those 2025 coefficients (not in the paper): fitted pre-fee gain is zero at 88c and about +0.14c at 95c, while the
    taker fee at 95c is about 0.33c and a maker fee at 1/4 of that about 0.08c. Linear fit, rough, but the 2025 edge for a favourite buyer is near nothing.
  - By category (Table 8), slope (SE): Financials 0.032 (0.004); Climate/weather 0.031 (0.005); Crypto 0.058 (0.014); Politics 0.022 (0.021, n.s.);
    Entertainment 0.020 (0.012, n.s.); Economics 0.034 (0.010); Other 0.053 (0.009). Sports is not a category in the table (sample ends before the sports volume).
  - By volume quintile (Table 6): bias in every quintile; slopes .045 .039 .032 .036 .032 (low to high). Not competed away by volume inside the sample.
  - By days to close (Table 5): 0 d .036 (.001); 1 d .017 (.006); 2 d .041 (.007); 5 d .029 (.009); 10 d .038 (.010).
- Liquidity the authors report: median money on a contract $8,982 (both sides); mean trade $100, median $35; top volume decile average $526,245 (Tables 3, 7).

### S2. Cardozo, Rivero-Wildemauwe 2026, "The Favorite-Longshot Bias in Prediction Markets: Evidence from Polymarket"
arXiv 2609.12878v1 (11 Sep 2026). https://arxiv.org/pdf/2609.12878 . Read: sections 1-5 and appendix D in full, rest skimmed. Not peer reviewed.
- Data: "Polymarket Users" dataset of Akey et al. v1.3, Nov 2022 - 29 Mar 2026; 560.9 M purchases in resolved markets, $22.49 bn; BEFORE fees and rewards;
  wallets with concentrated counterparties (wash-trade screen) removed. Return is per purchase held to resolution (not what the buyer did).
- Table 6, favourites (>= 90c): +0.277% [0.242, 0.312] equal weight per market; +0.83% [0.60, 1.07] per dollar; +0.392% per parent event.
  Longshots (< 10c): -6.30% per market; -19.35% [-46.99, +8.30] per dollar; +4.09% [1.29, 6.90] per parent event (sign flips with the weighting).
- Table 8, favourites >= 90c, per market | per dollar: Crypto +0.643 | +0.537; Politics +1.044 | +1.419; Sports -0.230 | +0.137 (n.s.);
  Finance +0.085 | +1.826; Weather +0.502 | +0.031; Culture +0.735 | +0.829; Tech +0.816 | +0.846 (percent, before fees).
  Longshots in Sports are positive (+2.43 per market, +18.11 per dollar, both n.s.): no bias in the biggest category.
- Table 9 B, buyer who posted the order | who accepted: favourites +0.641 | -0.460 per market; +0.816 | +0.877 per dollar.
  Longshots -3.50 | -31.17 per market; -17.56 | -22.17 per dollar.
- Figure 1 (text, p.15): per market, returns negative over most of the lower half (worst near 20-25c), positive above, peak near 60c, fading to zero near $1.
- Adverse selection test (p.21-22, Table 18): prices 5 min to 1 day after a filled resting buy are not below the fill price (favourites +0.017 to
  +0.308%, common sample; resolution +1.94%). The authors say this does not rule out stale-order fills.

### S3. Becker 2026(?), "The Microstructure of Wealth Transfer in Prediction Markets" (personal research page, not peer reviewed)
https://jbecker.dev/research/prediction-market-microstructure . Read: through the fetch tool's extraction (excerpt, not the raw page).
- Kalshi, to 25 Nov 2025; 72.1 M trades, 7.68 M markets, $18.26 bn; resolved only, voided/delisted excluded, markets under $100 dropped.
  Returns are GROSS of fees and are excess of win rate over price (percentage points), not return on money.
- Makers +1.12% [1.11, 1.13], takers -1.12%. 5c contracts win 4.18% of the time; 95c contracts win 95.83% (i.e. +0.83c on 95c before fees).
- By period: from launch through 2023 TAKERS were ahead (+2.0% v -2.0%); the gap crossed zero in 2024 Q2; after the Nov 2024 election +2.5 pp for makers,
  with volume up from $30 M (2024 Q3) to $820 M (2024 Q4). The maker edge is a property of a regime, not of the venue.
- Maker excess by category: Sports +1.12, Politics +0.51, Crypto +1.34, Finance +0.08, Weather +1.29, Entertainment +2.40, Media +3.64, World +3.66.
- With the maker fee (0.0175*p*(1-p) on fee series, sports among them) a 1 pp gross edge shrinks by about 0.1-0.4c.

## 4. Data: terms read on 28 Dec 2026 (no interface was called, no data downloaded)

**Kalshi Data Terms of Use** https://kalshi-public-docs.s3.amazonaws.com/kalshi-data-terms-of-service.pdf . Read in full. Website content incl. prices and settlements:
personal non-commercial only; scraping, collecting, compiling into databases, text and data mining, automated tools all prohibited without prior written
authorisation; and use of Kalshi Data IN ANY MANNER for machine learning or AI, including using AI "to generate any information ... or output", is
expressly prohibited. **That last clause bears directly on an AI-run desk. Owner's decision.**
**Kalshi Developer Agreement v1.1** https://kalshi-public-docs.s3.amazonaws.com/Kalshi-Developer-Agreement.pdf . Read in full. Using the API = acceptance
(s.1). Use limited to a member's own trading (s.3); collecting, caching or storing API data for anything else is prohibited (s.3.1); registration needs
membership (s.4.1). So the official interface is NOT open for research storage, even though docs.kalshi.com describes unauthenticated market-data reads
(quick-start page seen as a title only). kalshi.com itself answered with a bot checkpoint (HTTP 429): not read further.
Historical tier (docs.kalshi.com/getting_started/historical_data.md, read in part): settled markets, trades and candlesticks older than a cutoff.

### S4. Bartlett, O'Hara 2026, "Adverse Selection in Prediction Markets: Evidence from Kalshi" (version 2 Jul 2026)
https://conference.nber.org/conf_papers/f243677.pdf . Read: introduction, related work, parts of sections 3 and 5; tables not read.
- 41.6 M trades; single-name (company/person) and broad-based markets ONLY: sports, politics, weather are not in the main sample. Fees ignored.
- Maker profit held to settlement: single-name 1.91c per contract (wins 63.4% of contracts, +16.34c when right, -23.13c when wrong);
  broad-based 0.82c (wins 53.9%). Single-name monthly net stayed in a 1-3c band into early 2026 (Figure 7 text).
- The source of maker profit is takers over-buying YES at all price levels, not only long shots.
- Informed flow: trailing order-imbalance (VPIN) predicts maker losses in single-name markets (t = -2.42). Insider cases named (Super Bowl attendance).
- Makers hold to settlement; a Susquehanna-type designated market maker and a paid liquidity programme exist.

### S5. Le 2026, "Decomposing Crowd Wisdom: Domain-Specific Calibration Dynamics in Prediction Markets"
arXiv 2602.19520v2 (4 Aug 2026). https://arxiv.org/pdf/2602.19520 . Read: abstract, data tables, sections around Tables 4-5. Not peer reviewed.
- Kalshi 64.7 M trades, 210,608 contracts, to 31 Dec 2025. Sports 43.2 M of the trades.
- Logistic recalibration slope (>1: favourites underpriced; <1: the reverse), Table 4:

| domain | 0-1h | 3-6h | 12-24h | 24-48h | 2d-1w | 1w-1mo | 1mo+ |
|---|---|---|---|---|---|---|---|
| Politics | 1.34 | 1.32 | 1.48 | 1.52 | 1.83 | 1.83 | 1.73 |
| Sports | 1.10 | 0.90 | 1.05 | 1.08 | 1.04 | 1.24 | 1.74 |
| Crypto | 0.99 | 1.07 | 1.01 | 1.21 | 1.12 | 1.09 | 1.36 |
| Finance | 0.96 | 1.03 | 0.98 | 0.82 | 1.07 | 1.42 | 1.20 |
| Weather | 0.69 | 0.73 | 0.91 | 0.97 | 1.20 | 1.20 | 1.37 |
| Entertainment | 0.81 | 1.00 | 0.89 | 0.84 | 1.07 | 1.11 | 0.96 |

  => Sports (most of today's volume) is near calibrated inside 48 h; bias sits in politics and in long horizons, where money is tied up longest.

### Is the bias shrinking with volume? (from S1, S3, S5)
- S1: 2025 slope (0.021, only 10% level) is the smallest since 2022; volume quintiles show no decline. Sample stops April 2025, before most of the sports volume.
- S3: the maker-over-taker gap did NOT shrink with volume; it appeared with it (takers ahead until 2024 Q2, makers +2.5 pp after Nov 2024). Data to Nov 2025.
- No study found that reports Kalshi favourite returns for calendar 2026 by price bucket.

## 2. The rule a stranger could follow from the table
**Rule (candidate, not endorsed):** post a resting limit order to buy the side priced 70-95c, 2-4 days before the scheduled close, outside sports and weather,
only in series without a maker fee, hold to settlement, one position per parent event.
- Who pays and why he keeps paying: takers who want a fill now and who over-buy YES and long shots (S1, S3, S4); they are recreational money.
- Data needed, with time known: quote/trade price at order time, scheduled close (known at listing; actual close can be earlier), series fee type, settlement.
- Published size per bet after fees (old schedule, Kalshi 2021 - Apr 2025): makers >= 50c +1.9% (S1, sd 33%); at 2-4 days, 70-99c about +1 to +7%
  from chart Figure 13, bands often touch zero except 80-99c. Polymarket, before fees, >= 90c: +0.3 to +0.8% per purchase (S2).
  Posted-offer buys below the last-trade window are not isolated in any study; my horizon + category filter is NOT a published result.
- Events a year: S1 has 13,996 Yes contracts with a price 2 days out over about 4 years (Table 5); at 3.7 per event that is of the order of 1,000
  events a year on the 2021-25 average (my rough arithmetic), far more listed now. Independent ones are fewer: strikes, games of one night, one election.
- Money tied up: days. 24 h is the most common market life (S1); long horizons tie cash up for months.
- A year: **no paper reports an annual figure, a drawdown or a capacity for such a rule.** Compounding 1-2% every few days would give an absurd number,
  which only shows that fill rate and deployable size, not the edge, decide it. Median total money on a contract is $8,982 (S1 Table 3).
- Shape: small gains, total loss of the stake when wrong. At 90c one loss eats nine wins (arithmetic of the payoff). Correlated favourites (one night,
  one election, one data release) can all lose together; the largest such loss is not measured anywhere I found. Position cap per parent event needed.
  It is picking up small gains, not a high return per bet; a high yearly return would need high turnover that is unproven.

## 3. The case against
- **Fill and adverse selection.** All maker returns are conditional on having been filled; nobody reports fill rates for a small resting order. S4: flow
  imbalance predicts maker losses in single-name markets. S2 found no price drop after filled buys on Polymarket, but cannot rule it out.
- **The edge is a last-trade effect** (S1 Figures 11-13): large at day 0, near zero and mostly insignificant at 2-10 days. A day-0 last price cannot be chosen in advance.
- **Sports, most of the volume, shows little or no bias** inside 48 h (S5; S2 Table 8: >= 90c -0.23% per market).
- **Fees.** Taker 0.07*p*(1-p) (S1 s.2.2; third-party check 21 Dec 2026, edgeoutcome.com, fetch excerpt). Makers pay a quarter of that on "maker fee"
  series, about 0.9% of series of which 107 of 160 are sports (same, not verified on Kalshi's own schedule: kalshi.com refused). Maker fees began about
  April 2025 (S4 footnote 16), after S1's sample. Direct members round to 0.01c (docs.kalshi.com/getting_started/fee_rounding.md, read in part).
  Polymarket: makers pay none; takers feeRate*p*(1-p), 0.01-0.05 by category (docs.polymarket.com/trading/fees.md, read 28 Dec 2026).
- **Professional makers**: designated market maker programme with reduced fees (S4 footnote 4: Susquehanna reported first).
- **Disputes** (search excerpts only, not checked): Kalshi "Khamenei out" market settled at last price under a death carve-out, class action announced
  (gamblinginsider.com/news/115616); Polymarket Strategy-bitcoin market decided by UMA vote, suit filed July 2026 (financefeeds.com). A 95c position can be
  settled against its plain reading.
- **Interest**: Kalshi advertises about 3.5% on cash and positions, US users with perps approval only (help.kalshi.com, search excerpt only; rates conflict).
  Without it, locked cash costs the bill rate.
- **Access**: Polymarket terms list Germany among restricted jurisdictions for trading (polymarket.com/tos s.1, fetch excerpt).
- **Experience (not evidence):**
  - github.com/geniuswang05/kalshi_alpha_search (author unnamed; code, no real orders): passive making in major sports lost because realised spread
    0.02-0.14c was below the maker fee; "sell end-game long shots" looked significant on a trade sample and vanished on snapshots of 9,452 markets
    (6.35% v 6.20%, 5.66% v 6.08%). Excerpt. This is the closest thing to a failed replication found.
  - northlakelabs.com "Kalshi weather postmortem" (bot operator; no statement): buying/selling at the extremes was eaten by fees and faster bots. Excerpt.
  - rlafuente.com (2025; own money, $150): loss from bugs. Excerpt.
  - oddsshopper.com: a $700k loss quoted from an unverifiable post; the same page cites a Roosevelt Institute estimate of $583.5 M retail losses 2021 - May 2026
    (second hand). No account statement anywhere for a seller of long shots.
- **Wallet studies**: Akey et al. 2026 (CEPR DP21615 / SSRN 6443103), abstract via search excerpt only: top 1% of winners take 76.5% of gains.

## 4b. Other data candidates (terms and cards only)
| source | licence / terms | years, size | taker side, resolution | open points |
|---|---|---|---|---|
| huggingface.co/datasets/vgregoire/polymarket-users (card, fetch excerpt) | CC-BY 4.0 for processed data; question text and API fields stay under Polymarket's terms; no gate mentioned | 11 Nov 2022 - 29 Mar 2026, 119 GB, 588 M trades | maker and taker address, taker_bought, winner flag; voided handling not stated | peer-used (S2, Akey); built from public Polygon chain |
| huggingface.co/datasets/TimeSeventeen/Polymarket-v1, -v2 (search excerpt) | CC-BY 4.0 (one paper says BY-SA) | v1 to Apr 2026 | on-chain | not opened |
| github.com/jon-becker/prediction-market-analysis (excerpt) | MIT on the repository; 36 GiB archive on the author's storage | Kalshi + Polymarket, to about Nov 2025 | per S3 taker side; resolved only in S3 | Kalshi part was collected through Kalshi's API, whose agreement forbids storing and sharing: **do not use** without the owner |
| zenodo.org | robots: /search and /api disallowed except record files | - | - | nothing suitable seen |
| Kalshi itself | see above: forbidden for this use | - | - | owner |
| Polymarket API / site | ToS s.4.2 forbids scraping, data tools and accessing data "directly or through an API" (clause wording aimed partly at professional users); use = acceptance | - | - | owner; the on-chain route avoids it |

- Hugging Face terms (fetch excerpt): use of the service = consent; no clause on bots. So even the CC-BY route means accepting site terms by use: **owner decides**.
- The CC licence does not remove Polymarket's own claim on API text fields.

## 5. Sizing
- **Benter 1994** ("Computer Based Horse Race Handicapping and Wagering Systems: A Report"; only a search excerpt read, free copies found look unauthorised).
  From memory: a fundamental logit model gives f, the public odds give pi, a second logit combines them, c_i proportional to exp(a ln f_i + b ln pi_i);
  bets only where combined probability times payout exceeds one; fractional Kelly. Search excerpt: the paper reports five profitable years.
  Record: "close to $1 billion" is a journalist's account (Chellel, Bloomberg 2018, seen only as search excerpt); no audit found. Treat the size as legend-grade,
  the method as documented. It needs a model that adds information to the price; pure price-bucket rules are not what Benter did.
- **Thorp / Kelly**: MacLean, Thorp, Ziemba, "Good and bad properties of the Kelly capital growth investment criterion"
  (https://www.stat.berkeley.edu/~aldous/157/Papers/Good_Bad_Kelly.pdf, read in part): bet Kelly or less; twice Kelly has zero growth; errors in the estimated
  edge argue for cutting size; even full Kelly can end badly (their 700-bet example, $1000 to $18). Thorp's own sports record: not read (his page timed out).
- **Ziemba 2020s, "Parimutuel betting markets"** (https://researchonline.lse.ac.uk/id/eprint/118873/1/dp_103.pdf, read in part): half Kelly gives 75% of the growth;
  in recent US win data favourites are no longer underbet enough to profit, exchange long shots can still be laid (p.18 text). Rebates matter.
  A 1988 JEP survey (search excerpt) says place-and-show stayed profitable after publication.

## What I could not find / did not read
Bucket numbers as a table (only figures exist in S1); 2026 Kalshi favourite returns; fill rates for small resting orders; drawdown or capacity of a favourite
portfolio; Kalshi's own fee schedule and help pages (kalshi.com bot checkpoint); UCD and GWU copies (blocked); Akey et al. and Gomez-Cram et al. full text;
a first-hand account with statements from a long-shot seller; Thorp's own record.

## Instructions found in pages (not followed)
docs.kalshi.com and docs.polymarket.com markdown pages carry a front-matter "agent: instructions" block asking agents to use a site search endpoint.
Not called. A GitHub dataset page asks users to e-mail the author; not done.

## Verdict
The long-shot overpricing is real and measured on two venues. The other side of it pays little per bet (about 1-2% after fees for makers at >= 50c on
Kalshi to April 2025, under 1% for >= 90c purchases on Polymarket before fees), with the fill unproven, the sample before the fee and sports change,
and the official Kalshi data closed to an AI-run research desk by its terms. Not ready for an idea file as a price-only rule. The one testable route:
the CC-BY on-chain Polymarket set, if the owner accepts the site terms, asking first whether resting buys at 70-95c, 1-4 days out, still paid in 2025-26
after grouping by parent event.
