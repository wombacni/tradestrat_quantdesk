# Small-cap quality, long-only: evidence and verdict

Group lead, 22 December 2026. Evidence stage: no backtest was run, no performance number of any rule computed.
Arithmetic on published figures is labelled. Detail and sources: `notes/` (four notes) and `data/` (seven sheets).

## Verdict

**No return test now. Treat small-cap quality as an allocation choice that a fund already delivers, not as a
research line for the return-seeking part.** The expected edge over a plain small-cap index is 0% to 1% a year. The
best data the desk can get detects 3% a year. One narrow question is decidable on data in the store; it is an
option in `PROPOSAL.md`, with the conditions that reopen the line.

## The case for

- **Quality sorts small stocks, more than large ones.** Quality-minus-junk in the smallest US size decile: 0.67% a
  month (t 4.5) against 0.23% in the largest, 1957-2016, before costs, long minus short (Asness, Frazzini, Pedersen
  2019, table 15).
- **The junk side is clearly bad.** Small junk earned 0.46% a month above T-bills (t 1.8, Sharpe 0.23); small
  quality 0.88% (t 4.3, Sharpe 0.56) (same paper, table 14).
- **One long-only, small-cap, net-of-cost test exists.** Novy-Marx, "The Quality Dimension of Value Investing",
  table A1: ranks 1,001 to 3,000, top 30%, value-weighted, yearly, July 1963 to December 2012. Net active return
  against the small-cap benchmark: F-score +1.9% a year (t 3.25, information ratio 0.46), low accruals +1.8%
  (t 2.25, 0.32), gross profitability +1.5% (t 1.36, 0.19), return on invested capital +0.2%, the two
  ROE-and-leverage scores 0.0%.
- Turnover is low (12% to 56% a year), so one person can run it quarterly.

## The case against

- **The long side is the weak side.** In the same table the avoided 30% lagged by 1.0% to 3.2% a year. For five of
  six signals the short side is larger than the long side. A long-only account cannot earn the short side.
- **In sample, and the best of six.** Published signals lose about half after publication (McLean and Pontiff 2016;
  Jensen, Kelly, Pedersen 2023). A fair forward range for the long side is 0% to 1% a year, information ratio 0 to 0.25.
- **After 2005 the long legs look like chance.** Chen and Welch (2026, arXiv 2607.06502): outside micro-caps the
  median published long-short signal earned 7 basis points a month from 2006, and an allowance for luck or costs
  removes it (abstract, verified). In the full text (literature note) profitability ranks first, but its long leg
  is zero after a luck adjustment.
- **The live quality product trails.** Invesco XSHQ: 7.92% a year since 6 April 2017 against 8.46% for the plain
  S&P SmallCap 600, to 31 December 2025; 2025 alone 1.08% against 6.02% (fund prospectus, verified).
- **The desk's own tests agree.** `eq_composite` and `mom_div` both failed. Quality was "best of 13 themes" in the
  review, chosen after seeing 2005-21, and the second source disagreed.
- **Risk is that of small caps.** Beta to small caps about 1, volatility 20% to 22% a year. Published falls in
  2007-09: -54.5% (MSCI USA Small Cap Quality, month-end, back-tested) against -59.8% for its parent.

## Verified at the source by the lead

| Claim | Source opened | Result |
|---|---|---|
| Novy-Marx small-cap long-only net figures | paper PDF, table A1, text extracted | **Confirmed.** Also confirmed: value plus gross profitability, small caps, +3.9% a year net (t 5.63), information ratio 0.80, tracking error 4.8% |
| QMJ by size and its legs | paper PDF (CBS open access), tables 14 and 15 | **Confirmed** (0.67 / 0.23; 0.88 / 0.46). Added: QMJ in the US 2006-2016 was 0.32% a month, t 1.35 |
| XSHQ against the S&P 600 | SEC, 497K summary prospectus | **Confirmed** to 31 Dec 2025: 1 year 1.08 / 6.02, 5 years 7.29 / 7.31, since inception 7.92 / 8.46; fee 0.29%, turnover 59% |
| UCITS funds exist, fees, ISINs | justETF profile pages and comparison page | **Confirmed:** L&G Russell 2000 US Small Cap Quality IE00B3CNHJ55, 0.30%; Invesco S&P SmallCap 600 IE00BH3YZ803, 0.14%, **synthetic (swap)**; iShares S&P SmallCap 600 IE00B2QWCY14, 0.30%; Avantis Global Small Cap Value IE0003R87OG3, 0.39%, active, since 25 Sep 2024 |
| Alpaca margin | Alpaca docs | **Confirmed:** 6.75% a year (5.25% elite), 2 times overnight, maintenance 30% above 6 USD, 50% from 2.50 to 6, 100% below |
| Sharadar price and terms | sharadar.com/bundle | **Confirmed:** full history 499 USD a year or 69 USD a month; from 29 USD a month for 5 years of history; personal use; data may be kept after an annual plan or twelve monthly payments; delisted names included; prices from Dec 1997 |
| Hugging Face build of SEC fundamentals | dataset page and card (`ZipLime/company-fundamentals`) | **Partly confirmed:** Apache-2.0; the card names "SEC Financial Statement Data Sets, DERA" as source and a `quarters` table with the SHA-256 of each source archive. No maintainer named; publisher unknown |

Not verified by me: the Chen and Welch full-text figures; XSHQ to November 2026; German tax (the 30% partial
exemption, and whether a swap-based fund gets it); an Alpaca live account for a German resident; the Sharadar
clause on AI assistants (read by an earlier team); the `DenyTranDFW` share-count build; every Bloomberg field.

## Contradictions between the notes, settled

| Point | Notes say | Settled |
|---|---|---|
| XSHQ record | sceptic: 8.08% against 9.26% to Nov 2026 (search excerpt); practitioner: 7.92% against 8.46% to Dec 2025 | Different end dates. The prospectus figure is verified and is the one to quote. The later figure could not be found at a source. Both show a lag. |
| Sharadar price | 499 USD a year; 69 USD a month | Both are on the vendor page. Monthly billing costs 828 USD over a year. |
| UCITS quality fund | sceptic found none; practitioner names L&G | It exists (verified). The sceptic's point 5 is corrected. |
| UCITS S&P 600 fee | sceptic 0.30% to 0.40%; practitioner 0.14% | Two funds: iShares 0.30%, Invesco 0.14% (swap-based). |
| Years needed for proof | literature: 64 years at IR 0.25; sceptic: about 90 at 0.3 | Same arithmetic, different power. The literature figure is 50% power. At 80% power: 129 years at 0.25, 38 at 0.46. |

Not settled, and not used in the verdict: institutional small-cap trading cost (21 or 19 basis points, second-hand);
the S&P 600 lead over the Russell 2000 (1.6% or 1.7% a year, index seller's excerpts); UCITS fund returns (two
justETF pages gave different 3-year figures).

## Power arithmetic (lead's own)

Assumptions: annual information ratio (IR) against a small-cap benchmark, independent years, t of 2.0 (criterion 3),
80% power. Smallest detectable IR = 2.84 / square root of years. Return = IR times tracking error; table A1 gives
tracking errors of 4.1% to 7.8%, 5.5% used.

| Data | Years | Smallest detectable IR | In return terms |
|---|---|---|---|
| Sound free prices for dead small caps (2019 on) | 7 | 1.07 | 5.9% a year |
| Free fundamentals (2012 on), if prices existed | 14 | 0.76 | 4.2% a year |
| Sharadar, 1999-2026, no period held back | 27 | 0.55 | 3.0% a year |

Chance of reaching t 2 in 27 years: 24% at a true IR of 0.25; 65% at 0.46, the best published in-sample value.
A held-back period makes it worse. **The test would most likely fail whether or not the effect is real, so its
result would not change what the owner should do.**

What is decidable:

1. **Long minus short across decades and countries.** Done by others (24 countries; t 4.5 in the smallest US
   decile), and the desk has read such portfolios to 2025. Not investable here: shorting small junk pays borrow fees.
2. **Long side against an investable index, net.** Not decidable (table).
3. **"Avoid junk" judged on return.** Same problem: the avoided side's in-sample IR is 0.42 to 0.52; halved, 27 years
   give about 20% to 25% power.
4. **"Avoid junk" judged on failures.** Decidable, without prices. Whether low cash profitability at the filing
   date predicts bankruptcy or a delisting notice is a comparison of rates over thousands of companies. With about
   3,500 small filers (2,148 stopped, about 1,400 current) and an assumed 4% base rate (not measured), a 2-point
   difference is detectable.
5. **Value plus profitability.** The only small-cap form with a published effect large enough to test: IR 0.80 in
   sample; at half that, 27 years give 53% power, at full size 98%. It is a different hypothesis, from years when
   value paid, and it needs its own evidence file.

## Fit to the return-seeking part

- It **cannot** deliver high return. It is small-cap market exposure with, at best, 0% to 1% a year on top and a
  somewhat smaller fall in crashes.
- **Leverage:** arithmetic, not a backtest. At 1.5 times, not rebalanced, a 55% fall leaves 17.5% of equity. The
  30% maintenance requirement is breached at a fall of 52%; at 2 times, at 29%. Financing at 6.75% on the borrowed
  half costs 3.4% of equity a year. Both specialists who looked say do not lever it. I agree.
- **What serves the role better, within the evidence:** stated market exposure sized on purpose (`DECISION.md`
  section 4) and the momentum books once rerun on survivor-free data. Inside this line, only point 5.

## Data and access

- **In the store now:** as-filed fundamentals with filing dates for 17,176 filers, 2009-2026, usable for small
  companies from 2012; 8-K items; SIC codes; a dated ticker map. Cash-based operating profitability is feasible
  (operating income 92.5%, operating cash flow 99.0% of small filers); gross profit (67.0%) and debt have holes.
- **Missing:** sound prices for dead small caps and all delisting returns. Of small filers that later stopped,
  0.2% have Yahoo prices; the DoltHub set is on hold. No return test can run on free data.
- **Needs Sharadar or Bloomberg:** any return test, and the survivor-free rerun of the momentum books, which is the
  stronger reason to buy.
- **Bloomberg pull to specify now** (data note section 6; **no field verified at a terminal**): members by month end
  with `BDS INDX_MWEIGHT_HIST` and `END_DATE_OVERRIDE`, first `SPX` and `NDX` (momentum rerun), then `SML`; a stable
  identifier (`ID_BB_GLOBAL`); monthly `TOT_RETURN_INDEX_GROSS_DVDS`, `PX_LAST`, `PX_VOLUME`, `CUR_MKT_CAP`;
  fundamentals with `FILING_STATUS=OR` and `ANNOUNCEMENT_DT`; delisting date, status and deal terms. To check first:
  that dead members and their last prices are returned, and the monthly limit on securities.
- **Provenance risk of the SEC builds:** the files come from an unknown publisher. A silent error or edit would not
  show. **Check that removes it:** download the SEC's own quarterly archives and compare their SHA-256 with the
  `quarters` table, then compare 50 small-company filings field by field. The SEC requires a contact e-mail in the
  request header, so this needs the owner's decision.
- **Access from Germany:** UCITS funds and, in principle, US single stocks are open; US-listed ETFs are not. An
  Alpaca live account is unconfirmed.

## Sources

Opened by the lead today: Novy-Marx, c. 2013, https://www.ivey.uwo.ca/media/3775548/novy-marx.pdf (table A1,
joint-strategy table); Asness, Frazzini, Pedersen 2019, Review of Accounting Studies 24 (tables 14, 15; URL in the
literature note, [7]); https://arxiv.org/abs/2607.06502 (abstract); the XSHQ prospectus (practitioner note, S1);
https://www.justetf.com/en/how-to/small-cap-etfs-usa.html and three profile pages;
https://docs.alpaca.markets/us/docs/margin-and-short-selling; https://sharadar.com/bundle;
https://huggingface.co/datasets/ZipLime/company-fundamentals. All other sources: see the notes.
