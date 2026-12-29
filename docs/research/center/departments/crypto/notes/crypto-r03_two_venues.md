# crypto-r03, scout: Hyperliquid against Binance (29 December 2026)

## Access log
- hyperliquid.gitbook.io: robots.txt empty; no terms page of the docs found in its page list; the docs offer .md and llms.txt to programs. Read.
- app.hyperliquid.xyz: robots.txt open; /terms is a script-built page, text NOT readable.
- web.archive.org: no robots.txt (404); archive.org terms page not readable, so no archived pages opened. History of the docs is therefore NOT checked that way.
- arxiv.org: robots read (15 s delay); abs/pdf/html only. archive.org not used further.
- substack.com terms bar scraping: no substack page opened. bitmex.com terms unreadable: not opened. SSRN, MDPI, news sites: search excerpts only.
- raw.githubusercontent.com: one README (not used, gross single-venue). Closed sites of the brief: not opened.
- One wrong arXiv id (2601.06084, unrelated paper) was opened and is not used. No instructions in any page were followed (GitBook pages invite an "ask" query; not used).

## Q1. Rules (Hyperliquid docs, undated pages, read 29 Dec 2026; "today" = that date)
S1 Hyperliquid, n.d., Funding, https://hyperliquid.gitbook.io/hyperliquid-docs/trading/funding ; full.
- 8-hour rate F = average premium P + clamp(0.01% - P, -0.05%, +0.05%); paid hourly at F/8. Interest part 0.00125% an hour = 11.6% a year to shorts.
- P: sampled every 5 s, averaged over the hour; = [max(impact bid - oracle, 0) - max(oracle - impact ask, 0)] / oracle.
- Cap 0.5% an HOUR, all assets. Payment = size x ORACLE price x rate.
S2 Contract specifications, .../trading/contract-specifications ; full.
- Impact notional: 20,000 USDC for BTC and ETH, 6,000 for all other assets.
- Contracts are USDT-denominated, USDC-margined, no conversion applied (quanto). HYPE and PURR are USDC-denominated.
S3 Oracle and Robust price indices, .../hypercore/oracle , .../trading/robust-price-indices ; full.
- Oracle: every 3 s, stake-weighted median of validators; each takes weighted median of spot mids: Binance 3, OKX 2, Bybit 2, Kraken, Kucoin, Gate, MEXC, Bitfinex, HL 1.
- Mark: median of (oracle + 150 s EMA of HL mid-oracle), HL bid/ask/last, weighted perp mids of Binance 3, OKX 2, Bybit 2, Gate 1, MEXC 1.
S4 Fees, .../trading/fees ; full.
- Base perp tier (under 5M USD 14-day volume): taker 0.045%, maker 0.015%. Maker rebates only above 0.5% share of all maker volume (-0.001 to -0.003%). Staking HYPE gives 5-40% off; referral discount on first 25M.
S5 Margining, Margin tiers, Liquidations, Auto-deleveraging ; full.
- Maintenance margin = half the initial margin at max leverage (max 3x-40x), so 1.25% to 16.7% of notional. A 2,500 USD position is in the lowest tier of every coin. At leverage 1 isolated, a short is liquidated only after +97% (40x coin), +90% (10x) or +71% (3x); a long practically not. (my arithmetic from the formula)
- Forced closing: full size sent to the book as market order; above 100k USDC only 20% first; below 2/3 of maintenance margin the liquidator vault (HLP) takes the position and the maintenance margin is not returned. No clearance fee.
- ADL: when an account or isolated position goes negative, holders on the OPPOSITE side are ranked by (mark/entry) x (notional/account value) and closed "at the previous mark price". So YES: the winning leg of a hedged pair can be closed; the other exchange's leg stays open and no offset is recognised. A 1x leg ranks behind levered ones but is not exempt.
- Delisting: validator vote; settled at 1-hour time-weighted spot oracle price.
S6 USDC and API pages: .../for-developers/api/usdc , .../hypercore/usdc , .../for-developers/api/exchange-endpoint ; full / excerpt (withdraw section only).
- CCTP (Circle) is now preferred; the old Arbitrum bridge is deprecated and holds under 10% of USDC there. Old bridge: deposit under 1 min, minimum 5 USDC (less is lost); withdrawal signed by the user, executed by validators, 3-4 min (other page: about 5 min) with a 1 USD fee.

### History of the rules (the docs are undated; what could not be shown)
- Funding cap: today's page says 0.5% an hour. FROM MEMORY the page said 4% an hour in 2023-24; a third-party page in a search excerpt also still says 4%. So the cap very likely changed; date not found.
- Impact notional by coin in 2023-24: no change found, but NOT verified. The data carries impact prices, not the size.
- Fees 2023-24: not found in any source. FROM MEMORY: at first 0.025% taker and a small maker rebate (0.002%), later tiers with base about 0.035% / 0.01% (2024), and 0.045% / 0.015% since May 2025. Treat as unchecked; for a backtest charge today's 0.045%, the higher figure.
- Formula and oracle changes since 2023: none found, none ruled out. The oracle list contains MEXC, Gate and Bitfinex; whether it did in 2023 is unchecked.

### Stops and overrides (all excerpts of search results, news; not read)
- 29 Jul 2025, about 14:10-14:47 UTC: API delayed, users could not close; about 2m USD refunded (The Block, 2025, https://www.theblock.co/post/364798/hyperliquid-outage-api-traffic-spike-not-hack-vulnerability-exploit).
- 12 Nov 2025: bridge withdrawals stopped about 25 min by its automatic lock after the POPCAT loss of the HLP vault (Decrypt, 2025, https://decrypt.co/348355/hyperliquid-paused-some-withdrawals-popcat-trader-scrutiny).
- FROM MEMORY: March 2025, JELLY: validators delisted and settled all positions at a price far below the oracle of the moment. A hedged holder's leg can be settled by vote.

## Q2. The trade across exchanges
S7 He, Manela, Ross, von Wachter, 2022 (v7 later), Fundamentals of Perpetual Futures, https://arxiv.org/html/2212.06888v7 ; parts (passages on cross-exchange).
- Binance-Bybit BTC funding correlation 0.74 (gross, their 2020s sample). Why gaps survive: no cross-margin across venues, both legs funded separately; thinner venue has larger price response. No Hyperliquid, no net return of the cross-venue trade.
S8 T. Lau, 2026, The Funding Carry and a Cross-Venue Spread..., SSRN 6993978, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6993978 ; EXCERPT only, not peer-reviewed.
- Hyperliquid funding above Binance and Bybit by about 7% a year on the same assets: 14.7% in 2024, 4.6% in 2025 (on the notional, apparently before trading costs; cost basis NOT seen). "About 5% on deployed capital" with the short leg at 2-3x.
- For our fully paid form that is at most half: about 7% of all money in 2024, about 2% in 2025, BEFORE fees, spread and price gap (my arithmetic).
S9 BitMEX (seller of one leg), 2025, Harvest Funding Payments on Hyperliquid, https://www.bitmex.com/blog/harvest-funding-payments-on-hyperliquid ; EXCERPT only. 1 Jan-30 Jun 2025, long Hyperliquid short BitMEX (not Binance): about 15.6% SOL, 15.7% AVAX a year, GROSS, on notional. Note the direction.
S10 K. Longmore (Robot Wealth), 2025, Hyperliquid Carry Looks Trendy, https://edgealchemy.robotwealth.com/p/hyperliquid-carry-looks-trendy ; EXCERPT only. Single-venue carry that did well on Binance did clearly worse on Hyperliquid from early 2024: prices moved against the collecting side. A warning that funding gaps there may be paid back in price (basis between venues).
S11 P. Zhivkov, 2026, The Two-Tiered Structure of Cryptocurrency Funding Rate Markets, Mathematics 14(2), https://doi.org/10.3390/math14020346 ; EXCERPT only (MDPI closed). 26 exchanges, 35.7m observations; says costs and spread-reversal risk keep arbitrage from closing gaps. Net size of the trade: not seen.
- Why not competed away (S7, S8, S11): capital paid twice and not nettable, venue and contract risk of a chain exchange, gaps that reverse, small depth in the coins where the gap is large. Shrinking: S8 14.7% to 4.6% in one year.

### People who lost
S12 T. Chitra, 2025, Autodeleveraging: Impossibilities and Optimization, https://arxiv.org/html/2512.01112v2 ; parts (introduction, results summary). Author sells risk services (Gauntlet).
- Hyperliquid, 10 Oct 2025, 12 minutes: about 2.1bn USD of winners' profit auto-deleveraged, 34,983 executions, 19,337 wallets, 162 tickers. His "653m too much" is disputed by Hyperliquid's founder (excerpt).
- Excerpts only, unnamed and unverified: hedgers lost a profitable short by ADL and kept the unprotected long; "several basis funds" reportedly hurt (e.g. https://blog.summer.fi/the-market-structure-reforms-that-will-compel-institutional-capital-2/). NO named fund, account statement or own report of a Hyperliquid-Binance hedger found.
- Same day, excerpt: Binance also used ADL; USDe fell to about 0.65 on Binance (collateral there), Binance reimbursed over 283m USD (Cointelegraph 2025, https://cointelegraph.com/news/usde-depeg-oracle-issues-ethena-founder). So the Binance leg is not safe either.
- USDC against USDT: Hyperliquid contracts are USDT-priced but USDC-margined without conversion (S2), Binance's are USDT-margined: the price legs match, the two cash balances do not. No source on a USDC/USDT gap hurting this trade (not found). FROM MEMORY: USDC traded near 0.88 in March 2023, before the data window.
- Ethena: nothing usable on a cross-venue book or its losses found. Delta-neutral vaults: nothing with figures found.

## Q3. Does one exchange lead?
- B. C. Lim, 2026, Binance Leads, but Some Wallets Anticipate..., SSRN 6993378, https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6993378 ; EXCERPT. BTC, May-June 2026: Binance leads Hyperliquid in every price-discovery window.
- Arrakis, 2026, Why Hyperliquid Lags Binance, https://arrakis.finance/blog/crypto-price-discovery ; EXCERPT, a market maker's blog. Binance leads for 29 of 29 assets, by well under a second to about a second (block time).
- So the price lead on record is sub-second, useless at half a day. S11 claims information in FUNDING RATES flows only from central to decentralised venues (excerpt; frequency hourly or shorter). Nothing found on a lead of half a day or longer. Note the oracle and mark are built mostly from central prices (S3), so Hyperliquid is tied to them by rule.

## Who pays, and the strongest objection
- Payer: longs on Hyperliquid who want leverage there and do not (or cannot) use Binance; the fixed 11.6% interest part is the same on both, so the gap is premium.
- Objection: fully paid on both sides the reported gap is halved on all money (about 7% in 2024, 2% in 2025, gross), against a T-bill of 4-5%; fees of four fills alone are about 0.2% of one leg at base taker (4 x 0.045% Hyperliquid and Binance near 0.04-0.05%, from memory) per round trip; and in the crash that hurts, ADL can cut the winning leg only.

## Rules in one table
| rule of the exchange | value | since when | how sure |
|---|---|---|---|
| funding payment | hourly, 1/8 of 8-hour rate, on oracle price | today; hourly since 2023 (memory) | formula: high today |
| funding formula | P + clamp(0.01% - P, +-0.05%), P from impact prices | change dates not found | high today |
| funding cap | 0.5% per hour | unknown; 4% earlier (memory) | today high, history low |
| impact notional | 20,000 USDC BTC/ETH, 6,000 others | unknown | today high, history low |
| base fee perp | taker 0.045%, maker 0.015% | May 2025 (memory) | today high |
| base fee 2023-24 | about 0.025% to 0.035% taker | (memory) | low |
| maker rebate | -0.001 to -0.003% above 0.5% maker share | unknown | today high, irrelevant for us |
| maintenance margin | half of initial at max leverage: 1.25-16.7% | unknown | high today |
| forced close | book order; under 2/3 of maintenance to HLP, margin lost | unknown | high today |
| ADL | opposite side, ranked by profit x leverage, at previous mark | unknown | high today; winner can be closed |
| USDC out | old bridge 1 USD, 3-5 min; CCTP now preferred, its fee not found | - | medium |
| USDC in | minimum 5 USDC on old bridge | - | high for old bridge |

## Not found
Dates of any rule change since 2023; impact notional and fees as they were in 2023-24; CCTP withdrawal fee and limits; a net-of-cost figure for the Hyperliquid-Binance trade; a named loser with figures; any lead of half a day or longer.
