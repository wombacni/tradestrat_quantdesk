"""Every workflow installs the package versions of uv.lock, never whatever is newest that day."""
import tomllib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def _steps(path):
    for job in yaml.safe_load(path.read_text())["jobs"].values():
        yield from job.get("steps", [])


def test_workflows_install_only_through_the_lockfile():
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        steps = list(_steps(path))
        assert not any("pip install" in s.get("run", "") for s in steps), path.name
        if any("python " in s.get("run", "") for s in steps):
            uses = [s.get("uses") for s in steps]
            assert "./.github/actions/setup" in uses, path.name
            # a local action exists only after the checkout
            assert uses.index("./.github/actions/setup") > \
                next(i for i, u in enumerate(uses) if u and u.startswith("actions/checkout"))
    action = (ROOT / ".github/actions/setup/action.yml").read_text()
    assert "uv sync --locked" in action


def test_lockfile_pins_every_declared_dependency():
    lock = tomllib.loads((ROOT / "uv.lock").read_text())
    pinned = {p["name"]: p.get("version") for p in lock["package"]}
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    declared = project["dependencies"] + sum(project["optional-dependencies"].values(), [])
    for spec in declared:
        name = spec.split(">=")[0].strip().lower()
        assert pinned.get(name), name


def test_model_packages_stay_out_of_the_live_jobs():
    for path in (ROOT / ".github/workflows").glob("*.yml"):
        assert "research" not in " ".join(
            str(s.get("with", {}).get("extras", "")) for s in _steps(path)), path.name
