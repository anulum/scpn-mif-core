# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — dynamic ecosystem compatibility tests.
"""Tests for the dynamic sibling compatibility matrix."""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

import pytest

from scpn_mif_core import ecosystem as ecosystem_module
from scpn_mif_core.ecosystem import (
    SIBLINGS,
    STATUS_BLOCKED_RUNTIME,
    STATUS_BLOCKED_SURFACE,
    STATUS_DEFERRED,
    STATUS_MISSING_REPO,
    STATUS_READY,
    STATUS_READY_WITH_BLOCKERS,
    STATUS_READY_WITH_HARDWARE_GATE,
    EcosystemReport,
    SiblingReport,
    SurfaceReport,
    SurfaceSpec,
    compatibility_report_json,
    default_code_root,
    generate_ecosystem_report,
    render_compatibility_matrix,
    sibling_checkout,
)


def _prepend_to_package(repo: Path, package: str, code: str) -> None:
    """Let the package of a written sibling run ``code`` first when it is imported."""
    source = repo / "src" / package / "__init__.py"
    source.write_text(code + source.read_text(encoding="utf-8"), encoding="utf-8")


def test_dynamic_ecosystem_report_reads_versions_and_surfaces(tmp_path: Path) -> None:
    """The report reads each sibling's version and surfaces and grades its status."""
    _write_fake_neurocore(tmp_path)
    _write_fake_phase(tmp_path)
    _write_fake_control(tmp_path)
    _write_fake_fusion(tmp_path)
    _write_fake_quantum(tmp_path)

    report = generate_ecosystem_report(tmp_path, generated_at_utc="2026-06-14T00:00:00+00:00")
    rows = report.by_key()

    assert rows["sc-neurocore-engine"].source_version == "3.15.25"
    assert rows["sc-neurocore-engine"].status == STATUS_READY_WITH_HARDWARE_GATE
    assert rows["scpn-phase-orchestrator"].status == STATUS_READY
    assert rows["scpn-control"].status == STATUS_READY
    assert rows["scpn-fusion-core"].status == STATUS_READY_WITH_BLOCKERS
    assert rows["scpn-quantum-control"].status == STATUS_DEFERRED
    assert rows["scpn-quantum-control"].surfaces[0].status == STATUS_READY
    assert rows["scpn-quantum-control"].surfaces[1].status == STATUS_DEFERRED
    assert rows["scpn-quantum-control"].symbols_present is False
    assert rows["scpn-quantum-control"].integration_gated is True
    assert rows["scpn-quantum-control"].evidence_blocked is False
    assert rows["scpn-fusion-core"].symbols_present is True
    assert rows["scpn-fusion-core"].integration_gated is False
    assert rows["scpn-fusion-core"].evidence_blocked is True
    assert rows["sc-neurocore-engine"].evidence_blocked is True

    markdown = render_compatibility_matrix(report)
    json_text = compatibility_report_json(report)

    assert "Static equality pins are not the compatibility authority." in markdown
    assert "| Symbols present | Integration gated | Evidence blocked |" in markdown
    assert "`scpn-fusion` | `3.9.10`" in markdown
    assert '"generated_at_utc": "2026-06-14T00:00:00+00:00"' in json_text
    assert '"symbols_present": false' in json_text
    assert '"integration_gated": true' in json_text
    assert '"evidence_blocked": true' in json_text


def _write_pyproject(repo: Path, name: str, version: str) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n',
        encoding="utf-8",
    )


def _write_init(repo: Path, package: str, version: str) -> Path:
    package_dir = repo / "src" / package
    package_dir.mkdir(parents=True, exist_ok=True)
    package_dir.joinpath("__init__.py").write_text(f'__version__ = "{version}"\n', encoding="utf-8")
    return package_dir


def _write_fake_neurocore(root: Path) -> None:
    repo = root / "SC-NEUROCORE"
    _write_pyproject(repo, "sc-neurocore", "3.15.25")
    _write_init(repo, "sc_neurocore", "3.15.25")
    hardware = repo / "docs" / "hardware"
    hardware.mkdir(parents=True, exist_ok=True)
    hardware.joinpath("adc_to_spike_quantiser.md").write_text("ADC-to-spike Q8.8 AER\n", encoding="utf-8")
    hardware.joinpath("ultrascale_plus.md").write_text("UltraScale+ SystemVerilog Vivado\n", encoding="utf-8")


def _write_fake_phase(root: Path) -> None:
    repo = root / "SCPN-PHASE-ORCHESTRATOR"
    _write_pyproject(repo, "scpn-phase-orchestrator", "0.8.0")
    _write_init(repo, "scpn_phase_orchestrator", "0.8.0")
    _write_source(repo, "coupling/spatial_modulator.py", "class SpatialCouplingModulator: pass\n")
    _write_source(repo, "upde/moving_frame.py", "class DopplerEngine: pass\nclass MovingFrameUPDEEngine: pass\n")
    _write_source(
        repo, "monitor/merge_window.py", "class MergeWindowMonitor: pass\nclass MergeWindowToleranceProfile: pass\n"
    )


def _write_fake_control(root: Path) -> None:
    repo = root / "SCPN-CONTROL"
    _write_pyproject(repo, "scpn-control", "0.20.7")
    _write_init(repo, "scpn_control", "0.20.7")
    module_dir = repo / "src" / "scpn_control" / "control"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_dir.joinpath("__init__.py").write_text("", encoding="utf-8")
    module_dir.joinpath("capacitor_bank.py").write_text(
        "\n".join(
            [
                "class CapacitorBank: pass",
                "class CapacitorBankSpec: pass",
                "class CapacitorBankState: pass",
                "class EnergyReport: pass",
                "class PulseSpec: pass",
                "class RLCRegime: pass",
                "def free_response(): pass",
            ]
        ),
        encoding="utf-8",
    )


def _write_fake_fusion(root: Path) -> None:
    repo = root / "SCPN-FUSION-CORE"
    _write_pyproject(repo, "scpn-fusion", "3.9.10")
    _write_init(repo, "scpn_fusion", "3.9.10")
    repo.joinpath("src/scpn_fusion/core.py").write_text(
        "\n".join(
            [
                "class RigidRotorFRCInputs: pass",
                "def solve_frc_equilibrium(): pass",
                "class HallMHDPulsedConfig: pass",
                "def initial_hall_mhd_pulsed_state(): pass",
                "def step_hall_mhd_pulsed(): pass",
                "def run_hall_mhd_pulsed(): pass",
                "def ono_fig4_acceptance_status(): return 'blocked_missing_public_digitised_reference'",
                "def gkeyll_small_hall_acceptance_status(): return 'ready'",
                "def solve_flux_evolution_nonadiabatic(): pass",
                "class MRTISpectrumTracker: pass",
                "def mrti_growth_rate(): pass",
                "def track_mrti_from_pulsed_compression(): pass",
                "def frc_tilt_growth_rate(): pass",
                "def tilt_mode_report(): pass",
                "def tilt_mode_trajectory_from_pulsed_compression(): pass",
                "def belova_table1_acceptance_status(): return 'ready'",
                "class PulsedCompressionConfig: pass",
                "def initial_pulsed_compression_state(): pass",
                "def step_pulsed_compression(): pass",
                "def run_pulsed_compression(): pass",
                "def slough_fig5_acceptance_status(): return 'ready'",
                "def faraday_back_emf(): pass",
                "def faraday_trajectory_from_pulsed_compression(): pass",
                "def integrated_recovery_energy(): pass",
            ]
        ),
        encoding="utf-8",
    )


def _write_fake_quantum(root: Path) -> None:
    repo = root / "SCPN-QUANTUM-CONTROL"
    _write_pyproject(repo, "scpn-quantum-control", "0.9.11")
    _write_init(repo, "scpn_quantum_control", "0.9.11")
    _write_source(repo, "control/qaoa_mpc.py", "class QAOA_MPC: pass\n", package="scpn_quantum_control")


def _write_source(repo: Path, relative: str, text: str, *, package: str = "scpn_phase_orchestrator") -> None:
    path = repo / "src" / package / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_require_raises_descriptive_keyerror_for_unknown_row(tmp_path: Path) -> None:
    """An unknown row is refused with its name."""
    report = generate_ecosystem_report(tmp_path, generated_at_utc="2026-06-14T00:00:00+00:00")
    with pytest.raises(KeyError, match="no row for 'does-not-exist'"):
        report.require("does-not-exist")


def test_failed_surfaces_lists_only_non_ready_surfaces() -> None:
    """Failed surfaces list only those not ready."""
    ready = SurfaceReport("a", STATUS_READY, "ok")
    blocked = SurfaceReport("b", STATUS_BLOCKED_SURFACE, "missing")
    row = SiblingReport(
        key="k",
        package="p",
        module="m",
        repo_path="/tmp/p",
        role="r",
        lane="l",
        current_gate=True,
        source_version="1.0.0",
        import_version="1.0.0",
        import_status="ok",
        import_detail="imported",
        status=STATUS_BLOCKED_SURFACE,
        surfaces=(ready, blocked),
        notes=(),
    )
    assert row.failed_surfaces == (blocked,)


def test_absent_sibling_repositories_are_reported_as_missing(tmp_path: Path) -> None:
    """An absent sibling is reported missing with no version or surfaces."""
    report = generate_ecosystem_report(tmp_path, generated_at_utc="2026-06-14T00:00:00+00:00")
    for row in report.siblings:
        assert row.status == STATUS_MISSING_REPO
        assert row.source_version is None
        assert row.import_status == "missing"
        assert row.surfaces == ()
        assert row.symbols_present is False
        assert row.integration_gated is True
        assert row.evidence_blocked is False


def test_pyproject_absent_yields_no_source_version(tmp_path: Path) -> None:
    """Without pyproject.toml there is no source version."""
    repo = tmp_path / "SCPN-CONTROL"
    _write_init(repo, "scpn_control", "0.20.7")  # module but no pyproject.toml
    report = generate_ecosystem_report(tmp_path, generated_at_utc="2026-06-14T00:00:00+00:00")
    assert report.require("scpn-control").source_version is None


def test_poetry_style_version_is_read(tmp_path: Path) -> None:
    """A Poetry version is read."""
    repo = tmp_path / "SCPN-CONTROL"
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text(
        '[tool.poetry]\nname = "scpn-control"\nversion = "9.8.7"\n', encoding="utf-8"
    )
    _write_init(repo, "scpn_control", "9.8.7")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version == "9.8.7"


def test_generic_surface_missing_file_blocks_the_row(tmp_path: Path) -> None:
    """A missing surface file blocks the row."""
    repo = tmp_path / "SCPN-PHASE-ORCHESTRATOR"
    _write_pyproject(repo, "scpn-phase-orchestrator", "0.8.0")
    _write_init(repo, "scpn_phase_orchestrator", "0.8.0")
    # Only one of the three required surface files exists.
    _write_source(repo, "coupling/spatial_modulator.py", "class SpatialCouplingModulator: pass\n")
    row = generate_ecosystem_report(tmp_path).require("scpn-phase-orchestrator")
    assert row.status == STATUS_BLOCKED_SURFACE
    assert any("missing file" in s.detail for s in row.failed_surfaces)


def test_generic_surface_missing_token_blocks_the_row(tmp_path: Path) -> None:
    """A missing surface token blocks the row."""
    repo = tmp_path / "SCPN-PHASE-ORCHESTRATOR"
    _write_pyproject(repo, "scpn-phase-orchestrator", "0.8.0")
    _write_init(repo, "scpn_phase_orchestrator", "0.8.0")
    _write_source(repo, "coupling/spatial_modulator.py", "class SpatialCouplingModulator: pass\n")
    _write_source(repo, "upde/moving_frame.py", "class DopplerEngine: pass\n")  # MovingFrameUPDEEngine missing
    _write_source(
        repo, "monitor/merge_window.py", "class MergeWindowMonitor: pass\nclass MergeWindowToleranceProfile: pass\n"
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-phase-orchestrator")
    assert row.status == STATUS_BLOCKED_SURFACE
    assert any("missing tokens" in s.detail for s in row.failed_surfaces)


def test_control_module_missing_symbols_blocks_surface(tmp_path: Path) -> None:
    """Missing CONTROL symbols block the surface."""
    repo = tmp_path / "SCPN-CONTROL"
    _write_pyproject(repo, "scpn-control", "0.20.7")
    _write_init(repo, "scpn_control", "0.20.7")
    module_dir = repo / "src" / "scpn_control" / "control"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_dir.joinpath("__init__.py").write_text("", encoding="utf-8")
    module_dir.joinpath("capacitor_bank.py").write_text("class CapacitorBank: pass\n", encoding="utf-8")
    row = generate_ecosystem_report(tmp_path).require("scpn-control")
    assert row.status == STATUS_BLOCKED_SURFACE
    assert any("missing symbols" in s.detail for s in row.surfaces)


def test_control_module_import_error_blocks_runtime(tmp_path: Path) -> None:
    """A CONTROL import error blocks the runtime surface."""
    repo = tmp_path / "SCPN-CONTROL"
    _write_pyproject(repo, "scpn-control", "0.20.7")
    _write_init(repo, "scpn_control", "0.20.7")
    module_dir = repo / "src" / "scpn_control" / "control"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_dir.joinpath("__init__.py").write_text("", encoding="utf-8")
    module_dir.joinpath("capacitor_bank.py").write_text("import this_module_does_not_exist_xyz\n", encoding="utf-8")
    row = generate_ecosystem_report(tmp_path).require("scpn-control")
    assert any(s.status == STATUS_BLOCKED_RUNTIME for s in row.surfaces)


def test_fusion_contract_missing_symbols_blocks_surface(tmp_path: Path) -> None:
    """Missing FUSION contract symbols block the surface."""
    repo = tmp_path / "SCPN-FUSION-CORE"
    _write_pyproject(repo, "scpn-fusion", "3.9.10")
    _write_init(repo, "scpn_fusion", "3.9.10")
    repo.joinpath("src/scpn_fusion/core.py").write_text("# no FUS-C symbols\n", encoding="utf-8")
    row = generate_ecosystem_report(tmp_path).require("scpn-fusion-core")
    assert row.status == STATUS_BLOCKED_SURFACE
    assert any("missing symbols" in s.detail for s in row.surfaces)


def test_runtime_version_mismatch_is_recorded_as_a_note(tmp_path: Path) -> None:
    """A runtime version that differs from the source version is noted."""
    repo = tmp_path / "SCPN-CONTROL"
    _write_pyproject(repo, "scpn-control", "0.20.7")
    _write_init(repo, "scpn_control", "9.9.9")  # runtime __version__ differs from source pyproject
    module_dir = repo / "src" / "scpn_control" / "control"
    module_dir.mkdir(parents=True, exist_ok=True)
    module_dir.joinpath("__init__.py").write_text("", encoding="utf-8")
    module_dir.joinpath("capacitor_bank.py").write_text(
        "\n".join(
            f"class {name}: pass" if not name.startswith("free") else f"def {name}(): pass"
            for name in (
                "CapacitorBank",
                "CapacitorBankSpec",
                "CapacitorBankState",
                "EnergyReport",
                "PulseSpec",
                "RLCRegime",
                "free_response",
            )
        ),
        encoding="utf-8",
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-control")
    assert any("9.9.9" in note and "0.20.7" in note for note in row.notes)


def test_default_code_root_honours_environment_override(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The environment variable overrides the default code root."""
    from scpn_mif_core.ecosystem import default_code_root

    monkeypatch.setenv("SCPN_MIF_ECOSYSTEM_ROOT", str(tmp_path))
    monkeypatch.delenv("GOTM_CODE_ROOT", raising=False)
    assert default_code_root() == tmp_path.resolve()


def test_runtime_import_preserves_existing_pythonpath(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The runtime import keeps an existing PYTHONPATH."""
    monkeypatch.setenv("PYTHONPATH", str(tmp_path))
    _write_fake_control(tmp_path)
    row = generate_ecosystem_report(tmp_path).require("scpn-control")
    assert row.import_status == "ok"


def test_isolated_sibling_timeout_is_reported_instead_of_crashing(tmp_path: Path) -> None:
    """A sibling whose import does not come back is ended and reported as a failed import."""
    _write_fake_control(tmp_path)
    _prepend_to_package(tmp_path / "SCPN-CONTROL", "scpn_control", "import time\ntime.sleep(600)\n")
    row = generate_ecosystem_report(tmp_path, inspection_timeout_s=0.5).require("scpn-control")
    assert row.import_status == "error"
    assert row.import_detail == "isolated sibling inspection timed out after 0.5 seconds"
    assert row.status == STATUS_BLOCKED_RUNTIME


def test_render_handles_rows_without_notes() -> None:
    """Rendering rows without notes omits the notes and still gives JSON."""
    row = SiblingReport(
        key="scpn-control",
        package="scpn-control",
        module="scpn_control",
        repo_path="/tmp/x",
        role="r",
        lane="l",
        current_gate=True,
        source_version="1.0.0",
        import_version="1.0.0",
        import_status="ok",
        import_detail="imported",
        status=STATUS_READY,
        surfaces=(SurfaceReport("s", STATUS_READY, "ok"),),
        notes=(),
    )
    report = EcosystemReport(generated_at_utc="2026-06-14T00:00:00+00:00", code_root="/tmp", siblings=(row,))
    markdown = render_compatibility_matrix(report)
    assert "Notes:" not in markdown
    assert compatibility_report_json(report).strip().startswith("{")


def test_code_root_of_side_by_side_and_grouped_checkouts(tmp_path: Path) -> None:
    """The code root is the parent of the tree, or the parent of the group that holds it."""
    assert default_code_root(tmp_path / "SCPN-MIF-CORE") == tmp_path
    assert default_code_root(tmp_path / "reactors" / "repositories" / "SCPN-MIF-CORE") == tmp_path


def test_code_root_without_settings_is_that_of_this_tree() -> None:
    """Without an argument and without the variables, the tree of the module decides."""
    names = ("SCPN_MIF_ECOSYSTEM_ROOT", "GOTM_CODE_ROOT")
    settings = {name: os.environ.pop(name) for name in names if name in os.environ}
    try:
        answer = default_code_root()
    finally:
        os.environ.update(settings)
    assert answer == default_code_root(Path(ecosystem_module.__file__).resolve().parents[2])


def test_a_sibling_lies_beside_or_in_a_group(tmp_path: Path) -> None:
    """The side-by-side checkout wins, a grouped one is found, and an absent one is named beside."""
    beside = tmp_path / "SCPN-CONTROL"
    grouped = tmp_path / "control" / "repositories" / "SCPN-CONTROL"
    assert sibling_checkout(tmp_path, "SCPN-CONTROL") == beside
    grouped.mkdir(parents=True)
    assert sibling_checkout(tmp_path, "SCPN-CONTROL") == grouped
    beside.mkdir()
    assert sibling_checkout(tmp_path, "SCPN-CONTROL") == beside


def test_a_leftover_directory_does_not_hide_the_moved_repository(tmp_path: Path) -> None:
    """A directory without a project gives way to the grouped repository, until it is a project itself."""
    beside = tmp_path / "SCPN-CONTROL"
    grouped = tmp_path / "control" / "repositories" / "SCPN-CONTROL"
    (beside / "studio-web").mkdir(parents=True)
    _write_pyproject(grouped, "scpn-control", "0.25.0")
    assert sibling_checkout(tmp_path, "SCPN-CONTROL") == grouped
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version == "0.25.0"
    _write_pyproject(beside, "scpn-control", "0.26.0")
    assert sibling_checkout(tmp_path, "SCPN-CONTROL") == beside


def test_a_sibling_in_two_groups_is_refused(tmp_path: Path) -> None:
    """Two grouped checkouts of one repository are never chosen between silently."""
    for group in ("first", "second"):
        (tmp_path / group / "repositories" / "SCPN-CONTROL").mkdir(parents=True)
    with pytest.raises(ValueError, match="SCPN-CONTROL is checked out in 2 groups"):
        generate_ecosystem_report(tmp_path)


def test_a_written_report_names_no_directory_of_the_machine(tmp_path: Path) -> None:
    """Paths are relative to the code root, also in the text of an import that failed."""
    _write_fake_neurocore(tmp_path / "neuro" / "repositories")
    _write_fake_control(tmp_path)
    broken = tmp_path / "SCPN-PHASE-ORCHESTRATOR"
    _write_fake_phase(tmp_path)
    (broken / "src/scpn_phase_orchestrator/__init__.py").write_text("import absent_module\n", encoding="utf-8")

    report = generate_ecosystem_report(tmp_path)
    rows = report.by_key()

    assert report.code_root == str(tmp_path.resolve())
    assert rows["sc-neurocore-engine"].repo_path == "neuro/repositories/SC-NEUROCORE"
    assert rows["sc-neurocore-engine"].import_detail == "imported from SC-NEUROCORE/src/sc_neurocore/__init__.py"
    assert rows["scpn-control"].repo_path == "SCPN-CONTROL"
    assert rows["scpn-phase-orchestrator"].import_status == "error"
    assert "absent_module" in rows["scpn-phase-orchestrator"].import_detail
    for written in (compatibility_report_json(report), render_compatibility_matrix(report)):
        assert str(tmp_path) not in written
        assert str(Path.home()) not in written
        assert str(Path(sys.prefix)) not in written


def test_non_string_project_version_falls_through_to_poetry(tmp_path: Path) -> None:
    """A non-string project version falls back to the Poetry version."""
    repo = tmp_path / "SCPN-CONTROL"
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text(
        '[project]\nname = "scpn-control"\nversion = 123\n\n[tool.poetry]\nversion = "7.7.7"\n',
        encoding="utf-8",
    )
    _write_init(repo, "scpn_control", "7.7.7")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version == "7.7.7"


def test_pyproject_without_any_version_yields_no_source_version(tmp_path: Path) -> None:
    """A pyproject without a version gives none."""
    repo = tmp_path / "SCPN-CONTROL"
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text('[project]\nname = "scpn-control"\n', encoding="utf-8")
    _write_init(repo, "scpn_control", "0.0.0")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version is None


def test_pyproject_with_non_mapping_poetry_table_yields_no_version(tmp_path: Path) -> None:
    """A non-table Poetry section gives no version."""
    repo = tmp_path / "SCPN-CONTROL"
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text('[tool]\npoetry = "not-a-table"\n', encoding="utf-8")
    _write_init(repo, "scpn_control", "0.0.0")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version is None


def test_pyproject_with_non_string_poetry_version_yields_no_version(tmp_path: Path) -> None:
    """A non-string Poetry version gives none."""
    repo = tmp_path / "SCPN-CONTROL"
    repo.mkdir(parents=True, exist_ok=True)
    repo.joinpath("pyproject.toml").write_text("[tool.poetry]\nversion = 456\n", encoding="utf-8")
    _write_init(repo, "scpn_control", "0.0.0")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").source_version is None


def test_runtime_import_failure_blocks_runtime_and_records_note(tmp_path: Path) -> None:
    """A runtime import failure blocks the row and adds a non-authoritative note."""
    repo = tmp_path / "SCPN-PHASE-ORCHESTRATOR"
    _write_pyproject(repo, "scpn-phase-orchestrator", "0.8.0")
    package_dir = repo / "src" / "scpn_phase_orchestrator"
    package_dir.mkdir(parents=True, exist_ok=True)
    package_dir.joinpath("__init__.py").write_text("raise RuntimeError('import boom')\n", encoding="utf-8")
    # Source surfaces are all present, so the row reduces purely to the runtime block.
    _write_source(repo, "coupling/spatial_modulator.py", "class SpatialCouplingModulator: pass\n")
    _write_source(repo, "upde/moving_frame.py", "class DopplerEngine: pass\nclass MovingFrameUPDEEngine: pass\n")
    _write_source(
        repo, "monitor/merge_window.py", "class MergeWindowMonitor: pass\nclass MergeWindowToleranceProfile: pass\n"
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-phase-orchestrator")
    assert row.import_status == "error"
    assert all(surface.status == STATUS_READY for surface in row.surfaces)
    assert row.status == STATUS_BLOCKED_RUNTIME
    assert any("non-authoritative" in note for note in row.notes)


def test_runtime_import_without_existing_pythonpath(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """The runtime import works without a PYTHONPATH."""
    monkeypatch.delenv("PYTHONPATH", raising=False)
    _write_fake_control(tmp_path)
    assert generate_ecosystem_report(tmp_path).require("scpn-control").import_status == "ok"


def test_surface_that_names_nothing_to_inspect_blocks_the_row(tmp_path: Path) -> None:
    """A surface without a module and a file is not reported as ready."""
    repo = tmp_path / "SCPN-PHASE-ORCHESTRATOR"
    _write_pyproject(repo, "scpn-phase-orchestrator", "0.8.0")
    _write_init(repo, "scpn_phase_orchestrator", "0.8.0")
    (sibling,) = (spec for spec in SIBLINGS if spec.key == "scpn-phase-orchestrator")
    empty = replace(sibling, surfaces=(SurfaceSpec(name="freeform", detail="nothing named"),))
    report = generate_ecosystem_report(tmp_path, siblings=(empty,))
    assert len(report.siblings) == 1
    row = report.require("scpn-phase-orchestrator")
    assert row.status == STATUS_BLOCKED_SURFACE
    assert [surface.detail for surface in row.failed_surfaces] == ["the surface names no module and no file"]


def test_quantum_all_future_symbols_present_marks_lane_surface_ready(tmp_path: Path) -> None:
    """With all future symbols present the quantum lane is ready but stays deferred and gated."""
    repo = tmp_path / "SCPN-QUANTUM-CONTROL"
    _write_pyproject(repo, "scpn-quantum-control", "0.9.11")
    _write_init(repo, "scpn_quantum_control", "0.9.11")
    _write_source(repo, "control/qaoa_mpc.py", "class QAOA_MPC: pass\n", package="scpn_quantum_control")
    _write_source(
        repo,
        "future/mif_lane.py",
        "\n".join(
            [
                "QRNGStream = None",
                "PqcTriggerSigner = None",
                "FRCQAOAObjective = None",
                "def frc_pulsed_shot_cost(): pass",
                "class SubMicrosecondTracker: pass",
                "def pulse_to_vivado_hls(): pass",
            ]
        ),
        package="scpn_quantum_control",
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-quantum-control")
    assert row.surfaces[1].status == STATUS_READY
    assert row.status == STATUS_DEFERRED
    assert row.symbols_present is True
    assert row.integration_gated is True
    assert row.evidence_blocked is False


def test_runtime_import_non_json_output_is_recorded_as_error(tmp_path: Path) -> None:
    """A sibling that prints after the answer leaves no JSON on the last line: an error."""
    _write_fake_control(tmp_path)
    _prepend_to_package(
        tmp_path / "SCPN-CONTROL", "scpn_control", "import atexit\natexit.register(print, 'not json')\n"
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-control")
    assert row.import_status == "error"
    assert "did not return JSON" in row.import_detail
    assert any("did not return JSON" in surface.detail for surface in row.surfaces)


def test_runtime_error_with_empty_streams_uses_fallback_detail(tmp_path: Path) -> None:
    """A sibling that ends the interpreter without a word gets the fallback detail."""
    _write_fake_control(tmp_path)
    _prepend_to_package(tmp_path / "SCPN-CONTROL", "scpn_control", "raise SystemExit(1)\n")
    assert generate_ecosystem_report(tmp_path).require("scpn-control").import_detail == "import failed"


def test_fusion_subprocess_failure_blocks_runtime(tmp_path: Path) -> None:
    """A FUSION checkout that cannot be imported blocks the runtime surface."""
    _write_fake_fusion(tmp_path)
    _prepend_to_package(tmp_path / "SCPN-FUSION-CORE", "scpn_fusion", "raise ImportError('boom')\n")
    row = generate_ecosystem_report(tmp_path).require("scpn-fusion-core")
    assert row.surfaces[0].status == STATUS_BLOCKED_RUNTIME
    assert "boom" in row.surfaces[0].detail


def test_fusion_non_json_output_blocks_runtime(tmp_path: Path) -> None:
    """A FUSION checkout that prints after the answer blocks the runtime surface."""
    _write_fake_fusion(tmp_path)
    _prepend_to_package(
        tmp_path / "SCPN-FUSION-CORE", "scpn_fusion", "import atexit\natexit.register(print, 'garbage line')\n"
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-fusion-core")
    assert row.surfaces[0].status == STATUS_BLOCKED_RUNTIME
    assert "did not return JSON" in row.surfaces[0].detail


def test_fusion_contract_ready_without_blockers_is_ready(tmp_path: Path) -> None:
    """A FUSION contract with every acceptance status ready makes the row ready."""
    repo = tmp_path / "SCPN-FUSION-CORE"
    _write_pyproject(repo, "scpn-fusion", "3.9.10")
    _write_init(repo, "scpn_fusion", "3.9.10")
    repo.joinpath("src/scpn_fusion/core.py").write_text(
        "\n".join(
            [
                "class RigidRotorFRCInputs: pass",
                "def solve_frc_equilibrium(): pass",
                "class HallMHDPulsedConfig: pass",
                "def initial_hall_mhd_pulsed_state(): pass",
                "def step_hall_mhd_pulsed(): pass",
                "def run_hall_mhd_pulsed(): pass",
                "def ono_fig4_acceptance_status(): return 'ready'",
                "def gkeyll_small_hall_acceptance_status(): return 'ready'",
                "def solve_flux_evolution_nonadiabatic(): pass",
                "class MRTISpectrumTracker: pass",
                "def mrti_growth_rate(): pass",
                "def track_mrti_from_pulsed_compression(): pass",
                "def frc_tilt_growth_rate(): pass",
                "def tilt_mode_report(): pass",
                "def tilt_mode_trajectory_from_pulsed_compression(): pass",
                "def belova_table1_acceptance_status(): return 'ready'",
                "class PulsedCompressionConfig: pass",
                "def initial_pulsed_compression_state(): pass",
                "def step_pulsed_compression(): pass",
                "def run_pulsed_compression(): pass",
                "def slough_fig5_acceptance_status(): return 'ready'",
                "def faraday_back_emf(): pass",
                "def faraday_trajectory_from_pulsed_compression(): pass",
                "def integrated_recovery_energy(): pass",
            ]
        ),
        encoding="utf-8",
    )
    row = generate_ecosystem_report(tmp_path).require("scpn-fusion-core")
    assert row.surfaces[0].status == STATUS_READY
    assert row.status == STATUS_READY
