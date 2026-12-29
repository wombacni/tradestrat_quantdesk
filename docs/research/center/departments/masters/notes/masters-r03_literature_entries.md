# masters-r03: the 92 literature entries nobody tested, judged one by one

Lead, 29 December 2026. All entries of the knowledge base with `status: idea`, in its order. **27 stand, 61 are covered by a later test or screen, 1 is reopened, 3 need data.**

- **covered**: a named later look of the desk asked the same thing. Codes in backticks (`ev02`, `EA32`) are screens of December inside the entry named beside them; most were in-sample first looks, so "covered" means "asked and nothing usable seen", not "shown to be zero".
- **stands**: nobody tested it and the reason for leaving it still holds. **needs data**: the missing thing could decide it, but we do not have it. **reopened**: the data now remove the objection and the question is unasked.
- The column "put aside because" is the knowledge base's own wording. "From memory" is marked.

| # | Entry | Idea | Put aside because | Does it still stand? | Covered by | Verdict |
|---|---|---|---|---|---|---|
| 1 | `idea_t04` | Carry (slope) plus trend on Treasury duration (IEF/TLT versus bills) | Covered as IEF and TLT inside xa_trend. | yes | xa_trend, x_treasury_curve_carry (`EA16`) | covered |
| 2 | `idea_x4_03` | Country value or long-term reversal alone (CAPE, 5-year losers) | Country value 0.07 after publication [F]. | yes; only a yield form was looked at (`EA44`, dropped) | - | stands |
| 3 | `idea_a1` | Negative index serial dependence (indexing, derivative and leveraged-ETF hedging) | Negative index autocorrelation is real since about 2000 but too weak one day later. | yes | index_reversal_live, search_intraday (`IN23`, `IN24`) | covered |
| 4 | `idea_a4` | IBS thresholds, RSI(2), trend filter and exit rules | Index reversal: see reserve/index_reversal_live.md; daily-bar version is dead at lag 1. | yes | index_reversal_live, meanrev_etf_opt | covered |
| 5 | `idea_w2_01` | Short-volatility carry with VIX ETPs, filtered by term structure (and VRP) | See reserve/vol_carry.md: same crash tail as equities. Explored afterwards by review teams E and E2 on funds and on real VIX futures: see ... | yes, on real contracts too | x_vix_roll_futures (also `VO01`, `VO02`) | covered |
| 6 | `idea_w2_03` | Term-structure spread: short front-month vs long mid-term VIX exposure | Variant of the short-volatility family. | yes | x_vix_roll_futures, search_etf_allocation (`EA10`: lost 0.9 and 2.4% a year) | covered |
| 7 | `idea_x1_04` | Country-only composite (value + momentum + yield, 19 country ETFs) | Most contested bucket. | yes | xs_premia (country group), search_etf_allocation (`EA25`, `EA44`) | covered |
| 8 | `idea_t07` | Long equity index ETF around month-end (and the settlement-clock variant) | Turn of the month: reported gone after 2001. | yes | x_turn_of_month | covered |
| 9 | `idea_w2_05` | Volatility-managed / volatility-targeted equity exposure (market only) | Real-time Sharpe 0.42 against 0.46 unmanaged [F]. | yes | the `__ov_o3` records, search_etf_allocation (`EA02`) | covered |
| 10 | `idea_t02` | Hold managed-futures ETFs (DBMF, KMLM, CTA) as a sleeve | Managed-futures ETFs: sensible holding, seven years of history cannot test it. | yes: still under ten years for most; `pf_lt04` found the two older funds too short to judge | - | stands |
| 11 | `idea_t20` | Cross-sectional same-calendar-month seasonality across asset classes and country ETFs | Same-month seasonality across assets: weak since 1981, dies with a one-month lag. | yes | search_etf_allocation (`EA32` commodities, `EA47` sectors) | covered |
| 12 | `idea_t10` | Short duration before note/bond auctions, long after | Faded after 2010. | **no, the reason is wrong for the US**: the rise after 30-year auctions is strong only since 2009 | search_events (`ev17`, `ev20`: in-sample candidate, about half of it month end) | covered |
| 13 | `idea_x4_04` | Long-term reversal across industries | No recent evidence. | yes | - | stands |
| 14 | `idea_x4_09` | Global small value and profitability through ETFs | Global small value: tilt for the stock share only. | yes: a choice of what to hold; area closed by the owner (line_smallcap_quality) | - | stands |
| 15 | `idea_x4_10` | Quality-screened small caps (S&P 600 against Russell 2000) | Use IJR instead of IWM if small caps are held. | yes: a choice of fund, not a strategy | - | stands |
| 16 | `idea_x4_19` | Commodity producer shares against the commodity (GDX/GLD, XLE/oil) | No reason to be paid. | yes | line_strategy_search (`CF24`: -5.2% a year) | covered |
| 17 | `idea_x4_11` | Low risk within countries or sectors through minimum-volatility ETFs | Lower risk, no extra return. | yes | search_etf_allocation (`EA46`, `EA49`) | covered |
| 18 | `idea_t19` | Rank S&P 500 stocks by their return in the same calendar month in past years | 100% turnover a month, survivor bias; kept as a group in eq_composite. | yes | same_month_stocks | covered |
| 19 | `idea_t24` | Fade country ETF moves that only copy the US day | Country-ETF overreaction: only gross evidence, old. | yes | search_etf_allocation (`EA09`: 7.5% before, 20% cost) | covered |
| 20 | `idea_w2_02` | Timed long volatility as a hedge or diversifier | Long volatility costs 3 to 4% a month. | yes | search_etf_allocation (`EA26`), x_protective_put_index | covered |
| 21 | `idea_x4_12` | Equal weight against cap weight | Level with SPY since 2003. | yes | - | stands |
| 22 | `idea_a3` | Condition the reversal on volatility or liquidity (VIX) | Higher mean and higher risk; no better net Sharpe shown. | partly: better in fear, but the same trade as the reversal book | search_intraday (`IN24`, `IN28`) | covered |
| 23 | `idea_x2_03` | ETF form (equal mix of factor ETFs, optionally hedged) | Factor ETFs: no alpha after listing; window already seen. | yes: the years are seen | - | stands |
| 24 | `idea_w2_14` | Betting against beta / defensive equity in ETF form | Rests on tiny stocks; no ETF alpha. | yes | search_etf_allocation (`EA49`), search_us_stocks (`US16`) | covered |
| 25 | `idea_x4_07` | Emerging-market sovereign bonds in US dollars (EMB, PCY) | Paid risk, but equity-like. | yes | - | stands |
| 26 | `idea_t05` | Currency carry and dollar carry through ETFs | Too few currency ETFs; the G10 carry fund closed in 2023. | yes | x_fx_carry (`EA57`) | covered |
| 27 | `idea_x4_06` | Short-duration and low-risk credit, including AAA CLOs | Needs leverage that costs more than the premium. | yes | - | stands |
| 28 | `idea_a18` | (extra) End-of-month return predicts next month's S&P 500 (flow reversal) | One unpublished paper, one market. | yes: one paper; and it would be another switch on the index | - | stands |
| 29 | `idea_a5` | Replication on international index ETFs and foreign indexes | The effect is mainly American; local foreign ETFs show nothing or the opposite. | yes | reversal_open_funds, search_intraday (`IN01`, `IN37`) | covered |
| 30 | `idea_t17` | Equities November-April, bills May-October | One observation a year, no mechanism. | yes | season_sectors, search_events (`ev49`) | covered |
| 31 | `idea_x4_16` | Option-writing ETFs as a way to get the variance premium | Drawdown of stocks without their return. | yes | x_buy_write_funds | covered |
| 32 | `idea_w2_08` | Credit and macro regime filters for equity exposure (EBP, HYG trend, yield curve, NFCI, unemplo | Eight recessions, revised data. | yes | search_portfolio (`pf_lt05`), search_literature (`LT28`, `LT32`) | covered |
| 33 | `idea_b17` | Short-term momentum (high-turnover winners) and reversal-timed entry | Short-term momentum in high-turnover stocks: main paper could not be opened, crude large-cap rebuild flat since 2018. | yes, now by our own test in large stocks; in small ones one to four weeks failed too, and the paper itself (from memory) has the effect in large stocks | turnover_continuation, x_rs_short_map (`SW13`) | covered |
| 34 | `idea_x4_22` | Currency and commodity value through ETFs | Too few funds. | yes | xs_premia, x_futures_eight_signals | covered |
| 35 | `idea_w4_02` | Earnings-announcement premium | 0.11% a week, t 1.4, large firms 2009-2022 [F], below cost. | yes | pre_announce, search_events (`ev07`, `ev55`) | covered |
| 36 | `idea_w4_07` | Merger arbitrage, closed-end fund discounts, SPACs | Closed-end fund discounts: no free history of net asset values confirmed; mergers and SPACs rejected. | **yes.** Funds: 313 living ones have price and net asset value, of 542 gone ones none has both. Deals: `alpaca_daily` shows since July 2020 what 594 buyers paid, but only for deals that closed. Blank-cheque companies: no trust values | line_cef_discounts for the funds | **needs data** |
| 37 | `idea_a7` | ETF cross-section reversal and multi-day drawdown dip buying | No transparent out-of-sample evidence. | yes | meanrev_etf_book, search_etf_allocation (`EA23`) | covered |
| 38 | `idea_b10` | 52-week high | Weak original, bad here before. | yes | sector_rel_high_leaders (`SW09` in small companies) | covered |
| 39 | `idea_b13` | Sector-neutral vs industry momentum; factor momentum | Long-only investors lose by hedging the sector part. | yes | sector_rel_resid_mom; `ff_f1` to `ff_f3` | covered |
| 40 | `idea_t11` | Long SPY from the close before a scheduled FOMC day to the announcement | Pre-FOMC drift gone after 2015. | yes | x_fomc_days | covered |
| 41 | `idea_t12` | Hold equity (and/or duration) on scheduled macro news days | About 8 bp on 20 days, half of it cost. | yes | x_macro_release_days (`ev42`) | covered |
| 42 | `idea_x4_21` | Cross-market lead-lag (US leads other countries) | US-listed funds already price it. | yes; round `cross_asset-r01` read the newer papers with the same end | - | stands |
| 43 | `idea_x4_17` | Catastrophe bond ETF (ticker ILS) | Catastrophe bonds: real premium, ETF under two years old, cannot be tested. | yes: the fund is too young, and a free index with history was not found | - | **needs data** |
| 44 | `idea_w4_10` | Short-term composite, factor momentum, industry-relative reversal | 18 turns a year; the reversal part already failed here. | yes | short_term_mix, reversal_lowturn | covered |
| 45 | `idea_x4_05` | Fallen angels (ANGL, FALN) | Fallen angels: a way to hold credit, not an edge. | yes; counted in `events_flow-r02`: beats junk bonds, not shares | - | stands |
| 46 | `idea_t21` | January, day-of-week, dividend month | January and weekday gone; dividend month eaten by turnover. | yes | x_weekday_effects, search_events (`ev11`, `ev16`) | covered |
| 47 | `idea_t25` | Time gold (GLD) with real yields or the dollar | Relation broke in 2022. | yes | search_etf_allocation (`EA54`) | covered |
| 48 | `idea_x4_14` | Preferred stock (PFF, PFXF) | No premium beyond credit and rates. | yes | - | stands |
| 49 | `idea_w4_01` | Post-earnings-announcement drift in large caps | Drift after earnings is gone in large caps since 2006. | yes | earn_reaction, earn_react_intraday | covered |
| 50 | `idea_a2` | Overnight versus intraday part of the reversal (overnight drift) | The overnight drift has been flat since 2021 [f, NY Fed 2026]; costs. | yes | x_reversal_exit_variants, x_overnight_only | covered |
| 51 | `idea_x2_02` | Composite long, market hedged | Short SPY without interest on proceeds costs the T-bill rate. | yes: arithmetic | - | stands |
| 52 | `idea_x4_08` | Timing credit spreads or credit factors | Most rules lag holding. | yes | search_etf_allocation (`EA11`, `EA39`, `EA40`) | covered |
| 53 | `idea_x4_20` | Reversion of ETF premiums and discounts | Before costs only. | yes: fund values of vanished funds are missing | - | stands |
| 54 | `idea_b15` | Frog in the pan / trend clarity | A 2006-2025 test shows the opposite sign; the fund that uses it lags by 3.6 points a year. | yes | line_strategy_search (`SW14` a, b) | covered |
| 55 | `idea_t06` | Commodity term-structure carry, and roll-optimised ETFs | No tradable expression with ETFs. | yes | search_etf_allocation (`EA15`, `EA43`), x_futures_eight_signals | covered |
| 56 | `idea_t14` | Long large caps in the week of the monthly option expiry (incl. triple witching, VIX expiry) | The single monthly expiry no longer exists as such. | yes | x_option_expiry_week | covered |
| 57 | `idea_t18` | Hold the market on the day before exchange holidays | Gone in large caps since the 1980s. | yes | search_events (`ev39`) | covered |
| 58 | `idea_x4_15` | Convertibles and convertible arbitrage by ETF | ETFs hold only the long side. | yes | - | stands |
| 59 | `idea_t13` | Hold equities in even weeks of the FOMC cycle | Calendar pattern found after the fact. | yes, now by our own look | search_events (`ev57`) | covered |
| 60 | `idea_w2_15` | Free options-implied timing signals (SKEW, put-call, VIX9D/VIX, VVIX) | The strong results used private data. | yes | line_strategy_search (`BG07` put/call, `VO04`, `VO05`) | covered |
| 61 | `idea_x1_03` | Buy the premia in a wrapper (funds or ETFs) | Good funds cannot be bought at Alpaca, ETFs too young. | yes | - | stands |
| 62 | `idea_x4_18` | Tax-exempt municipal spread | Mostly the price of a tax benefit. | yes | - | stands |
| 63 | `idea_w2_04` | Variance risk premium as a predictor of equity returns (SPY in/out) | Dismissed by Goyal, Welch, Zafirov 2024 and lagged here. | yes | vix_vrp_spy | covered |
| 64 | `idea_w4_08` | Spin-offs, splits, special dividends, dividend month, ex-dividend | Refined tests find nothing. | yes; spin-offs stay unasked with 22 cases | search_events (`ev09`, `ev10`, `ev11`) | covered |
| 65 | `idea_w4_14` | Market-wide dividend-payment price pressure (something extra) | Dividend days: no available sample can decide it. | yes: about 5 bp against 2 to 4 of cost, even if the missing payment dates were bought (`ev60`) | - | stands |
| 66 | `idea_x4_13` | Dividend and dividend-growth strategies | Other factors under a new name. | yes | search_us_stocks (`US35`), search_etf_allocation (`EA44`, `EA65`) | covered |
| 67 | `idea_w4_11` | Filing-text change ("Lazy prices") and 13F copying | Faded after 2015. | yes; the 13F half was looked at (`HO01` to `HO12`, nothing), the text of filings is not in the store | - | stands |
| 68 | `idea_x3c` | All-time-high entry, wide trailing stop, single stocks | About 650 holdings, undisclosed turnover fix, no clean data. | yes | ath_trend | covered |
| 69 | `idea_w2_12` | Shorting both sides of leveraged/inverse ETF pairs (decay harvest) | Sign flips with ten minutes of delay; borrow unknown. | yes: loan fees unknown; the newest paper on single-share funds does not give them either | - | stands |
| 70 | `idea_w2_13` | ETF flow pressure and reversal | No free flow data, no replication. | yes | - | stands |
| 71 | `idea_t23` | Long winners among coins | Costs, survivorship, no shorting. | **no, refuted here**: vanished coins are in the store, shorting works on perpetuals, a weekly ranking was confirmed | ml_coin_week_rank_v2, crypto_map | covered |
| 72 | `idea_w4_05` | Insider purchases (Form 4) | Lives in small stocks; dead firms missing from free prices. | **no**: dead companies are in `us_panel` from 2016. Asked so far only from 3 or 5 million dollars a day up | (partly search_events `ev02`, `ev56`; search_us_stocks `US08`) | **reopened** |
| 73 | `idea_w4_06` | Index additions, deletions, reconstitution flows | Index effect under 1% in the last decade. | yes; additions to the Russell 2000 hedged: counted now, 5 dates, 14 chances in 100 | search_events (`ev04`, `ev15`, `ev23`, `ev24`, `ev38`) | covered |
| 74 | `idea_w2_10` | Timing between strategies; meta-portfolio drawdown stops | Strategy timing and drawdown stops have no support. | yes | search_portfolio (`pf_dd_rule`), state_switch | covered |
| 75 | `idea_w4_13` | Machine-learning composites of published signals | Needs a stock panel without survivor bias; costs. | the panel objection is gone, the cost objection is now measured | x_rs_short_models, learned_weights_v2, line_strategy_search (`discovery`, 405 inputs); card `ml_smid_rank_ls` | covered |
| 76 | `idea_t15` | Trade the last 30 minutes in the direction of the day | 10% a year of cost against 6.9% gross. | yes | x_intraday_momentum_us | covered |
| 77 | `idea_w2_11` | End-of-day momentum from hedging and leveraged-ETF rebalancing flows | Gross effect smaller than cost. | yes | x_intraday_momentum_us, intraday_band | covered |
| 78 | `idea_w4_09` | Short interest | Five years of free data, no borrow. | yes: FINRA bars programs, no loan fees | - | **needs data** |
| 79 | `idea_w4_12` | Customer-supplier and cross-stock lead-lag | Failed out of sample: 0.09% a month, t 0.3. | yes | search_events (`ev13`), line_strategy_search (`SW06`) | covered |
| 80 | `idea_t16` | Buy at the close, sell at the open (index ETFs, or a stock long-short) | 500 trades a year; funds built on it closed. | yes | x_overnight_only, night_day | covered |
| 81 | `idea_w2_16` | Dealer gamma and dark-pool indices (SqueezeMetrics GEX, DIX) | Volatility, not direction; vendor data. | yes | - | stands |
| 82 | `idea_a6` | Day-end reversal, closing-order imbalance, last half hour | 3.6 bp a day gross against 20 bp cost. | yes | search_intraday (`IN06`) | covered |
| 83 | `idea_quality_payout_mom` | Quality, payout and momentum in large US stocks (reserve file) | A subset of eq_composite, which failed; team B of the review recommends dropping it. | the condition (dead companies and dated accounts) is met from 2016, and the question was asked there | search_us_stocks (`US01`, `US05`), eq_composite | covered |
| 84 | `idea_hb_beta_target` | Beta-targeted momentum (index exposure added when the winners are low-beta) | No published test of the construction; real-time beta hedging did not help the long-short book. The rule adds exposure after falls, when ... | yes; card `mo_even_beta` rejected | - | stands |
| 85 | `idea_hb_state_momentum` | Momentum when it is paid (winners in favourable market states, the index otherwise) | The state effects sit in the loser leg: for winners the difference between rising and falling states is -10.9 points and not significant, between ... | yes | search_portfolio (`pf_crash_state`), state_switch | covered |
| 86 | `idea_hb_day_night` | Day and night momentum (ranking on the past intraday return) | No figure for large stocks on the long side could be read (full text not reachable); opening prices in the store are usable from about 2008, so 19 ... | the panel exists, the size for large stocks on the long side still not; but our own looks answer it | search_intraday (`IN05`: 2.4 to 6.4 points a year behind), line_strategy_search (`discovery`) | covered |
| 87 | `idea_hb_breadth_dial` | Breadth of the Nasdaq-100 members as a dial for index exposure | Mostly anecdote; average correlation and dispersion failed published retests (Goyal, Welch, Zafirov 2024). Member prices are incomplete before ... | yes | line_strategy_search (`BG03`, `BG04`, `BG08`), search_portfolio (`pf_breadth`) | covered |
| 88 | `idea_hr_learned_weights` | Learned weights on the dashboard's price and volume metrics (ridge towards equal weights) | Published long-side gain of learning over a simple linear model is about zero (top-decile Sharpe 0.81 against 0.79); without the smallest stocks ... | yes | learned_weights, learned_weights_v2 | covered |
| 89 | `idea_hr_stacked_book` | Stacked book (index exposure through futures or a 2x fund, the freed capital in the desk's prem | No live stack beat its index: PIMCO StocksPLUS 10.70% a year against 10.91% since 1995 and -45.3% against -37.0% in 2008; the 90/60 fund 11.64% ... | yes: a matter of the account, not of data | - | stands |
| 90 | `idea_hr_index_calls` | Long-dated deep in-the-money index calls in place of a leveraged fund | An instrument, not a return source: bought options do not pay the buyer. On the panel's sums a call overlay of 0.35 times costs 0.3 to 0.75 points ... | yes: a matter of the account | - | stands |
| 91 | `idea_hr_earnings_small` | Earnings-reaction book in small US stocks | Published: 1.35% per event gross in the smallest stocks, lasting no more than five days; the top surprise quintile earned 0.16% in 63 sessions in ... | **half gone.** Dead companies and the time of the news are there, the profit figure on the day is not. The price reaction as a stand-in was counted: costs 0.95%, half the published size 0.68% | (partly earn_reaction, from larger companies) | stands |
| 92 | `idea_hr_europe_momentum` | Momentum in European and German mid caps (own book or a Europe momentum fund) | Live: the MSCI Europe Momentum index beat its parent by 2.9 points a year in 2014 to 2025 and trails by 6.8 in 2026 to November; worst loss ... | yes | europe_momentum_oos | covered |

## The head's own list, checked

| Entry | Head's guess | What came out |
|---|---|---|
| `idea_w4_05` insiders | unasked in small companies | **Confirmed.** `ev02` (three insiders in 30 days) and `ev56` asked from 5 million dollars a day up, `US08` and the learned search from 3 million. Under that nobody looked. 1,441 clusters of two or more from Nov 2016 to 2021 under 5 million, dead companies in. Card `ma_insider_small` |
| `idea_w4_13` learned mix | maybe | **Refuted: covered.** The panel objection is gone, but the question was then asked three times: `x_rs_short_models`, ridge and trees on 405 inputs incl. filings and insiders (area `discovery`, nothing passed), `ml_smid_rank_ls` (23 bp a week against 42 of cost) |
| `idea_hr_earnings_small` | maybe | **Stands.** Time and dead companies are there, the profit figure on the day is not. Counted with the price reaction: decidable (78 in 100 at the published 1.35% after 0.95% of cost), but half the size does not pay its costs, and Martineau 2022 sees at most five days of drift. Card `ma_results_small`, advice no |
| `idea_hb_day_night` | maybe | **Refuted: covered.** `IN05` ranked shares by the session part and by the night part of past returns: 2.4 to 6.4 points a year behind; `discovery` held both parts over six spans for 1,500 to 3,000 companies: nothing |
| `idea_b17` | maybe | **Refuted: covered** by `turnover_continuation` (falsified). Its reopening condition, smaller shares, was in effect asked by `x_rs_short_map` and `SW13` |
| `idea_w4_07` closed-end funds, deals, blank cheques | source now? | **No.** Nothing has changed on dead funds (0 of 542 with price and value). The one thing new since December is the action feed: 594 prices paid in cash deals since July 2020, but only for deals that closed, so choosing them looks ahead. Area stays closed |
| `idea_w2_01`, `idea_w2_03` | covered | Confirmed, `x_vix_roll_futures`; the spread form also by `EA10` |
| `idea_x3c` | covered | Confirmed, `ath_trend`. Small companies with vanished ones before 2005 are still missing |

## Two reasons on record that are wrong now

1. **`idea_t23`, long winners among coins** ("costs, survivorship, no shorting"). All three are overcome and the ranking of coins a week ahead is the desk's one confirmed result.
2. **`idea_t10`, Treasuries around auctions** ("faded after 2010"). In our screen (`ev20`, `ev17`) the effect for 30-year bonds is strong only since 2009. It stays covered: in-sample, about half of it month end, one to two points a year (`ca_bond_sales`).

## `us_stocks_delisted`: which paper is right

**Both were right on their day; on permission the data index and the owner's decision are right, on quality the data sheet.**
- *Permission.* The sheet's first line ("do not use until the main session rules on it") is of 22 December, before the owner's word that evening. `DECISION.md` section 8, point 3, names this very set: "may be used for local research". The index says so under "Update, 22 December 2026, evening". `UNTESTED.md` 4b of 27 December ("not approved") repeats the old line and is **wrong on that point**. The set was in fact used by `turnover_continuation`, `short_term_mix`, `ath_trend`, `pre_announce`, `x_rs_filter_map` and others.
- *Quality.* "Unnamed origin, serious faults" is right: no vanished name before 2018, a symbol is not a company, splits missing, no payment at the end. Fit to **fill gaps for index members inside their membership dates**; not fit to carry a test on tiny companies alone. `us_panel` goes first from 2016.
- *Draft for the head:* sheet, first line: "Status: released for local research by the owner on 22 December 2026 (`DECISION.md` section 8); limits below; `us_panel` goes first from 2016." `UNTESTED.md` 4b: replace "not approved" by "released 22 December, but no dead names before 2018".

## Draft wording for the knowledge base

- **`idea_w4_05`**, verdict: "reopened on 29 December 2026 for companies under 5 million dollars a day (card ma_insider_small); larger ones were screened by ev02, ev56 and US08 without a find". Result: "Not tested below 5 million dollars a day. Since 24 December the store has dead companies from 2016. Counted: 1,441 clusters of two or more officers or directors from November 2016 to 2021." reopen_if: "n/a while the card is open; if rejected: measured closing quotes in these shares."
- **`idea_w4_13`**, result, add: "Asked since on a panel with dead companies: x_rs_short_models and the learned search of 405 inputs found nothing, and a weekly ranking earns 23 bp against 42 bp of cost (card ml_smid_rank_ls)."
- **`idea_hr_earnings_small`**, result, replace the last sentence: "Dead companies and the time of each release are in the store since 24 December; the profit figure on the day is not. Counted with the price reaction instead: 3,236 cases 2017 to 2021 under 5 million dollars a day, costs about 0.95% against 1.35% published and 0.68% at half of it (card ma_results_small)."
- **`idea_hb_day_night`**, result, add: "The question was screened on 26 and 27 December: ranks by the session part or the night part of past returns trailed by 2.4 to 6.4 points a year (search_intraday, IN05)." reopen_if: "n/a, screened."
- **`idea_b17`**, result, add: "Tested on large stocks as turnover_continuation: falsified."
- **`idea_t23`**, result, replace: "Put aside for costs, missing dead coins and no shorting. All three were overcome: see ml_coin_week_rank_v2, confirmed on 29 December 2026."
- **`idea_t10`**, result, replace: "Not tested as written. The literature says it faded after 2010; our screens ev17 and ev20 see it for 30-year bonds only since 2009."
- **`idea_quality_payout_mom`**, reopen_if: "The condition of dead companies and dated accounts is met from 2016; US01 and US05 of search_us_stocks asked it there without a find."
- **`idea_w4_06`**, result, add: "Additions to the Russell 2000 held for 20 sessions: five dates to 2021 see 10%, 2.35% is published (card ma_russell_additions)."
- **The other 54 covered ones** (`idea_x3c`, `idea_w2_01` and so on) could carry one more sentence, "Covered since by <entry of the table>", so that nobody counts them as open.

**Added after step 1 (29 December 2026), for `idea_w4_05`:** result: "Companies under 5 million dollars a day were counted (1,441 clusters, November 2016 to 2021) but no return was looked at: a round trip costs about 0.8% on average by a plan written beforehand, above the bar of 0.6%, and 78% of the cases have no auction or minute data, so that figure rests on an assumption (0.54 to 1.04%)." reopen_if: "Measured closing quotes for companies of the Russell 2000 alone that put the mean round trip at 0.6% or less; then one form, matched on size, trading and past return." The verdict in the table changes from reopened to needs data (then 61 covered, 27 stand, 4 need data).
