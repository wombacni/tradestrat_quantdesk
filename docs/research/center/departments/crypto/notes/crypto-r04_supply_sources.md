# crypto-r04 scout: releases with public dates, and how the vendor makes supply (29 Dec 2026)

Written without seeing any data or price. List: `crypto-r04_releases.csv` (51 rows: 28 releases, 2 releases that did not happen, 12 swaps, 8 burns, 1 mint).
Releases by year 2021/22/23/24: 3/6/7/12; sure 12, likely 9, doubtful 7. LDO 2021 and WLD 2024 are daily streams, not cliffs; FLOW is a step followed by a stream.

## How to use the list
- Test against TOKENS, not percent: the circulating base differs between sources by up to a third (ID, APE, ARB, TIA).
- "Scheduled" is not "counted": IMX (135m of 255m re-locked), PYTH (much to program wallets), AXS (not all circulated at once), APT (part already monthly).
  A vendor may rightly step by less. Do not count these as misses without reading the remark.
- Cleanest cases (date and count): DYDX 2023-12-01, ARB 2024-03-16, OP 2023-05-31, TIA 2024-10-31, HFT 2023-11-07; also STRK 2024-04-15 (small, 64m), BLUR, PYTH, ALT.
- Negative controls: DYDX 2023-02-03 and STRK 2024-04-15 (old size 1.34bn): no such step. Flat stretches expected: ALT 26 Jul 2024 to 24 Jan 2025.
- Step days may be off by one: vendor price is 00:00 UTC, many releases happen later that day (WLD, PYTH 14:00; TIA by time zone). Allow -1/+3 days (my proposal).

## Task C: how the figure is made
1. Coin Metrics, market capitalisation page [full, summary by fetch tool] https://kb.talostrading.com/coinmetrics/network-data/network-data-overview/market/market-capitalization
   (docs.coinmetrics.io now redirects there). CapMrktEstUSD = circulating supply x PriceUSD (close 00:00 UTC). Supply "reported by the projects or other derived sources",
   taken through third-party APIs: CoinGecko (from the project's own supply endpoint, or for ERC-20 from Etherscan). No start date, no word on restatements or backfill.
2. Coin Metrics search summaries [excerpt]: coverage widened to 309 assets when the metric entered community data; without a CoinGecko supply endpoint, documentation
   figures or block explorers are used. The announcement (coinmetrics.io/?p=11020) now redirects to a talos.com product page: not read, date of the start not found.
   So source of supply can differ BY COIN, and may have changed over time without notice.
3. CoinGecko methodology [full, fetch summary] https://www.coingecko.com/en/methodology : supply obtained from token teams and checked by CoinGecko; for tokens,
   total minus locked addresses (foundation, investor, team), addresses named by the teams, balances read from explorers; PoW pre-mines counted. NO dated change of this method shown.
4. CoinGecko help article [excerpt: search summary only; support.coingecko.com forbids Claude bots, page not requested]: circulating excludes team/foundation holdings
   even when unlocked. If so, a release to team or foundation need not move the figure at all. Conflicts in part with the older pre-mine rule. Date unknown.
5. Dated changes of CoinGecko's method or restatements of history: NOT FOUND. The Immutable case (supply first counted only distributed tokens, later per whitepaper;
   undated thread, excerpt) shows that a project's reporting can switch, which would look like a release in cap/price.

## Task C: new papers since the older note (nothing with returns after costs AND dead coins AND supply sorting found)
- Guo, April 2026, SSRN 6636258: already in the r02 note (D1).
- Khoja, Aug 2026, "Skin in the Chain", SSRN 7314420 [excerpt: search summary; SSRN closed]. LOCKED (staked/dormant) share, not supply growth: one sd more staking
  +0.7% a month among cheap coins, -3.0% among expensive. Sample years, costs, dead coins not seen.
- Ballis, Ioannidis, Oct 2026, arXiv 2610.23283 [abstract] https://arxiv.org/abs/2610.23283 : 8,970 listed assets, 2013-2026, entries and exits observed; bottom decile's
  paper returns absent among assets that trade. No supply variable. Useful only as a warning on small coins.
- Frontiers in Blockchain 2026, 10.3389/fbloc.2026.1817622 [excerpt]: Ethereum only, unlocks against ETH price; not a cross-section.
- arXiv 2602.07046 (Farzulla) [full, fetch summary]: not about unlocks; ignore.
No new figure on size after costs. No time was spent on replications beyond this one search.

## Sources of the list and how much was read
- [full page, through the fetch tool's summary] Arbitrum docs https://docs.arbitrum.foundation/airdrop-eligibility-distribution (first unlock one year after 16 Mar 2023);
  Starknet docs https://docs.starknet.io/learn/protocol/strk (schedule); Ethena docs (not used: cliff is 2025).
- Everything else: [excerpt], the search engine's summary of the page named in the row; the page itself was not opened. This includes rows marked `primary`
  (dYdX, Binance, Polygon, Aave, BNB Chain, BitTorrent): the KIND of source is primary, my reading of it is a summary. Summaries can be wrong: before a row decides a
  verdict, open its page where allowed.
- [memory], marked in the rows: COCOS 2021 redenomination; days of BNB 18th and 21st burns, AVAX Feb 2024, UNI burn; APE circulating 368m; APT monthly community part.
- Secondary sources are news sites repeating Token Unlocks: one origin, so agreement between them is not independent confirmation.

## Not found
Reliable counts for SUI 3 May 2024, SEI 15 Aug 2024, FLOW 16 Oct 2021; a cliff amount for ACE Dec 2024, SAND Feb 2024, GMT (linear from Mar 2023, no cliff),
GAL, NEAR Oct 2021 (no cliff seen), CYBER, ARKM (daily stream from Jul 2024, per one report), KNC mints and burns; large cliffs early 2021.
Left out as outside 2021-24: ENA 5 Mar 2025 (2.07bn), JUP 31 Jan 2025, EIGEN investor cliff 30 Sep 2025, MANTA 2025. UNI Sep 2024 is the END of vesting (no step).

## Access
Closed to us by robots and not requested: dydx.foundation, www.coindesk.com, support.coingecko.com (all name Claude bots); tokenomist.ai, defillama.com, messari.io, SSRN
(from r02). Their names appear in search summaries; dydx/coindesk/defillama URLs are cited as found, not opened. 429 and therefore ended: solana.com, aptosfoundation.org.
404: docs.optimism.io/op-token, one Avalanche blog, one Axie page. robots.txt was read before first fetch of new hosts (avax.network/avalanche.com,
whitepaper.axieinfinity.com redirect or host partly after or not checked: avalanche.com not checked). Terms pages of the fetched sites were not read. No instructions to
the reader were followed; the Axie "not found" page invited queries with extra parameters (ignored).

## Task D: causes of 36 one-day supply steps (`crypto-r04_steps.csv`, in the store; no data or price seen)
- By cause: release 5 (sure 1, likely 3, doubtful 1), swap 3 (likely 2, doubtful 1), recount 2 (likely 1, doubtful 1), emission 1 (likely), unknown 25.
- By year (rel/swap/recount/emission/unknown): 2021 0/1/0/0/8; 2022 1/0/1/0/7; 2023 2/1/1/0/5; 2024 2/1/0/1/5.
- Releases: IMX 2022-11, APT 2023-11, GMT 2023-05, XAI 2024-08, ZETA 2024-10. Vendor day lags the event by 1-3 days (XAI 23 days).
- Corrections seen: new token of a swap counted as holders move (KNC, GALA v2, RBN to AEVO); old release counted months late (MATIC, inferred);
  long-held treasury/vested tokens added in one go (GTC). Likely but unproven, left unknown: SRM, ANKR, KSM, CVC, ENJ (size excludes a release).
- One step is an exploit mint later burned (GALA 2024-05, one of 2 `undone30` rows): a filter for `undone30` would remove it.
- `unknown` is not proof of a vendor error: at most 3 searches, news summaries only, small steps (10-20%) rarely get a headline.
- Access: enjin.io answered 403 (site ended). One page fetched: gov.gitcoin.co forum reply of 27 Nov 2022 (robots read first). Rest: search summaries.
