# masters-r02

Department `masters`, second round, 29 December 2026. Stage: `scouting`.

**Question.** On exchanges for perpetuals that run on a blockchain the trades of every address are public. Do addresses that won go on winning on days that were not used to pick them, and is anything left for somebody who follows them later, after costs?

## What I change after the last feedback

- **Robots.txt and terms are a step of their own**, finished and decided before any other request to a site (round 1 broke this twice). The table below says for each source what was read and what was decided.
- **No famous name.** The rule of the round is a kind of data with very many cases, as the head ordered.
- **Count before reading and before cards** (handbook section 4, lessons 42 to 48): scatter from the same kind of case, centred within each period; mean figures are never printed.
- **Access and dead addresses decide first.** A list of today's winners is not a sample. If no permitted source has the losers in it, the round ends there.
- For a follower the expected effect is worked out for what he can really buy (lesson 38): the winner's gain less what is gone before he enters, less all costs.

## Searches in the desk's memory

`research_center.py search`: copy trading, wallet, leaderboard, on-chain, hyperliquid, smart money, trader persistence, follow winners, top traders ratio, retail accounts. Nothing on addresses, copying or on-chain trades. Nearest: `coin_neutral` (Binance's ratio of large accounts was one of eight signals; the book had -0.27 in 2025 and 2026), `ma_event_favourites` (rejected, owner's decision).

## Access

All read on 29 December 2026: robots.txt first, then the terms, then a decision. "Dead" says whether addresses that lost everything are still in it.

| Source | May a program read and store | Account, key, payment | Reach, all addresses or one | Dead | Decision |
|---|---|---|---|---|---|
| **GMX, own public index** (docs.gmx.io, endpoint at Envio) | robots.txt open or missing; terms bar only abuse; use is consent | none | version 2 since August 2023, **all accounts in one table**, 1,000 rows a request | yes | **first choice**, request `ma_gmx_accounts`, step 1 approved; section 4.1 claims rights in the data, so nothing is published |
| **Hyperliquid, information interface** | no robots.txt; terms bar bots only beyond reasonable use | none | one address a request, 60 requests a minute; newest 10,000 fills, history of gain over its life | only if the addresses come from a past day | waits with SQD: alone it knows only addresses of today |
| **SQD Portal, fills of Hyperliquid** | open; "bounded evaluation", not commercial | none | all addresses since 2 October 2025; about 50 MB a month once billing starts | yes | **waits for the owner**: is research for his own trading commercial? Nothing loaded |
| Hyperliquid's files at Amazon | reader pays | account and payment | all, since 2025 | yes | out |
| Hyperliquid leaderboard, vault pages, explorer | robots.txt bars them; stats-data host refused (403) | none | | no | closed |
| dYdX, chain and index | terms of 2026: no clause against programs, use is consent | none | one address a request since October 2023; list of accounts from the chain | probably | reserve, second sample |
| Drift, now Velocity (Solana) | docs open, no terms read | none | all trades by market and day from 2022 | yes | reserve; the exchange changed name and form |
| Gains (Arbitrum and others) | robots.txt open, terms not read | none | not checked | | reserve |
| Dune, Allium, Dwellir, Nansen and the like | | account or payment | | | out |

**Conduct.** Before the head's answer the GMX endpoint was asked for robots.txt and its list of field names, no row. The first form of the request said the terms have nothing on storing; section 4.1 (rights claimed in the data) was missing and was added before loading. Condition of the head for both steps: no row, no table by account, no chart of single accounts leaves the store.

## The count

GMX version 2 on Arbitrum, a fixed 1 in 256 of all accounts, August 2023 to December 2025; nothing of 2026 was asked for. Code `scripts/research/center/masters/r02_gmx_sample.py` and `r02_gmx_count.py`; 5 MB in scratch, addresses replaced by numbers, the key was not kept.

| | In the sample | All accounts, estimated |
|---|---|---|
| Accounts that ever traded | 658 | 168,000; the middle one traded 77 dollars, so most are dust (an airdrop in September 2023) |
| Busy accounts a month (5 closed trades, 10,000 dollars traded) | 3 to 9 | **1,200 in 2023, 1,250 in 2024, 1,450 in 2025** |
| Different busy accounts | 61 | 15,600 |
| Busy again in the next month | 74 of 150 | about half |
| Days with trades | 865 of 868 | every day |
| Position changes | 17,859 | 4.6 million, about 5,000 requests for step 2 |

- **The gain is very uneven.** 127 of the 658 accounts were ahead, 531 behind. If the tail goes on as in the sample, the ten largest winners hold about half of all gains (31 to 81 in 100), so a sum in dollars says something about ten accounts and not about skill. Any test must weigh accounts equally or by trade.
- **Scatter of a busy account's month:** 98 basis points of the money it traded, centred within the month; the middle half lies within 60.

