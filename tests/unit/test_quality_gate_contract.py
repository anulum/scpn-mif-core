# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — release-gate contract drift tests.
"""Keep required and advisory workflow semantics explicit."""

from __future__ import annotations

import re
import tomllib
from pathlib import Path

import yaml

from tools.ci_workflow_inventory import read_ci_workflow_source

REPO = Path(__file__).resolve().parents[2]


def _read(relative_path: str) -> str:
    return (REPO / relative_path).read_text(encoding="utf-8")


def test_required_workflows_expose_stable_aggregate_contexts() -> None:
    """The CI and formal workflows expose the required aggregate checks."""
    ci = read_ci_workflow_source()
    formal = _read(".github/workflows/formal.yml")

    assert "name: Required core gate" in ci
    assert (
        "needs: [python-quality, full-chain-validation, rust-quality, "
        "repository-governance, secret-assurance, studio-product]" in ci
    )
    assert "name: Required formal gate" in formal
    assert "needs: [symbiyosys, lean]" in formal
    assert 'build-args: "+SCPNMIF:olean AxiomReport"' in formal
    assert "lake-version:" not in formal
    assert "contains(github.event.pull_request.changed_files" not in formal


def test_release_requires_green_source_gate_contexts() -> None:
    """The release waits for the required core and formal checks and the ledger review."""
    release = _read(".github/workflows/release.yml")

    assert 'for required in "Required core gate" "Required formal gate"' in release
    assert "needs: [source-gates, claim-ledger-review]" in release


def test_ci_python_dependencies_are_hash_locked() -> None:
    """CI installs Python dependencies from the hash lock only."""
    ci = read_ci_workflow_source()
    lock = _read("requirements/ci.txt")

    assert "python -m pip install --require-hashes -r requirements/ci.txt" in ci
    assert "pip install --upgrade pip" not in ci
    assert 'pip install -e ".[dev]"' not in ci
    assert 'pip install -e ".[studio]"' not in ci
    assert lock.count("--hash=sha256:") >= 52
    assert "scpn-studio-platform==0.11.4" in lock

    project = tomllib.loads(_read("pyproject.toml"))["project"]
    exact_dev_pins = (dependency for dependency in project["optional-dependencies"]["dev"] if "==" in dependency)
    for pin in exact_dev_pins:
        assert f"{pin} \\" in lock


def test_nightly_benchmark_installs_the_same_hash_lock_as_ci() -> None:
    """The nightly benchmark must not float to unpinned test tooling.

    An unpinned ``.[dev]`` install picked up pytest 9.2.0, which removed the
    private ``Function._nodeid`` that pytest-benchmark 5.3.0 reads, and every
    nightly benchmark errored at setup while per-commit CI stayed green.
    """
    nightly = yaml.safe_load(_read(".github/workflows/benchmark-nightly.yml"))
    runs = [step.get("run", "") for step in nightly["jobs"]["benchmark"]["steps"]]
    joined = "\n".join(runs)

    assert "python -m pip install --require-hashes -r requirements/ci.txt" in joined
    assert "python -m pip install --no-deps --no-build-isolation -e ." in joined
    assert "python -m pip install --no-deps --no-build-isolation ./scpn-mif-rs/crates/mif-ffi" in joined
    assert ".[dev]" not in joined
    assert "pip install --upgrade pip" not in joined
    assert "pytest-benchmark==" in _read("requirements/ci.txt")


def test_full_chain_input_pins_match_the_hash_lock() -> None:
    """Every full-chain input pin appears in the hash lock."""
    source = _read("requirements/full-chain-ci.in")
    lock = _read("requirements/full-chain-ci.txt")

    exact_pins = (line for line in source.splitlines() if line and not line.startswith("#"))
    for pin in exact_pins:
        assert f"{pin} \\" in lock


def test_generated_dependency_locks_preserve_license_headers() -> None:
    """Generated locks keep their licence headers."""
    for path in (
        "requirements/ci.txt",
        "requirements/full-chain-ci.txt",
        "requirements/tools.txt",
        "studio-web/pnpm-lock.yaml",
    ):
        # REUSE-IgnoreStart
        assert _read(path).startswith("# SPDX-License-Identifier: AGPL-3.0-or-later\n")
        # REUSE-IgnoreEnd


def test_dependabot_routes_broad_dev_ranges_to_manual_lock_refresh() -> None:
    """Dependabot ignores the broad development ranges that need a manual lock refresh."""
    project = tomllib.loads(_read("pyproject.toml"))["project"]
    broad_dev_dependencies = {
        re.split(r"[<>=!~ ]", dependency, maxsplit=1)[0]
        for dependency in project["optional-dependencies"]["dev"]
        if "==" not in dependency
    }
    dependabot = yaml.safe_load(_read(".github/dependabot.yml"))
    pip_updates = next(update for update in dependabot["updates"] if update["package-ecosystem"] == "pip")
    ignored = {entry["dependency-name"] for entry in pip_updates["ignore"]}

    assert broad_dev_dependencies <= ignored


def test_nightly_drift_report_reuses_the_open_issue() -> None:
    """A failing night comments on the sibling's open drift issue instead of opening another."""
    workflow = yaml.load(
        _read(".github/workflows/upstream_nightly.yml"),
        Loader=yaml.BaseLoader,
    )
    report = next(
        step
        for step in workflow["jobs"]["contract-trial"]["steps"]
        if step.get("name") == "Report drift on contract regression"
    )
    script = report["with"]["script"]

    assert report["if"] == "failure()"
    assert "github.paginate(github.rest.issues.listForRepo" in script
    assert "state: 'open'" in script
    assert "labels: 'upstream-drift'" in script
    assert "issue.title === title && !issue.pull_request" in script
    assert script.count("github.rest.issues.create(") == 1
    comment = script.index("github.rest.issues.createComment(")
    create = script.index("github.rest.issues.create(")
    assert script.index("if (existing) {") < comment < script.index("} else {") < create


def test_fusion_nightly_uses_the_full_chain_runtime_lock() -> None:
    """The FUSION nightly job installs from the right lock for each runtime."""
    workflow = yaml.load(
        _read(".github/workflows/upstream_nightly.yml"),
        Loader=yaml.BaseLoader,
    )
    contract_trial = workflow["jobs"]["contract-trial"]
    siblings = contract_trial["strategy"]["matrix"]["sibling"]
    fusion = next(item for item in siblings if item["repo"] == "scpn-fusion-core")
    standard_install = next(
        step for step in contract_trial["steps"] if step.get("name") == "Install MIF with dev tooling"
    )
    locked_install = next(
        step for step in contract_trial["steps"] if step.get("name") == "Install hash-locked MIF/FUSION runtime"
    )

    assert fusion == {
        "repo": "scpn-fusion-core",
        "dir": "SCPN-FUSION-CORE",
        "marker": "scpn_fusion_core",
        "runtime": "full-chain",
    }
    assert standard_install["if"] == "matrix.sibling.runtime == 'standard'"
    assert "--require-hashes -r requirements/ci.txt" in standard_install["run"]
    assert "--no-deps --no-build-isolation -e ." in standard_install["run"]
    assert "pip install --upgrade pip" not in standard_install["run"]
    assert locked_install["if"] == ("steps.sibling.outcome == 'success' && matrix.sibling.runtime == 'full-chain'")
    assert "--require-hashes -r requirements/full-chain-ci.txt" in locked_install["run"]
    assert locked_install["run"].count("--no-deps --no-build-isolation") == 2
    assert "python -m pip check" in locked_install["run"]

    sibling_install = next(
        step
        for step in contract_trial["steps"]
        if step.get("name") == "Install ${{ matrix.sibling.repo }}@main for runtime-import surfaces"
    )
    assert "--no-deps --no-build-isolation" in sibling_install["run"]


def test_parity_workflow_is_advisory_and_runs_mojo_once_the_task_exists() -> None:
    """The parity workflow is advisory and starts the Mojo lane from the declared task."""
    parity = _read(".github/workflows/polyglot-parity.yml")
    contract = _read("docs/guides/quality_gates.md")
    contract_words = " ".join(contract.split())

    assert "continue-on-error" not in parity
    assert "branches: [main]" in parity
    assert "grep -qE '^test-mojo *=' pixi.toml" in parity
    assert "pixi run test-mojo" in parity
    assert "test-mojo" not in tomllib.loads(_read("pixi.toml"))["tasks"]
    assert "declares no test-mojo task" in parity
    assert "must not be configured as required" in contract_words
    assert "must be visible, triaged, and recorded" in contract_words
    assert "Python reference" in contract
    assert "Rust implementation" in contract


def test_every_runtime_dependency_is_imported_by_the_package() -> None:
    """A package that a user has to install is one that the sources import."""
    declared = {
        re.split(r"[<>=!~\[ ]", requirement, maxsplit=1)[0].replace("-", "_")
        for requirement in tomllib.loads(_read("pyproject.toml"))["project"]["dependencies"]
    }
    imported = {
        name
        for source in (REPO / "src" / "scpn_mif_core").rglob("*.py")
        for name in re.findall(r"^\s*(?:import|from) (\w+)", source.read_text(encoding="utf-8"), flags=re.MULTILINE)
    }
    assert declared == {"numpy", "pydantic"}
    assert declared <= imported


def test_formal_preflight_is_implemented_not_a_placeholder() -> None:
    """The preflight runs the formal manifest and reports missing formal tools."""
    preflight = _read("tools/preflight.py")

    assert "gates.append(gate_formal_manifest())" in preflight
    assert 'gate_missing_tool("symbiyosys", "sby")' in preflight
    assert 'gate_missing_tool("lean", "lake")' in preflight


def test_local_preflight_runs_the_complete_python_test_tree() -> None:
    """The preflight runs the whole test tree."""
    preflight = _read("tools/preflight.py")

    assert '["pytest", "tests/", "-q"]' in preflight
    assert '"tests/unit/", "tests/contract/"' not in preflight


def test_local_preflight_enforces_ci_workflow_modularity() -> None:
    """The preflight runs the workflow audit and actionlint."""
    preflight = _read("tools/preflight.py")

    assert "gates.append(gate_ci_workflow_modularity())" in preflight
    assert "gate_actionlint()" in preflight
    assert 'gate_missing_tool("actionlint", "actionlint")' in preflight
