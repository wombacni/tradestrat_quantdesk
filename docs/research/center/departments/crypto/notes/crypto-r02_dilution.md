# crypto-r02 scout: dilution (supply growth, unlocks) (29 Dec 2026)

Status: DONE. Nothing computed. Reading marks: [full] / [abstract] / [excerpt] (WebFetch summary or search snippet) / [memory].
Not requested again: ssrn.com (403 in crypto-r01), defillama.com, tokenomist paid data.

## Sources
D1. Yulin Guo, April 2026, "Token Supply and the Cross-Section of Cryptocurrency Returns", SSRN 6636258
    https://papers.ssrn.com/sol3/papers.cfm?abstract_id=6636258 [excerpt: search snippet only, page not requested]. Preprint.
    252,211 coin-weeks, 3,333 coins: recent growth of circulating supply predicts lower weekly returns; between-coin and within-coin effects differ. No size seen.
    Later search snippet (same page): slope on supply growth between coins -1.145, within a coin -0.150 (units not shown); with coin and week fixed effects
    smaller and imprecise. Keywords: dilution, FDV premium. No costs, period or portfolio spread seen.
D2. Keyrock, 5 Dec 2024 (updated 8 Jul 2025), "From locked to liquidity" https://keyrock.com/from-locked-to-liquidity-what-16000-token-unlocks-teach-us/ [excerpt].
    40 tokens, 16,000 composite events, ETH-weighted, no dates of sample, no costs. Large unlocks: fall in the 30 days before, stable within 14 days after;
    team unlocks about -25% (statistic and window unclear), ecosystem +1.2%; chart of recipients uses medians. First cliff typically 10-50% of an
    allocation, after about a third of the vesting period. Share of cliffs not given.
D3. ibrohimtolibboyev, GitHub "tokenomics-stress-lab" https://github.com/ibrohimtolibboyev/tokenomics-stress-lab [excerpt]. Code and data, MIT, not reviewed.
    60 insider/investor cliff unlocks, 33 tokens, 2022-2026, days -30..+30 against BITCOIN (not other coins): mean -16.5%, median -18.3%, 77% negative.
    No costs. Dates are taken from DefiLlama schedules (today's version; that site's terms forbid programs): not usable as data for us.
D4. arXiv 2405.15716, "Empirical Crypto Asset Pricing" https://arxiv.org/html/2405.15716v1 [excerpt]. 2018-2022, up to 204 coins weekly: NO supply-growth,
    float or unlock characteristic tested. So the large characteristic studies do not cover this.
D5. Binance Research, May 2024, "Low Float & High FDV" https://public.bnbstatic.com/static/files/research/low-float-and-high-fdv-how-did-we-get-here.pdf
    NOT READ (PDF text not extractable here). Only via search snippets: market cap/FDV of 2024 launches 12.3%.
D6. nvinnikov, GitHub "token-unlock-study", rules frozen 25 Nov 2026 https://github.com/nvinnikov/token-unlock-study and /blob/main/backtest/RESULTS.md
    [excerpt of both]. Code MIT; unlock dates from DefiLlama's schedules as of today (may be edited afterwards; its terms forbid programs: we cannot copy the data).
    786 cliffs >= 1% of supply, 68 tokens with a Hyperliquid perpetual, 2023-2026. Token minus BTC, 7 days before: >=10% size mean -7.6%, median -9.1%
    (95 events), minus the same token on random dates -5.6%; 3-10%: -1.3%; 1-3%: -0.9%. >=10%: -30..0 days -15.2% (-6.6% over control); 0..+14 +0.4% over control.
    Short hedged, net of funding and 0.4%: mean +6.3%, median +8.3%, 86 trades; by year 2023 +2.4% (11), 2024 +7.4% (32), 2025 +8.6% (28), 2026 +2.6%
    (15, interval spans zero). Paper trading: 0 of 20 closed. Few tokens with repeated monthly cliffs.
D7. tabusaym, GitHub "bdc-rates", PR 8 merged 12 Dec 2026, report https://github.com/tabusaym/bdc-rates/blob/main/reports/m17_token_unlocks_results.md [excerpt].
    Pre-registered; DefiLlama dates; insider cliffs >= 0.5% of max supply; against BTC and ETH; 1.2% round trip; development about 2020-24, holdout about 2024-26
    (years inferred). Short t-31 to t-1: +4.0% (N 406, t 1.9) / +3.6% (N 597, t 1.5); short t-1 to t+14: +1.5% / +3.6% (t 3.3); NO rule passes all three tests;
    buying the rebound -6% to -2%. The same tokens on quiet days: +2.6% per 30 days in development, -3.5% in holdout. Means only.
D8. Vestream (vendor), Dec 2026 https://www.vestream.io/resources/why-token-prices-fall-before-unlocks [excerpt]. 243 large unlocks, 83 tokens, against the same
    token's ordinary weeks: no unusual fall before; after, 68% lower a week later against 63% of ordinary weeks. Method not shown in detail. Counter-evidence.
D9. Authors not seen, "Token governance in initial coin offerings", Small Business Economics 64 (2025), https://link.springer.com/article/10.1007/s11187-024-00945-9
    [excerpt: search snippet; page answered 503]. 759 token sales before 2021: a disclosed cliff/lock-up goes with about 38% LOWER 12-month abnormal return
    (cross-section, not an event at expiry; ICO era).
D10. Messari, Aug 2024, "Don't look down" https://messari.io/report/don-t-look-down-navigating-markets-around-cliff-unlocks [excerpt: search snippet only; the
    redirect answered 429]. Cliffs >= 5% of circulating supply matter most; relative weakness mainly in days -7..+7. No figures.
D11. Tokenomist (vendor) 236 unlocks, as quoted by Cryptolaxy https://cryptolaxy.com/blog/do-token-unlocks-push-prices-down-what-the-data-says [excerpt, secondary]:
    one month median -16.3% against BTC, -4.85% against matched peers; month before -14.7% (n=164). tokenomist.ai answers 403 to programs
    ("automated access not permitted"): closed from now on (crypto-r01 had read its glossary through WebFetch: tell the head).
D12. Liquifi vesting benchmarks, only as quoted e.g. https://unitypad.org/learn/cliff-vesting-crypto/ [excerpt: search snippet, secondary; original reported offline]:
    about 38% of projects use a one-year cliff, about 31% none. Sample and years unknown; no share for 6 months.
D13. Guo, Sang, Tu, Wang, "Cross-cryptocurrency return predictability", J. Economic Dynamics and Control 163 (2024) 104863; SSRN 3974583 [abstract/snippet only].
    Binance minute data; long-short about 2.16% a DAY out of sample after costs. No result for 3 to 7 days holding, no sample years seen. The open copy
    (ink.library.smu.edu.sg) sits behind a bot check: not read. A figure per day says nothing about a book held for days.
D14. Coin Metrics community API catalogue https://community-api.coinmetrics.io/v4/catalog-v2/asset-metrics?metrics=SplyCur [excerpt]: 139 assets, daily,
    BTC from 2009 to 28 Dec 2026, all community; SOL, APT, ARB, OP, SUI not listed. SplyFF (free float): empty list, none for free.
D15. Zenodo 14033671, CC BY 4.0, "CoinMarketCap_Cripto_Data" https://zenodo.org/records/14033671 [excerpt]: one 45 kB file, no description: too small for a
    daily history, and the licence of CoinMarketCap data re-uploaded is doubtful. GitHub terrylica/crypto-marketcap-rank
    https://github.com/terrylica/crypto-marketcap-rank [excerpt]: CoinGecko source, no supply column, own page warns of redistribution limits: not usable.
D16. Binance, open-interest statistics, https://developers.binance.com/docs/derivatives/usds-margined-futures/market-data/rest-api/Open-Interest-Statistics
    [excerpt: search snippet]: the answer carries a field CMCCirculatingSupply beside open interest; only the last 30 days are served. Could be collected
    FORWARD from now; no history. Terms not read.

## 1. Size

| Source | Period, sample | Contrast | Horizon | Mean | Median | Costs |
|---|---|---|---|---|---|---|
| Guo 2026 (D1) | 3,333 coins, weekly; years not seen | supply growth, slope | 1 week | between -1.145, within -0.150 (units unseen) | - | none seen |
| Tokenomist via D11 (secondary) | 236 unlocks; years not seen | against matched peers | 1 month after | - | **-4.85%** (-16.3% against BTC) | none |
| Tokenomist glossary (crypto-r01 S6) | 236 unlocks | against similar tokens | 1 month | -2.6% established (ns), -16.0% recently listed | - | none |
| nvinnikov (D6) | 2023-26, 68 tokens | >=10% of supply, minus same token random days (not other coins) | 7 days before | -5.6% | raw vs BTC -9.1% | gross |
| same | 95 events | same | 30 days before | -6.6% | - | gross |
| same | 86 trades | short, BTC hedge | 7 days before | +6.3% | +8.3% | net funding, 0.4% |
| tabusaym (D7) | about 2020-26, ~600 holdout | insider >=0.5%, vs BTC/ETH | t-31 to t-1 | 3.6% to 4.0% fall (t 1.5 to 1.9) | - | before costs; net +2.1% holdout |
| Small Business Econ. (D9) | 759 sales before 2021 | with against without cliff/lock-up | 12 months | about -38% | - | none |

After publication: nothing followed up. Since 2023: D6 shows no decay to 2025, weak 2026 (+2.6%, spans zero). For a SLOW BOOK long stand-still / short growing
supply NO portfolio spread, Sharpe or cost figure was found anywhere. Large characteristic studies do not test supply growth (D4).

## 2. Timing around the first cliff
- First release: 10-50% of an allocation after about a third of the vesting (D2). Share of CIRCULATING supply at the first cliff of a typical 2020-24 launch: not found.
- Share with a cliff: 12 months about 38%, none 31% (D12, weak); 6 months: not found. Industry norm (guides only): team 12 months, investors 6-12.
- Date counted from: token event, not first perpetual or first trade; no source measures the gap. The "first birthday" stand-in is therefore untested.
- Before or after: mostly before (D2; D6: -15% vs BTC in days -30..0 for >=10%, nothing over control in 0..+14). Against: D7 finds falls after too (holdout),
  D8 finds no fall before at all. Not settled.

## 3. Free data

| Candidate | Metric | Coins | Span | Dead coins | Value known when | Licence / access | Verdict |
|---|---|---|---|---|---|---|---|
| Coin Metrics community | SplyCur daily | 139, many young tokens missing | to 2026 | some | not point in time (crypto-r01) | CC BY-NC 4.0 | owner decides; misses the coins that matter |
| Coin Metrics community | CapMrktEstUSD (cap, not supply) | 864 | 2018-26 | 69 ended before 2026 | not point in time | CC BY-NC 4.0 | cap/price gives an implied supply; method changes unknown; owner |
| Coin Metrics | SplyFF | 0 | - | - | - | - | none free |
| DefiLlama schedules / copies on GitHub | unlock dates | hundreds | - | partly | today's version, edited later | terms forbid programs | not usable |
| Tokenomist, CryptoRank, Messari | schedules | many | - | - | - | paid; Tokenomist refuses programs | closed |
| Unlock Pulse (billibo6.github.io) [snippet] | next 60 days | - | forward only | - | - | CC BY 4.0, but built from CoinMarketCap/DefiLlama | not usable |
| Zenodo, terrylica | see D15 | - | - | - | - | - | not usable |
| Harvard Dataverse, Figshare | - | - | - | - | - | robots request answered 202 (check) | not opened |
| Mendeley | nothing found by search | - | - | - | - | - | - |
| Binance openInterestHist | CMCCirculatingSupply | all perps | last 30 days | no | at the time, if collected | terms not read | forward collection only |

**No free, point-in-time supply or unlock history with dead coins for 2020-26 was found.**

## 4. The case against
- Already priced / mostly market: against matched peers the month shrinks from -16% to -5% median (D11), to nothing significant for established tokens (r01 S6).
  The same young tokens drift down without unlocks (D7: -3.5% per 30 days on quiet days in 2024-26). D8: after-unlock fall rate barely above ordinary weeks.
- Pre-registered test fails (D7). D6's success is a choice of window and size on today's schedules (86 trades), no closed paper trade yet.
- Between, not within: supply growth works across coins much more than within a coin (D1): may be a label for young, low-float, small coins, which the desk's
  size, age and momentum signals may already hold.
- Crowded short: negative funding on 41-44% of days for >=10% unlocks against 24% (r01 S6). But in D6 funding cost was small on average (-0.24% a week,
  worst -3.9%) and paying weeks earned more.
- Squeeze: worst single trade -37.8% in a week (D6); 5th-95th percentile about -45% to +36% per event (D7). No study of squeezes against float was found.

## Not found
Portfolio spread of a supply-growth sort after costs; share of 6-month cliffs; size of the first cliff in circulating supply; anything that compares a first
birthday (without schedule) with other coins; point-in-time schedules; Guo et al. at 3-7 days.

## Access
tokenomist.ai refuses programs (403). messari/blockworks 429, link.springer.com 503, ink.library.smu.edu.sg and acfr.aut.ac.nz bot check: not read, ended.
medium.com robots bars AI agents: not opened. SSRN, DefiLlama not requested. Honest note: for several sites (keyrock, github, arxiv, springer, bnbstatic,
streamflow, cryptolaxy, vestream, coinmetrics) robots.txt was looked at only AFTER the first page request; none forbids the pages read. No instructions to
the reader were seen on any page. The Binance Research PDF was saved by the fetch tool itself and not read.
