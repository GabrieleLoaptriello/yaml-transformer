"""Integration tests for the installed `yaml-transformer` console script.

Builds and installs the package into a throwaway virtual environment once per
session, then invokes the installed executable and asserts it behaves exactly
like `python -m yaml_transformer`.
"""

import subprocess
import venv
from pathlib import Path

import pytest
import yaml

REPO_ROOT = Path(__file__).resolve().parent.parent

INPUT = {
    "name": "my-service",
    "tier": "free",
}

RULES = [
    {"name": "upgrade-tier", "target": "tier", "type": "map",
     "mapping": {"free": "basic"}},
]


@pytest.fixture(scope="session")
def installed_venv(tmp_path_factory):
    """Install the package into a fresh venv; return its root Path."""
    venv_root = tmp_path_factory.mktemp("install-venv") / "venv"
    venv.create(venv_root, with_pip=True)
    pip = venv_root / "bin" / "pip"
    subprocess.run(
        [str(pip), "install", "--quiet", str(REPO_ROOT)],
        check=True,
    )
    return venv_root


@pytest.fixture()
def input_rules(tmp_path):
    input_path = tmp_path / "input.yaml"
    rules_path = tmp_path / "rules.yaml"
    input_path.write_text(yaml.safe_dump(INPUT))
    rules_path.write_text(yaml.safe_dump(RULES))
    return input_path, rules_path


def _run_script(venv_root, *args):
    script = venv_root / "bin" / "yaml-transformer"
    return subprocess.run(
        [str(script), *args],
        capture_output=True,
        text=True,
    )


def test_console_script_is_installed(installed_venv):
    script = installed_venv / "bin" / "yaml-transformer"
    assert script.exists()


def test_console_script_transforms_input(installed_venv, input_rules):
    input_path, rules_path = input_rules
    result = _run_script(installed_venv, str(input_path), str(rules_path))
    assert result.returncode == 0, result.stderr
    assert yaml.safe_load(result.stdout) == {
        "name": "my-service",
        "tier": "basic",
    }


def test_console_script_matches_module_invocation(installed_venv, input_rules):
    input_path, rules_path = input_rules
    script_result = _run_script(installed_venv, str(input_path), str(rules_path))
    module_result = subprocess.run(
        [str(installed_venv / "bin" / "python"), "-m", "yaml_transformer",
         str(input_path), str(rules_path)],
        capture_output=True,
        text=True,
    )
    assert script_result.returncode == module_result.returncode
    assert script_result.stdout == module_result.stdout
    assert script_result.stderr == module_result.stderr


def test_console_script_missing_input_fails(installed_venv, input_rules, tmp_path):
    _, rules_path = input_rules
    missing = tmp_path / "missing.yaml"
    result = _run_script(installed_venv, str(missing), str(rules_path))
    assert result.returncode != 0
    assert str(missing) in result.stderr


def test_console_script_output_file(installed_venv, input_rules, tmp_path):
    input_path, rules_path = input_rules
    output_path = tmp_path / "out.yaml"
    result = _run_script(
        installed_venv, str(input_path), str(rules_path),
        "--output", str(output_path),
    )
    assert result.returncode == 0, result.stderr
    assert yaml.safe_load(output_path.read_text()) == {
        "name": "my-service",
        "tier": "basic",
    }
