# Round events_flow-r02

29 December 2026. Stage: `scouting` finished, handed in for `ideas_review`. Led alone; no scout was started (reason under "Sources read").

## What I change after the last feedback

- **Forced sellers over weeks, not the opening.** No idea here uses the opening, a result day or a stock fallen on results.
- **Scatter from the event's own kind of cases** (lesson 43): the same companies in other weeks, or the same fall through another price line; each year's mean out; cases of one week, month or index date count as one. No mean was printed by any script.
- **Read before counting** (feedback of `momentum-r02`): the pages `events`, `holdings`, `pressure`, `closed_end_funds`, `literature_screens` were read before the first count, not after it.
- **The odds belong to what an account keeps.** Beside the chance at the source's size stands the chance after costs. For the lock-up it falls from 66 to 21.
- **No rule that throws out cases looks past the entry.** Young listings count only if they were in an index before the trade.

## What the store holds: events with a date known at the time, dead companies in

| Event | Where | Cases to 2021 | Read by |
|---|---|---|---|
| Index deletions | `index_changes_zenodo`, `us_smid_universe` | hundreds | `ev04`, `ev23`, `LT42`: nothing |
| Dividend cuts, splits, share counts, late reports | action feed, SEC sets | hundreds | `ev09` to `ev19`: nothing |
| Losers at the turn of the year | several | 20 years | `ev16`, `ev40`, `US19`: not proven |
| Sales by funds with outflows | N-PORT, 13F | 8 and 24 quarters | `HO11`: one rebound after one crash |
| Closed-end funds | `cef_daily` | - | dead funds missing: unfit |
| Spin-offs | action feed | **22** | nobody; too few |
| Share deals (holders who get foreign shares) | action feed | only from July 2020 | nobody; 18 months |
| **First trading day of young companies** | `alpaca_daily` | **676 in an index within 165 days** | nobody |
| **Sales by holders of more than a tenth** | `sec_insider_trading` | 204 large ones | nobody |
| **First close under 5 dollars** | `us_panel` | 444 | nobody |
| Bonds that lose their investment grade | funds ANGL, HYG, JNK | 116 months | nobody (`idea_x4_05`, reserve) |

2022 on was not opened. Closed funds, spin-offs before 2020 and margin calls by company are not in the store.

## Raw ideas

| # | Idea | Who is forced | First look |
|---|---|---|---|
| 1 | Lock-up ends: short before it | old owners, venture funds | counted, card |
| 2 | Lock-up over: buy after it | the same | counted; no source finds a rebound: no card |
| 3 | Young listings before the index day | index funds (buyers) | counted, card |
| 4 | Losers after 31 October | mutual funds, tax year | counted, card |
| 5 | Fall through 5 dollars | funds with price rules | counted, card |
| 6 | Large holder sells a block, or is out | funds that hand back money | counted, card |
| 7 | Bonds fallen from investment grade, through a fund | insurers, bond funds | counted; no card, see below |
| 8 | Companies dropped from the Russell 2000 in June | index funds | 61 to 271 a year, but six dates and half of them under 1 million dollars a day; `ev04`, `ev23` found nothing: **no** |
| 9 | Spin-offs | index funds | 22 cases: **no** |
| 10 | Buyers' shares after a deal paid in shares | arbitrage funds | 18 months: **no** |
| 11 | Day 25 after a listing, when the banks may write again | - | the store holds only companies that entered an index later, so the choice of names would look ahead: **no** |

## The count

Scripts `r02_count.py` to `r02_count4.py` in `scripts/research/center/events_flow/`, outputs [`count`](../notes/events_flow-r02_count.txt), [`count2`](../notes/events_flow-r02_count2.txt), [`count3`](../notes/events_flow-r02_count3.txt), [`count4`](../notes/events_flow-r02_count4.txt). One-sided 5%.

| # | Contrast | Cases (clusters) | Error of the mean | Source's size | Chance in 100 at full size; half | After costs |
|---|---|---|---|---|---|---|
| 1 | seven sessions around day 180, against the group of all index stocks | 242 (133 weeks) | 0.73% | 1.5% (1988 to 1997); 0.94% (2000 to 2020, a student's thesis) | 66; 27. At 0.94%: 36 | 21; none left |
| 2 | 20 sessions after it, bought | 250 (128) | 0.98% | none | at 2%: 65; 27 | - |
| 3 | ten sessions to the index day | 626 (23 dates) | 1.03% | about 0 | at 2%: 62; 25 | 32 |
| 4 | large losers, November to January, against the market | 35 years | 1.05% | 1.9 points (a bank) | 57; 23 | 49 |
| 5 | 20 sessions after the fall through 5 dollars | 444 (62 months) | 1.1 to 1.3% | none | at 3%: 72 to 88; 30 to 41 | lead over other price lines 59; 24 |
| 6 | 20 sessions after a large block | 204 (129 weeks) | 0.96% | none | at 2%: 67; 27 | 51; 15 |
| 6b | the same, seller out | 38 (33) | 1.44% | none | at 2%: 40; 17 | - |
| 7 | fund of fallen bonds against junk bond funds, a year | 116 months | 1.2 points | 1.5 to 3 points | 83 at 3; 36 at 1.5 | against SPY: 26 |

**Cases a year, idea 1:** 9, 40, 35, 36, 30, 92 (2016 to 2021). **Idea 5:** 23, 44, 61, 71, 192, 53; 159 of the 192 fell in March 2020.
**Spreads.** Estimated from daily high, low and close (Abdi and Ranaldo; months below zero set to zero, which makes the mean too high): young listings with 5 to 20 million dollars a day 0.5% median, 1.0% mean a round trip. No quotes exist for them in the store.
**How often a short doubles** (stand-in weeks of the same companies, not the event): over seven sessions 0.13%; more than 20% against the index 2.1%; worst +147%. Over 20 sessions 7.8% rose more than 20%.
**Idea 7 has no card** because it cannot meet the owner's wish: it is the best counted forced sale of the round, but it leads junk bonds, not shares; part of the lead is a longer term to maturity (6.7 against 4.1 years, Russell Investments, excerpt).

## Sources read

- Micheli and Neuman 2020, [arXiv 2006.07456](https://arxiv.org/abs/2006.07456): index calendar and section 5 read. It ended idea 3.
- All others are **excerpts from searches**, not read: Field and Hanka 2001; Gibbs and Hao 2018; a thesis at Erasmus on US lock-ups 2000 to 2020; Rafols 2024; Gibson, Safieddine and Titman 2000; Johnston and Paul 2005; Bank of America in the press; Jenkinson, Jones and Rauch; Russell Investments and Pictet on fallen angels.
- **Why no scouts:** the best sizes on offer already leave nothing after costs or are under two points a year. A better source could only lower them. The one open point is the size of the lock-up effect for listings backed by venture funds after 2010; the excerpts lie between 0.5% and 1.5%.
- **Closed from now on:** aaltodoc.aalto.fi (denied to programs), fbe.unimelb.edu.au (bot check on robots.txt). **Slip:** I asked for the status of one Aalto page after its robots.txt and before its terms; the terms page then refused. Nothing was read there.

## Ideas and decisions

| Order | Card | Expected a year for the account, fully paid | Largest loss | My odds that it earns money after costs |
|---|---|---|---|---|
| 1 | [`ef_lockup_short`](../../../ideas/ef_lockup_short.yaml) | 0 to 3% | 10 to 20% | 1 in 12 (that the fall exists: 1 in 3) |
| 2 | [`ef_october_losers`](../../../ideas/ef_october_losers.yaml) | index plus 0 to 2 points | as the index, about 55% | 1 in 8 |
| 3 | [`ef_five_dollar_line`](../../../ideas/ef_five_dollar_line.yaml) | -3 to 12% | 40 to 60% | 1 in 20 |
| 4 | [`ef_big_holder_sale`](../../../ideas/ef_big_holder_sale.yaml) | 0 to 6% | 25 to 35% | 1 in 20 |
| 5 | [`ef_new_listing_index_buy`](../../../ideas/ef_new_listing_index_buy.yaml) | about -3% | about 20% | 1 in 40 |

Losses and yearly figures are arithmetic from the counts and judgement; no return of a rule was computed.

**My advice: test none, close the round.** The forced sellers are real and their days are known, and that is why little is left. Of the cards with a source for their size none reaches 50 chances in 100 after costs; two have no source for a size, so their chances rest on a guess; none gives a reason to expect a high return.

**If one is wanted:** card 1, as a screen of one form. Its days are unread, its seller is truly bound, and its answer is clear if the old size is still there. It would most likely say "the fall exists and costs eat it".

**Searched:** index deletion; spin-off; dividend cut; tax selling; lock-up; closing funds; forced selling; liquidation; downgrade; bankruptcy; tender offer; buyback; fallen angel; IPO; new listing; October; mutual fund tax; fire sale; fund flow; Russell; five dollars; penny; acquirer; stock merger; secondary offering; offering; blackout; ETF closure; margin call; deleveraging; SPAC; preferred; index addition; reconstitution; short interest; window dressing; high yield; convertible; delist; 10% owner; large holder; block sale; sponsor; private equity; insider sales; overhang.

## What the next round should do

1. Nothing more on dated events of US shares to 2021 without the text of the news, the terms of the offering or quotes. With the 50 events of December and these the ground is walked.
2. If real listing prospectuses with lock-up terms ever come into the store, card 1 deserves a second count: in the literature the listings backed by venture funds carry most of the effect, and they could then be told apart.

## Feedback of the head

29 December 2026. **Outcome: `not_decidable`.** Five cards from three kinds of event nobody had read; none leaves enough after costs or can be decided. No return of a rule was computed.

- **Good.** The cheapest round so far and one of the clearest: the lead worked alone, read every entry the search named before counting, and saw that costs settle the best card. How often the short doubles stands on the card, as lesson 46 asks.
- **Weak.** Sizes on two cards are assumed, so their chances say little; such a card says "size unknown" and gives the smallest effect that could be seen instead. One page was asked for before its terms were read.
- **Where next.** Only with the text of news, the terms of lock-ups or quotes. The department rests until then.
- **Where not.** Dated events of US shares on data to 2021, in any further form.
