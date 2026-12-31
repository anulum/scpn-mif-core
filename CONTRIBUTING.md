<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->

# Contributing to scpn-mif-core

## Development setup

```bash
git clone https://github.com/anulum/scpn-mif-core.git
cd scpn-mif-core
python -m venv --copies .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pre-commit install
```

The commit hook runs `python tools/check_workspace.py`. It passes unless you
write a location policy for your own machine: an untracked `.workspace.toml` in
the repository root, with the allowed place of the tree, its mount and its file
system. The module's docstring describes the format. With a policy the check also
requires `.venv`, `scpn-mif-rs/target` and `studio-web/node_modules` to be real
directories; links that a package manager makes inside them are allowed.

Rust tool-chain (stable, edition 2024) is required for the PyO3 crates:

```bash
cd scpn-mif-rs
cargo test --workspace
cargo clippy --workspace -- -D warnings
```

To build the Python extension module from Rust:

```bash
pip install maturin
cd scpn-mif-rs/crates/mif-ffi
maturin develop --release
```

The release-blocking formal toolchains are SymbiYosys/Yosys/Z3 and Lean 4 with
mathlib. Julia, Go, and Mojo are advisory parity toolchains: a failure is a
quality finding for the affected mirror, not permission to weaken the required
Python/Rust/formal contract or block an otherwise valid core release. See the
[quality-gate contract](docs/guides/quality_gates.md).

```bash
# Required formal proofs
python tools/formal_manifest.py --check
python tools/run_formal.py --suite all
lake build +SCPNMIF:olean AxiomReport

# Advisory parity: Julia 1.11+, Go 1.23+, Mojo 0.26+
julia --project=julia/SCPNMIFCore -e 'using Pkg; Pkg.instantiate(); Pkg.test()'
go test ./...

# The kernels of mojo/ are compared by tests/unit/*/test_*_mojo_parity.py, which run
# where a mojo compiler is installed.
```

## Preflight (blocks push)

One-time setup:

```bash
git config core.hooksPath .githooks
```

This wires `tools/preflight.py` as a pre-push hook. It mirrors CI locally and
is the primary local quality gate. To run manually:

```bash
python tools/preflight.py            # full (lint + test + Rust + secrets + sync tags)
python tools/preflight.py --no-tests # without pytest, cosimulation and cargo test
python tools/preflight.py --no-rust  # skip cargo gates
python tools/preflight.py --formal   # required before release: SymbiYosys + Lean
```

Do not skip the hooks with `--no-verify`.

A change that a reader can notice adds a fragment in
[`changelog.d/`](changelog.d/README.md); `make changelog` shows the result.

## Requirements for a change

1. A new file starts with the seven-line SPDX header of its neighbours.
2. The commit message has exactly one authorship line:
   `Authored by Anulum Fortis & Arcane Sapience (protoscience@anulum.li)`.
3. Prose and identifiers use British English (`synthesisable`, `quantised`,
   `colour`, `behaviour`).
4. A benchmark number, digest, CVE identifier or version pin comes from a source
   that the change names.
5. A kernel implements the equations of the publication it cites, without a
   simplified replacement.
6. Text describes what the code does and carries no promotional grade.
7. New code is used by the pipeline, tested from several angles, measured by a
   benchmark and given the Rust path where the kernel admits one.
8. Coverage stays at 100 per cent. A new suppression (`# noqa`, `# type: ignore`,
   `pragma: no cover`, `@pytest.mark.skip`) needs a linked issue.
9. No credentials.
10. A module has one responsibility; its length is not a criterion.
11. The checks of the changed files pass locally: ruff, mypy, bandit and the
    tests that use them. The full set runs in CI.
12. Files are staged by name, not with `git add -A` or `git add .`.

## Multi-language acceleration chain

Per the ecosystem rule, every compute kernel ships:

1. Python reference (mandatory entry point).
2. Rust path under `scpn-mif-rs/crates/mif-<scope>/`.
3. Julia path under `julia/SCPNMIFCore/src/` where the kernel admits it.
4. Go path under `go/` where the work is I/O-bound or daemon-shaped.
5. Mojo path under `mojo/` where SIMD breadth dominates.

Dispatch order is fastest-measured-first, recorded in `bench/dispatch.toml`
after the benchmark harness runs. One commit per back-end; no omnibus commits.

## Cross-repository sync

Every module that mirrors or upstreams a sibling-repository surface carries an
explicit ownership tag in its source header:

```python
# OWNED-BY: scpn-phase-orchestrator
# CONSUMED-BY: scpn-mif-core
# SYNC-STATE: mirror
# UPSTREAM-PIN: scpn-phase-orchestrator@0.6.5
# CONTRACT-TEST: tests/contract/test_phase_orch_kuramoto_contract.py
# LAST-SYNCED: 2026-06-03T1852
```

A part that waits for a sibling project is `upstream-pending` and names a section
of [Upstream contracts](docs/reference/upstream_contracts.md) or a public issue as
`TRACKED-ISSUE`. The `tools/check_sync_tags.py` linter verifies these tags on every
PR.

## Reporting issues

Open a GitHub issue with a minimal reproducer or contact
[protoscience@anulum.li](mailto:protoscience@anulum.li) for security
disclosures (see [SECURITY.md](SECURITY.md)).
