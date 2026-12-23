// SPDX-License-Identifier: AGPL-3.0-or-later
// Commercial license available
// © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
// © Code 2020–2026 Miroslav Šotek. All rights reserved.
// ORCID: 0009-0009-3560-0851
// Contact: www.anulum.li | protoscience@anulum.li
// SCPN-MIF-CORE — what the theme leaves out for keyboard and screen reader

// The search dialog of the theme has no name of its own.
for (const dialog of document.querySelectorAll(".md-search[role=dialog]")) {
  dialog.setAttribute("aria-label", "Search");
}
