# Round momentum-r05

30 December 2026. Stage: `scouting`. Direction of the head: strength that everybody watches, and strength that nobody has seen. New data: daily page views of Wikipedia articles since July 2015.
Years: coins to 31 December 2024, US shares 2015 to 31 December 2021. Later page views may be counted, never joined with prices. **No return after a reading is computed in this stage.**

## What I change after the last feedback

- **The doubt comes first again:** before any idea is polished, the page says what would make attention worthless (it only copies price and volume; the map is made by today's fame).
- **The map is a research object of its own,** with rules written before the match, a hand-checked draw, and the share of dead names found beside the share of living ones.
- **The bar is known before the count:** a true Sharpe ratio near 1. Chances are worked out for the form that would be traded, fully paid with fixed stakes, at the source's size and at half.
- **One headline for coins, one for shares,** no search over windows.

## Searched

`attention`, `wikipedia`, `pageviews`, `google`, `sentiment`, `lottery`, `reversal`, `retail`, `coin momentum`, `overreaction`, `underreaction`, `news`, `gdelt`, `crowd`, `diffusion`, `hype`, `followers`, `twitter`, `reddit`.
No entry uses attention, page views, search volume or sentiment as a signal. Nearest: `ca_fall_without_news` (news count of GDELT, rejected at the count), `cr_rise_turns` and `cr_climax_short` (rise that turns, told by funding or hurried buyers; both rejected), `SW13` and `P04` (unusual volume attracts buyers: nothing), `crypto_map` and `coin_neutral` (momentum and lottery sorts between coins), `ml_coin_week_rank` (uses volume, range and positioning).

## What came out, in short

**No page view was loaded and nothing about attention was measured.** Wikimedia asks programs for a contact; the request waits for the owner. So the map, the coverage by year and the part of attention that price and volume do not explain are **open**. What could be done without the data: sources, breadth, chances.
**They speak against both cards as they stand.** The coin card needs about 100 coins with an article to reach even odds at the kindest size; the only published count found is 38 (2018). The share card fails at any size a careful reader would expect.

## Sources read

[Literature](../notes/momentum-r05_literature.md) (scout). Read again by the lead through a page tool: ElBahrawy and others 2019, the wikiattention README, the slides of Liu, Tsyvinski and Wu of November 2019.

| Source | What it says |
|---|---|
| ElBahrawy, Alessandretti, Baronchelli 2019, https://ar5iv.arxiv.org/html/1902.04517 | **23, 34 and 38 coins with a page** in 2016, 2017, 2018. A daily rule against rising views beat its yardsticks before costs and stopped working after January 2018; lost on Ripple, Ether, Dash |
| Liu, Tsyvinski, Wu, version and slides of 2019 | Coin momentum 2.5 to 4.1% a week, t 2.0 to 2.7, before costs. **No split by attention** in either. The printed version of 2022 was not opened |
| Grobys and others 2025 (part) | Momentum of the 30 largest coins negative after July 2020, not significant |
| Hou, Peng, Xiong 2009 (part) | US 1964 to 2005: strength 49 bp a month at low turnover, 138 at high. **Against the direction of the charter** |
| wikiattention, https://github.com/IoakeimKyrgiafinis/wikiattention (README, not reviewed) | US shares 2015 to 2026: 5.8% a year at best before costs, -9.5% after; views do not foretell returns (p 0.24, 0.19). 85% of what views say about volume is already in past volume |

- **Which way does it go?** Undecided. News and professional attention: quiet shares drift on. Turnover: loud shares run on. Nobody was found who split strength by page views, for coins or shares.
- **Struck out:** figures of Ben-Rephael, Da, Israelsen 2017 in the scout's note. The scout took the file from academicweb.nd.edu after that site had refused another one. Nothing here rests on them.
- **Closed to programs:** nber.org, SSRN, cepr.org, acfr.aut.ac.nz, academicweb.nd.edu.

## The source of the data

[Note](../notes/momentum-r05_source.md), [request](../../../data_requests/mo_wiki_views.yaml) (`owner`). From the documentation only; no article was sampled.

- **Licence good (CC0), access open to a condition:** the user-agent policy asks for a contact, the interface guidelines say it must be followed, and the dumps page says it is now enforced for downloads. Not worked around, no mirror used. The data engineer read some listings of the dumps with a generic name before he had seen that line.
- **robots.txt** bans the programs' entrances of en.wikipedia.org and the query service of Wikidata. The map would have to come from the dumps.
- **Known when:** at 00:00 UTC of day T only views to T-2 are safe; the files of a day came between 03:00 and 04:30 UTC of the next.
- **Rewritten history:** the filter for robots was changed and applied back in 2025 and 2026; before 29 April 2020 robots of the hidden kind count as people. June 2021 to January 2022: US views 5 to 21% too low, not mended. A jump against the past can be the filter.
- **Renamed articles** break into two series; no page and no views look the same.

## The map

**Not made.** Rules written now, before any match, so that they cannot follow the result:

1. A coin or company is matched by its full name from the exchange's or the price file's list **of that day**, never by its ticker alone and never from today's list of articles.
2. An article counts from its creation plus 60 days, under the title of the day; titles before a move are joined by page number.
3. Names without an article are a group of their own, shown beside the others by year, living and dead apart.
4. A word with a second meaning counts only if the article is about the coin or company; the reader decides without seeing prices, and a second person repeats 100 draws.
5. A deleted article stays in the map to its last day. If deletions cannot be found, the map leans to the survivors and the page says so.

## Count

Program `scripts/research/center/momentum/r05_count.py`, output [`momentum-r05_count.txt`](../notes/momentum-r05_count.txt). Coins to 2024, stable coins left out, 60 days of prices.

| Perpetuals a week | 2020 | 2021 | 2022 | 2023 | 2024 |
|---|---|---|---|---|---|
| above 10 million dollars a day | 15 | 108 | 130 | 134 | 176 |
| of these gone by the end of 2024 | 3% | 19% | 16% | 10% | 6% |

- Spot above 10 million: 5, 8 and 14 a week in 2018 to 2020. **So the coin years are 2021 to 2024, not 2017 on.**
- Shares: about 2,300 names a month above 2 million dollars a day in 2015 to 2021 (count of `models-r05`).
- With an article, by year: **unknown for both.** How long attention lasts and what is left of it beyond price and volume: **unknown.**

## Chances

Swing from books **drawn by lot**; later prices enter only there, only their scatter was printed. Scaled by two ratios of `crypto-r05` (a real ranking swings 1.26 times as much, seven daily parts 0.82). Coins fully paid, whole book turned each week, 6.8 bp a side, 7% a year.
**1% a week is the upper end of the scout's judgement, no source gives it.**

| Coins with an article | 1% a week: a year after costs, Sharpe, seen in 2021 to 2024 | 0.5% a week | Needed for a true Sharpe of 1 |
|---|---|---|---|
| 38 | 19%, 0.53, 28 of 100 | 6%, 0.17, 10 | 1.6% a week |
| 60 | 19%, 0.70, 40 | 6%, 0.22, 11 | 1.3% |
| 100 | 19%, 0.87, 54 | 6%, 0.27, 14 | 1.1% |
| 150 | 19%, 1.09, 70 | 6%, 0.34, 17 | 0.9% |

- **Largest loss in four years, 60 coins** (made-up weeks): 36% in the middle case, 62% in one of ten; at half the size 48 and 86%.
- A form over all coins instead of the winners alone is calmer (60 coins: Sharpe 0.91 at 1%), but the same 1% is then a bolder assumption.
- **Shares, 6.5 years, a month held:** at 0.30% a month 0.2% a year after costs, seen in 6 of 100; at half -0.7%. With the 0.89% of 1964 to 2005: 3.7% a year, seen in 48 to 77. Turnover, fee and the wider swing are assumed.

## Ideas and decisions

1. [`mo_wiki_coins`](../../../ideas/mo_wiki_coins.yaml): the only one worth a next step, and only the coverage. Lead's odds of Passed: 2 in 100.
2. [`mo_wiki_shares`](../../../ideas/mo_wiki_shares.yaml): advice, reject.

Looked at, no card: shorting the loud rise alone (`cr_climax_short`, `cr_rise_turns` with another trigger; both rejected, no size for it in coins). Readers as one more input of the coin ranking: its files are closed.

## Draft of the plan's main points for `mo_wiki_coins` (nothing frozen)

1. **Step 0, no price joined:** coverage only. **Stop if fewer than 100 perpetuals above 10 million dollars a day have an article in the middle week of 2021 to 2024.** A few hundred titles through the interface instead of 500 GB of dumps.
2. **Step 1, still no later price:** own part of attention after move, volume and past views of the same coin. Stop if less than a fifth of its variance is left, or if what is left does not last from one day to the next.
3. **Signal:** views of the seven days to T-2 against the middle of the eight weeks before, less what a regression on that week's move, volume and swing foretells, fitted on past days only. No other window.
4. **Book:** winners' third, quiet third long, loud third short, seven daily parts, an hour after midnight, fixed stakes, 5 bp and half the spread, funding; twice the cost beside it.
5. **Claim, one-sided:** more than zero after costs in 2021 to 2024. The other sign is reported and never traded, since the sources disagree.
6. **It must beat the same split by volume alone.** Otherwise attention is volume in another coat.
7. By year, without the best coin, with views to T-3; the form that re-estimates beside it.

## What the next round should do

- **Not press the owner for this.** If he gives a contact anyway, step 0 costs minutes and most likely ends the idea.
- If he does not, close the round at the count. Reopen if a source shows a size for strength split by readers after 2020.

## Feedback of the head

**Verdict, 30 December 2026: not decidable.** No page view was loaded, no return looked at.

- *Good:* the lead did not wait for the data but asked what they could show, and the answer made the question to the owner needless. He held against my chain the one study that splits strength by attention, and it points the other way.
- *Weak:* a scout used a site after it had refused; the figures were struck.
- *Where next:* the department rests. A new kind of data is worth a round only when somebody has measured a size with it.
- *Where not:* page views for US shares; page views for coins while fewer than 100 have an article.
