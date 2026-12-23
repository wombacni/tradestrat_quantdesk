"""same_month_stocks: stocks that did well in the same calendar month of past years, alone
(rule A) and as a filter on momentum (rule B): the frozen rule, its data and its runners.

Importing the package puts the bench, the data loaders, the repository root and (last, so that
its generic module names shadow nothing) the folder of ``mom_div`` on ``sys.path``: its
``stockpanel`` and ``nyse_calendar`` are used here.
"""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _path in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_path) not in sys.path:
        sys.path.insert(0, str(_path))
if str(ROOT / "scripts" / "nl" / "tests_mom_div") not in sys.path:
    sys.path.append(str(ROOT / "scripts" / "nl" / "tests_mom_div"))
