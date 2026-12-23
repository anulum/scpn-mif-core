#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — linter for cross-repository sync-state tags.
"""Lint cross-repository sync-state tags.

A module that mirrors or upstreams a sibling-repository surface must carry
the canonical block in its source header:

    # OWNED-BY: scpn-phase-orchestrator
    # CONSUMED-BY: scpn-mif-core
    # SYNC-STATE: mirror
    # UPSTREAM-PIN: scpn-phase-orchestrator@0.8.0
    # CONTRACT-TEST: tests/contract/test_phase_orch_kuramoto_contract.py
    # LAST-SYNCED: 2026-06-03T1852

See `docs/reference/upstream_contracts.md`.

Usage:
    python tools/check_sync_tags.py [--root .] [--strict]

Exits non-zero when:
    * a `mirror` module lacks a valid `UPSTREAM-PIN`;
    * an `upstream-pending` module lacks a tracked issue link, or the link is
      neither an issue on GitHub nor a heading of a tracked document;
    * a `divergent` module has no incident report under
      `docs/internal/incidents/divergence_*.md`;
    * `LAST-SYNCED` is older than 90 days (mirror drift).

Only Git-tracked source files are inspected, so local ignored or untracked
scratch trees cannot change the repository gate result.
"""

from __future__ import annotations

import argparse
import datetime as dt
import re
import shutil
import subprocess  # nosec B404  # fixed-argument Git tracked-file inventory
import sys
from pathlib import Path

VALID_STATES = {"canonical", "mirror", "upstream-pending", "divergent"}
# Match a properly-formatted tag line. Accept Python / TOML / shell `#`,
# Rust / Go / JS / SystemVerilog `//` (with optional `!` for outer doc),
# Lean / SQL `--`, and INI / Lisp `;` comment prefixes.
TAG_RE = re.compile(r"^(?:#|//!?|--|;)\s*([A-Z][A-Z-]+):\s*(.+?)\s*$")
PIN_RE = re.compile(r"^[a-z][a-z0-9\-]*@[0-9]+\.[0-9]+\.[0-9]+(?:-?[a-z0-9.]+)?$")
ISO_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{4}$")
ISSUE_RE = re.compile(r"^https://github\.com/[\w.-]+/[\w.-]+/issues/\d+$")
HEADING_RE = re.compile(r"^#{1,6} +(.+?) *$", re.MULTILINE)
FENCE_RE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)


class SyncTagError(Exception):
    """Validation error encountered while inspecting a single file."""


def _read_head(path: Path, max_lines: int = 30) -> list[str]:
    with path.open("r", encoding="utf-8") as fh:
        return [next(fh, "") for _ in range(max_lines)]


def _extract_tags(head_lines: list[str]) -> dict[str, str]:
    tags: dict[str, str] = {}
    for line in head_lines:
        match = TAG_RE.match(line.rstrip("\r\n"))
        if match:
            tags[match.group(1)] = match.group(2)
    return tags


def _anchors(text: str) -> set[str]:
    """Return the link targets of a Markdown document, one for each heading outside code."""
    headings = HEADING_RE.findall(FENCE_RE.sub("", text))
    return {re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-") for heading in headings}


def _validate_tracked_issue(value: str, repo_root: Path, tracked: frozenset[str]) -> None:
    if ISSUE_RE.match(value):
        return
    name, _, anchor = value.partition("#")
    if name not in tracked or not (repo_root / name).is_file():
        raise SyncTagError(f"TRACKED-ISSUE names no public issue and no tracked document: {value}")
    if anchor not in _anchors((repo_root / name).read_text(encoding="utf-8")):
        raise SyncTagError(f"TRACKED-ISSUE names no heading of {name}: {value}")


def _validate_pin(value: str) -> None:
    if not PIN_RE.match(value):
        raise SyncTagError(f"UPSTREAM-PIN does not match `name@semver` form: {value!r}")


def _validate_last_synced(value: str, *, check_freshness: bool) -> None:
    if not ISO_RE.match(value):
        raise SyncTagError(f"LAST-SYNCED must be YYYY-MM-DDThhmm, got {value!r}")
    when = dt.datetime.strptime(value, "%Y-%m-%dT%H%M").replace(tzinfo=dt.UTC)
    if check_freshness and (dt.datetime.now(tz=dt.UTC) - when).days > 90:
        raise SyncTagError(f"LAST-SYNCED is older than 90 days: {value}")


def validate_file(path: Path, repo_root: Path, tracked: frozenset[str]) -> list[str]:
    """Return the violations of one file, none when its tags are valid.

    Parameters
    ----------
    path
        Source file to read.
    repo_root
        Root of the repository.
    tracked
        Names of all tracked files, relative to the root.

    Returns
    -------
    list[str]
        One readable line for each violation.
    """
    errors: list[str] = []
    head = _read_head(path)
    tags = _extract_tags(head)
    if "SYNC-STATE" not in tags:
        return errors  # not a sync-tagged module (free mentions in prose are ignored)
    state = tags.get("SYNC-STATE", "").strip().lower()
    if state not in VALID_STATES:
        errors.append(f"{path}: unknown SYNC-STATE {state!r}; expected one of {sorted(VALID_STATES)}")
        return errors

    if state == "mirror":
        pin = tags.get("UPSTREAM-PIN")
        if not pin:
            errors.append(f"{path}: mirror module missing UPSTREAM-PIN")
        else:
            try:
                _validate_pin(pin)
            except SyncTagError as exc:
                errors.append(f"{path}: {exc}")
        if not tags.get("CONTRACT-TEST"):
            errors.append(f"{path}: mirror module missing CONTRACT-TEST")

    if state == "upstream-pending" and "TRACKED-ISSUE" not in tags and not any("TODO" in line for line in head):
        errors.append(f"{path}: upstream-pending module lacks TRACKED-ISSUE or inline TODO")

    if state == "divergent":
        incidents = list((repo_root / "docs" / "internal" / "incidents").glob("divergence_*.md"))
        if not incidents:
            errors.append(f"{path}: divergent state requires an incident report under docs/internal/incidents/")

    for line in head:
        match = TAG_RE.match(line.rstrip("\r\n"))
        if match and match.group(1) == "TRACKED-ISSUE":
            try:
                _validate_tracked_issue(match.group(2), repo_root, tracked)
            except SyncTagError as exc:
                errors.append(f"{path}: {exc}")

    last_synced = tags.get("LAST-SYNCED")
    if last_synced:
        try:
            _validate_last_synced(last_synced, check_freshness=state == "mirror")
        except SyncTagError as exc:
            errors.append(f"{path}: {exc}")

    return errors


def tracked_names(repo_root: Path) -> list[str]:
    """Return the names of all tracked files relative to the repository root.

    Parameters
    ----------
    repo_root
        Root of the repository.

    Returns
    -------
    list[str]
        Tracked names in the order of the Git index.

    Raises
    ------
    SyncTagError
        If Git is missing or cannot list the files.
    """
    git = shutil.which("git")
    if git is None:
        raise SyncTagError("cannot enumerate tracked files: git executable not found")
    result = subprocess.run(
        [git, "-C", str(repo_root), "ls-files", "-z"],
        check=False,
        capture_output=True,
    )  # nosec B603  # executable is resolved locally; arguments are not interpreted by a shell
    if result.returncode != 0:
        detail = result.stderr.decode("utf-8", errors="replace").strip()
        raise SyncTagError(f"cannot enumerate tracked files: {detail or 'git ls-files failed'}")

    return [name for name in result.stdout.decode("utf-8", errors="surrogateescape").split("\0") if name]


def iter_candidate_files(repo_root: Path, tracked: list[str]) -> list[Path]:
    """Return the tracked source files to check for sync tags, outside build and environment directories.

    Parameters
    ----------
    repo_root
        Root of the repository.
    tracked
        Names of all tracked files, relative to the root.

    Returns
    -------
    list[Path]
        Existing source files in the order of the names.
    """
    extensions = {".py", ".rs", ".jl", ".lean", ".go", ".sv", ".svh"}
    excluded_parents = {"target", "build", "dist", "site", ".venv", "__pycache__"}
    out: list[Path] = []
    for relative in tracked:
        path = repo_root / relative
        if not path.is_file() or path.suffix not in extensions:
            continue
        if any(part in excluded_parents for part in Path(relative).parts):
            continue
        out.append(path)
    return out


def main(argv: list[str] | None = None) -> int:
    """Validate the sync tags of every candidate file; return 1 on a violation and 2 when the files cannot be listed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", default=".", help="Repository root (default: cwd)")
    parser.add_argument("--strict", action="store_true", help="Fail on any warning")
    args = parser.parse_args(argv)

    repo_root = Path(args.root).resolve()
    all_errors: list[str] = []
    try:
        tracked = tracked_names(repo_root)
    except SyncTagError as exc:
        print(f"sync-tag check cannot start: {exc}", file=sys.stderr)
        return 2
    for path in iter_candidate_files(repo_root, tracked):
        all_errors.extend(validate_file(path, repo_root, frozenset(tracked)))

    if all_errors:
        for line in all_errors:
            print(line, file=sys.stderr)
        print(f"\n{len(all_errors)} sync-tag violation(s)", file=sys.stderr)
        return 1

    print("sync-tag check: OK", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
