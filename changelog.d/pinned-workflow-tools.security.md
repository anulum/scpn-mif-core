<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN MIF Core — change fragment
-->

Every workflow now installs its Python tools from a hash-locked file, also the
release, inventory and audit jobs. The dependency audit and the inventory run in
an environment of their own, so the inventory lists the project only. The Studio
jobs run on Node.js 24.
