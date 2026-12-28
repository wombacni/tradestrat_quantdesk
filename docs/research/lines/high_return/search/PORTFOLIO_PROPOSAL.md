# Portfolio proposal at the end of the strategy search

28 December 2026. **Nothing here is live, pre-registered or proven.** It replaces the proposal in [`PORTFOLIO_DRAFT.md`](PORTFOLIO_DRAFT.md), which stays as the record of how portfolio A was built.
Statuses come from [`CATALOGUE.md`](CATALOGUE.md). No price was read for this page: every new figure is arithmetic on figures already in the files and is marked so. No tax or investment advice.

## Zusammenfassung auf Deutsch

**Das Wichtigste zuerst: Die Suche hat keine Strategie gefunden, von der ich mehr Ertrag erwarte als vom einfachen Halten eines Aktienindex.** Was sie gefunden hat, ist ein Weg zu deutlich kleineren Verlusten: der Trendfilter.
Er verkauft, wenn der Markt über Monate fällt, und kauft später zurück.

Ich schlage dir drei Depots zum Anschauen vor. „Erwartet" heißt: vorsichtig gerechnet, Zuwachs im Jahr über dem, was Tagesgeld in Dollar bringt.

| | Was drin ist | Erwartet pro Jahr über Tagesgeld | Größter Verlust, Rückblick |
|---|---|---|---|
| **1. Das schlichte** | Hälfte 10 Momentum-Aktien mit Filter, Hälfte US-Staatsanleihen | etwa 3,4 Punkte (S&P 500: 5,4) | etwa 15 % (S&P 500: 51 %) |
| **2. Das interessante** | wie 1, dazu drei kleine Bausteine | etwa 4 Punkte (S&P 500: 5,4) | nicht berechnet, ähnlich 19 % |
| **3. Von Deutschland aus mit echtem Geld** | S&P-500-Fonds und Fonds kleiner europäischer Firmen, beide mit Filter | etwa 1 Punkt weniger als dieselben Fonds einfach halten | 30 bis 38 % statt 55 bis 65 % |

**Was das heißt**

- Alle drei bringen voraussichtlich **etwas weniger** als der reine Index, aber mit viel kleineren Verlusten. In einem schlechten Jahrzehnt kann auch Depot 1 rund 35 bis 40 Prozent verlieren.
- Eine einfache Mischung aus 60 % Aktien und 40 % Anleihen kommt auf erwartete 4,8 Punkte und muss kaum gehandelt werden. **Depot 1 und 2 sind also nur dann besser, wenn die Momentum-Aktien wirklich mehr bringen als der Markt.** Das ist nicht gesichert.
- Am häufigsten gehandelt wird in Depot 2: etwa 6 bis 7 Aufträge pro Woche. Depot 3 braucht nur etwa 15 bis 20 im Jahr.
- Der Filter hilft in langen Abstürzen. In schnellen wie im März 2020 hilft er kaum, und in guten Jahren kostet er Ertrag: seit 2010 bei europäischen Nebenwerten 2,3 Punkte im Jahr.

**Mein Rat:** Depot 1 mit Anleihen auf dem Papierkonto. Für echtes Geld, wenn überhaupt, die Form von Depot 3, nachdem du bei deinem Broker geprüft hast, was du kaufen kannst.
Wenn dir kleinere Verluste nicht wichtig sind, ist der einfache Indexfonds die bessere Wahl.

> **Nachtrag 28. Dezember 2026.** Depot 3 wurde für den Europa-Teil geprüft (`europe_smallcap_filter`, Januar 2022 bis November 2026, ein Blick): Der Filter hat beim Fonds kleiner europäischer Firmen **nicht geholfen**. Mit Filter +2,2 % im Jahr und größter Verlust -31,3 %, einfach gehalten +3,5 % und -32,6 %; 2022 -23,8 % gegen -22,1 %.
> Depot 3 heißt damit: die Fonds halten; der Filter ist dort nicht gestützt. Der US-Teil wurde dabei nicht geprüft.
>
> **Note of 28 December 2026.** The European half of portfolio 3 was tested (`europe_smallcap_filter`, one read of January 2022 to November 2026): the filter did **not** help for the European small-company fund. With the filter +2.2% a year and a largest loss of -31.3%, held +3.5% and -32.6%; 2022 -23.8% against -22.1%.
> Portfolio 3 is now "holding the funds; the filter is not supported there". The US half was not read by this test.

**Eine Frage an dich:** Du hast gesagt, dass du noch etwas brauchst, bevor wir die Pläne für die übrig gebliebenen Kandidaten schreiben. Was genau fehlt dir?

## What changed since the first draft

| Part of portfolio A | First assumption | Latest finding | Assumed now |
|---|---|---|---|
| Washout `IN42` | +1.5 points a year | Nothing from 1927 to 2000: alpha -0.4 (t -0.7) (breadth_gates.md) | 0, taken out |
| Treasury calendar `ev20` | 6.7 | The auction half cannot be told from zero since 2015; the month-end half later had a Sharpe ratio of 0.44, 0.13 at double costs (portfolio.md) | month-end half only: 2.9 |
| Newsy months `ev25` | 6.0 | Abroad +1.0 at the same exposure (t 0.8), positive in 30 of 47 countries. That is weaker, **not negative**; what was lower abroad is the plain return, because the rule holds less stock (SECOND_LOOKS.md) | 6.0, nearly all of it the market itself |
| Coins, 5% | not in it | +0.4 points if the rule fades as the last one did (PORTFOLIO_DRAFT.md, section 7) | optional |

**Portfolio A comes down from 4.0 to about 3.1 points a year above T-bills** (arithmetic; 3.3 if the whole Treasury calendar keeps a Sharpe ratio of 0.4). The S&P 500 stays at 5.4 and 60/40 at 4.8 (PORTFOLIO_DRAFT.md). It is no longer proposed.

## The parts and what is assumed for them

Points a year above T-bills for the whole part, before weighting. "Low" also gives the stock market 4 points instead of 7.3.

| Part | Assumed (low) | Volatility | Largest loss in development | Source |
|---|---|---|---|---|
| Ten momentum stocks with the filter in quarters | 6.7 (3.6) | 25% | -34% | PORTFOLIO_DRAFT.md, section 2: "since 2000 the winners earned about the market's return"; nothing for the filter. Volatility: `draft_leave_one_out.csv` |
| 7 to 10-year Treasuries | 2.2 (1.0) | 6.6% | -10% (2008-21) | PORTFOLIO_DRAFT.md, section 2; `factors_futures/calm_half.csv` |
| Treasury calendar, last five sessions of the month | 2.9 (0.9) | 6.6% | this half alone: not in the files; whole rule -13% | events.md (4.9 points at a ratio of 0.74 gives the volatility), portfolio.md (later 0.44 and 0.13); product is my arithmetic |
| Newsy months | 6.0 (2.7) | 17% | -34% | PORTFOLIO_DRAFT.md, section 2: market at 68% plus 1 point |
| Bitcoin with a brake | 8 (0) | about 29%, tested coin rule | -45% (nine speeds) | PORTFOLIO_DRAFT.md, section 7; crypto_other.md. **The 8 points belong to the 28-day rule on about 100 coins; for Bitcoin alone there is no forward figure in the files** |
| S&P 500 behind both gates, half each | growth 5.6 (2.4 at half the premium) against 6.5 (2.5) held | not quoted | -30% against -55%, 1961-2021 | risk_budget.md, section 4; `s3_routes.csv` |
| European small-company fund with the filter | not in the files | not quoted | -38% against -65%, 2000-21 | europe_momentum.md, section 3 |

## The three portfolios beside the yardsticks

Growth a year above T-bills in the honest reading; largest losses.

| | Development: return, loss | **Expected** (low) | Distance to the index | Loss on the same days, expected case | Loss in ten years: middle, bad case (1 in 20) |
|---|---|---|---|---|---|
| **1, with Treasuries** | 12.7% to 13.0%, -14% to -15% | **3.4** (1.3)* | -2.0 | not in the files; about -18% to -20%* | not in the files; about -20%, -35%* |
| 1, with T-bills | 10.9%, -18% | 2.3 (0.8) | -3.1 | -22% | -25%, -42% |
| **2** | not computed as a mix; the nearest book, A: 14.5%, -19% | **about 4.0** (1.2)* | -1.4 | as A: -23% | as A: -26%, -43% |
| S&P 500 held (2008-21) | 11.8%, -51% | 5.4 (1.9) | | -54% | -43%, -67% |
| 60/40 (2008-21) | 9.1%, -32% | 4.8 (2.2) | -0.6 | -34% | -25%, -42% |
| **3**, its US half (1963-2021) | 10.4%, -30% (1961-2021) | **5.6** (2.4) | -0.9 | not in the files | not in the files; chance of losing half in ten years 0%, index 11% |
| US index held (1963-2021) | 10.8%, -55% (1961-2021) | 6.5 (2.5) | | | |
| 60/40 (1963-2021) | 9.4%, -32% | 5.1 (2.3) | -1.3 | | |

\* My arithmetic. For 1 and 2: average returns weighted, less half the squared volatility; for the loss of 1, scaled from the T-bill form. Sources: PORTFOLIO_DRAFT.md section 2 and `draft_forward.csv`; factors_futures.md; portfolio.md; risk_budget.md, `s3_routes.csv` and `s4_forward.csv`.
**Rows from 2008 and rows from 1963 have different days: compare the "distance to the index", not the levels.** "Low" in the 1963 rows means half of the past premium.

## Portfolio 1: the plain one

**Half in ten momentum stocks behind the market filter, half in 7 to 10-year US Treasuries.** (T-bills in that half if he does not want to bet on bonds.)

- **Stocks:** each month end the five strongest of the Nasdaq-100 and of the S&P 500 over six months, the last month left out.
- **Filter:** on sessions 5, 10, 15 and the last of each month a quarter of the stocks is checked. It goes to T-bills only if the S&P 500 is down over 12 months *and* over the last month.
- **Reset** to half each once a month.

**Is the stocks' edge over the market secured? No.** The desk's estimate is 4.2 points a year with t 0.9 (portfolio.md).
- For it: the two records stayed ahead of their indices in later years, information ratios 0.56 and 0.53 (portfolio.md).
- Against it: published large winners beat their group by only 0.5 points (t 0.2) from 2010 to 2021 (smid_weekly.md). In the clean years the ten stocks made 30.4% a year, but the 20 best of the S&P 500 only 9.8% (exits.md), against 18.3% for SPY from February 2017 (portfolio.md). So it matters a lot which names one draws.
- **Break-even** (arithmetic): the stocks must beat the market by about 2.8 points a year to match 60/40 and by about 4 to match the S&P 500. At 4.2 the book would make about 5.5.

**What the filter does:** without it the first draft's book lost 33% instead of 19%, all of the difference in 2008 (PORTFOLIO_DRAFT.md). From 2016 to 2021 it cost 4.8 points a year on the ten stocks and saved almost nothing (exits.md).

| | |
|---|---|
| Orders | about 19 a month for the stocks, so 4 to 5 a week, most of them at month end; a decision each week (portfolio.md) |
| Capital, whole shares | about 40,000 dollars, 20,000 of it for the ten stocks; exact quarters need fractional shares (portfolio.md) |
| From Germany | US shares; IUSM for the Treasuries, IB01 for T-bills (executable_eu.md) |
| Check with the broker | US shares and fractions, fee and currency cost per order, the two funds. **His broker's fees on about 19 orders a month, and taxes, are not in the figures** (5 bp a side is) |
| Already on paper | the same stocks run in `mom_rot_ndx100` and `mom_rot_sp500`, each a sixth of the account, and again inside `portfolio_core` (`config/paper.yaml`). New would be the filter and the Treasuries, not the stocks |

## Portfolio 2: the interesting one

**Portfolio 1 with three small parts that are still alive, paid for out of the Treasury half.**

| Part | Share | What it adds a year, compared with Treasuries (arithmetic) | What it costs in attention |
|---|---|---|---|
| Momentum stocks with filter | 50% | | as portfolio 1 |
| 7 to 10-year Treasuries | 25% | | none |
| Treasury calendar: long Treasuries for the last five sessions of the month, T-bills otherwise | 10% | +0.07 points: practically nothing | 2 orders a month on known dates |
| Newsy months: S&P 500 or T-bills by the last four reporting months | 10% | +0.4, of which about 0.3 is simply more stock | about 5 switches a year, one look a month |
| Bitcoin with the nine-speed brake | 5% | +0.3 if the rule keeps a third of its past quality, otherwise -0.1 | a look every day, orders on about 80 days a year |

- **Together about half a point a year** more growth than portfolio 1, far inside the error of every figure here. Nearly all of it is more market and more Bitcoin, not skill.
- **The price:** if the coin part repeats its past loss of 45%, the whole book loses 2.3 points; at twice the tested coin rule's 35% loss, 3.5 points. How the three parts fall together was not computed.
- **Orders:** 6 to 7 a week (arithmetic). It is the book that fits his wish to trade often. That is a reason of taste, not of return.
- **Capital:** as portfolio 1; the Bitcoin part works from a few hundred euros (crypto_other.md).
- **From Germany:** IS04 for the long Treasuries, SXR8 for the S&P 500, filled at the next Xetra close (executable_eu.md); coins where he may trade them, not checked.

**Interesting, but left out**

| | Why |
|---|---|
| January in smaller European companies (`DE08`) | 80 bp a year at best, for one month; a real fund collected about nothing from 2015 to 2021 (SECOND_LOOKS.md) |
| Calm small companies that earn cash (`US23 c`) | needs a daily feed of company filings the desk does not run; no extra return expected (us_stocks.md, discovery.md) |
| The same with the market sold short (`US39 b`) | T-bills plus about 1 point, and it needs short sales (SECOND_LOOKS.md) |
| Closed-end funds at a discount (`cf01 c`) | dead funds missing, purchase from Germany probably blocked (closed_end_funds.md) |
| Bitcoin and Ether over the weekend (`co36 a`) | about nothing left after a retail fee (SECOND_LOOKS.md) |

## Portfolio 3: with real money from Germany

**Half in an S&P 500 fund, half in a fund of smaller European companies, each behind its own filter. Money that is out waits in a T-bill or euro overnight fund.**

> **Nachtrag 28. Dezember 2026.** Depot 3 wurde für den Europa-Teil geprüft (`europe_smallcap_filter`, Januar 2022 bis November 2026, ein Blick): Der Filter hat beim Fonds kleiner europäischer Firmen **nicht geholfen**. Mit Filter +2,2 % im Jahr und größter Verlust -31,3 %, einfach gehalten +3,5 % und -32,6 %; 2022 -23,8 % gegen -22,1 %.
> Depot 3 heißt damit: die Fonds halten; der Filter ist dort nicht gestützt. Der US-Teil wurde dabei nicht geprüft.
>
> **Note of 28 December 2026.** The European half of portfolio 3 was tested (`europe_smallcap_filter`, one read of January 2022 to November 2026): the filter did **not** help for the European small-company fund. With the filter +2.2% a year and a largest loss of -31.3%, held +3.5% and -32.6%; 2022 -23.8% against -22.1%.
> Portfolio 3 is now "holding the funds; the filter is not supported there". The US half was not read by this test.

| Part | Product (ISIN) | Rule |
|---|---|---|
| US | iShares Core S&P 500, SXR8 (IE00B5BMR087) | half follows the 10-month trend, half the turning point; four dates a month |
| Europe | Xtrackers MSCI Europe Small Cap (LU0322253906) or SPDR MSCI Europe Small Cap (IE00BKWQ0M75) | turning point on the European market; four dates a month |
| Waiting money | IB01 (IE00BGSF1X88) in dollars or XEON (LU0290358497) in euro | |

**Tested, in-sample:**
- The rule on the US index 1961 to 2021: 10.4% a year, -30%, against 10.8%, -55% held (risk_budget, `s3_routes.csv`).
- The rule on published European small companies, in euro, with costs and a fund fee, 2000 to 2021: 10.3%, -38% against 7.7%, -65%. **From 2010: 9.2%, -38% against 11.5%, -41%** (europe_momentum.md).
- European products followed their US twins closely; SXR8 trailed SPY by 0.3 points a year (executable_eu.md).

**Not tested:** the two halves as one book; the European fund itself (the figures are published portfolios); spreads, taxes and the currency. **The search read no figure from 2022 on for this form.** An older relative with leverage (`turning_point_lev`) has been read to 2026, and its claim of a smaller loss failed in 5 of 10 series (risk_budget.md). The one locked read this weekend was about picking winners, not about this fund.

**Expected:** the US half grows about 0.9 points a year *less* than holding it (5.6 against 6.5) (risk_budget.md). For the European half there is no forward figure in the files; since 2010 its filter cost 2.3 points a year. So: **about one point a year less than holding the same funds, two in good decades, for 60% to 70% of their loss.**

| | |
|---|---|
| Orders | 7 to 8 quarter-size orders a year for the European half (europe_momentum.md); together perhaps 15 to 20 a year. **Far fewer than he likes** |
| Capital | a few thousand euros, whole shares; for these funds my estimate |
| Check with the broker | whether each ISIN can be bought; an order into the Xetra closing auction; fee per order; the spread of the small-company fund. **Every sale by the filter can trigger tax**; what that costs was not calculated |
| Calmer form | keep a fixed part in the waiting fund: half the money there roughly halves both loss and gain |
| Not advised instead | a fund on Europe's momentum index: it holds large companies, where the measured edge was +1.5 points (t 0.7) before costs (europe_momentum.md) |

## What I would not do

Things that looked good at some point this weekend, with the figure that ended them.

| Tempting | The figure that killed it |
|---|---|
| Borrow against the filter's smaller loss | At 1.5 times +0.3 to +0.9 points a year over the index, and a 22% to 28% chance of losing half the money within ten years, against 1% to 2% unborrowed. At 2 times 56% to 59% (risk_budget.md) |
| Buy the evening after good results | 3 bp a trade after the measured spread (t 0.1); the gain sat in the 66 of 240 trades that nobody was quoting (news_clock.md) |
| Day-trade the opening range | -5.9 bp a trade at the measured spread; three quarters of the gain is gone one minute later (intraday_stocks.md) |
| Futures carry and trend with a small account | Sharpe ratio 0.30 at 25,000 and 0.39 at 50,000 dollars; nothing earned from 2016 to 2021; one contract would have cost the 50,000 account 14% in a day in 1987 (factors_futures.md) |
| Buy crash cover when fear rises | +0.4 points a year (t 0.35) on real contracts; without 2008 and 2020 -1.1 (volatility.md) |
| Let a model pick coins | Books lost 11% to 14% a year with losses of 73% to 79% while Bitcoin made 26% (CRYPTO_MODELS.md) |
| Trade chart patterns | None of 52 price tests passed; the engine's best picks lost 24 bp a trade after costs (CRYPTO_ENGINE.md) |
| Pick winners among Europe's small companies | Locked years: +2.0 points before costs (p 0.27), below zero after costs in every country group (europe_momentum_oos/RESULT.md) |
| Stop-losses on the ten stocks | 0.0 points a year against simply holding less; after 23 March 2020 +15% instead of +38% with the 10% stop (exits.md) |
| Buy the dip when all sectors are weak | No gain in the 74 years before 2001 (breadth_gates.md) |
| Three-times stock and bond funds | -75% in the simulation from 1962 on (etf_allocation.md) |
| Spot coin long, future short | 2022 to 2024: -1.1, -0.3 and +2.8 points over T-bills, and he has no access (crypto_other.md) |

## What is worth investigating further

Ranked by how much the answer would change what he does.

| Rank | What | Next concrete step | What it needs from him | What it could realistically yield |
|---|---|---|---|---|
| 1 | **The trend filter, in one written plan** | One claim only: a smaller largest loss than the same average share held, in quarters. Fix the rule by the dose he wants | He said he needs something more first. **Ask what:** a clearer picture of the bad years, figures after tax, more trades, or other data? Then his yes | No more return. A long fall of about 30% instead of 55%, for 1 to 2.5 points a year in good decades |
| 2 | **Real prices of the European funds** (portfolio 3) | For some weeks compare the simulated fill with the quoted spread of SXR8, IUSM, IS04 and a European small-company fund | A look at his broker's order preview for the ISINs above. No locked data | Whether portfolio 3 can be held as computed. No return |
| 3 | **Does momentum beat the market? US stocks with dead companies, 1998 to 2015** | The frozen rule on the older years | **He has decided not to buy data now; that stands.** The free cloud route (QuantConnect) would need an account of his and that he runs our code (DATA_US_HISTORY.md). Not a request | It settles the open question behind portfolios 1 and 2, worth 0 to 2 points a year. History that research has long read, so no clean proof |
| 4 | **Closed-end funds at a wide discount** | Record price and value of *all* listed funds from now on, so that future deaths are in the data | His word, since the line is parked (`DECISION.md`, section 8), and an order preview | 1 to 2.5 points a year over the mix of such funds, if dead funds do not say otherwise. At the old strength a t of 2 after about four years (SECOND_LOOKS.md) |
| 5 | **The chart engine as a reading aid** | *Update 28 December:* the plan was frozen and has run (nine tests, 4-hour bars): recognition passed on his second round (106 of 114), no test of direction or money in the set; see `docs/research/next-level/results/crypto_engine2/CRYPTO_ENGINE2.md` | Nothing: his second marking round is done; no further round is asked for now | A tool that finds and names patterns as he does. In his first round he saw a real pattern in 86% of its calls and agreed with the name in 79%; after changes the name is right in 86% of judged calls on the half kept aside, "a hint, no proof" (MARKS1.md). **No money claim has passed** |
| 6 | **January in smaller European companies** | First the price history of a real European small-company fund. If it earned nothing after 2015, stop | Nothing for the first step; an order for one read of January 2022 to 2025 for the second | 0 to 80 bp a year; the read would confirm the full effect in 63 of 100 cases, half of it in 26 (SECOND_LOOKS.md) |
| 7 | **A brake for Bitcoin, on paper** | The nine speeds beside two yardsticks: 40% of the money in Bitcoin held, and the plain 28-day trend | His word for a paper book | A smaller loss, about 0.3 to 0.4 points a year at 5% of the money, or nothing. Trend on coins lost against T-bills in 2025 and 2026 (PORTFOLIO_DRAFT.md, section 7) |

## Tests still open, and reads only he can order

Stocks and funds are locked from January 2022 (about 60 months), coins from January 2025 (about 24). A t of about 1.65 would count as a pass.

| What | Locked months | Expected t, or chance of a pass | My recommendation |
|---|---|---|---|
| Momentum with the filter: smaller loss | 60 | return 0; the loss claim is close to a coin toss and needs a long fall (PORTFOLIO_DRAFT.md) | No read. Write the plan when he is ready, run it forward on paper |
| Treasury calendar `ev20` | 60 | 1.7 at 60% of its old strength, less now (events.md) | No. The month-end half is already read, the other half looks like zero |
| Newsy months `ev25` | 60 | 0.7 (events.md) | No |
| Breadth washout `IN42` | 60 | about 0; a read sees 6 points (PORTFOLIO_DRAFT.md) | No. Withdrawn |
| Calm small companies `US23 c` | 60 | about 0.5 (a read sees 6 points, 1 is expected) (us_stocks.md; my conversion) | No |
| `US39 b`, the hedged form | 60 | 1.0 to 1.5 (SECOND_LOOKS.md) | No |
| Forced fund sales `HO11 b` | 60 | about 0.5 to 1 (a read sees 11 points, 2 to 4 are realistic) (holdings.md; my conversion) | No |
| Winners among the smallest US companies `SW14 c` | 60 | 0.2 to 0.5 (smid_weekly.md) | No |
| Crash cover `VO03` | 60 | 0.2 (volatility.md) | No |
| Futures carry and trend | 27, file ends March 2024 | 0.45 (factors_futures.md) | No |
| January in Europe `DE08` | four Januaries | 63% if fully true, 26% if half (SECOND_LOOKS.md) | Only after the fund check |
| 28-day coin trend | 24 | 64% if as strong as tested, 28% if as since 2022 (CRYPTO_MAP.md) | Not now |
| Nine speeds on Bitcoin | 24 | 0.9 (crypto_other.md) | No; paper instead |
| Weekend after a rising week `co36 a` | 24 (103 weekends) | 1.7 if fully true, 0.9 if half (crypto_other.md) | If coins are ever read, this line first: it is the only one unseen there. Low hope |
| Coin models | 24 | 74% or 51% (CRYPTO_MODELS.md) | No: a true ranking that still loses money |
| Europe's winners | spent | done: not shown | Closed |

**One read has been used, on his order.** Several reads on the same years are several chances to be lucky, so if he ever orders more they should be fixed together in one plan.

## The honest bottom line

**Deutsch.** Wir haben rund 370 Ideen gerechnet und keine gefunden, die den Markt nachweislich schlägt. Was hält, ist ein Filter, der lange Abstürze etwa halbiert und dafür in guten Zeiten etwas Ertrag kostet.
Das schlichte Depot mit Momentum-Aktien und Anleihen dürfte ruhiger laufen als der Index, aber voraussichtlich weniger bringen, solange nicht bewiesen ist, dass die Aktienauswahl etwas taugt. Viele Ideen, die am Anfang glänzten, sind beim genauen Hinsehen verschwunden, und genau dafür war das zweite Hinsehen da.
Wenn dir kleinere Verluste etwas wert sind, lohnt sich der Filter; wenn nicht, bleibt der einfache Indexfonds die beste bekannte Wahl.

**English.** We computed about 370 ideas and found none that demonstrably beats the market. What holds is a filter that roughly halves long falls and costs some return in good times.
The plain book of momentum stocks and bonds should run more calmly than the index but is expected to earn less, as long as the stock selection is unproven. Many ideas that shone at first disappeared on a closer look, which is what the closer look was for.
If smaller losses are worth something to him the filter is worth having; if not, the plain index fund remains the best choice known.
