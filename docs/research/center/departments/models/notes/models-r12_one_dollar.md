# models-r12, step 1 of way A: the one-dollar form (2 January 2027)

**In one sentence:** hold a tradable token that stands for a locked coin, leave it at an exchange as margin, and sell the same coin's perpetual against it, settled in the coin. One dollar is bound instead of two and no loan is taken at the start.

No new figure of income was computed and no funding file loaded. Sources with dates: [`models-r12_margin_sources.md`](models-r12_margin_sources.md). Arithmetic: [`r12_one_dollar.py`](../../../../../../scripts/research/center/models/r12_one_dollar.py).

## Against it, first

1. **One coin.** For 2021 to 2024 terms could be found for ether only. Nothing dated for Solana outside FTX, which failed.
2. **Late.** Nothing dated for ether in 2021 and 2022. First in May 2023.
3. **Nearly all of its income is funding,** and that we know already for ether by year (section 5 of the round page). The plain trade lost against T-bills in 2025 and 2026, even at a margin of a third (`coin_premia`).
4. **The days that would judge such a token as margin** (June 2022, FTX) lie before any terms and in the quarters left alone.

## Who took which token, since when

| From | Exchange, token | Part of its value counted | Private account? | Read |
|---|---|---|---|---|
| by May 2023 | OKX, BETH (its own staked ether) | 0.80, 0.85, 0.95 from July 2023; **cut to 0.80 in February 2024 on four days' notice,** 0.95 from July 2024 | open to ordinary accounts on today's page; for 2023 not dated | pages read |
| April 2023 | Bybit, stETH | not found | yes, from memory | summary only |
| 24 November 2023 | OKX, stETH | **0.50, and only for the first 50,000 dollars**; 0.90 from August to September 2024 | as above | pages read |
| 16 July 2024 | Deribit, stETH | 0.85 | at first for clients with their own custody | pages read |
| 2024, month not dated | Binance, WBETH in its large-account mode | not dated | small accounts since October 2024 | summary only |

So there was such a place on terms a private account could probably have had: **for ether, from about May 2023.** That is 2023 Q2 (half), Q3, 2024 Q2 and Q4 of our learning quarters, and 2023 Q4, 2024 Q1 and Q3 of those left alone: some twenty months of one coin, without one bad stretch of funding.

## How it works, with 10,000 dollars

Ether at 2,000: five staked ether as margin, a short of 10,000 dollars settled in ether, 0.85 of the token counted, 1% of the position as keeping margin (assumption).

| What happens | Worth in the end | What it does |
|---|---|---|
| Coin halves | 10,000 | the short is paid in ether, no strain |
| **Coin doubles** | 10,000 | the short has lost 2.5 ether. The account holds no ether, only the token: **a debt of 10,000 dollars in ether.** At Deribit's 0.05% a day that is 150 dollars a month, more than twice what funding at 11% brings (92). One must sell tokens for ether again and again, or pay |
| Token 7% below its coin in a day (June 2022) | 9,300 | no forced closing at 0.85 unless the coin has risen 4.7-fold; the loss comes back once the token can be exchanged one for one (since May 2023, days) |
| The same at 0.50 counted (OKX, stETH, until August 2024) | | **closed by force once the coin has risen 1.85-fold, 1.98-fold without the fall:** ether did nearly that between October 2023 and March 2024 (from memory) |
| Token printed 88% below (Binance, October 2025, one venue, minutes) | 1,200 on paper | closed by force as soon as the coin stands 10% above the entry: then the tokens are sold at the bottom |
| Funding at -11% a year for a month; at -50% | 9,908; 9,583 | the reward brings back about 25 dollars a month |
| **Exchange stops withdrawals** | **nothing, or a claim** | everything lies there. With two dollars half of the account lies in the network |

**The largest loss of this form is therefore not the market's but the place's.** No table of prices shows it.

## The bill, with one dollar bound

| | T-bills | Needed for 4 points above (one way in and out: 0.38) | Reward of ether after a tenth | **Must come from funding** |
|---|---|---|---|---|
| 2022 (no venue found) | 2.0 | 6.4 | 4.1 | 2.3 |
| 2023 | 5.1 | 9.5 | 3.4 | **6.0** |
| 2024 | 5.0 | 9.3 | 2.7 | **6.6** |

Interest on the debt after rises, and turning tokens into ether, come on top. So one dollar lowers the bar from 18 to about 9: that is real. But the reward is the smaller part; two thirds of the bar must be funding.

**We already know the answer these years would give.** Ether's funding at Binance was 8.3% in 2023 and 13.0% in 2024 (`models-r11_bnb_funding.txt`). Above the bar in both, by about 2 and 6 points before interest. A test on these quarters would repeat two known numbers of one coin and look like a find. In 2022 funding was 0.8%.

## The funding of coin-settled contracts

In the open archive of Binance (names and sizes listed, nothing loaded): 49 contracts, among them ether, Solana, Cardano, Cosmos, Polkadot, Avalanche, Near; monthly files **from July 2022 only**, some 25 kB a contract to the end of 2024. Small, and of no use here: Binance took no staked token as margin for these contracts that we could find, and OKX's and Deribit's funding is another series. No request written, so no door either.

## The lead's judgement

- **Closed for testing on 2021 to 2024,** not as an idea. There was a place, late and for one coin; the years that remain are two warm ones whose funding we know, and they hold none of the days that matter.
- **Odds.** That the form would clear the bar on the quarters left alone since 2023: about 3 in 4, and worth nothing, since it is known. That it earned 4 points above T-bills in 2025 and 2026: **1 in 20.** That it does in some later warm year: likely, and then the plain trade does as well.
- **What it leaves behind:** a rule for later. With a staked token counted at 0.9 or more, and ether's funding above T-bills plus 2 points for some months, one dollar of staked ether against its own short beats T-bills by 4. That is a thing to look at when it happens, not to test backwards. It asks for the owner's word, since everything would lie at one exchange.
