# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN MIF Core CI hardening contract tests
"""The hosted workflows keep their supply-chain hardening.

Every job that runs on a runner starts with the pinned egress-hardening step.
The supply-chain scan checks every dependency lock against the OSV database and
runs the repository's own Semgrep rules in a container pinned by digest and
without network. Pull requests get a dependency review, and the Rust audit
carries no advisory exception. A workflow that drops any of these fails here
before it reaches CI.
"""

from __future__ import annotations

import datetime as dt
import re
import tomllib
from pathlib import Path
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"
HARDEN = re.compile(r"^step-security/harden-runner@[0-9a-f]{40}$")
PIP_INSTALL = re.compile(r"\bpip install\b")
PIP_AUDIT = re.compile(r"(?:python -m pip_audit|pip-audit)\"? -.+$", re.MULTILINE)
IGNORED_ADVISORY = re.compile(r"--ignore-vuln[ =](\S+)")
DEPENDENCY_REVIEW = re.compile(r"^actions/dependency-review-action@[0-9a-f]{40}$")
SEMGREP_IMAGE = re.compile(r"docker\.io/semgrep/semgrep:[0-9.]+@sha256:[0-9a-f]{64}")
LOCKS = (
    "requirements.txt:requirements/ci.txt",
    "requirements.txt:requirements/full-chain-ci.txt",
    "requirements.txt:requirements/docs.txt",
    "requirements.txt:requirements/demo.txt",
    "requirements.txt:requirements/tools.txt",
    ".github/web-checks/package-lock.json",
    "scpn-mif-rs/Cargo.lock",
    "studio-web/pnpm-lock.yaml",
)


def load(path: Path) -> dict[str, Any]:
    """Return one workflow as a mapping.

    Parameters
    ----------
    path
        Workflow file.

    Returns
    -------
    dict[str, Any]
        The parsed workflow.
    """
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    assert isinstance(data, dict), path.name
    return data


def runner_jobs() -> list[tuple[str, str, list[dict[str, Any]]]]:
    """Return every job that runs steps on a runner.

    Returns
    -------
    list[tuple[str, str, list[dict[str, Any]]]]
        Workflow file name, job id and the job's steps.
    """
    jobs = []
    for path in sorted(WORKFLOWS.glob("*.yml")):
        for job_id, job in load(path)["jobs"].items():
            if "steps" in job:
                jobs.append((path.name, job_id, job["steps"]))
    return jobs


def scan_runs() -> str:
    """Return the run scripts of the supply-chain scan job, joined.

    Returns
    -------
    str
        Every ``run`` of the job.
    """
    steps = load(WORKFLOWS / "security-audit.yml")["jobs"]["supply-chain-scan"]["steps"]
    return " ".join(str(step.get("run", "")) for step in steps)


@pytest.mark.parametrize(("workflow", "job", "steps"), runner_jobs())
def test_every_job_starts_with_pinned_egress_hardening(workflow: str, job: str, steps: list[dict[str, Any]]) -> None:
    """The first step of every runner job is the SHA-pinned harden-runner."""
    first = steps[0]
    assert HARDEN.match(first.get("uses", "")), f"{workflow}:{job}"
    assert first["with"]["egress-policy"] in {"audit", "block"}


def test_osv_scan_covers_every_lock() -> None:
    """The OSV scan names each dependency lock of the repository."""
    runs = scan_runs()
    assert "osv-scanner" in runs
    for lock in LOCKS:
        assert f"-L {lock}" in runs, lock
    for path in LOCKS:
        assert (REPO / path.split(":")[-1]).is_file(), path


OSV_SCANNER_MIN_GO = (1, 27, 3)
"""osv-scanner v2.8.1 refuses older Go, and setup-go pins GOTOOLCHAIN=local."""


def test_scan_job_go_meets_osv_scanner_minimum() -> None:
    """The scan job installs a Go new enough to build the pinned osv-scanner."""
    steps = load(WORKFLOWS / "security-audit.yml")["jobs"]["supply-chain-scan"]["steps"]
    go = [step for step in steps if str(step.get("uses", "")).startswith("actions/setup-go@")]
    assert len(go) == 1
    version = tuple(int(part) for part in str(go[0]["with"]["go-version"]).split("."))
    assert version >= OSV_SCANNER_MIN_GO


def test_every_python_installation_is_pinned() -> None:
    """Each pip installation takes a hash-locked file or one local source without dependencies."""
    installs = [
        (workflow, line.strip())
        for workflow, _, steps in runner_jobs()
        for step in steps
        for line in str(step.get("run", "")).splitlines()
        if PIP_INSTALL.search(line)
    ]
    assert installs
    for workflow, line in installs:
        assert "--require-hashes -r requirements/" in line or "--no-deps" in line, f"{workflow}: {line}"


def test_osv_exceptions_mirror_pip_audit_and_expire() -> None:
    """Every OSV ignore is a pip-audit option, with a reason and an expiry."""
    osv = tomllib.loads((REPO / "osv-scanner.toml").read_text(encoding="utf-8"))
    ignores = osv.get("IgnoredVulns", [])
    runs = "\n".join(str(step.get("run", "")) for _, _, steps in runner_jobs() for step in steps)
    audits = PIP_AUDIT.findall(runs)
    assert audits
    accepted = {name for audit in audits for name in IGNORED_ADVISORY.findall(audit)}
    assert {entry["id"] for entry in ignores} == accepted
    assert "--config osv-scanner.toml" in runs
    for entry in ignores:
        assert entry["reason"].strip(), entry["id"]
        assert isinstance(entry["ignoreUntil"], dt.datetime), entry["id"]


def test_semgrep_runs_local_rules_without_network() -> None:
    """Semgrep runs the local rules in a digest-pinned container with no network."""
    runs = scan_runs()
    assert SEMGREP_IMAGE.search(runs)
    assert "--network none" in runs
    assert "--config .semgrep.yml" in runs
    rules = yaml.safe_load((REPO / ".semgrep.yml").read_text(encoding="utf-8"))["rules"]
    assert rules
    assert all(rule["severity"] == "ERROR" for rule in rules)


def test_pull_requests_get_a_dependency_review() -> None:
    """A standalone workflow reviews the dependency changes of pull requests."""
    workflow = load(WORKFLOWS / "dependency-review.yml")
    # YAML 1.1 reads the bare key ``on`` as the boolean true.
    triggers = {str(key): value for key, value in workflow.items()}.get("True", workflow.get("on"))
    assert triggers is not None
    assert "pull_request" in triggers
    steps = workflow["jobs"]["review"]["steps"]
    assert any(DEPENDENCY_REVIEW.match(str(step.get("uses", ""))) for step in steps)


def test_rust_audit_carries_no_advisory_exception() -> None:
    """cargo-audit runs without an ignore list once nothing needs one."""
    steps = load(WORKFLOWS / "security-audit.yml")["jobs"]["rust-dependency-audit"]["steps"]
    runs = " ".join(str(step.get("run", "")) for step in steps)
    assert "cargo audit" in runs
    assert "--ignore" not in runs


def test_docs_build_checks_links_offline() -> None:
    """The docs build checks internal links offline with a hash-verified lychee."""
    steps = load(WORKFLOWS / "docs.yml")["jobs"]["build"]["steps"]
    runs = [str(step.get("run", "")) for step in steps]
    build = next(i for i, run in enumerate(runs) if run.strip() == "mkdocs build --strict")
    check = next(i for i, run in enumerate(runs) if "lychee" in run)
    assert check > build
    assert "sha256sum -c -" in runs[check]
    assert "--offline" in runs[check]
    assert "--include-fragments" in runs[check]


def test_wheels_are_built_with_the_locked_maturin() -> None:
    """The wheel jobs name the maturin release that the development lock holds."""
    locked = re.search(r"^maturin==(\S+)", (REPO / "requirements" / "ci.txt").read_text(encoding="utf-8"), re.MULTILINE)
    assert locked is not None
    versions = [
        step["with"].get("maturin-version")
        for job in load(WORKFLOWS / "wheels.yml")["jobs"].values()
        for step in job["steps"]
        if str(step.get("uses", "")).startswith("PyO3/maturin-action@")
    ]
    assert versions == [f"v{locked.group(1)}"] * 2


def test_a_job_without_hardening_is_detected() -> None:
    """A job whose first step is not the hardening step fails the check."""
    steps = [{"uses": "actions/checkout@" + "0" * 40}]
    assert not HARDEN.match(steps[0].get("uses", ""))
