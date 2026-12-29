# crypto-r05, scout: small accounts in coin perpetuals and what follows (29 December 2026)

Marks: [full], [parts], [abstract], [excerpt] = search summary only, [desk] = our own notes, [memory] = does not count.
All URLs opened or found on 29 December 2026. No return computed here.

## Bottom line
- **No source found that does what the head asks**: positions of small accounts (share long, against large ones) ranking perpetuals over days to weeks, between coins. Not for Binance's ratios, not for Hyperliquid, GMX or dYdX. About 17 searches; SSRN closed, so "not found" is not "does not exist".
- **No source gives an effect per week after costs, and none separates it from funding and past return.** The only numbers for this signal are the desk's own, before costs.
- What exists points both ways: retail loses in perpetuals (hours, mostly costs and forced exits); retail buys coins after rises (momentum, not against); signed order flow between coins predicts higher returns, not lower.

## Table of effects
| Source | What is measured | Coins, years | Horizon | Size and sign | Costs | Against funding / past return | Read |
|---|---|---|---|---|---|---|---|
| Desk `crypto_models` | few accounts long, top traders against all (Binance) | Binance, 2022-24 | 1 day | about 19 bp best less worst fifth; crowd long = worse | before | not shown in my reading | [desk] |
| Desk `crypto_map` B4 | accounts long (Binance) | desk set | 7 days | -63 bp; -7 bp without the most extreme 1% of coin moves; "not shown" | - | - | [desk] |
| S1 Anastasopoulos et al. | signed order flow of all traders, not by size | 82 coins, 2018-01 to 2022-06 | week | +1.61% a week (t 2.13): net buying = BETTER | before | daily works only after removing past return; funding no | [desk: crypto-r01_regions] |
| S2 Chernoff, Jagtiani 2024 | change in holdings of Ethereum wallets by size | ETH only, 2018-23 | next day | wallets under 10k USD +1% holdings: ETH -1.82%; over 1m: +0.63% | none | controls lagged return; no funding | [parts]; not usable, see below |
| S3 Dunbar, Owusu-Amoako 2023 | net short of small speculators, bitcoin futures | time series | not stated | "economically strong", sign not in abstract | not stated | controls prior returns | [abstract] |
| S4 Jia, Moallemi, Wang, Zeng 2026 | P&L of front-end (mostly retail) wallets | Hyperliquid, 10 contracts, Mar-Jun 2025 | marked 2 h after trade | retail -1.11bn USD, makers +208m; of it fees 725m, forced exits 226m net | inside | no forecast of returns | [excerpt] and [desk: cross_asset-r03] |
| S5 Zhai 2026 | flow of best-ranked wallets (informed, not small) | Hyperliquid BTC/ETH/SOL, Jul 2026 (and Dec 2025) | 1 second | out-of-sample R2 up 13.2% | none | no; nothing on small wallets | [parts] |

S2: the reported R-squared is 0.90 for next-day returns, which no honest forecast of a coin reaches. Something in the set-up leaks. I would not count it for the idea.

## 2. Private traders' net buying in general
- Shares (one line): attention buying tends to be followed by low returns, but weekly retail net buying predicts HIGHER returns (Boehmer et al.; Kaniel, Saar, Titman) [memory, and a search summary that confirms the second].
- Coins, S6 Kogan, Makarov, Niessner, Schoar 2024 (JFE; about 200,000 eToro accounts, 2015-19): private traders buy coins after rises (momentum) while they are contrarian in shares [excerpt]. NBER answered 403: not read, no copy sought. https://www.nber.org/system/files/working_papers/w31317/w31317.pdf
- So "the crowd is long" in coins may largely mean "the coin has risen" plus, on perpetuals, "buyers pay funding". This is my inference, not a finding.
- Retail attention with later lower returns, fading over time: one paper seen only in a summary [excerpt] (https://yoksis.bilkent.edu.tr/pdf/files/16266.pdf, not opened). Not to be leaned on.
- Nobody found who shows that net buying by small traders predicts positive or negative weekly returns BETWEEN coins.

## 3. Who is counted on Hyperliquid
| Figure | Source | Read |
|---|---|---|
| about 550,000 addresses trade; 1% of them make 86% of market-order volume (199 markets, 28 Jul 2025 to 23 Mar 2026). "An address is not necessarily a trader"; sub-accounts can be tied to a master, unlinked addresses of one person cannot | S7 Barone, Lillo 2026 | [parts] |
| vaults and "automated" (fill frequency plus round-the-clock trading): 0.48% of about 461k users, but 71.9% of volume without an app and 5.6% through apps (Aug 2025 to Apr 2026). A vendor's rule | S8 Hydromancer 2026 | [parts] |
| leaderboard: 37,895 addresses, only 10,395 ever had 25,000 USD or more before the study's start | S9, arXiv 2611.27988 | [parts] |
| no measured share of several addresses per person; no measured share of airdrop farmers | searches | - |

Reward programmes since September 2025 (all [excerpt] from blogs that contradict each other; verify before use):
- Hyperliquid's own points: phases ended November 2024; most sources say no new season; two blogs claim a "Season 2" from March 2026 without an official source.
- Other venues, where farmers may hedge on Hyperliquid (that they do is my inference): Lighter token 30 Dec 2025 (end of its points); edgeX token 31 Mar 2026; Aster in weekly "stages", still running; Extended's weekly points ended early Nov 2026.
- Third-party programmes on Hyperliquid (apps, market deployers such as Kinetiq): exist, no dates found.

Events that changed who counts (all [excerpt]):
- 10 Oct 2025: forced deleveraging, 34,983 executions across 19,337 wallets (arXiv search summary, 2512.01112 or 2612.40535; not opened).
- Oct 2025 on: HIP-3 markets (shares, metals) bring accounts that are not coin buyers. The count's "no colon" rule leaves their positions out, not the people.
- Dec 2025 on: portfolio margin (pre-alpha) and unified accounts (default for new users): "account value" is not comparable over time. A measure built on position size is safer.

## 4. Who sells this view (names and dates only, all [excerpt]; no page opened)
- Binance's own ratios: public for years; the desk holds them from 2020-22 on [desk].
- HyperTracker (CoinMarketMan): every wallet in 8 size cohorts ("Shrimp" 0-250 USD to "Leviathan" 5m+) and 8 profit cohorts, API at about 179 USD a month. No launch date found; existed by October 2025 (post title), search-result age suggests about August 2025.
- HyperliquidWatch ("positioning by size"), Indicia Desk ("whales vs the crowd"), vike.io cohorts, goldrush.dev tracker: no dates.
- Judgement: the view is for sale and free on dashboards for about a year or more; whether anyone ranks MANY coins on it and trades that is not visible.

## Three strongest objections
1. **No evidence for the sign over a week between coins, after funding and past return.** Retail in coins chases rises (S6); net buying ranks coins the other way (S1); the desk's own 7-day figure nearly vanishes without the extreme 1% (-63 to -7 bp). The crowd may be a label for "risen, expensive to hold, volatile".
2. **A small account is not a private buyer.** Addresses are not persons (S7), a few programs make most volume (S7, S8), sub-accounts, hedged legs and point farmers count as "long" or "short" without any view. An exact count of addresses is not an exact count of people.
3. **What retail loses, a follower cannot collect.** The measured loss (S4) is per trade at 2 hours and is mostly fees, spread and forced closing, not a wrong direction over days. A rank book pays its own costs and funding, and the short side of crowd favourites carries squeeze risk. Effect after publication of such ratios: unknown.

## The rule, if tested (not mine to set; the lead has fixed the measure)
Short coins where small accounts lean long, buy where they lean short; payer: private buyers who chase a story and pay funding, costs and forced exits. Why he keeps paying: no source. Data: positions at 00:00 UTC, known by 02:00 (desk). Trades: daily ranking, turnover unknown. Size after publication: none published.
What a test must show: the effect left AFTER funding, past return and size, without the extreme 1%, and after costs on both sides.

## Sources
- S1 Anastasopoulos, Gradojevic, Liu, Maynard, Tsiakas 2024, Order flow and cryptocurrency returns. https://www.efmaefm.org/0EFMAMEETINGS/EFMA%20ANNUAL%20MEETINGS/2025-Greece/papers/OrderFlowpaper.pdf (not reopened today)
- S2 Chernoff, Jagtiani 2024, Philadelphia Fed WP 24-14. https://www.philadelphiafed.org/-/media/frbp/assets/working-papers/2024/wp24-14.pdf
- S3 Dunbar, Owusu-Amoako 2023, J. Behavioral and Experimental Finance 39. https://ideas.repec.org/a/eee/beexfi/v39y2023ics2214635023000266.html
- S4 Jia et al. 2026, Who Loses and Why?, AFT 2026. https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.AFT.2026.36 (not opened by me, see below)
- S5 Zhai 2026, Public Trader Identity. https://arxiv.org/html/2608.04373v4 (first 100k of 131k characters)
- S6 Kogan et al. 2024, Are Cryptos Different? (search summary only)
- S7 Barone, Lillo 2026, Trading in the Sunshine or in the Shade. https://arxiv.org/html/2606.15715
- S8 Hydromancer 2026, https://hydromancer.xyz/blog/how-profitable-are-hyperliquid-frontend-traders and /blog/hyperliquid-third-party-apps-volume
- S9 2026, The Limits of Behavioral Early Warning for Copy-Trading Blow-Ups. https://arxiv.org/html/2611.27988v1
- Looked at, nothing for us: arXiv 2611.05218 (abstract: 1-second wallet features), 2604.26747 (no account ratios in it).

## Sites: robots and terms
| Site | robots.txt | Terms | Result |
|---|---|---|---|
| arxiv.org | /abs, /html, /pdf open, delay 15 s | help page: no indiscriminate downloads | single papers read |
| www.philadelphiafed.org | `*`: /api/, search barred | "Appropriate Use": informational and research use; no excessive access | one PDF |
| hydromancer.xyz | /account, /api/ barred | ToS: no clause on crawlers; no circumventing limits, no resale of data | two blog pages |
| ideas.repec.org | /cgi-bin/ barred | no terms page found | one abstract |
| drops.dagstuhl.de | /api, /metadata barred | /legal-notice answered **403** | **now closed** (was open in cross_asset-r03); paper not opened |
| www.nber.org | answered **403** | not read | **closed** |

## Closed sites (today and earlier)
New today: www.nber.org, drops.dagstuhl.de. Earlier, not requested: see crypto-r01 to r04 and cross_asset-r03 notes (SSRN, mdpi, messari, defillama, medium, substack, coindesk, tokenomist, bitmex, binance.com, core.ac.uk and others). Search summaries showed some of them; none is used as evidence.

## Slips
- info.arxiv.org: its help page was read without reading that host's robots.txt first.
- arXiv requests were single but I did not time the 15 seconds between them.
- The fetch tool saved the Fed PDF to its own result folder; I took the text out with a short script in the scratch folder.
- No page asked a reader to do anything.
