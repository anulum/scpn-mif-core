# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-012 plasmoid-merger Petri-net tests.
"""Tests for the MIF-012 FRC plasmoid-merger Petri net."""

from __future__ import annotations

import sys
from dataclasses import asdict, replace
from typing import cast

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from scpn_mif_core.lifecycle import (
    MergerMarking,
    MergerObservation,
    MergerPlace,
    MergerTransition,
    PlasmoidMergerPetriNet,
    PlasmoidMergerSpec,
    build_control_petri_net,
    dispatched_plasmoid_merger_petri_net,
    verify_merger_boundedness,
    verify_merger_liveness,
)


def _spec() -> PlasmoidMergerSpec:
    return PlasmoidMergerSpec(
        contact_separation_m=0.002,
        min_closing_speed_m_s=3.0e5,
        reconnection_flux_min=0.72,
        coalescence_density_asymmetry_max=0.12,
        phase_lock_tolerance_rad=0.01,
        max_tilt_growth_rate_s=5.0e4,
        contact_delay_ticks=1,
        reconnection_delay_ticks=2,
        coalescence_delay_ticks=2,
        phase_lock_delay_ticks=3,
        firing_probability=1.0,
    )


def _obs(
    *,
    separation_m: float = 0.01,
    relative_velocity_m_s: float = 3.0e5,
    phase_lock_error_rad: float = 0.2,
    reconnection_flux_norm: float = 0.0,
    density_asymmetry: float = 0.25,
    tilt_growth_rate_s: float = 1.0e3,
) -> MergerObservation:
    return MergerObservation(
        separation_m=separation_m,
        relative_velocity_m_s=relative_velocity_m_s,
        phase_lock_error_rad=phase_lock_error_rad,
        reconnection_flux_norm=reconnection_flux_norm,
        density_asymmetry=density_asymmetry,
        tilt_growth_rate_s=tilt_growth_rate_s,
    )


def _nominal_campaign() -> tuple[MergerObservation, ...]:
    return (
        _obs(separation_m=0.0015),
        _obs(separation_m=0.0014, reconnection_flux_norm=0.80),
        _obs(separation_m=0.0013, reconnection_flux_norm=0.82),
        _obs(separation_m=0.0011, reconnection_flux_norm=0.88, density_asymmetry=0.08),
        _obs(separation_m=0.0010, reconnection_flux_norm=0.90, density_asymmetry=0.07),
        _obs(separation_m=0.0008, reconnection_flux_norm=0.92, density_asymmetry=0.06, phase_lock_error_rad=0.006),
        _obs(separation_m=0.0007, reconnection_flux_norm=0.93, density_asymmetry=0.05, phase_lock_error_rad=0.005),
        _obs(separation_m=0.0006, reconnection_flux_norm=0.94, density_asymmetry=0.04, phase_lock_error_rad=0.004),
    )


def test_nominal_campaign_reaches_phase_locked_with_one_safe_marking() -> None:
    """The nominal campaign reaches phase lock through the expected transitions with one token throughout."""
    net = PlasmoidMergerPetriNet(_spec(), seed=7)

    steps = [net.step(observation) for observation in _nominal_campaign()]

    assert steps[-1].place is MergerPlace.PHASE_LOCKED
    assert steps[-1].transition is MergerTransition.ACHIEVE_PHASE_LOCK
    assert [record.transition for record in net.audit_log] == [
        MergerTransition.DETECT_CONTACT,
        MergerTransition.FORM_RECONNECTION_LAYER,
        MergerTransition.COALESCE_PLASMOIDS,
        MergerTransition.ACHIEVE_PHASE_LOCK,
    ]
    assert all(step.marking.total_tokens == 1 for step in steps)
    assert all(max(step.marking.tokens.values()) == 1 for step in steps)
    assert net.marking().tokens[MergerPlace.PHASE_LOCKED] == 1


def test_reconnection_delay_requires_consecutive_guard_satisfaction() -> None:
    """Reconnection fires only after its guard holds for the delay."""
    net = PlasmoidMergerPetriNet(_spec(), seed=11)
    net.step(_obs(separation_m=0.0015))

    first = net.step(_obs(separation_m=0.0014, reconnection_flux_norm=0.80))
    second = net.step(_obs(separation_m=0.0013, reconnection_flux_norm=0.82))

    assert first.place is MergerPlace.CONTACT
    assert first.fired is False
    assert first.dwell_ticks == 1
    assert second.place is MergerPlace.RECONNECTION
    assert second.fired is True


def test_coalescence_delay_requires_consecutive_density_window_satisfaction() -> None:
    """Coalescence fires only after the density window holds for the delay."""
    net = PlasmoidMergerPetriNet(_spec(), seed=14)
    net.step(_obs(separation_m=0.0015))
    net.step(_obs(separation_m=0.0014, reconnection_flux_norm=0.80))
    net.step(_obs(separation_m=0.0013, reconnection_flux_norm=0.82))

    first = net.step(_obs(separation_m=0.0011, reconnection_flux_norm=0.88, density_asymmetry=0.08))
    second = net.step(_obs(separation_m=0.0010, reconnection_flux_norm=0.90, density_asymmetry=0.07))

    assert first.place is MergerPlace.RECONNECTION
    assert first.transition is MergerTransition.COALESCE_PLASMOIDS
    assert first.reason == "waiting for transition delay"
    assert second.place is MergerPlace.COALESCENCE
    assert second.transition is MergerTransition.COALESCE_PLASMOIDS
    assert second.fired is True


def test_phase_lock_delay_requires_consecutive_spatial_phase_density_satisfaction() -> None:
    """Phase lock fires only after its spatial, phase and density guards hold for the delay."""
    net = PlasmoidMergerPetriNet(_spec(), seed=15)
    for observation in _nominal_campaign()[:5]:
        net.step(observation)

    first = net.step(
        _obs(separation_m=0.0008, reconnection_flux_norm=0.92, density_asymmetry=0.06, phase_lock_error_rad=0.006)
    )
    second = net.step(
        _obs(separation_m=0.0007, reconnection_flux_norm=0.93, density_asymmetry=0.05, phase_lock_error_rad=0.005)
    )
    third = net.step(
        _obs(separation_m=0.0006, reconnection_flux_norm=0.94, density_asymmetry=0.04, phase_lock_error_rad=0.004)
    )

    assert first.place is MergerPlace.COALESCENCE
    assert first.transition is MergerTransition.ACHIEVE_PHASE_LOCK
    assert second.place is MergerPlace.COALESCENCE
    assert second.dwell_ticks == 2
    assert third.place is MergerPlace.PHASE_LOCKED
    assert third.fired is True


def test_guard_drop_clears_pending_transition_and_stalls() -> None:
    """A guard that drops clears the pending transition and the net stalls."""
    net = PlasmoidMergerPetriNet(_spec(), seed=12)
    net.step(_obs(separation_m=0.0015))
    pending = net.step(_obs(separation_m=0.0014, reconnection_flux_norm=0.80))
    stalled = net.step(_obs(separation_m=0.0013, reconnection_flux_norm=0.10))
    repeated = net.step(_obs(separation_m=0.0012, reconnection_flux_norm=0.82))

    assert pending.reason == "waiting for transition delay"
    assert stalled.place is MergerPlace.CONTACT
    assert stalled.transition is None
    assert stalled.reason == "no transition enabled"
    assert repeated.place is MergerPlace.CONTACT
    assert repeated.dwell_ticks == 1


def test_unsafe_tilt_or_asymmetry_routes_to_abort_sink() -> None:
    """Unsafe tilt or asymmetry moves the token to the abort sink."""
    net = PlasmoidMergerPetriNet(_spec(), seed=13)

    step = net.step(_obs(separation_m=0.0015, density_asymmetry=0.40, tilt_growth_rate_s=8.0e4))

    assert step.place is MergerPlace.ABORT
    assert step.transition is MergerTransition.ABORT_UNSTABLE
    assert step.fired is True
    assert step.marking.tokens[MergerPlace.ABORT] == 1


def test_stochastic_hold_preserves_place_until_fire_probability_allows() -> None:
    """A stochastic hold keeps the place until the fire probability allows the transition."""
    spec = replace(_spec(), firing_probability=0.000001)
    net = PlasmoidMergerPetriNet(spec, seed=31)

    step = net.step(_obs(separation_m=0.0015))

    assert step.place is MergerPlace.APPROACH
    assert step.transition is MergerTransition.DETECT_CONTACT
    assert step.reason == "stochastic hold"
    assert step.marking.tokens[MergerPlace.APPROACH] == 1


def test_reset_copy_and_terminal_places_are_stable() -> None:
    """A terminal place stays put, and reset returns to approach with an empty log."""
    net = PlasmoidMergerPetriNet(_spec(), seed=37)
    for observation in _nominal_campaign():
        net.step(observation)
    copied = net.copy()

    terminal = copied.step(_obs(separation_m=0.0010, reconnection_flux_norm=1.0, density_asymmetry=0.0))
    assert terminal.place is MergerPlace.PHASE_LOCKED
    assert terminal.transition is None
    assert terminal.reason == "no transition enabled"

    net.reset(seed=41)
    assert net.place is MergerPlace.APPROACH
    assert net.audit_log == ()
    assert net.marking().tokens[MergerPlace.APPROACH] == 1


def test_reset_without_seed_clears_state_without_reseeding_rng() -> None:
    """Reset without a seed clears the state but keeps the random stream."""
    spec = replace(_spec(), firing_probability=0.5)
    net = PlasmoidMergerPetriNet(spec, seed=37)
    net.step(_obs(separation_m=0.0015))
    copied_rng_state = net.copy()

    net.reset()
    copied_rng_state.reset()

    assert net.place is MergerPlace.APPROACH
    assert net.audit_log == ()
    assert net.step(_obs(separation_m=0.0015)).reason == copied_rng_state.step(_obs(separation_m=0.0015)).reason


def test_boundedness_verification_passes_required_budget() -> None:
    """Boundedness holds over 100 trials of 500 steps."""
    report = verify_merger_boundedness(_spec(), trials=100, steps_per_trial=500, seed=17)

    assert report.passed is True
    assert report.trials == 100
    assert report.steps_per_trial == 500
    assert report.failures == ()
    assert report.max_tokens_per_place <= 1


class _DuplicatingNet(PlasmoidMergerPetriNet):
    """The merger net with a fault: its approach place shows a second token."""

    def marking(self) -> MergerMarking:
        """Return the real marking with one token too many."""
        tokens = {**super().marking().tokens, MergerPlace.APPROACH: 2}
        return MergerMarking(tokens=tokens, total_tokens=sum(tokens.values()))


def test_boundedness_verification_reports_broken_one_safe_marking() -> None:
    """A net that shows two tokens in one place fails the campaign."""
    report = verify_merger_boundedness(_spec(), trials=1, steps_per_trial=1, seed=17, net_type=_DuplicatingNet)

    assert report.passed is False
    assert report.failures == ("trial 0 step 0 broke one-safe marking",)
    assert report.max_tokens_per_place == 2


def test_liveness_verification_passes_required_budget() -> None:
    """Liveness reaches phase lock in all 1000 trials of 200 steps."""
    report = verify_merger_liveness(_spec(), trials=1000, steps_per_trial=200, seed=19)

    assert report.passed is True
    assert report.trials == 1000
    assert report.steps_per_trial == 200
    assert report.failures == ()
    assert report.terminal_counts[MergerPlace.PHASE_LOCKED] == 1000


def test_liveness_reports_failure_when_budget_is_too_short() -> None:
    """Too short a budget leaves trials in contact and is reported."""
    report = verify_merger_liveness(_spec(), trials=2, steps_per_trial=1, seed=43)

    assert report.passed is False
    assert len(report.failures) == 2
    assert report.terminal_counts[MergerPlace.CONTACT] == 2


@settings(max_examples=64, deadline=None)
@given(
    separation_m=st.floats(min_value=0.0, max_value=0.01, allow_nan=False, allow_infinity=False),
    relative_velocity_m_s=st.floats(min_value=0.0, max_value=4.0e5, allow_nan=False, allow_infinity=False),
    phase_lock_error_rad=st.floats(min_value=0.0, max_value=0.2, allow_nan=False, allow_infinity=False),
    reconnection_flux_norm=st.floats(min_value=0.0, max_value=1.0, allow_nan=False, allow_infinity=False),
    density_asymmetry=st.floats(min_value=0.0, max_value=0.5, allow_nan=False, allow_infinity=False),
    tilt_growth_rate_s=st.floats(min_value=-1.0e4, max_value=1.0e5, allow_nan=False, allow_infinity=False),
)
def test_step_preserves_one_safe_marking_for_finite_observations(
    separation_m: float,
    relative_velocity_m_s: float,
    phase_lock_error_rad: float,
    reconnection_flux_norm: float,
    density_asymmetry: float,
    tilt_growth_rate_s: float,
) -> None:
    """Any finite observation keeps exactly one token."""
    net = PlasmoidMergerPetriNet(_spec(), seed=23)

    step = net.step(
        _obs(
            separation_m=separation_m,
            relative_velocity_m_s=relative_velocity_m_s,
            phase_lock_error_rad=phase_lock_error_rad,
            reconnection_flux_norm=reconnection_flux_norm,
            density_asymmetry=density_asymmetry,
            tilt_growth_rate_s=tilt_growth_rate_s,
        )
    )

    assert step.marking.total_tokens == 1
    assert max(step.marking.tokens.values()) == 1


def test_validation_rejects_invalid_probabilities_thresholds_and_observations() -> None:
    """Invalid thresholds, probabilities, delays and observations are refused."""
    with pytest.raises(ValueError, match="contact_separation_m must be strictly positive"):
        replace(_spec(), contact_separation_m=0.0)
    with pytest.raises(ValueError, match="max_tilt_growth_rate_s must be non-negative"):
        replace(_spec(), max_tilt_growth_rate_s=-1.0)
    with pytest.raises(ValueError, match="coalescence_density_asymmetry_max must not exceed"):
        replace(_spec(), coalescence_density_asymmetry_max=0.5, abort_density_asymmetry_max=0.4)
    with pytest.raises(ValueError, match="firing_probability must lie in"):
        replace(_spec(), firing_probability=1.5)
    with pytest.raises(ValueError, match="contact_delay_ticks must be at least 1"):
        replace(_spec(), contact_delay_ticks=0)
    with pytest.raises(ValueError, match="reconnection_delay_ticks must be an integer tick count"):
        replace(_spec(), reconnection_delay_ticks=cast(int, 1.5))
    with pytest.raises(ValueError, match="phase_lock_delay_ticks must be an integer tick count"):
        replace(_spec(), phase_lock_delay_ticks=cast(int, True))
    with pytest.raises(ValueError, match="separation_m must be non-negative"):
        _obs(separation_m=-1.0)
    with pytest.raises(ValueError, match="reconnection_flux_norm must lie in"):
        _obs(reconnection_flux_norm=1.2)
    with pytest.raises(ValueError, match="tilt_growth_rate_s must be finite"):
        _obs(tilt_growth_rate_s=float("nan"))
    with pytest.raises(ValueError, match="trials must be at least 1"):
        verify_merger_boundedness(_spec(), trials=0, steps_per_trial=1)
    with pytest.raises(ValueError, match="steps_per_trial must be at least 1"):
        verify_merger_liveness(_spec(), trials=1, steps_per_trial=0)


class _TokenNet:
    """A small Petri net of its own with the builder methods of CONTROL's net."""

    def __init__(self) -> None:
        self.tokens: dict[str, float] = {}
        self.thresholds: dict[str, float] = {}
        self.delays: dict[str, int] = {}
        self.arcs: list[tuple[str, str, float]] = []
        self.compiled = False

    def add_place(self, name: str, initial_tokens: float = 0.0) -> None:
        """Add a place with its tokens."""
        self.tokens[name] = initial_tokens

    def add_transition(self, name: str, threshold: float = 0.5, delay_ticks: int = 0) -> None:
        """Add a transition with its threshold and delay."""
        self.thresholds[name] = threshold
        self.delays[name] = delay_ticks

    def add_arc(self, source: str, target: str, weight: float = 1.0, inhibitor: bool = False) -> None:
        """Add an arc between a known place and a known transition."""
        assert not inhibitor
        assert (source in self.tokens) != (source in self.thresholds)
        assert (target in self.tokens) != (target in self.thresholds)
        self.arcs.append((source, target, weight))

    def compile(self, *, strict_validation: bool) -> None:
        """Take the net as complete."""
        assert strict_validation
        self.compiled = True

    def enabled(self) -> list[str]:
        """Return the transitions whose input tokens reach their threshold."""
        mass = dict.fromkeys(self.thresholds, 0.0)
        for source, target, weight in self.arcs:
            if target in mass:
                mass[target] += weight * self.tokens[source]
        return [name for name, threshold in self.thresholds.items() if mass[name] >= threshold]

    def fire(self, transition: str) -> None:
        """Move the tokens of one transition."""
        for source, target, weight in self.arcs:
            if target == transition:
                self.tokens[source] -= weight
            elif source == transition:
                self.tokens[target] += weight


def test_control_export_moves_one_token_along_the_nominal_path() -> None:
    """From each place the nominal transition and an abort can fire; nothing leaves phase_locked."""
    net = build_control_petri_net(_spec(), net_factory=_TokenNet)
    assert net.compiled
    path = [
        (MergerPlace.APPROACH, MergerTransition.DETECT_CONTACT),
        (MergerPlace.CONTACT, MergerTransition.FORM_RECONNECTION_LAYER),
        (MergerPlace.RECONNECTION, MergerTransition.COALESCE_PLASMOIDS),
        (MergerPlace.COALESCENCE, MergerTransition.ACHIEVE_PHASE_LOCK),
    ]
    for place, transition in path:
        assert net.tokens == {name.value: float(name is place) for name in MergerPlace}
        assert net.enabled() == [transition.value, f"abort_unstable_from_{place.value}"]
        net.fire(transition.value)
    assert net.tokens == {name.value: float(name is MergerPlace.PHASE_LOCKED) for name in MergerPlace}
    assert net.enabled() == []


@pytest.mark.parametrize("steps", [0, 1, 2, 3])
def test_control_export_aborts_from_every_place_that_is_not_terminal(steps: int) -> None:
    """The abort transition of a place moves its token to abort, where it stays."""
    net = build_control_petri_net(_spec(), net_factory=_TokenNet)
    for _ in range(steps):
        net.fire(net.enabled()[0])
    net.fire(net.enabled()[1])
    assert net.tokens == {name.value: float(name is MergerPlace.ABORT) for name in MergerPlace}
    assert net.enabled() == []


def test_control_export_counts_the_delay_after_the_enabling_tick() -> None:
    """Each delay is one less than in the specification, whose count includes the enabling tick."""
    net = build_control_petri_net(_spec(), net_factory=_TokenNet)
    aborts = {f"abort_unstable_from_{place}": 0 for place in ("approach", "contact", "reconnection", "coalescence")}
    assert net.delays == {
        "detect_contact": 0,
        "form_reconnection_layer": 1,
        "coalesce_plasmoids": 1,
        "achieve_phase_lock": 2,
        **aborts,
    }


def test_control_export_needs_an_installed_control(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without a net of its own the export asks for the installed CONTROL."""
    monkeypatch.setitem(sys.modules, "scpn_control", None)
    monkeypatch.setitem(sys.modules, "scpn_control.scpn.structure", None)
    with pytest.raises(ModuleNotFoundError, match="scpn_control"):
        build_control_petri_net(_spec())


@pytest.mark.usefixtures("without_rust_extension")
def test_dispatched_merger_falls_back_to_python_when_rust_unavailable() -> None:
    """Without Rust the dispatched net is the Python one."""
    net = dispatched_plasmoid_merger_petri_net(_spec(), seed=29)

    assert isinstance(net, PlasmoidMergerPetriNet)
    assert asdict(net.marking())["total_tokens"] == 1


@pytest.mark.usefixtures("incomplete_rust_extension")
def test_dispatched_merger_falls_back_to_python_when_rust_adapter_is_unavailable() -> None:
    """When the Rust adapter cannot load, the dispatched net is the Python one."""
    net = dispatched_plasmoid_merger_petri_net(_spec(), seed=31)

    assert isinstance(net, PlasmoidMergerPetriNet)
    assert asdict(net.marking())["total_tokens"] == 1


def test_rust_backed_plasmoid_merger_exposes_full_api() -> None:
    """The Rust-backed net exposes place, log, marking and reset; skip without Rust."""
    from scpn_mif_core._dispatch import is_rust_available

    if not is_rust_available():
        pytest.skip("rust extension not built")

    import scpn_mif_core.lifecycle as lifecycle

    net = lifecycle.dispatched_plasmoid_merger_petri_net(_spec(), seed=7)

    assert net.place is MergerPlace.APPROACH
    assert net.audit_log == ()
    assert asdict(net.marking())["total_tokens"] == 1

    net.reset(seed=11)
    assert net.place is MergerPlace.APPROACH


def test_lcg_randrange_rejects_non_positive_stop() -> None:
    """The generator refuses a non-positive range end."""
    from scpn_mif_core.lifecycle.plasmoid_merger_petri_net import _Lcg

    with pytest.raises(ValueError, match="at least 1"):
        _Lcg(7).randrange(0)


def _advance_to_place(net: PlasmoidMergerPetriNet, place: MergerPlace) -> None:
    """Step the nominal campaign until the net first enters ``place``."""
    for observation in _nominal_campaign():
        if net.place is place:
            return
        net.step(observation)
    assert net.place is place


def test_reconnection_place_holds_when_coalescence_guard_unmet() -> None:
    """Low reconnection flux leaves coalescence disabled."""
    net = PlasmoidMergerPetriNet(_spec(), seed=7)
    _advance_to_place(net, MergerPlace.RECONNECTION)

    # Reconnection flux below the minimum leaves the coalescence transition
    # disabled while the place stays safe (low tilt and density).
    held = net.enabled_transition(_obs(reconnection_flux_norm=0.0, density_asymmetry=0.04, tilt_growth_rate_s=1.0e3))

    assert held is None


def test_coalescence_place_holds_when_phase_lock_guard_unmet() -> None:
    """Phase error above tolerance leaves phase lock disabled."""
    net = PlasmoidMergerPetriNet(_spec(), seed=7)
    _advance_to_place(net, MergerPlace.COALESCENCE)

    # Phase-lock error above tolerance leaves the phase-lock transition disabled
    # while the observation stays safe and spatially within contact.
    held = net.enabled_transition(
        _obs(phase_lock_error_rad=0.5, separation_m=0.0008, density_asymmetry=0.04, tilt_growth_rate_s=1.0e3)
    )

    assert held is None
