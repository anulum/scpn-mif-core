# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-010 formal-runner tests.
"""Tests for the MIF-010 SymbiYosys runner, including real proof execution."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from tools import run_formal
from tools.run_formal import (
    FORMAL_ROOT,
    FormalStatus,
    discover_tasks,
    main,
    missing_prerequisite,
    run_suite,
    status_from_returncode,
)

_FORMAL_TOOLS_PRESENT = shutil.which("sby") is not None and shutil.which("yosys") is not None
requires_formal = pytest.mark.skipif(not _FORMAL_TOOLS_PRESENT, reason="SymbiYosys/Yosys not installed")


def test_discover_tasks_finds_both_suites() -> None:
    """Discovery finds the safety, liveness and timing tasks of the trigger fabric."""
    tasks = discover_tasks("all")

    suites = {task.suite for task in tasks}
    names = {task.name for task in tasks}
    assert {"safety", "liveness", "timing"} <= suites
    assert "mif_trigger_fabric_safety" in names
    assert "mif_trigger_fabric_liveness" in names
    assert "mif_trigger_fabric_timing" in names
    assert all(task.sby_path.is_file() for task in tasks)


def test_discover_tasks_single_suite() -> None:
    """Discovery of one suite returns only its tasks."""
    tasks = discover_tasks("safety")

    assert {task.suite for task in tasks} == {"safety"}


def test_discover_unknown_suite_raises() -> None:
    """An unknown suite is refused."""
    with pytest.raises(ValueError, match="unknown formal suite"):
        discover_tasks("nonexistent_suite")


def test_discover_skips_absent_suite_dir(tmp_path: Path) -> None:
    """A formal root without suites gives no tasks."""
    assert discover_tasks("all", formal_root=tmp_path) == []


@pytest.mark.parametrize(
    ("returncode", "expected"),
    [(0, FormalStatus.PASS), (2, FormalStatus.FAIL), (7, FormalStatus.ERROR), (16, FormalStatus.ERROR)],
)
def test_status_from_returncode(returncode: int, expected: FormalStatus) -> None:
    """Each return code maps to its formal status."""
    assert status_from_returncode(returncode) is expected


def _program(directory: Path, name: str, *lines: str) -> None:
    """Write an executable shell script called ``name``."""
    directory.mkdir(exist_ok=True)
    path = directory / name
    path.write_text("\n".join(("#!/bin/sh", *lines, "")), encoding="utf-8")
    path.chmod(0o755)


def _formal_tree(root: Path, *tasks: tuple[str, str]) -> Path:
    """Write one ``.sby`` file for each pair of suite and task name."""
    for suite, name in tasks:
        (root / suite).mkdir(parents=True, exist_ok=True)
        (root / suite / f"{name}.sby").write_text("[tasks]\n", encoding="utf-8")
    return root


@pytest.fixture
def programs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Return the only directory on PATH, still empty."""
    directory = tmp_path / "bin"
    directory.mkdir()
    monkeypatch.setenv("PATH", str(directory))
    return directory


def test_missing_prerequisite_detects_absent_sby(programs: Path) -> None:
    """A missing SymbiYosys is reported."""
    _program(programs, "yosys")
    message = missing_prerequisite()
    assert message is not None
    assert "SymbiYosys" in message


def test_missing_prerequisite_none_when_present(programs: Path) -> None:
    """With every tool present no prerequisite is missing."""
    _program(programs, "sby")
    _program(programs, "yosys")
    assert missing_prerequisite() is None


@pytest.mark.usefixtures("programs")
def test_main_gates_non_zero_when_sby_missing(capsys: pytest.CaptureFixture[str]) -> None:
    """Without SymbiYosys the command exits 2 and says the proofs are gated."""
    assert main(["--suite", "all"]) == 2
    assert "roadmap-gated" in capsys.readouterr().out


def test_main_reports_no_tasks(
    programs: Path, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """With no tasks the command exits 2."""
    _program(programs, "sby")
    _program(programs, "yosys")
    monkeypatch.setattr(run_formal, "FORMAL_ROOT", tmp_path / "formal")
    assert main(["--suite", "safety"]) == 2
    assert "no .sby property scripts" in capsys.readouterr().out


@requires_formal
def test_real_proofs_pass(tmp_path: Path) -> None:
    """Every real proof task passes."""
    results = run_suite("all", build_root=tmp_path / "build")

    assert results, "expected at least one proof task"
    assert all(result.status is FormalStatus.PASS for result in results), [
        (result.task.name, result.status, result.returncode) for result in results
    ]


@requires_formal
def test_main_returns_zero_for_real_safety_suite() -> None:
    """The real safety suite exits 0."""
    assert main(["--suite", "safety"]) == 0


def test_formal_root_points_at_repo_tree() -> None:
    """The formal root holds the safety and liveness suites."""
    assert (FORMAL_ROOT / "safety").is_dir()
    assert (FORMAL_ROOT / "liveness").is_dir()


def test_missing_prerequisite_detects_absent_yosys(programs: Path) -> None:
    """A missing Yosys is reported."""
    _program(programs, "sby")
    message = missing_prerequisite()
    assert message is not None
    assert message.startswith("Yosys")


@pytest.mark.parametrize(
    ("exit_status", "expected", "marker", "summary"),
    [
        (0, 0, "[PASS]", "1/1 tasks passed"),
        (2, 1, "[FAIL]", "0/1 tasks passed"),
        (16, 1, "[ERROR]", "0/1 tasks passed"),
    ],
)
def test_main_reports_the_outcome_of_the_prover(
    programs: Path,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capfd: pytest.CaptureFixture[str],
    exit_status: int,
    expected: int,
    marker: str,
    summary: str,
) -> None:
    """The exit status of the program named sby decides the mark, the count and the exit status."""
    _program(programs, "sby", f"exit {exit_status}")
    _program(programs, "yosys")
    monkeypatch.setattr(run_formal, "FORMAL_ROOT", _formal_tree(tmp_path / "formal", ("safety", "demo")))
    monkeypatch.setattr(run_formal, "BUILD_ROOT", tmp_path / "build")
    assert main(["--suite", "safety"]) == expected
    output = capfd.readouterr().out
    assert f"{marker} safety/demo (sby rc={exit_status})" in output
    assert summary in output


def test_run_task_starts_sby_in_the_directory_of_its_file(
    programs: Path, tmp_path: Path, capfd: pytest.CaptureFixture[str]
) -> None:
    """A task runs sby on its file from its directory and maps return code 2 to FAIL."""
    _program(programs, "sby", 'printf "%s\\n" "$PWD" "$@"', "exit 2")
    formal = _formal_tree(tmp_path / "formal", ("safety", "demo"))
    (task,) = discover_tasks("safety", formal_root=formal)

    result = run_formal.run_task(task, build_root=tmp_path / "build")

    assert capfd.readouterr().out.splitlines() == [
        str(formal / "safety"),
        "-f",
        "-d",
        str(tmp_path / "build" / "safety" / "demo"),
        "demo.sby",
    ]
    assert result.returncode == 2
    assert result.status is FormalStatus.FAIL


@pytest.mark.usefixtures("capfd")
def test_run_suite_runs_every_discovered_task(programs: Path, tmp_path: Path) -> None:
    """A suite run executes every discovered task."""
    _program(programs, "sby", 'case "$4" in second.sby) exit 2 ;; esac')
    formal = _formal_tree(tmp_path / "formal", ("safety", "first"), ("safety", "second"), ("timing", "third"))
    results = run_suite("all", formal_root=formal, build_root=tmp_path / "build")
    assert [(result.task.name, result.status) for result in results] == [
        ("first", FormalStatus.PASS),
        ("second", FormalStatus.FAIL),
        ("third", FormalStatus.PASS),
    ]
