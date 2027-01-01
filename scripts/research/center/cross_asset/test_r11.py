"""Tests of cross_asset-r11 on made-up records: hiding, forms of t, joined rows, the table."""

import csv
import datetime as dt
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r11_hide as hide  # noqa: E402
import r11_judge as judge  # noqa: E402
import r11_traits as traits  # noqa: E402

END = dt.date(2018, 12, 31)
TABLE = hide.ROOT / "docs/research/center/departments/cross_asset/notes/cross_asset-r11_table.csv"


def test_hide_drops_later_keys_and_years():
    record = {
        "alpha_t": 1.2,
        "holdout": {"alpha_t": 9.9},
        "verdict_text": "held",
        "out_of_sample": "x",
        "years": [{"year": 2018, "strategy": 0.1}, {"year": 2019, "strategy": 0.7}],
        "by_year": {"2018": 0.1, "2020": 0.5},
        "upper_bound": {"holdout": 3},
    }
    assert hide.clean(record, END) == {
        "alpha_t": 1.2,
        "years": [{"year": 2018, "strategy": 0.1}],
        "by_year": {"2018": 0.1},
    }


def test_hide_cuts_sentences_and_columns():
    table = "| a | dev | locked |\n|---|---|---|\n| t | 1.5 | 9.9 |"
    text = "It made 5% to 2018. In the holdout it made 7%. From 2019 it lost.\n\n" + table
    kept = hide.cut_text(text, END)
    assert "5%" in kept and "1.5" in kept
    assert "7%" not in kept and "lost" not in kept and "9.9" not in kept
    assert hide.names_later("alpha 2017-26", END) and not hide.names_later("alpha 2008-16", END)


def test_hide_result_page_keeps_first_years_only():
    table = "| | Development | Locked |\n|---|---|---|\n| Alpha | 1.1 | 9.9 |"
    page = table + "\n\nIn development it rose. It fell afterwards."
    kept = hide.cut_result(page, END)
    assert "1.1" in kept and "9.9" not in kept and "rose" not in kept and "fell" not in kept


def test_plan_keeps_own_words_and_cuts_other_rules():
    plan = (
        "The payer is the late buyer. `coin_neutral` made -0.27 in 2025. It failed there. "
        "A public rerun made 0.75 from 2023. Prior 0.45."
    )
    kept = hide.cut_plan(plan, "crypto_trend", END)
    assert "late buyer" in kept and "0.45" in kept
    assert "-0.27" not in kept and "0.75" not in kept and "public rerun" in kept


def test_knowledge_base_reason_stays_out():
    assert not {"title", "idea", "reason", "idea_source"} & set(hide.SAFE_KB)


def test_t_from_ratio_and_range():
    assert traits.t_from_ratio(0.5, 16) == pytest.approx(2.0)
    assert traits.t_from_range(0.12, -0.36, 0.58) == pytest.approx(0.12 / 0.235)


def test_share_of_cost():
    assert traits.share_of_cost(0.5, 0.1) == pytest.approx(0.2)
    assert traits.share_of_cost(-0.1, 0.1) == 2.0
    assert traits.share_of_cost(0.01, 1.0) == 2.0
    assert traits.cost_step(
        {"point": 0.5, "double_cost": 0.4, "metric": "sharpe"}, {}, []
    ) == pytest.approx((0.6, 0.1))


def test_joined_mean_and_common_class():
    base = dict.fromkeys(traits.FIGURES + traits.CLASSES, None) | dict.fromkeys(traits.CLASSES, "0")
    parts = [
        base | {"t_first": 1.0, "wall": "1"},
        base | {"t_first": 2.0, "wall": "0"},
        base | {"wall": "0"},
    ]
    out, apart = traits.joined(parts)
    assert out["t_first"] == pytest.approx(1.5) and out["wall"] == "0" and out["best_year"] is None
    assert apart == ["wall 1/0/0"]


def test_table_has_what_the_judge_needs():
    rows = list(csv.DictReader(TABLE.open()))
    need = {"row", "family", "market", "t_later"} | {c for v in judge.SCORES.values() for c in v}
    assert need <= set(rows[0])
    assert len(rows) == 59 and all(r["t_later"] for r in rows)
