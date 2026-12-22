"""The three run scripts, end to end, on a throw-away store and project root: synthetic funds
(SYN names), a copy of the pre-registration with those names, one fund that dies in a January."""

import re
from pathlib import Path

import pandas as pd
import pytest
from bench import guard, prereg, registry, tier

from tests_muni_cef_january import (
    data,
    run_dev,
    run_locked,
    run_replication,
    runner,
    windows,
)
from tests_muni_cef_january.tests import toy

REAL = runner.ROOT / "docs" / "research" / "next-level"
PRIMARY = [f"SYNP{i:02d}" for i in range(9)]
STATE = [f"SYNS{i}" for i in range(4)]


def _own_rows(name: str) -> int:
    """Rows of this candidate in a real shared file (other teams write to it at any time)."""
    path = REAL / name
    return path.read_text().count(runner.CANDIDATE) if path.exists() else 0


def _write_prereg() -> str:
    """The frozen file with synthetic names, frozen in the temporary root; returns its hash."""
    text = (REAL / "prereg" / "muni_cef_january.md").read_text()
    text = re.sub(r"^universe: .*$", f"universe: [{', '.join(PRIMARY)}]", text, flags=re.M)
    text = re.sub(r"^benchmark: MUB$", f"benchmark: {toy.HEDGE}", text, flags=re.M)
    text = re.sub(r'data/store/daily: BHV[^"]*"', f'data/store/daily: {", ".join(STATE)}"', text)
    prereg.path_of(runner.CANDIDATE).write_text(text)
    pre = prereg.load(runner.CANDIDATE)
    with registry.locked_csv(prereg.frozen_path(), prereg.FROZEN_HEADER) as table:
        table.append([{"id": pre.id, "sha256": pre.sha256, "terms_sha256": pre.terms_sha256,
                       "commit": "test", "time": registry.utc_now(), "amendment": ""}])
    return pre.sha256


def _store(folder: Path) -> Path:
    days = toy.sessions("2000-01-03", "2026-12-11")
    funds = {}
    for i, name in enumerate(PRIMARY + STATE):
        start = {"SYNP05": "2012-08-01", "SYNP06": "2021-02-24", "SYNS2": "2010-06-01",
                 "SYNS3": "2010-06-01"}.get(name, "2000-01-03")   # two state funds until 2011
        price = 6.0 if name == "SYNP03" else 12.0
        traded = 20_000.0 if name == "SYNP04" else 90_000.0
        funds[name] = toy.fake_fund(days[days >= start], seed=i, price=price, shares=traded)
    funds["SYNP07"] = funds["SYNP07"].loc[:"2012-01-12"]          # dies inside a window
    funds[toy.HEDGE] = toy.fake_fund(days[days >= "2007-09-10"], seed=50, price=100.0,
                                     shares=1e6, paid=0.0025)
    return toy.write_store(folder, days, funds)


def test_the_three_runs(tmp_path):
    assert str(registry.root()).startswith(str(tmp_path))
    before = {f: _own_rows(f) for f in ("registry.csv", "locked_reads.csv")}
    frozen = _write_prereg()
    store = _store(tmp_path / "store")
    pre = prereg.load(runner.CANDIDATE)
    folder = runner.results_dir(pre)
    assert str(folder).startswith(str(tmp_path))

    # ---- development
    assert run_dev.main(["--store", str(store)]) == 0
    dev = runner.read_json(folder / "dev.json")
    assert dev["paths"]["grid_average"]["january"]["n_windows"] == 12
    assert [f["status"] for f in dev["overlay"]["flags"]].count("not_in_panel") > 0
    assert dev["diagnostics"]["skipped_orders_empty"] is True
    assert len(dev["cells"]) == 8
    assert dev["diagnostics"]["delistings"] and dev["series_ending_inside_panel"] == ["SYNP07"]
    assert set(dev["robustness"]["delisting_0"]) == {"grid_average", "hedged", "last_session"}
    assert dev["paths"]["grid_average"]["january"]["outside_log"] == pytest.approx(0, abs=1e-9)
    assert set(dev["whole_shares"]) == {"30000", "100000"}
    assert dev["whole_shares"]["100000"]["comparison"]["correlation"] > 0.99
    assert dev["falsifier_1"]["n"] == 12 and "vs_" + toy.HEDGE in dev["alpha"]
    rows = registry.read()
    assert list(rows.purpose.value_counts().sort_index().items()) == [
        ("dev", 10), ("robustness", 8)]
    assert set(rows.team) == {"T1"} and set(rows.hypothesis_id) == {"H1"}

    # ---- locked: once, and only with the frozen hash
    args = ["--reader", "reader", "--store", str(store)]
    with pytest.raises(SystemExit):
        run_locked.main([*args, "--hash", "0" * 64])
    assert prereg.locked_reads() == []
    assert run_locked.main([*args, "--hash", frozen]) == 0
    locked = runner.read_json(folder / "locked.json")
    assert locked["paths"]["hedged"]["january"]["n_windows"] == 7
    assert locked["diagnostics"]["eval_start"] == "2019-07-01"
    with pytest.raises(guard.GuardError, match="read once"):
        run_locked.main([*args, "--hash", frozen])

    # ---- replication: both sets, once
    assert run_replication.main([*args, "--hash", frozen]) == 0
    state = runner.read_json(folder / "replication_single_state_funds.json")
    early = runner.read_json(folder / "replication_national_funds_before_mub.json")
    # C9: two funds only in January 2008 to 2011; the store starts 2000, so no 2001 base price
    assert [j["january"] for j in state["januaries"] if not j["counts"]] == [2008, 2009, 2010,
                                                                            2011]
    assert state["paths"]["hedged"]["january"]["n_windows"] == 15 and "falsifier_3" in state
    assert set(state["paths"]["grid_average"]["january"]["returns"]) == {
        str(y) for y in range(2012, 2027)}
    daily = pd.read_csv(folder / "replication_single_state_funds_daily.csv",
                        parse_dates=["date"])
    idle = daily[(daily["path"] == "grid_average") & (daily["date"] < "2011-12-01")]
    assert (idle["excess"] == 0).all() and (idle["exposure"] == 0).all()
    assert [j["january"] for j in early["januaries"] if not j["counts"]] == [2001]
    assert early["paths"]["grid_average"]["january"]["n_windows"] == 6
    assert len(early["cells"]) == 4 and "hedged" not in early["paths"]
    with pytest.raises(guard.GuardError, match="read once"):
        run_replication.main([*args, "--hash", frozen])

    _tier_check_from_saved_files(pre, store, folder)
    assert {f: _own_rows(f) for f in before} == before


def _tier_check_from_saved_files(pre, store, folder):
    """The saved paths are all the later tier check needs beside a rerun of the development
    grid: no second read."""
    sources = data.default_sources(store)
    panel = guard.dev_panel(pre.id, data.fetcher(sources, list(pre.universe), toy.HEDGE))
    grid = runner.run_cells(panel, pre, pre.grid, "dev", runner.DELISTING)
    head = runner.headline_of(grid)
    saved = runner.load_headline(folder, "dev")
    pd.testing.assert_series_equal(saved.daily["excess"], head.daily["excess"],
                                   check_names=False, check_freq=False, check_index_type=False)
    spy = panel.extra["spy"].pct_change().loc[head.daily.index]
    hedge = panel.prices[toy.HEDGE].pct_change().loc[head.daily.index]
    sets = {name: runner.load_headline(folder, f"replication_{name}")
            for name in ("single_state_funds", "national_funds_before_mub")}
    inputs = tier.from_results(
        pre, head, grid, benchmark=hedge, prior_confirmed=None, tradable_declared=None,
        base=spy - head.daily["rf"], locked=runner.load_headline(folder, "locked"),
        replications=sets, windows=windows.january_labels(head.daily.index),
        conditions={name: True for name in pre.conditions})
    verdict = tier.check(inputs)
    assert verdict["criteria"][5]["passed"] is not None
    assert verdict["criteria"][6]["passed"] is not None
