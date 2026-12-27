# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — installation of the pinned pnpm
"""The Studio jobs take pnpm only from the script that checks its archive."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path
from typing import Any

import yaml

REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / "tools" / "setup_pnpm.sh"
INSTALL = 'bash ../tools/setup_pnpm.sh "$RUNNER_TEMP"'


def run(*arguments: str) -> subprocess.CompletedProcess[str]:
    """Start the script with the given arguments and return what it said."""
    return subprocess.run(["bash", str(SCRIPT), *arguments], capture_output=True, text=True, timeout=600, check=False)


def test_the_script_asks_for_a_directory() -> None:
    """Without the parent directory the script explains its use and stops."""
    done = run()
    assert done.returncode != 0
    assert "Usage: setup_pnpm.sh" in done.stderr


def test_an_earlier_installation_is_not_reused(tmp_path: Path) -> None:
    """A directory left by an earlier run is refused before anything is fetched into it."""
    version = re.search(r"^version=(\S+)$", SCRIPT.read_text(encoding="utf-8"), re.MULTILINE)
    assert version is not None
    earlier = tmp_path / f"pnpm-{version.group(1)}"
    earlier.mkdir()
    assert run(str(tmp_path)).returncode != 0
    assert list(earlier.iterdir()) == []


def test_every_job_that_uses_pnpm_installs_the_verified_one() -> None:
    """A hosted job that calls pnpm runs the script first, and none takes pnpm from elsewhere."""
    users = 0
    for path in sorted((REPO / ".github" / "workflows").glob("*.yml")):
        workflow: dict[str, Any] = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job in workflow["jobs"].values():
            commands = [str(step.get("run", "")) for step in job.get("steps", [])]
            assert not any("corepack" in command for command in commands)
            calls = [index for index, command in enumerate(commands) if re.search(r"^\s*pnpm ", command, re.MULTILINE)]
            if calls:
                users += 1
                assert INSTALL in commands[: calls[0]]
    assert users == 2
