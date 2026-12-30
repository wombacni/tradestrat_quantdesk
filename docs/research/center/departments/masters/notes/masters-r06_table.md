# masters-r06: everything found, July to December 2026

30 December 2026, lead. Joined with the two scouts' tables, which are not repeated: [coins and round-the-clock contracts](masters-r06_coins.md) (17 rows), [shares, bonds, funds, futures](masters-r06_markets.md) (18 rows).

**How it was read.** arXiv's monthly listings of quantitative finance, July to December: 2,146 papers. I read the 560 titles of the sections trading, statistics, portfolios, general finance and computation, and 386 more whose title held a word about markets; about 1,200 others only passed the word filter. 83 abstracts were opened, two papers read in the parts named.
Sizes are the authors' own. "Abstract" is meant where nothing else stands. Links: `https://arxiv.org/abs/<number>`.

## Looked at twice

| Number, date | What | Size | Why it is no strategy today |
|---|---|---|---|
| 2607.01550, 2 Jul | Trend on 101 futures lives on where the price step is large against a day's swing and died where it is small. Kurth, Eisler, Rej, Bouchaud (Capital Fund Management, which sells such funds). Read: signal, results by step, mechanism, data, appendix F | large step 1.0 to 1.2 after 2009, small step about zero; 1995 to 2025; signals filled a day later; no charge for costs is stated, so I take it as before costs | card `ma_futures_trend_step`; own arithmetic below the page |
| 2610.17231, 12 Oct | Copy the new positions of the five best-known managers after their quarterly report. Smolinski, Saridevi. Read: introduction, sample, tables 3 and 15, limits | a day later 3.2 bp a day over 63 days (about 8% a year) before costs; 2000 to 2025 | card `ma_famous_new_buys`; five managers, authors: "unlikely to constitute an implementable trading rule" |
| 2610.22839, 16 Oct | A share contract that pays no dividend to its holder moves the dividend from one venue to the other | none given | read by `cross_asset-r03` (five to seven days); a dividend of 0.1 to 0.3% against four trades |

## Coins, contracts round the clock, prediction markets

| Number | What | Why it falls |
|---|---|---|
| 2608.21888 | Bet against the last 15 minutes, 183 pairs | 1.3 bp before, 5 bp cost; known here (C1) |
| 2607.09426 | Quarter-hour bursts of programs | known here (J21), a tenth of a fee |
| 2607.26188 | Bitcoin follows the clock of its halvings | four cases, chosen afterwards |
| 2607.09230 | State of the order book before news, BTC and ETH | forecasts liquidity, not price |
| 2607.27070 | Warning signs before seven forced-closing cascades | none holds in all seven |
| 2612.18797 | 20 learners on Bitcoin's next day | at most 52% right; **closes ground** |
| 2612.43433 | Quoting both sides on six Binance contracts with a real queue | loses even without a fee; **closes ground** |
| 2610.39205 | Sparse networks on coin returns | no better than a simple rule; ranking of coins |
| 2610.23283 | 8,970 coins since 2013 | the gain sits where nobody can trade ($293,000) |
| 2611.04533 | Swing after a trend, by the minute | about swing, not direction |
| 2612.02319 | Options flow of bitcoin funds before the weekend | null; known here (C23) |
| 2610.35702 | Weekend swing of coins foretells Monday's swing | swing, not direction; near `co11` |
| 2612.40535 | Fairness of forced closing of winners | design of an exchange |
| 2612.11941 | Ethena: its own orders press the funding | a model; carry |
| 2612.07739 | Preferred shares against a bitcoin reserve | a price model, one issuer |
| 2612.31416 | Yield and exit of 17 tokenised funds | simulated, 17 funds, no history |
| 2608.09188, 2612.34649, 2610.21491, 2609.05433 | Prices of share, currency and gold contracts while home is shut | measure what the price knows; no gain; 13 to 17 weekends, eight weeks, one listing |
| 2611.27988 | Do blow-ups of copied traders announce themselves? | no, 69% come without a sign; **closes ground** |
| 2610.23517 | Contracts that contradict each other at Polymarket and Kalshi | "high guaranteed returns after fees" in a replay; both sites closed to us by their terms |
| 2612.15568, 2609.12878, 2612.13723, 2612.08019 | Are prediction markets beatable? 766 and 588 million trades, 26,964 markets, 5,498 tennis matches | takers lose 14 to 53%; makers earn nothing above $15; **closes ground** |
| 2609.23969, 2609.14267, 2609.17610, 2612.35574 | Weather markets, hedging bitcoin with event contracts, how such markets open | describe; closed venues |

## Shares, funds, options, futures, bonds

| Number | What | Why it falls |
|---|---|---|
| 2607.06502 | 200 published share signals | 7 bp a month after 2005 without the smallest companies; as `models-r06` |
| 2612.01559 | What the way of building a signal adds | costs eat it |
| 2611.09834 | And, or, not between signals | combinations trade more, the gain falls |
| 2609.05162 | Order flow times exposure to a factor | shares ranked by signals |
| 2612.31420 | Networks on price paths, 501 large shares | known here; today's members only |
| 2611.27020, 2609.26212 | Trust and lottery shares; trust and small companies | to 2018, shares ranked by signals |
| 2607.20093 | Five kinds of chart rules | four refuted, trend open; **closes ground** |
| 2610.35887 | "Accumulation, manipulation, distribution" on Nasdaq futures | nothing beyond the day's trend; **closes ground** |
| 2611.06607 | Two dozen searches by a language model, one-day options among them | read: list of all searches. Nearly all fail. Two pass its own bars: (1) shares traded much outside the exchanges do worse, FINRA's files are closed to us; (2) the day's losers on days when the market crashed come back, no size given ("separate papers"); 54 days with the S&P 500 down 2% from 2016 to 2021, in 23 months; next-day dip rules are known here |
| 2611.09286 | Losers of the day rise in the last half hour, 2016 to 2026 | 1.7 to 3 bp a day before costs |
| 2611.39750 | 29,907 results outside trading hours | no change in ten years; closed ground |
| 2611.36771 | What the text of company news is worth | mostly over within the day; a tenth later, small companies |
| 2608.03703, 2611.01392, 2610.39097 | Leveraged funds: who trades against them, what they cost, how to measure them | known here, or no trade |
| 2610.13044 | Large tailor-made options on 41 shares | 53 days of one year; share effect gone after a day |
| 2608.24786, 2610.13126, 2609.01183 | Selling options: same-day, straddles, nuclear and energy shares | selling volatility; one year, or before costs on today's names |
| 2608.26115 | Six option signals on shares, 2015 to 2026 | the best known one is gone, two hold; no trading size, option prices not in the store |
| 2608.20020 | Pace at which shares change their groups | "no timing alpha" (its own test) |
| 2609.20224 | Year end in option-implied interest | 2 to 3 bp once a year |
| 2612.11507, 2611.25762 | Trading before a rebalancing that is announced | models; index changes closed |
| 2609.12227 | Seasons in 15 commodity futures | 0.19 for just holding; known here (M25) |
| 2612.04031 | The jump at the change of contract makes forecasts look good | a warning about data we already treat |
| 2607.00475, 2611.15646 | Learned trend on 16 and 50 futures | small gain over the simple form; futures trend |
| 2607.19497, 2612.08253, 2608.08405 | Theory of trend, of slow and fast sleeves, of capacity | no figure of a rule |
| 2610.00951, 2610.21196 | Squeezes at delivery; the seller's choice of the day | two episodes; a price model |
| 2609.07946, 2610.36491 | Shares, bonds, gold, held at an even swing | calmer, not richer; near `ndx_gold_mix`, `xa_trend` |
| 2607.06117 | QQQ against DIA with twelve conditions | chosen on the years shown |
| 2608.24703, 2612.35567 | Leaders and followers; pausing pairs | loss of 64%; pairs closed here |
| 2612.20291, 2612.21541, 2610.33453 | Company bonds against insurance, learned bond prices, Chinese convertibles | -7 bp after the hedge; institutions; nothing beats yesterday's price |
| 2610.31141 | Members of an exchange who foresee the day | names of members needed |
| 2611.06919 | Value and an average in Brazil | not better than the index beyond chance |
| 2609.08881, 2611.25047, 2612.23261, 2612.31948, 2610.21846, 2610.18823, 2610.33604 | Bans on short sales, volatility models, hiring managers, what traders earn an hour, live against backtest, a strait, a scoring program | no trade |

## Working papers of NBER and the Swiss Finance Institute

By the title lists of [EconPapers](https://econpapers.repec.org) (open; nber.org itself is closed to us): 700 numbers of NBER, 50 of the Swiss institute. Abstracts only.

| Number | What | Why it falls |
|---|---|---|
| NBER 35753, September | The S&P 500 gives back in the first month of a quarter what it did in the second month before | **a repeat:** `ev25`, looked at in December, abroad +1.0 point (t 0.8) |
| NBER 35840, September | Last month's own move of a share is given back, falls faster than rises | shares ranked by price; three records of this kind failed here (`resid_reversal_sp500`, `sector_rel_reversal_monthly`, `reversal_lowturn`) |
| NBER 35500, July | Selling options of shares on whose swing forecasts disagree, 5.14% a month before costs | option prices of single shares not in the store; selling volatility |
| NBER 35513, July | Industries near distress earn less | shares by a published signal, size not in the abstract |
| NBER 35896, October | US pension funds must sell shares to pay pensions, 67 cents of each dollar | names the seller, no effect on prices, no days |
| NBER 35886, October | Japan's central bank bought shares when the index fell below a line | the programme is history |
| NBER 35498, 35579, 35973 | Currency hedges, common factors of bonds and options, risk of government bonds | no trade for us |

## What the half-year says

- **No paper and no measured practitioner work of these six months shows a rule with a ratio near 1 after costs that a private investor may run on data we have.** Two come near: one is a futures book, the other hangs on five persons.
- Many of the honest papers are failures with a plan written beforehand. They agree with the desk's own list.
- What is new in the market itself (US night session since 6 December, share contracts at American venues) is weeks old. Nobody has measured a gain. Look again in the middle of 2027.
