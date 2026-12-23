# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-001 Doppler-Kuramoto benchmark harness.
"""Benchmark Python, Rust, and Julia paths for the MIF-001 kinematic carrier."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from scpn_mif_core.kinematic import (
    DopplerKuramotoSpec,
    evaluate_doppler_kuramoto,
)
from scpn_mif_core.kinematic import (
    doppler_derivatives as py_doppler_derivatives,
)

rust = pytest.importorskip(
    "scpn_mif_core_rs",
    reason="Rust extension not built; run `make bridge` to enable Rust benchmarks.",
)

REPO_ROOT = Path(__file__).resolve().parents[2]
JULIA_BIN = shutil.which("julia") or str(Path.home() / ".juliaup" / "bin" / "julia")

OMEGA = [-4.0e6, 4.0e6, 0.2e6]
COUPLING = [
    [0.0, 25.0e6, 4.0e6],
    [25.0e6, 0.0, 3.5e6],
    [5.0e6, 4.5e6, 0.0],
]
JULIA_COUPLING = "[0.0 25.0e6 4.0e6; 25.0e6 0.0 3.5e6; 5.0e6 4.5e6 0.0]"
PHASES = [0.0, 0.25, -0.1]
POSITIONS = [-0.03, 0.03, 0.12]
VELOCITIES = [300_000.0, -300_000.0, 0.0]
DT_S = 1.0e-9
STEPS = 120
AFFINE_OMEGA = [1_200.0]
AFFINE_RATE = [-20_000.0]
AFFINE_COUPLING = [[0.0]]
AFFINE_JULIA_COUPLING = "[0.0;;]"
AFFINE_PHASES = [0.0]
AFFINE_POSITIONS = [0.0]
AFFINE_VELOCITIES = [0.0]
AFFINE_DT_S = 1.0e-6
AFFINE_STEPS = 1_000


@pytest.fixture(scope="module")
def py_spec() -> DopplerKuramotoSpec:
    """Return the Python three-oscillator Doppler-Kuramoto specification."""
    return DopplerKuramotoSpec(
        omega_rad_s=OMEGA,
        coupling_rad_s=COUPLING,
        phase_lag_rad=0.05,
        doppler_strength_rad_s=2.0e6,
        velocity_epsilon_m_s=1.0,
        distance_scale_m=1.0,
    )


@pytest.fixture(scope="module")
def rust_spec() -> rust.DopplerKuramotoSpec:
    """Return the Rust specification with the same parameters."""
    return rust.DopplerKuramotoSpec(OMEGA, COUPLING, 0.05, 2.0e6, 1.0, 1.0)


def test_bench_python_derivatives_3(benchmark, py_spec: DopplerKuramotoSpec) -> None:
    """Time one Python derivative evaluation for three oscillators."""

    def call() -> float:
        return float(py_doppler_derivatives(py_spec, PHASES, POSITIONS, VELOCITIES)[0])

    benchmark.group = "doppler_kuramoto.derivatives_3"
    benchmark(call)


def test_bench_rust_derivatives_3(benchmark, rust_spec: rust.DopplerKuramotoSpec) -> None:
    """Time one Rust derivative evaluation for three oscillators."""

    def call() -> float:
        return float(rust.doppler_derivatives(rust_spec, PHASES, POSITIONS, VELOCITIES)[0])

    benchmark.group = "doppler_kuramoto.derivatives_3"
    benchmark(call)


def test_bench_python_trace_120(benchmark, py_spec: DopplerKuramotoSpec) -> None:
    """Time a 120-step Python trace."""

    def call() -> float:
        return float(
            evaluate_doppler_kuramoto(
                py_spec,
                PHASES,
                POSITIONS,
                VELOCITIES,
                dt_s=DT_S,
                steps=STEPS,
            ).phase_lock_error_rad[-1]
        )

    benchmark.group = "doppler_kuramoto.trace_120"
    benchmark(call)


def test_bench_rust_trace_120(benchmark, rust_spec: rust.DopplerKuramotoSpec) -> None:
    """Time 120 Rust engine steps."""

    def call() -> float:
        engine = rust.DopplerKuramoto(rust_spec, PHASES, POSITIONS, VELOCITIES)
        state = (0.0, [], [], 0.0, 0.0)
        for _ in range(STEPS):
            state = engine.step(DT_S)
        return float(state[4])

    benchmark.group = "doppler_kuramoto.trace_120"
    benchmark(call)


def test_bench_julia_cli_trace_120(benchmark) -> None:
    """Time a Julia process that evaluates the 120-step trace; skip without Julia."""
    if shutil.which(JULIA_BIN) is None and not Path(JULIA_BIN).is_file():
        pytest.skip("Julia executable not available")

    julia_code = f"""
        using SCPNMIFCore
        spec = DopplerKuramotoSpec(
            {OMEGA},
            {JULIA_COUPLING};
            phase_lag_rad = 0.05,
            doppler_strength_rad_s = 2.0e6,
            velocity_epsilon_m_s = 1.0,
            distance_scale_m = 1.0,
        )
        report = evaluate_doppler_kuramoto(
            spec,
            {PHASES},
            {POSITIONS},
            {VELOCITIES};
            dt_s = {DT_S},
            steps = {STEPS},
        )
        print(report.phase_lock_error_rad[end])
    """

    def call() -> None:
        proc = subprocess.run(
            [JULIA_BIN, f"--project={REPO_ROOT / 'julia' / 'SCPNMIFCore'}", "-e", julia_code],
            check=True,
            capture_output=True,
            text=True,
        )
        float(proc.stdout.strip())

    benchmark.group = "doppler_kuramoto.trace_120"
    benchmark.pedantic(call, rounds=3, iterations=1)


def test_bench_python_affine_trace_1000(benchmark) -> None:
    """Time a 1000-step Python trace of one oscillator with an affine frequency ramp."""
    spec = DopplerKuramotoSpec(
        omega_rad_s=AFFINE_OMEGA,
        coupling_rad_s=AFFINE_COUPLING,
        omega_rate_rad_s2=AFFINE_RATE,
    )

    def call() -> float:
        return float(
            evaluate_doppler_kuramoto(
                spec,
                AFFINE_PHASES,
                AFFINE_POSITIONS,
                AFFINE_VELOCITIES,
                dt_s=AFFINE_DT_S,
                steps=AFFINE_STEPS,
            ).phases_rad[-1, 0]
        )

    benchmark.group = "doppler_kuramoto.affine_trace_1000"
    benchmark(call)


def test_bench_rust_affine_trace_1000(benchmark) -> None:
    """Time 1000 Rust engine steps of the affine-ramp case."""
    spec = rust.DopplerKuramotoSpec(
        AFFINE_OMEGA,
        AFFINE_COUPLING,
        omega_rate_rad_s2=AFFINE_RATE,
    )

    def call() -> float:
        engine = rust.DopplerKuramoto(spec, AFFINE_PHASES, AFFINE_POSITIONS, AFFINE_VELOCITIES)
        state = (0.0, [], [], 0.0, 0.0)
        for _ in range(AFFINE_STEPS):
            state = engine.step(AFFINE_DT_S)
        return float(state[1][0])

    benchmark.group = "doppler_kuramoto.affine_trace_1000"
    benchmark(call)


def test_bench_julia_cli_affine_trace_1000(benchmark) -> None:
    """Time a Julia process that evaluates the affine-ramp trace; skip without Julia."""
    if shutil.which(JULIA_BIN) is None and not Path(JULIA_BIN).is_file():
        pytest.skip("Julia executable not available")

    julia_code = f"""
        using SCPNMIFCore
        spec = DopplerKuramotoSpec(
            {AFFINE_OMEGA},
            {AFFINE_JULIA_COUPLING};
            omega_rate_rad_s2 = {AFFINE_RATE},
        )
        report = evaluate_doppler_kuramoto(
            spec,
            {AFFINE_PHASES},
            {AFFINE_POSITIONS},
            {AFFINE_VELOCITIES};
            dt_s = {AFFINE_DT_S},
            steps = {AFFINE_STEPS},
        )
        print(report.phases_rad[end, 1])
    """

    def call() -> None:
        proc = subprocess.run(
            [JULIA_BIN, f"--project={REPO_ROOT / 'julia' / 'SCPNMIFCore'}", "-e", julia_code],
            check=True,
            capture_output=True,
            text=True,
        )
        float(proc.stdout.strip())

    benchmark.group = "doppler_kuramoto.affine_trace_1000"
    benchmark.pedantic(call, rounds=3, iterations=1)


# --- Mojo compiled-CLI derivative surface (parity-tested in tests/unit/kinematic) ---

MOJO_BIN = shutil.which("mojo") or str(Path.home() / ".pixi" / "bin" / "mojo")
MOJO_SOURCE = REPO_ROOT / "mojo" / "doppler_kuramoto.mojo"


def _mojo_available() -> bool:
    return (shutil.which(MOJO_BIN) is not None or Path(MOJO_BIN).is_file()) and MOJO_SOURCE.is_file()


def _write_mojo_problem(path: Path, spec: DopplerKuramotoSpec) -> None:
    import numpy as np

    n = spec.n_oscillators
    coupling = np.asarray(spec.coupling_rad_s, dtype=np.float64).reshape(n, n)
    omega = np.asarray(spec.omega_at(0.0), dtype=np.float64)
    rows = [
        str(n),
        f"{spec.phase_lag_rad!r} {spec.doppler_strength_rad_s!r} "
        f"{spec.velocity_epsilon_m_s!r} {spec.distance_scale_m!r}",
        " ".join(repr(float(x)) for x in omega),
        " ".join(repr(float(x)) for x in PHASES),
        " ".join(repr(float(x)) for x in POSITIONS),
        " ".join(repr(float(x)) for x in VELOCITIES),
        " ".join(repr(float(x)) for x in coupling.reshape(-1)),
    ]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def test_bench_python_derivative_3(benchmark, py_spec: DopplerKuramotoSpec) -> None:
    """Time the Python derivative in the same group as the Mojo case (50 rounds of 100 calls)."""
    benchmark.group = "doppler_kuramoto.derivative_3"
    benchmark.pedantic(
        lambda: py_doppler_derivatives(py_spec, PHASES, POSITIONS, VELOCITIES),
        rounds=50,
        iterations=100,
    )


def test_bench_mojo_cli_derivative_3(benchmark, py_spec: DopplerKuramotoSpec, tmp_path: Path) -> None:
    """Time the Mojo derivative binary on the written problem, process start included; skip without Mojo."""
    if not _mojo_available():
        pytest.skip("Mojo toolchain not available")
    binary = tmp_path / "doppler_kuramoto"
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
    _write_mojo_problem(problem, py_spec)

    def call() -> None:
        subprocess.run([str(binary), str(problem)], check=True, capture_output=True, text=True)

    benchmark.group = "doppler_kuramoto.derivative_3"
    benchmark.pedantic(call, rounds=3, iterations=1)
