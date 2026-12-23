# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — public documentation site script contract.
"""Bind the third-party scripts the public documentation site loads.

Every page of the published site runs these scripts in the reader's browser,
so each one must name an exact version and none may come from a domain
known to have served hostile code.
"""

from __future__ import annotations

import re
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]

FORBIDDEN_SCRIPT_HOSTS = ("polyfill.io",)
ALLOWED_SCRIPT_PREFIXES = ("https://cdn.jsdelivr.net/npm/",)


def _extra_javascript() -> list[str]:
    """Return the ``extra_javascript`` entries of ``mkdocs.yml`` in order."""
    lines = (REPO / "mkdocs.yml").read_text(encoding="utf-8").splitlines()
    start = lines.index("extra_javascript:")
    entries: list[str] = []
    for line in lines[start + 1 :]:
        if not line.startswith("  - "):
            break
        entries.append(line[4:].strip())
    return entries


def _remote_scripts() -> list[str]:
    """Return the scripts that the site loads from another host."""
    return [entry for entry in _extra_javascript() if "//" in entry]


def test_site_scripts_are_listed() -> None:
    """The site loads its own accessibility script and the pinned MathJax script."""
    assert _extra_javascript() == [
        "assets/javascripts/accessibility.js",
        "https://cdn.jsdelivr.net/npm/mathjax@3.2.2/es5/tex-mml-chtml.js",
    ]
    assert (REPO / "docs/assets/javascripts/accessibility.js").is_file()


def test_site_scripts_avoid_forbidden_hosts() -> None:
    """No active configuration line names a forbidden script host."""
    text = (REPO / "mkdocs.yml").read_text(encoding="utf-8")
    for line in text.splitlines():
        if line.lstrip().startswith("#"):
            continue
        for host in FORBIDDEN_SCRIPT_HOSTS:
            assert host not in line


def test_site_scripts_pin_exact_versions() -> None:
    """Every site script comes from an allowed CDN at an exact version."""
    assert _remote_scripts()
    for url in _remote_scripts():
        assert url.startswith(ALLOWED_SCRIPT_PREFIXES), url
        package = url.removeprefix("https://cdn.jsdelivr.net/npm/").split("/", 1)[0]
        assert re.fullmatch(r"[a-z0-9-]+@\d+\.\d+\.\d+", package), url
