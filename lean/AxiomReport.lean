-- SPDX-License-Identifier: AGPL-3.0-or-later
-- Commercial license available
-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
-- © Code 2020–2026 Miroslav Šotek. All rights reserved.
-- ORCID: 0009-0009-3560-0851
-- Contact: www.anulum.li | protoscience@anulum.li
-- SCPN-MIF-CORE — axioms behind the proofs of the library
import AxiomCheck
import SCPNMIF

run_cmd requireLeanAxiomsOnly [
  `SCPNMIF.Basic, `SCPNMIF.CapacitorBank, `SCPNMIF.FaradayRecovery, `SCPNMIF.Kinematic,
  `SCPNMIF.KinematicSafety, `SCPNMIF.PlasmoidMergerPetriNet, `SCPNMIF.PulsedShot]
