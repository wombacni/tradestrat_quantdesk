"""events_flow-r11: do bid bars of unknown origin show the Tokyo fixing as traded prices did?

Yardstick: Ito and Yamada 2016, figure 6: 1.8 hundredths of a per cent over all days, 1999 to 2013.
All Japanese working days together; no split by kind of day.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import bars, price_at
from r11_calendar import calendar

s = bars("USDJPY", 2000, 2013)
days = calendar(2000, 2013).index
days = days[days > s.index[0]]
at = {c: price_at(s, days + pd.Timedelta(c + ":00"), "2min") for c in ("09:50", "09:55", "10:00")}
both = 1e4 * (np.log(at["09:55"] / at["09:50"]) - np.log(at["10:00"] / at["09:55"]))
both = pd.Series(both, index=days)
have = both.dropna()
low, high = have.quantile([0.01, 0.99])
cut = have[(have >= low) & (have <= high)]
print(
    f"days {len(days)}, with all three prices {len(have)}; "
    f"cut mean {cut.mean():.2f}, error {cut.std() / len(cut) ** 0.5:.2f}; uncut {have.mean():.2f}"
)
for shift in (-60, -30, 30, 60):
    at = [
        price_at(s, days + pd.Timedelta("09:55:00") + pd.Timedelta(minutes=shift + k), "2min")
        for k in (-5, 0, 5)
    ]
    x = pd.Series(1e4 * (np.log(at[1] / at[0]) - np.log(at[2] / at[1]))).dropna()
    x = x[(x >= x.quantile(0.01)) & (x <= x.quantile(0.99))]
    print(f"   same sum {shift:+d} minutes: {x.mean():.2f}")
