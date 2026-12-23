<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — generated dynamic compatibility matrix. -->

# Dynamic Ecosystem Compatibility Matrix

This file is generated from the live sibling repository check. It records
source versions, optional runtime import status, and the contract surfaces
that MIF consumes. Static equality pins are not the compatibility authority.

- Generated UTC: `2026-12-23T02:54:09+00:00`
- Repository paths are relative to the inspected code root.
- Regenerate: `python tools/generate_compatibility_matrix.py`

| Sibling | Source | Runtime | Symbols present | Integration gated | Evidence blocked | Lane |
|---|---:|---:|---|---|---|---|
| `sc-neurocore` | `4.3.0` | `4.3.0` | yes | no | yes | NEU-C.5 / MIF-007 hardware ingress |
| `scpn-phase-orchestrator` | `1.7.0` | `1.7.0` | yes | no | no | PHA-C / MIF-001..MIF-003 |
| `scpn-control` | `0.25.0` | `0.23.0` | yes | no | no | CON-C / MIF-004, MIF-005, MIF-012, MIF-018 |
| `scpn-fusion` | `4.1.0` | `4.1.0` | yes | no | yes | FUS-C / B-lane FRC solver ownership |
| `scpn-quantum-control` | `1.4.1` | `0.0.0+local` | yes | yes | no | QUA-C deferred for current MIF gate |

## Surface Details

### `sc-neurocore`

- Role: SNN to SystemVerilog, Q8.8 ingress, AER HDL, UltraScale+ target contract
- Repository: `SC-NEUROMORPHIC-COMPUTING-SYSTEMS/repositories/SC-NEUROCORE`
- Import: `ok` — imported from SC-NEUROCORE/src/sc_neurocore/__init__.py
- Legacy summary: `ready_with_hardware_gate`
- Compatibility state: symbols present = `yes`; integration gated = `no`; evidence blocked = `yes`

| Surface | Status | Detail |
|---|---|---|
| ADC-to-spike quantiser documentation | `ready` | NEU-C.5 B-dot ADC to Q8.8 spike-rate contract |
| UltraScale+ target contract | `ready` | Zynq UltraScale+ SystemVerilog target and timing gate |

Notes:
- Vivado timing remains a hardware/tooling gate, not a MIF solver blocker.

### `scpn-phase-orchestrator`

- Role: Kuramoto, Doppler, moving-frame UPDE, merge-window monitor
- Repository: `SCPN-SYSTEMS-INTEGRATION-AND-CONTROL/repositories/SCPN-PHASE-ORCHESTRATOR`
- Import: `ok` — imported from SCPN-PHASE-ORCHESTRATOR/src/scpn_phase_orchestrator/__init__.py
- Legacy summary: `ready`
- Compatibility state: symbols present = `yes`; integration gated = `no`; evidence blocked = `no`

| Surface | Status | Detail |
|---|---|---|
| Spatial coupling modulator | `ready` | Distance-aware coupling for MIF phase carriers |
| Moving-frame UPDE engine | `ready` | Doppler and moving-frame phase carrier |
| Merge-window monitor | `ready` | Axial merge tolerance monitor consumed by MIF lifecycle gates |

Notes:
- Import may require PHASE runtime extras; source contract is still audited.

### `scpn-control`

- Role: Pulsed-shot lifecycle, Petri-net runtime, capacitor bank, replay
- Repository: `SCPN-SYSTEMS-INTEGRATION-AND-CONTROL/repositories/SCPN-CONTROL`
- Import: `ok` — imported from SCPN-CONTROL/src/scpn_control/__init__.py
- Legacy summary: `ready`
- Compatibility state: symbols present = `yes`; integration gated = `no`; evidence blocked = `no`

| Surface | Status | Detail |
|---|---|---|
| Capacitor-bank compatibility module | `ready` | Public facade required by MIF capacitor-bank lifecycle bridge |

Notes:
- SCPN-CONTROL claims the pulsed-control lane completed at its current source version.
- Runtime package metadata reports 0.23.0; sibling source declares 0.25.0.

### `scpn-fusion`

- Role: Canonical FRC physics solver laboratory consumed by MIF
- Repository: `SCPN-REACTOR-SYSTEMS/repositories/SCPN-FUSION-CORE`
- Import: `ok` — imported from SCPN-FUSION-CORE/src/scpn_fusion/__init__.py
- Legacy summary: `ready_with_external_blockers`
- Compatibility state: symbols present = `yes`; integration gated = `no`; evidence blocked = `yes`

| Surface | Status | Detail |
|---|---|---|
| FUSION FRC public contract | `ready_with_external_blockers` | public symbols present; explicit evidence blockers remain: FUS-C.2:blocked_missing_public_digitised_reference, FUS-C.2:blocked_missing_public_same_case_reference, FUS-C.5:blocked_missing_public_digitised_reference, FUS-C.6:blocked_reconstructed_reference_not_public_digitised |

Notes:
- FUSION owns the solver lane; MIF consumes accepted public surfaces.

### `scpn-quantum-control`

- Role: QAOA-MPC and future MIF-specific quantum-control bridge
- Repository: `SCPN-QUANTUM-COMPUTING-SYSTEMS/repositories/SCPN-QUANTUM-CONTROL`
- Import: `ok` — imported from SCPN-QUANTUM-CONTROL/src/scpn_quantum_control/__init__.py
- Legacy summary: `deferred_not_required_for_current_gate`
- Compatibility state: symbols present = `yes`; integration gated = `yes`; evidence blocked = `no`

| Surface | Status | Detail |
|---|---|---|
| Generic QAOA-MPC | `ready` | Existing generic control surface |
| MIF-specific quantum-control names | `ready` | Named MIF-lane surfaces (QRNG stream, PQC trigger signer, FRC QAOA cost, pulse-to-HLS), owned by and delivered in scpn-quantum-control |

Notes:
- MIF-lane crypto, entropy, QAOA-cost and HLS surfaces are owned by and delivered in scpn-quantum-control; MIF consumes them as its release gate advances.
- Runtime package metadata reports 0.0.0+local; sibling source declares 1.4.1.
