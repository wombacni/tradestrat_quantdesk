"""The research center (docs/research/center): its state is well formed, its roles exist, and the
desk tool (scripts/research_center.py) starts, searches and warns as the handbook says."""

import importlib.util
import re
import shutil
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/research_center.py"
spec = importlib.util.spec_from_file_location("research_center", SCRIPT)
rc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rc)

ROLES = ("lead", "scout", "quant", "skeptic", "data", "checker")


def front_matter(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---")[1])


@pytest.fixture
def desk(tmp_path):
    """A copy of what the tool reads, so that a test never touches the real state."""
    shutil.copytree(ROOT / rc.CENTER, tmp_path / rc.CENTER)
    for page in (rc.KB, *rc.SEARCH_PAGES):
        (tmp_path / page).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / page, tmp_path / page)
    state = rc.load_state(tmp_path)
    state.update(rounds=[], parallel=2, queue=["momentum", "masters", "crypto"])
    rc.save_state(state, tmp_path)
    for kind in ("ideas", "data_requests"):
        for p in (tmp_path / rc.CENTER / kind).glob("*.yaml"):
            p.unlink()
    for p in (tmp_path / rc.CENTER / "departments").glob("*/rounds/*.md"):
        p.unlink()                                  # pages of real rounds
    return tmp_path


def test_the_committed_state_is_well_formed():
    assert rc.problems() == []


def test_every_role_and_the_command_exist():
    for role in ROLES:
        meta = front_matter(ROOT / f".claude/agents/rc-{role}.md")
        assert meta["name"] == f"rc-{role}" and meta["description"]
        assert meta["model"] in ("opus", "sonnet")
        # only the lead has a team: members that start agents would break the owner's ceiling
        assert ("Agent" in meta["tools"]) == (role == "lead")
    command = front_matter(ROOT / ".claude/skills/research-center/SKILL.md")
    assert command["name"] == "research-center"


def test_the_commands_named_in_the_instructions_exist():
    pages = [*(ROOT / ".claude/agents").glob("rc-*.md"), ROOT / rc.CENTER / "README.md",
             ROOT / ".claude/skills/research-center/SKILL.md"]
    named = {c for p in pages for c in re.findall(r"research_center\.py`? (\w+)", p.read_text())}
    known = set(re.findall(r"\$P (\w+)", rc.__doc__))
    assert named <= known, named - known


def test_a_closed_round_lets_the_next_department_start(desk, capsys):
    state = rc.load_state(desk)
    assert rc.startable(state) == ["momentum", "masters"]
    for d in rc.startable(state):
        assert rc.main(["start", d], desk) == 0
    assert rc.startable(rc.load_state(desk)) == []
    assert rc.main(["start", "momentum"], desk) == 2          # its round is still open
    rc.main(["close", "momentum-r01", "useful_negative", "a clean no"], desk)
    state = rc.load_state(desk)
    assert rc.startable(state) == ["crypto"]                  # fewest rounds first
    rc.main(["start", "crypto"], desk)
    rc.main(["close", "crypto-r01", "promising", "go on"], desk)
    assert rc.startable(rc.load_state(desk)) == ["momentum"]
    capsys.readouterr()


def test_faults_of_the_cards_are_reported(desk):
    folder = desk / rc.CENTER / "ideas"
    card = dict.fromkeys(rc.IDEA_FIELDS, "x") | {
        "id": "mo_x", "status": "tested", "decision": "yes"}
    (folder / "mo_x.yaml").write_text(yaml.safe_dump(card))
    assert ["not on the site" in p for p in rc.problems(desk)] == [True]
    (folder / "mo_x.yaml").write_text(yaml.safe_dump(card | {"kb": "best_stock"}))
    assert rc.problems(desk) == []
    (folder / "mo_x.yaml").write_text(yaml.safe_dump(card | {"status": "approved", "decision": "",
                                                             "who_pays": ""}))
    assert len(rc.problems(desk)) == 2
    rc.main(["start", "momentum"], desk)
    rc.main(["close", "momentum-r01", "repeat", "known"], desk)
    assert any("round page" in p for p in rc.problems(desk))


def test_the_search_sees_tests_the_strategy_search_and_rejected_cards(desk):
    assert any(r[2] == "best_stock" for r in rc.search(["best", "S&P", "stock"], desk))
    assert any(r[1] == "catalogue" for r in rc.search(["unemployment", "filter"], desk))
    assert any(r[1] == "untested" for r in rc.search(["CFTC", "positions"], desk))
    card = dict.fromkeys(rc.IDEA_FIELDS, "x") | {
        "id": "mo_zebra", "title": "Zebra effect", "status": "rejected", "decision": "no payer"}
    (desk / rc.CENTER / "ideas/mo_zebra.yaml").write_text(yaml.safe_dump(card))
    (hit,) = rc.search(["zebra"], desk)
    assert hit[1:3] == ("center idea", "mo_zebra") and "no payer" in hit[4]


def reading(minute, percent, weekly=None, resets="2027-01-04T15:00:00+00:00"):
    return {"at": f"2027-01-04T{10 + minute // 60:02d}:{minute % 60:02d}:00+00:00",
            "percent": percent, "resets": resets, "weekly": weekly}


def test_the_forecast_says_when_to_save():
    assert rc.forecast([reading(0, 20)])["rate"] is None      # one reading has no speed
    calm = rc.forecast([reading(0, 20), reading(10, 22)])
    assert calm["rate"] == pytest.approx(0.2) and not calm["cut"] and not calm["save"]
    fast = rc.forecast([reading(0, 20), reading(10, 35)])
    assert fast["cut"] and fast["to_full"] == pytest.approx(43.3, abs=0.1) and not fast["save"]
    assert rc.forecast([reading(0, 40), reading(10, 60), reading(20, 80)])["save"]
    assert rc.forecast([reading(0, 93)])["save"] and rc.forecast([reading(0, 5, weekly=98)])["save"]
    # nearly full but the reset comes first: nothing is cut off
    assert not rc.forecast([reading(270, 80), reading(290, 85)])["save"]


def test_the_window_before_the_reset_does_not_count():
    old = reading(0, 90, resets="2027-01-04T10:05:00+00:00")
    assert rc.forecast([old, reading(10, 2), reading(20, 4)])["rate"] == pytest.approx(0.2)


def test_the_signal_reaches_every_agent(desk, capsys):
    rc.main(["beat", "momentum/quant", "running"], desk)
    assert capsys.readouterr().out.strip() == "go"
    rc.main(["signal", "save"], desk)
    capsys.readouterr()
    rc.main(["beat", "momentum/quant", "next step"], desk)
    assert capsys.readouterr().out.startswith("SAVE")
    rc.main(["status"], desk)
    out = capsys.readouterr().out
    assert "signal: save" in out and out.count("momentum/quant") == 1


def test_a_download_needs_room_for_two_copies(desk, monkeypatch):
    monkeypatch.setattr(rc.shutil, "disk_usage", lambda p: type("U", (), {"free": 50e9})())
    assert rc.disk(10, desk)["ok"] and not rc.disk(11, desk)["ok"]
    assert rc.main(["disk", "11"], desk) == 1


def test_only_so_many_heavy_runs_at_once(desk, monkeypatch):
    monkeypatch.setattr(rc, "COMPUTE_SLOTS", 1)
    waits = []

    def slept(_):
        waits.append(1)
        raise TimeoutError

    monkeypatch.setattr(rc.time, "sleep", slept)
    with rc.compute_slot(desk) as slot:
        assert slot == 0
        with pytest.raises(TimeoutError), rc.compute_slot(desk):
            pass
    with rc.compute_slot(desk):
        assert waits == [1]
