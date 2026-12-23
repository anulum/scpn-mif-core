# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — machine-independence test of the public files.
"""No tracked file locates itself, a tool or a sibling on the machine of its author."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
# A home directory of a named user, or a removable or shared disk.
MACHINE_PATH = re.compile(rb"/(?:home|Users|media|mnt)/[A-Za-z0-9_][\w.-]*/")
# Paths inside a hosted runner or a container image are the same for everybody.
SHARED_MACHINES = (b"/home/runner/", b"/home/vscode/", b"/home/mif/")


def machine_paths(content: bytes) -> list[str]:
    """Return each path that exists on one machine only."""
    found = {match.group().rstrip(b"/") + b"/" for match in MACHINE_PATH.finditer(content)}
    return sorted(path.decode() for path in found if path not in SHARED_MACHINES)


def test_no_tracked_file_names_a_directory_of_one_machine() -> None:
    """Every tracked text or data file can be read on another machine without a dead path."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=REPO, check=True, capture_output=True).stdout
    files = [REPO / name for name in listed.decode("utf-8").split("\0") if name]
    assert len(files) > 100
    # A deletion that is not staged yet is still listed.
    found = {str(path.relative_to(REPO)): machine_paths(path.read_bytes()) for path in files if path.is_file()}
    assert {name: paths for name, paths in found.items() if paths} == {}


# The examples are put together here, so that this file itself names no such place.
HOME, DISK = "/home/" + "someone/", "/media/" + "disk/"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        (f'JULIA = "{HOME}.juliaup/bin/julia"', [HOME]),
        (f"root: {DISK}DATA/code, again {DISK}DATA, home {HOME}", [HOME, DISK]),
        ("/home/runner/work and /home/vscode/.cache", []),
        ("https://example.org/home/ and $HOME/.pixi", []),
    ],
)
def test_the_rule_finds_machine_paths_only(text: str, expected: list[str]) -> None:
    """A user's home and a named disk are found; runner, container and variable paths are not."""
    assert machine_paths(text.encode()) == expected
