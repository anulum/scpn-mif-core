# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — documentation site, reader index and change fragments.
"""The documentation site, its reader index and the change fragments stay whole.

The strict build, the link check and the accessibility check run as gates.
These tests hold what those gates do not see: that the hosted workflow runs
them, that the accessibility checker is locked and scanned, and that every
document and every fragment is reachable under a configured name.
"""

from __future__ import annotations

import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath
from typing import Any

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
DOCS = REPO / "docs"
FRAGMENTS = REPO / "changelog.d"
GUIDE_AND_TEMPLATE = {"README.md", "changes.md.j2"}
LINK = re.compile(r"\]\(([^)\s]+)\)")
# Registers of the source tree that are not pages of the site.
NOT_PAGES = ("internal/", "external_sources/", "assets/README.md")


class SiteConfiguration(yaml.SafeLoader):
    """Read ``mkdocs.yml``; the name of a Python object stays a string."""


SiteConfiguration.add_multi_constructor("tag:yaml.org,2002:python/name:", lambda loader, suffix, node: suffix)


def site() -> dict[str, Any]:
    """Return the configuration of the site."""
    text = (REPO / "mkdocs.yml").read_text(encoding="utf-8")
    config = yaml.load(text, Loader=SiteConfiguration)
    assert isinstance(config, dict)
    return config


def pages(entries: list[Any]) -> list[str]:
    """Return the documents of a navigation level and below, in order.

    Parameters
    ----------
    entries
        Entries as the site configuration writes them.

    Returns
    -------
    list[str]
        Paths relative to ``docs``.
    """
    found: list[str] = []
    for entry in entries:
        value = next(iter(entry.values())) if isinstance(entry, dict) else entry
        found.extend(pages(value) if isinstance(value, list) else [value])
    return found


def address(page: str) -> str:
    """Return the published address of a document."""
    path = PurePosixPath(page)
    folder = path.parent if path.name == "index.md" else path.with_suffix("")
    return str(site()["site_url"]) + ("" if str(folder) == "." else f"{folder}/")


def test_navigation_holds_every_document_once() -> None:
    """Each document that is a page is one entry of the navigation."""
    documents = {path.relative_to(DOCS).as_posix() for path in DOCS.rglob("*.md")}
    documents = {name for name in documents if not name.startswith(NOT_PAGES)}
    assert sorted(pages(site()["nav"])) == sorted(documents)


def test_reader_index_lists_the_published_pages() -> None:
    """``llms.txt`` starts with its title and links every page in order."""
    text = (DOCS / "llms.txt").read_text(encoding="utf-8")
    assert text.startswith("# SCPN-MIF-CORE\n")
    assert LINK.findall(text) == [address(page) for page in pages(site()["nav"])]


def test_an_address_is_that_of_the_built_page() -> None:
    """The start page, a section page and a plain page have their own forms."""
    root = "https://anulum.github.io/scpn-mif-core/"
    assert address("index.md") == root
    assert address("api/index.md") == f"{root}api/"
    assert address("guides/quality_gates.md") == f"{root}guides/quality_gates/"


def test_the_site_uses_the_fonts_of_the_reader() -> None:
    """The theme loads no font from a third party and the own style is applied."""
    config = site()
    assert config["theme"]["font"] is False
    for name in config["extra_css"]:
        assert (DOCS / name).is_file(), name


def test_hosted_documentation_workflow_runs_the_checks() -> None:
    """The workflow checks accessibility and fragments before it uploads the site."""
    workflow = yaml.safe_load((REPO / ".github/workflows/docs.yml").read_text(encoding="utf-8"))
    steps = workflow["jobs"]["build"]["steps"]
    runs = [str(step.get("run", "")).strip() for step in steps]
    upload = next(i for i, step in enumerate(steps) if "upload-pages-artifact" in step.get("uses", ""))
    makefile = (REPO / "Makefile").read_text(encoding="utf-8")
    for target in ("accessibility", "changelog"):
        assert runs.index(f"make {target}") < upload, target
        assert re.search(rf"^{target}:", makefile, re.MULTILINE), target


def test_accessibility_checker_is_locked() -> None:
    """Every package of the checker has an integrity digest."""
    root = REPO / ".github" / "web-checks"
    manifest = json.loads((root / "package.json").read_text(encoding="utf-8"))
    lock = json.loads((root / "package-lock.json").read_text(encoding="utf-8"))
    packages = {name: item for name, item in lock["packages"].items() if name}
    assert packages
    assert all(item["integrity"].startswith("sha512-") for item in packages.values())
    for name, version in manifest["devDependencies"].items():
        assert packages[f"node_modules/{name}"]["version"] == version


def fragment_findings(names: list[str]) -> list[str]:
    """Report the change fragments that Towncrier would not render.

    Parameters
    ----------
    names
        File names inside ``changelog.d`` without its guide and template.

    Returns
    -------
    list[str]
        Names that are not ``<short-name>.<configured type>.md``.
    """
    config = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))
    types = "|".join(item["directory"] for item in config["tool"]["towncrier"]["type"])
    pattern = re.compile(rf"^[a-z0-9]+(?:-[a-z0-9]+)*\.(?:{types})\.md$")
    return [name for name in names if not pattern.match(name)]


def test_every_change_fragment_has_a_configured_type() -> None:
    """The directory holds its guide, its template and renderable fragments only."""
    names = {path.name for path in FRAGMENTS.iterdir()}
    assert names >= GUIDE_AND_TEMPLATE
    assert fragment_findings(sorted(names - GUIDE_AND_TEMPLATE)) == []


@pytest.mark.parametrize("name", ["site.md", "site.feature.md", "New Site.added.md"])
def test_a_fragment_outside_the_convention_is_detected(name: str) -> None:
    """A missing or unknown type and an unusable name are findings."""
    assert fragment_findings([name]) == [name]


def test_every_change_fragment_carries_the_owner() -> None:
    """The guide and each fragment open with the ownership lines as a comment."""
    guide = (FRAGMENTS / "README.md").read_text(encoding="utf-8").splitlines()
    assert guide[:2] == ["<!--", "SPDX-" + "License-Identifier: AGPL-3.0-or-later"]
    for document in sorted(FRAGMENTS.glob("*.md")):
        rows = document.read_text(encoding="utf-8").splitlines()
        assert rows[:7] == guide[:7], document.name
        assert " — " in rows[7], document.name
        assert rows[8] == "-->", document.name


def test_a_rendered_change_leaves_its_ownership_header_out(tmp_path: Path) -> None:
    """Towncrier renders the text of a fragment without its header."""
    guide = (FRAGMENTS / "README.md").read_text(encoding="utf-8")
    header = guide[: guide.index("-->") + 3]
    folder = tmp_path / "changelog.d"
    folder.mkdir()
    (tmp_path / "pyproject.toml").write_bytes((REPO / "pyproject.toml").read_bytes())
    template = "changes.md.j2"
    (folder / template).write_bytes((FRAGMENTS / template).read_bytes())
    for name, text in (("b.fixed.md", "One line."), ("a.added.md", "Two\nlines.")):
        (folder / name).write_text(f"{header}\n\n{text}\n", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-m", "towncrier", "build", "--draft", "--version", "1.2.3", "--date", "2026-01-02"],
        cwd=tmp_path,
        capture_output=True,
        check=True,
    )
    rendered = done.stdout.decode("utf-8")
    assert rendered[rendered.index("## [1.2.3]") :].strip() == (
        "## [1.2.3] - 2026-01-02\n\n### Added\n\n- Two\n  lines.\n\n### Fixed\n\n- One line."
    )
