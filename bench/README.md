<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — benchmark infrastructure documentation. -->

# Benchmark infrastructure

Hosts microbenchmarks for every SCPN-MIF-CORE compute kernel across the
multi-language acceleration chain (Python reference, Rust, Julia, Go, Mojo
where applicable).

## Layout

```text
bench/
├── README.md                this file
├── dispatch.toml            fastest-measured-first dispatch table
├── kernels/                 per-kernel benchmark scripts
└── results/                 JSON output per kernel per backend
    └── local/               (gitignored: local results scratch)
```

## Workflow

`bench/dispatch.toml` is the source of truth; `tools/update_dispatch.py` also
writes a byte-identical packaged snapshot to
`src/scpn_mif_core/_dispatch_table.toml`, which ships inside the wheel so
pip-installed users resolve the measured fastest-first ordering (and therefore
the Rust dispatch) without a repository checkout. `--check` fails when either
file is stale. Backends listed on a kernel line without promoted measurement
rows (the Mojo CLI parity surfaces) keep their curated slot when the table is
regenerated; measured backends re-rank among their own positions.

Per `feedback_multilang_workflow_canonical.md`:

1. Profile the Python reference (`pytest-benchmark`).
2. If it is the hot path, port to Rust under `scpn-mif-rs/crates/mif-<scope>/`.
3. Add Julia, Go, Mojo paths where the kernel admits them.
4. Run the benchmark harness with parity assertion (results match across
   backends within the documented tolerance).
5. Commit one back-end per commit.
6. Update `dispatch.toml` to order backends fastest-first.

Some facades have separate dispatch keys for scalar and batch paths when FFI
transfer cost changes the winner. MIF-009 uses `physics.faraday_back_emf` for
the scalar back-EMF call and `physics.faraday_recovery_waveform` for the
4 096-sample waveform batch; Rust leads both since the zero-copy NumPy FFI
boundary landed (2026-07-04). MIF-001 uses `kinematic.doppler_kuramoto` for
the pair-normalised scalar derivative and the 120-step trace because Rust is
fastest in both measured groups. MIF-002 uses `kinematic.moving_frame_upde`
for both the combined derivative and the 120-step RK45 trace for the same
reason; its embedded local-error estimate uses circular phase deltas and
linear axial-position deltas. MIF-003 uses `kinematic.merge_window` for both
the single-sample predicate and the 256-sample trace; Rust is fastest, Python
is the reference fall-back, and Julia is a polyglot-parity reference on the
trace group (CLI harness, process-startup dominated). The committed MIF-003
benchmark is labelled as a non-isolated local comparison and records host load,
governor, and runtime versions in `bench/results/merge_window.json`.

Side-by-side mean over the `merge_window.trace_256` group, fastest first, from
one consistent non-isolated run (`taskset -c 8-11`, host load ~5–7; absolute
timings are noisy under contention but the ranking holds by orders of
magnitude):

| Backend | Mean | Relative to Rust | Surface |
| --- | ---: | ---: | --- |
| Rust | 572 µs | 1.0× | runtime path (production) |
| Python | 5.68 ms | 9.9× | runtime reference fall-back |
| Julia | 1.09 s | 1900× | parity reference via CLI (process-startup dominated) |

The Julia path validates the first-lock timestamp (4 ns) and final streak
against the Python and Rust trace; it is a parity reference, not a production
runtime path — production stays on Rust/Python.
MIF-011 uses `kinematic.sampled_safety_certificate` for the 512-sample
runtime certificate that checks the Lean sampled-envelope assumptions across
Python, Rust, and the Julia audit package CLI.
MIF-004 uses `lifecycle.pulsed_shot_fsm` for the eight-step lifecycle
campaign; Rust is fastest among its allocated Python and Rust runtime surfaces.
MIF-005 uses `lifecycle.capacitor_bank` for the series RLC bank with total
stored-energy accounting; Rust is fastest across the Python, Rust, and Julia
comparison groups.
MIF-006 uses `aer.spike_buffer` for 256-event ring insertion and
`aer.decode_rate` for rate-coded AER feature decoding; Rust is fastest, Python
is the reference fall-back, and Julia is a polyglot-parity reference (CLI
harness, process-startup dominated) that reproduces the decode mathematics.

Side-by-side mean per group, fastest first, from one consistent non-isolated run
(`taskset -c 8-11`, host load ~10–17; absolute timings are noisy under heavy
contention but the ranking holds by orders of magnitude):

| Group | Rust | Python | Julia |
| --- | ---: | ---: | ---: |
| `aer_spike_buffer.push_256` | 52.9 µs | 1.03 ms | 774 ms |
| `aer_decode_rate.decode_256` | 5.76 µs | 286 µs | 1.13 s |

The Julia path validates the push count (256) and the channel-0 rate feature
(8 / 4096) against the Python and Rust surfaces; it is a parity reference, not a
production runtime path — production stays on Rust/Python.
MIF-007 uses `adc_to_spike_quantiser` benchmark groups for the B-dot ADC to
Q8.8 AER bridge. The Python no-backpressure and cycle-level golden references
are measured alongside a Verilated SystemVerilog fixture. This is regression
and cosimulation evidence only; the SystemVerilog figure includes subprocess
launch overhead and is not a dispatch-table backend or FPGA timing claim.
MIF-012 uses `lifecycle.plasmoid_merger_petri_net` for the FRC merger Petri-net
FSM; Rust is fastest across the allocated Python and Rust campaign and
boundedness verification groups. The committed MIF-012 benchmark is labelled as
a non-isolated local comparison and records host load, governor, and runtime
versions in `bench/results/plasmoid_merger_petri_net.json`.
MIF-016 uses `diagnostics.normalisation` for four-channel dirty diagnostic
scaling into `[-1, 1]`; Rust is fastest across the allocated Python, Rust, and
Julia comparison groups. The committed MIF-016 benchmark is labelled as a
non-isolated local comparison and records host load, governor, and runtime
versions in `bench/results/diagnostic_normalisation.json`.
MIF-017 uses `diagnostics.stress_inject` for bounded synthetic noise, dropout,
and signed jitter over dirty diagnostic frames; Rust is fastest across the
allocated Python, Rust, and Julia comparison groups. The committed MIF-017
benchmark is labelled as a non-isolated local comparison and records host load,
governor, and runtime versions in
`bench/results/diagnostic_stress_inject.json`.
MIF-018 uses `daq.udp_multicast_mock` and `daq.pcie_dma_ring_mock` for
byte-stable DAQ replay semantics. Rust is fastest for both allocated runtime
surfaces; Python is the reference fall-back and Go is an optional
polyglot-parity comparison surface (a `go run` subprocess scaffold with no ring
buffer). The committed MIF-018 benchmarks are labelled as non-isolated local
comparisons in `bench/results/daq_udp_multicast_mock.json` and
`bench/results/daq_pcie_dma_ring_mock.json`.

Side-by-side mean over the 256-frame `daq_pcie_dma_ring_mock.ring_256` group,
fastest first, from one consistent non-isolated run (`taskset -c 8-11`, host
load ~12; absolute timings are noisy under contention but the ranking holds by
orders of magnitude):

| Backend | Mean | Relative to Rust | Surface |
| --- | ---: | ---: | --- |
| Rust | 87.3 µs | 1.0× | runtime path (production) |
| Python | 5.82 ms | 67× | runtime reference fall-back |
| Go | 55.2 ms | 633× | parity scaffold via `go run` (compile + startup dominated) |

The Go figure measures 256 sequential frame encode/decode round-trips and
validates the summed-sequence checksum (32640); it is a parity reference, not a
production runtime path — production stays on Rust/Python.

## Sensor-to-trigger latency budget

`bench/results/trigger_latency_budget.json` is a *decomposed* sensor-edge →
trigger-edge latency budget, regenerated by:

```bash
python -m tools.trigger_latency_budget          # rewrite the JSON
python -m tools.trigger_latency_budget --check   # fail on drift
```

It turns the "sub-50-nanosecond" objective into a recomputable artifact instead
of a prose claim. Every tier records an explicit `basis`:

- `derived-from-rtl` / `derived-from-formal` — genuine cycle counts taken from
  the cycle-accurate golden reference (bit-true with the Verilator RTL) or proved
  zero-cycle by the MIF-010 property set. These are real.
- `modelled-assumption` — illustrative cycle-equivalents at the **stated** clock
  (a development-plan design target, not a post-route `Fmax`), **not measured
  nanoseconds**. The analog/mixed-signal tiers (B-dot ADC conversion, AER
  serialisation, coil gate driver) have no open-source-flow measurement and must
  be replaced with datasheet or silicon numbers before any external timing claim.

Under the committed assumptions the modelled analog tiers dominate the budget and
the hot path is over the 50 ns target (`meets_target_under_assumptions: false`).
That is the honest answer to the objection that the ADC and serialisation, not the
fabric logic, set the latency: the combinational fabric decision is a single
clock-period slice. The committed JSON's currency is enforced by
`tests/unit/fpga/test_trigger_latency_budget.py`.

## Belova-anchored FRC-merge kinematic parity

`bench/results/belova_merge_parity.json` anchors the MIF-003 merge-window monitor
to Belova et al. (arXiv:2501.03425, HYM, Helion), regenerated by:

```bash
python -m tools.belova_merge_parity           # rewrite the JSON
python -m tools.belova_merge_parity --check    # fail on drift
```

Every Belova constant is bound to the printed page it comes from (§III.A, pp. 6–9;
§III.B, pp. 10–14). The no-compression constants are stated in the text; the
starting state of the compression case is read from the text on p. 10 and Fig. 8 on
p. 12. The study claims only what MIF's reduced kinematics reproduces, within the
ADR 0001 ownership boundary:

- **Merge / no-merge classification.** The real MIF `MergeWindowMonitor`, driven
  by each no-compression Belova case as a two-plasmoid constant-velocity approach
  in Belova-normalized units, reproduces every reported outcome (5/5) when locked
  within a calibrated availability window; the data bound that window to an
  explicit interval recorded in the artifact.
- **Ballistic closure as a reference, not a bound.** The constant-velocity closure
  over-predicts the printed time scales of Fig. 1 (~12.1 tA against peak
  reconnection at ~5 tA, factor ~2.4), Figs 3–4 (~1.5) and Fig. 5 at ΔZ = 110
  (~1.6), and under-predicts Fig. 5 at ΔZ = 125 (33.1 tA against ~36 tA, ~0.92).
  The acceleration and the drag behind these gaps are FUSION-owned physics
  (FUS-C.6); MIF reports each ratio and models neither.

Compression (mirror-field) cases are excluded from the kinematic classification —
they are FUSION physics, not MIF kinematics. The drift gate lives in
`tests/physics_parity/test_belova_merge_parity.py`;
`docs/validation/belova_merge_reproduction.md` lists each constant with its page.

## Polyglot benchmark dashboard

`docs/_generated/benchmark_dashboard.json` consolidates every reviewed per-kernel
comparison result in this directory into one citation-ready artefact, regenerated
by:

```bash
python -m tools.benchmark_dashboard          # rewrite the JSON
python -m tools.benchmark_dashboard --check   # fail on drift
```

It copies numbers from the committed per-kernel result files rather than
re-running anything, ranks the `fastest_backend` per group over the in-process
runtime backends (`rust`, `python`) only, and keeps the Julia/Go CLI paths and
the SystemVerilog cosimulation fixture as `runtime_comparable = false` parity
provenance. The top-level `environments` block surfaces the real host, governor,
Python, and toolchain-version spread across the runs instead of asserting a
single uniform host. The latency budget and the Belova parity anchor are recorded
under `excluded_artifacts` because they are not cross-backend performance
comparisons. The committed artefact's currency is enforced by
`tests/unit/bench/test_benchmark_dashboard.py`, and it is documented at
`docs/validation/benchmark_dashboard.md`.

## Running

```bash
make bench                      # full Python benchmark suite
make bench-rust                 # cargo bench --workspace
PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 python -m pytest \
  -p pytest_cov -p pytest_benchmark.plugin \
  bench/kernels/ -k doppler --benchmark-only --no-cov \
  -o python_files="bench_*.py"
```

`make bench` uses the same isolated pytest plugin contract so globally
installed pytest plugins cannot perturb physics-kernel collection or convert
third-party warnings into benchmark failures. It writes local comparison output
to `bench/results/local/python_latest.json`, which is intentionally gitignored;
promoted per-kernel result files remain explicit review artifacts.

Implementation lands in P1 (kinematic kernels) and P2 (physics kernels).
