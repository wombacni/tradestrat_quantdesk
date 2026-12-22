# Open questions for the main session, each with a proposal

Nothing here has been run. Rule on them before the freeze.

1. **Foreign stock dataset.** Both drafts lean on it (FTSE 100, DAX, CAC 40, Nikkei 225, TSX 60, Yahoo daily bars, Wikipedia membership). About 1,100 Yahoo and 220 Wikipedia calls, 200 MB, no licence attached, as with the data already in the store. *Proposal:* build it first, in `ext/intl_stocks`, with a data sheet and the exclusion list, by a data team that computes no returns. If it is refused,
   neither draft can meet criterion 6, and both should then be labelled "check only" or not run.
2. **Where the frozen files live.** The bench reads `docs/research/next-level/prereg/`. *Proposal:* copy both there on freezing, as `pairs_vecm` did; the drafts here stay as history.
3. **Development period to 2018, locked from 2019.** `mom_div` used 2021 and 2022. *Proposal:* keep 2018: member coverage is above 90% afterwards, the locked period gets eight years with two crashes, and all design choices here used data to 2018 only.
4. **Criterion 3 for `tech_momentum`:** SPY and equal weight, lower t, as in C5.4. Plain momentum is a falsifier instead. *Proposal:* accept. Demanding t of 2 against plain momentum as well would make a pass practically impossible to see in 14 years.
5. **A stop in the headline of the layer.** The literature worker advised leaving the stop out (it costs return) and testing it as a variant. I put a wide one in, because the owner's question is about cutting losses and because R4 (no stop) and R5 (tight stop) answer the rest. *Proposal:* accept; if you prefer the version the evidence supports best, swap headline and R4 before the freeze.
6. **Market volatility instead of each book's own volatility** in step 3 departs from Bongaerts et al. *Proposal:* accept: one signal for all, long history, no circular use of the book's own path. R10 covers the own-volatility version.
7. **Order of the two tests.** *Proposal:* freeze both together; run `tech_momentum` in development, freeze it, then the layer in development; one reader does both locked and both foreign reads at once.
8. **Place in the multiple-testing table.** *Proposal:* the programme's table is closed with 13; open a second one for `tech_momentum`, `risk_layer` and `pairs_vecm`, and show the joint figure for all 16 beside it.
9. **Shared measures.** The drafts use `risk_metrics.py` of the radar branch, which is not on this branch. *Proposal:* merge it to `main` before the developers start and pin it by a test. Missing there and needed: expected shortfall (days and h-day windows); highest close since entry; signed R squared of ln price on time; exponential averages on completed weekly and monthly closes; ADX (extra only).
   Its `max_drawdown` works in a window; for whole paths use the bench.
10. **UK stamp duty and French transaction tax** are shown beside the foreign result, not in it, since nobody will trade it from this account. *Proposal:* accept, rates from the official pages before the freeze.
11. **Number of extras** (13 and 11). They answer the owner's question what each part adds, but all count as trials (about 60 for `tech_momentum`). *Proposal:* keep; if effort must be saved, drop X10, X11, R6 and R7 first.

## Rulings of the main session, 22 Dec 2026, 12:02, nothing run

1. **Yes.** Build `ext/intl_stocks` first; no returns, averages or signals are computed while building it. Polite request rates from the first call (the Wikipedia refusals must not happen again); stop at a refusal.
2. Yes, copied to the bench's folder on freezing.
3. Yes: development to 2018, locked from 2019.
4. Yes.
5. The wide stop stays in the headline, because the owner's question is about cutting losses. R4 answers the other version; it cannot be promoted from this test.
6. Yes. 7. Yes. 8. Yes: a second table for these two and `pairs_vecm`, with the joint figure for all 16 beside it.
9. No waiting: the file `quantdesk/risk_metrics.py` is taken over from the branch `feature/sector-radar` as soon as that team has committed it, unchanged, pinned by its hash in a test. Measures that are missing there go to `scripts/tech/measures.py` with tests and move into the shared module when this work is published.
10. Yes, rates from the official pages before the freeze.
11. X10 (ADX) and R6 (stop at 20) are dropped: the owner wants few, good indicators, and neither answers a question of theirs. All other extras stay.

Addition to both files on freezing: the result starts with the answer to the owner's three questions in plain words: does the time-frame alignment add anything over one slow trend (X1); does a moving-average crossing alone work (X7); does cutting losses sooner pay (R5 against R2 and R4).
