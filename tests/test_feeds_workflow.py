from pathlib import Path

import yaml

WF = Path(".github/workflows/pages.yml")
DATA_SECRETS = ("TWELVEDATA_API_KEY", "FINNHUB_API_KEY", "FRED_API_KEY", "STOOQ_API_KEY")


def load():
    return yaml.safe_load(WF.read_text())


def test_crons_and_close_run_string():
    doc = load()
    crons = [s["cron"] for s in doc[True]["schedule"]]       # PyYAML reads `on:` as True
    assert crons == ["7,37 6-21 * * 1-5", "30 22 * * 1-5"]
    text = WF.read_text()
    assert "github.event.schedule == '30 22 * * 1-5'" in text      # CLOSE_RUN matches the cron
    assert "github.event.schedule == '7,37 6-21 * * 1-5'" in text
    inputs = doc[True]["workflow_dispatch"]["inputs"]
    assert inputs["refresh"]["default"] is False                    # dispatch spends nothing by default
    assert inputs["close"]["default"] is False and "inputs.close == 'true'" in text


def test_data_secrets_on_exactly_one_step():
    steps = load()["jobs"]["build"]["steps"]
    with_secret = [s for s in steps if any(k in str(s.get("env", {})) for k in DATA_SECRETS)]
    assert [s["name"] for s in with_secret] == ["Fetch market data"]
    # nothing else (run scripts, other jobs) references them
    for k in DATA_SECRETS:
        assert WF.read_text().count(f"secrets.{k}") <= 1
    for name, job in load()["jobs"].items():
        if name != "build":
            assert not any(k in str(job) for k in DATA_SECRETS)


def test_timeout_noop_and_no_trace():
    doc = load()
    assert doc["jobs"]["build"]["timeout-minutes"] == 20
    assert doc["jobs"]["deploy"]["if"] == "needs.build.outputs.noop != 'true' && vars.PUBLIC_SITE != 'off'"
    text = WF.read_text()
    assert "set -x" not in text and "printenv" not in text and "env |" not in text
    assert doc["concurrency"] == {"group": "pages", "cancel-in-progress": False}
    smoke = yaml.safe_load(Path(".github/workflows/data-smoke.yml").read_text())
    assert smoke["concurrency"]["group"] == "data-smoke" and list(smoke[True]) == ["workflow_dispatch"]


def test_sector_radar_step():
    steps = load()["jobs"]["build"]["steps"]
    names = [s.get("name") for s in steps]
    i = names.index("Build sector radar")
    step = steps[i]
    # after the fetch (which restores and prepares the cache), before the snapshot is saved
    assert names.index("Fetch market data") < i < names.index("Save market cache")
    assert names.index("Restore market cache") < i < names.index(
        "Build market overview and strategies")
    assert step["continue-on-error"] is True and step["timeout-minutes"] == 4
    assert step["if"] == "steps.fetch.outputs.noop != 'true'"
    assert "secrets." not in str(step)
    run = step["run"]
    assert "python -m quantdesk.radar build --cache history/market_cache/radar $FLAG" in run
    assert 'FLAG="--if-missing"' in run and '"$MODE" == "close" ]]; then FLAG=""' in run
    assert step["env"] == {"MODE": "${{ steps.mode.outputs.mode }}"}
    # the snapshot takes every file of the cache folder, the radar included
    save = steps[names.index("Save market cache")]
    assert save["working-directory"] == "history/market_cache" and "git add -A" in save["run"]
    assert steps[names.index("Restore market cache")]["with"]["path"] == "history/market_cache"


def test_radar_cache_survives_the_snapshot(tmp_path):
    """The orphan snapshot of the save step keeps the radar and drops half-written folders."""
    import shutil
    import subprocess

    from quantdesk import radar

    if not shutil.which("git"):
        return
    cache = tmp_path / "market_cache"
    cfg = radar.load_config()
    radar.build(cache / "radar", cfg, source="synthetic", now="2026-12-18T22:00:00Z")
    (cache / "radar" / ".tmp-half").mkdir()
    (cache / "radar" / ".tmp-half" / "index.json").write_text("{}")

    def git(*args):
        return subprocess.run(["git", "-C", str(cache), "-c", "user.name=t", "-c",
                               "user.email=t@t", *args], check=True, capture_output=True,
                              text=True).stdout

    git("init", "-q")
    git("checkout", "-q", "--orphan", "snapshot")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    files = git("ls-files").split()
    assert "radar/current/index.json" in files and "radar/current/XLK.json" in files
    assert not [f for f in files if ".tmp-" in f]
