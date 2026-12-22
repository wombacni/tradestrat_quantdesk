# Futures trend and carry: decision note and one draft measurement

**DRAFT for the owner's approval, 22 Dec 2026. Nothing here has been run and nothing runs before approval.**
Reasons and sources: `EVIDENCE.md` in this folder.

## 1. Recommendation

**No pre-registered strategy test. Do not build a futures trend and carry book now.**

- A test of the mean cannot decide it. With 40 years of futures data the smallest detectable Sharpe is 0.44;
  the realistic figure is 0.2 to 0.3. Showing that the sleeve raises the book's Sharpe would need about 340
  years (arithmetic in `EVIDENCE.md`, section 5).
- The futures file has been read three times. No replication set is left that nobody used.
- A listed fund holds the exposure for 0.75% a year.
- Carry: no sleeve. No clean evidence after 2010, no fund to hold it, and it loses with equities in recessions.

## 2. What the owner should do instead

Treat trend as an **allocation decision for the modest part of the book**, with three honest options:

| Option | What it is | For | Against |
|---|---|---|---|
| A. Nothing | the modest part stays cash and the diversified premia book | simplest; in risk terms a 30% trend holding acts almost like 30% cash | no gain in a long decline such as 2022 |
| B. Fund, 10 to 30% of the book, bought with cash | iMGP DBi Managed Futures UCITS ETF, EUR-hedged class, Xetra ticker MFEH, ISIN LU3359622902, 0.75% | limited loss, no rolls, no futures account; published gains in long equity declines | record since May 2026 only; synthetic replication; copies large managers and not a pure trend rule; expected extra return over cash perhaps 2 to 3% a year, unprovable |
| C. Own futures book | trend on 15 to 25 markets at IBKR | no fund fee; own rules | about USD 200,000 for the sleeve; contract data; rolls; cannot be shown to beat B |

My recommendation is **B at a small weight, or A**. Not C. Do not finance B on margin: at T-bills plus 2.5%
the financing cost equals the expected excess return. And do not expect B to protect a levered momentum book
in a sudden fall; published figures show trend funds flat in the worst weeks.

**Benchmark from now on:** any later trend or carry proposal must be compared, after all costs, with the DBi
fund (US ticker DBMF for history from May 2019, the UCITS class for live holding), not with zero.

## 3. Optional: one draft measurement (`trend_fund_overlay`)

This is a **measurement of risk properties, not a test of an edge**. It can reach no tier. It uses years that
are already public for both sides, so it is not blind. Its only use is to inform the choice between A and B.

- **Economic reason and sources.** Trend funds gain in long equity declines and are flat in fast ones (Hurst,
  Ooi, Pedersen 2017; Harvey et al. 2019; Quantica 2025). Whether that holds next to a high-beta momentum book
  is a question about correlation and tails.
- **Universe.** DBMF (`ext/etf_daily`, total return, from 8 May 2019); the desk's lag-1 record of
  `mom_rot_ndx100`; QQQ; T-bills. Secondary partner: `portfolio_core`.
- **Rule.** Fixed weights, no signal: 80/20 and 70/30 partner to fund, rebalanced on the first session of each
  month at the close with weights known the day before. **Comparator:** the same weights with T-bills in place of
  the fund. No grid; both weights are reported, neither is chosen.
- **Costs.** 2 bp a side for DBMF and QQQ, the partner's own recorded costs, also at double cost. No leverage.
- **Period.** 8 May 2019 to the last complete session before the run. No development or locked split, because
  nothing is fitted. Check DBMF distributions against the issuer first (the data sheet reports gaps in other
  funds).
- **Replication.** KMLM (trend only, from December 2020) in place of DBMF, same rule. Forward: the UCITS class
  MFEH from May 2026, reported once a year, tracking difference to DBMF included.
- **Pre-registered readings** (95% block-bootstrap intervals):
  1. Daily correlation of the fund with the partner. *Fails* if the interval reaches above 0.30.
  2. Mean fund return on the partner's worst 5% of days, as a share of the partner's mean loss on those days.
     *Fails* if the interval reaches above 0.20.
  3. Volatility and largest loss of each mix against its cash comparator. Reported.
  4. Sharpe difference between mix and cash comparator. **Reported, never a gate.**
  5. Worst non-overlapping quarters of the partner. Reported; about three observations.
- **Falsifiers.** If reading 1 or 2 fails for DBMF and for KMLM, the fund is not a diversifier for this book and
  option A stands. If both pass, the measurement says only that the fund does not add to the book's bad days;
  the expected return remains a prior.
- **Power.** About 1,900 days. Correlation: standard error about 0.02. Reading 2: about 95 days, standard error
  of the ratio about 0.02. Both are decidable. Reading 4: the two mixes correlate at about 0.98, so the standard
  error of the Sharpe difference is about 0.07 and the **smallest detectable difference is 0.20**; the expected
  one is 0.04. It will be "not significant" and that will mean nothing.
- **Register.** One row per mix and partner, purpose `robustness`. Re-computed by a second agent.

## 4. What would reopen the line as a strategy test

All of the first three, or the fourth alone:

1. The owner has about USD 200,000 for this sleeve and a written confirmation from a broker which micro
   contracts a German retail account may trade, with the margin and the loss limit.
2. A licensed contract-level source (Norgate or Bloomberg) with at least 15 markets the desk has never loaded,
   or five further years after September 2025.
3. A claim that is decidable: lower cost or closer tracking than the fund, not a higher Sharpe.
4. The fund fails the measurement above while published index data still show the diversifying behaviour. Then
   the fund, not the premium, is the problem and an own book has a purpose.

## 5. Decisions for the owner

1. Accept the verdict: no futures book, no carry sleeve, the line moves from research to allocation?
2. Option A or B for the modest part? If B, which weight (10, 20 or 30%), and which class: EUR-hedged on Xetra
   (recommended, 43 million EUR in assets, launched May 2026) or unhedged in Paris (252 million, March 2025)?
   Read the fund's key information document first; fee and listing were checked on a database, not at the issuer.
3. Approve, change or drop the measurement in section 3?
4. `pst-csv-data`: the repository has no licence. Keep it on hold unread (recommended), release it, or delete it?
5. CME: confirm that no project job may request cmegroup.com, and add the rule to the protocol's section 8?
6. If B: should the paper account carry DBMF as a stand-in, so the mix is observed? That changes a paper book
   and needs an explicit yes.
7. Which broker would hold a UCITS fund? Alpaca cannot. This belongs to open decision 4 of `DECISION.md`.
