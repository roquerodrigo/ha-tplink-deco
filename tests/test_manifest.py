"""Tests keeping the packaging metadata aligned with the tested versions."""

import json
import tomllib
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
MANIFEST_PATH = REPO_ROOT / "custom_components" / "tplink_deco" / "manifest.json"
PYPROJECT_PATH = REPO_ROOT / "pyproject.toml"


def _dev_group_pin(package: str) -> str:
    pyproject = tomllib.loads(PYPROJECT_PATH.read_text(encoding="utf-8"))
    for requirement in pyproject["dependency-groups"]["dev"]:
        name, separator, version = requirement.partition("==")
        if name == package and separator:
            return version
    message = f"{package} is not pinned in the dev dependency group"
    raise AssertionError(message)


def test_manifest_installs_the_sdk_version_the_tests_run_against() -> None:
    """The runtime requirement must match the pin the test suite validates."""
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    expected = f"tplink-deco-api=={_dev_group_pin('tplink-deco-api')}"
    assert manifest["requirements"] == [expected]


def test_the_debug_log_leaves_the_sdk_out() -> None:
    """At that level the SDK logs its addresses, which carry the session."""
    assert "loggers" not in json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
