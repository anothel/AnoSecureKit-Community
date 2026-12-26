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

## Move a backup between Linux and Windows

The 0.4.1 candidate has been tested with Korean filenames and spaces for
`SKF1` and `SKP1`. Keep path handling separate from password and AAD encoding.

| Interface | How to pass paths | Limits |
| --- | --- | --- |
| Linux CLI | Use a UTF-8 shell and quote each path, including `--key-file` or `--password-file`. | A different locale or a transfer tool that rewrites names can change the path bytes. |
| Windows CLI | Use a Unicode-aware shell such as PowerShell. The native CLI reads wide path arguments. | A legacy launcher can lose characters before the CLI starts. Console password input has [separate encoding rules](CLI.md#password-input-sources). |
| C++ SDK | Pass a `std::filesystem::path` constructed from the local filename, using native wide strings on Windows and the original path bytes on Linux. | Your application must preserve those names when reading arguments or converting text. |

On the receiving machine, use the actual local name. Two names that look
identical can have different Unicode representations (NFC and NFD), even on
local NTFS. If a name looks wrong or ambiguous, stop and identify the copy
from the trusted backup record. Avoid guessing, normalizing or replacing
characters. Network shares and other filesystems may handle names differently.

For example, copy the synthetic `sample.skf` above as binary data to
`private-backup/한글 사본.skf`. Retrieve the same key separately. In PowerShell
or Bash, run the second command only if verification exits with code zero.
Use a fresh output path and compare the result with the original bytes.

```sh
anosecurekit verify-file --in "private-backup/한글 사본.skf" --key-file "private-credentials/key.hex" --aad-text record:v1
anosecurekit open-file --in "private-backup/한글 사본.skf" --out "private-restore/복원 결과.bin" --key-file "private-credentials/key.hex" --aad-text record:v1
```

For `SKP1`, follow the password example above. Transfer the protected password
file separately in binary mode. Text editors can change its encoding or line
endings. If the original AAD included a filename, supply the original AAD
bytes even when the local name changes.

## File metadata

These formats recover the payload bytes. They do not preserve or restore the
original filename, directory tree, timestamps, permissions or ACLs as
authenticated file metadata. Keep any required metadata in a separately managed
trusted record. Select the destination yourself and validate the recorded paths
and permissions before applying them. See the [format specification](FORMAT.md).

## Handle failures and retry safely

For the CLI, a normal success returns exit code `0`. Usage errors and caught
operational failures return `1` with a diagnostic on stderr. Treat stderr as
human-readable text. Use the exit status and inspect the destination before
retrying. Termination by the operating system or a signal may produce a
different process status. In C++, inspect `anosecurekit::error::code()` for
library errors. Caller-enabled stream exceptions can propagate separately.
See the [CLI reference](CLI.md#behavior) and the
[public API policy](PUBLIC_API_POLICY.md).

| Situation | Reported behavior | Possible output state | Safe recovery action |
| --- | --- | --- | --- |
| Invalid input or usage | CLI usage or option diagnostics and exit `1`. SDK examples include `invalid_input` for an empty password or an existing destination, and `invalid_encoding` for strict decoding failures. | CLI option rejection occurs before managed output starts. An existing managed destination is preserved. A shell can already have created or truncated a redirected file. An SDK error code alone cannot identify when output stopped. | Correct the command, input or credential source. Keep the original and prior results. Try again with a fresh private named destination. |
| Authentication failure | CLI exit `1` with a generic diagnostic. The SDK reports `authentication_failed`. A wrong credential, different or missing AAD, or altered authenticated bytes can produce the same failure. | File verification produces no plaintext output. A managed open has yet to commit. A caller-owned stream or default file stdout may already contain earlier bytes. | Preserve the ciphertext and prior outputs. Check the recorded credential and exact AAD through authorized custody, and check the expected ciphertext copy. Discard private provisional output and retry only once you have a trusted input and matching material. |
| Malformed or unsupported data | CLI exit `1`. The SDK reports `invalid_packet` for structural errors such as an unsupported header, truncated record or trailing data. | A managed open has yet to commit. A late error may leave earlier bytes in caller-owned output. | Preserve the input. Confirm the format and version from the producing workflow or retrieve a known intact copy. Avoid treating partial output as recovered data. |
| I/O or backend failure before commit | CLI exit `1` for a reported failure. The SDK reports `backend_failure` for detected errors such as failed file reads or writes and backend operations. Caller stream exceptions can propagate. | The operation has not published the managed destination. A pre-existing or racing destination is preserved where the no-overwrite commit applies. Cleanup is best effort, so a private temporary file can remain. | Keep the original and prior results. Check the directory, free space, permissions, input readability and backend as applicable. Keep leftover staging private and handle it under your local policy. Retry from the beginning with a fresh path. |
| Error during cleanup or sync after commit | A temporary-link removal failure after publication can report CLI exit `1` or SDK `backend_failure`. An SDK path commit can also report `backend_failure` if the supported parent-directory sync fails after publication. CLI commands that delegate to the SDK path operation inherit that behavior. The separate CLI output helper reports `output file created but temporary file cleanup failed` if the link succeeds and temporary file removal fails. It does not sync the parent directory. | The final path can already exist and a temporary link can remain. Presence alone does not establish that the command completed or that the file is durable. | Keep the result private and inspect both the final destination and staging state. For ciphertext, authenticate the candidate and independently restore it before relying on it. For restored plaintext, compare it with a trusted reference or a successful fresh restore. Use a new private path if retrying. |
| Caller-owned output from a stream or default file stdout | A later error can throw from the SDK or result in CLI exit `1` when the CLI catches it. | A seal can leave partial ciphertext. File open can leave individually authenticated records before the full file is accepted. Incremental `SKT1` decrypt can produce unauthenticated plaintext before successful `finalize(tag)`. The library cannot roll back bytes the caller already accepted. | Stage output privately. Require successful final authentication where applicable and successful completion of the producer and the receiving stream or consumer before publishing. Discard provisional bytes on failure and use fresh input and output streams and staging on retry. |
| Verified stdout setup or delivery failure | On supported Linux filesystems, `--verified-stdout` reports a caught staging or delivery failure with exit `1`. It fails closed when anonymous staging is unsupported or cannot be created. | Delivery starts only after full file authentication and structural validation. Failure during the copy or when closing staging can leave some or all plaintext with the receiver. A shell redirect can affect its destination independently. | Keep the receiver private and check both endpoints. Discard the provisional result after a failure and restart to a fresh destination. Prefer named output for restoration. See [verified stdout requirements](CLI.md#behavior). |
| Cancellation or terminal trouble | At `--password-prompt`, Ctrl-C, Ctrl-D and Ctrl-Z cancel with exit `1`. The prompt attempts to restore terminal modes on normal completion, cancellation and caught errors. Forced termination, external signals or console loss can prevent restoration. | Prompt cancellation occurs before AnoSecureKit creates operation output. Interruption elsewhere can leave temporary, provisional or already committed output. | Check and restore the terminal or start a fresh one before entering a secret again. Inspect the destination, preserve originals and previous results, and discard private provisional bytes before retrying. |
| SDK context state is uncertain after an exception | The error follows the failing operation or caller stream. Packet contexts depend on their `begin`, `update` and `finalize` state. A wrong tag length or authentication failure during `packet_decryptor::finalize(tag)` ends that context. | A context or stream may have advanced, and previously returned or written bytes may remain provisional. Verification consumes input from its current position. | Start with a fresh packet context, fresh streams at the intended starting position and a fresh private destination. Replay the complete input. Avoid resuming an interrupted packet or relying on a cleared stream flag to restore its prior state. |

An error alone cannot establish that the destination is absent. Inspect it and
preserve prior results before choosing a new path. Discarding provisional
output or cleaning up staging means releasing it according to your storage
policy. It does not guarantee physical erasure. See the
[file output rules](SECURITY_MODEL.md#file-output-safety) and the
[public verification API](PUBLIC_FILE_VERIFICATION_API.md).

### Evidence limits

- **ASK-39, seal input reads.** In the merged source, clean EOF can finish an
  empty or short final chunk. An observed bad stream state, including bad state
  combined with EOF, or a non-EOF failure during the read or lookahead is
  rejected. Caller-enabled exceptions may propagate. Existing stream
  regressions cover both formats. The original pre-fix failure run is
  missing from the available evidence. Existing named-path fault coverage
  addresses ordinary read failures and destination preservation. The exact
  combined read or lookahead fault through managed named output remains
  unverified. See
  [the seal input code](../src/file.cpp#L38-L87),
  [stream regressions](../tests/file_test.cpp#L309-L395),
  [managed-output regressions](../tests/io/check_faults.py#L70-L110), and
  [Community issue #30](https://github.com/anothel/AnoSecureKit-Community/issues/30).
- **ASK-37, sealing input buffer lifetime.** The proposed explicit cleanup
  of the sealing plaintext input buffer remains unimplemented. Keep the
  recovery host and any plaintext staging private. See
  [Community issue #28](https://github.com/anothel/AnoSecureKit-Community/issues/28).
- **CLI output completion (C-IO1).** Existing verified-stdout coverage
  includes a full sink and a closed pipe. The file streaming path checks
  stdout after flushing. End-of-output error reporting for ordinary
  non-file stdout paths, including packet results sent to stdout, remains
  unresolved. A producer's exit status alone cannot confirm receipt or
  durable storage by the consumer. See
  [verified stdout regressions](../tests/cli/check_verified_stdout.py#L168-L185)
  and [Community issue #36](https://github.com/anothel/AnoSecureKit-Community/issues/36).
