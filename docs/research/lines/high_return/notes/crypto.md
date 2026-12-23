# Crypto as a return engine apart from equities (research note, 23 Dec 2026)

No backtest was run. Figures are from sources, from the desk's own finished test, or are my arithmetic (marked
"mine"). Closest knowledge-base entries: `crypto_trend`, `x_core_plus_one_stream`, `idea_t23`, `multi_premium`.

**Bottom line.** Crypto offers no high-return engine today that the evidence supports beyond owning the coins.
Trend is a way to hold them with smaller losses. Carry pays about the T-bill rate or less. Independence from
equities is much weaker than before 2020.

## 1. Evidence

### Trend and momentum
- **The desk's own test** (`crypto_trend`): Bitcoin and Ether, long or cash, net, filled a day late. Sharpe 1.57
  in 2015-2022, 0.54 (-0.52 to 1.45) in 2023 to Dec 2026. Locked period: 11.2% a year, largest loss -15%, against
  13.5% and -42% for volatility-sized holding. At double cost 0.36 against 0.44 for holding. The locked period was
  not blind. 2022 is in development; a public rerun read by the desk gave -10% for trend against -64% for holding.
- **Time-series momentum** holds up and **cross-sectional momentum is almost absent** once portfolios are marked
  to market daily; many cross-sectional portfolios are liquidated (Han, Kang, Ryu, Review of Asset Pricing
  Studies; abstract).
- **Coin factors.** A 2026 review by Liu and Tsyvinski with co-authors says market, size and momentum factors
  still explain returns in the post-2020 sample to Sep 2025 (long-short, weekly; momentum looks back two weeks).
  These are authors reviewing their own factors. Its 12 and 24-week momentum spreads are not significant after
  2020.
- **CTREND** (Fieberg et al., JFQA; price and volume trend signal) claims to survive costs in the 100 largest
  coins. A 2026 re-examination (arXiv 2611.01951; 2015 to mid-2022 only) finds the large-coin net result depends
  heavily on the specification: in its staged checks the lowest-cost net weekly mean ends at -0.87%. It excludes
  borrow, impact and liquidation.

### Carry (futures basis and perpetual funding)
- **BIS WP 1087** (Schmeling, Schrimpf, Todorov, 2023): carry averaged about 10% a year from April 2019 to Jan
  2022, spiking to 60%. Cash-and-carry on CME one-month Bitcoin futures: Sharpe about 0.6 before costs and
  financing spread, monthly mean 1% and standard deviation 2%, largest loss 8%. The short leg alone, at 10 times
  leverage, would have been liquidated in more than half of the months. High carry predicts price crashes and
  short-side liquidations.
- **Perpetuals, Binance, Aug 2020 to May 2025** (Borri, Liu, Tsyvinski, Wu 2026): Sharpe 6.45 over the whole
  sample, 4.06 from 2024, **negative in 2025**. Funding averaged about 8% over the sample. The very high Sharpe
  reflects low measured volatility and leaves out the venue's failure.
- **By year.** Open-interest-weighted Bitcoin funding: 11.0% (2024), 4.9% (2025), 2.2% (2026 to 11 Aug), from
  Ethena, itself a carry seller (search excerpt only). A rebound to about 6.7% (30-day) was reported in late
  August 2026 (excerpt).
- **Three-month futures basis 2026:** about 3%, below the two-year Treasury yield for 157 days (Glassnode, in
  FXStreet, Aug 2026).
- The cause is not settled. More arbitrage capital after the spot ETFs is a natural reading; I found no study that
  shows it.

### Correlation with equities
- Weekly returns of the coin market against global stocks: 0.01 before 2020, **0.39 from 2020** to Sep 2025
  (S&P 500: 0.02 and 0.37) (Borri et al. 2026, Table 1).
- Nasdaq-100: a 90-day correlation of about 0.5 in Nov 2026 (Galaxy, news excerpt; other vendors report other
  values). In 2026 Bitcoin fell by about a third while QQQ rose (same kind of source).
- The desk's trend sleeve had a daily correlation of 0.19 with SPY in 2023-2026 (it is often in cash).
- **Sleeve arithmetic (mine).** Assume a growth book with 25% volatility, Bitcoin at 63% (from weekly figures
  from 2020) and correlation 0.4. Swapping 5% of the book into Bitcoin gives about 25.2% volatility against
  25.0%. It does not lower risk. It swaps one risk asset for a wilder one.
- Desk result `x_core_plus_one_stream`: adding crypto to the core book raised the Sharpe by 1.01 in 2010-2021 and
  by about nothing in 2022-2026. The 5% trend sleeve next to SPY added 0.015 in the locked years.

### Yield
- Ether staking: about 2.5% gross on the network in Dec 2026 (stakingrewards, excerpt). Through listed products
  about 1.25% (CoinShares) to 2.6% net (excerpts, not checked with issuers). Below the T-bill rate. It reduces the
  cost of holding Ether. It is not a strategy.
- Lending yield is a loan to a platform or borrower, so credit risk (my judgement; I did not research it).

### On-chain signals
- Network growth explains returns in sample (Liu, Tsyvinski, Wu: about 8% of variation; price-to-new-address
  predicts negatively). Against it: a 2026 survey (Baquero) reports that Yae and Tian (2022) found investor
  attention, volume and network measures fail out of sample for BTC, ETH and XRP. Exchange-flow signals: I found
  no serious out-of-sample test. **Treat as anecdote. No candidate.**

## 2. The case against
- Decay: the desk's own locked-period result is a third of development.
- The long history is one asset's huge rise. Any long rule inherits it. Nothing guarantees the drift.
- Largest loss of Bitcoin, weekly data: -84% (2014-2025), -75% (from 2020) (Borri et al.).
- Plumbing. FTX failed in 2022. On 10 Oct 2025 about 19 billion USD was liquidated; auto-deleveraging closed
  short hedges and left "neutral" traders long the spot (industry post, figures not independently confirmed).
  Stablecoin collateral traded far below par on one venue that day.
- Tax and law are moving (section 3).

## 3. Access from Germany

| Route | What holds | Status of the check |
|---|---|---|
| Alpaca spot | paper account works; no shorting, no margin; 25 bp taker | desk data sheet. Live accounts for German residents not confirmed |
| ETPs on Xetra | iShares Bitcoin ETP (IB1T), 0.15% a year, physically backed; cheaper ones exist (0.05 to 0.10%, temporary) | iShares: justETF page. Cheaper ones: excerpt |
| Ether ETPs | CoinShares staking ETP, 0% fee and 1.25% reward; 21Shares staking ETP, 1.49% fee | excerpts |
| CME micro, Eurex Bitcoin futures | BaFin order of 30 Sep 2022: firms may sell futures to retail only if margin calls beyond the deposit are contractually excluded, or the client confirms hedging before each trade | BaFin page read. Whether any broker offers these crypto futures to a German retail client: **not verified** |
| Perpetuals | ESMA, 24 Feb 2026: likely CFDs, so CFD limits apply (2:1 for crypto) | secondary reports; ESMA text not read |

**Tax (not advice).**
- Coins held directly: private sale; tax-free after one year; inside one year taxed at the personal rate.
- ETPs: under the BMF letter of 6 Mar 2025 (Rz. 83 to 86), a note that gives only a claim to delivery of a set
  quantity of coins is treated like the coins (read through a law firm's page; the BMF file did not load). Other
  notes are capital claims, taxed at the flat rate with no one-year exemption. This is per product.
- Futures: capital income, about 26.4%; the 20,000 EUR loss cap was repealed (excerpts).
- **A draft of 30 Sep 2026** would move crypto bought after 31 Dec 2026 to the flat tax with no one-year
  exemption; earlier holdings keep the old rule. It is **not law**; reports say the cabinet had not adopted it by
  16 Dec. How delivery-claim ETPs would fare I could not verify.
- Consequence (my reading): for a rule that trades about 9 times a year, directly held coins are the worst-taxed
  form under current law for a high earner. For carry, spot gains (private sale) and futures losses (capital
  income) would sit in separate tax pots and could not offset. That alone can sink the trade unless the long leg
  is also taxed as capital income.

## 4. Candidates

### C1. Trend: the frozen `crypto_trend` rule, with its risk level chosen openly
- **Engine:** late, attention-driven buyers and forced sellers make trends. A weak payer argument.
- **Hold:** delivery-claim or cash-claim ETPs on Xetra, Bitcoin and Ether, long or cash, checked daily. ETPs do
  not trade at weekends; the test did.
- **Expected (mine):** the pre-registration's prior net Sharpe 0.50 (0.1 to 0.9). The locked figures imply sleeve
  volatility near 12%, so about 10% a year including cash interest near 4%. Mostly the coins' own drift. At twice
  the exposure, roughly 16% and about 24% volatility, if capital allows (the rule caps each coin at full weight,
  so doubling is only partly possible, and it changes the rule).
- **Worst loss:** -15% in both tested periods; roughly -30% at twice the exposure (arithmetic). Fully invested
  before a gap it can lose far more: a 50% fall in a few days costs 50% of the sleeve.
- **Must beat:** volatility-sized holding of the same coins.
- **Data and power:** the history is spent. Four more years detect only a true Sharpe above about 1.45. The store
  (hourly bars) **could** answer one new question: what weekday-only ETP fills cost against seven-day trading.
  Forward shadowing checks execution, not edge.

### C2. Carry, as a conditional watch rule (nothing held now)
- **Engine:** leveraged buyers pay to be long; the arbitrageur carries margin and venue risk.
- **Hold:** long a cash-claim Bitcoin ETP, short a CME micro (0.1 BTC, about 4,500 USD at the store's price) or
  Eurex future, only when the three-month basis exceeds the T-bill rate plus, say, 4 points. No perpetuals.
- **Expected:** today nil or negative (basis about 3% against a T-bill near 4%). In 2019-2022 about 10% gross
  basis, Sharpe 0.6 on CME. Return on total capital is below the basis, because the future needs its own margin.
- **Worst loss:** 8% in BIS's monthly series; more if the short leg is closed in a squeeze. Position limit: no
  leverage beyond one unit of spot per unit of capital after margin.
- **Must beat:** T-bills.
- **Data:** the store has no futures or funding data. CME refuses automated access; the Binance download was
  cancelled. **Nothing can be decided from the store.** Recording the basis by hand or from a free source
  (not verified to exist) would only time the entry.

### C3. A small fixed Bitcoin holding in the book
- **Engine:** none of skill. Exposure to adoption; a volatile risk asset.
- **Hold:** 3 to 5% of the account in a delivery-claim ETP (or coins), rebalanced yearly or by band. Lowest cost
  and, under current law, the best tax form.
- **Expected:** no forecast worth stating. Borri et al. find Sharpe ratios broadly like equities and, on strong
  assumptions, allocations of about 3 to 5.5%. The past mean (about 68% a year arithmetic from 2020, mine) is not
  an expectation.
- **Worst loss:** -84% on record, so about -4% of the account at 5%; -100% is possible by arithmetic.
- **Must beat:** the same 5% in QQQ.
- **Data and power:** correlation and drawdown can be measured; expected return cannot be decided by any sample.
- **Timing fact:** the draft tax cut-off is 31 Dec 2026, eight days away. It is not law. I draw no advice from it.

## 5. Ranking
1. **C1.** The only one with the desk's own evidence, and it cut losses. It failed the locked-period bar and was
   Tier C. It is not a proven source of return.
2. **C3.** Honest, cheap market exposure. Equal to C1 if the owner wants return and accepts the loss.
3. **C2.** Drop first. It pays about nothing now, access is unverified, the tax mismatch bites, and the store
   cannot test it.

Not proposed: cross-coin momentum or size (evidence conflicts, needs shorting, survivorship bias in the data);
on-chain signals (anecdote); staking or lending (yield below T-bills or credit risk).

## 6. Sources and read depth
- Desk: `next-level/results/crypto_trend/RESULT.md`, `next-level/prereg/crypto_trend.md`,
  `next-level/data/crypto.md`, `department-review-2026-12/teams/G_scan/`. Read in full or in the relevant parts.
- BIS WP 1087 (2023), https://www.bis.org/publications/working-paper-1087-crypto-carry.pdf . Parts of the text.
- Borri, Liu, Tsyvinski, Wu 2026, https://arxiv.org/pdf/2510.14435 . Parts of the text.
- Han, Kang, Ryu, https://academic.oup.com/raps/advance-article/doi/10.1093/rapstu/raag011/8914819 . Abstract.
- arXiv 2611.01951, https://arxiv.org/html/2611.01951v1 . Machine summary of the first part.
- Baquero 2026, https://arxiv.org/pdf/2606.00071 . Parts of the text.
- FXStreet, https://www.fxstreet.com/cryptocurrencies/news/the-bitcoin-futures-yield-collapse-once-over-20-now-less-than-treasury-notes-202608031149 . Page summary.
- Funding by year, https://cryptoslate.com/ethena-is-targeting-the-120-trillion-wall-street-stocks-market-to-hunt-yields-5x-higher-than-bitcoin/ . Search excerpt.
- 10 Oct 2025, https://insights4vc.substack.com/p/inside-the-19b-flash-crash . Page summary.
- BaFin, https://www.bafin.de/SharedDocs/Veroeffentlichungen/DE/Aufsichtsrecht/Verfuegung/vf_20220930_Allgemeinverfuegung_Produktintervention_bezueglich_Futures.html . Page summary.
- ESMA, via https://en.paperjam.lu/article/perpetual-does-not-mean-unregulated-esma . Page summary.
- ETP tax, https://winheller.com/blog/krypto-etns-steuerfrei-oder-abgeltungsteuer/ . Page summary.
- Draft tax law, https://ecovis-kso.com/blog/kryptobesteuerung-ab-2027-haltefrist-fuer-kryptowerte-soll-fallen/
  (page summary) and https://winheller.com/blog/update-krypto-haltefrist-kabinett-beraet-9-dezember/ (excerpt).
- Loss cap, https://kpmg.com/de/de/home/themen/2024/12/steuertipp-termingeschaeftsverluste-der-fiskus-gibt-nach.html . Excerpt.
- ETP and staking: https://www.justetf.com/en/etf-profile.html?isin=XS2940466316 (page summary);
  https://www.justetf.com/en-be/etf-profile.html?isin=GB00BLD4ZM24 and
  https://www.stakingrewards.com/asset/ethereum-2-0 (excerpts).
- Correlation in 2026: search excerpts of news pages only.

## 7. Not verified
- That a German retail client can actually trade CME or Eurex crypto futures at any broker; margin levels;
  micro contract sizes at the exchange itself.
- Funding and basis levels after August 2026, and any full 2024-2026 basis series from a primary source.
- The ESMA and BMF texts themselves; the tax form of any particular ETP; the draft law's effect on ETPs.
- Liu and Tsyvinski (2021) and Zarattini et al. (2025) were not reread; I rely on the review and the desk's file.
- Net long-only results for coin momentum or CTREND in large coins after 2022: none found.
- Some publishers refused automated access (AUT, CryptoSlate). Nothing was worked around.
