# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — secret scanner traversal tests.
"""Tests for bounded secret-scanner tree traversal."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

from tools import check_secrets

_KEY = "AKIA" + "ABCDEFGHIJKLMNOP"
_SCAN = """
import sys

from tools import check_secrets

visited = []
sys.addaudithook(lambda event, args: visited.append(str(args[0])) if event == "os.scandir" else None)
status = check_secrets.main(["--tree", sys.argv[1]])
print(status)
print(sorted(path.removeprefix(sys.argv[1]) for path in visited if path.startswith(sys.argv[1])))
"""


def _tree(root: Path, *names: str) -> None:
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f'key = "{_KEY}"\n', encoding="utf-8")


def test_tree_scan_never_opens_an_excluded_directory(tmp_path: Path) -> None:
    """The walk leaves a dependency tree out before it descends, and the key in it is not reported."""
    _tree(tmp_path, "node_modules/package/index.py")
    (tmp_path / "src").mkdir()
    done = subprocess.run(
        [sys.executable, "-c", _SCAN, str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env={**os.environ, "PYTHONPATH": str(Path(check_secrets.__file__).resolve().parents[1])},
        timeout=600,
    )
    assert done.stdout.splitlines() == ["0", "['', '/src']"]


def test_tree_scan_reports_a_key_outside_the_excluded_directories(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Only the key of the project itself is found."""
    _tree(tmp_path, "src/module.py", "node_modules/package/index.py")
    monkeypatch.chdir(tmp_path)
    assert check_secrets.main(["--tree", "."]) == 1
    lines = capsys.readouterr().err.splitlines()
    assert lines[0].startswith("src/module.py:aws_access_key:")
    assert lines[-1].startswith("1 potential secret(s)")
