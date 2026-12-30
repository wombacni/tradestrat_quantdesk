# Round momentum-r04

30 December 2026. Stage: `scouting`. Direction of the head: strength that must be bought. Funds that promise L times one share's daily move must trade L x (L - 1) x size x move in that share before the close.
Years, by order of the head: design on days to 31 December 2024; 2025 and 2026 unread (only the number and names of funds are counted).

## What I change after the last feedback

- **The doubt of round 3 comes first:** the list of funds, the size of the funds and the volume at the close are each checked against a second source before anything rests on them.
- **Programs print statistics only.** No price table, no history of a security, no list of days with names and moves. Names of the shares the funds stand on are public and may stand here.
- **The effect must be large on the days that count.** The chance to see it is worked out for the contrast that would be tested, on separate days, at a true Sharpe ratio near what `models-r05` asks for.
- **A weak point goes before the word,** not after it.

## Searched

`leveraged`; `single-stock`; `closing auction`; `last half hour`; `rebalancing close`; `overshoot`; `gamma`; `swap dealers`. Nearest: `IN08`, `IN09`, `idea_w2_11`, `x_intraday_momentum_us`, `ca_forced_leverage_payback`, `N09` (untested: closing cross far from the last price), `ef_gap_auction`.

## Sources read

[Literature](../notes/momentum-r04_literature.md), [sizes of the funds](../notes/momentum-r04_sizes.md), [count](../notes/momentum-r04_count.md). Most papers in part only; Cheng and Madhavan, Bai and others, and Shum and others were not opened and are known through Lenkey's survey.
sec.gov, direxion.com and alphaarchitect.com refused and were left; GraniteShares, REX and Tradr ban programs. The SEC's own paper on single-share funds is therefore unread.

- **The push into the close is measured for index funds:** 44 bp for an order as large as the last half hour (Barbon and others, 2012 to 2019). For US single shares from their own funds nobody was found who measured it.
- **Against it:** the buyers of the funds cancel about half (Ivanov and Lenkey); earlier known orders move the price less (Brogger, through Lenkey); in Korea those ahead had done it by the opening (Zhao); our own IN09 made 4 bp before costs in 2016 to 2021, less in the later half, when the funds were larger.
- **The next day:** given back in index funds to 2019, not in US single shares (Zhao, t under 0.4).

## What the count says

1. The orders are real and large: over 10% of the last half hour on 188 days, all in 2024. They sit in COIN, TSLA, NVDA, MSTR.
2. The effect to expect is small beside them: about 4 bp before costs, against a cost of 2 to 4 and an error of 4.0.
3. The opposite trade and the late-forming order cannot be decided. So the condition that should tell "goes on" from "is given back" has no sample.
4. Two faults found on the way: today's fund names give the wrong multiple in 257 of 910 fund-months, and `net_flow` in the N-PORT file has the wrong sign for redemptions in 18% of its rows. **HO11 of the strategy search (stocks sold by funds with outflows) was built on that column.**

## Ideas and decisions

| Card | My order | Chance to see it, design days | My advice | Decision of the head |
|---|---|---|---|---|
| `mo_semis_close` | first in time | 97 in 100 at the source's size, 54 at half | run as the gate, open years | |
| `mo_forced_close` | first in worth | 26 at 4 bp, 64 at 8 | only if the gate opens | |
| `mo_late_order` | third | under 10 | reject | |
| `mo_forced_close_payback` | last | under 10 | reject | |

**High return? No, by my own expectation.** At 1 bp net the 491 cases of 2024 bring about 490 dollars a year on stakes of 10,000, at 5 bp about 2,450, with up to five stakes in use at once. Only the wider list of 2025 and 2026 could make more of it.

## Draft of the plan (not yet attacked, no figure seen)

**Step 1, gate, open years** (`mo_semis_close`, September 2019 to 2021). Days with SMH over 2% from the last close at 15:40. Main figure: members in the direction of the move less 1.2 QQQ, 15:40 to the close, days weighted equally. Beside it: larger half of the orders less smaller half. Goes on only if the main figure is at least 5 bp before costs and over 1.65 errors, and the second is above zero. Else both cards are dropped and no return of 2022 on is computed.
The line of 5 bp passes a true 7 bp in 84 of 100 cases, a true 4 bp in 31, nothing at all in 1 (first condition alone).
**Step 2, design days to 2024** (`mo_forced_close`), at most three variants: order known at 15:40 over 5% (headline), over 10%, and the stake in proportion to the order. In at the 15:40 price, out at the official close, 3 bp a round trip and 6.
- **Yardstick:** Nasdaq-100 members of the day without a fund, or with an order under 1%, with the same move to 15:40 in units of their own usual move, same days. Without this lead it is plain momentum.
- **Dropped if:** under 3 bp net, or no lead over the yardstick, or gone without COIN, or without the five best days.
- **Beside it, described only:** rises and falls apart, results days, rebuilt sizes as the labelled upper bound.
**Step 3:** one read of 2025 and 2026, only by order of the head, behind a frozen plan and after `mo_fund_minutes`.

## Slips

- My first count file held a median price for each share. Taken out before anything was handed in; the printout had been in my window.
- The scout saw today's price of one fund (MSTX) on its issuer's page; not used.
- The gate at 5 bp was set after its scatter was known, before any direction was.
