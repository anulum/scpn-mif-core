# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — working-tree location guard tests.
"""Tests of the location guard on real directories, programs and mounts."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools.check_workspace import (
    ENVIRONMENT_TOOLS,
    POLICY_FILE,
    WorkspacePolicy,
    collect_workspace_errors,
    load_policy,
    main,
)

REPO = Path(__file__).resolve().parents[2]


def program(path: Path, body: str = "echo 1.0") -> None:
    """Write one executable shell program."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
    path.chmod(0o755)


def mount_of(path: Path) -> tuple[Path, str]:
    """Find the mount without findmnt: walk up to the mount point and look it up in the kernel's table."""
    place = path.resolve()
    while not os.path.ismount(place):
        place = place.parent
    rows = [row.split() for row in Path("/proc/self/mounts").read_text(encoding="utf-8").splitlines()]
    return place, [row[2] for row in rows if row[1] == str(place)][-1]


@pytest.fixture
def tree(tmp_path: Path) -> Path:
    """Return a working tree with a complete environment and package-manager links."""
    root = tmp_path / "code" / "scpn-mif-core"
    (root / ".git").mkdir(parents=True)
    for tool in ("python", *ENVIRONMENT_TOOLS):
        program(root / ".venv/bin" / tool)
    (root / ".venv/pyvenv.cfg").write_text("home = /usr/bin\n", encoding="utf-8")
    package = root / "studio-web/node_modules/.pnpm/react@19/node_modules/react"
    package.mkdir(parents=True)
    (root / "studio-web/node_modules/react").symlink_to(".pnpm/react@19/node_modules/react")
    (root / "src").mkdir()
    return root


def policy_for(root: Path, *forbidden: Path) -> WorkspacePolicy:
    """Return the policy that the tree satisfies, with optional forbidden directories."""
    mount, filesystem = mount_of(root)
    return WorkspacePolicy(root=root, mount=mount, filesystem=filesystem, forbidden=forbidden)


def write_policy(tree: Path, **changes: object) -> Path:
    """Write the policy file of a tree; a change replaces a key and None removes it."""
    mount, filesystem = mount_of(tree)
    values: dict[str, object] = {"root": str(tree), "mount": str(mount), "filesystem": filesystem, **changes}
    file = tree / POLICY_FILE
    # A JSON string or list of strings is also a TOML value.
    rows = [f"{key} = {json.dumps(value)}\n" for key, value in values.items() if value is not None]
    file.write_text("".join(rows), encoding="utf-8")
    return file


def test_a_complete_tree_with_package_manager_links_passes(tree: Path) -> None:
    """A complete environment, absent build trees and links inside node_modules are fine."""
    assert collect_workspace_errors(tree, policy_for(tree)) == []


@pytest.mark.parametrize("name", [".venv", "studio-web/node_modules", "scpn-mif-rs/target"])
def test_a_linked_tree_is_refused(tree: Path, tmp_path: Path, name: str) -> None:
    """An environment, dependency tree or build tree may not be a symbolic link."""
    path = tree / name
    if path.exists():
        path.rename(tmp_path / "elsewhere")
    else:
        (tmp_path / "elsewhere").mkdir()
        path.parent.mkdir(parents=True, exist_ok=True)
    path.symlink_to(tmp_path / "elsewhere", target_is_directory=True)
    assert f"{name} must be a real directory, not a symbolic link" in collect_workspace_errors(tree, policy_for(tree))


def test_a_missing_environment_is_refused(tree: Path, tmp_path: Path) -> None:
    """The environment is required, unlike the other trees."""
    (tree / ".venv").rename(tmp_path / "moved")
    assert collect_workspace_errors(tree, policy_for(tree)) == [".venv is missing"]


def test_a_file_in_place_of_a_build_tree_is_refused(tree: Path) -> None:
    """A build tree must be a directory."""
    (tree / "target").write_text("not a directory\n", encoding="utf-8")
    assert collect_workspace_errors(tree, policy_for(tree)) == ["target must be a directory"]


def test_a_windows_environment_is_refused(tree: Path) -> None:
    """An environment made on Windows has Scripts and no bin directory."""
    (tree / ".venv/bin").rename(tree / ".venv/Scripts")
    errors = collect_workspace_errors(tree, policy_for(tree))
    assert ".venv must not use the Windows layout" in errors
    assert ".venv/bin/python is missing" in errors


def test_every_defect_of_an_environment_is_reported(tree: Path) -> None:
    """Missing settings, a missing tool, a tool without permission and a broken tool are separate errors."""
    (tree / ".venv/pyvenv.cfg").unlink()
    (tree / ".venv/bin/maturin").unlink()
    (tree / ".venv/bin/mypy").chmod(0o644)
    (tree / ".venv/bin/pip").write_text("#!/missing/python\n", encoding="utf-8")
    program(tree / ".venv/bin/ruff", "echo broken >&2; exit 3")
    program(tree / ".venv/bin/pytest", "exit 4")
    errors = collect_workspace_errors(tree, policy_for(tree))
    assert ".venv must contain pyvenv.cfg" in errors
    assert ".venv/bin/maturin is missing" in errors
    assert ".venv/bin/mypy must be executable" in errors
    assert ".venv/bin/pip cannot be started" in errors
    assert ".venv/bin/ruff must execute --version: broken" in errors
    assert ".venv/bin/pytest must execute --version: exit 4" in errors
    assert len(errors) == 6


def test_the_interpreter_must_work_and_be_a_copy(tree: Path) -> None:
    """An interpreter that fails, one without permission and a linked one are refused."""
    python = tree / ".venv/bin/python"
    program(python, "exit 1")
    assert collect_workspace_errors(tree, policy_for(tree)) == [".venv/bin/python must execute --version: exit 1"]
    python.chmod(0o600)
    assert collect_workspace_errors(tree, policy_for(tree)) == [".venv/bin/python must be executable"]
    python.unlink()
    python.symlink_to(sys.executable)
    assert collect_workspace_errors(tree, policy_for(tree)) == [
        ".venv/bin/python must be a copied interpreter, not a symbolic link"
    ]


def test_a_program_that_hangs_is_refused(tree: Path) -> None:
    """A program that does not answer in time is reported and does not stop the check."""
    program(tree / ".venv/bin/ruff", "exec sleep 30")
    errors = collect_workspace_errors(tree, policy_for(tree), version_timeout=1.0)
    assert errors == [".venv/bin/ruff must execute --version within 1 s"]


def test_a_link_in_the_source_tree_is_refused(tree: Path, tmp_path: Path) -> None:
    """A linked file and a linked directory among the sources are reported."""
    (tmp_path / "module.py").write_text("VALUE = 1\n", encoding="utf-8")
    (tree / "src/linked.py").symlink_to(tmp_path / "module.py")
    (tree / "src/package").symlink_to(tmp_path, target_is_directory=True)
    assert collect_workspace_errors(tree, policy_for(tree)) == [
        "symbolic link in the repository: src/linked.py",
        "symbolic link in the repository: src/package",
    ]


def test_another_place_mount_and_file_system_are_refused(tree: Path) -> None:
    """Each part of the policy is compared on its own."""
    mount, filesystem = mount_of(tree)
    policy = WorkspacePolicy(root=tree / "src", mount=tree, filesystem="none", forbidden=(tree.parent,))
    assert collect_workspace_errors(tree, policy) == [
        f"the repository root must be {tree / 'src'}, not {tree}",
        f"the repository lies below the forbidden directory {tree.parent}",
        f"the repository must be on the mount {tree}, not {mount}",
        f"the file system must be none, not {filesystem}",
    ]


def test_a_missing_or_linked_git_directory_is_refused(tree: Path, tmp_path: Path) -> None:
    """The working tree needs its own real .git."""
    (tree / ".git").rename(tmp_path / "gitdir")
    assert collect_workspace_errors(tree, policy_for(tree)) == [".git is missing"]
    (tree / ".git").symlink_to(tmp_path / "gitdir", target_is_directory=True)
    assert ".git must not be a symbolic link" in collect_workspace_errors(tree, policy_for(tree))


def test_a_link_in_the_path_is_refused(tree: Path, tmp_path: Path) -> None:
    """A tree that is reached through a link is reported although it is the right one."""
    (tmp_path / "shortcut").symlink_to(tree.parent, target_is_directory=True)
    errors = collect_workspace_errors(tmp_path / "shortcut" / tree.name, policy_for(tree))
    assert errors == [f"symbolic link in the path: {tmp_path / 'shortcut'}"]


def test_the_policy_file_is_read_in_full(tree: Path) -> None:
    """Every key of the file reaches the policy."""
    mount, filesystem = mount_of(tree)
    policy = load_policy(write_policy(tree, forbidden=["/old"]))
    assert policy == WorkspacePolicy(root=tree, mount=mount, filesystem=filesystem, forbidden=(Path("/old"),))
    assert load_policy(write_policy(tree)).forbidden == ()


@pytest.mark.parametrize(
    ("changes", "reason"),
    [
        ({"mount": None}, "mount must be a non-empty string"),
        ({"filesystem": ""}, "filesystem must be a non-empty string"),
        ({"root": 3}, "root must be a non-empty string"),
        ({"forbidden": "/old"}, "forbidden must be a list of strings"),
        ({"forbidden": [1]}, "forbidden must be a list of strings"),
        ({"forbidden": ["old"]}, "'old' is not an absolute path"),
        ({"root": "code"}, "'code' is not an absolute path"),
        ({"disk": "/data"}, "unknown key disk"),
    ],
)
def test_a_wrong_policy_file_is_refused(
    tree: Path, capsys: pytest.CaptureFixture[str], changes: dict[str, object], reason: str
) -> None:
    """A policy that cannot be applied in full fails the check instead of being skipped."""
    write_policy(tree, **changes)
    assert main(["--root", str(tree)]) == 1
    assert capsys.readouterr().err == f"workspace: {POLICY_FILE}: {reason}\n"


def test_a_file_that_is_not_toml_fails_the_check(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A syntax error and another encoding are refused in the guard's own words."""
    for content in (b"root = \n", b"root = \xff\n"):
        (tree / POLICY_FILE).write_bytes(content)
        assert main(["--root", str(tree)]) == 1
        assert capsys.readouterr().err == f"workspace: {POLICY_FILE}: the file is not valid TOML\n"


def test_a_policy_that_cannot_be_read_fails_the_check(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A policy that exists but cannot be opened is not the same as no policy."""
    (tree / POLICY_FILE).mkdir()
    assert main(["--root", str(tree)]) == 1
    assert capsys.readouterr().err == f"workspace: {POLICY_FILE} or the program findmnt cannot be read\n"


def test_the_command_reports_each_violation(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The command names the violation and fails, and passes again after the repair."""
    write_policy(tree)
    (tree / "target").write_text("", encoding="utf-8")
    assert main(["--root", str(tree)]) == 1
    assert capsys.readouterr().err == "workspace: target must be a directory\n"
    (tree / "target").unlink()
    assert main(["--root", str(tree)]) == 0
    assert capsys.readouterr().out == "the working tree satisfies its location policy\n"


def test_a_tree_without_a_policy_passes(tree: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """A contributor's tree has no policy file and nothing to satisfy."""
    assert main(["--root", str(tree)]) == 0
    assert "no location policy" in capsys.readouterr().out


def test_the_mount_question_can_fail(tree: Path) -> None:
    """A tree whose mount cannot be determined is not a passed check."""
    with pytest.raises(RuntimeError, match="cannot determine the mount of"):
        collect_workspace_errors(tree / "absent", policy_for(tree))


def test_the_policy_file_is_never_tracked() -> None:
    """Git ignores the policy, because it names directories of one machine."""
    ignored = subprocess.run(["git", "check-ignore", "-q", POLICY_FILE], cwd=REPO, check=False)
    assert ignored.returncode == 0
