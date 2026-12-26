# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — secret scanner traversal tests.
"""Tests for bounded secret-scanner tree traversal."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tools import check_secrets

_VISITED = """
import sys
from pathlib import Path

from tools import check_secrets

root = Path(sys.argv[1])
visited = []
sys.addaudithook(lambda event, args: visited.append(str(args[0])) if event == "os.scandir" else None)
found = check_secrets._tree_files(root)
print([str(path.relative_to(root)) for path in found])
print(sorted(str(Path(path).relative_to(root)) for path in visited if path.startswith(str(root))))
"""


def test_tree_files_prunes_excluded_directories(tmp_path: Path) -> None:
    """The walk never opens an excluded dependency tree."""
    for name in ("src/module.py", "node_modules/package/index.js"):
        path = tmp_path / name
        path.parent.mkdir(parents=True)
        path.write_text("value = 1\n", encoding="utf-8")
    done = subprocess.run(
        [sys.executable, "-c", _VISITED, str(tmp_path)],
        check=True,
        capture_output=True,
        text=True,
        cwd=Path(check_secrets.__file__).resolve().parents[1],
        timeout=60,
    )
    assert done.stdout.splitlines() == ["['src/module.py']", "['.', 'src']"]


def test_tree_files_collects_regular_files_only(tmp_path: Path) -> None:
    """The bounded walk must return ordinary files outside excluded trees."""
    source = tmp_path / "src"
    source.mkdir()
    expected = source / "module.py"
    expected.write_text("value = 1\n", encoding="utf-8")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "secret.js").write_text("ignored\n", encoding="utf-8")

    assert check_secrets._tree_files(tmp_path) == [expected]
