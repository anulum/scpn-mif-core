# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — tests of the report on the axioms behind the proofs.
"""Tests that no proof file is missing from the report on the axioms.

The report itself runs inside the Lean build. These tests hold what the build
cannot see: a proof file that nobody handed to it.
"""

from __future__ import annotations

import re
from pathlib import Path

from tools.capability_manifest import build_capability_manifest

ROOT = Path(__file__).resolve().parents[2]
LEAN = ROOT / "lean"
REPORT = LEAN / "AxiomReport.lean"


def test_every_module_of_the_library_is_asked_for_its_axioms() -> None:
    """A theorem outside the report could rest on an assumption of its own."""
    modules = {".".join(path.relative_to(LEAN).with_suffix("").parts) for path in (LEAN / "SCPNMIF").rglob("*.lean")}
    asked = set(re.findall(r"`([\w.]+)", REPORT.read_text(encoding="utf-8")))
    assert len(modules) >= 7
    assert asked == modules


def test_no_proof_file_lies_beside_the_library() -> None:
    """The library root and the two files of the report are the only others."""
    beside = {path.name for path in LEAN.glob("*.lean")}
    assert beside == {"SCPNMIF.lean", "AxiomCheck.lean", "AxiomReport.lean"}
    assert "theorem" not in (LEAN / "SCPNMIF.lean").read_text(encoding="utf-8")


def test_the_build_ends_at_a_warning_and_makes_the_report() -> None:
    """Lean only warns about an unfinished proof, so a warning has to count."""
    lakefile = (ROOT / "lakefile.lean").read_text(encoding="utf-8")
    assert "leanOptions := #[⟨`warningAsError, true⟩]" in lakefile
    assert "@[default_target]\nlean_lib AxiomReport where" in lakefile
    workflow = (ROOT / ".github" / "workflows" / "formal.yml").read_text(encoding="utf-8")
    assert 'build-args: "+SCPNMIF:olean AxiomReport"' in workflow


def test_the_report_is_not_counted_as_a_proof() -> None:
    """The public count names the library and its modules, not the question for the axioms."""
    manifest = build_capability_manifest(ROOT)
    counted = set(manifest["capabilities"]["lean_proof_modules"])
    assert "lean/SCPNMIF/PulsedShot.lean" in counted
    assert not counted & {"lean/AxiomCheck.lean", "lean/AxiomReport.lean"}
