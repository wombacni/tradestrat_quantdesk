# models-r10: the urn

All 100 cards with `status: rejected` on 31 December 2026, sorted by the rule of point 1 of the order before any draw and without a look at a price. **60 in, 40 out.** The file that counts is [`models-r10_urn.csv`](models-r10_urn.csv); this table is made from it.

**How I read the rule.** In doubt in. "Too small", "cannot be seen" or "expected about zero" put nobody out. Open means: US shares, funds and futures to 31 December 2021, coins to 31 December 2024. A card is in if a part of the open years was never read *for this rule*, also when its data were read for others; the years named are those left for the look. A missing side input leaves a card in when a plain stand-in lies in the store (said in the row), and puts it out when the missing thing is the rule itself. The years are my estimate from the cards and the data index; the sheets fix them.

## Out: 40

**(a) no rule that could be traded: 3**

| Card | Why |
|---|---|
| `ca_slow_links` | a collection of five headings without a rule; the plain forms were screened (EA06, EA68, P09, co11, K1) |
| `ma_step_trial_shares` | asks for the reason behind another rule; the trial ended in 2018, nothing to trade |
| `ml_risk_settings` | judged by the error of a forecast of swing; no book, nothing to trade |

**(b) no data in the store on open years it has not read: 30**

| Card | Why |
|---|---|
| `ca_bond_sales` | Japan's auction dates are not in the store (request refused); the US years before and after 2009 were read by ev20 |
| `ca_fall_without_news` | the dated news is not in the store (request refused), and it is the whole rule; the fall alone was tested (ev03) |
| `ca_float_growth` | token transfers over whole spans are not in the store (request refused); 96 drawn days cannot show 90 days of growth |
| `ca_foreign_night` | market exists only from November 2025 on, all closed |
| `ca_gambler_index` | number of shares of the levered funds is not in the store and may not be loaded |
| `ca_money_of_winners` | accounts only from September 2025 on, all closed |
| `ca_night_bids` | market exists only from late 2025 on, all closed |
| `ca_perp_carry_home` | share contracts only from late 2025 on, all closed |
| `ca_spac_trust` | money in the trust and deadline are not in the store; the wave of 2020 and 2021 was paid out in closed years |
| `ca_stacked_book` | the coin books begin in 2022, and the index is closed from 2022 on; no open year has both |
| `ca_weekend_giveback` | weekends only from November 2025 on, all closed |
| `cr_crowd_heads` | accounts only from September 2025 on, all closed |
| `cr_two_venues` | what the gap chosen a week before still paid was measured on all open months (2023, 2024) and on 90 Mondays after: a look has been had |
| `ef_expiry_run` | open interest by strike before the expiry is not in the store (request refused) |
| `ef_halt_small` | minute bars of some 4,000 smaller shares are not in the store |
| `ma_event_favourites` | no data in the store, and the sites are closed to us |
| `ma_hl_follow` | accounts only from September 2025 on, all closed |
| `ma_last_weeks_long` | the store has no prices in the month of delivery, and a private account must be out by then |
| `ma_patent_appeals` | the court's decisions are not in the store (request refused) |
| `ma_reverse_crush` | beans, meal and oil with matching delivery months exist on 37 of 100 days, and none after 2015: the position cannot be held |
| `ma_software_holes` | the register of holes is not in the store |
| `ml_coin_week_rank_elsewhere` | on no open day are there the 25 coins the rule needs |
| `ml_small_occasions` | its parts were chosen and read on the only open years they have (2017 to 2021) |
| `mo_forced_close` | funds on single shares exist only from 2022 on, closed for US shares |
| `mo_forced_close_payback` | as mo_forced_close |
| `mo_late_order` | as mo_forced_close |
| `mo_sectors_abroad` | sector returns of foreign countries are not in the store |
| `mo_sectors_after_2000` | as mo_sectors_abroad |
| `mo_wiki_coins` | numbers of readers are not in the store (request refused) |
| `mo_wiki_shares` | as mo_wiki_coins |

**(c) line closed or dropped by the owner: 3**

| Card | Why |
|---|---|
| `cr_patient_day_rank` | the owner dropped the ranking of coins by the day (30 Dec 2026) |
| `ml_coin_day_rank` | the owner dropped the ranking of coins by the day (30 Dec 2026) |
| `ml_decay_weighted_speeds` | trend on futures, a line the owner closed; not covered by his reopening for the price step |

**(d) already refuted by a return: 4**

| Card | Why |
|---|---|
| `cr_america_refined` | the volume share alone was computed on all years there are and did worse than the rule it was to refine |
| `cr_climax_short` | the event was computed on 2020 to 2024: 36 bp a case before 29 bp of cost, a plain short lost |
| `ma_evening_results` | computed on 2017 to 2021; with quotes that could be traded 3 bp a case were left (news_clock.md) |
| `mo_results_auction_long` | computed beside the short on 2017 to 2021: -3.8 bp by cases, -10.0 by days |

## In: 60

| Card | Open years left | What lies in the store |
|---|---|---|
| `ca_bonds_month_end` | 14 | German, Italian, French bond futures to 2021; stopped by arithmetic, no return computed |
| `ca_class_pairs` | 18 | bought prices 1999 to 2016; only 2017 to 2021 was read (17 pairs, pairs_range T8) |
| `ca_coin_shares_gap` | 4.2 | MARA by the minute from Oct 2017, MSTR from Aug 2020, daily prices of RIOT and others with the vanished ones; to 2021 |
| `ca_forced_leverage_payback` | 12 | gas, silver and miner funds daily and by the minute to 2021; assets of the levered funds are missing, a stand-in is needed |
| `ca_home_market_closed` | 6 | country funds by the minute 2016 to 2021, home indices daily; rule for these days never computed |
| `ca_korea_arrival` | 4 | listing days of both Korean exchanges and perpetuals 2021 to 2024; only scatter was printed |
| `ca_short_ban` | 5 | index members by the minute 2017 to 2021; triggers counted, no return |
| `ca_tax_sales` | 6 | footnotes of insider filings and daily prices 2016 to 2021; days counted, no return |
| `cr_delisting_short` | 3 | notices and perpetuals 2022 to 2024, 13 events; served the code only, no mean printed |
| `cr_dilution` | 4 | supply and perpetuals 2021 to 2024, ranked form; counted, no return |
| `cr_gap_crowd` | 1.6 | funding of both exchanges May 2023 to December 2024; counted, no return |
| `cr_perp_share` | 3.8 | spot and perpetual volumes 2021 to 2024; swing and rank overlap only |
| `cr_rise_turns` | 4 | perpetuals 2021 to 2024; cases and scatter only |
| `cr_trend_held_size` | 4 | trend book 2021 to 2024; only the scatter of the difference was computed |
| `ef_big_holder_sale` | 6 | insider filings and daily prices 2016 to 2021; counted, no return |
| `ef_close_late_fall` | 5 | closing and opening auctions 2017 to 2021; the night after was never read |
| `ef_close_leavers` | 5 | auctions 2017 to 2021, 254 cases; the night after was never read |
| `ef_deal_wave` | 23 | pinned shares and bought prices 1999 to 2021; counted, no return |
| `ef_deposit_event` | 0.5 | every token transfer on 96 drawn days in 24 blocks 2021 to 2024, prices of all days; 24 separate weeks |
| `ef_deposit_rank` | 0.5 | as ef_deposit_event |
| `ef_five_dollar_line` | 23 | prices as traded 1999 to 2021 with the vanished companies |
| `ef_lockup_short` | 23 | first trading days and prices 1999 to 2021 with the vanished companies |
| `ef_new_holders` | 4 | daily user counts of about 42 coins with a perpetual (Coin Metrics) 2021 to 2024; the cleaned count exists for 96 days only |
| `ef_new_listing_index_buy` | 6 | index lists by quarter and first trading days 2016 to 2021; counted, no return |
| `ef_night_winners` | 5 | S&P 400 and 600 in the auctions 2017 to 2021; night_day read large companies ranked by strength |
| `ef_october_losers` | 23 | bought prices 1999 to 2021 |
| `ef_resting_bid` | 6 | minute bars 2016 to 2021 |
| `ef_spinoff_hold` | 23 | separated companies and prices 1999 to 2021; counted, no return |
| `ma_calm_profit_loan` | 12.5 | published portfolios 1963 to 1975; the book was read from 1976 on |
| `ma_cheap_winners_fund` | 12 | filings from 2009 and bought prices, 2010 to 2021; the sales limit with a yearly renewal was never computed |
| `ma_famous_new_buys` | 7.5 | holdings reports 2014 to 2021, 192 cases; counted, no return |
| `ma_formulas_worldquant` | 6 | daily panel 2016 to 2021; formulas never computed |
| `ma_futures_own_step` | 12 | futures 2010 to 2021; the owner reopened the line for the condition of the price step on 31 December |
| `ma_futures_trend_step` | 12 | futures 2010 to 2021; as above, stopped at the count, no return computed |
| `ma_gmx_against` | 1 | accounts and prices February to December 2024; the follower's rule was read, the opposite against past losers was not |
| `ma_grades_and_metals` | 30 | oil grades and metals to 2021; the wheat pair from Minneapolis is missing, the rest is there |
| `ma_margin_beyond_curve` | 30 | oil products by delivery month, 1985 or 1989 to 2021; speed of closing measured, no return of the rule |
| `ma_near_far_store` | 40 | eight goods by delivery month to 2021; near the closed line of carry but inside one good, so in |
| `ma_night_and_band` | 6 | minute bars 2016 to 2021; both halves were read, the joint rule was not: in, by the rule of doubt |
| `ma_offering_short` | 17 | the card's own stand-in (company notices from 2004) and bought prices 2005 to 2021 |
| `ma_peers_at_close` | 12 | company notices from 2004 and daily opens and closes, 2005 to 2016; 2017 to 2021 was read |
| `ma_results_small` | 17 | company notices from 2004 and bought prices 2005 to 2021 |
| `ma_russell_additions` | 6 | index lists by quarter 2016 to 2021; the preliminary lists are missing, a forecast from size on the ranking day can stand in |
| `ma_sold_breakouts` | 18 | bought prices 1999 to 2016; 2017 to 2021 was read |
| `ml_band_or_learned_cost` | 58 | published portfolios 1963 to 2021; a comparison of two methods, but the tilted book with a band can be held: in, by the rule of doubt |
| `ml_fund_wide_rank` | 14 | all US funds 2008 to 2021 with the closed ones; no return of a signal computed |
| `ml_smid_rank_ls` | 17 | bought prices 1999 to 2015 with a class by dollars traded instead of the index lists; 2017 to 2021 was read |
| `ml_two_clocks` | 3 | stored forecasts and prices 2022 to 2024; both rankings were read, the timed book was not: in, by the rule of doubt |
| `ml_us_busy_month` | 12 | shares outstanding from filings, prices 2010 to 2021 |
| `ml_us_long_rank` | 19 | bought prices, first fit 1999 to 2002, judged 2003 to 2021; no return computed |
| `ml_us_neutral_rank` | 19 | as ml_us_long_rank |
| `ml_us_thin_shares` | 19 | as ml_us_long_rank |
| `mo_country_year` | 149 | yearly country returns 1872 to 2020; no test has used them |
| `mo_even_beta` | 95 | published daily tenths 1926 to 2021; the returns were read, this rule was not |
| `mo_gap_dial` | 94 | published portfolios with their past returns 1927 to 2021; the signal was never read |
| `mo_industry_companies` | 23 | bought prices with industry codes 1999 to 2021 |
| `mo_industry_links` | 85 | published industries 1927 to 2021, less the first years of the fit |
| `mo_midcap_winners` | 95 | published portfolios by size and strength 1927 to 2021; this size fifth against the market was not computed |
| `mo_small_leaders` | 23 | bought prices 1999 to 2021; counted, no return |
| `mo_winners_not_january` | 95 | published winner tenth 1927 to 2021; January against the index not computed |

## Judgements somebody else could have made differently

- **Put in by the rule of doubt:** `ma_night_and_band` and `ml_two_clocks` (both parts read, the joint rule not), `ml_band_or_learned_cost` (a comparison of methods, but the book can be held), `ma_calm_profit_loan` (only 1963 to 1975 unread), `ma_near_far_store` (near the owner's closed line of carry), `ma_russell_additions`, `ca_forced_leverage_payback` and `ef_new_holders` (need a stand-in), `ma_futures_own_step` (cousin of the card the owner reopened).
- **Put out although no return of the whole rule exists:** `cr_two_venues` (what its choice went on to pay was measured in every open half-year; it was positive there and would have been a pass known beforehand), `cr_climax_short` (the event was measured, not the book), `ca_stacked_book` (its years are closed for the index), `ml_small_occasions` (its parts were chosen on the only open years).
- 27 of the 30 cards under (b) have no data for any open year at all or lack the thing the rule is made of. The other three are `cr_two_venues`, `ml_small_occasions` and `ca_stacked_book`.
