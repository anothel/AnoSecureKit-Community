<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Provider Parity Status

Status: HISTORICAL JULY EVIDENCE

Current release, hosted CI and maintenance evidence is in
[RELEASE_AND_EVIDENCE_STATUS.md](RELEASE_AND_EVIDENCE_STATUS.md). The historical
Phase 6 assessment is in [REVIVAL_PHASE6_RESULTS.md](REVIVAL_PHASE6_RESULTS.md).
Phase 6 locally ran 134 tests per assembly; Phase 4/5 results record native CI
including shared provider parity. The older counts and hosted limitations below
apply only to their named revisions. The external test adapter forwards to
OpenSSL; it does not establish parity with Enterprise or another crypto module.
Task: `COMM-VER-02`
Repository reference: `1d933eb0cace1fe899e9432f314bff9026f5f69c`
Closeout maintenance baseline: `df1936777843415022a97f775c6e61eea6d99cb0`

## Result

```text
COMM-VER-02: COMPLETE LOCAL EXACT
source checkout: exact 1d933eb detached Git worktree
GoogleTest v1.14.0 official source: verified and executed
OpenSSL: 124/124 PASS
external: 124/124 PASS
inventory: identical
COMM-VER-01 harness/source caveats: superseded
closeout main OpenSSL: 124/124 PASS
closeout main external: 124/124 PASS
closeout ordered inventory: identical
main hosted CI: PASS run 29679908885
separate hosted external-provider parity: NOT_RUN
```

The built-in `external-backend-parity-check`, `backend-boundary-check`, and
`external-backend-hook-check` targets passed. The external evidence archive
retains CTest inventory JSON and JUnit XML for both assemblies, command logs,
environment data, and internal file hashes.

The retained COMM-VER-02 archive predates later hosted runs. Then-current
main CI passed, but no separate hosted external-provider parity claim is made.

## Execution Source Provenance

The run used an exact clean detached Git worktree at
`1d933eb0cace1fe899e9432f314bff9026f5f69c`. The official GoogleTest v1.14.0
source archive was accepted only after this SHA-256 matched:

```text
8ad598c73ad796e0d8280b082cebd82a630d73e73cd3c70057938a6501bba5d7
```

The pinned GoogleTest release commit is
`f8d7d77c06936315286eb55f8de22cd23c188571`.

## Evidence

```text
evidence archive: COMM-VER-02-evidence.zip
evidence SHA-256: d3ae3dfb3d06bd071f6692fe89272ed759f01f55280096c84e13e34f77afa978
retention: external to the repository
```

COMM-VER-01 remains historical evidence. Its
`COMM-VER-01-evidence.zip` SHA-256 is
`5dc4e449ee0a57ba7a53ab256d2196c4e10ba076ff125e5cdff90fe7af63091b`.
Its reconstruction and temporary compatibility-runner caveats are superseded
for current provider parity by COMM-VER-02; the historical record is not altered.

## Compatibility

No Community test source, production code, provider selection, public API, CLI,
CMake identity, fixture, or `SKT1`/`SKF1`/`SKP1` v1 meaning was changed.
