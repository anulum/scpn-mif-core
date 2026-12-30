# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — the architecture summary agrees with the source tree.
"""The architecture summary names real places and the real use of sibling packages."""

from __future__ import annotations

import ast
import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "src" / "scpn_mif_core"
SUMMARY = (ROOT / "ARCHITECTURE.md").read_text(encoding="utf-8")
SIBLINGS = {
    "scpn_control": "scpn-control",
    "scpn_fusion": "scpn-fusion",
    "sc_neurocore": "sc-neurocore",
    "scpn_phase_orchestrator": "scpn-phase-orchestrator",
    "scpn_quantum_control": "scpn-quantum-control",
    "scpn_studio_platform": "scpn-studio-platform",
}


def _rows(heading: str) -> list[list[str]]:
    """Return the cells of the table below one heading, without its two head lines."""
    section = SUMMARY.split(f"## {heading}\n", 1)[1].split("\n## ", 1)[0]
    lines = [line for line in section.splitlines() if line.startswith("|")]
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in lines[2:]]


def _imported(node: ast.AST) -> str | None:
    """Return the sibling distribution that one statement imports, if it does."""
    name: object = None
    if isinstance(node, ast.ImportFrom):
        name = node.module
    elif isinstance(node, ast.Import):
        name = node.names[0].name
    elif isinstance(node, ast.Call) and ast.unparse(node.func) == "importlib.import_module":
        name = node.args[0].value if isinstance(node.args[0], ast.Constant) else None
    return SIBLINGS.get(name.split(".")[0]) if isinstance(name, str) else None


def _users() -> dict[str, set[str]]:
    """Return which modules or subpackages import each sibling anywhere in their code."""
    users: dict[str, set[str]] = {}
    for path in SOURCE.rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            sibling = _imported(node)
            if sibling is not None:
                users.setdefault(sibling, set()).add(path.relative_to(SOURCE).with_suffix("").as_posix())
    return users


def test_every_named_place_exists() -> None:
    """Each path in the table of parts is in the repository."""
    cells = [row[1] for row in _rows("Parts")]
    named = [place for cell in cells for place in re.findall(r"`([^`]+)`", cell)]
    assert len(named) > len(cells)
    for place in named:
        prefix, braces, names = place.partition("{")
        for part in names.rstrip("}").split(",") if braces else [""]:
            assert (ROOT / prefix / part).exists(), place


def test_the_table_of_siblings_is_the_use_in_the_code() -> None:
    """Every module that imports a sibling is named with it, and no other one is."""
    table = {
        sibling: set(re.findall(r"`([^`]+)`", row[2]))
        for row in _rows("Dependencies on sibling packages")
        for sibling in re.findall(r"`([^`]+)`", row[0])
    }
    assert set(table) == set(SIBLINGS.values())
    users = _users()
    for sibling, named in table.items():
        modules = users.get(sibling, set())
        places = {place.replace(".", "/") for place in named}
        assert all(any(m == p or m.startswith(f"{p}/") for p in places) for m in modules), sibling
        assert all(any(m == p or m.startswith(f"{p}/") for m in modules) for p in places), sibling


def test_only_the_studio_part_loads_a_sibling_at_import() -> None:
    """A statement at the top of a module imports a sibling only below ``studio``."""
    loading = {
        path.relative_to(SOURCE).parts[0]
        for path in SOURCE.rglob("*.py")
        for node in ast.parse(path.read_text(encoding="utf-8")).body
        if _imported(node) is not None
    }
    assert loading == {"studio"}


def test_the_extras_are_those_of_the_project_file() -> None:
    """Each sibling stands with the extra that installs it."""
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]
    declared = {
        re.split(r"[<>=]", requirement, maxsplit=1)[0]: extra
        for extra in ("ecosystem", "studio")
        for requirement in project["optional-dependencies"][extra]
    }
    named = {
        sibling: row[1].strip("`")
        for row in _rows("Dependencies on sibling packages")
        for sibling in re.findall(r"`([^`]+)`", row[0])
    }
    assert named == declared
