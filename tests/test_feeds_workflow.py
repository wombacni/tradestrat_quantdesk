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
    assert doc["jobs"]["deploy"]["if"] == "needs.build.outputs.noop != 'true'"
    text = WF.read_text()
    assert "set -x" not in text and "printenv" not in text and "env |" not in text
    assert doc["concurrency"] == {"group": "pages", "cancel-in-progress": False}
    smoke = yaml.safe_load(Path(".github/workflows/data-smoke.yml").read_text())
    assert smoke["concurrency"]["group"] == "data-smoke" and list(smoke[True]) == ["workflow_dispatch"]
