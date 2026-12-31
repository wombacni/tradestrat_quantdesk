# models-r10: the twelve sheets

Written and repaired 31 December 2026, before any of the twelve was computed. Drawn by `r10_draw.py` from commit 2b59d480 ([list](models-r10_draw.txt)); no card was swapped, no data are missing. Order: that of the draw.
Files are in `$QUANTDESK_STORE/ext/`. "Close" is the closing price of a session; t is the session whose data the signal uses.

## Rules for all twelve

**R1. Money.** Every look gives one series: profit and loss **by calendar month**, positions marked to market daily, on a fixed stake that is never raised or lowered by gains. A month in the span without a position counts as zero. Fully paid, no loan (but for card 11, which is about the loan).
**R2. Lead.** Each dollar held long costs the T-bill rate (`fx_rates`, DGS3MO; before 1982 the bill of `french`). Each dollar sold short brings minus the share's return and **no** interest: that is the interest a small account misses. Loan fee and trading cost come off. What is left is the lead over T-bills.
**R3. Which lead is tested.** *N*, neutral or hedged: the lead of R2. *L*, only long: what is left of it after the yardstick at the same exposure (intercept of the monthly lead on the yardstick's monthly lead; the slope is known only afterwards, which is right for a judgement and is no hedge). *D*, a dial: rule less yardstick, month by month.
**R4. Pass.** t of the monthly tested lead above the one-sided 5% point of Student's distribution (months less one, with a slope less two), **and** the second line, "hurts", above zero as a plain mean. Error: plain for monthly figures; with five lags (Newey, West) where a position is held longer than a month (cards 1 and 7). Card 9 decides once a year and is judged on its yearly figures, as the round page says; card 2 on its 24 blocks. Ratio = mean over scatter, a year.
**R5. Cost once decides,** double cost and the figure without the best year stand beside it and decide nothing.
**R6. Cost a side,** half spread, upper end of what the desk has on file. *Now:* the 75th percentile of `cost_check.md` (large shares at the close 2.6 bp, small ones 7.8, small ones in the session 18.4, morning after an event 22.2, funds at 15:50 1.2, funds at 09:35 2.1). *US shares by year* (`models-r05_costs_borrow.md`, larger of its readings), bp a side:

| | 1999-2000 | 2001-02 | 2003-05 | 2006-07 | 2008-09 | 2010-21 |
|---|---|---|---|---|---|---|
| A, rank 1 to 500 by dollars | 20 | 12 | 5 | 3.5 | 6 | 3 |
| B, 501 to 1,000 | 35 | 20 | 8 | 5.5 | 10 | 5 |
| C, beyond, from 2 million dollars a day | 60 | 35 | 15 | 12 | 22 | 11 |

Below 2 million a day, all years: the larger of 0.42% and the scaled mean of `models-r05_thin_counts.md` for the year and the dollars. Index fund: 1.3. *Before 1999 nothing is measured:* today's figure for large shares is charged and said so.
**R7. Loan fee a year:** easy shares 0.29%, the dearest tenth 5.7% (means of `models-r05_costs_borrow.md`). Shares that could not be borrowed at all are not known.
**R8. Shares on `sharadar/panel`:** common shares, main line of a company, on an exchange, endings booked by reason (`sharadar_reason_v1`), marked false prices never a signal or a fill, "dollars" = middle of 63 sessions, Nasdaq before 2004 divided for double counting as in `r05_thin.py`. Nothing after 31 December 2021 is on file there.
**R9. Accounts with places.** Places are filled in the order the signals come; signals of one moment beyond the free places by lot (seed 20261231). An unused place earns its T-bill, so its lead is zero.
**R10. Few months.** A look with fewer than twelve months with a position is still a look and counts as no pass. A reserve comes in only if a file turns out to be missing, before any return is seen.
**R11. Source.** "Marked" = fewer than four open years lie outside the years in which the source found it.
**R12. Order of work.** Program with a test on made-up data (a planted effect is found, a look-ahead trap is caught), dry run that prints counts only, then one run. A fault found later is mended openly and counted as a further look.

---

## 1. `ml_us_thin_shares`

- **Rule.** Last session of each month (t): common shares that trade 0.1 to 2 million dollars a day in prices of 2021, from 2 dollars, a year on file (`thin()` in `r05_thin.py`). Score: equal mean of the eight inputs in `r05_count.inputs`, as they stand (strength of 12 months less the last, the same by even path, last month times activity, calm, largest days after good markets, nearness to the high, years 2 and 3 turned round, same month of earlier years), each scaled by its scatter. Hold the best sixth; a share leaves when it falls out of the better half or off the list, then the best not held fill up; equal stakes at entry, topped to equal once a year in January. Filled at the close of t+1. *Equal weights instead of a fit: no training years, nothing to choose.*
- **Data, years.** `sharadar/panel`, `sharadar/clean/funds` (IWM). Sources end in 2011. **Look: 2012 to 2021, 10 years. Unmarked.**
- **Cost.** Table for thin shares by year and dollars, on every trade; the hedge 1.3 bp, renewed monthly.
- **Tested: L against IWM** (the card's own form "with a future on the Russell 2000"). **Hurts:** the whole list in equal stakes, renewed once a year at the same cost, so that the bounce of thin prices does not lift it; the book's mean month must be higher.
- **Program:** `r10_shares.py thin`.

## 2. `ef_deposit_rank`

- **Rule.** Day d (UTC): coins on Ethereum with a perpetual above 10 million dollars a day and at least three senders of kind `one-way`. Reading: their dollars sent to exchanges on d over the coin's 30-day middle trade, as a rank; the ranks of the day's return, the day's trade over its middle, the seven days before d and the swing are taken out by one regression across the coins of that day. Sell the highest fifth short, buy the lowest, half the money each, equal stakes, at 01:00 UTC of d+1, seven days. The column `back` (does it leave again) looks two days ahead and is not used.
- **Data, years.** `ef_eth_flows/step2_drawn_.parquet` (48 days with a complete reading, 24 blocks, February 2021 to November 2024), `crypto_archive` hourly perpetuals and funding. No source ranks coins this way. **Unmarked.** The two days of a block are averaged: **24 separate weeks are all there is, about half a year of money at work.** The error is taken over the 24 blocks and the ratio with the root of 52. A true ratio of 1.0 would be seen in about 17 of 100 cases, 2.0 in 40: a no here says almost nothing. It runs all the same, as ordered.
- **Cost.** 6.6 bp a trade all in (`cr_patient_orders`, hurried), on all money in and out: 13.2 bp a week; funding as paid.
- **Tested: N. Hurts:** the same coins and days ranked by the seven days before d alone (best fifth sold, worst bought); deposits may be last week's gain in disguise.
- **Program:** `r10_coins.py deposits`.

## 3. `ca_korea_arrival`

- **Rule.** As written on the card and fixed in `r07_scatter.py`, `case()`: first won market of a coin, at Upbit or Bithumb, whichever came first (one case a coin), if its Binance perpetual is at least 30 days old; after the first lower close at 00:00 UTC (listing day or one of the next two) sell the perpetual one hour later, out after three days, stop at the highest price since the listing day began, at most 25% above entry; a stop is filled at the worse of the stop and the opening price of the hour that touched it. Five places of a fifth.
- **Data, years.** `ca_listing_dates` and first won bars, dates as in `r07_count.py` (its "first won market anywhere", 68 cases before the condition of a lower close); hourly bars and funding. **January 2021 to December 2024, both exchanges.** The source's table covers Upbit in the same years. **Marked.** (Bithumb alone is shown.)
- **Cost.** 11.3 bp a side: fee 5 and the half spread that 95 of 100 cases stay under in the hour of hurried buying, 6.3 (`crypto-r02_climax_arithmetic.md`); funding as paid.
- **Tested: N, against the market:** the short with the same money long in all perpetuals above 10 million dollars a day in equal parts over the same hours (it pays its funding, but no cost: it is a yardstick). A short of coins must not pass because coins fell. **Hurts:** the five other coins whose rise from the first price of the listing day to their highest price before the entry is nearest ("jumped as far"), sold at the same hour with the same stop rule; mean case against mean case.
- **Program:** `r10_coins.py korea`.

## 4. `ma_formulas_worldquant`

- **Rule. One book out of all formulas, none looked at alone.** The 101 formulas of the paper's appendix, read by a parser from its text, less number 56 (needs market value): 100. Each day t, each formula gives a value a share; its rank across shares, less the mean, is its position, scaled to one unit; a missing value is no position. The 100 positions are added with equal weight, and the sum scaled to half the money long and half short. Filled at the close of t+1 (the paper trades its delay-1 formulas during the day after), rebalanced daily, only the net is traded.
  Readings fixed now: `adv` in shares, because the formulas compare it with `volume`; `min`, `max` of two series side by side, element by element; lengths rounded down; `signedpower` keeps the sign; industry groups sector, two-digit and three-digit SIC; prices on one basis from the first day on, never scaled by later splits.
- **Data, years.** `us_panel` (S&P 400 and 600 as of date, from 5 dollars and 2 million a day, about 1,000 names), `vwap` from `alpaca_daily`. 2016 warms the windows. **Look: 2017 to 2021, 5 years.** Paper 2010 to 2013. **Unmarked.**
- **Cost.** 7.8 bp a side on the net traded money; loan 0.29% a year on the short half.
- **Tested: N. Hurts:** the plainest rule of the kind, last five days' return turned round, same shares, ranks, fill and cost.
- **Program:** `r10_formulas.py`; the text of the formulas stays out of the repository (they belong to WorldQuant), its hash goes into the output.

## 5. `mo_industry_companies`

- **Rule.** Last session of each month: rank the published US industries by the mean of their ranks over 1, 3, 6, 9 and 12 months, last month included. In each of the best five buy the three common shares with the most dollars traded; 15 equal parts, renewed monthly, filled at the close of t+1. *48 industries instead of 49, because the share list carries the code of the 48.*
- **Data, years.** `french` 48 industries, value-weighted, monthly; `sharadar/panel`; codes from `tickers.famaindustry` (today's code, a known fault, the same for the rival). Source 1963 to 1995. **Look: January 1999 to 2021, 23 years. Unmarked.**
- **Cost.** Table A to C by rank and year.
- **Tested: L against SPY,** the card's yardstick. **Hurts:** the three most traded companies of all 48 industries in equal parts, same day, same cost.
- **Program:** `r10_shares.py industry`.

## 6. `ca_short_ban`

- **Rule.** Member of the S&P 500, 400 or 600 **on that day** (`sharadar/clean/sp500`, `us_smid_universe`; `r08_ban.py` had no such filter), from 5 dollars and 5 million a day (20 sessions to t-1). The first minute in which it trades 10% under yesterday's close is the signal; bought at the open of the first bar two minutes later or, if trading is paused, the next bar; sold at the last price of the session. Five places of a fifth, in order of the minute. Cases with the signal after 15:55 are left out.
- **Data, years.** `alpaca_minutes`, cases as in `r08_ban.py`. Paper 2011 to 2013. **Look: 2017 to 2021, 5 years. Unmarked.**
- **Cost.** 22.2 bp for the entry, 3.5 for the closing auction (half of the desk's 7).
- **Tested: L against SPY,** here SPY over the same minutes with the same money (exposure one, because the hours differ by case). **Hurts:** every such member bought two minutes after it first touched 9% under yesterday's close, whether or not it went on to 10%, same places and cost; mean case against mean case. *The card names shares that stopped between 9 and 10%. That they stopped is known only in the evening and would make the rival unbeatable; that group is shown and decides nothing. About three quarters of this rival are the rule's own cases, so the second line is weak; the first decides.*
- **Program:** `r10_minutes.py ban`.

## 7. `ma_offering_short`

- **Rule.** The card's stand-in, as in `r03_count.py`: a company notice (8-K) with items 1.01 and 8.01 and without 2.01 or 2.02; the first session whose close comes after it (t) brings a fall of 5% or more against shares of like trading; one case a company in 252 sessions. Shares outside the S&P 500, beyond rank 1,000 by dollars, from 2 dollars and 0.5 million a day. Sold short at the close of t+1, the same money long in IWM, bought back after 120 sessions, or at the next close after the share has doubled. Fifty places, each 1% short and 1% long.
- **Data, years.** `sec_fundamentals` 8-K items (August 2004 on), `sharadar/panel`. Source 2008 to 2021, only 3.3 years lie outside. **Look: 2005 to 2021, 17 years. Marked.**
- **Cost.** Table C, below 2 million the thin table; loan 5.7% a year (young, small, just diluted: the dearest tenth).
- **Tested: N. Hurts:** shares of the same class (outside the S&P 500, beyond rank 1,000, same least price and dollars) that fell 5% or more on the same day with no company notice of any kind from t-3 to t, up to five nearest by the size of the fall, sold the same way; mean case against mean case.
- **Program:** `r10_shares.py offering`.

## 8. `mo_gap_dial`

- **Rule.** Gap = published past return (value-weighted average, months -12 to -2) of the highest less the lowest strength fifth, mean over five size groups. For month m it uses prices to the end of m-2, so it is known a month ahead. If it lies in the widest fifth of its own history since 1927 up to that month, hold the index in month m, else the top tenth by strength.
- **Data, years.** `french`: 25 portfolios by size and strength with past returns, 10 by strength, market. Paper 1926 to 2012. **Look: 2013 to 2021, 9 years. Unmarked.** Published portfolios are bought at the price that forms them; that is the same for rule and yardstick.
- **Cost.** 2.6 bp a side: 35% of the winners renewed a month (Novy-Marx, Velikov, on file), the whole book at a switch.
- **Tested: D,** against the card's yardstick, the same average share of winners held all the time (share taken from the look itself, renewed monthly). **Hurts:** the index at the same exposure (intercept above zero).
- **Program:** `r10_published.py gap`. If the gap never enters its widest fifth in these years the look has nothing to show and counts as no pass (R10).

## 9. `ma_cheap_winners_fund`

- **Rule.** Last session of December: common shares with a market value above 175 million dollars (shares outstanding of the last filing times price), price under 1.5 times the sales of the last full year on file, earnings a share above those of the year before (both years from the same filing, so that a split is no fall), up over three and over six months; the 50 with the highest twelve-month rise, equal parts, filled at the close of t+1, held a year. *December, because the card says once a year and names no month.*
- **Data, years.** `sec_fundamentals` by the hour a filing was accepted, `sharadar/panel`. Small companies are on file from 2012. **Look: purchases of 2012 to 2020, returns 2013 to 2021, 9 yearly figures (Student with 7 degrees of freedom).** The funds behind the card lived in these years. **Marked.**
- **Cost.** Table B and C by rank.
- **Tested: L against SPY** (the head rejected it because it made what the S&P 500 made). **Hurts:** all companies above 175 million that have the figures, equal parts, bought the same day, same cost.
- **Program:** `r10_shares.py cheap`.

## 10. `ma_sold_breakouts`

- **Rule.** Signal `break` of `levels.py`, unchanged: close of t above the upper edge of a resistance (three turning points within one daily range in 60 sessions, no close beyond), with volume above the 50-session mean; silent for 10 sessions in that share. Class: outside the S&P 500, rank 501 to 1,500 by dollars, from 5 dollars. Sold short at the close of t+1, bought back at the close ten sessions later, the same money long in IWM. Fifty places, each 1% short and 1% long.
- **Data, years.** `sharadar/clean/stocks` (open, high, low, close, volume), `sharadar/panel`. Found by the desk on 2017 to 2021. **Look: June 2000 (first full month of IWM) to 2016, 16.6 years. Unmarked.**
- **Cost.** Table B and C of the year: dear to 2002, as it was; loan 0.29% a year.
- **Tested: N. Hurts:** shares of the class with the nearest return on day t that did not cross a level, one for each case, sold the same way; mean case against mean case.
- **Program:** `r10_shares.py breakouts`.

## 11. `ma_calm_profit_loan`

- **Rule.** Half in the most profitable fifth (operating profit over book value), half in the calmest fifth (variance of 60 days) of the published value-weighted portfolios: large companies carry them. Renewed to half and half monthly. 1.5 dollars of shares for each dollar of own money, the loan at T-bill plus one point.
- **Data, years.** `french`, portfolios formed on OP and on VAR, from July 1963. The desk read a like book from 1976 on, and another measure of profit alone over 1965 to 1989 (`check_long.py`). The paper runs from 1976, but the two parts, profit and calm, were established on samples that begin in July 1963 (skeptic, from memory; I agree). **Look: July 1963 to December 1975, 12.5 years. Marked.**
- **Cost.** Nothing is measured for these years: today's 2.6 bp a side, 5% of the profit half and 25% of the calm half renewed a month (my estimate); fixed commissions of that time, about ten times dearer, shown beside.
- **Tested: L against the market** of `french`, after the loan. **Hurts:** the market itself on the same loan terms up to the same exposure. It is the softer of the two, so the first condition decides alone.
- **Program:** `r10_published.py calm`.

## 12. `ca_home_market_closed`

- **Rule.** 20 country funds with their home index (`r01_scatter.py`, `HOME`). A case is the last US session before the home market opens again after at least one weekday without a home price. Move since the last home close, seen at 15:40 New York time: Asia and Australia from the US close before the last home session, Europe from 11:30 of it, America from its close. SPY's move in the top fifth of its moves of the same length over the past 250 sessions and the fund up: sell the fund; bottom fifth and the fund down: buy. In at the close, out at the next US opening price. Ten places of a tenth. *The days of closure come from the calendar; here they are read from the missing index days, which also holds some gaps in the data: noise against the card.*
- **Data, years.** `alpaca_minutes` for 15:40, `etf_daily` for close and open (both adjusted, so that a short pays the dividend; the move to 15:40 against raw prices), `index_daily`. No study of holidays exists. **Look: 2016 to 2021, 6 years. Unmarked.**
- **Cost.** Each side the largest of 2.1 bp (funds at 09:35), half a cent over the fund's price, and its own estimate of the year (`nl_results/center/ml_funds_wide/spread_estimates.parquet`; for these 20 funds 0.7 bp in the middle, 2.6 at most). Loan 1% a year from 100 million dollars a day, 2% from 20, 3.5% below (`models-r08`). *The skeptic asks for 5 bp a side, 8 for thin funds, the rule of `models-r08`. That rule was assumed, not measured; the order says measured. It is shown beside.*
- **Tested: N, against the market:** the position less SPY over the same night in the same direction (exposure one). **Hurts:** the same rule on ordinary days of the same funds, with one night since the last home close; mean case against mean case.
- **Program:** `r10_minutes.py home`.

---

**Marked:** 4 (`ca_korea_arrival`, `ma_offering_short`, `ma_cheap_winners_fund`, `ma_calm_profit_loan`). **Unmarked:** 8.
**Skeptic, one reading** ([note](models-r10_skeptic_sheets.md)): six faults that could change a verdict. Five are repaired above as asked; the sixth, the cost of the country funds, in part (card 12 says why).
**Years at work:** 10, 0.5, 4, 5, 23, 5, 17, 9, 9, 16.6, 12.5, 6. With nothing in the lot 0.6 passes are expected at most.
