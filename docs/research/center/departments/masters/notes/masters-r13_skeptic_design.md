# masters-r13: the skeptic on the design

2 January 2027, before the lot and before any return. No return after a sign was computed, nothing of 2022 or later opened. **C** = computed by me, **R** = read, **S** = only suspected. Code: [`skeptic_r13.py`](../../../../../../scripts/research/center/masters/skeptic_r13.py) (own rebuild and counts); the sums, the worthless-sign arithmetic and the trial of the lot ran in my scratch.

**Verdict: open after these changes.** Look 1 is sound but for points 3, 5 and 8. The joint looks, which are the question of the round, are not defined and as counted on the page cannot answer it.

## Faults, worst first

**1. The joint book is not defined, and its count on the page is that of another book.**
- R: looks 17 to 19 say "all nine signs with equal weight". No line says who is bought: +2 and more, +1, the best tenth? Nor what its like shares are. Page, section 6: "79 companies stand at +2 and more, 176 at -2 and less".
- C: those figures come from `r13_counts.py`, `sc = z[S.GOOD] - z[S.BAD]`, and count `other_buy` and `sells_here`, which the page has thrown out. With the nine signs of the page: **38 at +2 and more (lowest month 14)**, 429 at +1, 1,008 at -1, 189 at -2. "72% carry a sign" is 69%.
- C: 38 held, by the page's own swings (6.0%, times 1.3): error of the long side 3.1 points a year, of both sides 3.4. "The sum two errors above zero" then needs 6.8 points found. A true sum of 4 passes in 20 of 100, of 6 in 40. At +1 the error is 1.2, but that is nearly the union of the single signs.
- *Change:* write cut, like shares and ties before the lot; correct 79, 176 and 72%; give the power of that very book. My proposal: every company weighted by its score, or cut at +1 and -1, with +2 beside it as a counted look.

**2. The lot can be drawn until it pleases, and the closed half can be opened again and again.** C, in a copy repository with the reader replaced by a dummy:
- Refused as it should: no lot; another version of the program; a second draw; a changed list; the closed half without a committed plan.
- **Not refused:** delete `r13_halves.csv`, make an empty commit, draw again (got another lot). A list written by hand with the seed "any word I like 7" is accepted by `lot()`, which never asks whether the seed is a commit that holds the program. `returns(out, "alone", commit)` opened twice in a row, though the docstring says "can be opened once". `returns(out, "learning")` asks for no commit, and `read()` takes any month.
- *Change:* `lot()` tests `committed(seed, this file)` and that the list is committed; "alone" writes a mark and refuses the second time; the head names the seed commit before he knows its lot, and the first commit of the list is the only valid one.

**3. Only look 1 has a line; for the other eight signs chance does the choosing.**
- C, errors by companies held (buy, silent, sold_early 1.1; quiet 1.0; free_sale 1.2; gift 1.5; short_plan 1.8; kept 2.0; silent_buyer 2.4): a worthless sign passes as "block" in 14 of 100 with the control (the trial: 5 of 40) and **16 of 100 without one.** Of nine worthless signs 1.4 are called block; at least one in 79 of 100 (signs taken as independent).
- The page shows the 5 of 40 in a table and never says it in words, nor for nine signs.
- The stop after look 10 ("no sign leads by 2 points") hardly stops: of nine worthless signs at least one leads by 2 in **56 of 100**, mostly `silent_buyer` (21), `kept` (16), `short_plan` (14).
- "The signs that carried alone" (look 20) is not defined: block or pillar?
- *Change:* say it in words. One line for all signs now. Look 20 takes pillars only, or shrinks each sign by its error. The stop asks for 2 points AND two errors.

**4. The claim about the neutral form is wrong.** Page, section 7: it "would need two to three times what any source has measured in companies of this size".
- C: the need is right: 4 + 2 x 0.72 + fee + bills = 6.4 to 7.4 (9.9 to 10.9 with bills at 4%); long 4.7; future 5.2.
- R: Hong and Li, page 50, a paper the lead names as read in full, measure exactly this form: silent sellers less silent buyers, three months, 0.638% a month over like shares (t 2.59) = **7.7 points a year**; four factors 0.509 = 6.1; **weighted by size** 0.564 = 6.8 (t 2.13), over like shares 0.292 = 3.5 (t 1.12). Their silent sellers are large companies. The page sets a two-sided need against the one-sided 3.2.
- R: the page also keeps back that the silent BUYERS fall 0.375% a month behind (4.5 points a year, t -1.9), the largest short side it has.
- Against it stays true: before cost, 1988 to 2013, t near 2, short side borrowed.
- *Change:* "about what the best source measured before cost, to 2013; twice its figure by size over like shares".

**5. The half left alone is not unseen for the joint question.** R: Heckmann's US years are 2003 to 2021, so they contain both halves, and the page quotes the joint result (1.18 and 0.11 a month). Section 8 names only the five purchase screens as known. Larcker (2016 to 2020), Avci (to 2020) and Hong and Li (to 2013) overlap too. *Change:* say so. A yes on that half confirms a printed result on other shares and timing; it says nothing about later years.

**6. Three signs are not what their sources measured.**
- `gift`: R, Avci and others: gifts reported within two days are followed by no fall (+3.2%); the fall comes after late ones. C: **61% of our cases were reported within two days,** 27% in 3 to 20, 11% later. Six in ten cases stand where the source found nothing. The source's people are holders of over 10%, not officers. *Change:* only gifts reported after more than two days, or say that the prior is about zero.
- `buy`: R, the source drops persons without three years of trades. C: **only 12% of our buyers have traded in each of the three years before;** for 88% "no habit" means "not known". *Change:* the words; no credit from Cohen and others for this form.
- `kept`: source 30 days without a sale, here 10. C: 14% of ours sell or give within 30 days. `sold_early`: the source found zero for the whole and a fall only for over six years to run and deep in the money; ours asks for one year. It enters the joint book at full weight with a prior of zero. *Change:* name both in section 5.

**7. Small faults in `r13_signs.py`.** C.

| Sign | r13_signs | mine | both | why the rest differ |
|---|---|---|---|---|
| `silent` | 38,484 | 38,501 | 38,340 (99.6%) | 33: habit not yet on file at t; 111 and 161: how pots of shares are counted |
| `silent_buyer` | 5,861 | 5,627 | 5,623 (95.9%) | **238 (4.1%): the purchase of a year before was filed after t. Look-ahead** |
| `kept` | 7,271 | 7,244 | 7,244 (99.6%) | 27: the sale was on file by t, but after day 15, and is ignored |
| `free_sale` | 22,584 | 22,444 | 22,406 (99.2%) | habit months and pots |
| `quiet` | 57,538 | 57,538 | all | |

- Place: lines 156 to 158 take `had.known` and never compare it with t; line 65 (`habit`) neither. The check in `example()` cannot see it: no invented person files a habit late. *Change:* ask `known < t + 1 day` of both earlier years; add such a person; draw the tables' stamp anew.
- Line 168 sorts with an unstable sort, so lines of one filing stand in chance order: when later forms are cut away 64 of 13,300 silent cases vanish and 71 appear. With a stable sort none vanishes and 7 appear (habits filed late); 461 of some 45,700 silent cases in the file change. *Change:* `kind="stable"`.
- C, the real forms cut at five dates: the other signs of the page do not change, but for `free_sale` (15 of 8,452) and the control (4 of 12,109).

**8. Looks that are not counted.** R, `r13_look1.py` lines 119 to 129: a table by half year, and the lead of the less and of the more traded half, "no looks of their own". Ten signs make 20 such size figures, and size is where all sources say the effect sits. *Change:* count them, or print them once, for the joint book.

**9. Cost is low for the thin companies.** R: the page charges 0.20% half a spread beyond rank 2,000; the desk's own estimate is 0.80% a round trip, so 0.40, below 5 million dollars a day (`ma_insider_small`, quoted in scout B). C: 27% of the company-months lie there, 40% of `quiet`, 39% of `silent_buyer`, 32% of `buy`. With 0.40 there and 0.09 up to 100 million one side costs **1.2 a year, not 0.72** (`silent` 0.9, `buy` 1.5, `quiet` 1.7). The long need is then 5.2, the neutral one 7.4 to 8.4. Not on the page: 40 places in thirds are 320 orders a year; at one dollar an order 1.3% of 25,000 dollars. And 4.7 serves for "above the index" only if like shares keep up with the index. *Change:* give both cost lines; the hard line for looks 28 to 31.

**10. Comparisons that hurt are missing.**
- `kept` and `sold_early` against all who exercised: the page itself says all exercisers beat the yardstick. C: 58% of the companies held for `kept` also stand under a bad sign.
- The joint signs dealt by lot among like companies: ordered in point 8 of the charter, absent from looks 17 to 27.
- *Change:* three of the nine looks kept back.

**11. "Silent" is often not silent.** C: 23% of the silent sold in one of the two months before, 17% in six or more of the eleven other months; 48% sold last year under a named plan. In 25% of the silent company-months a colleague sells again by habit, so sign and control partly share companies. Of the control 54% and 42%: it is another kind of seller (monthly, by plan). "First less second" is therefore not "the silence itself", as `r13_look1.py` prints. The source does the same, so it is no reason to change the sign. *Change:* the words.

**12. The coin leaves the season open.** C: nine to four or worse in 27 of 100 draws. Silence is a sign of the calendar month. *Change:* draw six or seven first halves.

## Attacked in vain

- **Look-ahead in the silence** (`did`, `there`, month arithmetic): right. Joint filings: in 2 of 38,484 silent cases the person had sold in a form booked to a colleague.
- **When "kept" is known:** day 14 or the form, whichever is later. Right. First versions against amended forms: 2% of raw lines are 4/A; the first version counts.
- **Today's company number:** 3.3% of company-months have no form in twelve months; they get no sign, no false one. False `quiet` after a change of number: at most 257 of 57,538.
- **The half by month of return:** no return leaks with three months held, nor through learned weights, as long as a label is one holding month.
- **Like shares:** company age (middle 14.3 against 14.4 years for `silent`), number of insiders and place in size fit. Under three years listed: 3% of the silent, 9% of their like shares. 11% of these get the sign within two months, which thins the lead as the trial shows. Like shares under another bad sign: 52% against 54% for `silent`, 51% against 41% for `buy`. I cannot make a lead of 2 points out of that. Market value stays open (S).
- **Companies under an agreed deal** (stand-in: 21 days of almost no movement): 1.4% of `quiet` against 0.3% of its like shares, 0.7 against 0.5 for `silent`. Too few to matter; for `quiet` it works against the sign.
- **Error of 0.8:** honest for its world and even 10 to 25% too wide. The 1.1 for the real one is a guess, and the page says "expected".
- **Figures of section 3:** Heckmann (Tables 2, 3, 7, OA.7, page 28), Hong and Li, Aboody: all as printed.
- **Signs left out:** the reasons hold. That the bounds came after the table is said openly.

## Odds

| | Head | Lead | Skeptic |
|---|---|---|---|
| Together more than the best alone, on the half left alone | 1 in 5 | 1 in 6 | **1 in 12** (1 in 20 with the cut at 2) |
| Point 9 | 1 in 15 | 1 in 35 | **1 in 60** |

## Verdict

**Open the workshop after these changes:** before the lot points 1, 2, 3, 7 and 12; before look 1 also 8; points 4, 5, 6, 9, 10 and 11 are words, cost lines and three looks, due before look 2. The design **stands with these limits**.
