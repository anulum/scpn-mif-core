<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- SCPN-MIF-CORE — ecosystem compatibility API documentation. -->

# Ecosystem compatibility

The dynamic compatibility report for MIF's cross-repository contracts. It inspects
the sibling repositories MIF consumes (their installed version and the presence of
the prescribed surfaces) and renders a live compatibility matrix, rather than
hard-coding sibling versions into the docs. The `scpn-mif ecosystem` CLI subcommand
is a thin wrapper over it.

## Contract

- `generate_ecosystem_report(...)` — inspect each sibling under the code root and
  return an `EcosystemReport` (per-sibling `SiblingReport`s, each with the
  prescribed-surface `SurfaceReport`s and the detected version). An import that takes
  longer than `inspection_timeout_s`, 30 seconds unless given, counts as failed.
  `siblings` takes other contracts than `SIBLINGS`. A surface that names neither a
  module nor a file is reported as blocked, because nothing was inspected.
- `sibling_checkout(code_root, directory)` — where one sibling lies: side by side
  in the code root, or in a group as `<group>/repositories/<directory>`.
- `render_compatibility_matrix(report)` — a human-readable matrix.
- `compatibility_report_json(report)` — the machine-readable form.

Every sibling row exposes three orthogonal compatibility fields:

- `symbols_present` says whether every prescribed source surface exists.
- `integration_gated` says whether MIF integration is deferred or blocked.
- `evidence_blocked` says whether external-reference or hardware evidence is
  still outstanding.

The legacy aggregate `status` remains available for consumers, but renderers use
the three fields. For example, the delivered QUANTUM surfaces can report
`symbols_present=true`, `integration_gated=true`, and `evidence_blocked=false`
without being collapsed into one ambiguous deferred label.

Sibling inspection is read-only and import-isolated: a missing or unimportable
sibling is reported as such, never fabricated. The report reflects whatever is
actually present on the checkout. Both written forms give repository paths
relative to the code root and name no directory of the inspecting machine.

## Python API

::: scpn_mif_core.ecosystem
    options:
      show_root_heading: true
