# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — tests of the campaign figures.
"""A campaign figure carries the house metadata and the year of its last change."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from pathlib import Path

import pytest

from campaigns import faraday_compression_recovery as faraday
from campaigns import merge_preemption_campaign as merging


def _merging(path: Path, today: date, *, changed: bool) -> Path:
    separations = (3.0e-4, 1.6e-3 if changed else 1.5e-3)
    result = merging.run_campaign(seed=7, trials_per_point=16, half_separations_m=separations)
    return merging.render_figure(result, path, today)


def _faraday(path: Path, today: date, *, changed: bool) -> Path:
    return faraday.render_figure(faraday.run_campaign(steps=128 if changed else 64), path, today)


@pytest.mark.parametrize(("draw", "title"), [(_merging, merging.FIGURE_TITLE), (_faraday, faraday.FIGURE_TITLE)])
def test_a_figure_keeps_its_year_until_its_drawing_changes(
    tmp_path: Path, draw: Callable[..., Path], title: str
) -> None:
    """Draw in one year, repeat in the next, then change the campaign."""
    # The drawing library belongs to the `demo` extra.
    pytest.importorskip("matplotlib")
    image_module = pytest.importorskip("PIL.Image")

    def text_of(path: Path) -> dict[str, str]:
        with image_module.open(path) as image:
            assert image.format == "PNG"
            return dict(image.text)

    path = draw(tmp_path / "results" / "figure.png", date(2026, 12, 31), changed=False)
    first = path.read_bytes()
    entries = text_of(path)
    assert set(entries) == {"Title", "Author", "Description", "Copyright", "Comment"}
    assert entries["Title"] == f"SCPN-MIF-CORE — {title}"
    assert entries["Copyright"].startswith("Concepts 1996-2026 Miroslav Šotek. All rights reserved.; Code 2020-2026 ")

    assert draw(path, date(2027, 1, 1), changed=False).read_bytes() == first
    entries = text_of(draw(path, date(2027, 1, 1), changed=True))
    assert entries["Copyright"].startswith("Concepts 1996-2027 Miroslav Šotek. All rights reserved.; Code 2020-2027 ")
