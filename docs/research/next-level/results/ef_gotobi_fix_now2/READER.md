# Reader of ef_gotobi_fix_now2 (second and last attempt)

Own program, written from the plan (sections 2, 3, 6, 7) before any of the quant's programs was opened:
`scripts/research/center/events_flow/recheck_ef_gotobi_fix_now2.py`

- SHA-256: `85c7f3145a995fcd581a7ea5fcd51816a5d8b009aff4cd413a3362b8db20323c`
- noted: 2027-01-01T14:05:58Z, before the load and before any minute file of 2022 or later was opened in any way

Before that it was tried on:
- 2015 to 2021: 427 payment days, 958 others, extra 5.667 (error 1.448), payment days 5.725 (as in the plan).
- the invented files of `r11_now2_test.py` (built through the test's `prepare`; both programs run on the same files): same way,
  same stops, same counts and figures. Differences: (1) the first version broke on the older span, because the invented noon
  rate has no dates before 2022; the older span now takes its clock from section 2 and not from the noon check. (2) the first
  version cut the bill rate's year mean at the span's end; it now takes the calendar year. (3) left: the quant's series rounds
  each year's bill rate to two decimals (0.001 in a ratio at most). (4) the quant's test puts an invented older span into
  "2015 to the end"; this program reads the real one, so that line differs by construction.
- The trials also computed 2000 to 2014 (open years, needed for P2 and P4): 849 / 1,950 days, extra 5.496 (1.327), ratio 1.36.

Choices where the plan is open: a minute of the ticks agrees only if close and low are both within 0.1; "sum of its middle gaps"
is the sum over the three seasons; a jump is tested from bar to next bar whatever the gap; idle money "on payment days" means
on days with a trade; the year's bill mean is the calendar year's.

## Tick files after the load (2027-01-01T14:09:02Z, load closed: complete)

| file | SHA-256 |
|---|---|
| USDJPY_T_202302.zip | 0fe1a6da2044ca60bed4a94f9c92f96bd59abb21d130597feb70918d645b14d1 |
| USDJPY_T_202303.zip | 8380bcfd2253c6cc664f49566fe3ae4c1a090f25833394f48e44cc5c496057ad |
| USDJPY_T_202304.zip | 8ae9381641c0acd1eb0d2ce81a47d2f97fbe9276eec70329c0cbb72c965c013b |
| USDJPY_T_202305.zip | ea9dfb81fbbeccc8d802f12c512a2a00a09dac9679fa738dc1a10e7078da407a |
| USDJPY_T_202306.zip | 7adcccc243ac12adcef673dd2dedf7e99b5a754748c591c9ada0f65fc9d225b7 |
| USDJPY_T_202307.zip | 3dce984d01d51dfbdeb854e27be4e617b0de561c4d662bc931ac3b35af075dee |
| USDJPY_T_202410.zip | bafc83858a9e4294f37930c48279a21c232f9197cde80345e23d528a7e67f7ae |

## After the read

Ours ran once (`read.txt`), then this program unchanged, same SHA-256 (`reader.txt`). Same way (the branch), same counts
(273 payment days, 601 others), same word (WEAKER), same three lines. Daily series: correlation 0.9999998, 273 trades each.
Causes of the differences (none changes a line, the word or P2 to P5):

- 355 doubled minutes in the pinned files, 104 with unequal close or low. The quant's program keeps the first copy, this one the
  last: turned-back jumps 2 against 1 (none at 2:59 or 9:54); 24 July 2026 (payment day) moves 5.55 against 5.80; the lowest bid
  of the night of 4 August 2026 differs.
- "2015 to October 2026": the quant's joined series lacks the weekdays 31 December 2021 and 3 January 2022 (gain 1.61 against 1.60).
- Bill rates by year are rounded to two decimals in the quant's series.

To name these causes, scripts in the reader's scratch folder read the same files once more (time stamps of doubled minutes and
jumps, the raw lines of 2 May 2024 and 28 July 2023, the two daily series, the two causes of the 1.61). No other hour, pair,
weekday, filter or span was computed.
