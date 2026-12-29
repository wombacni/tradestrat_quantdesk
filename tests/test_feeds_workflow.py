from pathlib import Path

import yaml

WF = Path(".github/workflows/pages.yml")
DATA_SECRETS = ("TWELVEDATA_API_KEY", "FINNHUB_API_KEY", "FRED_API_KEY", "STOOQ_API_KEY")


def load():
    return yaml.safe_load(WF.read_text())


def test_crons_and_close_run_string():
    doc = load()
    crons = [s["cron"] for s in doc[True]["schedule"]]       # PyYAML reads `on:` as True
    assert crons == ["30 22 * * 1-5"]                        # the rest: market-data.yml
    text = WF.read_text()
    assert "github.event.schedule == '30 22 * * 1-5'" in text      # CLOSE_RUN matches the cron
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


def test_market_data_come_from_a_workflow_that_blocks_no_build():
    doc = yaml.safe_load(Path(".github/workflows/market-data.yml").read_text())
    assert [s["cron"] for s in doc[True]["schedule"]] == ["7,37 6-21 * * 1-5"]
    assert doc["concurrency"]["group"] not in (load()["concurrency"]["group"], "market-clock")
    steps = doc["jobs"]["fetch"]["steps"]
    names = [s.get("name") for s in steps]
    with_secret = [s["name"] for s in steps if any(k in str(s) for k in DATA_SECRETS)]
    assert with_secret == ["Fetch market data"]
    fetch = steps[names.index("Fetch market data")]
    assert "quantdesk.feeds.run --mode intraday" in fetch["run"]
    # restored, fetched, saved, and only then the build, which reads the branch
    order = ["Restore market cache", "Fetch market data", "Save market cache",
             "Start the site's build"]
    assert [n for n in names if n in order] == order
    start = steps[-1]
    assert start["run"] == "bash scripts/start_build.sh" and start["if"] == "always()"
    text = Path("scripts/start_build.sh").read_text()
    assert "gh workflow run pages.yml --ref main -f coins=true" in text and "pending" in text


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
    assert save["run"] == "bash scripts/save_market_cache.sh"
    script = Path("scripts/save_market_cache.sh").read_text()
    assert "cd history/market_cache\n" in script and "git add -A" in script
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


def test_private_overlay_never_reaches_a_public_build():
    steps = load()["jobs"]["build"]["steps"]
    names = [s.get("name") for s in steps]
    gate, checkout, build = (steps[names.index(n)] for n in (
        "May the private overlay be used?", "Check out the private overlay",
        "Build market overview and strategies"))
    # the key is seen by the gate and the checkout only, never by a whole job
    text = WF.read_text()
    assert text.count("secrets.PRIVATE_DATA_KEY") == 2
    assert "PRIVATE_DATA_KEY" in str(gate["env"]) and "PRIVATE_DATA_KEY" in str(checkout["with"])
    assert not any("env" in job for job in load()["jobs"].values()) and "env" not in load()
    # refused unless the site is private: at the gate, at the checkout and at the build
    assert checkout["if"] == "steps.private.outputs.on == 'true' && vars.PUBLIC_SITE == 'off'"
    assert checkout["with"]["path"] == "private_data"
    assert checkout["with"]["persist-credentials"] is False
    assert build["env"]["QUANTDESK_PRIVATE"].startswith(
        "${{ vars.PUBLIC_SITE == 'off' && steps.overlay.outcome == 'success' && ")
    assert [s["name"] for s in steps if "QUANTDESK_PRIVATE" in str(s)] == [build["name"]]
    # the public copy goes out only when the variable is NOT off
    for s in steps:
        if "pages" in str(s.get("uses")):
            assert "vars.PUBLIC_SITE != 'off'" in s["if"]
    # nothing that commits or pushes can pick the folder up
    assert "/private_data/" in Path(".gitignore").read_text().splitlines()
    for s in steps:
        for line in str(s.get("run", "")).splitlines():
            if "git add" in line and s.get("working-directory") != "history/market_cache":
                assert line.strip() == "git add history/ history/paper/"
    assert "private_data" not in str([s for s in steps if "cache" in str(s.get("uses"))])


def test_the_gate_of_the_private_overlay(tmp_path):
    import os
    import subprocess

    steps = load()["jobs"]["build"]["steps"]
    run = next(s for s in steps if s.get("id") == "private")["run"]
    for key, public, want in (("k", "off", "true"), ("k", "", "false"), ("k", "on", "false"),
                              ("k", "OFF", "false"), ("", "off", "false")):
        out = tmp_path / "out"
        out.write_text("")
        done = subprocess.run(["bash", "-c", run], check=True, capture_output=True, text=True,
                              env={**os.environ, "K": key, "PUBLIC_SITE": public,
                                   "GITHUB_OUTPUT": str(out)})
        assert out.read_text() == f"on={want}\n"
        assert ("::warning::" in done.stdout) == bool(key and public != "off")


def test_only_the_file_of_the_extra_depot_reaches_the_private_site():
    steps = load()["jobs"]["build"]["steps"]
    names = [s.get("name") for s in steps]
    checkout = steps[names.index("Check out the private overlay")]["with"]
    # the tables of prices never come onto the public repository's runner
    assert checkout["sparse-checkout-cone-mode"] is False
    assert checkout["sparse-checkout"].split() == [
        "/*", "!/coin_demand/*", "/coin_demand/book.json",
        "!/coin_rank/*", "/coin_rank/book.json"]
    take = steps[names.index("Take the extra depot's figures")]
    assert names.index("Check out the private overlay") < names.index(take["name"])
    assert names.index(take["name"]) < names.index("Deploy to Cloudflare Pages")
    assert "vars.PUBLIC_SITE == 'off' && steps.overlay.outcome == 'success'" in take["if"]
    assert take["continue-on-error"] is True
    assert take["env"] == {"PUBLIC_SITE": "${{ vars.PUBLIC_SITE }}"}      # the code asks again
    assert take["run"] == ("python -m quantdesk.coin_demand.publish --private private_data "
                           "--out site/data")
    # nobody else touches the folder, and no step prints it
    assert [s["name"] for s in steps if "coin_demand" in str(s)] == [
        "Check out the private overlay", "Take the extra depot's figures"]
    for s in steps:
        if "private_data" in str(s.get("run", "")):
            assert s is take


PRIVATE = Path("deploy/private/coin-demand.yml")


def test_the_private_workflow_publishes_nothing():
    text, doc = PRIVATE.read_text(), yaml.safe_load(PRIVATE.read_text())
    assert not Path(".github/workflows/coin-demand.yml").exists()        # it does not run here
    assert doc["permissions"] == {"contents": "write"} and list(doc["jobs"]) == ["pull"]
    assert doc["concurrency"]["cancel-in-progress"] is False
    steps = doc["jobs"]["pull"]["steps"]
    uses = {s["uses"].split("@")[0] for s in steps if "uses" in s}
    assert uses == {"actions/checkout", "actions/setup-python"}          # no artifact, page or cache
    for word in ("secrets.", "upload", "pages:", "id-token", "wrangler", "set -x", "printenv",
                 "cat ", "head ", "cache:"):
        assert word not in text, word
    code = next(s["with"] for s in steps if s.get("name") == "Check out the code")
    assert (code["repository"], code["ref"], code["persist-credentials"]) == (
        "wombacni/tradestrat_quantdesk", "main", False)
    # everything that costs time waits for a new day; what is kept lies in the private checkout
    first = [s.get("name") for s in steps].index("Is there a new day?")
    for s in steps[first + 1:-1]:
        assert s["if"] == "steps.look.outputs.go == 'true'"
    adds = [x.strip() for s in steps for x in str(s.get("run", "")).splitlines() if "git add" in x]
    assert adds == ["git add coin_demand"]
    keep = next(s for s in steps if s.get("name") == "Keep them here")
    assert keep["working-directory"] == "private"


def test_the_private_workflow_ends_at_once_without_a_new_day(tmp_path):
    import datetime as dt
    import os
    import subprocess

    import pytest

    if subprocess.run(["date", "-u", "-d", "2026-01-01 +1 day", "+%F"],
                      capture_output=True).returncode:
        pytest.skip("needs GNU date, as on the runner")
    steps = yaml.safe_load(PRIVATE.read_text())["jobs"]["pull"]["steps"]
    run = next(s for s in steps if s.get("id") == "look")["run"]
    days = tmp_path / "private" / "coin_demand" / "days"
    days.mkdir(parents=True)
    stub = tmp_path / "bin" / "curl"
    stub.parent.mkdir()
    today = dt.datetime.now(dt.UTC).date()
    for ago, event, there, want in ((1, "schedule", 0, "false"), (2, "schedule", 0, "true"),
                                    (2, "schedule", 1, "false"), (5, "schedule", 0, "true"),
                                    (1, "workflow_dispatch", 1, "true")):
        for f in days.iterdir():
            f.unlink()
        (days / f"{today - dt.timedelta(days=ago)}.csv").write_text("")
        stub.write_text(f"#!/bin/sh\nexit {there}\n")
        stub.chmod(0o755)
        out = tmp_path / "out"
        out.write_text("")
        subprocess.run(["bash", "-e", "-c", run], check=True, cwd=tmp_path, capture_output=True,
                       env={**os.environ, "EVENT": event, "GITHUB_OUTPUT": str(out),
                            "PATH": f"{stub.parent}:{os.environ['PATH']}"})
        assert out.read_text() == f"go={want}\n", (ago, event, there)
