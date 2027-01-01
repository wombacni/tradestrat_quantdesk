"""The judgement of cross_asset-r11 on made-up records: finds a strong link, invents none."""
import numpy as np
import pandas as pd
from r11_judge import chance, score, shuffled_order

FAMILY = np.repeat(np.arange(12), 5)


def test_strong_link_found_and_none_invented():
    rng = np.random.default_rng(3)
    merit = rng.normal(size=60)
    real, place = chance(merit, merit + 0.5 * rng.normal(size=60), FAMILY, rng, 300)
    assert real > 0.7 and place > 99
    places = [chance(rng.normal(size=60), rng.normal(size=60), FAMILY, rng, 100)[1]
              for _ in range(40)]
    assert 30 < np.mean(places) < 70


def test_shuffle_keeps_every_row_once():
    order = shuffled_order(FAMILY, np.random.default_rng(1))
    assert sorted(order) == list(range(60))


def test_score_signs_and_missing():
    table = pd.DataFrame({"cost": [0.1, 0.5, np.nan, 2.0], "wall": [2, 1, 1, 0]})
    s = score(table, {"cost": -1, "wall": 1})
    assert s[0] == max(s) and s[3] == min(s) and not np.isnan(s).any()
