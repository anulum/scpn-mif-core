<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-MIF-CORE — change fragment
-->

The package and its tools no longer write `NaN` or an infinity into JSON, which other
readers refuse: a writer stops with an error before it opens the file. The digest of
an evidence record is no longer formed from such a number either.
