# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-006 AER ingress benchmark harness.
"""Benchmark Python and Rust paths for MIF-006 AER ingress."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

from scpn_mif_core.aer import AERDecodeSpec, AERSpikeEvent, SpikeBuffer, decode_spike_features

rust = pytest.importorskip(
    "scpn_mif_core_rs",
    reason="Rust extension not built; run `make bridge` to enable Rust benchmarks.",
)

REPO_ROOT = Path(__file__).resolve().parents[2]
JULIA_BIN = shutil.which("julia") or str(Path.home() / ".juliaup" / "bin" / "julia")
EVENTS = tuple((idx % 16, idx * 10, 1 if idx % 5 else -1) for idx in range(256))
JULIA_EVENTS = "[AERSpikeEvent(idx % 16, idx * 10, idx % 5 == 0 ? -1 : 1) for idx in 0:255]"


@pytest.fixture(scope="module")
def py_rate_spec() -> AERDecodeSpec:
    """Return the Python 16-channel, 4096 ns rate-decode specification."""
    return AERDecodeSpec(n_channels=16, window_ns=4096, strategy="rate", start_ns=0)


@pytest.fixture(scope="module")
def rust_rate_spec() -> rust.AERDecodeSpec:
    """Return the Rust rate-decode specification with the same parameters."""
    return rust.AERDecodeSpec(16, 4096, "rate", start_ns=0)


@pytest.fixture(scope="module")
def py_buffer() -> SpikeBuffer:
    """Return a Python spike buffer of capacity 512 filled with the benchmark events."""
    buffer = SpikeBuffer(capacity=512)
    for address, t_ns, polarity in EVENTS:
        buffer.push(AERSpikeEvent(address, t_ns, polarity))
    return buffer


@pytest.fixture(scope="module")
def rust_buffer() -> rust.AERSpikeBuffer:
    """Return a Rust spike buffer of capacity 512 filled with the benchmark events."""
    buffer = rust.AERSpikeBuffer(512)
    for address, t_ns, polarity in EVENTS:
        buffer.push(address, t_ns, polarity)
    return buffer


def test_bench_python_push_256(benchmark) -> None:
    """Time pushing the benchmark events into a fresh Python spike buffer and check the count."""

    def call() -> int:
        buffer = SpikeBuffer(capacity=512)
        for address, t_ns, polarity in EVENTS:
            buffer.push(AERSpikeEvent(address, t_ns, polarity))
        return len(buffer)

    benchmark.group = "aer_spike_buffer.push_256"
    assert benchmark(call) == len(EVENTS)


def test_bench_rust_push_256(benchmark) -> None:
    """Time pushing the benchmark events into a fresh Rust spike buffer and check the count."""

    def call() -> int:
        buffer = rust.AERSpikeBuffer(512)
        for address, t_ns, polarity in EVENTS:
            buffer.push(address, t_ns, polarity)
        return len(buffer)

    benchmark.group = "aer_spike_buffer.push_256"
    assert benchmark(call) == len(EVENTS)


def test_bench_python_decode_rate(benchmark, py_buffer: SpikeBuffer, py_rate_spec: AERDecodeSpec) -> None:
    """Time Python rate decoding of the filled buffer and check the first feature."""

    def call() -> list[float]:
        return decode_spike_features(py_buffer, py_rate_spec).tolist()

    benchmark.group = "aer_decode_rate.decode_256"
    assert benchmark(call)[0] == pytest.approx(0.001953125)


def test_bench_rust_decode_rate(
    benchmark, rust_buffer: rust.AERSpikeBuffer, rust_rate_spec: rust.AERDecodeSpec
) -> None:
    """Time Rust rate decoding of the filled buffer and check the first feature."""

    def call() -> list[float]:
        return rust.decode_aer_features(rust_buffer, rust_rate_spec)

    benchmark.group = "aer_decode_rate.decode_256"
    assert benchmark(call)[0] == pytest.approx(0.001953125)


def test_bench_julia_cli_push_256(benchmark) -> None:
    """Time a Julia process that pushes the benchmark events and prints the count; skip without Julia."""
    if shutil.which(JULIA_BIN) is None and not Path(JULIA_BIN).is_file():
        pytest.skip("Julia executable not available")

    julia_code = f"""
        using SCPNMIFCore
        events = {JULIA_EVENTS}
        buffer = AERSpikeBuffer(512)
        for event in events
            push_spike!(buffer, event)
        end
        print(length(buffer))
    """

    def call() -> None:
        proc = subprocess.run(
            [JULIA_BIN, f"--project={REPO_ROOT / 'julia' / 'SCPNMIFCore'}", "-e", julia_code],
            check=True,
            capture_output=True,
            text=True,
        )
        assert int(proc.stdout.strip()) == len(EVENTS)

    benchmark.group = "aer_spike_buffer.push_256"
    benchmark(call)


def test_bench_julia_cli_decode_rate(benchmark) -> None:
    """Time a Julia process that fills a buffer and rate-decodes it; skip without Julia."""
    if shutil.which(JULIA_BIN) is None and not Path(JULIA_BIN).is_file():
        pytest.skip("Julia executable not available")

    julia_code = f"""
        using SCPNMIFCore
        events = {JULIA_EVENTS}
        buffer = AERSpikeBuffer(512)
        for event in events
            push_spike!(buffer, event)
        end
        spec = AERDecodeSpec(16, 4096, :rate, 0)
        features = decode_spike_features(buffer, spec)
        print(features[1])
    """

    def call() -> None:
        proc = subprocess.run(
            [JULIA_BIN, f"--project={REPO_ROOT / 'julia' / 'SCPNMIFCore'}", "-e", julia_code],
            check=True,
            capture_output=True,
            text=True,
        )
        # Parity: channel 0 receives 12 positive and 4 negative spikes -> 8 / 4096.
        assert float(proc.stdout.strip()) == pytest.approx(0.001953125)

    benchmark.group = "aer_decode_rate.decode_256"
    benchmark(call)


# --- Mojo compiled-CLI rate-decode surface (parity-tested in tests/unit/aer) ---

MOJO_BIN = shutil.which("mojo") or str(Path.home() / ".pixi" / "bin" / "mojo")
MOJO_SOURCE = REPO_ROOT / "mojo" / "aer_decode_rate.mojo"


def _mojo_available() -> bool:
    return (shutil.which(MOJO_BIN) is not None or Path(MOJO_BIN).is_file()) and MOJO_SOURCE.is_file()


def test_bench_mojo_cli_decode_rate(benchmark, py_rate_spec: AERDecodeSpec, tmp_path: Path) -> None:
    """Time the Mojo rate decoder on the windowed events, process start included; skip without Mojo."""
    if not _mojo_available():
        pytest.skip("Mojo toolchain not available")
    binary = tmp_path / "aer_decode_rate"
    build = subprocess.run(
        [MOJO_BIN, "build", str(MOJO_SOURCE), "-o", str(binary), "-Xlinker", "-lm"],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    if build.returncode != 0 or not binary.is_file():
        pytest.skip(f"Mojo build unavailable: {build.stderr[-200:]}")
    # All EVENTS fall inside [start_ns, start_ns + window_ns); decode the whole window.
    windowed = [
        (addr, pol)
        for addr, t_ns, pol in EVENTS
        if py_rate_spec.start_ns <= t_ns < py_rate_spec.start_ns + py_rate_spec.window_ns
    ]
    problem = tmp_path / "problem.txt"
    rows = [f"{py_rate_spec.n_channels} {py_rate_spec.window_ns}", str(len(windowed))]
    rows += [f"{addr} {pol}" for addr, pol in windowed]
    problem.write_text("\n".join(rows) + "\n", encoding="utf-8")

    def call() -> None:
        subprocess.run([str(binary), str(problem)], check=True, capture_output=True, text=True)

    benchmark.group = "aer_decode_rate.decode_256"
    benchmark.pedantic(call, rounds=3, iterations=1)
