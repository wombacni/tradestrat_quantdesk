# Futures trend and carry: evidence and verdict

Group lead, 22 Dec 2026. Evidence stage: nothing was backtested. Figures are published ones or the desk's own
earlier results; arithmetic of mine is marked. Specialist notes: `notes/`. Data sheets: `data/`.

**Verdict: outcome (b). Trend exposure is an allocation choice, not a research question the desk can decide.**
Do not build a futures book now. The investable benchmark is the iMGP DBi Managed Futures UCITS ETF. Carry gets
no sleeve. One small measurement remains worth pre-registering (`PROPOSAL.md`).

## 1. The case for

- **Long evidence.** Trend gained in 8 of the 10 largest 60/40 drawdowns from 1880 to 2016; those lasted about
  15 months on average (Hurst, Ooi, Pedersen 2017, text verified).
- **It helps in long equity declines.** In the worst 10% of quarters from 1990 to April 2025 trend funds, scaled
  to 12% volatility, made 6.8% while the S&P 500 lost 14.1% (Quantica 2025, verified).
- **Slow trend survived better than fast.** About 100 futures, 1995-2009 against 2009-2025: the fastest signal
  fell from 0.84 to 0.12, the slowest from 0.70 to 0.40, each with a standard error near 0.26 (Kurth et al. 2026,
  Table 1, verified). Bonds and commodities held up; equity indices and currencies did not.
- **The desk's own tests agree on risk.** `xa_trend` halved the largest loss in all four samples.

## 2. The case against

- **The return since 2009 is small.** A 1/3/12-month blend on 43 markets: Sharpe 0.90 in 1990-2008, 0.13 in
  2009-2022, 0.05 in 2009-2019 (Goulding, Harvey, Mazzoleni 2023, Table E.1, verified). The SG Trend index:
  0.41 in 2000-2009, 0.21 in 2010-2019 (same paper, note 6, verified). 2025 returned +2.39% including cash interest
  (Top Traders Unplugged, verified).
- **Next to equities it added nothing recently.** Replacing 40% of an S&P 500 holding with trend funds changed
  the Sharpe from 0.93 to 1.08 (1990-2000), 0.15 to 0.39 (2000-2015), and **0.65 to 0.66** (2015 to April 2025)
  (Quantica, Table 5, verified). The desk found the same: -0.03 and -0.10 after 2008.
- **No help in fast falls.** In the worst 10% of weeks since 1990 trend funds made 0.4% on average (Quantica,
  verified).
- **This is a fourth look.** `xa_trend` and `xs_premia` read the futures file to March 2024. The last third of
  `xs_premia` on futures gave 0.12; at double cost the whole sample gave 0.15. Only the combination is new.
- **Carry has no clean post-2010 evidence** after costs, loses with equities in recessions, and no UCITS fund
  offers it.
- **A fund already does it** at 0.75% a year, without rolls, margin or a minimum account.

## 3. What was verified at the source

| Claim | Result |
|---|---|
| Sharpe after 2009 (Goulding et al.; Kurth et al.) | **Confirmed** from the PDF text and the arXiv HTML. Goulding's figures are not volatility-scaled and cost treatment is not stated in the table. Kurth's cost treatment is unclear. |
| UCITS fund: existence, fee, ISIN | **Confirmed** on justETF. LU2951555403: 0.75%, launched 24 Mar 2025, EUR 252m, synthetic, accumulating, unhedged, Euronext Paris only on that page. LU3359622902: EUR-hedged, 0.75%, launched 13 May 2026, EUR 43m, **listed on Xetra (MFEH)**. |
| BaFin rule | **Confirmed** on bafin.de. Sale of futures to retail clients in Germany is prohibited from 1 Jan 2023 unless (a) the firm excludes additional payments by contract, so the loss is limited to the money posted for futures, (b) the client confirms a hedge before each trade, or (c) an old position is closed. It covers all futures. |
| Broker route | **Confirmed** on the LYNX page (an Interactive Brokers introducer): futures stay available under exception (a). No intraday margin; margin from free cash only, no margin loan; margin above EUR 50,000 counts double; an opt-in lets all free cash back the positions. |
| `pst-csv-data` licence | **Confirmed**: the GitHub API returns `license: null`. One upload, 25 Sep 2025. The README gives no permission and no upstream vendor. |
| Capital (Carver 2016) | **Partly confirmed**, see section 4. |
| Trend next to equities (Quantica) | **Confirmed** from the PDF, with two details the notes omit: trend is scaled to 12% volatility, and the 2022 figure (-0.8% for the mix) is before fund fees. |

**Not verified:** Hurst's 0.41 for 2010-2016 (the tables are images); SG Trend returns for 2023 and 2024; the fees
of the BNP and Mandatum funds; the tax repeal; IBKR's own terms; margins; everything on Bloomberg. The UCITS
fund's "+27.17% in one year" stands on the page without a date. I cannot reconcile it with the index figures; do
not use it as an expectation.

## 4. Contradictions between the notes

1. **Access.** The sceptic found "no verified broker" and said this could end the line. The practitioner note
   cites LYNX. **Settled: LYNX is right.** The rule does not close the market; it raises the cash needed. The
   owner's written confirmation from the broker is still required before any build.
2. **Capital.** The practitioner note gives USD 4.25 million for 37 instruments; the table in the source shows
   USD 800,000 (the larger figure was not in the part read). Confirmed: 50,000 for 6, 100,000 for 8, 300,000 for
   15; one contract per market costs about 20% of the Sharpe, two about 5%. All of that is at a **20% volatility
   target and before most micro contracts**. At the 10% target of a modest sleeve the capital doubles. This
   explains why the literature note says USD 250,000 to 500,000 and the practitioner note USD 100,000.
   **Reading: about USD 200,000 for this sleeve alone.**
3. **Markets held at USD 100,000.** "16 selected" and "about 6 of 45 a day" come from two different posts.
   Not settled.
4. **SG Trend after 2009.** The notes quote 0.05 (2010-18), 0.14 (2010 to mid 2025), 0.31 and -0.06 by
   half-decade, and 0.36 for 2000 to August 2026: different periods and cash treatment. **Use 0.21 for 2010-2019
   (verified); range 0.05 to 0.2.**
5. **Recent years.** The sceptic gives +2.4% for both 2024 and 2025; the literature note reports a 20.4% fall from
   May 2024 to May 2025. Only 2025 is verified. The 2024 figure may be a duplicate. Unsettled.
6. **Crash episodes** are quoted with different figures because the windows differ. No conflict.

## 5. Why the protocol's bar cannot decide this, and what can be decided

My arithmetic. Assumptions: the standard error of a yearly Sharpe is 1/sqrt(years); 80% power for a 95% interval
above zero needs 2.8 standard errors; the standard error of the difference of two Sharpe ratios with correlation
r is sqrt(2(1-r)/years).

| Question | Assumption | Smallest detectable effect, or years needed |
|---|---|---|
| Is the sleeve's Sharpe above zero? | 40 years of futures data | detects 0.44. A true 0.3 needs **87 years** |
| The same on years after the decline | 2009-2025 | detects 0.70 |
| Does it raise the book's Sharpe (criterion 3)? | partner 0.8, sleeve 0.3, uncorrelated: gain 0.054, correlation of the mix with the partner 0.94 | **about 340 years** (115 if the sleeve were 0.5) |
| Does an own book beat the fund by 0.2? | correlation 0.7 (Carver against SG CTA) | about 118 years |

So no test of the mean on existing data can settle an effect of this size. The three notes are right. A pass
would rest on the decades before 2009; a fail would prove nothing.

**What is decidable** are second moments and facts:

- the fund's correlation with the return-seeking book (standard error about 0.02 on 1,900 days);
- what it does on that book's worst 5% of days (about 95 days; standard error of the mean near 0.07%);
- the volatility and loss of a fixed-weight mix against the same mix with cash;
- whether the UCITS fund tracks its US sibling;
- costs, margins, contract counts.

Whether trend beats cash in expectation is **not** decidable. That part is a prior taken from the literature:
0 to 0.4, my working figure 0.25 after the fund's fee.

## 6. Fit to the owner's two-part book

Published figures and stated assumptions only. Partner: Nasdaq-100 momentum, Sharpe 0.82, beta 1.3, loss 45%.
I assume 25% volatility for it and 10% for the fund.

- **Risk.** 70% momentum plus 30% trend, uncorrelated: volatility 17.8%. With 30% cash instead: 17.5%. In risk
  terms the trend fund behaves almost like cash. The difference is its own return: 0.3 times about 2.5% a year.
- **Sharpe.** At most 0.87 against 0.82. Invisible.
- **Long declines.** In a quarter like the worst tenth (S&P -14.1%, trend +6.8% at 12% volatility) a 30% holding
  adds about 2 points against roughly 13 points lost on the momentum part. In a year like 2022 (SG Trend +27.4%)
  it adds about 8 points. In a fast fall it adds nothing.
- **With leverage.** Harvey et al. (2019, verified): a hedge of 3-month trend without long equity positions
  plus quality stocks needed a **50% weight** to turn equity drawdown periods positive; 10% improved the
  annualised drawdown-period return from -44.3% to -36.8%. Removing long equity positions cost about 1.1% a
  year. Newfound (2018, gross, trend on the equity index itself at up to 2 times): mean 14.4% against 9.4%,
  volatility 26% against 19%, with the warning that a sudden fall wipes out a 2-times position before trend can
  react. Trend does not protect leverage against a gap, the event leverage fears most. Financing the fund on
  margin at T-bills plus 2.5% (amendment A1) consumes all of my working figure. **Buy it with cash or not at
  all.**

## 7. Data and access status

- `futures_proxies` (252 markets to 28 Mar 2024): read by three earlier tests.
- `futures_ext/pst_csv_data` (40 markets to 23 Sep 2025): **no licence**, no same-contract second source after
  March 2024. Downloaded, unread for returns. **Open decision; I recommend on hold**, since no test needs it.
- Yahoo dated contracts: forward archive only. Fund prices: `trend_benchmarks`; some distributions look
  unrecorded, check against issuers before use.
- **CME block.** One scripted request to cmegroup.com was answered with a 403 and a notice that the address is
  blocked for scraping, which CME's terms forbid. Nothing further was sent. No project job may touch that site.
- No free contract-level source after September 2025. Paid: Norgate, USD 148.50 for six months (Windows only).
- Access: futures through IBKR are possible for a German retail client (section 3). Alpaca has none and cannot
  hold the UCITS fund; its US sibling DBMF can sit in the paper account.

**Bloomberg route, in brief.** Individual contracts, never generics: `BDS FUT_CHAIN` with expired contracts,
`BDH PX_SETTLE, OPEN_INT`, `BDP LAST_TRADEABLE_DT, FUT_NOTICE_FIRST`. About 2,500 to 4,000 securities for 25
roots, most of one month's limit. Indices: `NEIXCTA`, `NEIXTRND`. The adapter has no futures support. Not
verified on a terminal. Details: `notes/data_access.md`, section 5.

## 8. Reasons for the verdict

1. The effect is small since 2009, and a home-built copy would be narrower than the funds.
2. No test on existing data can confirm or refute it (section 5).
3. A listed fund delivers the exposure for 0.75%. Building needs about USD 200,000, a second broker, contract
   data and roll handling, for something that cannot be shown to be better.
4. The owner wants return. This sleeve offers perhaps 2 to 3% a year above cash, and its value lies in rare long
   declines. That is an insurance decision.
