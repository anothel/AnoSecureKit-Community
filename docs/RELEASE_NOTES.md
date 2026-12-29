<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Release Notes

## v1.0.0

### Upgrading from v0.4.1

- The Linux and Windows CLI and public C++20 SDK keep the same commands,
  API, include paths and CMake target. OpenSSL 3.x remains the only
  shipped production provider. Existing `SKT1`, `SKF1` and `SKP1` data need
  no conversion or key regeneration.
- CMake uses `SameMajorVersion`. A request for 0.4.1 cannot select 1.0.0.
  Install the new SDK in a separate prefix, configure a fresh build with
  `find_package(anosecurekit 1.0.0 CONFIG REQUIRED)` and link
  `anosecurekit::anosecurekit`. Add `EXACT` after the version for a strict pin.
  Rebuild and test consumers with the intended compiler and runtime.
  To roll back, restore the previous application and its matching SDK together.
- The product version is `1.0.0`. Windows EXE/DLL file properties and the
  Linux executable and shared library section `.anosecurekit.version` also
  include the build number, for example `1.0.0.4527`. Use checksums and
  attestations to identify the exact package. Build numbers can repeat.

### Output and recovery

Use a private destination directory and review existing file permissions.
On Windows, check inherited permissions on the parent directory. The CLI
refuses to replace an existing destination. Check the destination after a
late error. Stream output cannot be recalled. Linux `--verified-stdout`
authenticates the complete file before writing, but a failed write can still
leave partial output. Check every pipeline stage and discard incomplete output.

## v0.4.1

### Security and upgrade guidance

Upgrade the CLI to v0.4.1 before writing sensitive files on shared systems.
With a POSIX `umask 022`, some v0.4.0 CLI commands could create key or
plaintext files with mode `0644`, allowing other local users to read them.
The CLI now creates private temporary files with mode `0600` or stricter
on POSIX and refuses to overwrite an existing destination.

Review the permissions on existing files and restrict access where needed.
An upgrade does not change their permissions or undo past disclosure.
If a key may have been exposed, replace it and protect the affected data
with the new key. The upgrade itself requires no conversion or regeneration
of existing `SKT1`, `SKF1` or `SKP1` data.

### File protection and recovery

- When using `seal-file-password --password-prompt`, add `--confirm-password`
  to check a second entry on Linux terminals and Windows consoles.
  Wait for each prompt before typing.
- The Windows CLI reads file paths from the wide command line, including
  paths to key and password files. Text and AAD arguments still use the
  process encoding.
- Run `anosecurekit help file-output` to compare recovery destinations. On
  Linux, `open-file` and `open-file-password` accept `--out - --verified-stdout`
  to authenticate the complete file before writing to stdout. This requires
  `O_TMPFILE` support and enough temporary space. Windows rejects this option.
  A failed write can still leave partial output in the receiving program.
- The Linux example in `examples/restore` shows progress and cancellation
  with an installed CLI. It stages data privately and publishes a verified
  result without replacing an existing destination.

### Platform support

- Community now supports Linux and Windows only. Official macOS support and
  Homebrew recipe generation have ended. Earlier validation results describe
  the tested revisions.

### SDK and command-line changes

- Verify files through path and stream overloads without a plaintext destination.
- Use borrowed file descriptors on POSIX or no-echo terminal prompts for
  passwords. Raw keys passed through `--key-hex` can appear in process listings.
- Check the destination after a file operation reports a late error. A committed
  output can remain, and a cleanup failure can leave private temporary files.

### Compatibility and Claims Boundary

- No breaking public C++ API change.
- No include-root, namespace, package, or CMake target rename.
- OpenSSL 3.x remains the only shipped Community production provider.
- No cryptographic behavior or `SKT1`, `SKF1`, or `SKP1` v1 meaning changed.
- Preserved the compatibility-sensitive `SKF1` HKDF label
  `anosecurekit file sealing v1`.
- No Enterprise proprietary source or AnoCrypto-C adapter is included.
- No KCMVP, FIPS, certification, validation, or external security-audit claim is
  made.

## Historical v0.4.1 preparation evidence

### Resumed maintenance (2026-11)

- Fix owned-temp cleanup after fdopen failure, report temporary unlink failures,
  and keep credential read diagnostics generic. Output can remain after post-commit
  errors; persistent filesystem failures may leave private temporary files.
- Add deterministic Linux I/O fault and POSIX output-permission/race regressions.
- Add path/stream file verification overloads without a plaintext destination.
- Restrict shared exports; validate current/frozen consumers and relocated CLI
  packages. Compatibility evidence is toolchain-specific.
- Add POSIX borrowed descriptors and no-echo prompts alongside existing password files.
  Raw keys passed through `--key-hex` can appear in process listings. Native Windows
  interactive-console regression passed in hosted CI (run 44107964573);
  three-OS frozen-binary replacement passed separately (run 44181886485).
  Neither result authorizes a v0.4.1 release.
- Reconcile release engineering gates and status; see REVIVAL_PHASE6_RESULTS.md.
- Phase 3 bounded verification is complete. No external security audit or
  release-readiness guarantee is claimed. See the
  [Phase 3 execution record](https://github.com/anothel/AnoSecureKit-Community/issues/9).

The following July records describe the unpublished source version 0.4.1
under preparation at that time. See the Phase results documents for later runs.

### Fixed

- Normalized hexadecimal fixture text before fuzz-adapter decoding so trailing
  line endings and other accepted fixture whitespace do not escape the intended
  parser path.
- Kept the correction inside the fuzz harness; production cryptographic and
  serialization behavior is unchanged.
- Hardened every CLI file-output path to create a random temporary file with an
  operating-system exclusive open before writing. POSIX output files are created
  with owner read/write permissions only (`0600`).
- Preserved existing-destination rejection, failure cleanup, and commit-after-
  success behavior for generated keys, wrapped keys, packets, recovered
  plaintext, and stdin-to-file operations. The July change preserved command
  names, options, output formats and exit behavior.

### Release and Repository Maintenance

- Added deterministic LF policy and source-package exclusions for repository-
  external evidence.
- Retained compact, checksum-addressed evidence pointers for v0.4.0 publication,
  CodeQL triage, and exact provider parity without committing full evidence
  archives or release binaries.
- Aligned canonical Markdown, static Pages, compatibility roadmap, provider
  terminology, and the closed work queue.
- Added a release-note gate that extracts exactly the matching version section
  from `docs/RELEASE_NOTES.md`; GitHub Release creation and reruns use that
  reviewed section through `--notes-file` rather than generated notes.

### Verification

- Historical source-preparation evidence passed the local Release
  `release-preflight` candidate gate before later CLI-output and closeout
  changes. Closeout did not rerun archive-producing package targets.
- Passed the 124/124 OpenSSL test inventory and the same 124/124 inventory through
  the build-tree-only external provider assembly.
- Passed package, install/export, installed-consumer, library-only consumer,
  source-rebuild, release-asset, checksum, SPDX SBOM, provider-boundary,
  release-workflow, release-note, and document-alignment checks.
- Passed focused CLI permission regression coverage for key generation, key
  unwrap, packet decryption, and stdin-to-file seal/open flows.
- The maintenance baseline passed hosted main CI (`29679908885`), CodeQL
  (`29679908924`), and scheduled Fuzz (`29832291273`).
- The v0.4.1 tag-triggered Release job was not run during that preparation.
  It produced no publication artifacts or attestations at that time.

## v0.4.0

AnoSecureKit Community v0.4.0 establishes an internal backend provider seam
while preserving OpenSSL 3.x as the only shipped Community production provider.

### Backend Architecture

- Isolated secure wiping from direct OpenSSL headers so common packet, file, and
  key-management code no longer includes `<openssl/crypto.h>`.
- Moved the unchanged OpenSSL implementation behind
  `src/backend/crypto_backend_openssl.cpp` and kept the internal contract in
  `src/backend/crypto_backend.hpp`.
- Added a build-tree-only external provider hook for parent projects that inject
  a non-imported `OBJECT_LIBRARY` provider target.
- Kept Community install, export, CPack, package, and release surfaces on the
  OpenSSL profile; no proprietary provider is included or shipped.
- Made unsupported, missing, imported, wrong-type, and top-level external
  provider configurations fail closed at configure time.

### Verification

- Added `backend-boundary-check`, `external-backend-hook-check`, and
  `external-backend-parity-check` to protect provider isolation and selection.
- Added `ANOSECUREKIT_TEST_PARALLEL_LEVEL` so top-level and nested parity tests
  use one validated, configurable parallelism setting during release preflight.
- The v0.4.0 release-preparation record reports the same 124-test inventory
  through the shipped OpenSSL profile and externally injected provider assembly.
- That record reports 124/124 configured tests through both assembly paths. The
  current retained-evidence state is tracked separately in
  `docs/RELEASE_AND_EVIDENCE_STATUS.md`; do not treat release notes alone as a
  current machine-verifiable PASS.
- Preserved package, install/export, installed-consumer, library-only consumer,
  source-rebuild, release-asset, checksum, SBOM, documentation, SPDX,
  legacy-name, and release-workflow checks.

### Compatibility

- No breaking public C++ API change.
- No CLI, package, namespace, include-root, or CMake target change.
- No cryptographic behavior change.
- No `SKT1`, `SKF1`, or `SKP1` format change.
- Preserved the compatibility-sensitive `SKF1` HKDF label
  `anosecurekit file sealing v1`.
- The external provider hook is not a second supported Community backend; it is
  an internal build-tree integration seam.
- No AnoCrypto-C implementation is included and no KCMVP or FIPS validation
  claim is made.

## v0.3.0

AnoSecureKit Community v0.3.0 is the first published Community release.
Versions before v0.3.0 were pre-Community internal development milestones and
were not published as AnoSecureKit Community releases.

### Product and Repository

- Established AnoSecureKit Community as the public `MPL-2.0` edition of the
  AnoSecureKit product family.
- Aligned repository links, release metadata, verification commands, package
  recipes, and SBOM namespaces with `AnoSecureKit-Community`.
- Preserved the package, public API, CLI, include root, namespace, and CMake
  identity as `anosecurekit` and `anosecurekit::anosecurekit`.

### Backend and Security Policy

- Kept OpenSSL 3.x as the sole Community production backend.
- Documented OpenSSL upgrade evidence requirements and rollback policy.
- Clarified the external proprietary module boundary: no AnoCrypto
  implementation or backend is included in Community.
- Made no KCMVP or FIPS validation claim.

### Licensing and Documentation

- Aligned project-owned files and release checks with `MPL-2.0` SPDX
  identifiers.
- Documented Community, Enterprise, and external AnoCrypto ownership
  boundaries.
- Clarified that separate commercial terms for external proprietary modules do
  not change the `MPL-2.0` license of Community files.

### Verification

- Passed a clean Release `release-preflight` build.
- Passed all 121/121 unit and CLI tests.
- Passed package, install/export, consumer, source rebuild, checksum, SBOM,
  documentation, SPDX, legacy-name, and release-workflow checks.

### Compatibility

- No breaking public C++ API change.
- No CLI, package, namespace, or CMake target change.
- No cryptographic behavior change.
- No `SKT1`, `SKF1`, or `SKP1` format change.
- Preserved the compatibility-sensitive `SKF1` HKDF label
  `anosecurekit file sealing v1`.

## v0.2.2

### Added

- Renamed the project surface to AnoSecureKit: `anosecurekit` package, CLI,
  include root, CMake target, and C++ namespace.
- Added `MPL-2.0` license policy documentation for commercial use, modified-file
  publication expectations, and enterprise review.
- Added release archive consumption docs and checked C++ example coverage.
- Added `spdx-check`, `legacy-name-check`, and `cli-docs-check` release hygiene
  targets.
- Added release SPDX SBOM, GitHub provenance attestation, and package recipe
  draft checks for Homebrew, Conan, and vcpkg.

### Hardened

- Expanded `release-preflight` to cover package artifacts, source archives,
  `SHA256SUMS.txt`, release notes, SBOM, provenance, examples, benchmarks, and
  dogfood checks.
- Expanded negative compatibility coverage for `SKT1`, `SKF1`, and `SKP1`.
- Updated the pre-release `SKF1` HKDF context label to
  `anosecurekit file sealing v1` and refreshed the `SKF1` known-answer fixtures
  before a public AnoSecureKit compatibility promise is made.
- Documented public API, OpenSSL provider, KDF agility, license policy, and
  internal split policies without adding new cryptographic algorithms or wire
  formats.
- Removed obsolete historical implementation plans from public docs; detailed
  completed work now belongs in Git history, release notes, or an internal GPT
  project source pack.

### Compatibility

- No intentional `SKT1` or `SKP1` format change.
- Intentional pre-release `SKF1` compatibility break: the HKDF context label now
  uses the AnoSecureKit name, and `SKF1` fixtures were regenerated accordingly.
- Breaking rename from the previous SecureKit surface: no `securekit` CLI,
  `securekit::` namespace, `include/securekit`, `SECUREKIT_*` options, or
  `securekit::securekit` CMake alias are provided in this release.

## v0.2.0

### Added

- Added `anosecurekit verify-file` and `anosecurekit verify-file-password` to
  authenticate sealed files without writing plaintext output.
- Added the checked basic C++ example and release archive consumption recipe.
- Added release SPDX SBOM generation and GitHub provenance attestation checks
  for release assets.
- Added Homebrew, Conan, and vcpkg recipe draft generation from checked release
  archive checksums.

### Hardened

- Expanded negative compatibility coverage for `SKT1`, `SKF1`, and `SKP1`
  structural reject rules.
- Strengthened `release-preflight` checks for documented CLI, format,
  packaging, release asset, SBOM, and provenance claims.

### Compatibility

- No intentional `SKT1`, `SKF1`, or `SKP1` format change.
- No breaking C++ API change.
