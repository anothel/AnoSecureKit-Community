<!-- SPDX-License-Identifier: MPL-2.0 -->

# File recovery guide

Keep the ciphertext, the original credential, and the exact associated data
(AAD) needed to open it. Before relying on a backup, verify it, restore it in a
separate invocation, and compare the restored bytes with the original. This
guide describes the Community repository's maintenance snapshot. Check the
documentation for your installed version before relying on any option or output
behavior. See [current status](CURRENT_STATUS.md) and the [CLI reference](CLI.md).

## Choose the recovery operation

| Format | When to use it | How to recover it |
| --- | --- | --- |
| `SKT1` | A single authenticated packet, such as a small payload or a wrapped key. | Use `decrypt` for encrypted payloads or `unwrap-key` for wrapped keys, according to the producing workflow. Supply the original 32-byte key or wrapping key and the original AAD where applicable. The CLI key-wrap commands have no AAD option. |
| `SKF1` | Chunked file encryption when you can keep a 32-byte key. | `seal-file` produces it. Use `verify-file` and `open-file` with the original key and AAD. |
| `SKP1` | Chunked file encryption when your workflow uses a password. | `seal-file-password` produces it. Use `verify-file-password` and `open-file-password` with the exact original nonempty password bytes and AAD. |

Start with your backup record or the trusted producing workflow. For a binary
object, the first four bytes are the format marker and the fifth byte is the
version (`0x01` for v1). A filename or extension can change. If a trusted local
viewer is already available, use the header layout in the format reference as
a format clue. For an `SKT1` packet stored as hex text, the layout applies to
the decoded packet bytes. The `SKT1` marker alone cannot tell you whether the
packet holds an encrypted payload or a wrapped key.

If the format is unknown, the header is unreadable or truncated, the version is
unsupported, or the header conflicts with your records, stop and preserve the
input. Check its provenance or obtain an intact copy from a trusted source
before using a credential. Avoid guessing a command or falling back to another
format. The guide cannot inspect an arbitrary file automatically, and the CLI
has no dedicated format-inspection command. A recognizable header only helps
select an operation. Authentication requires the matching credential and AAD
and a successful verification or open of the complete input. See the
[format specification](FORMAT.md) and [checked CLI help](CLI.md#checked---help-output).

## Prepare and check a recoverable backup

1. **Keep credentials and AAD available to authorized recovery operators.**
   Store the original key or exact nonempty password bytes in a protected
   credential store separate from the ciphertext. Assign a custodian and
   record how an authorized operator can retrieve the material if the original
   device or account is unavailable. The password is a byte sequence, including
   any spaces, NULs or line endings. Retain AAD separately from the ciphertext
   as well. The format authenticates AAD without storing it. Keep its exact
   bytes or a reproducible byte representation, including encoding, whitespace,
   line endings and any normalization used by the producing application. Record
   when the original used empty AAD. Protect sensitive AAD with appropriate
   access controls. Keep credentials and sensitive AAD out of logs, command
   arguments, shared manifests and ciphertext bundles. Use protected credential
   files or another [documented password source](CLI.md#password-input-sources).
   For nonsecret AAD, `--aad-text` uses the argument bytes as supplied and
   `--aad-hex` decodes an exact byte sequence. Use the C++ API's byte span for
   sensitive AAD so the value stays out of the CLI argument list.
   AnoSecureKit provides no credential escrow or recovery if
   the required key, password or AAD is lost.
2. **Record the information you will need later.** Keep a nonsecret record of
   the format and version, the ciphertext's object identifier or backup
   generation, the producing tool version, and the authorized retrieval procedure.
   Record the exact nonsecret AAD representation or a protected reference to
   sensitive AAD. A ciphertext digest recorded in a trusted manifest can help
   identify a copy and check that its bytes survived transfer. Establish trust
   in the expected backup separately. A matching digest does not authenticate
   the payload or establish who created it. Verify any published tool package
   separately using the [release verification procedure](VERIFY_RELEASE.md).
3. **Seal to a fresh private destination.** Use an access-restricted directory
   and a new named output path distinct from the source, credential files and
   previous results. Keep the original plaintext and the resulting ciphertext.
   Prefer a named `--out` or the SDK path overload so the tool handles staging.
   Plan for enough space to hold restored data. Protect the directory and
   restored files using local access controls, including restrictive ACLs on
   Windows. See the [file output rules](SECURITY_MODEL.md#file-output-safety).
4. **Verify, then restore independently.** For `SKF1` or `SKP1`, run the matching
   verify operation with the retained credential and exact AAD. It authenticates
   through the final record and checks for trailing data without publishing
   plaintext. Then run a separate open into another fresh private path with the
   same inputs. Open authenticates the bytes it actually reads. Verification
   covers only the bytes consumed by that invocation. It cannot protect a path
   from replacement or modification between calls. For `SKT1`, use the matching
   authenticated packet operation with a named output. For a file payload,
   compare the original and restored files byte for byte, using a trusted local
   comparison that keeps plaintext private. A mismatch leaves the backup
   unconfirmed. Preserve the original, ciphertext and prior results until you
   have confirmed recoverability and applied your backup policy. See the
   [file verification API](PUBLIC_FILE_VERIFICATION_API.md).
5. **Repeat recovery from an independent copy.** Start a fresh process or SDK
   session. On a replacement device, use a compatible trusted installation,
   retrieve the credential and AAD from their separate custody, and locate the
   expected ciphertext using the recovery record. If available, check the copy
   against the trusted ciphertext digest. Use new private output paths and repeat
   verification and opening. Reopen any streams at the start instead of relying
   on their previous position or state. Preserve raw bytes across the move,
   especially password and AAD encoding and line endings. Where the original is
   still available, confirm a byte-for-byte match before depending on the new
   environment. Without a trusted original or reference, successful authentication
   establishes the contents of the object opened, with no independent byte
   comparison to the original.

### Example file paths

Use these examples only with synthetic data. The relative paths stand for
separate, already protected directories. Use an existing synthetic
`key.hex` in the [documented key-file format](CLI.md#behavior), a file containing
exact nonempty synthetic password bytes, and fresh output names. Run each line
only after the preceding operation succeeds. `record:v1` is nonsecret synthetic
AAD. Use the actual backup's exact AAD during recovery, or omit the option if
the original used empty AAD.

```sh
anosecurekit seal-file --in private-input/sample.bin --out private-backup/sample.skf --key-file private-credentials/key.hex --aad-text record:v1
anosecurekit verify-file --in private-backup/sample.skf --key-file private-credentials/key.hex --aad-text record:v1
anosecurekit open-file --in private-backup/sample.skf --out private-restore/recovered-skf.bin --key-file private-credentials/key.hex --aad-text record:v1
```

```sh
anosecurekit seal-file-password --in private-input/sample.bin --out private-backup/sample.skp --password-file private-credentials/password.bin --aad-text record:v1
anosecurekit verify-file-password --in private-backup/sample.skp --password-file private-credentials/password.bin --aad-text record:v1
anosecurekit open-file-password --in private-backup/sample.skp --out private-restore/recovered-skp.bin --password-file private-credentials/password.bin --aad-text record:v1
```

Compare each restored file with `private-input/sample.bin` before relying on
the backup. For a later recovery attempt, use a new output name each time.

## File metadata

These formats recover the payload bytes. They do not preserve or restore the
original filename, directory tree, timestamps, permissions or ACLs as
authenticated file metadata. Keep any required metadata in a separately managed
trusted record. Select the destination yourself and validate the recorded paths
and permissions before applying them. See the [format specification](FORMAT.md).
