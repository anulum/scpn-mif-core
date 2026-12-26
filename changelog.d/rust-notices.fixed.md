<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-MIF-CORE — change fragment
-->

The wheels of `scpn-mif-core-rs` ship the copyright and licence texts of the Rust crates that are compiled into them. The crates that the Rust standard library brings are named too. `tools/rust_notices.py` writes the document from `Cargo.lock` and the crates, and the hosted Rust job compares it. The wheel workflow now builds with `--locked`, so that the wheel contains the locked versions. The package has a text of its own, its author, links and classifiers.
