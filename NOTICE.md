<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# NOTICE -- Licensing

Copyright 1996-2026 Miroslav Šotek. All rights reserved.
Contact: [www.anulum.li](https://www.anulum.li) | <protoscience@anulum.li>

## License

SCPN-MIF-CORE is licensed under the GNU Affero General Public License v3.0
or later (AGPL-3.0-or-later). See [LICENSE](LICENSE) for the full text.

Commercial licensing is available for organisations that cannot use AGPL.
Contact <protoscience@anulum.li> for terms.

## Usage Clarification

| Use case | License |
| ---------- | --------- |
| Academic research | AGPL-3.0-or-later (free, share modifications) |
| Internal simulation | AGPL-3.0-or-later (free, share modifications if distributed) |
| SaaS / cloud service | AGPL-3.0-or-later (must share source of modified versions) |
| Embedded in closed-source product | Commercial licence required |
| Commercial support / custom builds | Contact <protoscience@anulum.li> |

## Material from other sources in this repository

- **Complementary error function.** `src/scpn_mif_core/kinematic/_erfc.py` and
  `scpn-mif-rs/crates/mif-kinematic/src/erfc.rs` are ports of `erf.rs` from
  [rust-lang/libm](https://github.com/rust-lang/libm) 0.2.16, which is a port of
  `s_erf.c` from FreeBSD's `msun`. The source is under the
  [MIT licence](LICENSES/MIT.txt); the original is © 1993 Sun Microsystems, Inc.,
  under [Sun's notice](LICENSES/SunPro.txt), which both files keep.
- **Reference patent.** `docs/external_sources/US12567738B1.pdf` is a publication
  of the United States Patent and Trademark Office, see its
  [terms](LICENSES/LicenseRef-USPTO-Public-Record.txt).

All other files are the project's own work.

## Rust crates in the native wheels

The wheels of `scpn-mif-core-rs` contain compiled code of further Rust crates.
`scpn-mif-rs/crates/mif-ffi/licenses/THIRD-PARTY-RUST.txt` names each one with
its version and carries its copyright and licence texts; the wheels ship that file.

## Third-Party Components

| Component | License | Role |
| ----------- | --------- | ------ |
| NumPy | BSD-3-Clause | Runtime dependency (Python reference paths) |
| SciPy | BSD-3-Clause | Runtime dependency (ODE/BVP solvers) |
| JAX | Apache-2.0 | Differentiable kernels |
| PyO3 | MIT/Apache-2.0 | Rust-Python bindings |
| ndarray | MIT/Apache-2.0 | Rust numerical arrays |
| nalgebra | Apache-2.0 | Rust linear algebra |
| Verilator | LGPL-3.0 | SystemVerilog simulator (test-only) |
| Yosys / SymbiYosys | ISC | Formal-verification tool-chain (test-only) |
| nuXmv | non-commercial research | Timed-automata back-end (test-only) |
| Kind 2 | Apache-2.0 | SMT-induction back-end (test-only) |
| sc-neurocore-engine | AGPL-3.0-or-later | Sibling ecosystem dependency |
| scpn-phase-orchestrator | AGPL-3.0-or-later | Sibling ecosystem dependency |
| scpn-control | AGPL-3.0-or-later | Sibling ecosystem dependency |
| scpn-fusion-core | AGPL-3.0-or-later | Sibling ecosystem dependency |
| scpn-quantum-control | AGPL-3.0-or-later | Sibling ecosystem dependency |

See `sbom-python.cdx.json` and `sbom-rust.cdx.json` (attached to each GitHub
Release) for the full software bill of materials.

## Text and data mining reservation

The rightsholder, Miroslav Šotek (ANULUM), expressly reserves the use of the
works in this repository for text and data mining, including the collection of
this content for, and its use in, training, fine-tuning or evaluating machine
learning and artificial intelligence models, in accordance with Article 4(3) of
Directive (EU) 2019/790 and the national provisions transposing it.

No permission for such use has been granted beyond what the licence in
`LICENSE` grants. This reservation does not change that licence: uses the
licence permits remain permitted on its terms, including its attribution and
share-alike conditions.

Reservation made on 2026-10-19. Requests for permission: contact the
rightsholder through the contact listed in this repository.
