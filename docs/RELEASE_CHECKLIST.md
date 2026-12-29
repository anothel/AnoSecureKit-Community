<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Release Checklist

Current source is unpublished 0.4.1. Examples below do not select a release
version; a maintainer decision is required. Phase 6 evidence and unresolved gaps
are in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md).

Use this checklist before pushing a version tag. Release automation only runs
for tags matching `v*`.

A workflow definition or pushed tag is not publication evidence. Retain the
exact release object, asset inventory, checksums, SPDX SBOM, attestations, and
hosted run conclusions for the tagged commit, then update
`docs/RELEASE_AND_EVIDENCE_STATUS.md`.

## 1. Choose The Version

- Decide the next semantic version, for example `0.4.1`.
- Update `project(... VERSION x.y.z)` in `CMakeLists.txt`.
- Confirm `SECURITY.md`, `docs/FORMAT.md`, and `docs/SECURITY_MODEL.md` still
  match the shipped behavior.
- Confirm `docs/RELEASE_NOTES.md` is the release notes source of truth for the
  version being tagged. The workflow must extract exactly the matching
  `## vX.Y.Z` section and pass it to both release creation and release reruns
  through `--notes-file`; unreviewed generated notes are prohibited. Do not
  introduce a separate `CHANGELOG.md` unless the release policy changes first.
- Confirm the private vulnerability reporting path in `SECURITY.md` still works.
- Use the matching tag name `vx.y.z`.
- Do not push the tag until the version change is already on `main`.

The release job rejects package artifacts whose file names do not match the
pushed tag version.

## 2. Check Local State

```sh
git status --short --untracked-files=all
```

Review the pending diff before release:

```sh
git diff --check
git diff
```

## 3. Run Local Preflight

Use a clean or current release build directory configured for Release with tests
enabled:

```sh
cmake --build build --config Release --target release-preflight
```

The configured `ANOSECUREKIT_TEST_PARALLEL_LEVEL` (default `4`) is used by both
the top-level test run and nested external-provider parity validation. Increase
it only when the release worker has matching CPU and memory capacity.

`package-check` must install AnoSecureKit, run the installed CLI, build a consumer
project, create CPack binary and source archives, inspect archive contents,
extract one source archive, build from that extracted source, install it, and
run `anosecurekit --version`.

`release-preflight` runs `check`, `package-check`, `release-workflow-check`,
`release-notes-check`, `spdx-check`, `legacy-name-check`,
`document-alignment-check`,
`backend-boundary-check`,
`external-backend-hook-check`, `external-backend-parity-check`, and
`cli-docs-check`, then checks SemVer
shape, README and release-checklist version examples, documented local target
names, package artifact version prefixes, staged release assets,
`SHA256SUMS.txt`, the release SPDX SBOM, and release provenance attestation
wiring. It also writes Conan and vcpkg recipe drafts under
`<build>/package-check/package-recipes` from the staged source archive URL and
checksum.

On Windows with dynamically linked OpenSSL, configure the build with
`ANOSECUREKIT_OPENSSL_RUNTIME_DIR` so tests and package checks can run installed
executables.

## 4. Merge And Verify Main

- Commit the release changes.
- Push to `main`.
- Confirm `AnoSecureKit CI` passes.
- Confirm the Linux sanitizer job passes.
- Confirm Linux and Windows package and shared ABI jobs pass.
- On the reviewed main run, require both native producers, `verify-native`
  and `cleanup-native` to pass. Check the attempt-specific Ubuntu and Windows
  transfer logs for the frozen executable and matching evidence JSON,
  their lengths and hashes, the candidate SHA, and successful removal.
  An empty artifact list alone cannot establish successful verification.
- Confirm `CodeQL` passes.
- Confirm `SECURITY.md` still names a private vulnerability reporting path.

PR and main jobs validate package archives and log their sizes and hashes.
Only version tags transfer the seven package sets to the release job.
The Linux and Windows exchange files are temporary inputs for the opposite
platform. Each cleanup job targets its own run and attempt after the last
consumer, even on failure or cancellation. Confirm the cleanup logs and
inventory. One-day expiry covers interrupted jobs. Rerun the entire workflow
if an input has been removed. Preserve formal release assets and attestations.

Do not create the version tag from an unverified commit.

## 5. Push The Version Tag

Create the tag on the verified `main` commit:

```sh
git tag v0.4.1
git push origin v0.4.1
```

Replace `v0.4.1` with the version chosen in step 1.

## 6. Verify The GitHub Release

After the tag workflow finishes, check the GitHub Release for:

- One `SHA256SUMS.txt`.
- One `anosecurekit-X.Y.Z-release.spdx.json`.
- One source `.zip`.
- One source `.tar.gz`.
- One binary ZIP and TGZ per profile across seven package profiles. Linux
  supplies GCC Release, Clang Release, GCC Debug, install-only and static.
  Windows supplies MSVC Release and shared. Each binary name starts with
  its CI artifact name.
- Verify the SBOM lists 16 archives and the checksum file lists those
  archives plus the SBOM. Require GitHub artifact attestations for all 18 assets.
- Release title `AnoSecureKit Community vX.Y.Z`.
- Confirm the published Release body exactly matches the section extracted from
  `docs/RELEASE_NOTES.md`. Both `gh release create` and `gh release edit` must use
  the checked `--notes-file`; generated notes are prohibited. If the bodies
  differ, retain the normalized inputs and diff and do not describe the result as
  exact parity. Release notes mention the same user-visible changes as the tagged
  source and package artifacts.

Download `SHA256SUMS.txt`, verify checksums, and verify GitHub artifact
attestations for every asset. Example commands follow.

```sh
sha256sum -c SHA256SUMS.txt
gh attestation verify SHA256SUMS.txt --repo anothel/AnoSecureKit-Community
gh attestation verify anosecurekit-0.4.1-source.tar.gz --repo anothel/AnoSecureKit-Community
```

Repeat with each published archive and the SBOM for the released version.
Inspect `anosecurekit-X.Y.Z-release.spdx.json` to map release assets to their
SHA-256 checksums without unpacking every archive.
Keep the user-facing verification steps in `docs/VERIFY_RELEASE.md` aligned
with this checklist.

## 7. Publish Package Recipes

After the GitHub Release assets are uploaded and attested, copy the matching
recipe draft from `<build>/package-check/package-recipes` into the target
package channel. Verify that the recipe source URL points at the uploaded
`anosecurekit-X.Y.Z-source.tar.gz` and that its checksum matches `SHA256SUMS.txt`.
Then build a fresh consumer project through that package channel before
announcing the recipe.

Check `docs/DEPENDENCY_POLICY.md` before dependency or workflow updates. Action
updates must keep `release-workflow-check` passing; OpenSSL or GoogleTest
changes must keep `release-preflight` passing.

If a fuzz build is available for the release commit, run `fuzz-smoke` as an
extra parser smoke check. Do not block a release on long-running fuzz unless a
scheduled fuzz owner and corpus policy are already in place.

## 8. Failure Handling

If the release workflow fails before assets are uploaded, fix the issue on
`main`, then create a new version tag for the fixed commit.

If the release already exists but an upload step failed, the workflow is designed
to edit the release with the same canonical `--notes-file` and upload assets with
`--clobber` on rerun. Confirm the final body, asset list, and checksums after
rerunning.

Do not move or delete a published release tag unless the release was never
consumed and the project owner explicitly chooses that recovery path.
