#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — working-tree location guard.
"""Check that this working tree lies where its owner's local policy says.

Where a working tree lies is a matter of one machine, not of the project. The
policy is therefore one untracked file, ``.workspace.toml``, in the repository
root. A working tree without that file has no policy, and the check passes.

The file has three required keys and one optional key::

    root = "/data/code/scpn-mif-core"   # the only allowed place of this tree
    mount = "/data"                     # the mount point that must hold it
    filesystem = "ext4"                 # the type of that file system
    forbidden = ["/data/old"]           # directories that must not hold it

With a policy the check also requires a real ``.git`` directory, a complete
``.venv`` with a copied interpreter, dependency and build trees that are real
directories, and no symbolic link in the path or in the source tree.
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tomllib
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
POLICY_FILE = ".workspace.toml"
VIRTUAL_ENVIRONMENT = Path(".venv")
ENVIRONMENT_TOOLS = ("pip", "pytest", "mypy", "ruff", "maturin")
DEPENDENCY_TREES = (
    Path("studio-web/node_modules"),
    Path("node_modules"),
    Path("scpn-mif-rs/target"),
    Path("target"),
)
LINKS_ALLOWED_BELOW = (
    VIRTUAL_ENVIRONMENT,
    *DEPENDENCY_TREES,
    Path("site"),
    Path(".mypy_cache"),
    Path(".pytest_cache"),
    Path("__pycache__"),
)
VERSION_TIMEOUT_S = 10.0


@dataclass(frozen=True)
class WorkspacePolicy:
    """The place that one machine's owner allows for this working tree."""

    root: Path
    mount: Path
    filesystem: str
    forbidden: tuple[Path, ...] = ()


def load_policy(path: Path) -> WorkspacePolicy:
    """Read a policy file.

    Raises
    ------
    ValueError
        If the file is not TOML, a key is missing, unknown or of another type,
        or a directory is not absolute.
    """
    try:
        values = tomllib.loads(path.read_text(encoding="utf-8"))
    except (tomllib.TOMLDecodeError, UnicodeDecodeError) as error:
        raise ValueError(f"{path.name}: the file is not valid TOML") from error
    unknown = sorted(values.keys() - {"root", "mount", "filesystem", "forbidden"})
    if unknown:
        raise ValueError(f"{path.name}: unknown key {', '.join(unknown)}")
    texts: dict[str, str] = {}
    for key in ("root", "mount", "filesystem"):
        value = values.get(key)
        if not isinstance(value, str) or not value:
            raise ValueError(f"{path.name}: {key} must be a non-empty string")
        texts[key] = value
    forbidden = values.get("forbidden", [])
    if not isinstance(forbidden, list) or not all(isinstance(item, str) for item in forbidden):
        raise ValueError(f"{path.name}: forbidden must be a list of strings")
    for place in (texts["root"], texts["mount"], *forbidden):
        if not Path(place).is_absolute():
            raise ValueError(f"{path.name}: {place!r} is not an absolute path")
    return WorkspacePolicy(
        root=Path(texts["root"]),
        mount=Path(texts["mount"]),
        filesystem=texts["filesystem"],
        forbidden=tuple(Path(place) for place in forbidden),
    )


def _mount_of(path: Path) -> tuple[Path, str]:
    """Return the mount point and the file-system type that hold a path."""
    process = subprocess.run(
        ["findmnt", "-T", str(path), "-n", "-o", "TARGET,FSTYPE"], check=False, text=True, capture_output=True
    )
    fields = process.stdout.rsplit(maxsplit=1)
    if process.returncode != 0 or len(fields) != 2:
        raise RuntimeError(f"cannot determine the mount of {path}")
    return Path(fields[0]), fields[1].lower()


def _location_errors(root: Path, policy: WorkspacePolicy) -> list[str]:
    """Report a tree in another place, below a forbidden directory or on another mount."""
    errors: list[str] = []
    place = root.resolve()
    if place != policy.root.resolve():
        errors.append(f"the repository root must be {policy.root}, not {place}")
    errors.extend(
        f"the repository lies below the forbidden directory {directory}"
        for directory in policy.forbidden
        if place.is_relative_to(directory.resolve())
    )
    mount, filesystem = _mount_of(place)
    if mount != policy.mount.resolve():
        errors.append(f"the repository must be on the mount {policy.mount}, not {mount}")
    if filesystem != policy.filesystem:
        errors.append(f"the file system must be {policy.filesystem}, not {filesystem}")
    absolute = root.absolute()
    errors.extend(f"symbolic link in the path: {part}" for part in (absolute, *absolute.parents) if part.is_symlink())
    return errors


def _directory_errors(root: Path, relative: Path, *, required: bool) -> list[str]:
    """Report a tree that is missing although required, a symbolic link or not a directory."""
    path = root / relative
    if path.is_symlink():
        return [f"{relative} must be a real directory, not a symbolic link"]
    if not path.exists():
        return [f"{relative} is missing"] if required else []
    return [] if path.is_dir() else [f"{relative} must be a directory"]


def _version_error(path: Path, name: str, timeout: float) -> str | None:
    """Run ``--version`` and return why the program does not work, if it does not."""
    try:
        process = subprocess.run([str(path), "--version"], check=False, capture_output=True, text=True, timeout=timeout)
    except OSError:
        return f"{name} cannot be started"
    except subprocess.TimeoutExpired:
        return f"{name} must execute --version within {timeout:g} s"
    if process.returncode != 0:
        detail = (process.stderr or process.stdout).strip() or f"exit {process.returncode}"
        return f"{name} must execute --version: {detail}"
    return None


def _environment_errors(root: Path, timeout: float) -> list[str]:
    """Report an incomplete or foreign virtual environment."""
    errors = _directory_errors(root, VIRTUAL_ENVIRONMENT, required=True)
    if errors:
        return errors
    environment = root / VIRTUAL_ENVIRONMENT
    if (environment / "Scripts").exists():
        errors.append(f"{VIRTUAL_ENVIRONMENT} must not use the Windows layout")
    if not (environment / "pyvenv.cfg").is_file():
        errors.append(f"{VIRTUAL_ENVIRONMENT} must contain pyvenv.cfg")
    if (environment / "bin/python").is_symlink():
        errors.append(f"{VIRTUAL_ENVIRONMENT}/bin/python must be a copied interpreter, not a symbolic link")
    for tool in ("python", *ENVIRONMENT_TOOLS):
        path, name = environment / "bin" / tool, f"{VIRTUAL_ENVIRONMENT}/bin/{tool}"
        if not path.exists():
            errors.append(f"{name} is missing")
        elif not os.access(path, os.X_OK):
            errors.append(f"{name} must be executable")
        else:
            error = _version_error(path, name, timeout)
            if error is not None:
                errors.append(error)
    return errors


def _link_errors(root: Path) -> list[str]:
    """Report every symbolic link outside the trees that package managers fill."""
    errors: list[str] = []
    for current, directories, files in root.walk():
        directories[:] = [name for name in directories if (current / name).relative_to(root) not in LINKS_ALLOWED_BELOW]
        errors.extend(
            f"symbolic link in the repository: {(current / name).relative_to(root)}"
            for name in sorted((*directories, *files))
            if (current / name).is_symlink()
        )
    return errors


def collect_workspace_errors(
    root: Path, policy: WorkspacePolicy, *, version_timeout: float = VERSION_TIMEOUT_S
) -> list[str]:
    """Return every violation of a policy by one working tree.

    Parameters
    ----------
    root
        Root of the working tree.
    policy
        Allowed place of the tree.
    version_timeout
        Seconds that each program of the virtual environment has for ``--version``.

    Returns
    -------
    list[str]
        One message for each violation; an empty list means that the tree satisfies the policy.
    """
    errors = _location_errors(root, policy)
    if (root / ".git").is_symlink():
        errors.append(".git must not be a symbolic link")
    elif not (root / ".git").exists():
        errors.append(".git is missing")
    errors.extend(_environment_errors(root, version_timeout))
    for tree in DEPENDENCY_TREES:
        errors.extend(_directory_errors(root, tree, required=False))
    errors.extend(_link_errors(root))
    return errors


def main(argv: Sequence[str] | None = None) -> int:
    """Check one working tree and return 0 when it passes or has no policy, otherwise 1."""
    parser = argparse.ArgumentParser(description=(__doc__ or "").partition("\n")[0])
    parser.add_argument("--root", type=Path, default=REPO_ROOT, help="working tree to check")
    root: Path = parser.parse_args(argv).root
    file = root / POLICY_FILE
    if not file.exists():
        print(f"no {POLICY_FILE}: this working tree has no location policy")
        return 0
    try:
        errors = collect_workspace_errors(root, load_policy(file))
    except OSError:
        errors = [f"{POLICY_FILE} or the program findmnt cannot be read"]
    except (RuntimeError, ValueError) as error:
        errors = [str(error)]
    for message in errors:
        print(f"workspace: {message}", file=sys.stderr)
    if not errors:
        print("the working tree satisfies its location policy")
    return 1 if errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
