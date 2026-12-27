# macro_vintages: first-printed unemployment outside the US

Store: `data/store/ext/macro_vintages/`. Build: `scripts/research/search/portfolio/vint_data.py` (reader for the old Excel format:
`vint_xls.py`). Retrieved 2026-12-26. Status: **limits** (quarterly, ends in 1998, many rates not seasonally adjusted).

## Sources and terms

| Source | State |
|---|---|
| Dallas Fed, Real-Time Historical Database for the OECD ([page](https://www.dallasfed.org/research/international/oecd)) | used: 18 Excel files, 7 MB |
| OECD, Original Release Data and Revisions Database (monthly issues from 1999) | **blocked: the terms page (oecd.org/en/about/terms-conditions.html) refused automated reading (403), so the terms could not be read. Nothing was fetched and no other way was tried** |

Dallas Fed [terms](https://www.dallasfed.org/fed/disclaimer): "Reproduction of the Bank's information, data, or materials contained herein may be made
without limitation as to quantity, provided it is not distributed for the purpose of private gain and is appropriately credited to the Bank." Third party
materials are excepted; the Bank compiled these files from the OECD's printed Main Economic Indicators. The terms do not mention automated access; `robots.txt` closes only
`/api/`, `/Search`, `/forms/`. That was read as permission for a slow, one-time fetch. Credit the Bank; do not redistribute.

## What it holds

One file per country: rows are quarters, columns are vintages (February, May, August, November issues), February 1962 to November 1998.
The clean table has `country, quarter, vintage, available, value`.

- **First print:** the value in the first vintage that shows the quarter.
- **Release date:** only the issue's month is known. A value counts from the last day of the **following** month (November issue: 31 December), so typically three months
  after the quarter's end. The US rate is known about five days after the month's end.
- Quarters that were already history in the first vintage on file carry that vintage's date (too late, never too early).

| Country | Issues from | First quarter | Quarters unbroken from | Printed rate |
|---|---|---|---|---|
| Australia | 1974-05 | 1971 | 1971 Q3 | adjusted at first, original from 1982 |
| Austria | 1962-05 | 1958 | 1971 Q3 | not stated; strongly seasonal |
| Belgium | 1962-05 | 1956 | 1975 | insured workers, then labour force (1992); adjusted from 1993 |
| Britain | 1962-05 | 1956 | 1977 | original at first, adjusted from 1974 |
| Canada | 1962-05 | 1956 | 1956 | original |
| France | 1985-11 | 1983 | 1983 | adjusted |
| Germany | 1962-05 | 1956 | 1971 Q3 | original (stated from 1982) |
| Italy | 1974-05 | 1971 | 1971 Q3 | original from 1983 |
| Japan | 1974-05 | 1971 | 1971 Q3 | adjusted; marked original from 1991 |
| Mexico | 1994-11 | 1992 | 1992 | original |
| Netherlands | 1981-08 | 1979 | 1979 | not stated |
| New Zealand | 1992-11 | 1990 | 1990 | original |
| Norway | 1962-05 | 1956 | 1972 | original at first |
| South Korea | 1997-05 | 1995 | 1995 | original |
| Spain | 1975-02 | 1972 | 1972 | adjusted at first, original from 1990 |
| Sweden | 1962-05 | 1956 | 1980 Q3 | not stated |
| Switzerland | 1983-02 | 1980 | 1980 | **thousands of persons to August 1987**, percent after |
| Turkey | 1983-02 | 1980 | never (14 issues missing, 21 quarters without a value) | early values are **not percentages** |

Not in the source: Hong Kong, China, Brazil, Taiwan, India, Singapore, Indonesia, Malaysia, Israel.

## Checks

- No quarter appears in an issue older than itself. The next issue changed 0% to 34% of first prints (France most), rarely by 0.5 points or more.
- The Excel reader is own code: values lie in plausible ranges except the two unit problems above. Japan's gate was rebuilt with separate code: identical on every day.

## Known gaps

- The issues of about 1963 to 1973 are missing for Austria, Germany, Norway, Sweden and Britain; Belgium has further holes. **Nothing after November 1998.**
- Definitions change inside series, so neighbouring first prints can jump (Netherlands early 1989: 7.5 points; Belgium late 1991: 4.5).
- With unadjusted rates, "newest above the mean of the last year" follows the season: in Austria it is true after every first-quarter print and never after the second or third.

## Do not use for

Anything after 1998; month-by-month timing; comparing levels between countries; a rule on unadjusted rates without a seasonal treatment that uses past data only.
