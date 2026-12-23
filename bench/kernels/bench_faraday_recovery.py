# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-009 Faraday recovery benchmark harness.
"""Benchmark Python, Rust, and Julia paths for the MIF-009 Faraday carrier."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from scpn_mif_core.physics import (
    FaradayRecoverySpec as PyFaradayRecoverySpec,
)
from scpn_mif_core.physics import (
    evaluate_faraday_recovery as py_evaluate_faraday_recovery,
)
from scpn_mif_core.physics import (
    faraday_back_emf as py_faraday_back_emf,
)

rust = pytest.importorskip(
    "scpn_mif_core_rs",
    reason="Rust extension not built; run `make bridge` to enable Rust benchmarks.",
)

REPO_ROOT = Path(__file__).resolve().parents[2]
JULIA_BIN = shutil.which("julia") or str(Path.home() / ".juliaup" / "bin" / "julia")
N_SAMPLES = 4096

TIME_S = np.linspace(0.0, 8e-6, N_SAMPLES)
RADIUS_M = 0.22 - 320.0 * TIME_S
RADIAL_VELOCITY_M_S = np.full_like(TIME_S, -320.0)
MAGNETIC_FIELD_T = 4.0 + 2.5e5 * TIME_S
MAGNETIC_FIELD_RATE_T_S = np.full_like(TIME_S, 2.5e5)

TIME_LIST = TIME_S.tolist()
RADIUS_LIST = RADIUS_M.tolist()
RADIAL_VELOCITY_LIST = RADIAL_VELOCITY_M_S.tolist()
MAGNETIC_FIELD_LIST = MAGNETIC_FIELD_T.tolist()
MAGNETIC_FIELD_RATE_LIST = MAGNETIC_FIELD_RATE_T_S.tolist()


@pytest.fixture(scope="module")
def py_spec() -> PyFaradayRecoverySpec:
    """Return the Python Faraday-recovery specification (64 turns, 4 ohm load, 0.9 coupling)."""
    return PyFaradayRecoverySpec(turns=64.0, load_resistance_ohm=4.0, coupling_efficiency=0.9)


@pytest.fixture(scope="module")
def rust_spec() -> rust.FaradayRecoverySpec:
    """Return the Rust specification with the same parameters."""
    return rust.FaradayRecoverySpec(64.0, 4.0, 0.9)


def test_bench_python_scalar_emf(benchmark) -> None:
    """Time one Python back-EMF evaluation."""

    def call() -> float:
        return py_faraday_back_emf(0.2, -320.0, 5.0, 2.5e5, 64.0)

    benchmark.group = "faraday_recovery.scalar_emf"
    benchmark(call)


def test_bench_rust_scalar_emf(benchmark) -> None:
    """Time one Rust back-EMF evaluation."""

    def call() -> float:
        return rust.faraday_back_emf(0.2, -320.0, 5.0, 2.5e5, 64.0)

    benchmark.group = "faraday_recovery.scalar_emf"
    benchmark(call)


def test_bench_python_waveform_batch_4096(benchmark, py_spec: PyFaradayRecoverySpec) -> None:
    """Time Python recovery evaluation over the 4096-sample waveform."""

    def call() -> float:
        return py_evaluate_faraday_recovery(
            py_spec,
            TIME_S,
            RADIUS_M,
            RADIAL_VELOCITY_M_S,
            MAGNETIC_FIELD_T,
            MAGNETIC_FIELD_RATE_T_S,
        ).recovered_energy_J

    benchmark.group = "faraday_recovery.waveform_batch_4096"
    benchmark(call)


def test_bench_rust_waveform_batch_4096(benchmark, rust_spec: rust.FaradayRecoverySpec) -> None:
    """Time Rust recovery evaluation over the same waveform, passed as NumPy arrays."""

    # The FFI batch contract is zero-copy NumPy views; pass the arrays directly.
    def call() -> float:
        return rust.evaluate_faraday_recovery(
            rust_spec,
            TIME_S,
            RADIUS_M,
            RADIAL_VELOCITY_M_S,
            MAGNETIC_FIELD_T,
            MAGNETIC_FIELD_RATE_T_S,
        )[2]

    benchmark.group = "faraday_recovery.waveform_batch_4096"
    benchmark(call)


def test_bench_julia_cli_waveform_batch_4096(benchmark) -> None:
    """Time a Julia process that builds and evaluates the waveform; skip without Julia."""
    if shutil.which(JULIA_BIN) is None and not Path(JULIA_BIN).is_file():
        pytest.skip("Julia executable not available")

    julia_code = f"""
        using SCPNMIFCore
        n = {N_SAMPLES}
        time_s = collect(range(0.0, 8e-6, length=n))
        radius_m = 0.22 .- 320.0 .* time_s
        radial_velocity_m_s = fill(-320.0, n)
        magnetic_field_T = 4.0 .+ 2.5e5 .* time_s
        magnetic_field_rate_T_s = fill(2.5e5, n)
        spec = FaradayRecoverySpec(64.0, 4.0; coupling_efficiency=0.9)
        report = evaluate_faraday_recovery(
            spec,
            time_s,
            radius_m,
            radial_velocity_m_s,
            magnetic_field_T,
            magnetic_field_rate_T_s,
        )
        print(report.recovered_energy_J)
    """

    def call() -> None:
        proc = subprocess.run(
            [JULIA_BIN, f"--project={REPO_ROOT / 'julia' / 'SCPNMIFCore'}", "-e", julia_code],
            check=True,
            capture_output=True,
            text=True,
        )
        float(proc.stdout.strip())

    benchmark.group = "faraday_recovery.waveform_batch_4096"
    benchmark(call)


# --- Mojo compiled-CLI recovery-waveform surface (parity-tested in tests/unit/physics) ---

MOJO_BIN = shutil.which("mojo") or str(Path.home() / ".pixi" / "bin" / "mojo")
MOJO_SOURCE = REPO_ROOT / "mojo" / "faraday_recovery.mojo"


def _mojo_available() -> bool:
    return (shutil.which(MOJO_BIN) is not None or Path(MOJO_BIN).is_file()) and MOJO_SOURCE.is_file()


def test_bench_mojo_cli_waveform_batch_4096(benchmark, py_spec: PyFaradayRecoverySpec, tmp_path: Path) -> None:
    """Time the Mojo recovery binary on the written waveform, process start included; skip without Mojo."""
    if not _mojo_available():
        pytest.skip("Mojo toolchain not available")
    binary = tmp_path / "faraday_recovery"
    build = subprocess.run(
        [MOJO_BIN, "build", str(MOJO_SOURCE), "-o", str(binary), "-Xlinker", "-lm"],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if build.returncode != 0 or not binary.is_file():
        pytest.skip(f"Mojo build unavailable: {build.stderr[-200:]}")
    problem = tmp_path / "problem.txt"
    rows = [
        f"{py_spec.turns!r} {py_spec.coupling_efficiency!r} {py_spec.load_resistance_ohm!r}",
        str(N_SAMPLES),
        " ".join(repr(x) for x in TIME_LIST),
        " ".join(repr(x) for x in RADIUS_LIST),
        " ".join(repr(x) for x in RADIAL_VELOCITY_LIST),
        " ".join(repr(x) for x in MAGNETIC_FIELD_LIST),
        " ".join(repr(x) for x in MAGNETIC_FIELD_RATE_LIST),
    ]
    problem.write_text("\n".join(rows) + "\n", encoding="utf-8")

    def call() -> None:
        subprocess.run([str(binary), str(problem)], check=True, capture_output=True, text=True)

    benchmark.group = "faraday_recovery.waveform_batch_4096"
    benchmark.pedantic(call, rounds=3, iterations=1)
