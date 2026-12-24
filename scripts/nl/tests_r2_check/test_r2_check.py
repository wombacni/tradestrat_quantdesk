import numpy as np
import pandas as pd

from tests_r2_check import classify as c


def test_classification_and_exposure_on_made_up_data():
    day = "2020-03-09"
    assert c.classify(day, -0.47, 0.06, -0.47) == c.WRONG
    assert c.classify(day, -0.49, 0.02, 0.015) == c.RIGHT
    assert c.classify(day, -0.49, 0.02, np.nan) == c.NO_SERIES
    assert c.classify(day, -0.49, 0.02, -0.20) == c.UNCLEAR
    assert c.classify("2012-01-26", -0.5, 0.0, np.nan) == c.BEFORE

    days = pd.bdate_range("2020-03-06", periods=4)
    held = pd.Series([0.0, 0.1, 0.1, 0.0], index=days)
    weight, gap = c.on_the_day(held, days[1], adjusted=0.06, true=-0.47)
    assert weight == 0.1 and np.isclose(gap, 0.053)
    sessions, total = c.afterwards(held, pd.Series([0.5, 0.5, 0.2, 0.5], index=days), days[1])
    assert sessions == 1 and np.isclose(total, 0.02)
