# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — origin and licences of ported code and media.
"""Material from other sources keeps its notice and its licence everywhere.

The port of the error function is named with its source in ``NOTICE.md``, in the
licence records and in the metadata of both packages. Every image, font and
document has a record of its own, so that a new one needs a decision.
"""

from __future__ import annotations

import shutil
import subprocess
import tomllib
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[2]
NATIVE = REPO / "scpn-mif-rs" / "crates" / "mif-ffi"
PORTS = (
    "src/scpn_mif_core/kinematic/_erfc.py",
    "scpn-mif-rs/crates/mif-kinematic/src/erfc.rs",
)
MEDIA = ("*.png", "*.jpg", "*.svg", "*.gif", "*.ico", "*.xmp", "*.pdf", "*.ttf", "*.otf", "*.woff", "*.woff2")


def toml(path: Path) -> dict[str, Any]:
    """Return a TOML document."""
    return tomllib.loads(path.read_text(encoding="utf-8"))


def record(name: str) -> dict[str, Any]:
    """Return the licence record that names a file; an entry for a pattern does not count.

    Parameters
    ----------
    name
        Path of the file relative to the repository.

    Returns
    -------
    dict[str, Any]
        The record, empty when no record names the file.
    """
    named = [entry for entry in toml(REPO / "REUSE.toml")["annotations"] if name in entry["path"]]
    return named[-1] if named else {}


def media() -> list[str]:
    """Return every tracked image, font and document."""
    git = shutil.which("git")
    assert git is not None
    done = subprocess.run([git, "ls-files", "-z", "--", *MEDIA], cwd=REPO, check=True, capture_output=True, text=True)
    return [name for name in done.stdout.split("\0") if name]


@pytest.mark.parametrize("name", PORTS)
def test_a_port_keeps_the_notice_and_names_its_source(name: str) -> None:
    """The file has Sun's notice, the record both licences and NOTICE the origin."""
    text = " ".join((REPO / name).read_text(encoding="utf-8").replace("*", " ").split())
    assert "Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved." in text
    assert "software is freely granted, provided that this notice is preserved." in text
    entry = record(name)
    assert entry["precedence"] == "aggregate"
    assert entry["SPDX-License-Identifier"] == "MIT AND SunPro"
    notice = (REPO / "NOTICE.md").read_text(encoding="utf-8")
    assert f"`{name}`" in notice
    assert "rust-lang/libm](https://github.com/rust-lang/libm) 0.2.16" in notice


@pytest.mark.parametrize("root", [REPO, NATIVE])
def test_a_package_states_and_ships_the_licences_of_its_content(root: Path) -> None:
    """The metadata names every licence and the files with the texts exist."""
    project = toml(root / "pyproject.toml")["project"]
    identifiers = project["license"].split(" AND ")
    assert identifiers == ["AGPL-3.0-or-later", "MIT", "SunPro"]
    shipped = {path.name for pattern in project["license-files"] for path in root.glob(pattern)}
    assert {f"{identifier}.txt" for identifier in identifiers} <= shipped


def test_the_native_package_ships_the_same_texts() -> None:
    """The copies beside the native package equal the texts of the repository.

    The notices of the linked crates are no copy; ``test_rust_notices.py`` checks them.
    """
    notices = NATIVE / "licenses" / "THIRD-PARTY-RUST.txt"
    copies = sorted(path for path in (NATIVE / "licenses").iterdir() if path != notices)
    assert len(copies) == 3
    for copy in copies:
        assert copy.read_bytes() == (REPO / "LICENSES" / copy.name).read_bytes(), copy.name


def test_every_media_file_has_a_record_of_its_own() -> None:
    """No image, font or document relies on the entry for all files."""
    names = media()
    assert names
    assert [name for name in names if not record(name)] == []


def test_a_media_file_without_a_record_is_detected() -> None:
    """The entry for all files is not a record of a single one."""
    assert record("docs/assets/unknown.png") == {}


def test_the_readme_ends_with_the_reservation_that_the_notice_carries() -> None:
    """Both documents carry the same dated reservation for text and data mining."""
    heading = "## Text and data mining reservation\n"
    readme, notice = ((REPO / name).read_text(encoding="utf-8") for name in ("README.md", "NOTICE.md"))
    assert readme.count(heading) == notice.count(heading) == 1
    section = readme.split(heading)[1]
    assert section == notice.split(heading)[1]
    assert "\n## " not in section
    assert "Article 4(3) of\nDirective (EU) 2019/790" in section
    assert "Reservation made on 2026-10-19." in section
