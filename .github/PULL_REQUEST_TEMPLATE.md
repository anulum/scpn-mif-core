<!-- SPDX-License-Identifier: AGPL-3.0-or-later -->
## Summary

<!-- One or two sentences describing the change and the motivation. -->

## Module ID

<!-- e.g. MIF-001, NEU-C.1 -->

## Type

- [ ] feat (new module / capability)
- [ ] fix (bug fix; no API change)
- [ ] docs (documentation only)
- [ ] refactor (internal change; no behaviour change)
- [ ] test (test-only change)
- [ ] chore (build, CI, tooling)

## Sync-state intent

If this PR introduces or modifies a module that mirrors or upstreams a
sibling-repository surface, declare the SYNC-STATE here:

- [ ] canonical
- [ ] mirror (UPSTREAM-PIN: …)
- [ ] upstream-pending (TRACKED-ISSUE: …)
- [ ] divergent (INCIDENT-REPORT: …)
- [ ] not applicable

## Checks

- [ ] SPDX header on every new source file, authorship line in every commit message
- [ ] British English throughout
- [ ] Every benchmark, digest, CVE identifier and version pin comes from a named source
- [ ] Kernels follow the cited publication without simplification
- [ ] New code is used by the pipeline and tested from several angles, error cases included
- [ ] Rust path measured and benchmark JSON committed, where applicable
- [ ] Documentation page added or updated
- [ ] Coverage stays at 100 per cent, without a new suppression
- [ ] No credentials in the diff
- [ ] Local checks of the changed files pass

## Test evidence

<!-- Paste pytest / cargo test summary, or attach the run URL. -->

## Cross-repository touch points

- Pinned sibling versions affected: <!-- list -->
- Contract tests added or updated: <!-- list -->
- Upstream PRs filed: <!-- list, if any -->
