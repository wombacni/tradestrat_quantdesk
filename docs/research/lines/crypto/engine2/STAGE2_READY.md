# Stage 2 of the second chart engine: noise check passed, ready to freeze

**Frozen and run on 28 December 2026.** Result: [`CRYPTO_ENGINE2.md`](../../../next-level/results/crypto_engine2/CRYPTO_ENGINE2.md).
Recognition holds (106 of 114); none of the nine tests on later prices is in the set: a reading aid without a direction. The text below is from before the run.

**Update, 28 December, morning.** The lead ruled L0: M3 dropped (`drop_m3.patch` applied). The noise check was run once more on the same 77 markets and **passed all five rules** (code state `0bcbd8b35a7e`; momentum: one find in 12, M1; no effect: 0 of 310 p below 0.05; planted D1 4 of 5, Z 5 of 5). Figures in section 7 of the plan. The text below is the page as it stood before the ruling.

---

*Earlier title: Stage 2 of the second chart engine: ready but for one ruling*

28 December 2026. Plan: [`docs/research/next-level/prereg/crypto_engine2.md`](../../../../next-level/prereg/crypto_engine2.md). **Not frozen, not committed, nothing run on real data but a count of cases.** The owner's second marks were not read.

**The noise check fails one of its five rules, so the freeze has to wait.** In 2 of 12 markets with momentum and no pattern effect a money test finds something; one was allowed. One of the two is chance (M1), the other a weakness of M3. Proposed: drop M3, run the check once more (3 to 3.5 hours). The patch is ready. No test of the owner's hypothesis is concerned.

## The plan in ten lines

1. The aim is a **reading aid**: is a pattern there, does what surrounds it tell the side, does it pay. Three tiers, 4-hour bars, 2020 to 2024.
2. **Recognition** hangs on the owner's second round: at least 86 of 114 calls right under the engine's name, at most 12 "no pattern". A kind with fewer than 8 of 12 right names is dropped (4 of 6 where only six charts were shown). The round can only drop.
3. If recognition fails, or fewer than five of ten kinds hold, no price is read.
4. **D1, the owner's claim:** after a strong, loud impulse a triangle, rectangle or flag goes on in its direction. It has to beat the coin's usual share, the same detector on bars dealt again, *and* the same impulse with a pause that holds no pattern.
5. D2: the same after falls alone. D3: symmetrical triangles. D4: symmetrical triangles after a fall, his model case.
6. **Z:** strong zones turn the price more often than levels at random places. **P:** the gauge of buyers and sellers tells the side, more than the price alone would.
7. **Money, four tests:** two purchases at breaks, one of leaving coins out after a loud fall, one purchase at a zone. Each after costs above zero in two readings, and before costs above a plainer trade.
8. One false-discovery set at 10% over all ten tests; money tests in a second one of their own.
9. "Won" asks for three points at least, four of five years, two of three size classes, and to hold without the three busiest weeks. A money test asks for a book that pays as well.
10. None of these years is blind, and the plan prints what was seen for each test. 2025 and 2026 stay locked.

## The noise check

77 made-up markets of the real width, code state `6f0f9ff85504`, 3 hours 25 minutes.

| | Found | Rule |
|---|---|---|
| no effect, 40 markets | 0 of 350 p-values below 0.05 (nominal 5%), 0 markets with a find | at most 8%, 15%: holds |
| the same with dear, jumping spreads | 0 of 160, 0 markets | holds |
| momentum, no pattern effect, 12 markets | D1 to D4, Z, P: no find. M1 one, M3 one. Of 4.7 points of momentum 1.0 is left against the pauses | one market with a find allowed: **fails**; at most a third left: holds |
| planted | D1 (8 points) 4 of 5; Z (5) 5 of 5; P (12) 5; M1, M2, M4 (100 bp) 5; M3 4 | D1 and Z 4 of 5: holds |
| traps: 5 coins without a spread, 2 swaps in every market | no case on them, none over a halt | holds |

**Smallest effects, found in 80% of markets**

| | Made up | On real coins, about (own estimate from the errors in `CONTEXT.md`) | |
|---|---|---|---|
| **D1, the owner's rule** | 5.4 points on 2,511 cases | **7 to 8 points on 2,695** | no power for 6 |
| **D2, after falls** | 7.3 to 7.8 on 1,374 | **11 on 1,042** (seen before: 9.2 over the pauses) | no power |
| D3, triangles | more than 20 on 170 | 12 or more on 253 | no power |
| D4, triangles after a fall | never | never: 95 cases, 100 are asked | no test |
| P | 6.9 between the thirds | not known | no power for 6 |
| Z | 2.6 to be found, 4.3 to be won | not known | sees 3, wins from about 4.5 |
| M1, M2, M3, M4 | 91, 71, 135, 65 bp before costs | M1 about 150 | no power for 50 |

**What leans.** Nothing towards a false find. The tests are far stricter than 5%, because the largest of several p-values counts; that is what costs the power. One comparison alone, that with the pauses, errs in 9% of cases: its printed error is about a quarter too small. Z and P lean against themselves by 0.5 and 1.2 points.

### What was changed, and why

1. *Before any market without an effect was read:* the check stopped because it took a made-up crash for a token swap. Mended. The planted zones were made larger (a gap of 5 points; the first push gave 1.5).
2. **The one change of the plan.** The first run failed: under momentum D1 was found in 2 of 6 markets, M3 in 4 of 6, and 3.6 of 6.1 points were left against the pauses. Pauses are now matched on the last 10, 30 and 60 bars too, the rest is taken out by a line fitted on the pauses, and M3 is compared with its own nearest pauses.
   The momentum markets were made anew at the same time: twelve instead of six, two memories, and a weaker drift (still four times what real coins showed). On eight trial markets with the old drift, one still had finds after the change. The rule was widened from forecasts to all tests: that is the rule that fails now.
3. Nothing was changed after the second run.

## Cases on real coins, 2020 to 2024 (counted, no outcome)

17,283 events on 436 coins, 23,628 pauses. D1 2,695; D2 1,042 (30% of them in three weeks); D3 253; D4 95; P 16,890; zones reached 21,047 against 63,307 random levels; strong, loud rises (at most so many signals for M1) 1,653. `CONTEXT.md` had 2,684, 1,033, 252 and 94: the new code sees the same. No eligible coin lacks a spread.

## How the owner's second marks enter

He saves `marks2_<date>.json` into `<store>/nl_results/crypto_engine2/mark2/`. The code opens it only behind a frozen plan. `--stage recognition` prints what it decides; `--stage run` reads it again by itself. Kinds that fall are taken out of the events, nothing else changes. His view on the direction is not read.
An unfinished round fails R1: all 114 calls of the engine have to be marked. If he marks less, the lead waits for the rest.

## The ruling, then freeze and run

**First the ruling L0.** If M3 goes: `git apply docs/research/lines/crypto/engine2/drop_m3.patch` (plan, settings, one line of code; all tests and the short check pass with it, tried on a copy). Then `caffeinate -i $PY $RUN --stage calibrate`. It makes the same markets again; from the stored p-values all five rules would hold (one find in 12). The new figures and the code state go into section 7 of the plan and into step 1 below.
**Until a check has passed, `--stage run` refuses.**

```sh
cd /Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/determined-lovelace-e779e9
export QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python; RUN=scripts/nl/tests_crypto_engine2/run_engine2.py

# 1. nothing may have moved since the noise check: must print the state of the passed check, then 0e9379d629c498a2
$PY -c "import sys; sys.path[:0] = ['scripts/nl', '.']
from tests_crypto_engine2 import stage2; print(stage2.code_state()[:12], stage2.definitions())"
$PY $RUN --stage check               # 2 minutes, made-up data

# 2. one commit with plan, code, settings, tests, this page
git add docs/research/next-level/prereg/crypto_engine2.md config/research/crypto_engine2_stage2.yaml \
        scripts/nl/tests_crypto_engine2 tests/test_crypto_engine2_stage2.py \
        docs/research/lines/crypto/engine2/STAGE2_READY.md docs/research/lines/crypto/engine2/drop_m3.patch
git commit

# 3. freeze this plan alone (not "freeze-all": it would freeze every plan of the desk anew), commit the row
PYTHONPATH=scripts/nl:. $PY -c "from bench import prereg; print(prereg.freeze('crypto_engine2', 'HEAD'))"
git add docs/research/next-level/prereg/frozen.csv && git commit

# 4. when his marks are there
$PY $RUN --stage recognition        # seconds
caffeinate -i $PY $RUN --stage run  # 10 to 15 minutes, 5 GB in the largest process (estimate)
```

- **Between step 1 and the end of the run nobody edits** `scripts/nl/tests_crypto_engine2/`, `scripts/nl/crypto_base/`, the five modules of `scripts/nl/tests_crypto_map/` that are imported (`books`, `middle_long`, `settings`, `trend`, `measure`), `config/research/crypto_engine2*.yaml`, `crypto_base.yaml`, or the verdict and book settings in `crypto_map.yaml`. Any edit voids the noise check, which then has to run again (3 to 3.5 hours).
- The run needs an empty `docs/research/next-level/results/crypto_engine2/`. If it stops half-way, look at why, move the files aside and start again; nothing is picked up.
- After the run: an entry in the knowledge base (the test for it fails without one), a line in `CHANGELOG.md`, and a second person who computes D1, D2 and whatever is won with own code (lesson 22).

## Open points

| | Point |
|---|---|
| **L0** | the ruling on M3, above |
| L1 | "Below 8 of 12" cannot be asked of three kinds with six charts each (symmetrical triangle, rectangle, triple). The plan uses 4 of 6: a kind at 50% stays in a third of cases |
| L2 | His model case, D4, has 95 cases; the desk's floor is 100. It is shown and not tested. D3 carries the question with little power |
| L3 | In the order for this work 57.4% (triangles after a fall) stood beside 48.4%. That is the mirror image of all four families; that of the triangle is 44.6% |
| L4 | The rival reading (loud coins with a pattern fall whichever way they came) is described, not tested, because the rulings do not name it |
| L5 | **The honest expectation:** D1 was 1.3 points when it was described and would need 7 to 8 to be found. A clean "not shown" is by far the likeliest answer, and it will not mean that a small effect is absent. The value of stage 2 is recognition and the zones |
| L6 | The draft's F3, F6 and the owner's own forecasts (H) are not in the plan, by the rulings |
| L7 | A noise check does not see faults in data. The whole run was rehearsed on made-up data behind the real gates, the register included; real prices went through counting only |



## Files

`scripts/nl/tests_crypto_engine2/`: `run_engine2.py` (stages), `stage2.py` (settings, hash), `panel.py` (4-hour bars, checks), `seeing.py` (events, pauses, zones, planted effects), `fast.py` (the detector's busiest function, same results), `judge2.py` (the ten tests), `round2.py` (his marks), `books2.py`, `markets.py` and `noise2.py` (made-up markets, the check). `mark/marks_report.py` reads his file. Numbers: `config/research/crypto_engine2_stage2.yaml`. Tests: `tests/test_crypto_engine2_stage2.py`.
In the store: `nl_results/crypto_engine2/stage2/calibration/calibration.json` (the failed second run; `969800e73d63/` holds the first), `stage2/coverage.json`.
