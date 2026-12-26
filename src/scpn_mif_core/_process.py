# SPDX-License-Identifier: AGPL-3.0-or-later
# Commercial license available
# © Concepts 1996–2026 Miroslav Šotek. All rights reserved.
# © Code 2020–2026 Miroslav Šotek. All rights reserved.
# ORCID: 0009-0009-3560-0851
# Contact: www.anulum.li | protoscience@anulum.li
# SCPN-MIF-CORE — the one place where the package starts another program.
"""Start another program for the package, always without a shell.

The package starts three programs: the Python interpreter that inspects a
sibling checkout, Git, and Verilator. Each of them goes through
:func:`run_program`, which hands over a list of arguments, so no shell ever
reads a command. The linter cannot see that from the call and exempts this one
file from its rule; a test keeps process calls out of every other module.
"""

from __future__ import annotations

import subprocess
from collections.abc import Mapping, Sequence
from pathlib import Path


def run_program(
    command: Sequence[str],
    *,
    check: bool,
    cwd: Path | None = None,
    env: Mapping[str, str] | None = None,
    timeout: float | None = None,
) -> subprocess.CompletedProcess[str]:
    """Run one program with a list of arguments and capture its text output.

    Parameters
    ----------
    command : Sequence[str]
        The program and its arguments. No shell reads them.
    check : bool
        Whether an exit status other than zero raises.
    cwd : Path or None
        Directory the program starts in; None keeps the current one.
    env : Mapping[str, str] or None
        The complete environment of the program; None passes on the current one.
    timeout : float or None
        Seconds after which the program is ended; None waits for its end.

    Returns
    -------
    subprocess.CompletedProcess[str]
        Exit status and both output streams.

    Raises
    ------
    subprocess.CalledProcessError
        If ``check`` is set and the exit status is not zero.
    subprocess.TimeoutExpired
        If the program is still running after ``timeout`` seconds.
    """
    return subprocess.run(
        list(command),
        cwd=cwd,
        env=env,
        timeout=timeout,
        check=check,
        capture_output=True,
        text=True,
    )


__all__ = ["run_program"]
