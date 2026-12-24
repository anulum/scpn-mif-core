# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — files of the campaign figures.
"""Write a campaign figure with the house metadata and the year of its last change."""

from __future__ import annotations

import io
import re
from datetime import date
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from matplotlib.figure import Figure


def figure_metadata(title: str, description: str, year: int) -> dict[str, str | None]:
    """Return the PNG metadata; ``Software: None`` drops the entry of the drawing library."""
    return {
        "Title": f"SCPN-MIF-CORE — {title}",
        "Author": "Miroslav Šotek, ANULUM",
        "Description": description,
        "Copyright": (
            f"Concepts 1996-{year} Miroslav Šotek. All rights reserved.; Code 2020-{year} "
            "Miroslav Šotek. All rights reserved. Licence AGPL-3.0-or-later; commercial "
            "licensing: protoscience@anulum.li."
        ),
        "Comment": "SCPN Reactor Systems figure. Repository: https://github.com/anulum/scpn-mif-core",
        "Software": None,
    }


def write_figure(figure: Figure, path: Path, title: str, description: str, today: date) -> None:
    """Write a figure; one whose drawing did not change keeps the year that it carries."""

    def png(year: int) -> bytes:
        buffer = io.BytesIO()
        figure.savefig(buffer, format="png", dpi=150, metadata=figure_metadata(title, description, year))
        return buffer.getvalue()

    present = path.read_bytes() if path.is_file() else b""
    carried = re.search(rb"Concepts 1996-(\d{4}) ", present)
    if carried is None or png(int(carried[1])) != present:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(png(today.year))
