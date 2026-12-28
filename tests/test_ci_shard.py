"""The checks on GitHub run in parts: together they are all tests, and none may be skipped over."""

import importlib.util
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ci_shard", ROOT / "scripts/ci_shard.py")
shard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shard)
CI = yaml.safe_load((ROOT / ".github/workflows/ci.yml").read_text())


@pytest.mark.parametrize(("job", "folder"), [("unit", "tests"),
                                             ("bench", "scripts/nl/bench/tests")])
def test_the_parts_together_are_all_files_once(job, folder):
    names = CI["jobs"][job]["strategy"]["matrix"]["part"]
    n = len(names)
    assert names == [f"{i}/{n}" for i in range(1, n + 1)]
    assert f'ci_shard.py {folder} "${{{{ matrix.part }}}}"' in str(CI["jobs"][job]["steps"])
    files = [f for p in shard.parts(folder, n) for f in p]
    assert all(shard.parts(folder, n)) and len(files) == len(set(files))
    assert set(files) == {p.relative_to(ROOT).as_posix()
                          for p in (ROOT / folder).rglob("*.py")
                          if p.name.startswith("test_") or p.name.endswith("_test.py")}


def test_the_last_job_waits_for_every_other_and_needs_them_green():
    jobs = CI["jobs"]
    assert set(jobs["test"]["needs"]) == set(jobs) - {"test"}
    assert jobs["test"]["if"] == "always()" and '== "success" ]] || exit 1' in str(jobs["test"])
    text = str(CI)
    for step in ("ruff check .", "quantdesk.pipeline --source synthetic", "check_paper_change.py"):
        assert step in text
    assert "continue-on-error" not in text


def test_a_new_file_joins_a_part_by_itself(tmp_path):
    for name in ("test_a.py", "test_radar.py", "sub/test_b.py", "conftest.py"):
        (tmp_path / "t" / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / "t" / name).write_text("")
    got = shard.parts("t", 2, tmp_path)
    assert sorted(f for p in got for f in p) == [
        "t/sub/test_b.py", "t/test_a.py", "t/test_radar.py"]
