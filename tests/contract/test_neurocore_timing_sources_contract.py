# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — contract test: copies of the timing sources of sc-neurocore.
"""The formal timing sources that are copied from sc-neurocore still equal their origin."""

from __future__ import annotations

import hashlib
from itertools import dropwhile
from pathlib import Path

import pytest

from scpn_mif_core.ecosystem import EcosystemReport

pytestmark = [pytest.mark.contract, pytest.mark.sc_neurocore]

ROOT = Path(__file__).resolve().parents[2]
COPIES = {
    "hdl/formal/timing/timing_assertions.svh": "994e59c3cafa089ed45fd186804f47a1eb09bfdb669183bb4237506ab52964e3",
    "hdl/formal/timing/timing_wrapper_lib.sv": "f53c8fe70ea36c8ab3cc99b9cdb9c4d054f299ce23895d019726f426e0638ee6",
}
"""Each copied source and the SHA-256 of its text after the opening comment, as sc-neurocore has it."""


def _without_header(path: Path) -> list[str]:
    """Return the lines of a source after its opening comment, which differs between the projects."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return list(dropwhile(lambda line: not line.strip() or line.startswith("//"), lines))


def _digest(lines: list[str]) -> str:
    """Return the SHA-256 of the lines, joined by line feeds."""
    return hashlib.sha256("\n".join(lines).encode()).hexdigest()


def test_every_copied_source_is_compared() -> None:
    """No other hardware source calls itself a copy."""
    sources = {path.relative_to(ROOT): path for path in (ROOT / "hdl").rglob("*.sv*") if path.is_file()}
    copied = [
        name.as_posix()
        for name, path in sorted(sources.items())
        # The proofs leave copies of their sources in a directory that Git ignores.
        if "build" not in name.parts and "// SYNC-STATE: mirror" in path.read_text(encoding="utf-8").splitlines()
    ]
    assert copied == list(COPIES)


@pytest.mark.parametrize("name", COPIES)
def test_a_copied_source_is_the_recorded_text(name: str) -> None:
    """An edit of a copy is seen in every checkout, with sc-neurocore beside it or not."""
    assert _digest(_without_header(ROOT / name)) == COPIES[name]


def test_the_origin_still_has_the_recorded_text(ecosystem_report: EcosystemReport) -> None:
    """Every origin that lies beside this checkout is compared; the nightly run always has it there."""
    row = ecosystem_report.require("sc-neurocore-engine")
    origins = {name: Path(ecosystem_report.code_root, row.repo_path, name) for name in COPIES}
    present = {name: _digest(_without_header(path)) for name, path in origins.items() if path.is_file()}
    assert present == (COPIES if row.source_version is not None else {})
