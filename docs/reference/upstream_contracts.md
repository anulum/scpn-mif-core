<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — implementations kept here until a sibling project takes them over. -->

# Upstream contracts

Some parts of this repository belong, by the
[ownership rules](../adr/0001-repository-scope-and-ownership-boundaries.md), in a
sibling project. They are implemented and tested here, and each is replaced once
the sibling's version passes the contract test that the file names; see
[ADR 0003](../adr/0003-upstream-pending-carriers-and-prescribed-inputs.md). The
[compatibility matrix](../generated/compatibility_matrix.md) shows which siblings
already have a surface of that kind. This page lists each part. No release date is
promised.

The first lines of every such source file say so:

| Tag | Meaning |
| --- | --- |
| `SYNC-STATE: upstream-pending` | The part waits for a sibling project. |
| `UPSTREAM-PIN` | The project and version the part was last compared with. |
| `CONTRACT-TEST` | The test a replacement has to pass. |
| `TRACKED-ISSUE` | The section of this page, or a public issue. |

`tools/check_sync_tags.py` refuses a target that is not public or does not exist.

## Planned for SCPN-PHASE-ORCHESTRATOR

### Doppler-Kuramoto engine

Phase synchronisation of axially moving oscillators with distance coupling and
a Doppler term, planned as `scpn.upde.doppler`. Implemented in Python, Rust and
Julia; see [Doppler-Kuramoto](../api/kinematic/doppler_kuramoto.md).

### Moving-frame engine

Joint integration of phase and chamber-fixed axial position with an adaptive
error estimate, planned as `scpn.upde.moving_frame`. Implemented in Python, Rust
and Julia; see [Moving-frame UPDE](../api/kinematic/moving_frame_upde.md).

### Merge-window monitor

Detection of a sustained spatial and phase lock, planned as
`scpn.monitor.merge_window`. Implemented in Python, Rust and Julia; see
[Merge-window monitor](../api/kinematic/merge_window.md).

## Planned for SCPN-CONTROL

### Pulsed-shot scheduler

The eight-state lifecycle of a pulsed shot. Implemented in Python and Rust; see
[Pulsed-shot FSM](../api/lifecycle/pulsed_shot_fsm.md).

### Capacitor-bank state model

Energy and state of a series RLC capacitor bank in all three damping regimes.
Implemented in Python, Rust and Julia; see
[Capacitor bank](../api/lifecycle/capacitor_bank.md).

### Plasmoid-merger Petri net

Control states of a merge of two plasmoids with the thresholds of this project,
on a one-safe Petri net. Implemented in Python and Rust; see
[Plasmoid-merger Petri net](../api/lifecycle/plasmoid_merger_petri_net.md).

### Spike-buffer decoder

Decoding of address events into a control observation. Implemented in Python and
Rust; see [Spike-buffer decoder](../api/aer/spike_buffer.md).

## Planned for SCPN-FUSION-CORE

### Faraday recovery model

Back-EMF that a changing flux induces in a recovery winding. Implemented in
Python, Rust and Julia; see [Faraday recovery](../api/physics/faraday_recovery.md).

## Planned for SC-NEUROCORE

### ADC-to-spike quantiser

Conversion of signed sensor words into address events, in SystemVerilog with a
Python reference; see
[ADC-to-spike quantiser](../api/fpga/adc_to_spike_quantiser.md).

## No receiving project named yet

These parts carry the same tags. Which project takes them over is open.

### Kinematic safety certificate

Runtime check of the sampled safety envelope that the Lean proof covers.
Implemented in Python and Rust; see
[Safety certificate](../api/kinematic/safety_certificate.md).

### Diagnostic normalisation

Bounded mapping of calibrated physical channels before they are encoded.
Implemented in Python, Rust and Julia; see
[Normalisation](../api/diagnostics/normalisation.md).

### Diagnostic stress injection

Repeatable noise, dropout and jitter for tests of the ingestion path.
Implemented in Python, Rust and Julia; see
[Stress injection](../api/diagnostics/stress_inject.md).

### DAQ bus mock

Replay of data-acquisition frames as UDP multicast or as a PCIe DMA ring.
Implemented in Python and Rust; see [Bus mock](../api/daq/bus_mock.md).
