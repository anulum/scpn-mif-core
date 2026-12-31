#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — pre-push preflight orchestrator.
"""Run the local quality gate that mirrors CI.

Gates (in order):

 1. `tools/check_sync_tags.py` — cross-repository sync-state validation.
 2. `tools/check_secrets.py` — basic secret-pattern scan.
 3. `tools/check_workspace.py` — location policy of this working tree, if it has one.
 4. CI workflow ownership, size, parity, and fail-closed aggregation audit.
 5. Actionlint validation of every GitHub Actions workflow.
 6. `ruff check` and `ruff format --check`.
 7. `mypy` (strict).
 8. `pytest tests/` (full coverage gate), then the Verilator cosimulation
    suite and the AER ingress replay (a missing Verilator fails the gate).
 9. `bandit` security lint.
10. `cargo fmt`, warning-denied Clippy, strict `cargo doc` and the licence
    notices of the linked crates (if Rust available).
11. `cargo test --workspace` (if Rust available).
12. Go documentation coverage and native `go doc` rendering (if Go available).
13. Strict Julia `Documenter.jl` API build (if Julia is available).
14. Studio TypeDoc API build, typecheck, lint, format, tests with coverage
    and build (if pnpm is available).
15. `mkdocs build --strict` (if MkDocs available).
16. SymbiYosys manifest/suites and Lean build (with `--formal`).
17. Authorship-line presence in the last commit message.

Usage:
    python tools/preflight.py            # full
    python tools/preflight.py --no-tests # without pytest, cosimulation and cargo test
    python tools/preflight.py --no-rust  # skip Rust gates
    python tools/preflight.py --formal   # include SymbiYosys + Lean
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


@dataclass
class GateResult:
    """Outcome of one gate: its name, pass flag, wall time and captured output."""

    name: str
    ok: bool
    duration_s: float
    output: str


def _run(
    name: str,
    cmd: list[str],
    cwd: Path | None = None,
    env: dict[str, str] | None = None,
) -> GateResult:
    import time

    t0 = time.monotonic()
    process_env = os.environ.copy()
    if env is not None:
        process_env.update(env)
    proc = subprocess.run(
        cmd,
        check=False,
        capture_output=True,
        text=True,
        cwd=cwd or REPO,
        env=process_env,
    )
    duration = time.monotonic() - t0
    return GateResult(
        name=name,
        ok=proc.returncode == 0,
        duration_s=duration,
        output=proc.stdout + proc.stderr,
    )


def gate_sync_tags() -> GateResult:
    """Validate the cross-repository sync tags of this checkout."""
    return _run("sync-tags", [sys.executable, str(REPO / "tools" / "check_sync_tags.py"), "--root", str(REPO)])


def gate_secrets() -> GateResult:
    """Scan the whole tree for secret patterns."""
    return _run("secrets", [sys.executable, str(REPO / "tools" / "check_secrets.py"), "--tree", str(REPO)])


def gate_ruff() -> GateResult:
    """Lint the repository with Ruff."""
    return _run("ruff", ["ruff", "check", "."])


def gate_ruff_format() -> GateResult:
    """Check that Ruff formatting would leave every file unchanged."""
    return _run("ruff-format", ["ruff", "format", "--check", "."])


def gate_mypy() -> GateResult:
    """Type-check the configured cohort with strict mypy."""
    return _run("mypy", ["mypy"])


def gate_bandit() -> GateResult:
    """Run the Bandit security lint over the package source."""
    return _run("bandit", ["bandit", "-r", "src/scpn_mif_core/", "-c", "pyproject.toml", "-q"])


def gate_pytest() -> GateResult:
    """Run the complete Python test tree under the repository coverage gate."""
    return _run("pytest", ["pytest", "tests/", "-q"])


def gate_cosim() -> GateResult:
    """Run the Verilator cosimulation suite under its own 100 % coverage gate."""
    return _run(
        "cosim",
        [
            "pytest",
            "cosim/",
            "-o",
            "addopts=",
            "--cov=cosim",
            "--cov-report=term-missing",
            "--cov-fail-under=100",
            "-p",
            "no:nengo",
            "-p",
            "no:randomly",
        ],
    )


def gate_aer_ingress_cosim() -> GateResult:
    """Replay the AER event-ingress RTL against its Python reference."""
    return _run("aer-ingress-cosim", [sys.executable, "-m", "tools.aer_event_ingress_cosim", "--events", "4096"])


def gate_workspace() -> GateResult:
    """Check the working tree against its owner's location policy."""
    return _run("workspace", [sys.executable, str(REPO / "tools" / "check_workspace.py")])


def gate_ci_workflow_modularity() -> GateResult:
    """Audit workflow ownership, size, local parity and fail-closed aggregation."""
    return _run(
        "ci-workflow-modularity",
        [sys.executable, str(REPO / "tools" / "audit_ci_workflow_modularity.py")],
    )


def gate_actionlint() -> GateResult:
    """Lint every GitHub Actions workflow with actionlint."""
    return _run("actionlint", ["actionlint", "-color"])


def gate_cargo_fmt() -> GateResult:
    """Check Rust formatting across the workspace."""
    return _run("cargo-fmt", ["cargo", "fmt", "--all", "--", "--check"], cwd=REPO / "scpn-mif-rs")


def gate_cargo_clippy() -> GateResult:
    """Run Clippy on every workspace target with warnings denied."""
    return _run(
        "cargo-clippy",
        ["cargo", "clippy", "--workspace", "--all-targets", "--", "-D", "warnings"],
        cwd=REPO / "scpn-mif-rs",
    )


def gate_cargo_doc() -> GateResult:
    """Build the Rust API documentation with warnings and missing docs denied."""
    return _run(
        "cargo-doc",
        [
            "cargo",
            "doc",
            "--workspace",
            "--no-deps",
            "--all-features",
        ],
        cwd=REPO / "scpn-mif-rs",
        env={"RUSTDOCFLAGS": "-D warnings -D missing_docs"},
    )


def gate_rust_notices() -> GateResult:
    """Check the licence notices of the crates that the native wheel links."""
    return _run("rust-notices", ["python3", "../tools/rust_notices.py", "--check"], cwd=REPO / "scpn-mif-rs")


def gate_cargo_test() -> GateResult:
    """Run the Rust workspace tests with all features."""
    return _run("cargo-test", ["cargo", "test", "--workspace", "--all-features"], cwd=REPO / "scpn-mif-rs")


def gate_go_doc() -> GateResult:
    """Check Go documentation coverage, then render ``go doc -all`` for every listed package; an empty package list fails."""
    import time

    t0 = time.monotonic()
    outputs: list[str] = []
    commands = [
        ["go", "run", "./go/cmd/doccheck", "./go/..."],
        ["go", "list", "./go/..."],
    ]
    packages: list[str] = []
    for cmd in commands:
        proc = subprocess.run(cmd, check=False, capture_output=True, text=True, cwd=REPO)
        outputs.append(proc.stdout + proc.stderr)
        if proc.returncode != 0:
            return GateResult("go-doc", False, time.monotonic() - t0, "".join(outputs))
        if cmd[1] == "list":
            packages = [line for line in proc.stdout.splitlines() if line]
    if not packages:
        return GateResult("go-doc", False, time.monotonic() - t0, "go list returned no packages\n")
    for package in packages:
        proc = subprocess.run(
            ["go", "doc", "-all", package],
            check=False,
            capture_output=True,
            text=True,
            cwd=REPO,
        )
        outputs.append(proc.stderr)
        if proc.returncode != 0:
            return GateResult("go-doc", False, time.monotonic() - t0, "".join(outputs))
    return GateResult("go-doc", True, time.monotonic() - t0, "".join(outputs))


def gate_julia_doc() -> GateResult:
    """Build the Julia API documentation with Documenter.jl."""
    package = REPO / "julia" / "SCPNMIFCore"
    return _run(
        "julia-doc",
        [
            "julia",
            f"--project={package / 'docs'}",
            "-e",
            'using Pkg; Pkg.instantiate(); include("docs/make.jl")',
        ],
        cwd=package,
    )


def gate_studio_doc() -> GateResult:
    """Build the Studio TypeDoc API reference."""
    return _run("studio-doc", ["pnpm", "docs:api"], cwd=REPO / "studio-web")


STUDIO_GATES: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("studio-typecheck", ("pnpm", "typecheck")),
    ("studio-lint", ("pnpm", "lint")),
    ("studio-format", ("pnpm", "format:check")),
    ("studio-test", ("pnpm", "exec", "vitest", "run", "--coverage")),
    ("studio-build", ("pnpm", "build")),
)


def gate_studio(name: str, command: tuple[str, ...]) -> GateResult:
    """Run one Studio Product gate in the Studio web package."""
    return _run(name, list(command), cwd=REPO / "studio-web")


def gate_mkdocs_build() -> GateResult:
    """Build the documentation site in strict mode."""
    return _run("mkdocs", ["mkdocs", "build", "--strict"])


def gate_formal_manifest() -> GateResult:
    """Check that the formal-property manifest matches its sources."""
    return _run("formal-manifest", [sys.executable, str(REPO / "tools" / "formal_manifest.py"), "--check"])


def gate_symbiyosys() -> GateResult:
    """Run every SymbiYosys proof suite."""
    return _run("symbiyosys", [sys.executable, str(REPO / "tools" / "run_formal.py"), "--suite", "all"])


def gate_lean() -> GateResult:
    """Build the Lean SCPNMIF library and ask its theorems for their axioms."""
    return _run("lean", ["lake", "build", "+SCPNMIF:olean", "AxiomReport"])


def gate_missing_tool(name: str, executable: str) -> GateResult:
    """Return a failed gate for a required executable that is not installed."""
    return GateResult(name=name, ok=False, duration_s=0.0, output=f"required executable not found: {executable}\n")


def gate_authorship() -> GateResult:
    """Require the authorship line in the last commit message."""
    import time

    t0 = time.monotonic()
    msg = subprocess.run(["git", "log", "-1", "--pretty=%B"], check=False, capture_output=True, text=True).stdout
    expected = "Authored by Anulum Fortis & Arcane Sapience"
    ok = expected in msg
    return GateResult(
        name="authorship-line",
        ok=ok,
        duration_s=time.monotonic() - t0,
        output=msg if not ok else "",
    )


def main(argv: list[str] | None = None) -> int:
    """Run the selected gates, print a summary and return 1 if any gate failed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-tests", action="store_true", help="skip pytest + cargo test")
    parser.add_argument("--no-rust", action="store_true", help="skip cargo gates")
    parser.add_argument("--formal", action="store_true", help="include SymbiYosys + Lean (slow)")
    args = parser.parse_args(argv)

    gates: list[GateResult] = []

    gates.append(gate_sync_tags())
    gates.append(gate_secrets())
    gates.append(gate_workspace())
    gates.append(gate_ci_workflow_modularity())
    gates.append(
        gate_actionlint() if shutil.which("actionlint") is not None else gate_missing_tool("actionlint", "actionlint")
    )
    gates.append(gate_ruff())
    gates.append(gate_ruff_format())
    if shutil.which("mypy") is not None:
        gates.append(gate_mypy())
    if shutil.which("bandit") is not None:
        gates.append(gate_bandit())

    if not args.no_tests:
        gates.append(gate_pytest())
        if shutil.which("verilator") is not None:
            gates.append(gate_cosim())
            gates.append(gate_aer_ingress_cosim())
        else:
            gates.append(gate_missing_tool("cosim", "verilator"))

    if not args.no_rust and shutil.which("cargo") is not None:
        gates.append(gate_cargo_fmt())
        gates.append(gate_cargo_clippy())
        gates.append(gate_cargo_doc())
        gates.append(gate_rust_notices())
        if not args.no_tests:
            gates.append(gate_cargo_test())

    if shutil.which("go") is not None:
        gates.append(gate_go_doc())

    if shutil.which("julia") is not None:
        gates.append(gate_julia_doc())

    if shutil.which("pnpm") is not None:
        gates.append(gate_studio_doc())
        gates.extend(gate_studio(name, command) for name, command in STUDIO_GATES)

    if shutil.which("mkdocs") is not None:
        gates.append(gate_mkdocs_build())

    if args.formal:
        gates.append(gate_formal_manifest())
        gates.append(gate_symbiyosys() if shutil.which("sby") is not None else gate_missing_tool("symbiyosys", "sby"))
        gates.append(gate_lean() if shutil.which("lake") is not None else gate_missing_tool("lean", "lake"))

    gates.append(gate_authorship())

    width = max(len(g.name) for g in gates)
    n_fail = 0
    for g in gates:
        status = "ok" if g.ok else "FAIL"
        print(f"  {g.name:<{width}}  {status}  {g.duration_s:6.2f}s")
        if not g.ok:
            n_fail += 1
            print(g.output)

    if n_fail:
        print(f"\npreflight: {n_fail} gate(s) failed", file=sys.stderr)
        return 1
    print("\npreflight: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
