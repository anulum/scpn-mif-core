<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-MIF-CORE — change fragment
-->

`build_control_petri_net` works with the released SCPN-CONTROL. It passed an argument that CONTROL's net does not have and added no arcs, so it failed on every call without a `net_factory` of one's own. It now returns a compiled net with one abort transition for each place that is not terminal; the thresholds of the guards, which are no token masses, are no longer handed over. The full-chain job builds the net with the real CONTROL and has CONTROL prove that it holds exactly one token. The boundedness campaigns take the class of net under verification as `net_type`. The formal proof manifest has the current digests of the quantiser and the trigger fabric, whose comments had changed.
