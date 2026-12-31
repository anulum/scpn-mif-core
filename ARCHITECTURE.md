<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — architecture summary. -->

# Architecture summary

`SCPN-MIF-CORE` decides when to fire, hold or abort the compression trigger of a
pulsed field-reversed-configuration (FRC) shot. It takes the motion of two merging
plasmoids and the state of the capacitor bank, checks lock, safety envelope and bank,
and returns one typed decision. The trigger path is also written in synthesisable
SystemVerilog and compared bit for bit with its Python reference in simulation.

This page is the short version. The full record is the
[system architecture map](docs/architecture/system_map.md): every component with its
inputs, outputs, backends and status. The equations are in the
[architecture overview](docs/architecture/index.md), the reasons for each choice in the
[decision records](docs/adr/index.md).

## Parts

| Part | Where | What it does |
| --- | --- | --- |
| Sensor input | `src/scpn_mif_core/{aer,diagnostics,daq}`, `go/` | Decodes spike events, normalises diagnostics, injects noise for tests, replays data-acquisition frames |
| Kinematics | `src/scpn_mif_core/kinematic` | Phase coupling, moving-frame motion, merge-window monitor, safety certificate |
| Shot lifecycle | `src/scpn_mif_core/lifecycle` | Eight-state shot sequence, capacitor bank, merger Petri net |
| Energy recovery | `src/scpn_mif_core/physics` | Faraday recovery from a prescribed expansion |
| Decision | `src/scpn_mif_core/merge_trigger.py` | Runs the steps in order and returns the report |
| Trigger hardware | `hdl/`, `cosim/` | Debounced trigger fabric, combinational fast veto, Python-to-Verilator comparison |
| Proofs | `lean/`, `hdl/formal/` | Safety and lifecycle theorems, properties of the trigger fabric |
| Full chain | `src/scpn_mif_core/full_chain` | Joins the parts above with the sibling packages in one run |
| Studio | `src/scpn_mif_core/studio`, `studio-web/` | Presents evidence and actions to SCPN Studio |

`import scpn_mif_core` gives the public interface; a check keeps it equal to what the
subpackages export ([ADR 0004](docs/adr/0004-curated-public-api-facade.md)).

Every kernel has a Python implementation. When the Rust extension is installed, the
package uses the kernels that it carries. Julia, Mojo and Go versions serve comparison
and measurement ([ADR 0002](docs/adr/0002-multi-language-acceleration-and-dispatch.md)).

## Boundary

This repository owns the merging kinematics, the shot lifecycle, the capacitor-bank
model, the sensor bridge, the trigger fabric with its proofs, and Faraday recovery. It
owns no plasma solver, no general controller and no spiking-network compiler. Results of
those enter as prescribed inputs or through typed contracts
([ADR 0001](docs/adr/0001-repository-scope-and-ownership-boundaries.md),
[ADR 0003](docs/adr/0003-upstream-pending-carriers-and-prescribed-inputs.md)).

## Dependencies on sibling packages

The package itself needs only NumPy and Pydantic. No module imports a sibling package
when it is loaded, except `scpn_mif_core.studio`; the others import theirs inside the
function that needs it.

| Sibling | Extra | Used by |
| --- | --- | --- |
| `scpn-control` | `ecosystem` | `full_chain`, `lifecycle.plasmoid_merger_petri_net`, `aer.exact_current_lif_bridge` |
| `scpn-fusion` | `ecosystem` | `full_chain`, `physics.fusion_frc_contract` |
| `sc-neurocore` | `ecosystem` | `full_chain` |
| `scpn-phase-orchestrator`, `scpn-quantum-control` | `ecosystem` | the compatibility report only |
| `scpn-studio-platform` | `studio` | `studio` |

In December 2026 the extra `ecosystem` installs on Python 3.13 only: the released
`scpn-control` does not accept a newer Python yet, nor does the `scpn-phase-orchestrator` below 1.8
that it asks for. The package without this extra runs on Python 3.13, 3.14 and 3.15. The state of
each sibling is in the [compatibility matrix](docs/generated/compatibility_matrix.md).

## What is proven and what is not

- The Python reference and the SystemVerilog agree bit for bit in Verilator. This is a
  simulation, not a measurement on a device.
- The timing proofs count clock cycles. The 50-nanosecond target on a real FPGA is not
  shown yet; it needs a named device, place and route, and a hardware replay.
- The merge window follows a published FRC merging study. The phase coupling is a control
  model and is not fitted to measured plasma data.

The [validation-integrity record](docs/adr/0007-validation-and-benchmark-integrity.md)
gives the rules for such statements.
