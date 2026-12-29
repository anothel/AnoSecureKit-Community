<!-- SPDX-License-Identifier: MPL-2.0 -->
# Maintenance revival implementation plan

> Execute inline using superpowers:executing-plans, one reviewable phase per PR.

**Goal:** Resume Community maintenance under the user's 2026-11-15 instruction.
**Architecture:** Verify existing hardening first; add tests around observable CLI
contracts. Keep API/ABI integration separate from maintenance and release decisions.
**Tech stack:** C++20, CMake, OpenSSL 3, GoogleTest, Python 3 (POSIX CLI matrix).
**Spec:** User maintenance request; docs/SECURITY_MODEL.md and docs/FORMAT.md.

## Current platform scope

Maintain Linux and Windows only. The dated phase plans and results below
record the platform coverage in effect at the time.

## Global constraints

Baseline: main at 298bcbd125cafae26cf54a6ec81c98b7f729b477; working branch
codex/revival-20261115. The local checkout initially named this commit `work` and
had no local main ref. Published v0.4.0 remains distinct from the then-unpublished
source 0.4.1. Historical frozen documents are superseded only for maintenance
scope by this explicit instruction; this does not establish a support SLA or authorize a
release. Preserve API compatibility, v1 formats, OpenSSL provider policy and
Community/Enterprise separation. No merge, publication, tag edits or alert dismissal.

## Review focus

- Permissive umask: keys/plaintext/packets still private at creation and commit.
- Existing files, directories and symlinks: no overwrite or removal.
- Destination created during operation: exclusive commit must preserve it.
- Late authentication failure: no committed file or owned temporary leftovers.
- stdout: authenticated earlier file chunks may be visible after later failure.

## Phase 1 — verify maintenance security (verified locally; PR #1 merged)

Files: AGENTS.md, tests/cli/check_output_security.py, tests/fuzz_fixture_test.cpp, CMakeLists.txt,
docs/REVIVAL_PLAN.md, docs/REVIVAL_PHASE1_RESULTS.md.
Existing fixes: df19367 uses exclusive randomized CLI temporary files, 0600,
fsync/close and hard-link no-overwrite commit. File APIs already use private output
and authenticate all chunks before commit. Existing tests cover generic outputs,
wrong AAD/password, fixture rejection and file cleanup. Fuzz harnesses retain
unexpected exceptions; password-file fuzzing skips complete SKP1 headers to bound
scrypt cost, leaving an explicit Phase 3 coverage gap.

- [x] Read status, queue, security model, format, CLI/file/fuzz tests and provider policy.
- [x] Create dedicated working branch and repository rules.
- [x] Add matrix covering every path-producing CLI command under umask 000/022,
      stdin variants, existing regular/symlink/dangling/directory destinations,
      late tamper cleanup and a destination-created-during-operation race.
- [x] Run regressions against unchanged production code; fix only reproduced defects.
- [x] Run CMake suite, formatting, packages, provider parity and policy checks;
      document actual results and unavailable platforms/tools.
- [x] Commit and push focused Phase 1 branch.
- [x] Open focused PR: https://github.com/anothel/AnoSecureKit-Community/pull/1
      (connected GitHub tool succeeded after CLI API access was forbidden).

Acceptance: matrix plus existing suite pass, no API/format drift, reproducible
results with explicit limitations. Tests verifying existing fixes may pass first.
Risks: filesystem assumptions, Windows untested locally, fault paths not injected.

## Phase 2 — file I/O fault injection (separate PR)

Files: src/file_io.cpp, src/cli/commands.cpp, tests/file_test.cpp and new test-only
fault harness under tests/. Preserve public interfaces; use test link wrappers or
an internal seam, never public production switches.
- [x] Write failing cases for open/fdopen, read, short write/EINTR, flush/fsync,
      close, link/rename, temp unlink and parent directory sync failures.
- [x] Assert generic error categories, descriptor closure, owned-temp cleanup and
      preservation of pre-existing files; post-commit sync failure may leave output.
- [x] Reproduce any defect, minimally fix it, run suite/parity and commit.
Acceptance: deterministic failure matrix for CLI and path APIs; no timing-only tests.
Risk: fdopen/allocation failures and cleanup failure need explicit ownership checks;
      CLI and library durability guarantees differ.

## Phase 3 — targeted fuzzing and coverage (bounded verification complete)

- [x] Add an opt-in valid SKP1 verify-only harness alongside the five fast targets.
      [PR #12](https://github.com/anothel/AnoSecureKit-Community/pull/12)
- [x] Run six 60-second libFuzzer campaigns with copied synthetic corpora,
      including the valid SKP1 lane with ASan and UBSan.
      [B09 execution record](https://github.com/anothel/AnoSecureKit-Community/issues/9#issuecomment-7104544689)
- [x] Measure full-suite line and branch coverage in hosted GCC Debug CI.
      [PR #13](https://github.com/anothel/AnoSecureKit-Community/pull/13)

See the [Phase 3 evidence](COVERAGE.md#phase-3-bounded-verification) for exact
source, run and artifact identities. The campaign covers a finite time and corpus
budget. Broader fuzz coverage, independent security review, current CodeQL alert
review and release acceptance remain separate.

## Phase 4 — integrate parked v0.5.0 safely (separate API/ABI PRs)

Candidate: develop/v0.5.0 at 9fe79dc1e0f8b9951e86c2707c70469611ab43e4.
Files: include/anosecurekit/file.hpp, implementation/tests, shared-library export rules.
- [x] Obtain exact branch and compare with latest main (including Phases 1–2); do not merge blindly.
- [x] Review verification APIs, error behavior and discarded plaintext ownership.
- [x] Test old consumers, header compatibility, shared exports and ABI allowlist on
      Linux/Windows; rerun format fixtures, installed packages and ordered parity.
Acceptance: additive APIs only, explicit ABI decision and no lost maintenance fixes.
Candidate retrieved and reviewed; API PR #3 was merged outside this task.
ABI PR #4 merged as cad3969edaa8c3ced29852ec2af68f217849548a.
Implementation e5e3d39 passed all 11 native CI validation jobs; no release ran.
Results: [REVIVAL_PHASE4_API_RESULTS.md](REVIVAL_PHASE4_API_RESULTS.md) and
[REVIVAL_PHASE4_ABI_RESULTS.md](REVIVAL_PHASE4_ABI_RESULTS.md).
Risk: compiler/runtime-specific ABI evidence; Windows old-binary replacement remains untested.

## Phase 5 — CLI secret handling (separate PR)

Files: src/cli/commands.cpp, docs/CLI.md, tests/cli/.
- [x] Specify optional file/descriptor/prompt input with precedence and stdin conflicts.
- [x] Test exact password bytes, empty inputs, no echo/log disclosure and error paths.
- [x] Preserve existing options; document argv/process-list exposure and memory limits.
Acceptance: backward compatible inputs and documented ownership; no erasure promises.

## Phase 6 — release engineering and final readiness (focused PR)

Baseline: fetched origin/main `98ddadd6f73659583e55314f7d91acb6ac9371b8`,
PRs #1–#5 merged. Branch: `codex/revival-phase6-readiness`. Execute inline.

- [x] Read completed phase records, release workflows, policies and status docs.
- [x] Reproduce stale README preflight assertion; align documentation and obsolete
      queue/release-note assertions without removing version/artifact/security gates.
- [x] Run full release-preflight, CTest, parity, formatting, packages/consumers,
      shared ABI gates and existing native PR CI; record actual results.
- [x] Reconcile status, roadmap and prepared release notes with merged work.
- [x] Review retained security triage; current API access returned Forbidden.
      Stop blocked validation; no alternate identity/access workaround or dismissal.
- [x] Record evidence matrix and GO / NO-GO recommendation in
      [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md).

Phase 3 fuzzing and coverage were **DEFERRED** at Phase 6 closeout and were excluded
from that execution. The later [bounded verification](COVERAGE.md#phase-3-bounded-verification)
has its own evidence.
Release version, support policy and risk acceptance require explicit maintainer
choices. Publication/merge/tagging are not authorized; no external audit occurred.

## Execution record

Phase 1 results and limitations: [REVIVAL_PHASE1_RESULTS.md](REVIVAL_PHASE1_RESULTS.md).
The tracked plan lives here because docs/superpowers/ is intentionally gitignored.
Phase 2 execution and limitations: [REVIVAL_PHASE2_RESULTS.md](REVIVAL_PHASE2_RESULTS.md).
Phase 3 bounded verification is recorded in [COVERAGE.md](COVERAGE.md#phase-3-bounded-verification).
Phase 4 execution is recorded in
[REVIVAL_PHASE4_PLAN.md](REVIVAL_PHASE4_PLAN.md); Phase 5 results: [REVIVAL_PHASE5_RESULTS.md](REVIVAL_PHASE5_RESULTS.md). Phase 6 evidence is in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md).

## Phase 2 execution design — 2026-11-16

Baseline: updated origin/main, 21340d31273442cf58d689aed7f5e36bf2b436f2
(PR #1 merged). Branch: codex/revival-phase2-io; target main.
Execute inline. Use a Linux-only LD_PRELOAD test DSO and a driver invoking actual
path APIs and CLI dispatch. No product target links hooks; no installed switches.
This avoids adding test conditionals to production I/O and intercepts libstdc++
file operations too. Windows retains portable tests. Native fault injection on
Windows remains a documented limitation.

- [x] Add deterministic one-shot hooks, assert each hook reached, run regressions
      against unchanged production code and record failures.
- [x] Fix only reproduced cleanup/reporting defects; re-run fault matrix.
- [x] Run full tests, provider inventory parity, policy/format/package and supported
      sanitizers; inspect existing platform CI coverage and record actual remote checks.
- [x] Review delta, document confirmed defects and untested risks, open focused PR:
      https://github.com/anothel/AnoSecureKit-Community/pull/2.

Review focus: fdopen ownership, post-commit unlink/sync errors, destination races,
short-write/EINTR handling, cleanup failure leaving sensitive temporary files.

## Phase 5 execution design — 2026-11-17

Baseline: fetched origin/main `cad3969edaa8c3ced29852ec2af68f217849548a`
(PR #4 merged). Branch: `codex/revival-phase5-cli`; execute inline as requested.
Preserve public APIs, formats, crypto/provider policy and existing key/file inputs.

Design decision: use explicit stdin-terminal `--password-prompt`, with no implicit
fallback, rather than opening a controlling terminal independently of stdin.
This makes pipe behavior deterministic on both POSIX and Windows. Prompt is a
single byte-oriented entry, with a 4096-byte bound and mode restoration via RAII.
Use native termios/Windows console modes. Typed cancellation is handled while
signal/processed input is disabled; external termination remains a limitation.
Add POSIX-only borrowed `--password-fd`, rejecting terminals and descriptor 0
when file data also uses stdin. Windows retains portable password files; CRT
inherited descriptors and key descriptors are deferred. Raw file/fd passwords
retain exact bytes and reject empty input. Every source conflicts with every
other source, with parsing completed before secret acquisition.

- [x] Add bounded portable subprocess and POSIX pseudo-terminal regressions;
      observe descriptor acceptance fail against the unchanged CLI.
- [x] Implement source selection, native no-echo entry and descriptor reading;
      run focused regressions and the full CTest suite.
- [x] Update checked help, CLI/security docs and regression expectations; run
      formatting, provider parity, package/consumer and policy checks.
- [x] Obtain fresh review, run native CI through focused PR and record actual
      outcomes/limitations in REVIVAL_PHASE5_RESULTS.md. No automatic merge.

Review focus: parse-before-read conflicts, stdin aliasing, exact binary input,
empty/EOF/cancel/overflow behavior, terminal restoration and diagnostic leakage.
Phase 3 was deferred during Phase 5 execution.

Phase 5 PR: https://github.com/anothel/AnoSecureKit-Community/pull/5. Implementation
`c5219fe` plus test-only Windows newline correction `dd4c9d8` passed all 11 native
validation jobs in run 44020814789; release skipped. Local complete CTest 134/134,
provider parity, format 22.1.5, packages/consumers and document/boundary checks pass.
Remaining limits, including native Windows interactive-console coverage, are in
[REVIVAL_PHASE5_RESULTS.md](REVIVAL_PHASE5_RESULTS.md).

Phase 6 PR: https://github.com/anothel/AnoSecureKit-Community/pull/6.
Validation commit a10689af7937576d95170a56eda71c2fe3b76f88 passed all 11 native
jobs in run 44050791647; release skipped. Local preflight, static/shared CTest
134/134, ordered parity, formatting, packages/consumers and ELF exports pass.
Recommendation at that review: NO-GO for publication. No version had been
selected, alert access was blocked, platform gaps remained and Phase 3
fuzzing/coverage was DEFERRED.

## Historical platform validation execution design — 2026-11-17

Baseline: origin/main `8a94c591f4d290107c698e6ab7e5598f53fd2b61` (PR #6).
Branch: `codex/revival-platform-validation`. Execute inline immediately per user.

- [x] Add a real Windows console harness in a detached, bounded child process;
      assert disabled echo/line/processed input, exact restoration, typed cancellation,
      empty/4096/4097-byte behavior, editing and explicit console code-page bytes.
      Check diagnostics and console screen for disclosure; never print passwords.
- [x] Add native Windows/macOS CI building an installed consumer once against
      pinned pre-Phase-4 revision `0cb8bda7b6d96a11bd83228321707f83d62daa4c`;
      run old library, freeze executable hash, remove runtime as negative control,
      replace only runtime, run unchanged executable and verify hash. Retain JSON.
- [x] Run full CTest, parity, package/consumer, symbols, formatting and policy gates;
      record native outcomes separately from Linux/static inspection.
- [x] Review final diff, document remaining limits, open focused PR; never merge.

Tests validate existing behavior first; fix only reproduced defects with a failing
regression. Same-toolchain evidence is not a cross-compiler/STL/CRT ABI promise.
Phase 3 fuzzing/coverage was DEFERRED during this platform validation. Alert
access restrictions remain binding; unavailable data is not cleared.
Publication remains NO-GO pending separately resolved blockers and explicit
maintainer authority to reconsider.

Platform results, exact immutable native runs, frozen binary hashes, corrected
Windows LF environment and Apple ARM64 gate expectations, plus remaining limits:
[PLATFORM_VALIDATION_RESULTS.md](PLATFORM_VALIDATION_RESULTS.md).
PR: https://github.com/anothel/AnoSecureKit-Community/pull/7. No merge authorized.
