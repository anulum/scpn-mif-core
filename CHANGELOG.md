<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
<!-- Commercial license available -->
<!-- © Concepts 1996–2026 Miroslav Šotek. All rights reserved. -->
<!-- © Code 2020–2026 Miroslav Šotek. All rights reserved. -->
<!-- ORCID: 0009-0009-3560-0851 -->
<!-- Contact: www.anulum.li | protoscience@anulum.li -->
<!-- Project: SCPN-MIF-CORE -->
<!-- Description: Release changelog. -->

# Changelog

Each release adds its notes below this paragraph. The older entries were written
by hand.

<!-- towncrier release notes start -->

## Unreleased

### Added

- `SECURITY-INSIGHTS.yml`, an OpenSSF Security Insights 2.2.0 document of the
  reporting route, the owner, the licence, the linked policies, the security
  tools the workflows run and the release distribution points (GitHub release,
  Zenodo archive, PyPI through the tag-triggered workflows), and
  `MAINTAINERS.md` with the bus factor (one).
  `tests/unit/test_security_insights.py` binds every fact the document states
  to the repository; the surface table enrols the new file and the generated
  capability records count the new test.
- The documentation build checks every internal link and fragment offline:
  lychee 0.24.2, verified against its published sha256, over the
  built site and every Markdown source; a broken link fails the build.
- The README cites the Software Heritage archive of this repository: a badge
  for the archived snapshot `swh:1:snp:92104ed45965bd766a1d5fbcf8466a329dd2d3b1`,
  linked in its origin context.
- `codemeta.json`, a CodeMeta 2.0 record of the citation metadata for software
  harvesters. Its fields come from `CITATION.cff`, `.zenodo.json`,
  `pyproject.toml` and the DOI the README cites, and `tests/unit/test_codemeta.py`
  checks that every shared field, the version included, agrees.
- Supply-chain and CI hardening: every workflow job starts with the pinned
  egress-hardening step. A `supply-chain-scan` job in the security audit runs
  osv-scanner over the four dependency locks (both uv hash locks, the Rust
  workspace lock and the Studio pnpm lock) and the repository's own Semgrep
  rules (`.semgrep.yml`) in a digest-pinned container without network. Pull
  requests get a dependency review. `tests/unit/test_ci_hardening.py` keeps the
  arrangement in place.
- Lint hooks for YAML (yamllint), Markdown (markdownlint-cli2) and TOML
  (taplo), and a conventional-commit form check at commit-msg. Generated
  Markdown and the pnpm lock are outside the linters; a paper manuscript keeps
  its journal section structure.

- `tests/unit/test_readme_badges.py` binds the README badge block to the
  set audited on 2026-10-31 and the Python, Rust, Julia, Lean and Go badges
  to the toolchain files they cite.
- Added `SUPPORT.md` (help, security, commercial-licence and sponsorship
  routes) and `docs/THREAT_MODEL.md` (assets, trust boundaries, misuse paths
  with their mitigations, fail-closed behaviour and residual risks), linked
  from `SECURITY.md` and the documentation navigation.
- Added the source-bound Fusion-to-Fire demo: a causal nominal and safety-veto
  replay through MIF merge/safety/bank evaluation, CONTROL Petri-net compilation
  and Rust stochastic inference, CONTROL's pulsed scheduler, bit-true Verilator
  trigger RTL, Fusion pulsed compression, and MIF Faraday recovery. The CLI emits
  float-free, SHA-256-bound evidence and a deterministic pickle-free trajectory
  without claiming hardware or post-route timing.
- Added strict, versioned AER address-map and incremental event-stream
  contracts with canonical SHA-256 evidence, reject-newest conservation
  telemetry, independent Rust/Julia mirrors, and a loss-intolerant bridge to
  CONTROL's public stateful exact-current LIF runtime. The normalized-current
  profile is diagnostic-only and has no actuation authority.
- Added an ordered full-payload ADC-to-AER producer and dual-clock asynchronous
  FIFO carrying raw address, polarity, source tick, and sequence, with explicit
  pressure/loss telemetry, deterministic large-corpus Verilator parity, Yosys
  synthesis checks, and bounded safety/liveness properties.

### Security

- serde, serde_core and serde_derive move from 1.0.229, which crates.io
  yanked, to 1.0.230 in `scpn-mif-rs/Cargo.lock`; the Rust dependency audit
  reports a yanked crate as a warning. No other crate changes.
- `scpn-mif-rs/Cargo.lock`: serde_json moves from 1.0.154 to 1.0.157, past
  RUSTSEC-2026-0649, and pin-project-lite from 0.2.17, which crates.io yanked,
  to 0.2.19; no other crate changes. `cargo audit --deny warnings` and the OSV
  scan of the lock are clean.
- The Studio tooling tree no longer carries known vulnerabilities (`pnpm audit`
  reports none). ESLint moves to 10.16.0, `@module-federation/vite` to 1.25.3,
  Vite to 8.4.1 and jsdom to 31.0.1; cross-spawn follows to 7.1.2. Two targeted
  overrides in `studio-web/pnpm-workspace.yaml` lift ws before 8.23.0
  (GHSA-37g9-w4hg-h9qr) and minimatch 7 to 11.0.7 (GHSA-c859-jr93-m5j4,
  GHSA-g3hv-75wg-m249). The frozen lock keeps its licence header.

- The Rust workspace no longer pulls two unmaintained crates that osv-scanner
  flags. nalgebra moves from 0.33 to 0.35, whose simba 0.10 no longer depends
  on `paste` (RUSTSEC-2024-0436). `chrono` (RUSTSEC-2026-0543) is removed from
  the workspace and from `mif-lifecycle`, which declared it but never used it:
  no Rust source names it, it arrived with the June 2026 skeleton, the
  lifecycle times are `f64` seconds, and the planned sub-nanosecond timestamps
  (ADR 0009) are beyond its nanosecond resolution.

- The two Python hash locks (`requirements/ci.txt` and
  `requirements/full-chain-ci.txt`) are regenerated with `--upgrade`. filelock
  moves from 4.2.4 to 4.3.3, past published advisories, and every transitive
  dependency moves to its newest compatible release; osv-scanner finds no known
  vulnerability in either lock.

- The demo image no longer receives the whole working tree: a new
  `.dockerignore` admits only the build metadata, sources, examples,
  campaigns and legal notices, so private records, agent files, `.env` files,
  environments and build output stay out. The base image is pinned by digest,
  the demo runs as an unprivileged user, and Dependabot tracks the base image.
- The workflow audit now requires full-SHA action pins in every workflow,
  not only in `ci.yml` and the `ci-*.yml` categories, so release, publication,
  documentation, security and nightly workflows are held to the same rule.
- The docs, stale and upstream-nightly workflows now grant no permission at
  workflow level; each job declares only what it uses (Pages deployment:
  `pages` and `id-token`; stale triage: `issues` and `pull-requests`;
  upstream contract trial: `contents` read and `issues`). The stale job gained
  a 10-minute timeout.
- The public documentation site no longer loads a script from `polyfill.io`,
  a domain that served malicious code to sites embedding it in 2024; MathJax
  is pinned to the exact release 3.2.2. `tests/unit/test_docs_site_scripts.py`
  binds the site's third-party scripts to exact versions and forbids the
  domain.
- Pinned the Studio toolchain to patched transitive releases for the
  `adm-zip` oversized-allocation, PostCSS previous-source-map path traversal,
  and `brace-expansion` unbounded-expansion advisories. The scheduled Security
  Audit now installs the frozen Studio graph, fails on any npm advisory level,
  and retains its JSON audit report.
- Removed a dynamic Rust assertion diagnostic that CodeQL classified as
  cleartext logging while preserving the exact kinematic safety assertion.

### Changed

- The compatibility report finds sibling repositories side by side or in groups
  (`<group>/repositories/<repository>`). A directory without a project no longer
  hides the repository. `sibling_checkout` is public, the version-floor check
  and the full-chain run use it, and `default_code_root` accepts a working tree.
- The compatibility report and its generated files name paths relative to the
  code root. Their JSON form no longer has the field `code_root`. The matrix is
  regenerated from the present sibling repositories.
- `tools/check_workspace.py` replaces the location guard for one workstation. It
  reads an untracked policy file and passes where there is none, so the commit
  hook works in every clone. `MIF_ALLOW_NON_SAMSUNG` and `--allow-non-samsung`
  are gone with it.
- Benchmarks and parity tests look for Julia and Mojo in the home directory of
  the user who runs them.
- The contributing guide, the governance page and the pull-request template
  state the requirements without references to documents outside the repository.
  `tests/unit/test_public_paths.py` refuses a tracked file that names a directory
  of one machine.
- The Studio development tools move to prettier 3.10.2, @vitejs/plugin-react
  6.3.1, @types/react 19.3.3 and typescript-eslint 8.74.0, the dependency
  graphs of the four Dependabot updates merged into one lock that keeps its
  licence header.
- The Rust development dependencies move to criterion 0.8.2 (from 0.7.0) and
  proptest 1.12.0 (from 1.11.0) in `scpn-mif-rs`; they build the benchmarks
  and the property tests only, not the shipped crates.
- GitHub Actions move to their current releases, each pinned to the release's
  commit: actions/setup-go 7.1.0 in the repository-governance and
  polyglot-parity jobs (the supply-chain scan already used it),
  actions/setup-node 7.2.0 and ossf/scorecard-action 2.6.0. The CI workflow
  policy records the studio-web job's new digest.
- The XMP sidecar of the README artwork
  (`docs/assets/scpn_mif_core_landing.xmp`) drops one subject entry and the
  source digests of the private master illustration and emblem; it keeps the
  title, the description, the remaining subjects, the image digest, the type
  and the format.
- The campaign figures (`campaigns/results/*.png`) carry the house metadata
  set (title, author, description, copyright and licence, and a comment
  naming the collection and the repository) instead of the plotting
  library's name; the pixel data and every other chunk are unchanged. Each
  campaign's `render_figure` writes the same set and drops that name, and
  the render test checks it.
- The metadata of `docs/assets/scpn_mif_core_landing.png` is the house set
  (title, author, description, copyright and licence, and a comment naming
  the collection and the repository) instead of the tool and provenance text
  it carried; the pixel data and every other chunk are unchanged.
- The Rust dependency audit runs without an exception: nalgebra 0.35 removed
  `paste` (RUSTSEC-2024-0436), so `--ignore RUSTSEC-2024-0436` is gone. The CI
  workflow policy re-pins the job digests of the six category jobs that gained
  the hardening step.
- Markdown follows the new linters: table separators carry spaces, pipes inside
  code, math and absolute values in table cells are escaped so the rows render
  as one cell each, fenced diagrams and trees are tagged `text`, e-mail
  addresses are autolinked and the NOTICE site link is an explicit link. The
  capability manifest generator writes its README table separator with spaces.
  Two long workflow lines are split without changing what runs, and the
  upstream-nightly matrix entries are compact flow mappings with the same
  data. The system map counts 26 workflows.

- GitHub Actions move to their newest releases, each pinned to the commit its
  tag names: CodeQL v4.39.5, pypa/gh-action-pypi-publish v1.14.3,
  softprops/action-gh-release v3.0.5, leanprover/lean-action v1.7.1 and
  prefix-dev/setup-pixi v0.11.3. The cargo-mutants comment in the mutation
  nightly now states that 27.x would fit the 1.89 toolchain, and an empty
  `# Time` heading left in the workspace manifest is gone.

- The minimum supported Rust version rises from 1.85 to 1.89: nalgebra 0.35
  needs it, and the SBOM job's cargo-cyclonedx needs at least 1.86, so that job
  passes again. `rust-version`, `rust-toolchain.toml`, the CI toolchain pins,
  `pixi.toml` and the README Rust badge's value say 1.89; benchmark records
  measured with Rust 1.85.0 keep their original wording.
  Clippy 1.89 asks for let-chains: five nested `if let` checks in `mif-daq`,
  `mif-aer`, `mif-kinematic` and `mif-lifecycle` become `if let … && …`, with
  the same behaviour. The CI workflow policy
  re-pins the job digests of the `python` and `rust` jobs, whose toolchain
  lines changed.

- Exact development pins move to Ruff 0.17.6, mypy 2.4.1, types-PyYAML
  6.0.12.20261206 and maturin 1.16.0, and the Fusion-to-Fire input pins to click
  8.5.1 and pydantic 2.14.4; the Ruff pre-commit hook follows to v0.17.6. The
  hash lock now carries scpn-studio-platform 0.11.4, inside the declared
  `>=0.11.2,<0.12` range, and the quality-gate contract names it. The FAIR
  bundle records the new `pyproject.toml` digest.

- The README header illustration is the owner's new artwork
  (`docs/assets/scpn_mif_core_landing.png`). Its alt text now describes what the
  picture shows, and `docs/assets/scpn_mif_core_landing.xmp` carries its title,
  description, subjects and source.

- `tools/preflight.py` now runs every hosted Python Quality, Rust Quality,
  Secret Assurance, Studio Product and sync-tag gate: the Verilator
  cosimulation suite with its coverage gate, the AER ingress replay, and the
  Studio typecheck, lint, format, coverage-gated tests and build were missing.
  `tests/unit/test_local_ci_parity.py` records the commands the preflight
  would run and fails when any hosted gate has no local counterpart.
- Ruff now lints and format-checks the whole tree (`ruff check .`) in CI,
  pre-commit, Make and the preflight; before, `cosim/`, `examples/`,
  `campaigns/`, `papers/`, `conftest.py` and the notebook were outside every
  hosted ruff run, and Make and CI disagreed on `cosim/`.
- `tests/unit/test_surface_enrollment.py` maps every tracked file to exactly
  one gated surface; a new root, language or asset kind fails it until its
  surface and gates are named. Python outside the strict mypy cohort is
  limited to `bench/`, `campaigns/` and `papers/`, each with its reason.
- One strict mypy cohort now covers `src/scpn_mif_core`, `tools`, `cosim`,
  `examples`, `tests` and `conftest.py`. It is declared once in
  `pyproject.toml` (`[tool.mypy] files`), and Make, pre-commit, CI and the
  preflight all run a bare `mypy`; before, the four callers checked four
  different sets and the tests were checked by none. The test suite is
  strict-clean without a single `type: ignore`: deliberately ill-typed inputs
  are passed through `cast(Any, ...)` or `Any`-typed parameters, JSON fixtures
  are typed `dict[str, Any]`, and native-module patches target the module
  object itself. `types-pyyaml` joins the hash-locked dev set.
- Split the required CI GodFile into six responsibility-owned reusable
  workflows behind the unchanged `Required core gate`. A versioned inventory,
  byte/line budgets, immutable-action checks, legacy-job digests, Actionlint,
  and a fail-closed modularity audit now prevent duplicate, bypassed, or
  silently altered job ownership.
- Added a warning-denied, missing-doc-denied workspace `cargo doc` gate to
  both hosted Rust CI and the repository preflight, covering all nine native
  crates without building dependency documentation.
- Added a zero-dependency Go documentation checker, package and exported API
  comments, native `go doc -all` rendering, and matching advisory-CI/local
  preflight gates.
- Added a strict Documenter.jl site for the exported Julia API, with doctests,
  broken-reference and missing-exported-doc failures wired into advisory CI and
  local preflight.
- Added strict TypeDoc generation for the Studio federation panel, domain, and
  feed exports, with missing required API comments and broken links failing
  required CI and local preflight.
- Bound the Studio browser feed explicitly to `studio.mif-feed.v1` and
  `scpn-studio-platform>=0.11.2,<0.12`, added complete fail-closed nested runtime
  validation, and smoke-tested every committed feed claim against the installed
  SDK generation.
- Split ecosystem compatibility rendering into `symbols_present`,
  `integration_gated`, and `evidence_blocked` states, preserving the legacy
  summary only for API compatibility. Delivered-but-deferred QUANTUM surfaces
  now render explicitly as present and integration-gated.
- Replaced raw assertion-token totals as the public HDL proof inventory with
  stable named semantic properties, and published the k-induction or bounded-
  cover depth rationale for every SymbiYosys task. Raw counts remain CI hygiene;
  sealed Studio claims now carry named IDs and no longer infer non-vacuity from
  cover tokens that a `prove` run does not execute.
- Published stable core/formal release-gate contexts, made the tag workflow
  verify both on its source commit, implemented the local `--formal` preflight,
  and separated Julia/Go/Mojo parity into an advisory workflow contract.
- Consolidated the open patch/minor dependency backlog across Rust, Python,
  Studio web, and GitHub Actions. The Studio graph now uses a TypeScript
  6-compatible Module Federation DTS toolchain and retains no obsolete
  release-age exceptions. The Binder floor includes JupyterLab 4.6.2 security
  fixes; the Python quality gate now pins Ruff 0.16.5 and Maturin 1.15.0, and
  the Fusion-to-Fire runtime lock pins Click 8.5.0.
- Grouped the CodeQL action family for atomic Dependabot updates and pinned all
  CodeQL workflow components to the same v4.37.9 release commit. The advisory
  polyglot workflow now pins `prefix-dev/setup-pixi` 0.10.2, while the Studio
  graph advances Module Federation Vite 1.21.0, ESLint 10.9.1, Vite 8.2.2,
  TypeScript ESLint 8.68.0, `@vitejs/plugin-react` 6.1.1, and
  `@testing-library/react` 16.3.3 together.
- Aligned the `ecosystem` extra with the live canonical sibling distributions:
  `sc-neurocore>=3.16.0`, `scpn-phase-orchestrator>=1.0.0`,
  `scpn-control>=0.23.0`, `scpn-fusion>=4.0.0`, and
  `scpn-quantum-control>=1.0.0`. The floor gate now also rejects a declared
  distribution name that differs from the sibling's `project.name` metadata.

### Fixed

- The Fusion-to-Fire full chain runs on NumPy 2: its hash lock
  (`requirements/full-chain-ci.in`, `requirements/full-chain-ci.txt`) pins
  NumPy 2.5.5 instead of 1.26.4, and the full-chain validation checks out
  SCPN-FUSION-CORE at release 4.1.0, which requires NumPy `>=2.4,<3`. The
  nightly upstream compatibility check against FUSION's main branch failed
  `pip check` on that requirement every night since 2026-11-12, when FUSION
  raised its NumPy floor; the guide states the current requirement. The CI
  workflow policy records the full-chain job's new digest.
- The nightly upstream compatibility check reports a failing sibling in one
  issue: a later failing night comments on the open "Upstream drift" issue of
  that sibling instead of opening another, so one cause no longer leaves one
  issue per night. A test binds the lookup.
- The supply-chain scan job installs osv-scanner again: it now sets up Go 1.27.3
  (setup-go v7.1.0), since osv-scanner v2.7.1 refuses Go 1.26.2 and setup-go
  pins `GOTOOLCHAIN=local`. A test keeps the job's Go at or above that minimum.

- CI's 100 % coverage gate passes again. Since the push of 2026-11-15 one
  return in `tools/capability_manifest.py` (no git executable on the path) had
  never run; a test now removes git from the path and checks that nothing is
  filtered out, as for an extracted archive.

- The MIF Studio panel now has accessible names: the section is labelled by
  its heading, the verbs table has a caption, the timing-evidence table is
  labelled by its heading (ids from `useId`, unique when the Hub mounts several
  panels), and every column header declares `scope="col"`. Role-based tests
  bind them.

- `dispatched_decode_spike_features` no longer raises `TypeError` for a
  Rust-backed spike buffer with the `temporal` or `isi` strategy (or with
  `rate` when the Python kernel is preferred): such a buffer is mirrored into
  a Python buffer and decoded on the Python floor, and only `rate` with the
  Rust kernel preferred uses the Rust decoder. The `dispatched_*` factories
  now declare that they return the Python class or its Rust-backed adapter,
  instead of hiding the adapter behind `type: ignore`, so a caller that uses
  a member only one backend has is reported by the type checker.

- `scpn-mif run` and `load_merge_window_predictor_weights` now decode their
  JSON files strictly: a repeated member name (previously the last one won
  silently, so a scenario could run on values a reader did not see), a `NaN`
  or infinity literal, a non-object document or nesting too deep to decode is
  refused with a `ValueError`. A scenario missing a required member or with a
  member of the wrong shape now exits with code 2 and a diagnostic instead of
  a traceback.

- Made the repository compliant with the REUSE 3.3 specification and gated it
  with the pinned `reuse` pre-commit hook: the AGPL-3.0-or-later licence text is
  committed under `LICENSES/`, one-line `SPDX-License-Identifier` headers that
  appended the commercial-route sentence were split so the expression is valid,
  licence strings emitted by generators are excluded from header detection, and
  `REUSE.toml` covers every tracked file. The committed USPTO reference patent is
  annotated as a third-party public record, never under the project licence.

- Restored the 100% branch-coverage contract for the sealed formal-claim,
  private-ledger receipt, formal-manifest, and Studio proof-claim tooling, and
  refreshed the generated capability and FAIR validation surfaces.
- Kept sibling-specific upstream contract runs isolated from the optional
  Studio SDK by skipping its installed-SDK smoke at collection time when that
  extra is intentionally absent.
- Reframed the security threat model around MIF-owned merge, bank, DAQ, AER,
  and formal-input surfaces, with explicit FUSION/CONTROL ownership boundaries.
- Corrected the Go Dependabot directory to the repository-root `go.mod` and
  aligned the Go layout documentation with that module location.
- Replaced fragile preinstalled-toolchain detection in Python-extension and
  benchmark jobs with the pinned Rust toolchain installer used by the Rust CI
  job, preventing unusable hosted-runner toolchains from bypassing setup.

## [0.1.1] - 2026-07-03

### Added

- `accelerated` optional extra and prebuilt abi3 wheels (Linux x86_64/aarch64,
  macOS x86_64/arm64, Windows) for the native acceleration extension, so
  `pip install "scpn-mif-core[accelerated]"` selects the Rust dispatch backend with
  the pure-Python reference as a transparent fallback.
- MIF-015 stress-propagation cosimulation driving a B-dot ADC stream degraded by
  MIF-017 through the MIF-007 quantiser into the MIF-008 trigger fabric, asserting
  no fire under veto, one shot per continuous arm, and no hold-counter underflow
  through the Verilator RTL under realistic sensor faults.

### Repository hygiene

- Restructured the README along the four Diátaxis modes (tutorial, how-to,
  reference, explanation) with a documentation map.
- Extended the 100% coverage gate to the cosimulation harnesses and the
  development utilities under `tools/`.
- Corrected American spellings to British English in the diagnostic API pages, the
  normalisation docstring, and the HDL targets tree.

## [0.1.0] - 2026-06-20

### Added

- MIF-001 Doppler-corrected kinematic Kuramoto carrier with RK4 phase
  integration, linear axial positions for the chamber-centre acceptance
  window, Python API, Rust `mif-kinematic` kernel, PyO3 bindings,
  Julia counterpart, parity tests, benchmark summary, and fastest-measured
  dispatch entry.
- MIF-002 moving-frame UPDE carrier with fixed-step Dormand-Prince RK45
  integration over the combined phase/absolute-position state, chamber
  reference observables, Python API, Rust `mif-kinematic` kernel, PyO3
  bindings, Julia counterpart, parity tests, benchmark summary, and
  fastest-measured dispatch entry.
- MIF-003 spatial + phase merge-window monitor with consecutive-sample lock
  detection, Python API, Rust `mif-kinematic` kernel, PyO3 bindings, parity
  tests, benchmark summary, and fastest-measured dispatch entry.
- MIF-004 pulsed-shot lifecycle FSM with eight adjacent states, plasma and
  capacitor-bank guards, JSONL audit log, Python API, Rust `mif-lifecycle`
  kernel, PyO3 bindings, Lean transition-cycle theorem, parity tests,
  benchmark summary, and fastest-measured dispatch entry.
- MIF-005 capacitor-bank dynamics with series RLC closed forms,
  Crank-Nicolson state integration, Python API, Rust `mif-lifecycle`
  kernel, PyO3 bindings, Julia counterpart, parity tests, benchmark summary,
  and fastest-measured dispatch entry.
- MIF-009 Faraday induction recovery carrier with exact product-rule EMF,
  waveform energy integration, Python API, Rust `mif-core` kernel,
  PyO3 bindings, Julia counterpart, parity tests, benchmark summaries, and
  fastest-measured dispatch entries for scalar and waveform modes.
- MIF-011 Lean 4 kinematic safety invariant proving the sampled 2 mm axial
  merge-window contract under a non-expansive Lipschitz-bounded control
  envelope, with a focused proof-surface regression test and API
  documentation.
- MIF-012 FRC plasmoid-merger Petri-net FSM with Python reference, Rust
  `mif-lifecycle` kernel, PyO3 bindings, Rust-backed adapter,
  boundedness/liveness verification campaigns, parity tests, benchmark
  summary, and fastest-measured dispatch entry.
- MIF-007 B-dot ADC to Q8.8 AER spike-rate quantiser with synthesizable
  SystemVerilog, Python golden reference, Yosys smoke, one-million-sample
  no-drop reference campaign, and API documentation.
- MIF-006 AER spike-buffer ring and rate-coded decode with Python API, Rust
  `mif-aer` kernel, PyO3 bindings, Julia parity reference, parity tests,
  benchmark summary, and fastest-measured dispatch entry.
- MIF-016 diagnostic normalisation and MIF-017 sensor stress injection with
  Python APIs, Rust kernels, PyO3 bindings, Julia parity references, parity
  tests, benchmark summaries, and dispatch entries.
- MIF-018 DAQ bus replay (UDP multicast and PCIe DMA ring mocks) with
  byte-stable semantics, Python API, Rust kernels, Go parity scaffold,
  benchmark summaries, and dispatch entries.
- MIF-008 trigger fabric: a clocked, debounced single-shot compression trigger
  in synthesisable SystemVerilog with a cycle-accurate Python golden reference
  and a Verilator self-check.
- MIF-008 registerless combinational fast-veto lane: a clock-free, stateless
  interlock that gates the debounced fabric's qualified fire, with golden
  reference, Verilator testbench, and bit-true cosimulation.
- MIF-010 SymbiYosys property suites proving veto dominance, the single-shot
  bound, and debounce no-underflow for the fabric by k-induction, and zero-cycle
  veto dominance, subtractivity, and permit gating for the fast-veto lane, with a
  proof-status manifest and a drift gate.
- MIF-015 cosimulation harnesses comparing the Python golden references against
  the Verilator RTL bit-true for the sensor quantiser, trigger fabric, and
  fast-veto lane, with adversarial fault-injection cases.
- Curated public API facade re-exporting the stable cross-domain surface, with a
  capability manifest and drift gate.
- End-to-end FRC merge-trigger orchestrator (`evaluate_merge_trigger`) composing
  the kinematic, lifecycle, safety, and bank surfaces, with a `scpn-mif`
  command-line interface and runnable examples.
- Faraday recovery parity against the prescribed-compression reference checked
  by independent analytic, finite-difference, and Simpson oracles.
- Decomposed sensor-edge to trigger-edge latency budget artifact with explicit
  derived versus modelled-assumption tiers.
- Belova-anchored FRC-merge kinematic parity for the merge-window monitor,
  reproducing the reported merge and no-merge outcomes and reporting ballistic
  closure as an explicit upper bound.
- Sibling version-floor verification gate checking live sibling versions against
  the declared `[ecosystem]` minimum floors.
- Architecture decision records 0001 through 0008 documenting scope, the
  acceleration chain, upstream-pending carriers, the API facade, delivered versus
  roadmap honesty, the formal-verification strategy, validation integrity, and
  the two trigger lanes.

### Repository hygiene

- Corrected the OpenSSF Scorecard workflow's invalid top-level permissions
  block that caused a workflow startup failure.
- Installed the development extra in the pre-commit workflow so the
  system-language hooks resolve mypy, numpy, and the package.
- Removed the daily Vivado synthesis schedule that queued without an online
  self-hosted runner; retained the HDL pull-request and manual-dispatch
  triggers.
- Rebuilt the upstream nightly compatibility workflow to select per-sibling
  markers and check out each sibling's source tree for the dynamic
  compatibility report.

## [0.0.1] - 2026-06-03

### Added

- Repository governance and legal files: `LICENSE` (AGPL-3.0-or-later),
  `COPYRIGHT`, `NOTICE.md`, `CITATION.cff`, `CODE_OF_CONDUCT.md`,
  `CONTRIBUTING.md`, `CONTRIBUTORS.md`, `GOVERNANCE.md`, `SECURITY.md`.
- Multi-language build system: `pyproject.toml` (Python 3.12, ruff 0.15.10,
  mypy 1.20.1, bandit 1.9.4, 95% coverage gate), `Cargo.toml` workspace
  (Rust 1.85, edition 2024, seven crates), `Project.toml` (Julia 1.11),
  `lakefile.lean` (Lean 4.13.0 + mathlib4), `go.mod` (Go 1.23),
  `pixi.toml` (combined Python + Julia + Go + Rust + Mojo workspace),
  `Makefile`, `conftest.py`.
- `.gitignore` covering agent-private artefacts, multi-language
  tool-chain output, HDL synthesis, formal verification, and
  cosimulation artefacts.
- `.gitattributes` with linguist overrides, binary patterns, and
  lockfile rules.
- `.editorconfig` per-filetype indentation rules.
- Source tree skeleton: Python package `src/scpn_mif_core/` with version
  single-source-of-truth, Rust workspace `scpn-mif-rs/` with seven
  crates (`mif-types`, `mif-core`, `mif-kinematic`, `mif-lifecycle`,
  `mif-aer`, `mif-fpga`, `mif-ffi`), HDL placeholder tree, cosimulation
  package, Lean 4 library root, Julia package, Go services placeholder.
- Testing infrastructure: four-layer split (`unit/`, `integration/`,
  `physics_parity/`, `contract/`) with cross-repository contract tests
  pinned per sibling, and `tests/unit/test_version.py` enforcing
  version-string agreement across every canonical declaration site.
- Repository tooling: `tools/check_sync_tags.py` (sync-state linter),
  `tools/check_secrets.py` (credential-pattern scanner),
  `tools/preflight.py` (pre-push orchestrator running ten gates).
- Benchmark infrastructure: `bench/dispatch.toml` with fastest-measured
  -first ordering convention and nine kernel placeholders.
- Public documentation site: MkDocs Material configuration, landing page,
  architecture overview with carrier equations, API reference scaffold,
  peer-reviewed references catalogue (28 entries), branding asset slot.
- GitHub Actions workflows: `ci.yml` (Python + Rust + sync-tags +
  secrets), `formal.yml` (SymbiYosys + Lean), `synthesis.yml` (Vivado
  self-hosted), `upstream_nightly.yml` (sibling pin bump trial),
  `docs.yml` (MkDocs Pages), `release.yml` (sdist + wheel + PyPI),
  `codeql.yml` (Python + Rust + Go), `scorecard.yml` (OpenSSF).
- `.github/CODEOWNERS`, `.github/PULL_REQUEST_TEMPLATE.md`,
  `.github/ISSUE_TEMPLATE/{bug_report,feature_request,config}.yml`,
  `.github/dependabot.yml`.
- Compatibility matrix `docs/internal/compatibility_matrix.md` with the
  `0.0.1` row marked `LOCKED-skeleton`.

### Repository hygiene

- Hardened MIF-017 dirty-diagnostic timing semantics from one-sided
  positive jitter to a signed early/late arrival model with absolute jitter
  envelope accounting across Python, Rust/PyO3, and Julia surfaces.
- Hardened MIF-018 DAQ replay semantics so reserved header bits, sequence
  replay, and timestamp regression fail closed across Python, Rust/PyO3, and
  Go surfaces.
- Initial commit `ee63e4d` retained as the pre-skeleton README and
  technical-definition document.
- Registered four kernel placeholders in `bench/dispatch.toml` for the
  I/O hardening trio (MIF-016 diagnostic normalisation, MIF-017
  synthetic noise / dropout / jitter stress-bench, MIF-018 DAQ bus
  mock for UDP multicast and PCIe DMA ring); backend selection
  defaults to the Python reference until the multi-language chain
  benchmarks land in P1.
- Resolved preflight gate drift uncovered during the first local
  verify (eleven discrete fixes across ruff, mypy, pytest coverage,
  secrets scan, sync-tag linter, and the Rust workspace layout).
- Aligned the Rust workspace with the sibling convention; the
  workspace root is `scpn-mif-rs/Cargo.toml` only.
