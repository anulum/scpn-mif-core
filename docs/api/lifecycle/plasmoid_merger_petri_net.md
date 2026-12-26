<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — MIF-012 plasmoid-merger Petri-net API documentation. -->

# Plasmoid-Merger Petri Net

MIF-012 implements a one-safe stochastic Petri net for the local FRC
plasmoid-merger control contract:

```text
approach -> contact -> reconnection -> coalescence -> phase_locked
```

Unsafe tilt growth or density asymmetry routes the net to the terminal
`abort` sink. Every normal transition consumes the single active token and
produces one token in the next place, so the marking remains one-safe. The
matching Lean proof surface records the finite one-token marking invariant,
transition preservation, terminal stability, and nominal reachability to
`phase_locked`.

Delay fields are discrete sampled tick counts, not continuous dwell times.
Python rejects fractional or boolean delay values before coercion; Rust/PyO3
accepts only integer tick-count arguments. This keeps the Python reference,
Rust runtime, and CONTROL topology export aligned on the same sampled Petri-net
semantics.

## Guards

| From | To | Guard |
| --- | --- | --- |
| `approach` | `contact` | axial separation at or below `contact_separation_m` and closing speed above threshold |
| `contact` | `reconnection` | normalised reconnection flux reaches `reconnection_flux_min` for the configured delay |
| `reconnection` | `coalescence` | density asymmetry is inside the coalescence window for the configured delay |
| `coalescence` | `phase_locked` | phase-lock error and axial separation are inside their tolerances for the configured delay |
| any non-terminal place | `abort` | tilt growth or density asymmetry exceeds the abort envelope |

## Export to SCPN-CONTROL

`build_control_petri_net(spec)` returns the topology as a compiled
`StochasticPetriNet` of SCPN-CONTROL: the six places, the four transitions of the
nominal path and one abort transition for each of the four places that are not
terminal. No arc leaves `phase_locked` or `abort`, so a token stays there, and
CONTROL's own check finds no dead node and no cycle without a token.

The guards of the table above are not part of the export. CONTROL compares a
threshold with the token mass on the input places; a separation or a tilt growth
rate is no token mass. `delay_ticks` is one less than in the specification,
because CONTROL does not count the tick that enables a transition.

The full-chain job builds the net with the real CONTROL and has CONTROL's
explicit-state verifier prove that it holds exactly one token and that every
place can be reached.

## Python API

::: scpn_mif_core.lifecycle.plasmoid_merger_petri_net
    options:
      show_root_heading: true

## Dispatch

Use `scpn_mif_core.lifecycle.dispatched_plasmoid_merger_petri_net(...)` for
the fastest available measured runtime backend:

```toml
"lifecycle.plasmoid_merger_petri_net" = ["rust", "python"]
```

The Python reference remains available for deterministic debugging and tests.

## Verification

The committed MIF-012 tests cover:

- nominal collision-to-phase-lock progression;
- deterministic transition-delay behaviour for reconnection, coalescence, and
  final phase lock;
- reset semantics with and without stochastic reseeding;
- fail-closed validation of discrete integer delay ticks;
- abort routing for unsafe tilt or density asymmetry;
- the topology export to CONTROL, against the real CONTROL in the full-chain job;
- the required boundedness campaign (`100 × 500`);
- explicit broken-marking detection in the boundedness verifier;
- the required liveness campaign (`1 000 × 200`);
- property-based one-safe marking preservation;
- Lean one-token marking and nominal reachability proofs;
- Python/Rust parity and dispatch fallback.

## Benchmarks

Measured on the local i5-11600K rig using Python 3.12.3 and Rust 1.85.0.
The result is a non-isolated local comparison, not a production latency claim.

| Group | Backend | Mean | Result |
| --- | ---: | ---: | --- |
| `campaign_8` | Rust | 3.43 us | fastest |
| `campaign_8` | Python | 45.51 us | 13.3x slower than Rust |
| `boundedness_100x500` | Rust | 4.18 ms | fastest |
| `boundedness_100x500` | Python | 421.38 ms | 100.8x slower than Rust |

Raw summary: `bench/results/plasmoid_merger_petri_net.json`.

## Independently seeded campaigns (rayon lane)

`verify_merger_boundedness_seeded` / `verify_merger_liveness_seeded` and the
dispatched `dispatched_merger_boundedness_campaign` /
`dispatched_merger_liveness_campaign` run the same verification trials with an
**independent generator per trial** (the `seed ^ ((trial + 1) * mix)`
SplitMix64 convention shared with the MIF-017 stress injector). Unlike the
original shared-stream verifiers — where trial *k*'s stimuli depend on how
earlier trials consumed the generator, which is inherently sequential — the
seeded campaigns are invariant to trial execution order, so the Rust backend
runs them across the rayon pool and still produces a report **bit-identical**
to the Python floor and the Rust sequential lane (asserted whole-report, with
failure strings, in `tests/unit/lifecycle/test_merger_campaign_rust_parity.py`).
At the default budgets the measured gap is about two orders of magnitude
(boundedness 100x500: 5.7 ms vs 588 ms median; liveness 1000x200: 0.7 ms vs
75.6 ms — see `bench/results/merger_campaign.json` for honest context). The
shared-stream verifiers remain unchanged as the original documented contract.

## Ownership

`SYNC-STATE: upstream-pending` applies to all MIF-012 implementation surfaces.
SCPN-MIF-CORE owns the local MIF-specific Petri-net guards until SCPN-CONTROL
receives the reusable Petri-net runtime and merger-control surface.
