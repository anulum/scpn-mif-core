<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN MIF Core — change fragment
-->

`ARCHITECTURE.md` gives the parts, the boundary, the sibling packages with the modules
that use them, and what is proven, on one page. A test compares it with the source tree
and the project file. It also says that the extra `ecosystem` installs on Python 3.13
only, because the released `scpn-control` accepts nothing newer, nor does the
`scpn-phase-orchestrator` below 1.8 that it asks for.

The guide to the full chain installs the SC-NeuroCore engine in the version of the checkout
and names the release that runs on Python 3.13.
