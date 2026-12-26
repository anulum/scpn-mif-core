# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — compatibility-matrix generator tests.
"""Tests for the ecosystem compatibility-matrix generator CLI."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tools import generate_compatibility_matrix as gen


def _args(tmp_path: Path) -> list[str]:
    return [
        "--code-root",
        str(tmp_path / "code"),
        "--markdown",
        str(tmp_path / "matrix.md"),
        "--json",
        str(tmp_path / "matrix.json"),
    ]


def test_main_writes_both_artifacts(tmp_path: Path) -> None:
    """The generator writes the Markdown and JSON matrices."""
    assert gen.main(_args(tmp_path)) == 0
    assert (tmp_path / "matrix.md").read_text(encoding="utf-8")
    assert (tmp_path / "matrix.json").read_text(encoding="utf-8")


def test_main_check_passes_after_generation(tmp_path: Path) -> None:
    """The check passes right after generation."""
    assert gen.main(_args(tmp_path)) == 0
    assert gen.main([*_args(tmp_path), "--check"]) == 0


def test_main_check_reports_stale_when_missing(tmp_path: Path) -> None:
    """The check fails when the matrices are missing."""
    assert gen.main([*_args(tmp_path), "--check"]) == 1


def test_main_check_reports_stale_when_markdown_diverges(tmp_path: Path) -> None:
    """The check fails when the Markdown matrix changed."""
    assert gen.main(_args(tmp_path)) == 0
    (tmp_path / "matrix.md").write_text("tampered\n", encoding="utf-8")
    assert gen.main([*_args(tmp_path), "--check"]) == 1


def test_main_check_keeps_the_time_of_the_tracked_matrix(tmp_path: Path) -> None:
    """The check renders with the time stored in the JSON matrix, not with the present one."""
    assert gen.main(_args(tmp_path)) == 0
    now = json.loads((tmp_path / "matrix.json").read_text(encoding="utf-8"))["generated_at_utc"]
    for name in ("matrix.md", "matrix.json"):
        path = tmp_path / name
        text = path.read_text(encoding="utf-8")
        assert now in text
        path.write_text(text.replace(now, "2026-06-22T13:00:00+00:00"), encoding="utf-8")
    assert gen.main([*_args(tmp_path), "--check"]) == 0


@pytest.mark.parametrize("text", ["{not json", '{"generated_at_utc": 123}', "{}"])
def test_main_check_reports_a_json_matrix_without_a_usable_time(tmp_path: Path, text: str) -> None:
    """An unreadable JSON matrix or one without a time is stale."""
    assert gen.main(_args(tmp_path)) == 0
    (tmp_path / "matrix.json").write_text(text, encoding="utf-8")
    assert gen.main([*_args(tmp_path), "--check"]) == 1
