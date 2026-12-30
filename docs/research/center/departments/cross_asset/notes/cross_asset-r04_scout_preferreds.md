# cross_asset-r04, scout: preferred series and baby bonds of one issuer

30 December 2026. No return computed. Desk knowledge: only idea_x4_14 (PFF/PFXF, literature only, rejected) and LT25 (ex-day, prior low).

## Sources (in the order read)

### 0. Refused
- seekingalpha.com: HTTP 403 on article 4388265, 30 Dec 2026. Site closed for this run. Whatever stands below from it is search summary only.

### 1. The REIT Forum (Colorado Wealth Management), no year shown (example dated Dec 2018), "67 Page Guide to Investing in Preferred Shares", https://www.thereitforum.com/the-67-page-guide-to-investing-in/
Read: part (tool summary of the page). Experience, not evidence: author sells a subscription; no account statement shown.
- Swap within one issuer is used occasionally, by judgement, no fixed rule. Example TWO-A sold for TWO-E (21 Dec 2018): TWO-A 1.67% loss, TWO-E 10.49% gain, held under a quarter, one case, bid-ask not counted.
- Uses stripped price (price less accrued dividend) and stripped yield; screens on yield to call. Says companies rarely call shares below call value.
- Limit orders only; large trades can move prices 2% to 4% (author's statement, not measured).
(deepblue.lib.umich.edu and seekingalpha.com refused with 403.)

### 2. "Philosophical Economics" (pseudonymous), March 2017, "A Value Opportunity in Preferred Stocks", https://www.philosophicaleconomics.com/2017/03/a-value-opportunity-in-preferred-stocks/
Read: part (tool summary). Blog; author long the names he praises; no test, no costs, no account.
- 31 Jan 2017: Wells Fargo non-callable series L yields 6.15%, callable series O 5.23%. Also BAC-L highest yield-to-worst of its bank despite no call.
- WFC-O borrow about 10-11% a year (author), which he names as why the gap stays.
- Reasons offered: holders ignore call risk; very large issues (WFC-L about 5bn, BAC-L about 7bn) and no membership in most preferred indices keep them cheap; tiny issues trade dear.

### 3. Fixed Income Beacon (substack), Feb 2026 PFF rebalance, https://fixedincomebeacon.substack.com/p/february-2026-pff-rebalance
Read: part. Newsletter forecast, no results, no accounts.
- ICE index rebalances on the month's last session, volume in the last 20 minutes; over 400 positions expected to be trimmed; names with about 2,000 shares a day. No price effect measured.
- Search summary of ICE-family methodology sheets (globalxetfs.com, not the PFF index itself): monthly, minimum 100m outstanding for 25-dollar preferred.

### 4. PennyMac and LIBOR (search summary only: justia.com Verthelyi v. PennyMac, 9th Cir., 19 Aug 2026; innovativeincomeinvestor.com)
- Most fixed-to-float series went to 3m term SOFR plus 0.26161 under the LIBOR Act; PennyMac's A and B stayed fixed and the appeal court upheld it. Series of one issuer can therefore be different claims in a way no price table shows.
(innovativeincomeinvestor.com 403: closed. dash.harvard.edu 429: left.)

### 5. Citi Private Bank (Xippolitos, Kaplan), 25 March 2020, "Preferreds stocks - Use one hand catching this knife", https://www.privatebank.citibank.com/quadrant/PreferredsDislocationsNote.pdf
Read: full (3 pages). Bank strategy note with promotion; no costs, 1000-dollar fixed-to-float and European AT1, not 25-dollar series.
- US fixed-to-float preferreds fell 30% in a month, average price to mid 80s, spread to call 950bp.
- Structure decides the fall: JPM 4.0% (call 2025, reset +275bp) near 75, yield 11%; BAC 6.3% (call 2026, +455bp) slightly under par, near 7% (from about 120 in Feb). One debtor class, very different behaviour: coupon and reset spread are the price, not an error.

### 6. Scott E. Stickel, 1991, ex-dividend behaviour of nonconvertible preferred stock, JFQA 26(1), https://ideas.repec.org/a/cup/jfinqa/v26y1991i01p45-61_00.html
Read: abstract (tool paraphrase). Old sample, before costs.
- Positive abnormal return on the ex-day: the price falls by less than the dividend. In illiquid issues with no abnormal volume; in liquid ones near zero with dividend capture volume. A backtest with dividends paid therefore gets a small ex-day gain in thin series, and a yield rule will collect it.

### Search summaries only (nothing opened; do not lean on them)
- Seeking Alpha pieces: swaps between series of ARMOUR, New Residential ("interchangeable"), Two Harbors, Hersha; no results over time. One on Freddie Mac: borrow for the short leg limited, both series illiquid.
- Pegoraro, Sammon, Shim (SSRN 6772502): front runners of index trades supply liquidity; index investors pay little. Equity setting, nothing on preferreds.
- IBKR campus: borrow rates change daily and jump on corporate actions; nothing specific to preferreds.

### From memory (not checked today)
- Listed preferreds and most 25-dollar notes trade flat: accrued dividend is in the price, so yields must be computed on price less accrual, which needs the pay schedule (inferable from our dividend record, ex-date known only after announcement).
- A short seller pays the dividend to the lender.
- Redemption is announced about 30 days ahead; a series above 25 plus accrual falls to it that day.
- After a takeover a preferred can be delisted and trade over the counter or lose its reporting.
- Non-cumulative bank series and cumulative REIT series, and notes against preferreds of one issuer, are not the same rank.

## The rule, set out
- Rule: among same-rank, same-type series of one issuer, at the close of t-1 rank by stripped yield, adjusted down for premium over 25 (yield to worst needs call dates, which we lack); hold the cheapest, compare with equal weight of all series; fill at close of t.
- Who pays: holders who buy the higher coupon or the ticker they know and ignore call risk; index funds trading a large series on a date; owners of a series who do not look at its sister. He goes on because the sum per head is small and no short is cheap.
- Data: daily close and dividends (held); call date, coupon type, reset spread, rank, cumulative flag (not held; these decide which series are comparable).
- Frequency: weekly or monthly. Effect after publication: none published, none measured.

## The case against
1. The higher yield of the premium series is pay for the call (Citi 2020 shows how structure drives price; blog and SA pieces treat the premium series' call as the trap). Without call dates a yield rank buys exactly this.
2. Fixed, floating and reset series differ, and the LIBOR outcome differs by prospectus (PennyMac).
3. Thin issues: a gap between last trades may be bounce; no measured spread found. Educational pages claim 0.5% to 2% of par, unsourced.
4. Size: a swap earns the gap once, say a few percent at most when it closes (guess, not a figure); long-only against equal weight holds little difference, so a Sharpe near 1.0 needs many issuers moving independently.
5. Short side: 10-11% a year borrow on one large series in 2017 (blog), which exceeds the 92bp yield gap it was meant to harvest.

## Not found
Any paper or honest backtest of relative value between series of one issuer; any measured spread or dollar volume for 25-dollar preferreds or baby bonds; any borrow-fee survey; any measured PFF price effect.
