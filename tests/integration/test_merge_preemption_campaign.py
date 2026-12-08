# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN MIF Core merge-preemption campaign tests

"""Determinism, decision-boundary, and committed-artifact coverage.

The campaign is the reproducible demonstration that the merge-trigger decision
preempts unsafe approaches. These tests assert it is seed-deterministic, that the
fire fraction collapses as the nominal separation crosses the safety envelope,
and that the committed result artifact is coherent — without re-running the full
default sweep, which is deliberately high-resolution.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from types import ModuleType

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
CAMPAIGN_PATH = REPO_ROOT / "campaigns" / "merge_preemption_campaign.py"
RESULT_PATH = REPO_ROOT / "campaigns" / "results" / "merge_preemption.json"

# A small, fast sweep that still straddles the safety envelope (half-tolerance = 1 mm).
_FAST_SEPARATIONS = (3.0e-4, 1.5e-3)
_FAST_TRIALS = 16
_FAST_SEED = 7


def _campaign() -> ModuleType:
    spec = importlib.util.spec_from_file_location("merge_preemption_campaign", CAMPAIGN_PATH)
    assert spec is not None
    assert spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # dataclasses need the module registered to resolve annotations
    spec.loader.exec_module(module)
    return module


CAMPAIGN = _campaign()


def test_campaign_is_seed_deterministic() -> None:
    """Two campaign runs with the same seed give the same result."""
    first = CAMPAIGN.run_campaign(seed=_FAST_SEED, trials_per_point=_FAST_TRIALS, half_separations_m=_FAST_SEPARATIONS)
    second = CAMPAIGN.run_campaign(seed=_FAST_SEED, trials_per_point=_FAST_TRIALS, half_separations_m=_FAST_SEPARATIONS)
    assert first.to_dict() == second.to_dict()


def test_unsafe_separation_is_preempted() -> None:
    """The near point fires more often than the far one, which always aborts as unsafe."""
    result = CAMPAIGN.run_campaign(seed=_FAST_SEED, trials_per_point=_FAST_TRIALS, half_separations_m=_FAST_SEPARATIONS)
    near, far = result.points
    # A tight approach mostly fires; an approach past the safety envelope never fires.
    assert near.fire_fraction > far.fire_fraction
    assert far.fire_fraction == 0.0
    assert far.abort_unsafe_fraction == 1.0


def test_outcome_fractions_sum_to_one() -> None:
    """The four outcome fractions of each point sum to one."""
    result = CAMPAIGN.run_campaign(seed=_FAST_SEED, trials_per_point=_FAST_TRIALS, half_separations_m=_FAST_SEPARATIONS)
    for point in result.points:
        total = (
            point.fire_fraction + point.abort_unsafe_fraction + point.hold_no_lock_fraction + point.abort_bank_fraction
        )
        assert total == 1.0


def test_committed_result_artifact_is_coherent() -> None:
    """The committed result falls from first to last point, ends at zero fire and puts the boundary inside the safety tolerance."""
    payload = json.loads(RESULT_PATH.read_text(encoding="utf-8"))
    points = payload["points"]
    assert points, "committed campaign result has no points"
    assert points[0]["fire_fraction"] > points[-1]["fire_fraction"]
    assert points[-1]["fire_fraction"] == 0.0
    boundary = payload["fire_to_abort_boundary_m"]
    assert boundary is not None
    # The boundary sits below the full safety tolerance (separation = 2 * half-separation).
    assert 0.0 < boundary < payload["safety_tolerance_m"]


def test_render_figure_writes_a_png(tmp_path: Path) -> None:
    """The campaign figure is written as a PNG; skip without matplotlib."""
    # The `make demo` path renders the campaign figure; matplotlib is the `demo`
    # extra, so skip cleanly where it is absent and exercise the path where present.
    pytest.importorskip("matplotlib")
    result = CAMPAIGN.run_campaign(seed=_FAST_SEED, trials_per_point=_FAST_TRIALS, half_separations_m=_FAST_SEPARATIONS)
    path = CAMPAIGN.render_figure(result, path=tmp_path / "merge_preemption.png")
    assert path.exists()
    assert path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    # The figure carries the house metadata set and no tool name.
    image_module = pytest.importorskip("PIL.Image")
    with image_module.open(path) as image:
        text = dict(image.text)
    assert text == {key: value for key, value in CAMPAIGN.FIGURE_METADATA.items() if value is not None}
    assert "Software" not in text
