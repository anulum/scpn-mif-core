# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — contract test: copies of the timing sources of sc-neurocore.
"""The formal timing sources that are copied from sc-neurocore still equal their origin."""

from __future__ import annotations

from itertools import dropwhile
from pathlib import Path

import pytest

from scpn_mif_core.ecosystem import EcosystemReport

pytestmark = [pytest.mark.contract, pytest.mark.sc_neurocore]

ROOT = Path(__file__).resolve().parents[2]
COPIES = ("hdl/formal/timing/timing_assertions.svh", "hdl/formal/timing/timing_wrapper_lib.sv")


def _without_header(path: Path) -> list[str]:
    """Return the lines of a source after its opening comment, which differs between the projects."""
    lines = path.read_text(encoding="utf-8").splitlines()
    return list(dropwhile(lambda line: not line.strip() or line.startswith("//"), lines))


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
def test_a_copied_source_equals_its_origin(ecosystem_report: EcosystemReport, name: str) -> None:
    """Everything after the opening comment is the text that sc-neurocore has now."""
    row = ecosystem_report.require("sc-neurocore-engine")
    if row.source_version is None:
        pytest.skip(f"{row.package} source tree is not present in this checkout")
    copy = _without_header(ROOT / name)
    assert len(copy) > 20
    assert copy == _without_header(Path(ecosystem_report.code_root, row.repo_path, name))
