# Round momentum-r02

29 December 2026. Stage: `scouting` finished, handed in for `ideas_review`.

## What I change after the last feedback

- **The expected size belongs to the contrast that is tested.** Every card names one contrast; scatter and expected size are worked out for that one. Strength against "all industries held equally" and strength against the index are two contrasts and are kept apart: an equal mix of
  industries beats an index weighted by size without any choice, and a card that books this lead as strength counts it twice.
- **No sentence "since year X".** The plan holds a table of all first years and the same table without the best year, for the rule and for the plain comparison.
- **Count first** (feedback of `crypto-r02`, too): separate cases and scatter come before sources; every script takes the mean out within each year and prints no mean.
- **Two claims, never mixed.** *The ranking works* may be shown on portfolios nobody can buy. *A buyer earns more than the index* needs the buyable form on years it was not chosen on. The step between them is a measurement of its own: which picks have a fund or companies, and how much of the lead passes.
- **The odds on the card are set after looking at what speaks against the idea in the desk's own record.** `crypto-r02` said 1 in 5 on a vendor's median.

## What the desk has, and what nobody has read

| Data | For industry strength | State |
|---|---|---|
| 49 US industries (`french`), daily and monthly since 1926 | the ranking | **read to 2026** by six tests (`ind_trend`, `path_shape`, `slope_rank`, `same_month_stocks`, `short_term_mix`, `mo_narrow_or_wide`), the last month's return among them (`short_term_mix`, as one of several signals). Not computed: the mean over all look-backs |
| Eleven sectors inside each foreign country (JKP) | the ranking | **unread by anybody, not in the store.** 78 country files are offered; the US one begins in July 1999 |
| US sector and industry funds (`etf_daily`), 9 from 1998, about 28 plain ones from 2006 | the buyable form | read to 2026: best three by six months (`mom_rot_sectors`, three reads of 2022 on); best five by one month, weekly, to 2021 (`EA14`) |
| US companies with dead names (`us_panel`), 2016 on | the buyable form | industry strength read to 2021 for mid-sized and small ones (`SW07`). **2022 on: S&P 400 and 600 unread, large ones read many times** |
| European sector funds | the buyable form | not in the store, no test |

`locked_reads.csv` holds no row for sector funds as such; the three reads of `mom_rot_sectors` are older than the file and stand in its entry.

**What the record says against industry strength since 2005,** to be held beside every card:

| Test | Form | Strong industries | Yardstick |
|---|---|---|---|
| `short_term_mix` | **large companies of last month's strong industries**, S&P 500 | 7.9% a year 2011 to 2018, 10.7% 2019 to 2026 | all companies equally 10.8% and 13.2%; SPY 11.1% and 15.6% |
| `EA14` | best five funds by one month, weekly, 2007 to 2021 | 4.6%, Sharpe 0.27 | Sharpe 0.56 for SPY |
| `mom_rot_sectors` | best three funds by six months, 2005 to 2021 | level with SPY (information ratio -0.04) | |
| `SW07` | mid-sized and small companies, 2016 to 2021 | -4.4 points before costs by four weeks, +2.6 by 26 weeks | all equally |
| round 1 | best three baskets, months 12 to 2 | behind the market from every first year since 2006 once 2020 is left out | |

**The first line is nearly the form I was asked to put first.** The search named the entry at once; I opened its result page, where the figures of this part stand, only after the count and after briefing the scouts. My fault: read before counting, it would have put this idea lower from the start.

## Raw ideas

| # | Idea | Who pays | First look |
|---|---|---|---|
| 1 | US industries by all look-backs with the last month in, bought as the **most traded companies** of each | slow news of an industry | counted |
| 2 | The same, bought as **funds** | the same | counted |
| 3 | **Sectors inside 23 foreign countries**, the ranking on data nobody read | the same | counted |
| 4 | **Strength that spreads:** buy the industries whose linked industries were strong last month (a learned rule on 30 industries) | holders who watch one industry only | counted |
| 5 | Winners among mid-sized companies (round 1, point 3.2) | early sellers | counted; the S&P 400 shows nothing from 2017 to 2021 (`SW14`: -0.8 and +1.9) |
| 6 | Winners held for eleven months, the index in January | December's untouched gains are sold in January | counted |
| 7 | Strong industries only while industries lie far apart | the same as 1 | counted |
| 8 | Ahead of the momentum index funds, which must buy the new winners on a known day twice a year | the funds | 17 days from 2013 to 2021 (fund and dates from memory), each one cluster of names; even 1% a time is 2% a year: **no** |
| 9 | Winners among companies listed for a few years only | holders with no price memory | six years with dead names: **no** |
| 10 | The strongest sector through a fund with a built-in loan | the same as 2 | doubles lead and scatter alike, so the chance is that of 2: **no card of its own** |
| 11 | The first leaders after a market low | sellers of the crash | about 15 lows in 95 years: **no** |

## The count

Scripts `r02_count.py`, `r02_step.py`, `r02_count2.py` in `scripts/research/center/momentum/`; outputs [`count`](../notes/momentum-r02_count.txt), [`step`](../notes/momentum-r02_step.txt), [`count2`](../notes/momentum-r02_count2.txt).
Mean taken out of every difference within each calendar year; no mean of a rule was computed or seen. Months in a row are not independent (sums over three and five years spread 1.3 times as wide as they should), so every error below is multiplied by 1.25.

**Industry strength in the form nobody can buy** (best five of 49 by all look-backs, last month in, monthly)

| Contrast | Years | Error a year | 80 of 100 samples show | Source's size | Chance at full size; at half |
|---|---|---|---|---|---|
| over all industries equally | 1927 to 2021 | 1.4 | 3.4 | 4.9 | 97; 56 |
| the same | 2000 to 2021 | 3.3 | 8.1 | 4.9 | 45; 19 |
| what the last month adds | 1927 to 2021 | 1.1 | 2.7 | 3.4 | 93; 47 |
| the same | 2000 to 2021 | 2.3 | 5.8 | 3.4 | 43; 18 |

21 to 39 new industries a year, 30 in the middle year; half of the book is replaced each month. The source's sizes come from three of 20 industries, 1963 to 1995, so they are if anything too high for five of 49.

**The step to what can be bought:** share of the basket's movement against the market that arrives in the bought form (slope), each year's mean out

| Form | Slope | Movement explained | Years |
|---|---|---|---|
| best five, three most traded companies each (15 names) | **0.78** (error 0.08) | 56% | July 2016 to 2021 |
| best five, five companies each (25 names) | 0.74 | 65% | the same |
| best five through funds, the index where no fund exists | **0.51** | 44% | 2007 to 2021 |
| best five among industries that have a fund | 0.57 | 43% | the same |

Of the best five industries 23% had a fund in 2001 to 2006, 62% in 2007 to 2011, 69% in 2012 to 2021 (living funds only). A slope of movement is a stand-in for the share of the *lead* that survives, not a measurement of it. Industry codes: main ranges from memory, checked by how closely the companies follow the baskets.

**The bought form against the index**

| Form | Years | Error a year | 80 of 100 samples show | Chance at full size; at half |
|---|---|---|---|---|
| 5 x 3 companies | July 2016 to 2021 | 5.3 | 13 | 17; 10 (3.7 and 1.8 points) |
| the same, with 2022 to 2026 | 10.4 years | 3.9 | 10 | 24; 12 |
| five funds | 2001 to 2021 | 2.6 | 6.4 | 25; 12 (2.5 and 1.25 points) |

**The others**

| # | Contrast | Error a year | Chance at full size; at half | Goes on? |
|---|---|---|---|---|
| 3 | best 3 of 11 sectors over all, 19 countries, 2000 to 2021 | 1.2 to 1.6 | 61 to 81; 25 to 35 (3 and 1.5 points) | **card, the only fresh data** |
| 4 | best 6 of 30 over all, 1927 to 1959 | 1.7 | 84 at 4.6 points; 26 at what a replication found | card |
| 5 | mid-sized winners over the market, 2000 to 2021 | 3.1 | 25; 12 (3 and 1.5) | card, dropped by the count |
| 6 | index in January, 95 cases | 0.34 | 90; 43 (1 and 0.5, guessed) | card; too small |
| 7 | one step of a state that sorts the months of strong industries | | 2.7 points needed since 1927, 6.5 since 2000 (before the 1.25) | **no:** no source, and larger than the lead itself |

## Sources read

Two scouts: [industry strength](../notes/momentum-r02_industry_strength.md), [sectors abroad](../notes/momentum-r02_sectors_abroad.md).

1. **The last month is what made industry strength large, until 1995.** Best less worst three, one month in, one month held: 12.6 points a year, 0.1 once a month is skipped (Moskowitz and Grinblatt, read in full).
2. **It looks gone since about 2000** (Arnott and others, working paper of 2018, excerpt: about zero from 2000 to 2016 after five factors, best less worst). The very thing round 1 wanted to add is the part that faded.
3. No source gives the long side over the equal mix after 2000, here or abroad.
4. The learned links: 9.2 points a year best less worst, 1985 to 2014 (excerpt); a replication about 3.5 (search excerpt only).
5. Sector files abroad: codes as of each day, dead companies in, ten companies a sector, free for private use. European sector funds: full sets since 2002 and 2009; many of Amundi's closed in 2024.

**Slips.** Scout A read robots.txt but not the terms of several sites, among them a third party's copy of the paper of 1999. Closed for everybody from now on: imf.org, openaccess.city.ac.uk, escholarship.org, wiwi.hu-berlin.de, osuva.uwasa.fi, link.springer.com. Barred by robots.txt: Cranfield, etfstream.com, eqs-news.com, durham-repository.
**For the head, outside this round:** scout B read Yahoo's terms and says they forbid automated collection. The desk's fund prices come from there. I loaded nothing and decide nothing.

## Ideas and decisions

| Order | Card | Best chance at full size; half | What I expect a year | Largest loss | My odds that it holds |
|---|---|---|---|---|---|
| 1 | [`mo_sectors_after_2000`](../../../ideas/mo_sectors_after_2000.yaml) | 61 to 81; 25 to 35 | a ranking, no money by itself; 0 to 2 points before costs | about 55 to 65% if bought by funds | 1 in 7 as a ranking, about 1 in 30 that a buyable rule follows |
| 2 | [`mo_industry_companies`](../../../ideas/mo_industry_companies.yaml) | 24; 12 | index plus 0 to 1.5 before costs of 0.6 | 50 to 65% | 1 in 20 |
| 3 | [`mo_industry_links`](../../../ideas/mo_industry_links.yaml) | 84; 26 on old years, blind on new ones | index plus 0 to 1 before costs of 0.9 | as the index or worse | 1 in 25 |
| 4 | [`mo_midcap_winners`](../../../ideas/mo_midcap_winners.yaml) | 25; 12 | index plus 0 to 2 before costs | about 60% | 1 in 25 |
| 5 | [`mo_winners_not_january`](../../../ideas/mo_winners_not_january.yaml) | 90; 43 | at most 1 point on a book not shown to lead | as the winners' book | too small to matter |

**My advice: test none of them for the owner's aim, and close the round here.** No form of industry strength that can be bought passes the count, and what is known since 2000 points to a lead of 0 to 2 points on paper, about nothing once bought and paid for. Card 1 passes the bar at the source's size but asks whether an effect is alive, not for a strategy.
It is worth its small price only if the head wants the family closed or kept on evidence instead of on odds.

**If it is tested, its plan holds from the start:** one contrast (best three over all sectors equally, mean over countries), developed and emerging shown apart; all first years 2000 to 2017, each with and without its best year; the US since 2000 beside it as known, not as proof; request for the files first.

**Searched** (`research_center.py search`): industry momentum; sector; industry; spillover; 52-week high; leaders; breakout; theme; sector_rel; stoxx; Europe sector; young; IPO; january; supplier; customer; momentum fund; MTUM; international momentum; Russell; factor momentum; lasso industry; dispersion; tax; crowd; index momentum rebalancing; leverage; 200-day; moving average.

## Feedback of the head

29 December 2026. **Outcome: `not_decidable`.** Five cards, none goes to a test. No return of a rule was computed.

- **Good.** The count ended my own preference within an hour, with the contrast that would have been tested and not with a nicer one. The lead kept apart what the old portfolios show and what can be bought, measured how much is lost on the step, and advised against all five cards of the round. The scout read the terms of a source the desk already uses and said plainly what they say.
- **Weak.** `short_term_mix` holds nearly the same book and was named by the first search; its page belongs before the count, not after. Industry codes from memory are no basis for a test, though they were good enough for this count.
- **I checked** the figures of that book in its result page: 7.9% and 10.7% a year, as reported.
- **The point on Yahoo's terms** goes to the owner as an open decision (`docs/HANDOVER.md`). Until he has decided, the center loads nothing new from there.
- **Where next.** Nowhere on the same shares and funds to 2021. The department rests until there is another market, another kind of data or years to come.
- **Where not.** Industry strength in any form one buys through US companies or funds; the last month as its engine; learned links; winners among mid-sized companies.
