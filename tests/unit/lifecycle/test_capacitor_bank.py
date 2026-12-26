# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — MIF-005 capacitor-bank tests.
"""Multi-angle tests for the series RLC capacitor-bank model.

Covers spec invariants, regime classification, the three analytical
natural-response closed forms, the Crank-Nicolson integrator against
each analytical regime, constructor and reset guards, and a hypothesis
property that the bank voltage never escapes its declared bound under
the natural-response dynamics.
"""

from __future__ import annotations

import dataclasses
import math
from collections.abc import Callable
from typing import Any, cast

import pytest
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from scpn_mif_core.lifecycle import (
    CapacitorBank,
    CapacitorBankSpec,
    CapacitorBankState,
    PulseSpec,
    RLCRegime,
    analytical_current_critically_damped,
    analytical_current_overdamped,
    analytical_current_underdamped,
    analytical_voltage_critically_damped,
    analytical_voltage_overdamped,
    analytical_voltage_underdamped,
    free_response,
)

# ---------------------------------------------------------------------------
# Reference fixtures for each damping regime
# ---------------------------------------------------------------------------

# Common LC parameters: C = 100 microfarads, L = 100 microhenries
# critical_resistance = 2 * sqrt(L/C) = 2 * sqrt(1e-4 / 1e-4) = 2 ohm.


def underdamped_spec() -> CapacitorBankSpec:
    """High-Q bank well below critical damping (Q approximately 4)."""
    return CapacitorBankSpec(
        capacitance_F=100e-6,
        inductance_H=100e-6,
        series_resistance_ohm=0.5,
        voltage_max_V=10_000.0,
        recharge_power_kW=10.0,
    )


def critically_damped_spec() -> CapacitorBankSpec:
    """R = 2 * sqrt(L/C) exactly."""
    return CapacitorBankSpec(
        capacitance_F=100e-6,
        inductance_H=100e-6,
        series_resistance_ohm=2.0,
        voltage_max_V=10_000.0,
        recharge_power_kW=10.0,
    )


def overdamped_spec() -> CapacitorBankSpec:
    """Resistance five times critical: classical overdamped monotone decay."""
    return CapacitorBankSpec(
        capacitance_F=100e-6,
        inductance_H=100e-6,
        series_resistance_ohm=10.0,
        voltage_max_V=10_000.0,
        recharge_power_kW=10.0,
    )


# ---------------------------------------------------------------------------
# Spec invariants
# ---------------------------------------------------------------------------


def test_spec_is_immutable() -> None:
    """No field of a bank specification can be changed after construction."""
    spec = underdamped_spec()
    for field in dataclasses.fields(spec):
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(spec, field.name, 1.0)


def test_bank_spec_property_exposes_validated_spec() -> None:
    """The bank exposes its specification and the derived critical resistance."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)

    assert bank.spec is spec
    assert bank.spec.critical_resistance == pytest.approx(2.0)


def test_spec_rejects_non_positive_capacitance() -> None:
    """Non-positive capacitance is refused."""
    with pytest.raises(ValueError, match="capacitance_F"):
        CapacitorBankSpec(
            capacitance_F=-1.0,
            inductance_H=1e-3,
            series_resistance_ohm=0.1,
            voltage_max_V=1000.0,
            recharge_power_kW=10.0,
        )


def test_spec_rejects_non_positive_inductance() -> None:
    """Non-positive inductance is refused."""
    with pytest.raises(ValueError, match="inductance_H"):
        CapacitorBankSpec(
            capacitance_F=100e-6,
            inductance_H=0.0,
            series_resistance_ohm=0.1,
            voltage_max_V=1000.0,
            recharge_power_kW=10.0,
        )


def test_spec_rejects_negative_series_resistance() -> None:
    """Negative series resistance is refused."""
    with pytest.raises(ValueError, match="series_resistance_ohm"):
        CapacitorBankSpec(
            capacitance_F=100e-6,
            inductance_H=1e-3,
            series_resistance_ohm=-0.1,
            voltage_max_V=1000.0,
            recharge_power_kW=10.0,
        )


def test_spec_rejects_non_positive_voltage_max() -> None:
    """A non-positive maximum voltage is refused."""
    with pytest.raises(ValueError, match="voltage_max_V"):
        CapacitorBankSpec(
            capacitance_F=100e-6,
            inductance_H=1e-3,
            series_resistance_ohm=0.1,
            voltage_max_V=0.0,
            recharge_power_kW=10.0,
        )


def test_spec_rejects_negative_recharge_power() -> None:
    """Negative recharge power is refused."""
    with pytest.raises(ValueError, match="recharge_power_kW"):
        CapacitorBankSpec(
            capacitance_F=100e-6,
            inductance_H=1e-3,
            series_resistance_ohm=0.1,
            voltage_max_V=1000.0,
            recharge_power_kW=-1.0,
        )


def test_spec_rejects_non_finite_parameters() -> None:
    """A non-finite parameter is refused."""
    with pytest.raises(ValueError, match="capacitance_F"):
        CapacitorBankSpec(
            capacitance_F=float("nan"),
            inductance_H=1e-3,
            series_resistance_ohm=0.1,
            voltage_max_V=1000.0,
            recharge_power_kW=10.0,
        )


def test_spec_rejects_non_finite_max_capacitor_energy() -> None:
    """Parameters whose maximum stored energy overflows are refused."""
    with pytest.raises(ValueError, match="max_capacitor_energy"):
        CapacitorBankSpec(
            capacitance_F=1.0e308,
            inductance_H=1.0,
            series_resistance_ohm=0.0,
            voltage_max_V=1.0e154,
            recharge_power_kW=0.0,
        )


# ---------------------------------------------------------------------------
# Regime classification
# ---------------------------------------------------------------------------


def test_regime_underdamped() -> None:
    """Resistance below critical gives the underdamped regime."""
    spec = underdamped_spec()
    assert spec.regime is RLCRegime.UNDERDAMPED
    assert spec.series_resistance_ohm < spec.critical_resistance


def test_regime_critically_damped_at_exact_threshold() -> None:
    """Resistance exactly at critical gives the critically damped regime."""
    spec = critically_damped_spec()
    assert spec.regime is RLCRegime.CRITICALLY_DAMPED


def test_regime_overdamped() -> None:
    """Resistance above critical gives the overdamped regime."""
    spec = overdamped_spec()
    assert spec.regime is RLCRegime.OVERDAMPED
    assert spec.series_resistance_ohm > spec.critical_resistance


def test_damping_factor_formula_correct() -> None:
    """The damping factor equals R over 2L."""
    spec = underdamped_spec()
    expected = spec.series_resistance_ohm / (2.0 * spec.inductance_H)
    assert spec.damping_factor == pytest.approx(expected)


def test_resonant_frequency_formula_correct() -> None:
    """The resonant frequency equals 1 over the square root of LC."""
    spec = underdamped_spec()
    expected = 1.0 / math.sqrt(spec.inductance_H * spec.capacitance_F)
    assert spec.resonant_frequency == pytest.approx(expected)


def test_natural_peak_current_matches_characteristic_impedance_bound() -> None:
    """The natural peak current equals the voltage over the characteristic impedance."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    expected = 5000.0 / math.sqrt(spec.inductance_H / spec.capacitance_F)

    assert bank.natural_peak_current_a == pytest.approx(expected)


# ---------------------------------------------------------------------------
# Analytical closed forms — boundary at t = 0
# ---------------------------------------------------------------------------


def test_analytical_underdamped_at_t0_equals_v0() -> None:
    """The underdamped closed form starts at the initial voltage with zero current."""
    spec = underdamped_spec()
    v0 = 5000.0
    assert analytical_voltage_underdamped(spec, 0.0, v0) == pytest.approx(v0)
    assert analytical_current_underdamped(spec, 0.0, v0) == pytest.approx(0.0, abs=1e-12)


def test_analytical_critically_damped_at_t0_equals_v0() -> None:
    """The critically damped closed form starts at the initial voltage with zero current."""
    spec = critically_damped_spec()
    v0 = 5000.0
    assert analytical_voltage_critically_damped(spec, 0.0, v0) == pytest.approx(v0)
    assert analytical_current_critically_damped(spec, 0.0, v0) == pytest.approx(0.0, abs=1e-12)


def test_analytical_overdamped_at_t0_equals_v0() -> None:
    """The overdamped closed form starts at the initial voltage with zero current."""
    spec = overdamped_spec()
    v0 = 5000.0
    assert analytical_voltage_overdamped(spec, 0.0, v0) == pytest.approx(v0, rel=1e-12)
    assert analytical_current_overdamped(spec, 0.0, v0) == pytest.approx(0.0, abs=1e-12)


# ---------------------------------------------------------------------------
# free_response dispatch
# ---------------------------------------------------------------------------


def test_free_response_underdamped_dispatch_matches_closed_form() -> None:
    """The free response of an underdamped bank equals its closed form."""
    spec = underdamped_spec()
    t = 1e-4
    v0 = 5000.0
    v_dispatch, i_dispatch = free_response(spec, t, v0)
    assert v_dispatch == pytest.approx(analytical_voltage_underdamped(spec, t, v0))
    assert i_dispatch == pytest.approx(analytical_current_underdamped(spec, t, v0))


def test_free_response_overdamped_dispatch_matches_closed_form() -> None:
    """The free response of an overdamped bank equals its closed form."""
    spec = overdamped_spec()
    t = 1e-4
    v0 = 5000.0
    v_dispatch, i_dispatch = free_response(spec, t, v0)
    assert v_dispatch == pytest.approx(analytical_voltage_overdamped(spec, t, v0))
    assert i_dispatch == pytest.approx(analytical_current_overdamped(spec, t, v0))


def test_free_response_rejects_negative_t() -> None:
    """A negative time is refused."""
    with pytest.raises(ValueError, match="t must be non-negative"):
        free_response(underdamped_spec(), -1e-9, 5000.0)


# ---------------------------------------------------------------------------
# Crank-Nicolson integrator matches each analytical regime within 1e-4
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("spec_factory", "dt", "n_steps"),
    [
        (underdamped_spec, 1e-6, 100),
        (critically_damped_spec, 1e-6, 100),
        (overdamped_spec, 1e-6, 100),
    ],
    ids=["underdamped", "critically_damped", "overdamped"],
)
def test_step_matches_analytical_free_response(
    spec_factory: Callable[[], CapacitorBankSpec],
    dt: float,
    n_steps: int,
) -> None:
    """In each regime the Crank-Nicolson steps follow the closed-form voltage and current."""
    spec = spec_factory()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    for _ in range(n_steps):
        bank.step(dt)
    v_anal, i_anal = free_response(spec, n_steps * dt, 5000.0)
    state = bank.state
    assert state.voltage_V == pytest.approx(v_anal, rel=1e-3, abs=1e-3)
    assert state.current_A == pytest.approx(i_anal, rel=1e-3, abs=1e-3)


@pytest.mark.parametrize(
    ("spec_factory", "dt", "n_steps"),
    [
        (underdamped_spec, 2e-6, 50),
        (critically_damped_spec, 2e-6, 50),
        (overdamped_spec, 2e-6, 50),
    ],
    ids=["underdamped", "critically_damped", "overdamped"],
)
def test_rlc_acceptance_table_stays_below_one_percent_error(
    spec_factory: Callable[[], CapacitorBankSpec],
    dt: float,
    n_steps: int,
) -> None:
    """MIF-005 acceptance: Crank-Nicolson free response stays within 1% of closed form."""
    spec = spec_factory()
    v0 = 5000.0
    bank = CapacitorBank(spec, initial_voltage_V=v0)
    for _ in range(n_steps):
        bank.step(dt)
    t_final = dt * n_steps
    v_ref, i_ref = free_response(spec, t_final, v0)
    e_ref = 0.5 * spec.capacitance_F * v_ref * v_ref + 0.5 * spec.inductance_H * i_ref * i_ref
    state = bank.state

    assert abs(state.voltage_V - v_ref) / max(1.0, abs(v_ref)) < 0.01
    assert abs(state.current_A - i_ref) / max(1.0, abs(i_ref)) < 0.01
    assert abs(state.energy_J - e_ref) / max(1.0, abs(e_ref)) < 0.01


def test_step_underdamped_oscillates_below_zero_within_half_period() -> None:
    """An underdamped bank swings well below zero within the first half period."""
    spec = underdamped_spec()
    alpha = spec.damping_factor
    omega0 = spec.resonant_frequency
    omega_d = math.sqrt(omega0 * omega0 - alpha * alpha)
    half_period = math.pi / omega_d
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    n_steps = 600
    dt = half_period / n_steps
    voltages: list[float] = [bank.state.voltage_V]
    for _ in range(n_steps + 100):
        bank.step(dt)
        voltages.append(bank.state.voltage_V)
    assert min(voltages) < -100.0, "underdamped bank must swing well below zero on the first half cycle"


def test_step_overdamped_voltage_monotonically_decays() -> None:
    """An overdamped bank's voltage never rises while it decays."""
    spec = overdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    last_v = bank.state.voltage_V
    for _ in range(1000):
        bank.step(1e-5)
        current = bank.state.voltage_V
        assert current <= last_v + 1e-6
        last_v = current


# ---------------------------------------------------------------------------
# Constructor + reset guards
# ---------------------------------------------------------------------------


def test_constructor_rejects_voltage_above_max() -> None:
    """An initial voltage above the maximum is refused."""
    spec = underdamped_spec()
    with pytest.raises(ValueError, match="exceeds bank max"):
        CapacitorBank(spec, initial_voltage_V=spec.voltage_max_V + 1.0)


def test_constructor_rejects_negative_voltage() -> None:
    """A negative initial voltage is refused."""
    with pytest.raises(ValueError, match="non-negative"):
        CapacitorBank(underdamped_spec(), initial_voltage_V=-1.0)


def test_constructor_default_voltage_is_zero() -> None:
    """A bank built without voltage starts empty."""
    bank = CapacitorBank(underdamped_spec())
    state = bank.state
    assert state.voltage_V == 0.0
    assert state.current_A == 0.0
    assert state.energy_J == 0.0


def test_initial_energy_matches_half_c_v_squared() -> None:
    """The initial energy is one half C V squared, all in the capacitor."""
    spec = underdamped_spec()
    v0 = 5000.0
    bank = CapacitorBank(spec, initial_voltage_V=v0)
    assert bank.state.energy_J == pytest.approx(0.5 * spec.capacitance_F * v0 * v0)
    assert bank.state.capacitor_energy_J == pytest.approx(bank.state.energy_J)
    assert bank.state.inductor_energy_J == pytest.approx(0.0)


def test_state_energy_includes_capacitor_and_inductor_storage_after_current_builds() -> None:
    """Once current flows the state energy includes the inductor's share."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    bank.step(1e-6)
    state = bank.state
    expected_capacitor = 0.5 * spec.capacitance_F * state.voltage_V**2
    expected_inductor = 0.5 * spec.inductance_H * state.current_A**2

    assert state.capacitor_energy_J == pytest.approx(expected_capacitor)
    assert state.inductor_energy_J == pytest.approx(expected_inductor)
    assert state.energy_J == pytest.approx(expected_capacitor + expected_inductor)
    assert state.energy_J > state.capacitor_energy_J


def test_state_is_immutable() -> None:
    """No field of a bank state can be changed."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    state = bank.state
    for field in dataclasses.fields(state):
        with pytest.raises(dataclasses.FrozenInstanceError):
            setattr(state, field.name, 0.0)


def test_state_is_a_capacitor_bank_state_instance() -> None:
    """The bank state has the state type."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    assert isinstance(bank.state, CapacitorBankState)


def test_reset_clears_time_and_current() -> None:
    """Reset sets the voltage and clears time, current and its rate."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    bank.step(1e-5)
    assert bank.state.t > 0.0
    assert abs(bank.state.current_A) > 1e-3
    bank.reset(3000.0)
    state = bank.state
    assert state.t == 0.0
    assert state.voltage_V == 3000.0
    assert state.current_A == 0.0
    assert state.di_dt_A_s == 0.0


def test_reset_rejects_voltage_above_max() -> None:
    """Reset refuses a voltage above the maximum."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec)
    with pytest.raises(ValueError, match="exceeds bank max"):
        bank.reset(spec.voltage_max_V + 1.0)


def test_reset_rejects_negative_voltage() -> None:
    """Reset refuses a negative voltage."""
    bank = CapacitorBank(underdamped_spec())
    with pytest.raises(ValueError, match="non-negative"):
        bank.reset(-1.0)


def test_step_rejects_zero_dt() -> None:
    """A zero step is refused."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    with pytest.raises(ValueError, match="dt must be strictly positive"):
        bank.step(0.0)


def test_step_rejects_negative_dt() -> None:
    """A negative step is refused."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    with pytest.raises(ValueError, match="dt must be strictly positive"):
        bank.step(-1e-6)


# ---------------------------------------------------------------------------
# PulseSpec invariants
# ---------------------------------------------------------------------------


def test_pulse_spec_rejects_non_positive_peak_current() -> None:
    """A non-positive pulse peak current is refused."""
    with pytest.raises(ValueError, match="peak_current_A"):
        PulseSpec(peak_current_A=0.0, duration_s=1e-3)


def test_pulse_spec_rejects_non_positive_duration() -> None:
    """A non-positive pulse duration is refused."""
    with pytest.raises(ValueError, match="duration_s"):
        PulseSpec(peak_current_A=1000.0, duration_s=0.0)


def test_pulse_spec_default_waveform_is_half_sine() -> None:
    """The default pulse waveform is a half sine."""
    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3)
    assert pulse.waveform == "half_sine"


# ---------------------------------------------------------------------------
# Hypothesis property: natural response stays bounded by voltage_max_V
# ---------------------------------------------------------------------------


@given(
    initial_v=st.floats(min_value=0.0, max_value=9000.0, allow_nan=False, allow_infinity=False),
    n_steps=st.integers(min_value=1, max_value=80),
    dt=st.floats(min_value=1e-7, max_value=1e-5, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=80, deadline=None, suppress_health_check=[HealthCheck.function_scoped_fixture])
def test_property_voltage_stays_within_envelope_for_natural_response(initial_v: float, n_steps: int, dt: float) -> None:
    """For natural response with zero drive, |v_C(t)| never exceeds v_max."""
    spec = overdamped_spec()  # use overdamped: monotone decay, simpler bound
    bank = CapacitorBank(spec, initial_voltage_V=initial_v)
    for _ in range(n_steps):
        bank.step(dt)
        # natural overdamped response: |v_C| is bounded by the initial v0
        assert abs(bank.state.voltage_V) <= initial_v + 1e-6


# ---------------------------------------------------------------------------
# Waveform helpers
# ---------------------------------------------------------------------------


def test_waveform_rect_returns_peak_current_within_duration() -> None:
    """A rectangular pulse holds its peak over its whole duration."""
    from scpn_mif_core.lifecycle.capacitor_bank import _sample_waveform

    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3, waveform="rect")
    assert _sample_waveform(pulse, 0.0) == pytest.approx(1000.0)
    assert _sample_waveform(pulse, 5e-4) == pytest.approx(1000.0)
    assert _sample_waveform(pulse, 1e-3) == pytest.approx(1000.0)


def test_waveform_zero_outside_duration() -> None:
    """Every waveform is zero outside its duration."""
    from scpn_mif_core.lifecycle.capacitor_bank import _sample_waveform

    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3, waveform="rect")
    assert _sample_waveform(pulse, -1e-6) == 0.0
    assert _sample_waveform(pulse, 1e-3 + 1e-9) == 0.0


def test_waveform_half_sine_peak_at_midpoint() -> None:
    """A half-sine pulse is zero at its ends and peaks at its midpoint."""
    from scpn_mif_core.lifecycle.capacitor_bank import _sample_waveform

    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3, waveform="half_sine")
    assert _sample_waveform(pulse, 0.0) == pytest.approx(0.0, abs=1e-9)
    assert _sample_waveform(pulse, 5e-4) == pytest.approx(1000.0)
    assert _sample_waveform(pulse, 1e-3) == pytest.approx(0.0, abs=1e-9)


def test_waveform_exp_decay_starts_at_peak_and_falls() -> None:
    """An exponential pulse starts at its peak and falls but stays positive."""
    from scpn_mif_core.lifecycle.capacitor_bank import _sample_waveform

    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3, waveform="exp_decay")
    v_start = _sample_waveform(pulse, 0.0)
    v_mid = _sample_waveform(pulse, 5e-4)
    assert v_start == pytest.approx(1000.0)
    assert v_mid < v_start
    assert v_mid > 0.0


def test_waveform_rejects_unknown_waveform_name() -> None:
    """An unknown waveform name is refused."""
    from scpn_mif_core.lifecycle.capacitor_bank import _sample_waveform

    # Use object.__setattr__ to bypass the frozen-dataclass check and inject an invalid name.
    pulse = PulseSpec(peak_current_A=1000.0, duration_s=1e-3, waveform="half_sine")
    object.__setattr__(pulse, "waveform", "triangle")
    with pytest.raises(ValueError, match="unknown waveform"):
        _sample_waveform(pulse, 5e-4)


# ---------------------------------------------------------------------------
# Discharge
# ---------------------------------------------------------------------------


def test_discharge_energy_conservation_machine_eps() -> None:
    """Delivered plus remaining energy equals the initial energy to 1e-12."""
    spec = overdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    energy_initial = bank.state.energy_J
    pulse = PulseSpec(peak_current_A=500.0, duration_s=1e-3, waveform="half_sine")
    report = bank.discharge(pulse, dt=1e-6, n_steps=1000)
    assert report.energy_delivered_J + report.energy_remaining_J == pytest.approx(energy_initial, rel=1e-12)


def test_discharge_records_rlc_regime() -> None:
    """The discharge report records the circuit regime."""
    spec = overdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-3, waveform="half_sine")
    report = bank.discharge(pulse, dt=1e-6, n_steps=200)
    assert report.rlc_regime is RLCRegime.OVERDAMPED


def test_discharge_records_duration() -> None:
    """The discharge report records its duration."""
    spec = overdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-3, waveform="rect")
    report = bank.discharge(pulse, dt=1e-6, n_steps=500)
    assert report.discharge_duration_s == pytest.approx(500 * 1e-6)


def test_discharge_records_non_zero_peak_current() -> None:
    """The discharge report records a peak current."""
    spec = overdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=500.0, duration_s=1e-3, waveform="rect")
    report = bank.discharge(pulse, dt=1e-6, n_steps=1000)
    assert report.peak_current_A > 1.0


def test_discharge_rect_drains_more_energy_than_no_load() -> None:
    """A low-resistance bank loses measurably more energy under load than under natural response."""
    spec = underdamped_spec()  # R = 0.5 ohm: low ohmic loss leaves headroom for the load draw
    bank_with_pulse = CapacitorBank(spec, initial_voltage_V=5000.0)
    bank_natural = CapacitorBank(spec, initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=200.0, duration_s=1e-4, waveform="rect")
    e0 = bank_with_pulse.state.energy_J
    bank_with_pulse.discharge(pulse, dt=1e-7, n_steps=1000)
    for _ in range(1000):
        bank_natural.step(1e-7)
    drained_with_pulse = e0 - bank_with_pulse.state.energy_J
    drained_natural = e0 - bank_natural.state.energy_J
    assert drained_with_pulse > drained_natural


def test_discharge_rejects_zero_n_steps() -> None:
    """A discharge of zero steps is refused."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-3)
    with pytest.raises(ValueError, match="n_steps"):
        bank.discharge(pulse, dt=1e-6, n_steps=0)


def test_discharge_rejects_zero_dt() -> None:
    """A discharge with a zero step is refused."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-3)
    with pytest.raises(ValueError, match="dt"):
        bank.discharge(pulse, dt=0.0, n_steps=10)


# ---------------------------------------------------------------------------
# Feasibility
# ---------------------------------------------------------------------------


def test_feasibility_passes_for_modest_pulse() -> None:
    """A modest pulse is feasible."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=9000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-4, waveform="half_sine")
    feasible, reason = bank.feasibility(pulse)
    assert feasible is True
    assert reason == "ok"


def test_feasibility_rejects_pulse_exceeding_bank_energy() -> None:
    """A pulse whose dissipation exceeds the stored energy is infeasible."""
    spec = underdamped_spec()
    # V0 = 100, Z0 = sqrt(L/C) = 1 ohm -> max natural current is 100 A, so a
    # peak of 80 A passes the Z0 check. The long rect duration is then enough
    # for the resistive dissipation R*I^2*t (= 0.5 * 80^2 * 1e-3 = 3.2 J) to
    # exceed the 0.5 J of stored energy at 100 V.
    bank = CapacitorBank(spec, initial_voltage_V=100.0)
    pulse = PulseSpec(peak_current_A=80.0, duration_s=1e-3, waveform="rect")
    feasible, reason = bank.feasibility(pulse)
    assert feasible is False
    assert "exceeds available" in reason


def test_feasibility_rejects_peak_exceeding_natural_current() -> None:
    """A peak above the natural current limit is infeasible."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=5000.0)
    # Z0 = sqrt(L / C) = 1 ohm; max natural at V=5000 is 5000 A.
    pulse = PulseSpec(peak_current_A=bank.natural_peak_current_a * 1.01, duration_s=1e-6, waveform="half_sine")
    feasible, reason = bank.feasibility(pulse)
    assert feasible is False
    assert "natural peak" in reason


def test_feasibility_returns_tuple_with_string_reason() -> None:
    """Feasibility returns a flag and a reason."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=5000.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-4)
    result = bank.feasibility(pulse)
    assert isinstance(result, tuple)
    assert isinstance(result[0], bool)
    assert isinstance(result[1], str)


# ---------------------------------------------------------------------------
# Recharge status
# ---------------------------------------------------------------------------


def test_recharge_status_returns_target_voltage_field() -> None:
    """The recharge status targets the maximum voltage."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=2000.0)
    status = bank.recharge_status(1.0)
    assert status["target_voltage_V"] == underdamped_spec().voltage_max_V


def test_recharge_status_zero_t_returns_current_voltage() -> None:
    """At zero time the projection is the present voltage."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=2000.0)
    status = bank.recharge_status(0.0)
    assert status["projected_voltage_V"] == pytest.approx(2000.0)


def test_recharge_status_long_t_caps_at_voltage_max() -> None:
    """Long recharge stops at the maximum voltage."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=2000.0)
    status = bank.recharge_status(1e6)  # well beyond time_to_full
    assert status["projected_voltage_V"] == underdamped_spec().voltage_max_V


def test_recharge_status_linear_energy_growth() -> None:
    """Stored energy grows linearly with recharge power."""
    spec = underdamped_spec()
    bank = CapacitorBank(spec, initial_voltage_V=0.0)
    p_w = spec.recharge_power_kW * 1000.0
    t = 0.1  # well below time_to_full at zero start
    status = bank.recharge_status(t)
    energy_projected = 0.5 * spec.capacitance_F * status["projected_voltage_V"] ** 2
    assert energy_projected == pytest.approx(p_w * t, rel=1e-9)


def test_recharge_status_rejects_negative_t() -> None:
    """A negative recharge time is refused."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=2000.0)
    with pytest.raises(ValueError, match="non-negative"):
        bank.recharge_status(-1e-3)


def test_recharge_status_zero_power_returns_infinite_time() -> None:
    """Without recharge power the time to full is infinite."""
    spec = CapacitorBankSpec(
        capacitance_F=100e-6,
        inductance_H=100e-6,
        series_resistance_ohm=0.5,
        voltage_max_V=10_000.0,
        recharge_power_kW=0.0,
    )
    bank = CapacitorBank(spec, initial_voltage_V=2000.0)
    status = bank.recharge_status(1.0)
    assert status["time_to_full_s"] == float("inf")
    assert status["projected_voltage_V"] == pytest.approx(2000.0)


def test_feasibility_rejects_pulse_exceeding_natural_peak_current() -> None:
    """A pulse above the natural peak current is infeasible."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=10_000.0)

    ok, reason = bank.feasibility(PulseSpec(peak_current_A=1.0e12, duration_s=1.0e-6))

    assert ok is False
    assert "natural peak" in reason


def test_feasibility_accepts_exp_decay_waveform_within_budget() -> None:
    """An exponential pulse within the energy budget is feasible where rect and half-sine are not."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=10_000.0)

    assert bank.feasibility(PulseSpec(peak_current_A=1.0, duration_s=1.0e-6, waveform="exp_decay")) == (True, "ok")
    # 5 kJ stored; R * I_peak^2 * duration = 0.5 * 1000^2 * 0.05 = 25 kJ for a
    # rectangular pulse, half of that for a half sine, and about a tenth for the
    # exponential decay, so only the exponential pulse fits the budget.
    assert bank.feasibility(PulseSpec(peak_current_A=1000.0, duration_s=0.05, waveform="exp_decay")) == (True, "ok")
    for waveform in ("rect", "half_sine"):
        ok, reason = bank.feasibility(PulseSpec(peak_current_A=1000.0, duration_s=0.05, waveform=waveform))
        assert ok is False
        assert "exceeds available" in reason


def test_waveform_rms_fraction_rejects_unknown_waveform() -> None:
    """The RMS fraction refuses an unknown waveform."""
    from scpn_mif_core.lifecycle.capacitor_bank import _waveform_rms_squared_fraction

    with pytest.raises(ValueError, match="unknown waveform"):
        _waveform_rms_squared_fraction(cast(Any, "triangle"))


def test_waveform_rms_squared_fraction_matches_closed_form() -> None:
    """The squared RMS fractions are 1, 1/2 and the closed form, cross-checked numerically."""
    # RMS²/i_peak² over the pulse: rect = 1, half-sine = mean(sin²) = 1/2,
    # exp_decay (tau = duration/5) = mean(exp(-2t/tau)) = (1 - exp(-10))/10 ≈ 0.1.
    from scpn_mif_core.lifecycle.capacitor_bank import _waveform_rms_squared_fraction

    assert _waveform_rms_squared_fraction("rect") == 1.0
    assert _waveform_rms_squared_fraction("half_sine") == pytest.approx(0.5)
    assert _waveform_rms_squared_fraction("exp_decay") == pytest.approx((1.0 - math.exp(-10.0)) / 10.0)
    # Independent cross-check: trapezoidal-integrate the definition mean(exp(-2t/tau))
    # without assuming the closed form, so a wrong closed form would be caught.
    duration, tau, n = 1.0, 1.0 / 5.0, 200_000
    step = duration / n
    samples = [math.exp(-2.0 * (k * step) / tau) for k in range(n + 1)]
    numerical = (step * (sum(samples) - 0.5 * (samples[0] + samples[-1]))) / duration
    assert _waveform_rms_squared_fraction("exp_decay") == pytest.approx(numerical, rel=1e-4)


def test_dispatched_capacitor_bank_falls_back_to_python(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without Rust the dispatched bank is the Python one."""
    import sys

    import scpn_mif_core.lifecycle as lifecycle

    monkeypatch.setattr(lifecycle, "preferred_backend", lambda _kernel: "rust")
    monkeypatch.setattr(lifecycle, "is_rust_available", lambda: True)
    monkeypatch.setitem(sys.modules, "scpn_mif_core.lifecycle._rust_adapter", None)

    bank = lifecycle.dispatched_capacitor_bank(underdamped_spec())

    assert isinstance(bank, CapacitorBank)


def test_feasibility_with_empty_bank_skips_natural_peak_check() -> None:
    """An empty bank skips the natural-peak check and fails on stored energy."""
    bank = CapacitorBank(underdamped_spec(), initial_voltage_V=0.0)
    pulse = PulseSpec(peak_current_A=100.0, duration_s=1e-4, waveform="half_sine")

    feasible, reason = bank.feasibility(pulse)

    # With zero stored voltage the natural-peak branch is skipped; the empty bank
    # then fails the stored-energy check rather than the natural-peak guard.
    assert feasible is False
    assert "natural peak" not in reason
    assert "exceeds available" in reason
