<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-MIF-CORE — text of the native package
-->

# scpn-mif-core-rs

Native extension of [`scpn-mif-core`](https://pypi.org/project/scpn-mif-core/), written
in Rust. It holds the same calculations as the Python code of that package, which uses
the extension when it is installed and works without it. Both packages carry the same
version and belong together.

A checkout builds and installs the extension with `make bridge`. The texts in
`licenses/` name every crate in the library, those of the Rust standard library
included.

The source is at <https://github.com/anulum/scpn-mif-core>.
