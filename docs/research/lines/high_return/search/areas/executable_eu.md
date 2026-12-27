# Area executable_eu: can a private investor in Germany execute what the search proposes?

State: 26 Dec 2026. No new strategy here. Development data only (to 31 Dec 2021). Nothing on brokers, markets to use
or tax was researched; no advice. Code and `trials.csv`: `scripts/research/search/executable_eu/`.

**The problem.** The candidates are written with US-listed funds (SPY, TLT, GLD and so on). EU retail clients often
cannot buy them, because they have no key information document under the EU product rules (PRIIPs). A paper account
does not show this. US single stocks and coins are a different matter.

## Table for the owner

"With European funds" means the rule can be run with products listed in Europe. It does not mean the screened figure
carries over.

| Candidate or idea | Executable from Germany | What changes | Check with your broker |
|---|---|---|---|
| Momentum books, `pf_turn_filter`, `pf_stagger` | **yes** (US stocks) | only the money parked while out: a USD T-bill fund (IB01) or a euro overnight fund (XEON) | US shares, fractional shares or not, fee and currency conversion per order |
| US23 c (small US companies) | **yes** (US stocks) | nothing; 40 names, some small | that these names can be bought, fees on 4 to 6 changes a month |
| `pf_two_part_filter` with T-bills or gold as the calm half | **yes, with European funds** | IB01; Xetra-Gold or a gold ETC | the ISINs below; custody charge on the gold product |
| `pf_two_part_filter` as written (`rb_core` and the 28-fund trend sleeve) | **only in part** | `rb_core` has European funds; the trend sleeve has no complete European set and was **not tested** (currencies and several commodities exist only as ETCs or not at all) | whether he wants 30 products at all |
| `ev20` Treasury calendar | **yes, with European funds** | IS04 (20+ year); bought one day later than screened; history from 2015 | 24 orders a year, closing auction on Xetra, spread |
| `ev25` newsy months (and `ev49`) | **yes, with European funds** (not rerun) | S&P 500 UCITS for SPY; fills at the European close | fee per switch |
| EA03 (2x fund in an uptrend) | **yes, with European funds** | DBPG (Xtrackers S&P 500 2x) for SSO | whether leveraged ETFs are open to him (often a knowledge test) |
| EA52 (inflation or nominal Treasuries) | **yes, with European funds** | IUST and IUSM for TIP and IEF; DBC is only read as a signal | currency: unhedged, the euro swings double the loss |
| EA36, EA34 (growth or value) | **no, as screened** | Russell 1000 Growth and Value UCITS exist only since June 2023; EA36 also needs a dollar-index fund, which I did not find | |
| EA12, EA21, EA29 (rotating hedges) | **no, as screened** | dollar-index leg (UUP) has no counterpart found; leaving it out or using USD cash is a different rule, not tested | |
| EA26 (VIXY), EA30 (UPRO and TMF) | **only in a paper account** | no 1x VIX fund (only 2.25x products), no 3x 20+ year Treasury product found | |
| `ev17`, `ev35` (stock-bond switch), `pf_add_tsy_eom`, `IN47` (month end) | **with European funds, not tested** | S&P 500, 20+ or 7-10 year Treasury UCITS; every switch at the next Xetra close | as `ev20` |
| `US12`, `US22`, `US31`, `ev06`, `ev08`, `ev15`, `ev16` | **yes** (US stocks, long side) | the short or benchmark leg (`ev15` against QQQ) is a comparison only | as US23 |
| `IN02` (out from noon New York, 18:00 German time) | **no / only in a paper account** | Xetra is shut at noon New York | |
| `IN42` breadth washout | **with European funds, not tested** | S&P 500 UCITS; the US sector funds are only read; fill at the next Xetra close | as `ev25` |
| `IN28` (and `IN24`) fear sessions | **no / only in a paper account** | buys at the US opening auction and sells at the US closing auction | |
| 15:40 reversal (`meanrev_etf_opt_1540`, `index_reversal_live`), and so `pf_core_rebuilt` and the five-family books as written; `IN01`, `IN24s`, `IN35` | **no / only in a paper account** | decided 21:30 to 21:40 German time, filled at the US close | |
| `ev38` small companies, last week of June | **long side only** | Russell 2000 UCITS long; I know of no ordinary way to short the S&P 500 fund (from memory) | |
| Coins (`co09 b`, `co17`, `co10 a`, `co05 a`) | **yes in principle** (spot) | QQQ is only read in `co10 a`; screened at 26 bp a side | where he trades coins and at what cost |
| `co01` cash and carry | **blocked** (as that area says) | needs a short perpetual | |

## Trading hours (times from memory, not checked)

Xetra trades 09:00 to 17:30 German time; New York's 09:30 to 16:00 is 15:30 to 22:00 German time (one hour earlier
in the weeks when only one side has changed its clocks).

- **Decides at 15:30 to 15:40 New York** (21:30 to 21:40 German): Xetra is shut. Affects the 15:40 reversal family,
  `IN01`, `IN24s`, `IN35`.
- **Trades the US opening or closing auction** (15:30 and 22:00 German): no European counterpart. Affects `IN24`,
  `IN28`, `IN26`. `IN02` trades at noon New York (18:00 German).
- **Decides on a US close, trades a day later** (EA03, EA52, `ev25`, `IN42`, monthly filters): works. The signal is
  known at 22:00, the order goes into the next Xetra closing auction, which comes 4.5 hours before the US close the
  screen used.
- **`ev20`**: the auction result is out at 19:00 German time, after Xetra has closed, so the fund is bought the next day.
- Some German retail venues quote until about 22:00 (market-maker prices, not an auction). Nothing here tests them.

## How closely the European funds followed (to 31 Dec 2021)

Month-end returns (daily closes are hours apart). "Gap" = European fund's return a year less the US fund's, both in
USD; in euro the gap is the same except for the hedged line. Data: Yahoo daily bars through the repository's provider,
end fixed in the call. `tracking.csv` has all columns.

| European (Xetra unless said) | US | From | Correlation USD / EUR | Gap a year | Note |
|---|---|---|---|---|---|
| SXR8 | SPY | 2010-11 | 0.98 / 0.98 | -0.3% | |
| IUSA | SPY | 2014 | 0.98 / 0.98 | -0.4% | distributing |
| SXRV | QQQ | 2010-11 | 0.97 / 0.97 | -0.3% | |
| EQQQ | QQQ | 2014 | 0.77 / 0.78 | -0.2% | noisy prints: use SXRV for history |
| IS04 | TLT | 2015-04 | 0.98 / 0.98 | -0.1% | |
| IUSM | IEF | 2014 | 0.95 / 0.98 | 0.0% | |
| IUST | TIP | 2008-10 | 0.78 / 0.94 | -0.1% | thin line |
| IB01 (London) | BIL | 2019-02 | 0.88 / 1.00 | +0.3% | |
| Xetra-Gold (4GLD) | GLD | 2009-11 | 0.98 / 0.98 | +0.4% | |
| 8PSG (Invesco gold) | GLD | 2013-07 | 0.98 / 0.98 | +0.2% | |
| XDBC | DBC | 2008 | 0.95 / 0.81 | -0.4% (euro view -2.2%) | EUR hedged, another index since 2021 |
| SXRS | DBC | 2018-05 | 0.89 / 0.87 | -1.7% | another index; 13 points apart in 2021 |
| DBPG | SSO | 2010-07 | 0.98 / 0.98 | -0.7% | |
| L8I7 / LQQ (Paris line used) | QLD | 2015 | 0.99 / 0.98 | +0.2% | |

Data limits, found while checking:
- Yahoo shows **no distributions before 2014** on the Xetra distributing lines (IUSA, IUSM, IUSU, EQQQ). Without that
  cut they looked 1 to 1.4 points a year worse than the US fund. They are used from 2014.
- Several lines have broken stretches (placeholder levels, an unadjusted split, spikes with no volume). They start
  after the last one (`exlib.FIRST_GOOD`), and isolated prints more than 7% off the US fund are dropped. So "from
  launch" means from the first usable date, not the fund's launch date.
- PPFB has only five months, XFFE is too noisy to use (the gap is nil, the daily prints are not).
- Euro overnight money (XEON) made 0.15% a year 2008 to 2021; US bills seen in euro made 2.3% (the dollar rose),
  with a worst year of -12%.

## The candidates with European funds (same rule, one look each, 5 bp a side)

Signals are computed from the US series as screened; only the fund held changes. CAGR and largest loss; "euro" = the
same book seen by a euro investor who does not hedge. Sharpe over US bills, in USD.

| Book | Period | US funds: USD (euro); Sharpe | European: USD (euro); Sharpe |
|---|---|---|---|
| Momentum with turning filter, money out in bills | 2008-03 to 2021 | 20.9%, -34% (23.5%, -33%); 0.84 | IB01 from 2019: the same to the digit |
| Two parts, T-bills as calm half | 2008-03 to 2021 | 10.9%, -18% (13.2%, -21%); 0.83 | IB01 from 2019: the same |
| Two parts, gold as calm half | 2009-11 to 2021 | 13.3%, -21% (15.8%, -22%); 0.86 | Xetra-Gold 13.5%, -20% (16.0%, -22%); 0.87 |
| `rb_core` alone (inverse volatility of 4 funds) | 2014-02 to 2018 | 2.7%, -7% (6.2%, -13%); 0.44 | 2.9%, -9% (6.4%, -12%); 0.32 |
| Two parts, `rb_core` + `xa_trend` (the trend sleeve stays US in both) | 2014-02 to 2018 | 7.6%, -16% (11.3%, -18%); 0.63 | 7.7%, -16% (11.4%, -18%); 0.64 |
| EA03 (2x above 200-day, else bills) | 2010-07 to 2021 | SSO 20.2%, -29% (21.7%, -30%); 0.87 | DBPG 18.0%, -31% (19.5%, -35%); 0.78 |
| EA03: index held, for comparison | same | SPY 15.8%, -34%; 0.93 | SXR8 (from 2010-11) 15.2%, -34%; 0.88 |
| EA52 | 2014 to 2021 | 5.0%, -8% (7.5%, -16%); 0.84 | IUST/IUSM 5.1%, -8% (7.6%, -15%); 0.60 |
| EA52: half and half | same | 3.8%, -8% (6.2%, -17%); 0.63 | 3.9%, -7% (6.3%, -17%); 0.45 |
| `ev20` | 2015-04 to 2021 | TLT 8.6%, -12% (7.8%, -22%); 0.74 | IS04, a day later: 8.2%, -12% (7.3%, -21%); 0.76 |
| `ev20`: fund held | same | 4.1%, -21%; 0.30 | 3.9%, -23%; 0.28 |

Reading:
- `ev20` and the gold and T-bill forms of the two-part book lose little or nothing with European funds.
- EA03 loses about 2 points a year and more loss (DBPG, its own tracking and the earlier close); the rest of the
  ordering stays.
- EA52 and `rb_core` keep their return; their daily Sharpe falls because the European bond lines print more noisily
  and at another hour (the same happens to the half-and-half comparison). Do not read it as a lower quality of the rule
  or as equal quality: these lines are too thin to tell.
- The `rb_core` rebuild on US funds reproduces the desk's record (2.7%, -7%, 0.44), so the European figure is a like
  for like swap. Its DBC leg is the hedged XDBC, with the hedged return taken as the dollar return.
- IB01 before 2019 is replaced by the bill itself; so is all idle cash in EA03, EA52 and `ev20` (IB01 itself ran
  0.3 points a year above BIL since 2019).
- Spreads of the European lines were not measured. 5 bp a side may be too kind for the thin ones.
- A euro investor's figures are higher here because the dollar rose over these years. That is not part of any rule,
  and it can go the other way.

## Instrument by instrument

"Issuer" = read on the issuer's own page or factsheet on 26 Dec 2026 (factsheets mostly dated 30 Nov 2026), by a
helper agent; I did not open them again. "Snippet" = search summary only. "3rd" = third party (mostly justETF).
"Memory" = not checked. None of the documents read states a German tax classification (no key information documents or
prospectuses were read).

### Used by candidates

| US | European product | ISIN | Ticker | Ccy, hedge | Income | Charge | Launch | Differs how | Source |
|---|---|---|---|---|---|---|---|---|---|
| SPY | iShares Core S&P 500 UCITS | IE00B5BMR087 | SXR8 | USD, no | acc | 0.07% | 2010-05 | same index | issuer |
| SPY | iShares Core S&P 500 UCITS (dist) | IE0031442068 | IUSA | USD, no | dist | 0.07% | 2002-03 | same index | issuer |
| QQQ | iShares Nasdaq 100 UCITS | IE00B53SZB19 | SXRV | USD, no | acc | 0.30% | 2010-01 | same index | issuer |
| QQQ | Invesco EQQQ | IE0032077012 | EQQQ | USD, no | dist | 0.30% | 2002-12 | same index | issuer; ticker 3rd |
| TLT | iShares $ Treasury 20+yr | IE00BSKRJZ44 | IS04 | USD, no | dist | 0.07% | 2015-01 | ICE 20+, sampled | issuer |
| TLT | same, accumulating | IE00BFM6TC58 | DTLA (London) | USD, no | acc | 0.07% | 2018-05 | | issuer |
| TLT | same, EUR hedged | IE000T8E6SX8 | DTEH (Amsterdam) | EUR hedged | acc | 0.10% | 2026-03 | removes the dollar | issuer; ticker snippet |
| IEF | iShares $ Treasury 7-10yr | IE00B1FZS798 | IUSM | USD, no | dist | 0.07% | 2006-12 | ICE 7-10 | issuer |
| IEF | same, EUR hedged | IE00BGPP6697 | IBB1 | EUR hedged | dist | 0.10% | 2019-02 | | issuer |
| TIP | iShares $ TIPS | IE00B1FZSC47 | IUST | USD, no | acc | 0.10% | 2006-12 | Bloomberg US TIPS | issuer |
| TIP | same, EUR hedged | IE00BDZVH966 | ITPE | EUR hedged | acc | 0.12% | 2018-03 | | issuer |
| BIL | iShares $ Treasury 0-1yr | IE00BGSF1X88 | IB01 (London) | USD, no | acc | 0.07% | 2019-02 | up to 1 year, not 1 to 3 months | issuer |
| SHY | iShares $ Treasury 1-3yr | IE00B14X4S71 | IUSU | USD, no | dist | 0.07% | 2006-06 | | issuer |
| (cash, EUR) | Xtrackers II EUR Overnight Rate Swap | LU0290358497 | XEON | EUR | acc | 0.10% | 2007-05 | euro rate, swap | issuer |
| (cash, USD) | Xtrackers II USD Overnight Rate Swap | LU0321465469 | XFFE | USD, no | acc | 0.10% | 2007-10 | US overnight rate, swap | issuer |
| GLD | Xetra-Gold | DE000A0S9GB0 | 4GLD | EUR quote, no | none | no TER; custody charge at some banks (memory) | 2007-12 | **not a fund**: bearer bond with delivery claim | issuer; charge memory |
| GLD | Invesco Physical Gold ETC | IE00B579F325 | 8PSG | USD, no | none | 0.12% | 2009-06 | ETC (debt), not a fund | snippet, 3rd |
| GLD | iShares Physical Gold ETC | IE00B4ND3602 | PPFB | USD, no | none | 0.12% | 2011-04 | ETC (debt), not a fund | issuer (charge), 3rd |
| DBC | iShares Diversified Commodity Swap | IE00BDFL4P12 | SXRS | USD, no | acc | 0.19% | 2017-07 | Bloomberg Commodity, less energy, no roll choice as in DBC | issuer (charge), snippet |
| DBC | Invesco Bloomberg Commodity | IE00BD6FTQ80 | CMOD (London) | USD, no | acc | 0.19% + 0.15% swap fee | 2017-01 | as above | snippet, 3rd |
| DBC | Xtrackers Bloomberg ex-Agri & Livestock Swap | LU0292106167 | XDBC | EUR hedged | acc | 0.39% | 2007-06 | tracked DBLCI Optimum Yield (near DBC) until May 2021 | snippet |
| UUP | **none found**. Nearest: WisdomTree Long USD Short EUR ETP | JE00B3RNTN80 | (Xetra code not found) | EUR/USD pair | | 0.39% + swap | 2010-06 | one pair, not a basket; debt security | snippet |
| SSO | Xtrackers S&P 500 2x Leveraged Daily Swap | LU0411078552 | DBPG | USD, no | acc | 0.60% | 2010-03 | same daily 2x reset | snippet |
| SSO (alt.) | Amundi MSCI USA Daily 2x | FR0010755611 | 18MF / CL2 | EUR quote, no | acc | 0.50% | 2009-06 | MSCI USA, not S&P 500 | 3rd, snippet |
| QLD | Amundi Nasdaq-100 Daily 2x | FR0010342592 | L8I7 / LQQ | EUR quote, no | acc | 0.60% | 2006-06 | daily 2x reset | snippet |
| UPRO | WisdomTree S&P 500 3x Daily | IE00B7Y34M31 | 3USL | USD, no | acc | 0.75% + swap costs (memory) | 2012-12 | **ETP (debt), not UCITS** | snippet, 3rd |
| TQQQ | WisdomTree Nasdaq 100 3x Daily | IE00BLRPRL42 | QQQ3 | USD, no | acc | 0.75% | 2012-12 | as above | snippet, 3rd |
| TMF | **no 3x 20+ year product found**; a 5x exists | XS2595672036 | | | | 0.75% | | far more leverage: not a substitute | 3rd |
| IWF | iShares Russell 1000 Growth | IE000NITTFF2 | R1GR (London) | USD, no | acc | 0.18% | 2023-06 | capped version of the index | issuer |
| IWD | iShares Russell 1000 Value | IE0002EKOXU6 | R1VL (London) | USD, no | acc | 0.18% | 2023-06 | capped | issuer |
| IWD (alt.) | iShares Edge MSCI USA Value Factor | IE00BD1F4M44 | QDVI | USD, no | acc | 0.20% | 2016-10 | a factor index, not Russell value | issuer |
| IWM | SPDR Russell 2000 | IE00BJ38QD84 | ZPRR | USD, no | acc | 0.30% | 2014-06 | same index | issuer |
| IWM | Xtrackers Russell 2000 | IE00BJZ2DD79 | XRS2 | USD, no | acc | 0.30% | 2015-03 | same index | issuer |
| VIXY, SVXY | only 2.25x long VIX products (e.g. XS2819843736) | | | | | 0.99% | | no 1x long, no short found | snippet |
| DBMF (`LT04`) | iMGP DBi Managed Futures UCITS | LU2951555585 | DBMF | USD, no | | 0.75% | 2025-03 | too young for any test | snippet |

"None found" means a short search found none; it does not prove none exists.

### Other instruments (memory only, check each before use)

These are only signals, comparisons, parts of the untested 28-fund trend sleeve, or dropped ideas. ISINs given only
where I am fairly sure.

| US | European counterpart | Note |
|---|---|---|
| DIA, MDY | iShares Dow Jones IA IE00B53L4350; SPDR S&P 400 IE00B4YBJ215 | |
| EFA | no close long-lived MSCI EAFE fund: build from Europe, Japan and Pacific funds, or a young World ex USA fund | |
| EEM, EWJ, EWZ | iShares MSCI EM IE00B0M63177; MSCI Japan IE00B02KXH56; MSCI Brazil IE00B0M63516 | |
| EWG, EWU | iShares DAX DE0005933931; FTSE 100 IE0005042456 | another index than MSCI |
| Other country funds (`IN01`, EA25, EA44) | MSCI country UCITS exist for many, not for all | |
| VNQ | iShares US Property Yield IE00B1FZSF77 | |
| IEI, LQD, HYG, EMB | iShares IE00B3VWN393, IE0032895942, IE00B4PY7Y77, IE00B2NPKV68 | index variants differ |
| SLV | iShares Physical Silver IE00B4NCWG09 | ETC |
| DBB, DBA, DBE, USO, UNG | WisdomTree commodity ETCs | debt securities, other roll rules; EU oil and gas funds do not exist |
| FXE, FXY, FXB, FXA, FXF | WisdomTree currency ETPs; for a euro investor FXE is simply euro cash | |
| XLB to XLY (signals in `IN42`) | SPDR S&P US Select Sector UCITS (from 2015) or iShares S&P 500 sector UCITS | as signals the US series can simply be read |
| XBI, SMH, XRT | biotech and semiconductor UCITS exist (younger, other indices); no retail-sector fund known | |
| SDY, USMV, SPLV | SPDR US Dividend Aristocrats IE00B6YX5D40; iShares S&P 500 Minimum Volatility IE00B6SPMN59 | comparisons only |

## What could not be done

- No history before 2014 for the distributing Xetra lines; no European trend sleeve; no run of `ev25`, `IN42` or
  `ev38` with European funds (not asked).
- No comparison of closing-auction liquidity, spreads or retail venues.
- Whether his broker offers each product, and how each is taxed (ETCs and ETPs may differ from funds), he must check.

## Looks counted

`trials.csv`: 16 tracking comparisons (a first round of 16 is marked void: it used the lines with missing
distributions and broken prints), 23 candidate and comparison figures.
