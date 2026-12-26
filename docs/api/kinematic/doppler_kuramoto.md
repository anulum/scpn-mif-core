<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
# Doppler-Kuramoto

MIF-001 implements the local, upstream-pending Doppler-corrected
Kuramoto carrier for counter-propagating FRC plasmoid merging. The
Python reference, Rust kernel, PyO3 bridge, and Julia counterpart all use
the same RK4 phase integration and linear axial-position update.

!!! note "Validation status — read before citing"
    This is a **control-lane kinematic model, not an experiment-validated coupling.**
    The Doppler-corrected coupling term is a defensible kinematic correction; it is
    checked for *numerical* self-consistency across backends (RK4 ↔ RK45, bit-exact /
    ~1 ULP parity) but is **not** fitted or confirmed against measured FRC-merge phase
    data. What *is* anchored to a published FRC-merge study (Belova, arXiv:2501.03425)
    is the downstream **merge-window monitor** and the merge/no-merge classification —
    see `tools/belova_merge_parity.py` and `tests/physics_parity/test_belova_merge_parity.py`,
    where the real `MergeWindowMonitor` tracks the ballistic closure and the
    reconnection acceleration is explicitly delegated to SCPN-FUSION-CORE. Do not cite
    the phase-coupling dynamics as validated physics.

## Carrier

For oscillator `i`, phase `theta_i`, chamber-axis position `z_i`, and
axial velocity `v_i`, the implemented derivative is:

```text
dtheta_i/dt =
  omega_i(t)
  + sum_{j != i} K_ij / (1 + |z_i - z_j| / L_z)
      * sin(theta_j - theta_i - alpha)
  + gamma * sum_{j != i}
      (v_i - v_j) / (0.5 * (|v_i| + |v_j|) + epsilon_v)

omega_i(t) = omega_i0 + omega_rate_i * t
```

The Doppler denominator is pair-normalised by the characteristic speed of the
interacting pair, not by the observer channel alone. For unequal-speed
two-body pairs this keeps the velocity correction equal and opposite, and it
prevents a stationary channel from receiving an unbounded relative-velocity
impulse.

The carrier advances positions with `dz_i/dt = v_i`. That axial update is
included only to evaluate the MIF-001 chamber-centre lock window; the
full moving-frame UPDE remains MIF-002.

`omega_rate_rad_s2` is optional on every Python, Rust, PyO3, and Julia
surface. Omitting it uses a zero vector and preserves the constant-frequency
MIF-001 contract. When supplied, RK4 evaluates `omega(t)` at each stage time,
so a linearly decaying uncoupled oscillator matches the analytic
`theta(t) = theta0 + omega_i0 t + 0.5 omega_rate_i t^2` solution within the
committed 1 ppm acceptance bound at `dt = 1 us`.

## Python API

::: scpn_mif_core.kinematic.doppler_kuramoto
    options:
      show_root_heading: true

## Dispatch

Use `scpn_mif_core.kinematic.dispatched_doppler_kuramoto(...)` when a
caller wants the fastest available measured backend. The dispatch table
prefers Rust, with Python, Mojo, and Julia retained as parity and
reference surfaces:

```toml
"kinematic.doppler_kuramoto" = ["rust", "python", "mojo", "julia"]
```

The pure Python `DopplerKuramoto` class remains importable directly for
deterministic debugging and tests. The derivative kernel also ships a Mojo
surface (`mojo/doppler_kuramoto.mojo`, compiled with `mojo build -Xlinker
-lm`) — a subprocess CLI with tolerance-aware parity (~1 ULP; bit-exact on
transcendental-free inputs), parity-tested and benchmarked in the
`doppler_kuramoto.derivative_3` group. Its per-call process spawn places it
behind the in-process backends but ahead of the Julia CLI; like Julia it is
a measured/parity surface, not the runtime hot path.

## Acceptance

The committed acceptance scenario uses two counter-propagating channels:

- `v_z = +300000 m s^-1` and `-300000 m s^-1`;
- initial positions `[-0.03, 0.03] m`;
- chamber-centre spatial window `|z| <= 0.002 m`;
- required phase window `|Delta theta| < 0.01 rad`.

With `doppler_strength_rad_s = 2.0e6`, the model reaches the phase window
inside the spatial window. With the Doppler term removed, the same scenario
misses the phase window. Python, Rust, and Julia tests also cover the
pair-antisymmetry invariant for unequal-speed two-body Doppler corrections.

## Benchmarks

Measured on the local i5-11600K rig using Python 3.12.3, Rust 1.85.0,
and Julia 1.12.6. This was a non-isolated workstation comparison with the
CPU governor set to `powersave` and host load present; the numbers are for
dispatch ordering, not production performance claims. The Julia entries are
measured through the package CLI harness, so the timings include Julia
process startup.

| Group | Backend | Mean | Result |
| --- | ---: | ---: | --- |
| `derivatives_3` | Rust | 483 ns | fastest |
| `derivatives_3` | Python | 21.88 us | 45.3x slower than Rust |
| `trace_120` | Rust | 78.16 us | fastest |
| `trace_120` | Python | 15.59 ms | 199.4x slower than Rust |
| `trace_120` | Julia CLI | 1.49 s | CLI startup comparison |
| `affine_trace_1000` | Rust | 374.86 us | fastest |
| `affine_trace_1000` | Python | 88.32 ms | 235.6x slower than Rust |
| `affine_trace_1000` | Julia CLI | 1.72 s | CLI startup comparison |

Raw summary: `bench/results/doppler_kuramoto.json`.

## Ownership

`SYNC-STATE: upstream-pending` applies to all MIF-001 implementation
surfaces. SCPN-MIF-CORE owns the FRC-specific local carrier until a reusable
`scpn.upde.doppler` surface of SCPN-PHASE-ORCHESTRATOR replaces it; see
[Upstream contracts](../../reference/upstream_contracts.md).
