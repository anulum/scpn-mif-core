<!--
SPDX-License-Identifier: AGPL-3.0-or-later
Commercial license available
© Concepts 1996–2026 Miroslav Šotek. All rights reserved.
© Code 2020–2026 Miroslav Šotek. All rights reserved.
ORCID: 0009-0009-3560-0851
Contact: www.anulum.li | protoscience@anulum.li
SCPN-MIF-CORE — change fragment
-->

The two formal timing sources that are copied from sc-neurocore are held to the SHA-256 of their recorded text in every checkout, and their origin to the same text every night. Before, the check of the tags refused a copy that was older than 90 days whether it still agreed or not, so an unchanged checkout would have failed from 18 January 2027 on. The option `--strict` of `tools/check_sync_tags.py` had no effect and is gone.
