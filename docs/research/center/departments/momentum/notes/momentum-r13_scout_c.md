# momentum-r13, scout C: which data set has never been asked its best question

2 January 2027. Own folders only, no web. **No return of any rule or event was computed.** Counts stop before 2022 (filings by
acceptance or report date, cut in the reading call). Nothing from coin years 2025 on was opened. Programs: scratchpad
`mo13/c/c1.py` to `c3.py` (not in the repository). Bought prices were used only for one total: how many event companies have a
price and how much they trade (median dollars a day in the event year, cases 2012 to 2021).

## 0. Three things that differ from the question as asked

1. **Our N-PORT build has no securities on loan, no swap financing, no counterparties, no notional, no liquidity classes.**
   It has holdings (with asset and issuer category, long or short, fair-value level, restricted flag, derivative type),
   flows, fund returns and filing totals. The publisher's notes say the derivative detail tables are not in it.
2. **The 8-K set has item codes and minutes but no text** (`item_text` empty in every row before 2022).
3. **The dated futures are not unused:** `co31` and `co32` used them (KNOWLEDGE_BASE section 4 is out of date on this).

## 1. SEC and US share sets

"Open" = years a study may learn on (US to 2021). None of them is unread: US stocks and funds were read many times.

| Set | Fields worth naming; coverage | Asked (ids) | Never asked, one sentence each | Count | Would fall at |
|---|---|---|---|---|---|
| `sec_nport_holdings` (public about 60 days after quarter end; dead funds inside) | holdings of all funds: `value_usd`, `balance`, `payoff_profile`, `asset_category`, `fair_value_level`, `is_restricted`, `derivative_category`; `flows`, `returns`, `fiscal_period_end`; report dates 2019-09 on, so **9 quarters open** | `HO11`, `SL4`, `P11`, `momentum-r04`; only US share funds and five index ETFs | Which shares do many long-short funds hold short. Which loss positions will a fund sell before its own fiscal year end. What do funds' marks of a company's bonds say about its share. | 38m holding rows, 13,011 fund series; 813 to 1,179 shares held short by 5 or more funds a quarter; 18,789 bonds held by 5 or more funds (June 2021); 320,436 flow rows | too few quarters (all three); bond marks also 60 days stale |
| `sec_13f` (2013 on, up to 45 days late; all managers, dead ones too) | `put_call`, shares, voting, discretion, confidential flag, exact acceptance time | `HO01` to `HO10`, `HO12`, `US09`; the build of the search **drops every put and call row** (`holdings/build_13f.py`) | Do shares on which many managers newly hold puts lag. Do late-revealed confidential positions carry anything when they appear. | 3,444 managers (2013) to 6,190 (2021); 630 to 1,381 file puts or calls; per quarter 357 securities with puts at 20 or more managers (2014 to 2021) | stale 45 days; puts are hedges (no direction); a short needs borrow |
| `sec_insider_trading` (2006 on, acceptance time; dead companies inside) | every code (S, A, M, P, F, J, D, C, G), derivative table with expiry and exercise price, footnotes, person number across companies, lag, ownership after | purchases only: `ev02`, `ev56`, `US08`, `US18`, `LT33`, `ma_insider_small`; footnotes for vest days `ca_tax_sales`; sellers counted in `us_stocks/build_data.py`, no idea found that ranks by them | Sales that stop. Exercise with all shares kept. Gifts. A purchase by a director read for his other company. | rows to 2021: S 2.27m, A 1.95m, M 1.57m, P 0.75m, F 0.59m, G 0.13m; footnote on about two rows in three; 2019: 6,810 officers or directors file at two or more issuers; filing lag 2019 (rows): 232k within 2 days, 122k in 3 to 4, 51k later | old factor; small size; see section 3 |
| `sec_fundamentals` with 8-K items (`ZipLime__sec-8k-events`), 2004 on, minute and session, 28,010 filers | item code, acceptance minute, session; accounts; earnings calendar; industry spans | accounts `US01` to `US42`; items `ev01`, `ev03`, `ev14` (4.01, 4.02, 2.06, 5.02), `NC01` to `NC11`, `ma_evening_results` | Delisting notice (3.01), private placement (3.02), ended contract (1.02), accelerated debt (2.04), charter or fiscal-year change (5.03), vote (5.07) as signals of their own. | a year, 2010 to 2021: 3.01 957, 3.02 3,396, 1.02 1,146, 2.04 199, 5.03 2,818, 5.07 5,219, 4.02 324 | cost and borrow: the companies are thin (3.02: 16% of cases over 1m a day) |
| `sharadar` (1998 on, dead included; bought) | prices; `actions`: takeovers with terms, spin-offs, bankruptcies, delisting reason, exchange moves, SIC changes, symbol and name changes, SPAC units; `sp500`; `tickers` | momentum reruns, index changes `ev04`, `ev15`, `ev24`, `ev54`, splits `ev09`, dividends `ev10`, mergers `ef_deal_*` | Move to another exchange (new holders may buy). Change of industry code (sector funds must trade). Name change. | actions a year 1999 to 2021, all securities: exchange moves 230, SIC changes 96, name changes 183, regulatory delistings 24; common shares moving exchange 133 to 164 a year 2012 to 2021, 20% of them over 1m a day | thin and few; SIC date may not be the day it was known |
| `alpaca_minutes`, `databento`, `alpaca_auctions` | extended hours, trade count, VWAP; crosses with sizes (Nasdaq-100); auctions 2017 to 2021, 1,903 names | `IS01` to `IS12`, `NC01` to `NC11`, `P01` to `P12`, `LT35`, `ef_gap_auction`, `mo_*`, `ma_peers_at_close` | Nothing with a named payer beyond what `pressure`, `news_clock` and `intraday` asked; country and commodity fund minutes (275 of 300) were little used. | data sheets | cost: 0 to 5 bp gross against 7 to 16 |

## 2. Coins, futures, rates, abroad

| Set | Years open; contents | Asked | Never asked | Would fall at |
|---|---|---|---|---|
| `crypto_archive` | coins to 2024; minutes, funding, open interest, trades by size 2021 on, depth 2023-24, 68 dated contracts | `crypto_map` B1 to B7, K4, `coin_neutral`, `crypto_models`, `cr_*`, `co31`, `co32` | None I can name with a payer that is not in `momentum-r07` part 2. | cost; two years of depth |
| `deribit_option_trades`, `ef_deribit_expiries` | trades with `block`, side, strike from December 2024; **one open month**; 14 sampled expiry days | `ef_expiry_turn`, `ef_expiry_run`, `x_coin_straddle` | Do block buyers know the direction. | too few cases in open years (none) |
| `cr_coinmetrics` | to 2024; market value, supply, addresses, dated old states 2021 to 2024 | `cr_dilution`, `ca_float_growth`, `ef_new_holders` | Transaction count or fees against price (neighbour of the rejected address ratio). | old factor; coin ranking closed |
| `ca_hl_accounts` | 2025 and 2026 only, locked | none | not open | closed years |
| `cr_hl_state` | May 2023 to 2024 | `cr_two_venues`, `cr_gap_crowd`, others | none named | 19 months |
| `futures_proxies`, `futures_ext` | to March 2024 and September 2025; by contract with carry | `xa_trend`, `xs_premia`, `multi_premium`, team G | closed by the owner (trend, carry) | closed |
| CFTC, in `futures_proxies/clean/cot_*` | legacy 1986 on; disaggregated; **financial by group (dealer, asset manager, leveraged) June 2006 on** | `co18` (bitcoin), `P12` (legacy totals, five funds: S&P, Treasuries, gold, oil, euro), `ca_position_changes` (goods) | Asset managers against leveraged funds in currencies, Treasury and share index futures. 29 markets with 400 weeks or more to 2021, 20 with 790. | no published size found (`r07`); few separate cases; for bonds and indices it is the market |
| `mo_minutes_ground`, `ef_fx_minutes` | currencies, two foreign indices, oil, gold by the minute to 2021 (part set aside unread by `momentum-r12`'s own door) | `ef_gotobi_fix`, `momentum-r12` (learned trend) | Month-end currency hedging into the London 4pm fix (`M32`: listed, dropped for want of data and few cases, never run). | 12 dates a year; money without a loan |
| `boe_curves`, `bund_curve`, `jgb_mof`, `ust_gsw` | daily curves 1974 or later | `EA16`, `EA39`, `x_treasury_curve_carry`, `LT32` | Carry and roll-down across four countries (needs bond futures). | closed (futures carry) |
| `jkp`, `osap` | published portfolios, gross | `eq_composite`, `loser_eom`, team G, `ml_signal_crowd` | nothing tradable | everybody knows it |
| `macro_vintages` | unemployment outside the US to 1998 | `search_portfolio` | nothing | too short |
| `cboe_indices`, `cboe_putcall`, `cboe_vix_futures` | put and call 1995 to October 2019 including VIX options | `VO01` to `VO11`, team E; **put and call never loaded** (`N20`, `idea_w2_15` never run) | VIX option buyers as early hedgers. | is the market; no live feed |
| `etf_daily` | 1,454 funds, living only for cross sections | `EA*`, `IN*`, books | nothing new found | old factor |
| `de_midcaps`, `intl_stocks` | survivors only | `tech_momentum`, `risk_layer` | unusable while the dead are missing | data |
| `eu_funds` | eight funds to 2021 | `europe_smallcap_filter` | nothing | too small |
| `worldbank_pinksheet` | monthly averages | none | averages contain future days | data trap |
| `long_history` | indices, gold, bonds, countries | `LT29`, filters | nothing new found | is the market |

I did not open for this round: `french`, `fx_rates`, `index_daily`, `index_changes_zenodo`, `calendars` beyond file names, `aqr`,
`upbit`, `coinbase`, `kraken`, `bybit`, `hyperliquid_perps`, the `ma_gmx`, `ma_pool_house`, `ml_*`, `cr_*trades` sets.

## 3. The eight best never-asked questions, in order

Order = my judgement of payer plus case count plus price cover. **None has a measured size here**, except number 3 (from a paper the
desk read). Papers I name "from memory" were not opened.

Searches: (a) `research_center.py search`, (b) and (c) grep over knowledge base, search files, idea cards and department notes with
two wordings. A hit of the search tool on two loose words is not counted as a hit.

### 1. Routine sellers who go quiet

- **Who, why:** an officer or director who sold in the same calendar month three years running and this year does not. He sells for
  cash or spread of risk by habit; skipping means he thinks the price is low or good news is due. Payer: who sells then.
- **Seen:** absence of a code S by a person who still files that year; certain two business days after that month ends.
- **Hold:** long, one to three months, against shares of like size and past return.
- **Cases (2016 to 2021):** 1,016 to 1,493 silent person-months a year, 825 to 1,130 company-months (expected sales: about 3,000).
- **Prices:** 97% of company-months priced, 91% over 1m dollars a day, 73% over 10m.
- **Against:** sellers also fall silent after a fall (that is momentum or reversal in another coat); ended or changed 10b5-1 plans;
  I know of papers on insider silence only vaguely (from memory, author not checked), so it may be published and gone.
- **Searches:** "insider selling stops routine" (only `ev56`, which is about purchases); "stop selling|insider silence|sales that
  stop": 0; "routine sell": one card, `ef_big_holder_sale`, not this question.
- **Would fall at:** old factor, or size.

### 2. Officers who exercise options and keep every share

- **Who, why:** an officer pays the exercise price and often the tax from his own money and sells nothing. He could have waited;
  he prefers the share now (dividends, holding period, view).
- **Seen:** code M or X with no S, F or D by him within ten days either side; Form 4 within two business days, but "kept" is
  known only after the ten days.
- **Hold:** long, three to six months.
- **Cases:** officers 1,900 to 2,400 person-days a year 2012 to 2021 (with directors 5,800 to 7,000; 3,000 to 4,000 company-days).
- **Prices:** officer cases 93% priced, 60% over 1m a day, 31% over 10m.
- **Against:** many exercises are forced by an expiring option (filter on the expiry date in the derivative table, not counted by
  me); tax-timing reasons; held in net terms by broker accounts we do not see.
- **Searches:** "option exercise hold" (nothing on it); "exercise..hold|exercise without sell": 0; "retain shares|exercise..keep": 0.
- **Would fall at:** size after cost in the thin part; forced exercises diluting the signal.

### 3. Month-end currency hedging into the London fix

- **Who, why:** equity managers reset currency hedges at the last London 4pm fix of the month; a country whose shares rose gets its
  currency sold. They trade at the fix because they are judged by it.
- **Seen:** the month's relative index move, known before 15:00 London on the last business day.
- **Hold:** short the currency of the rising market for the fix hour, optionally the reversal to noon next day.
- **Size (the desk's own reading, `momentum-r06_markets.md`):** Melvin and Prins, 10 currencies, 2004 to 2012: 10% relative rise,
  minus 14 bp in the hour. Draft paper; after 2015 not measured there.
- **Cases:** 12 dates a year; currencies on one date move together. Minute data to 2021 for the dollar pairs.
- **Against:** window widened in February 2015; about 12 trades a year, typical move a few bp; without a loan it is well under 1% a
  year (my arithmetic).
- **Searches:** "fix hedging month currency" (no card); "month-end..fix|WMR|4pm fix": `M32` and reading notes only; "M32": listed as
  falling on (b) and (d), not run.
- **Would fall at:** money, and too few cases.

### 4. Insider gifts of shares

- **Who, why:** an officer chooses when to give; a gift before a fall is worth more for tax than one after it.
- **Seen:** code G, disposed. Acceptance time: median 4 days after the gift, 57% within 5 days, a quarter later than 24 days (gifts
  could wait for Form 5 before 2023).
- **Hold:** as an exclusion or a short of one to three months; long-only use only by leaving the name out.
- **Cases:** about 4,000 to 5,500 person-company-days a year 2012 to 2021.
- **Prices:** 95% priced, 84% over 1m a day, 65% over 10m.
- **Against:** needs a borrowed share to earn; gifts bunch at year end (everybody knows the day); published (Yermack 2009, from
  memory); the useful timing sits partly before the filing.
- **Searches:** "insider gift shares" (no hit on gifts); "gifts of stock|insider gift|charitable": 0; "Yermack|donat": 0.
- **Would fall at:** borrow, or "gone before it is public".

### 5. Asset managers against leveraged funds in financial futures

- **Who, why:** asset managers hedge or hold by mandate, leveraged funds follow prices; a crowded leveraged side must get out when
  it turns. Payer: the late crowd.
- **Seen:** weekly report, positions of Tuesday, public Friday 15:30 (holidays later; the table has an `available` date).
- **Hold:** one to four weeks; currencies are the clean case (spot from `fx_rates`, cost tiny).
- **Cases:** 793 weeks from June 2006 to 2021, 8 major and 3 other currencies, 4 Treasury and 4 to 5 index markets, strongly linked.
- **Against:** `momentum-r07`: no size found for any condition; `P12` on legacy totals gave little (t 1.1); position extremes may
  just be past price.
- **Searches:** "leveraged asset manager positioning currency" (only `x_fx_carry`, price carry); "non-commercial|lev_long|
  cot_financial": `P12` and data notes only; "currency..positioning|COT..currency": 0.
- **Would fall at:** few separate cases; old factor (momentum).

### 6. Many managers newly hold puts

- **Who, why:** a manager pays a premium to be short or protected; many starting at once may know of trouble. Or they hedge.
- **Seen:** `put_call` rows, public up to 45 days after quarter end (use `knowledge_date`).
- **Hold:** exclusion from a long book, one quarter.
- **Cases:** 357 securities a quarter with puts at 20 or more managers, 2,118 with 5 or more (levels; the "newly" subset not counted).
  2014 to 2021, 32 quarters. Price cover not counted; large names.
- **Against:** stale; the reported value is the underlying, strike and term unknown; the direction of a put position's motive is unknown.
- **Searches:** "put holdings institutions stock" (no card); "13F..put|put_call": one round note; code: the only 13F build drops them.
- **Would fall at:** stale, and no direction.

### 7. Delisting notice: holders who may not keep the share

- **Who, why:** on a notice of failing a listing rule, some holders must or want to leave at any price.
- **Seen:** 8-K item 3.01 with its minute (also covers voluntary transfers, which must be told apart by what follows).
- **Hold:** long a rebound some days later, or avoid.
- **Cases:** about 950 filings a year (2010 to 2021).
- **Prices:** 90% priced, only 24% over 1m a day, 11% over 10m: about 200 tradable a year.
- **Against:** thin and cheap shares, high cost; no item text to separate kinds; short side needs borrow.
- **Searches:** "delisting deficiency forced selling" (no share card); "delisting notice|3.01": small-cap research line uses it as an
  outcome, coin files; "deregist|listing standard|compliance notice": 0. It was counted into "fall with 8-K" (`ev03`) with all items.
- **Would fall at:** cost.

### 8. A director's purchase read for his other company

- **Who, why:** a director who buys at one board also sits on another; what he learns about demand or credit applies to both, and
  watchers follow only the company named in the form.
- **Seen:** code P at company A by a person who filed for company B in the past year; acceptance time.
- **Hold:** B (same industry only, to be set in advance), one to three months.
- **Cases:** 2,200 to 2,980 purchasing person-months a year with another seat 2012 to 2021, touching 3,000 to 3,800 company-months
  (includes holding companies and their subsidiaries, which must be removed).
- **Prices:** other-company cases 81% priced, 58% over 1m a day.
- **Against:** no stated reason the purchase at A says something about B; fund people on many boards are not directors in this sense;
  likely the industry's own move.
- **Searches:** "interlocking director purchase" (`ma_insider_small`, own company only); "interlock|several boards|director
  network": 0; "board seat": 0.
- **Would fall at:** size (weak link).

**Left out of the eight:** fund short positions and fiscal-year-end selling (9 quarters, best revisit when the window is longer);
private placements (thin); exchange moves (about 30 tradable a year).

## 4. Looks unasked, but was asked under another name

| Question | Already there |
|---|---|
| Insiders that are not routine | `ev56`, `LT12` (purchases only) |
| Dated futures never used | `co31`, `co32` |
| Fall or rise with or without company news | `ev03`, `NC01` to `NC05`, `ca_fall_without_news` |
| Auditor change, restatement, write-down | `ev14` C (4.01, 4.02, 2.06) |
| Vesting and tax sales from footnotes | `ca_tax_sales` |
| Large outside holder sells | `ef_big_holder_sale` |
| Shares sold by funds with outflows; expected flows | `HO11`, `SL4`, `P11` (expected-flow form named in sources, not run) |
| Crowded speculators in futures | `P12`, `ca_position_changes`, `co18` |
| Currency month-end | `M32` listed (here number 3: never run) |
| Put and call ratio | `N20`, `idea_w2_15` listed, never run |

## 5. Not checked

No paper was opened, so no size for numbers 1, 2, 4, 6, 7, 8. Derivative-table expiry dates and 10b5-1 marks were not counted for
numbers 1 and 2. Price cover counts companies by the filer number in the bought ticker table (matched to the most traded share of the
company). The insider counts keep the first version of each transaction and officers or directors only.
