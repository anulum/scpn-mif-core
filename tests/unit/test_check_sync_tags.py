# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — sync-tag repository gate tests.
"""Tests for tracked-source sync-tag validation."""

from __future__ import annotations

import os
import subprocess
import sys
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest

from tools.check_sync_tags import main

PAGE = "docs/contracts.md"
TOOL = Path(__file__).resolve().parents[2] / "tools" / "check_sync_tags.py"


def _run(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=cwd, check=False, capture_output=True, text=True)


def _initialise_repository(root: Path, tracked_source: str) -> None:
    (root / "tracked.py").write_text(tracked_source, encoding="utf-8")
    (root / "docs").mkdir()
    (root / PAGE).write_text(
        "# Contracts\n\n## Merge window (MIF-003)\n\n```sh\n# Not a heading\n```\n", encoding="utf-8"
    )
    assert _run("git", "init", "-q", cwd=root).returncode == 0
    assert _run("git", "add", "tracked.py", PAGE, cwd=root).returncode == 0


@contextmanager
def _search_path(value: str) -> Iterator[None]:
    """Set the program search path of this process and restore it afterwards."""
    before = os.environ["PATH"]
    os.environ["PATH"] = value
    try:
        yield
    finally:
        os.environ["PATH"] = before


def test_cli_ignores_indented_examples_and_untracked_scratch(tmp_path: Path) -> None:
    """Indented tag examples and untracked files are ignored and the check passes."""
    tracked_source = '''"""Example that is documentation, not a source tag.

    # SYNC-STATE: mirror
    # UPSTREAM-PIN: sibling@1.0.0
    # CONTRACT-TEST: tests/contract/test_sibling.py
    # LAST-SYNCED: 2000-01-01T0000
    """

# SYNC-STATE: upstream-pending
# TRACKED-ISSUE: docs/contracts.md#merge-window-mif-003
# LAST-SYNCED: 2000-01-01T0000
'''
    _initialise_repository(tmp_path, tracked_source)
    scratch = tmp_path / "mutants" / "stale.py"
    scratch.parent.mkdir()
    scratch.write_text(
        "# SYNC-STATE: mirror\n# LAST-SYNCED: 2000-01-01T0000\n",
        encoding="utf-8",
    )

    result = _run(sys.executable, str(TOOL), "--root", str(tmp_path), cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stderr.strip() == "sync-tag check: OK"


def test_the_age_of_a_mirror_is_no_violation(tmp_path: Path) -> None:
    """An old mirror passes; whether it still equals its origin is for the contract tests."""
    _initialise_repository(
        tmp_path,
        "\n".join(
            (
                "# SYNC-STATE: mirror",
                "# UPSTREAM-PIN: sibling@1.0.0",
                "# CONTRACT-TEST: tests/contract/test_sibling.py",
                "# LAST-SYNCED: 2000-01-01T0000",
            )
        ),
    )

    result = _run(sys.executable, str(TOOL), "--root", str(tmp_path), cwd=tmp_path)

    assert result.returncode == 0, result.stderr
    assert result.stderr == "sync-tag check: OK\n"


def test_cli_rejects_malformed_pending_timestamp(tmp_path: Path) -> None:
    """A malformed LAST-SYNCED timestamp is reported."""
    _initialise_repository(
        tmp_path,
        "\n".join(
            (
                "# SYNC-STATE: upstream-pending",
                f"# TRACKED-ISSUE: {PAGE}#contracts",
                "# LAST-SYNCED: yesterday",
            )
        ),
    )

    result = _run(sys.executable, str(TOOL), "--root", str(tmp_path), cwd=tmp_path)

    assert result.returncode == 1
    assert "LAST-SYNCED must be YYYY-MM-DDThhmm" in result.stderr


def test_cli_fails_closed_outside_git_repository(tmp_path: Path) -> None:
    """Outside a git repository the check exits 2."""
    result = _run(sys.executable, str(TOOL), "--root", str(tmp_path), cwd=tmp_path)

    assert result.returncode == 2
    assert "sync-tag check cannot start" in result.stderr


@pytest.mark.parametrize(
    "source",
    [
        "# SYNC-STATE: canonical\n",
        "# SYNC-STATE: upstream-pending\n# TODO: name the contract\n",
        "# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: https://github.com/anulum/scpn-mif-core/issues/7\n",
        f"# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: {PAGE}#merge-window-mif-003\n",
        "x = 1\n",
    ],
)
def test_valid_tags_pass(tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str) -> None:
    """Every permitted state with a target that exists passes, and so does a file without tags."""
    _initialise_repository(tmp_path, source)
    assert main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().err == "sync-tag check: OK\n"


@pytest.mark.parametrize(
    ("source", "reason"),
    [
        ("# SYNC-STATE: copied\n", "unknown SYNC-STATE 'copied'"),
        ("# SYNC-STATE: mirror\n# CONTRACT-TEST: tests/x.py\n", "mirror module missing UPSTREAM-PIN"),
        (
            "# SYNC-STATE: mirror\n# UPSTREAM-PIN: latest\n# CONTRACT-TEST: tests/x.py\n",
            "UPSTREAM-PIN does not match `name@semver` form: 'latest'",
        ),
        ("# SYNC-STATE: mirror\n# UPSTREAM-PIN: sibling@1.0.0\n", "mirror module missing CONTRACT-TEST"),
        ("# SYNC-STATE: upstream-pending\n", "upstream-pending module lacks TRACKED-ISSUE or inline TODO"),
        ("# SYNC-STATE: divergent\n", "divergent state requires an incident report"),
        ("# SYNC-STATE: canonical\n# LAST-SYNCED: today\n", "LAST-SYNCED must be YYYY-MM-DDThhmm, got 'today'"),
        (
            "# SYNC-STATE: canonical\n# LAST-SYNCED: 2026-13-01T0000\n",
            "LAST-SYNCED must be YYYY-MM-DDThhmm, got '2026-13-01T0000'",
        ),
        (
            "# SYNC-STATE: canonical\n# LAST-SYNCED: 2026-1-1T0000\n",
            "LAST-SYNCED must be YYYY-MM-DDThhmm, got '2026-1-1T0000'",
        ),
        (
            "# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: docs/private.md#plan\n",
            "TRACKED-ISSUE names no public issue and no tracked document: docs/private.md#plan",
        ),
        (
            f"# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: {PAGE}#not-a-heading\n",
            f"TRACKED-ISSUE names no heading of {PAGE}: {PAGE}#not-a-heading",
        ),
        (
            f"# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: {PAGE}\n",
            f"TRACKED-ISSUE names no heading of {PAGE}: {PAGE}",
        ),
        (
            f"# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: {PAGE}#lost\n# TRACKED-ISSUE: {PAGE}#contracts\n",
            f"TRACKED-ISSUE names no heading of {PAGE}: {PAGE}#lost",
        ),
    ],
)
def test_an_invalid_tag_is_reported(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], source: str, reason: str
) -> None:
    """Each violation fails the check with one line that names the file and the reason."""
    _initialise_repository(tmp_path, source)
    (tmp_path / "docs/private.md").write_text("# Plan\n", encoding="utf-8")
    assert main(["--root", str(tmp_path)]) == 1
    lines = capsys.readouterr().err.splitlines()
    assert lines[0].startswith(f"{tmp_path / 'tracked.py'}: {reason}")
    assert lines[-1] == "1 sync-tag violation(s)"


def test_a_divergent_module_with_an_incident_report_passes(tmp_path: Path) -> None:
    """A report of the divergence satisfies the state."""
    _initialise_repository(tmp_path, "# SYNC-STATE: divergent\n")
    report = tmp_path / "docs/internal/incidents/divergence_2026-06-04.md"
    report.parent.mkdir(parents=True)
    report.write_text("# Divergence\n", encoding="utf-8")
    assert main(["--root", str(tmp_path)]) == 0


def test_only_existing_sources_outside_builds_are_read(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """Documents, build output and files deleted from the working tree are left out."""
    wrong = "# SYNC-STATE: copied\n"
    _initialise_repository(tmp_path, wrong)
    (tmp_path / "build").mkdir()
    (tmp_path / "build/output.py").write_text(wrong, encoding="utf-8")
    (tmp_path / "notes.txt").write_text(wrong, encoding="utf-8")
    assert _run("git", "add", "-f", "build/output.py", "notes.txt", cwd=tmp_path).returncode == 0
    (tmp_path / "tracked.py").unlink()
    assert main(["--root", str(tmp_path)]) == 0
    assert capsys.readouterr().err == "sync-tag check: OK\n"


def test_a_target_deleted_from_the_working_tree_is_reported(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A tracked document that is gone is no target."""
    _initialise_repository(tmp_path, f"# SYNC-STATE: upstream-pending\n# TRACKED-ISSUE: {PAGE}#contracts\n")
    (tmp_path / PAGE).unlink()
    assert main(["--root", str(tmp_path)]) == 1
    assert "names no public issue and no tracked document" in capsys.readouterr().err


def test_without_git_the_check_cannot_start(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A missing Git program and a directory that is no repository both end with status 2."""
    with _search_path(str(tmp_path)):
        assert main(["--root", str(tmp_path)]) == 2
    assert (
        capsys.readouterr().err
        == "sync-tag check cannot start: cannot enumerate tracked files: git executable not found\n"
    )
    assert main(["--root", str(tmp_path)]) == 2
    assert "cannot enumerate tracked files" in capsys.readouterr().err


def test_every_tag_of_this_repository_names_a_public_target() -> None:
    """The sources of this repository satisfy the check."""
    assert main(["--root", str(TOOL.parents[1])]) == 0
