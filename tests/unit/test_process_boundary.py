# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — tests of the one place that starts another program.
"""The package starts other programs in one module only, and never through a shell."""

from __future__ import annotations

import ast
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2] / "src" / "scpn_mif_core"
BOUNDARY = PACKAGE / "_process.py"

SUBPROCESS_STARTERS = frozenset(
    {"Popen", "call", "check_call", "check_output", "getoutput", "getstatusoutput", "run"},
)
OS_STARTERS = ("exec", "fork", "popen", "posix_spawn", "spawn", "startfile", "system")
ASYNCIO_STARTERS = frozenset({"create_subprocess_exec", "create_subprocess_shell"})


def _starts_program(module: str, name: str) -> bool:
    if module == "subprocess":
        return name in SUBPROCESS_STARTERS
    if module == "os":
        return name.startswith(OS_STARTERS)
    return module == "asyncio" and name in ASYNCIO_STARTERS


def _process_calls(source: str) -> list[int]:
    """Return the lines that name a function which starts a program or ask for a shell."""
    tree = ast.parse(source)
    modules = {
        alias.asname or alias.name: alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    lines: list[int] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module is not None:
            lines.extend(node.lineno for alias in node.names if _starts_program(node.module, alias.name))
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
            if _starts_program(modules.get(node.value.id, ""), node.attr):
                lines.append(node.lineno)
        elif isinstance(node, ast.keyword) and node.arg == "shell":
            lines.append(node.lineno)
    return sorted(lines)


@pytest.mark.parametrize(
    "source",
    [
        "import subprocess\nsubprocess.run(['git'])\n",
        "import subprocess as sp\nsp.Popen(['git'])\n",
        "from os import path\nfrom subprocess import check_output\n",
        "import os\nos.system('git')\n",
        "import os\nos.execv('/bin/true', ['true'])\n",
        "import asyncio\nasyncio.create_subprocess_shell('git')\n",
        "from tools import start\nstart('git', shell=True)\n",
    ],
)
def test_every_way_to_start_a_program_is_recognised(source: str) -> None:
    """The search finds each spelling of a process call on its line."""
    assert _process_calls(source) == [2]


def test_names_that_start_nothing_are_left_alone() -> None:
    """Types and errors of subprocess and ordinary os functions are no process calls."""
    source = "import os\nimport subprocess\nos.getcwd()\nraise subprocess.TimeoutExpired('git', 1.0)\n"
    assert _process_calls(source) == []


def test_only_one_module_of_the_package_starts_a_program() -> None:
    """One call without a shell in the boundary module, none anywhere else."""
    found = {
        path.relative_to(PACKAGE).as_posix(): len(lines)
        for path in sorted(PACKAGE.rglob("*.py"))
        if (lines := _process_calls(path.read_text(encoding="utf-8")))
    }
    assert found == {BOUNDARY.name: 1}
