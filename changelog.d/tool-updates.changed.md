<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN MIF Core — change fragment
-->

The development tools move to ruff 0.17.8, mypy 2.5.0 and maturin 1.17.0, the hooks to reuse 6.3.0, typos 1.53.0, markdownlint-cli2 0.25.0 and vale 3.33.1, and the workflow actions to harden-runner 2.24.1 and codeql-action 4.39.7.

The Rust bindings use pyo3 0.30 and the numpy crate 0.30, the Studio tests vitest 5, and the Studio jobs run on Node.js 26 with pnpm 12, whose archive is checked against its SHA-512 before it runs. TypeScript stays at 6.0.3, the newest that its linter accepts. Eleven crates that the workspace named and nothing used are gone.
