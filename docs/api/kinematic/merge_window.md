<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — MIF-003 merge-window API documentation. -->

# Merge-Window Monitor

MIF-003 implements the local, upstream-pending spatial + phase merge-window
monitor for chamber-centre FRC merging. It detects lock only when the phase
window and the chamber-reference spatial window are satisfied for the required
number of consecutive samples.

## Predicate

For phases `theta_i`, chamber-axis positions `z_i`, and chamber reference
`z_ref`, the implemented candidate predicate is:

```text
phase_lock_error = max circular separation(theta)
reference_error  = max_i |z_i - z_ref|
candidate_lock   = phase_lock_error <= epsilon_theta
                   and reference_error <= epsilon_z
lock_achieved    = candidate_lock for N consecutive samples
```

The default tolerances are `epsilon_theta = 0.01 rad`, `epsilon_z = 0.002 m`,
and `N = 3`.

Timed samples are required to be strictly increasing whenever `t_s` is
provided. The full trace helper pre-validates `time_s`, and the stateful
monitor rejects duplicate or backwards timestamps before mutating the lock
streak.

## Python API

::: scpn_mif_core.kinematic.merge_window
    options:
      show_root_heading: true

## Dispatch

Use `scpn_mif_core.kinematic.dispatched_merge_window_monitor(...)` for the
fastest available measured backend:

```toml
"kinematic.merge_window" = ["rust", "python", "julia"]
```

The pure Python `MergeWindowMonitor` remains available for deterministic
debugging and tests. The Julia port in `julia/SCPNMIFCore/src/merge_window.jl` runs
as a command-line process; it serves parity and measurement, not the runtime path.

## Acceptance

The committed acceptance path uses a two-oscillator synthetic trace:

- one sample misses phase tolerance;
- one sample misses spatial tolerance;
- three subsequent samples satisfy both windows;
- lock is reported only on the third consecutive candidate sample.

Python tests cover the streak reset, full trace report, shape validation, and
strictly increasing sample-time contract. Rust parity tests cover the PyO3
monitor and the Rust-backed dispatch path, including backwards-time rejection.

## Benchmarks

Measured on the local i5-11600K rig using Python 3.12.3 and Rust 1.85.0.
This was a non-isolated workstation comparison with the CPU governor set to
`powersave` and host load present; the numbers are for dispatch ordering, not
production performance claims.

| Group | Backend | Mean | Result |
| --- | ---: | ---: | --- |
| `evaluate_single` | Rust | 639 ns | fastest |
| `evaluate_single` | Python | 18.51 us | 29.0x slower than Rust |
| `trace_256` | Rust | 487.60 us | fastest |
| `trace_256` | Python | 4.57 ms | 9.4x slower than Rust |

Raw summary: `bench/results/merge_window.json`.

## Ownership

`SYNC-STATE: upstream-pending` applies to all MIF-003 implementation
surfaces. SCPN-MIF-CORE owns the FRC-specific local monitor until a reusable
`scpn.monitor.merge_window` surface of SCPN-PHASE-ORCHESTRATOR replaces it; see
[Upstream contracts](../../reference/upstream_contracts.md).
