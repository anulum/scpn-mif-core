# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — tests that no JSON writer accepts NaN or an infinity.
"""Tests that no JSON of the repository holds NaN or an infinity.

Python writes both by default, and no other reader has to accept them.
"""

from __future__ import annotations

import ast
import math
from pathlib import Path

import pytest

from scpn_mif_core.evidence import content_digest

ROOT = Path(__file__).resolve().parents[2]
WRITING = ("src", "tools", "campaigns", "bench")


def _calls(tree: ast.AST) -> list[ast.Call]:
    """Return the calls of ``json.dump`` and ``json.dumps``."""
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr in {"dump", "dumps"}
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "json"
    ]


def test_every_writer_refuses_a_number_that_json_does_not_know() -> None:
    """Each call states ``allow_nan=False``, and no module renames the writers."""
    found = 0
    for path in sorted(path for folder in WRITING for path in (ROOT / folder).rglob("*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            assert not (isinstance(node, ast.ImportFrom) and node.module == "json"), path
            if isinstance(node, ast.Import):
                assert not [one for one in node.names if one.name == "json" and one.asname], path
        for call in _calls(tree):
            found += 1
            stated = {word.arg: ast.unparse(word.value) for word in call.keywords}
            assert stated.get("allow_nan") == "False", f"{path.relative_to(ROOT)}:{call.lineno}"
    assert found >= 30


@pytest.mark.parametrize("value", [math.nan, math.inf, -math.inf])
def test_a_digest_is_not_made_of_a_number_that_json_does_not_know(value: float) -> None:
    """The digest of a record stands for text that every reader can form again."""
    assert content_digest({"energy_J": 1.5}).startswith("sha256:")
    with pytest.raises(ValueError, match="not JSON compliant"):
        content_digest({"energy_J": value})
