# crypto-r09 scout: the price around the funding stamp (31 Dec 2026)
Tags: [full] page read; [excerpt] part; [summary] search summary only, not opened (all binance.com pages are closed, so every Binance rule here is [summary]).
bp = 0.01%. Forum/practitioner = experience, not evidence. No returns computed.

## A1 Formula (fairly sure)
- F = [P_avg + clamp(I - P_avg, -0.05%, +0.05%)] / (8/N), N = interval in hours, I = 0.01% per 8 h (0.03% a day); some contracts I = 0.
  Binance FAQ https://www.binance.com/en/support/faq/360033525031 and notice of 18 Sep 2025 (brought in the 8/N scaling) https://www.binance.com/en-AE/support/announcement/detail/c00588a7e8504b3eb28d02a2da00530b [summary].
- P_avg: premium index every 5 s (12 a minute, 5,760 per 8 h), weights 1, 2, ... n, so later samples heavier [summary, FAQ].
  Premium index = [max(0, impact bid - index) - max(0, index - impact ask)] / index (from memory).
- Default: while P_avg lies between -0.04% and +0.06% the rate is exactly I (8 h: +0.01%; 4 h: +0.005%; 1 h: +0.00125%). Outside, the rate moves one for one (times N/8)
  with P_avg -/+ 0.05%. So -0.50% on 8 h means an average premium near -0.55%; on 4 h near -1.05%. Arithmetic from the formula above.
- Open: how 4 h contracts were scaled BEFORE 18 Sep 2025.
## A2 Cap and floor (history incomplete) [all summary]
- Base: cap = multiplier (0.75) x maintenance margin ratio of the lowest tier; BTCUSDT +-0.3%. Calculation of the cap changed 11 May 2021 13:00 UTC, content not seen:
  https://www.binance.com/en/support/announcement/130cd2fec1fe474bb06167b2152bd2e9
- 2023: multiplier 0.75 -> 1 for single coins (STORJ 5 Jul, STMX 29 Jul, LPT Aug). Rates of -2.5% seen Jul-Sep 2023 (Guo, below).
- Announced 28 Sep 2023, from 9 Oct 2023 08:30 UTC: +-3% for contracts with maximum leverage 25x or less, later cuts in leverage switch it on silently:
  https://www.binance.com/en/support/announcement/98d6b24d3e5c4f84a8ed04087997d8d0
- +-4% ALPACAUSDT from 29 Apr 2025. +-2% is the usual figure on 2025-26 listings; TradFi contracts +-0.5% to +-2%.
- Open: 2020-21 levels, when 3% became 2%, the cap of each coin over time.
## A3 Interval (dates partly sure) [summary unless said]
- Single switches by hand in 2023: YGG to 2 h 7 Aug; LPT to 4 h 13 Aug; BLZ 14 Aug; IMX and LPT listed for 12 Oct 2023 (dates of YGG/BLZ from Guo [excerpt]).
- From 2 May 2025 (automatic, not announced): a settlement at the cap or floor switches the contract to 1 h; no automatic return in that first notice:
  https://www.binance.com/en/support/announcement/3243c81a35bd4f0c86a37315c3dc96cc . TradFi contracts and price-protected ones are exempt.
- Return rule, two conflicting secondary versions: back to 4 h after 36 hourly rates <= 0.002% (Aug 2025), or after 16 <= 0.025% (from 2 Jan 2026). Open.
- About 80% of Binance USDT perps were on 4 h on 12 Oct 2026 (kevin-wu.org, referral site [excerpt]). For a test the desk does not need the rules: the archive's
  fundingRate rows carry time, interval and rate (data sheet crypto_archive.md). Use the realised time and interval per row.
## A4 Which instant (sure in outline, window uncertain)
- Those holding the position when the system takes it pay or receive; closed before the stamp: nothing. Stamps 00/08/16 UTC (4 h: every 4 h, 1 h: every hour); no move of the clock found.
- Current FAQ wording [summary]: the actual time may deviate by 15 s (opening at 08:00:05 may still be charged). Older wording: up to 1 min (08:00:59 example);
  another line says finishing all payments can take up to 1 min. So a trade within seconds AFTER the stamp can pay or receive; not guaranteed either way.
- Bybit: 5 s on each side not guaranteed [summary]. Practitioner (Guo): settlement usually done within about 30 s.
## A5 Predicted rate (formula sure, display history open)
- The shown "next funding" is the same weighted mean over the samples so far plus the clamp; it moves until the stamp [summary: FAQ, TradingView scripts, docs.coinmetrics.io].
- With weights 1..n the last 5 minutes carry about 2% of an 8 h rate, 4% of a 4 h rate, 16% of a 1 h rate (arithmetic): on 8 h/4 h the number is nearly fixed minutes before.
- From memory: shown since the start (2019); Binance Vision has 1-minute premiumIndexKlines to rebuild it. Not checked: whether the historical display equals that rebuild.
## B Evidence on the price around the stamp
Against easy capture (price moves by about the rate or more):
- maza.trade, "replication" on own data, no author named, tested 18 Oct / published 1 Nov 2026, https://maza.trade/research/funding-rate-timing-arbitrage/ [full page; no code, no table per bucket, no errors]:
  BTC, ETH + 10 liquid alt perps, Jan 2022-Sep 2026, every 8 h stamp, 1-min prices; receiving side 15 min before to 1 min after.
  Adverse move about 1.2 bp per bp of funding; gross about +0.2 bp even in the top funding decile; net -9 to -12 bp taker, -3 to -6 bp maker. No drift in the 15 min before (vs window 4 h later).
  Gaps: the coins, the size of rates in the top decile, 4 h/1 h stamps; liquid alts, so little on -50 bp cases; 16 min window cannot say which minute moves.
- Peter Guo (gitbook; practitioner), 2023, https://peterguo.gitbook.io/cryptoresearch/shi-chang-shen-du-fen-xi/zi-jin-feildi-feng-xian-tao-li-shen-du-yan-jiu [excerpt]:
  API3 8 Aug 2023 00:00 rate -2.5%, fall 3.21% within a minute; STMX 23 Jul 2023 -2.5% twice, falls about 2.0% and 2.4% in a minute. Says a long single leg basically does not pay. Picked cases, no statement or code.
  Same text: Binance+Bybit Mar 2020-Aug 2023, Binance had 138 rates of -1..-2% and 55 of -2..-3% (his count).
- Guo, follow-up ~Sep 2023, .../zi-jin-feilduan-qi-tao-li-de-gao-jie-tao-li-shou-fa-xu [excerpt]: CYBER 2 Sep 2023 -2.5%: short dip then rise, 1-min range about 2.5%.
- Binance Square post https://www.binance.com/zh-CN/square/post/18119854717450 [summary]: many bots make the 1-second swing about as large as the rate. Forum claim, nothing shown.
- Quant Stack Exchange q. 71648 (Marc P, 2022), known only through maza: answers name adverse move, fees, slippage. Site bars programs (robots.txt), not opened.
For capture, or for an incomplete drop:
- No measurement found that the price falls LESS than the rate at large rates. In favour only: Guo's cross-venue (two-leg) cases, where the venue gap, not the stamp, decided (some losses, delayed orders);
  Zhihu and exchange explainers that advise entering 10-20 min before (no data) [summary]. maza's 1.2x has no error band, so 1.0x or a bit less cannot be excluded from the page.
Other measurements:
- jienotas 2026, https://github.com/jienotas/funding-rate-event-study [excerpt README]: BTC/ETH 8 h, Binance+OKX, Apr-Oct 2026, 1,080 events: range +1.6 bp, log turnover +0.16 vs +3 h placebo;
  absolute return flat; author: causal design not identified (venues settle together). Tiny rates, says nothing about large ones.
- Hansen, Kim, Kimbrough 2021, https://arxiv.org/pdf/2109.12142 [excerpt]: BTC/ETH, mainly Oct 2020-Jun 2021: volume and volatility spikes at 00h and 16h, weaker 08h UTC. No signed effect by rate.
- Quarter-hour effect, https://arxiv.org/html/2607.09426v2 [excerpt]: dropping the three funding quarter-hours leaves their pattern unchanged; nothing on the stamp itself.
- arXiv 1912.03270 (BitMEX funding, 8 h data) [excerpt], 2212.06888 He/Manela/Ross/von Wachter (pricing) [not read in substance], 2610.22839 (equity perps, abstract): no minute evidence.
- SSRN hits (closed) [summary]: Yang 7397158, BTC/ETH funding-by-settlement terms do not survive error correction; Zwennes 7744218 a model only.
## C Spread and depth around the stamp
- Ruan, Streltsov, "Perpetual futures contracts and cryptocurrency market quality"; Cornell article 17 Feb 2025 https://business.cornell.edu/centers/2025/02/18/perpetual-futures-contracts-and-cryptocurrency/ [full article, paper not read]:
  SPOT volume and quoted spreads are U-shaped over the 8 h cycle, higher around funding times; effect larger with larger fees [summary]. No figure in bp.
- No measured bid-ask spread or depth of PERPETUALS in the minutes around stamps was found. Nothing on large-rate alt stamps. Archive has bookTicker/bookDepth; range not checked.
## Ideas for the lead (test cards, none shown to pay)
1. Measure first: all Binance stamps with |rate| >= 0.5%, mid or trade price from -15 to +15 min and seconds around 0; drop / rate by bucket, interval, year. Data: fundingRate time and rate (known at the stamp;
   the predicted rate is known before), 1 s/1 min klines, agg trades for seconds. Trades: often in alts (Guo count). Objection: a trade price jumps between bid and ask; spread at the stamp is unmeasured.
2. Collect one payment at extreme negative rates (long at -x min, out at +y). Payer: shorts who stay. Why keeps paying: hedged or short-biased holders for whom leaving and re-entering costs more than the rate.
   Objection: maza and Guo say the price takes it all; fees and slippage come on top. Effect after publication: unknown.
3. Trade the drop's shape instead: overshoot and recovery after the stamp (buy after, pay no funding), or the run-up before it (sell before the stamp). Payer: those forced out at the stamp.
   maza finds no drift before at ordinary rates; nothing measured on the minutes after. Objection: same seconds are contested by bots; no evidence either way at large rates.
Reasoning (mine): a perp already far below index is not bound to jump back; a drop as large as the rate is what traders racing for the payment would produce, not a rule of the contract.
## Not found / for the closed list
- No peer-reviewed or working-paper minute study of large-rate stamps; no practitioner with code or account statement who collected single payments; no perp spread/depth at stamps.
- Refused by robots.txt: quant.stackexchange.com (Disallow: / , add to CLOSED_SITES.md). aeaweb.org bars GPTBot/Amazonbot; its 2026 paper page was not opened. No page carried instructions to the reader.
