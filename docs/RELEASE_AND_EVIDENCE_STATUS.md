<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Release and Evidence Status

[Community v1.0.0](https://github.com/anothel/AnoSecureKit-Community/releases/tag/v1.0.0)
is the latest stable release. See [current status](CURRENT_STATUS.md) for
support limits and [verification instructions](VERIFY_RELEASE.md) for downloads.

## Current maintenance evidence

Verified code revision
[`e0657d327276f4d59b547273ef5470de117de46e`](https://github.com/anothel/AnoSecureKit-Community/commit/e0657d327276f4d59b547273ef5470de117de46e),
after documentation PR #85 merged, passed
[main CI](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52619464275),
[native compatibility](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52619464251)
and [CodeQL](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52619464265).
The optional SKP1 campaign and tag-only jobs were skipped.
This documentation-only merge did not change the `v1.0.0` tag,
release assets or attestation. See the
[main branch workflow history](https://github.com/anothel/AnoSecureKit-Community/actions?query=branch%3Amain) for later builds.

The lightweight tag `v1.0.0` points to
[`592d9bc1cd8b1706e8eedfb500be12c7d26a68d6`](https://github.com/anothel/AnoSecureKit-Community/commit/592d9bc1cd8b1706e8eedfb500be12c7d26a68d6).
[Main CI](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52521108717),
[native compatibility](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52521108795)
and [CodeQL](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52521108765)
passed. The optional SKP1 campaign was skipped.
[Alert review](https://github.com/anothel/AnoSecureKit-Community/issues/10) remains open.

[Build 193, attempt 1](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52529238319)
[published release 502437786](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52529238319/job/162526372986)
on 2026-12-29 at 13:33:44 UTC. The CLI and SDK report `1.0.0`. The executable
and Windows DLL file version is `1.0.0.193`. The 1,499-byte release body
matches the section extracted from [the tagged notes](https://github.com/anothel/AnoSecureKit-Community/blob/v1.0.0/docs/RELEASE_NOTES.md#v100).

The 18 downloaded assets total 6,736,021 bytes. All 17 checksum entries
matched. The SPDX inventory covers two source archives and 14 binary
archives across seven profiles. The ZIP and tar.gz pairs contained identical
regular files. [GitHub build provenance](https://github.com/anothel/AnoSecureKit-Community/attestations/88385761)
covers all 18 assets.

| Release file | SHA-256 |
| --- | --- |
| [SHA256SUMS.txt](https://github.com/anothel/AnoSecureKit-Community/releases/download/v1.0.0/SHA256SUMS.txt) | `96b155c758ce6c26371769d99569a6ab14a6eaa10e136a5a451bd9a1b5eb6f64` |
| [anosecurekit-1.0.0-release.spdx.json](https://github.com/anothel/AnoSecureKit-Community/releases/download/v1.0.0/anosecurekit-1.0.0-release.spdx.json) | `335b1a31902c856f686a12b15441c42a6fbff31725733ed403de74c8e0038f00` |

All seven temporary package uploads matched the downloaded digests.
[Cleanup](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52529238319/job/162526635335)
removed all seven. The run and repository inventories were empty afterward.
Linux and Windows file exchange ran on the same main commit, outside the tag job.

Both Windows configurations passed 151 tests and installed Korean path and
console checks. Standard-user installation ACLs, link handling and cleanup
failures remain outside this result. The earlier console failure is unresolved.

## Previous release v0.4.1

The lightweight tag `v0.4.1` points to
[`a995ca9a301d1c6b498d28bcf68ea600e4844519`](https://github.com/anothel/AnoSecureKit-Community/commit/a995ca9a301d1c6b498d28bcf68ea600e4844519).
[Main CI](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52445554872),
[native compatibility](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52445554862)
and [CodeQL](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52445554875)
passed at this commit. The optional SKP1 campaign was skipped. Existing
[alert review](https://github.com/anothel/AnoSecureKit-Community/issues/10) remains open.

[Tag workflow 52460168082](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52460168082)
[published release 501944643](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52460168082/job/162291458262)
on 2026-12-29 at 06:06:43 UTC. Its 2,876-byte body exactly matches the
[v0.4.1 notes](https://github.com/anothel/AnoSecureKit-Community/blob/v0.4.1/docs/RELEASE_NOTES.md#v041)
extracted by the workflow.

The 18 assets comprise two source archives, 14 binary archives across seven
profiles, the SPDX SBOM and the checksum file. The 16 archive sizes and
SHA-256 digests in the release inventory match the build records.
GitHub Actions generated and uploaded a
[build provenance attestation](https://github.com/anothel/AnoSecureKit-Community/attestations/88222954)
covering all 18 assets.

| Release file | SHA-256 |
| --- | --- |
| [SHA256SUMS.txt](https://github.com/anothel/AnoSecureKit-Community/releases/download/v0.4.1/SHA256SUMS.txt) | `e1b37738562e81dfd46c0ee5ce0be90ff09509c3823793ab9199a88e541b5678` |
| [anosecurekit-0.4.1-release.spdx.json](https://github.com/anothel/AnoSecureKit-Community/releases/download/v0.4.1/anosecurekit-0.4.1-release.spdx.json) | `de251eee0b617b63b5c4185b20ea9627a65673d78b134c5cb839fc3de6a7ba0f` |

The publish job succeeded. The overall workflow failed during the subsequent
[cleanup check](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52460168082/job/162291800158).
The job logged deletion of all seven temporary package transfers, then
received HTTP 403 on all six inventory requests. Separate authenticated
checks found zero remaining Actions artifacts for the run and repository.
The published assets were preserved.

The earlier [Windows console failure](https://github.com/anothel/AnoSecureKit-Community/issues/8#issuecomment-8108987621)
did not recur in a [diagnostic run](https://github.com/anothel/AnoSecureKit-Community/issues/8#issuecomment-8174546183).
Its cause remains unknown. [Installed output checks](https://github.com/anothel/AnoSecureKit-Community/issues/8#issuecomment-8175487981)
used packages from `64e3e805` and a private parent directory. They skipped
symbolic links and did not exercise cleanup failure.

### Earlier cleanup retry

At [49b7dcb7](https://github.com/anothel/AnoSecureKit-Community/commit/49b7dcb7f83f970f9612de5a9d308a94c2092b9c),
[native compatibility](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52439077690)
and [CodeQL](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52439077679)
passed. The [main CI run](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52439077687)
passed after a cleanup retry. On attempt 1, Windows transfer deletion succeeded
but the [inventory check](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52439077687/job/162224113698)
failed. A separate run-wide query returned zero artifacts. Attempt 2 checked
its own empty inventory and did not repeat the transfer. These checks do not
establish installed Windows console acceptance or release approval.

### Earlier package uploads

At [`5fec8d546eb741d6a84a1b4c13157d4b6ee818be`](https://github.com/anothel/AnoSecureKit-Community/commit/5fec8d546eb741d6a84a1b4c13157d4b6ee818be),
[main CI](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52169178053),
[native compatibility](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52169178062)
and [CodeQL](https://github.com/anothel/AnoSecureKit-Community/actions/runs/52169178035)
passed. The optional SKP1 fuzz job and tag-only publication job were skipped.

The seven package uploads and both native archives matched their recorded
sizes and SHA-256 digests. Each native archive contained a frozen consumer
whose digest matched its evidence JSON. This archive check did not rerun
the consumers. Follow the [release checklist](RELEASE_CHECKLIST.md) on the
exact revision selected for publication.

## Earlier maintenance evidence

See [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md) for Phase 6 results on
baseline `98ddadd6f73659583e55314f7d91acb6ac9371b8` plus the focused readiness
changes. Selected file verification APIs and shared ABI work are merged on main;
they remain absent from published v0.4.0. CLI password inputs and I/O fixes are
also merged. Phase 3 fuzzing and coverage were **DEFERRED** at that assessment.
See the [later bounded verification](COVERAGE.md#phase-3-bounded-verification)
and [current maintenance status](CURRENT_STATUS.md).

Local staging creates rehearsal archives, checksums and an asset-inventory SPDX
SBOM. Hosted provenance requires a separate release run. Alert access was
blocked during the Phase 6 assessment. See [issue #10](https://github.com/anothel/AnoSecureKit-Community/issues/10)
for subsequent review.
That assessment did not authorize publication or resolve alerts.

Native Phase 6 validation at `a10689af7937576d95170a56eda71c2fe3b76f88`:
[run 44050791647](https://github.com/anothel/AnoSecureKit-Community/actions/runs/44050791647),
all 11 validation jobs PASS, Release skipped. The later evidence-record commit
changes documentation only. The recommendation at that time was NO-GO.

## Historical July closeout and publication record

Everything below describes the July revisions, including the then-unpublished
v0.4.1 snapshot. See [the v0.4.1 publication record](#previous-release-v041).

## Evidence Labels

- `PASS`: executed or resolved successfully with retained evidence for the stated
  revision.
- `RECORDED`: a prior record reports success, but the complete evidence was not
  independently reproduced in the current audit.
- `UNVERIFIED`: current evidence was unavailable or not assessed.
- `DEFERRED`: execution was blocked by a stated dependency, platform, tool, or
  service condition.
- `FAIL`: an executed check did not meet its gate.

Qualified labels such as `PASS LOCAL WITH EXECUTION CAVEATS` retain the base status
while naming a material execution limitation that must not be omitted.

## Repository And Release Identity

```text
public release baseline: v0.4.0@694459ebe497d15ba75ef76a52fa7c36ddd7bcce
unpublished maintenance baseline: df1936777843415022a97f775c6e61eea6d99cb0
maintenance source version: 0.4.1
maintenance release state: UNPUBLISHED_AND_PARKED
parked feature baseline: develop/v0.5.0@9fe79dc1e0f8b9951e86c2707c70469611ab43e4
feature branch state: PARKED_NOT_MERGED
post-tag change classes: fuzz adapter, CLI output hardening, documentation/evidence and release maintenance
release tag: v0.4.0
annotated tag object: a2dfd3b79335062ffe73ebfb520b4aac7f590e3d
release commit: 694459ebe497d15ba75ef76a52fa7c36ddd7bcce
annotated tag time: 2026-07-13T19:13:50+09:00
release title: AnoSecureKit Community v0.4.0
release published time: 2026-07-13T19:26:47+09:00
release draft: false
release prerelease: false
project version at tag: 0.4.0
```

The tag remains unchanged. The maintenance line recorded in the block above is
not the source revision used to build the v0.4.0 assets. Source-controlled
documents record an audited baseline rather than chasing their own resulting
commit SHA.

At that July snapshot, v0.4.1 had no tag, GitHub Release, release assets, release
SBOM, or v0.4.1 attestations. Its tag-triggered Release job had not run, and
publication was not approved or scheduled. v0.4.1 was published later; see
[the v0.4.1 publication record](#previous-release-v041). The parked
`develop/v0.5.0` candidate is not a current public surface.

## COMM-REL-03 Self-Contained Publication Result

Fresh authenticated collection at repository HEAD
`68f7540ba76200592216986c0a0fa9517a0bd1ee` confirmed that the unchanged annotated
tag object `a2dfd3b79335062ffe73ebfb520b4aac7f590e3d` resolves to release commit
`694459ebe497d15ba75ef76a52fa7c36ddd7bcce` locally and through the GitHub API.

```text
publication evidence archive: PASS SELF-CONTAINED
asset inventory/integrity/SBOM: PASS
online asset attestations: PASS 20/20
offline retained-bundle verification: PASS 20/20
release body exact comparison: NOT_EQUAL
hosted current-main reruns at evidence collection: DEFERRED_EXTERNAL_BILLING (historical)
```

All 20 GitHub asset digests matched local SHA-256 values;
`SHA256SUMS.txt` passed 19/19; the SPDX release SBOM passed 18/18. Strict
attestation policy enforced repository, source commit, source ref, and signer
workflow online and with the 20 retained bundles plus retained trusted root.

The retained collection-time hosted status above is historical. Current
maintenance-baseline hosted results are PASS: main CI run `29679908885`, CodeQL
run `29679908924`, and scheduled Fuzz run `29832291273`.

After only line-ending normalization and exactly one terminal LF, the GitHub
Release body differs from the v0.4.0 `docs/RELEASE_NOTES.md` section in two wording
changes: `shipped` became `official`, and `provider` became `provider or adapter`.
The retained release workflow used `gh release create --generate-notes`; this is
`NOT_EQUAL`, not parity or evidence corruption. The normalized inputs and unified
diff are retained.

## COMM-REL-02 Authenticated Publication Result

Authenticated read-only collection recovered the Release object, all assets,
hosted workflow evidence, and exact-commit CodeQL analyses.

Publication result:

```text
Release object: PASS
20-file workflow contract: PASS
API/download size inventory: PASS
SHA256SUMS.txt: PASS, 19/19
SPDX SBOM: PASS, 18/18 package checksums
GitHub asset digests: PASS, 20/20
Windows jobs: PASS, 4/4
macOS jobs: PASS, 2/2
```

### Attestation Evidence

The Linux/WSL collector used GitHub CLI `2.46.0`, which did not provide
`gh attestation verify`; the collector manifest therefore records
`DEFERRED_GH_VERSION` for that row.

A supplementary authenticated verification used GitHub CLI `2.95.0` on Windows.
After one transient verifier-initialization error during the first parallel
attempt, a serial retry verified all 20 assets successfully. The publication
attestation conclusion is therefore `PASS`, provided the supplementary verifier
output is retained with the evidence archive. The original archive alone must
not be described as containing the successful attestation output.

GitHub Actions artifact attestations are not maintainer GPG signatures. The
v0.4.0 annotated tag and release commit are unsigned; no maintainer GPG signing
is claimed.

### Release Body

The Release title, publication time, draft state, prerelease state, assets, and
integrity evidence were confirmed. Exact body parity with
`docs/RELEASE_NOTES.md` was not included in the reported result and remains
`UNVERIFIED`.

## Hosted Actions Evidence

Six runs and 24 jobs were associated with the exact release commit.

| Run | Workflow | Event | Conclusion | Relevant result |
| --- | --- | --- | --- | --- |
| `29459387103` | `github_actions in /. - Update #1462577323` | Dependabot | success | Dependabot job succeeded |
| `29334006653` | `Fuzz` | schedule | failure | Fuzz smoke failed with exit 77 |
| `29250834413` | `CodeQL` | schedule | success | C++ analysis job succeeded |
| `29242038502` | `AnoSecureKit CI` | tag `v0.4.0` | success | All 10 jobs, including GitHub Release, succeeded |
| `29241168496` | `AnoSecureKit CI` | main push | success | Nine build jobs succeeded; release job skipped |
| `29241168471` | `CodeQL` | push | success | C++ analysis job succeeded |

The successful tag workflow proves the hosted v0.4.0 build/package/release lanes
completed. It does not erase the later scheduled fuzz failure on the same source
revision.

Historical July maintenance-baseline hosted results:

| Run | Workflow | Event | Conclusion | Relevant result |
| --- | --- | --- | --- | --- |
| `29679908885` | `AnoSecureKit CI` | main push | success | Nine build jobs succeeded; Release job skipped |
| `29679908924` | `CodeQL` | main push | success | C++ analysis job succeeded |
| `29832291273` | `Fuzz` | schedule | success | All configured fuzz smoke targets succeeded |

## CodeQL Exact-Commit Evidence

Two C++ analyses were recovered for the release commit:

```text
analysis IDs: 1471089159, 1471719182
ref: refs/heads/main
CodeQL: 2.26.0
rules_count: 179 each
results_count: 19 each
analysis error: empty
analysis warning: empty
corresponding Actions runs: success
```

The CodeQL execution status is `PASS`.

COMM-CODEQL-01 recovered 19 unique alerts from the two byte-identical SARIF result
sets and completed static Community triage:

```text
unique alerts: 19
state: open 19/19
severity: warning 19/19
security severity: high 16, none 3
confirmed: 0
needs_review: 0
not_actionable: 19
```

Alert `#2` misclassified public SKP1 header metadata as sensitive plaintext.
Alerts `#3` through `#17` involved paths explicitly selected by a local CLI
operator, with no supported external-attacker boundary established. Alerts `#1`,
`#18`, and `#19` were correctness or maintainability results without a demonstrated
security consequence.

This triage conclusion does not change GitHub alert state. All 19 alerts remain
open, and no dismissal or update was performed. See
`docs/CODEQL_TRIAGE_STATUS.md`.

## Scheduled Fuzz Failure

Run `29334006653` failed in `Fuzz smoke` with exit `77`.

```text
target: anosecurekit_fuzz_skt1
exception: anosecurekit::error
message: hex input must contain an even number of characters
path: src/hex.cpp:60
      tests/fuzz/fuzz_utils.hpp:68
      tests/fuzz/skt1_fuzz.cpp:9
```

No crash artifact file was retained under `fuzz-artifacts/`. The adapter defect was
fixed by commit `c3872c196452b561b1a545ee73204dca0df83dc7`. The exact fixture,
existing odd-length seed, all five fuzz targets, general CTest 124/124, and package
checks passed locally. Scheduled Fuzz later passed on the maintenance baseline in
run `29832291273`. The production strict hex parser was not weakened.


## COMM-VER-01 Local Provider Parity Result

The existing `external-backend-parity-check` completed successfully for an
implementation-equivalent reconstruction of repository reference
`a6b7b634214ea4db55efb7a69cd2e663ea052d61`. The reconstruction used the uploaded
`b6dde65...` baseline plus exact implementation and CMake deltas; hashes and source
provenance are retained.

```text
OpenSSL test inventory: 124
OpenSSL execution: 124/124 PASS
external test inventory: 124
external execution: 124/124 PASS
ordered inventory comparison: identical
backend boundary: PASS
external provider hook: PASS
```

Machine-readable CTest inventory JSON and JUnit XML were retained for both
assemblies. The execution environment also could not obtain the declared GoogleTest v1.14.0
dependency, so unchanged Community test sources used a temporary external
compatibility runner limited to the exact GoogleTest assertion and discovery
surface they require. The evidence therefore proves local provider behavior and
inventory parity with execution caveats. It does not claim that the upstream
GoogleTest v1.14.0 implementation was executed.

```text
evidence archive: COMM-VER-01-evidence.zip
evidence SHA-256: 5dc4e449ee0a57ba7a53ab256d2196c4e10ba076ff125e5cdff90fe7af63091b
hosted confirmation in COMM-VER-01 evidence: DEFERRED_EXTERNAL_BILLING (historical)
upstream GoogleTest rerun: DEFERRED_EXTERNAL_DEPENDENCY
```

## COMM-VER-02 Exact Provider Parity Result

COMM-VER-02 supersedes the COMM-VER-01 harness and source-provenance caveats for
current provider parity. It executed the official GoogleTest v1.14.0 source from
an exact clean detached worktree at
`1d933eb0cace1fe899e9432f314bff9026f5f69c`.

```text
COMM-VER-02: COMPLETE LOCAL EXACT
source checkout: exact 1d933eb detached Git worktree
GoogleTest v1.14.0 official source: verified and executed
GoogleTest archive SHA-256: 8ad598c73ad796e0d8280b082cebd82a630d73e73cd3c70057938a6501bba5d7
OpenSSL: 124/124 PASS
external: 124/124 PASS
inventory: identical
backend-boundary-check: PASS
external-backend-hook-check: PASS
external-backend-parity-check: PASS
COMM-VER-01 harness/source caveats: superseded
hosted confirmation in retained COMM-VER-02 evidence: DEFERRED_EXTERNAL_BILLING (historical)
evidence archive: COMM-VER-02-evidence.zip
evidence SHA-256: d3ae3dfb3d06bd071f6692fe89272ed759f01f55280096c84e13e34f77afa978
```

Machine-readable CTest inventory JSON and JUnit XML are retained for both
assemblies in the external evidence archive. COMM-VER-01 remains unchanged as
historical evidence. Closeout validation on maintenance baseline `df193677...`
again passed OpenSSL 124/124, external-provider 124/124, and identical ordered
inventory. There is no separate hosted external-provider parity claim.


## COMM-DOC-02 Documentation Alignment

The GitHub Pages landing, roadmap, security, license, and release-verification
pages were aligned with the canonical current documents. README and maintainer
policies now use the same ownership and provider wording:

```text
OpenSSL 3.x: only shipped Community production provider
external provider seam: build-tree-only, no fallback
canonical closed queue: docs/NEXT_WORK_QUEUE.md
docs/ROADMAP.md: compatibility entry point only
Enterprise proprietary source and AnoCrypto-C adapter: outside Community
```

`document-alignment-check` rejects the stale candidate-era wording that caused the
observed drift and is part of `release-preflight`. This documentation maintenance
does not change production code, public API, CLI, CMake identity, provider
selection, fixtures, or v1 format meaning.

## COMM-HARD-02 Secure CLI Output Creation

A product capability audit reproduced generic CLI file outputs with POSIX mode
`0644` under `umask 022`, including generated keys and recovered packet
plaintext. The library path APIs already used exclusive mode-`0600` temporary
files; the CLI generic output helper did not.

The prepared correction uses an operating-system exclusive open for every CLI
temporary file, requests POSIX mode `0600`, flushes before close, preserves
existing-destination rejection and commit-after-success behavior, and removes
temporary output after failure. Focused regression coverage includes key
generation, key wrap/unwrap, packet encrypt/decrypt, and stdin-to-file seal/open.

```text
input source reference: ba710b3f618db0b21664dde892e1f048c43218a4
exact maintenance baseline: df1936777843415022a97f775c6e61eea6d99cb0
historical local full release-preflight: PASS
closeout local executable validation: PASS
OpenSSL: 124/124 PASS
external provider: 124/124 PASS
ordered inventory: identical
hosted main CI: PASS run 29679908885
hosted CodeQL: PASS run 29679908924
hosted scheduled Fuzz: PASS run 29832291273
```

No public API, CLI syntax, CMake identity, production provider, or v1 format
meaning changed. The correction is not included in published v0.4.0; that Release
retains the generic CLI-output `0644` limitation.

## Historical July Evidence Matrix

| Evidence | Status | Current statement |
| --- | --- | --- |
| Tag/version alignment | PASS | `v0.4.0` resolves to `694459ebe...`; CMake version at that tag is `0.4.0` |
| GitHub Release object | PASS | Public, non-draft, non-prerelease Release recovered |
| Release title and published time | PASS | Exact title and 2026-07-13 19:26:47 KST confirmed |
| Release body exact comparison | NOT_EQUAL | Two normalized wording differences; raw bytes and unified diff retained |
| Asset inventory and sizes | PASS | 20-file contract and API/download inventory matched |
| `SHA256SUMS.txt` | PASS | 19/19 verified |
| SPDX release SBOM | PASS | 18/18 package/checksum entries matched |
| GitHub asset digests | PASS | 20/20 matched |
| Online asset attestations | PASS | Strict repository/commit/ref/workflow policy passed 20/20 |
| Offline retained-bundle verification | PASS | Retained bundles and trusted root passed 20/20 |
| Hosted v0.4.0 CI | PASS | Tag run `29242038502`; 10/10 jobs succeeded |
| Windows package/consumer lanes | PASS | 4/4 exact-commit jobs succeeded |
| macOS package/consumer lanes | PASS | 2/2 exact-commit jobs succeeded |
| Exact-commit CodeQL execution | PASS | Two analyses completed without analysis errors or warnings |
| CodeQL result triage | PASS | 19 unique alerts; 0 confirmed, 0 needs review, 19 not actionable |
| GitHub CodeQL alert disposition | NOT_RUN | All 19 alerts remain open; no state mutation was authorized |
| Historical scheduled fuzz smoke | FAIL | Run `29334006653`; uncaught invalid-input exception |
| Fuzz adapter fix | PASS LOCAL | `c3872c1`; focused and full local fuzz smoke passed |
| Historical maintenance-baseline hosted CI | PASS | Run `29679908885`; nine build jobs succeeded and Release job skipped |
| Historical maintenance-baseline CodeQL | PASS | Run `29679908924`; C++ analysis succeeded |
| Historical maintenance-baseline scheduled fuzz | PASS | Run `29832291273`; configured fuzz smoke succeeded |
| Secure CLI output creation | PASS LOCAL CANDIDATE | Exclusive create and POSIX mode 0600 verified for key, packet, plaintext, and stdin-to-file outputs |
| Provider parity behavior and inventory | PASS LOCAL EXACT | Exact detached `1d933eb` worktree; OpenSSL 124/124; external 124/124; ordered inventory identical; JSON/JUnit retained |
| Declared GoogleTest v1.14.0 parity rerun | PASS LOCAL EXACT | Official source archive SHA-256 verified before build and execution |
| Separate hosted external-provider parity | NOT_RUN | No separate hosted external-provider parity claim |
| v0.4.1 publication (July snapshot) | NOT_RUN | At collection, no tag, Release, assets, SBOM, or v0.4.1 attestations |
| Closeout `package-check` | NOT_RUN_ARTIFACT_CREATION_NOT_AUTHORIZED | Target creates binary and source archives |
| Closeout `release-preflight` | NOT_RUN_ARTIFACT_CREATION_NOT_AUTHORIZED | Target stages release assets and package recipes |
| Maintainer GPG signing | NONE | v0.4.0 tag and commit are unsigned; Actions attestations are separate |
| External security audit | NOT_RUN | No external security-audit claim |
| Website/canonical documentation alignment | PASS LOCAL | Pages and repository wording aligned; `document-alignment-check` added to release preflight |

## Evidence Archive Identity

```text
evidence archive: COMM-REL-03-v0_4_0-self-contained-evidence.zip
evidence archive SHA-256: e556263cb971811b980c242e20524c8b42db362dfd0ef1d07ff3633a1868d93c
original supplied collector SHA-256: 7b931563f6ed4e1fba1529670f4a955f2c4ecbb60fb8215601f0ab9a08787e9d
executed collector SHA-256: b821eac309a8a4d5cb16c7988895e1c86d6b38147a0bbd9a3baa093f7b3f8a2c
publication evidence archive: PASS SELF-CONTAINED
repository mutation during collection: none
```

The executed collector differs only by setting child-process working directory to
the current PowerShell location; the original, executed copy, and diff are
retained. The final archive was independently extracted, its 222 internal file
hashes rechecked, and all 20 retained-bundle attestations rerun successfully.

Historical archive identity retained, but superseded as the current evidence
pointer:

```text
historical evidence archive: COMM-REL-02-v0_4_0-evidence.zip
historical evidence archive SHA-256: 76782f2d8840a183fc91cae0b6268e33d8f77e38f05c2b5dd9e426bb176ca356
```

## Source Repository Evidence Retention

Full release binaries, expanded archives, authenticated API dumps, and local
evidence ZIPs are not retained in the current source tree. Compact summaries live
under `artifacts/`; exact archive SHA-256 values point to externally retained
evidence. CPack source archives exclude repository-external evidence paths, and
package-check fails if those paths reappear. Git history is not rewritten.

## Local Release Gate

The expected local gate remains:

```sh
cmake --build build --config Release --target release-preflight
```

A local pass does not replace hosted publication evidence. Hosted publication
evidence does not replace local compatibility, fuzz, and provider-parity
validation.

## Claims Boundary

AnoSecureKit Community does not claim KCMVP, FIPS validation, certification, or
public-sector approval. OpenSSL or CodeQL usage does not create such a claim.
