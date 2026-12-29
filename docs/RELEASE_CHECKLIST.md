<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Release Checklist (v1.0.0, completed)

> **Archived (2026-12-30).** This checklist records the process completed for
> the v1.0.0 release. The lightweight `v1.0.0` tag points to
> `592d9bc1cd8b1706e8eedfb500be12c7d26a68d6`, merged from PR #82, and GitHub
> Release v1.0.0 was published on 2026-12-29 at 13:33:44 UTC. Do not rerun
> these steps for v1.0.0. See [release evidence](RELEASE_AND_EVIDENCE_STATUS.md)
> for the current record. The steps remain a template for a future, separately
> approved release.

The commands below targeted the 1.0.0 release and record its completed
publication. Never reuse or move the v0.4.1 or v1.0.0 tags. See
[release evidence](RELEASE_AND_EVIDENCE_STATUS.md) for prior results.

For a future release, use this checklist before pushing a new version tag.
Release automation only runs for tags matching `v*`.

A workflow definition or pushed tag is not publication evidence. Retain the
exact release object, asset inventory, checksums, SPDX SBOM, attestations, and
hosted run conclusions for the tagged commit, then update
`docs/RELEASE_AND_EVIDENCE_STATUS.md`.

## 1. Choose The Version

- Verify that `project(... VERSION x.y.z)` in `CMakeLists.txt` matches the approved version.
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

For the 1.0.0 transition, confirm that the installed CMake package rejects
a 0.4.1 version request and accepts 1.0.0. Check native Windows installed
CLI results, the frozen binary replacement runs and the outstanding alert
dispositions. Match the three-part product version and four-part file
version to the build record on both platforms. Verify the artifact digests
and deletion results for the exact run and attempt.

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

- Submit the release changes on a dedicated branch. Record the base, head,
  test merge and tree, the non-author review and the owner's merge approval.
- Merge through the reviewed PR. Verify the resulting commit and tree on
  `main`. Repeat the relevant checks if the release candidate changes.
- Confirm `AnoSecureKit CI` passes on that exact commit.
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

## 5. Push The Version Tag (completed for v1.0.0)

Pushing a version tag triggers publication. For v1.0.0, explicit approval for
the exact commit, tag, signing scope and external release was obtained before
the tag was created. The completed sequence below verified that the remote tag
did not already exist, used the full approved SHA, and stopped if either the
checkout or remote `main` had changed. Do not rerun it for v1.0.0.

```sh
# Historical v1.0.0 sequence; already completed. Do not rerun for v1.0.0.
set -eu
: "${APPROVED_SHA:?Set the approved full commit SHA}"
pending=$(git status --short --untracked-files=all)
test -z "$pending"
test "$(git rev-parse HEAD)" = "$APPROVED_SHA"
test "$(git ls-remote --exit-code origin refs/heads/main | cut -f1)" = "$APPROVED_SHA"
existing=$(git ls-remote origin refs/tags/v1.0.0)
test -z "$existing"
git tag v1.0.0 "$APPROVED_SHA"
git push origin v1.0.0
```

Stop if the approved version differs from the one in step 1. For a future
release, replace the version example and confirm the new remote tag does not
already exist.

## 6. Verify The GitHub Release

After the tag workflow finishes, check the GitHub Release for the items below.
For v1.0.0, the completed verification is recorded in
[Release and evidence status](RELEASE_AND_EVIDENCE_STATUS.md).

- One `SHA256SUMS.txt`.
- One `anosecurekit-X.Y.Z-release.spdx.json`.
- One source `.zip`.
- One source `.tar.gz`.
- One binary ZIP and TGZ per profile across seven package profiles. Linux
  supplies GCC Release, Clang Release, GCC Debug, install-only and static.
  Windows supplies MSVC Release and shared. Each binary name starts with
  its canonical profile name without the temporary attempt suffix.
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
gh attestation verify anosecurekit-1.0.0-source.tar.gz --repo anothel/AnoSecureKit-Community
```

Repeat with each published archive and the SBOM for the released version.
Inspect `anosecurekit-X.Y.Z-release.spdx.json` to map release assets to their
SHA-256 checksums without unpacking every archive.
Keep the user-facing verification steps in `docs/VERIFY_RELEASE.md` aligned
with this checklist.

## 7. Publish Package Recipes

After separate package-channel approval, verify the GitHub Release assets
and their attestations. Copy the matching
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

If the workflow fails before uploading assets, resolve the cause through a
reviewed PR. Verify the new main commit and obtain fresh approval for a new
version tag and publication.

If the release already exists but an upload step failed, the workflow is designed
to edit the release with the same canonical `--notes-file` and upload assets with
`--clobber` on rerun. Stop before replacing any asset and obtain explicit
owner approval for the exact recovery action. Confirm the final body, asset list, and checksums after
rerunning.

Never move or delete a published release tag. Ship any correction under
a new version and tag after approval.
