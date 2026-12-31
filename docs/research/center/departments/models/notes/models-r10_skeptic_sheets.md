# models-r10: the skeptic on the twelve sheets

31 December 2026, before any look. No return of any rule computed, no signed mean printed. **C** = computed here (counts and costs only), **R** = read, **S** = suspected.

## The "must" faults, worst first

1. `ca_short_ban`: membership of later years (the code named has no S&P 1500 filter).
2. `ca_home_market_closed`: cost a third or less of what the desk charges such funds.
3. `ca_korea_arrival`: the comparison is not the card's and two sets of cases are named.
4. `ma_cheap_winners_fund`: monthly series against the scale already accepted (yearly).
5. R6 (cards 1 and 7 most): thin shares charged the kind spread after 2003.
6. `ma_calm_profit_loan`: "unmarked" is wrong in substance; this can change the round's word.

## Per card

**6. `ca_short_ban`: MUST.** The sheet says "S&P 1500 share, cases as in `r08_ban.py`". That program takes every common share that has a minute file (R, `r08_ban.py`: `have = set(os.listdir(...bars))`, no membership), and the files are of companies that were members at some time, later joiners included.
C: of 16,901 trigger days 2017 to 2021 with a minute file, only 73% were in S&P 400, 600 or Russell 1000 on the day (an upper bound for the S&P 1500; 55% in 2021). A share bought on a crash because it later joins an index is look-ahead.
Repair: membership as of the day (`sp500.parquet` of sharadar, S&P 400 and 600 of `us_panel`) for the rule **and** the comparison.
May: the 9% comparison is fair when there is no effect, but about three quarters of its cases are the rule's own (R, 16,142 against 4,962), so the second line is close to a coin toss even for a true effect. Say it beside the result.

**12. `ca_home_market_closed`: MUST (cost).** 1.2 bp in and 2.1 out are the quotes of the 34 large paper funds (`cost_check.md`). For funds like these the desk's rule is **5 bp a side from 20 million dollars a day, 8 below** (R, `rounds/models-r08.md` line 52); the card says 6 to 8 bp a night. The "own estimate" never bites: C: middle 0.6 bp, highest 2.6 for the 20 funds, 2016 to 2021.
Repair: charge 5 or 8 bp a side by the fund's dollars, double beside it.
May: name the columns `adj_open`, `adj_close`. Raw `open` over an ex-date pays the short the dividend, and these funds pay in mid and late December, at the holidays (R, `etf_daily` has both; EWH 16 December 2019). The estimate file lies in `nl_results/center/ml_funds_wide/`, not in `ext/`. Minute bars are raw: take the move to 15:40 against the same day's raw close.

**3. `ca_korea_arrival`: MUST, two.** (a) Comparison: coins with the nearest return from the start of the listing day **to the entry**. The entry comes after a lower close, so that return has lost the jump; the matched coins may be quiet ones whose "highest since the listing day" stop sits just above the entry. The card says "other coins that jumped as far without such news".
Repair: match on the highest price from the start of the listing day over the day's first price, then the same stop and hours.
(b) "First won market" and "cases as in `r07_count.py`, about 62" are different sets: the saved cases of the program count a second exchange again. C: 74 cases against 68 to 2024 before the lower-close condition.
Repair: say first won market only (the card) and drop the 62, or say the opposite, now.
May: "stop or next open" means the open of the hour that touched the stop (code) or of the hour after; write the code's. Say whether the market leg pays funding.

**9. `ma_cheap_winners_fund`: MUST.** Section 3 of the round page, accepted before the draw: "for rules with one decision a year, the year". R1 and R4 give this card 108 months with five lags instead of 9 years. The two can give different t; the builder must not have both.
Repair: test on nine yearly figures (Student, 7 degrees of freedom with the slope), months beside; or the head changes section 3 before the look, openly.
May: take both years' earnings a share from the columns of the **same** filing; across two filings a split reads as a fall of earnings and drops the strongest risers.

**R6, and so `ml_us_thin_shares` and `ma_offering_short`: MUST.** Below 2 million dollars a day the sheet takes "the scaled means", with 0.42% only "before 2003". The file named calls the scaled means **the kind reading** and 0.42% the careful one (R, `models-r05_thin_counts.md`); the desk's own auctions gave 0.22 to 0.25% where covered and 0.79% was charged elsewhere. R6 itself and the card ask the upper end. For 2012 to 2021 the sheet would charge 0.11 to 0.27%.
Repair: the larger of 0.42% a side and the table in every year.
`ml_us_thin_shares` otherwise **stands**. `ma_offering_short` otherwise stands; may: define "same class" for the 5% fall and "without any notice" (no 8-K at all, sessions t-3 to t only).

**11. `ma_calm_profit_loan`: MUST (the mark).** The rule may stand, but 1963 to 1975 are not years nobody found it on: profitability (Novy-Marx 2013, Fama and French five factors) and low volatility (Ang and others 2006) were all established on samples that start in July 1963 (S, from memory, not looked up). The head's two "unmarked passes" exist for exactly this.
Repair: call it **marked**. The look itself stands.

**2. `ef_deposit_rank`: stands**, two words to fix before (may): the comparison's "past seven days" with or without day d (the saved column `past` is without); 6.6 bp on "four trades" of half a stake each is 13.2 bp of the stake a week, not 26.4. The 24 blocks instead of months depart from section 3, openly.

**8. `mo_gap_dial`: stands**, may: French gives two "average of prior returns" tables, equal and value weighted (R, lines 5024 and 6226 of the 25 file); name one now, it decides which months are wide. S: the printed article of 2022 may report years after 2012; if so the mark changes.

**4. `ma_formulas_worldquant`: stands.** Dead members have bars with a volume-weighted price on 94 to 98% of their days (R, `alpaca_daily/QUALITY.md`). Lag, cost and comparison are in order.

**5. `mo_industry_companies`: stands.** Today's industry code is missing for only 2 to 4% of shares, dead or alive (C).

**10. `ma_sold_breakouts`: stands.** Zones come from row t-1 and the bar of t, fill at t+1 (R, `levels.py`). May: the comparison matches the return only, not the heavy volume, so it cannot tell the level from the volume.

## Attacks that failed

Look-ahead in the eight inputs of card 1, in the gap's timing (prices to m-2) and in the level signals: none found. The touched-9% comparison of card 6 is not tilted for or against the rule when there is nothing.

**Verdict on the sheets: stands with these limits; the six "must" repairs go in before the first look.**
