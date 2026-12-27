<!-- SPDX-License-Identifier: MPL-2.0 -->
# Restore with progress and cancellation on Linux

This optional receiver uses an installed Community CLI. It keeps provisional
plaintext in an anonymous file in the destination directory. The final name
appears only after the CLI succeeds, the receiver syncs the file, and the
last cancellation check passes. An existing file or symlink is never replaced.

Use a trusted CLI, credentials, parent directories and execution environment.
Work in a private directory under your control. The example requires Python
3.8+, Linux with /proc/self/fd and a filesystem that supports O_TMPFILE and
hard linking an anonymous file. It does not fall back to a visible temporary
file. Allow enough space for the restored file. It is not protection from
another process running as the same user or an administrator.

```sh
python3 examples/restore/restore.py --cli /absolute/path/to/anosecurekit \
  --input archive.skf --output recovered.bin --key-file key.hex
python3 examples/restore/restore.py --cli /absolute/path/to/anosecurekit \
  --input archive.skp --output recovered-2.bin --password-file password.bin
```

Use the same public `--aad-text` as at sealing when applicable. Arguments and
paths are visible in process listings. Never pass credentials as arguments.
File-based password input preserves every byte, including a trailing newline.

The receiver sends best-effort counts to a terminal or pipe on stderr.
Staged bytes are provisional. File, socket, closed or busy diagnostic sinks
may receive no output. Use exit status and inspect the destination.
Exit 0 means published, 130 means cancellation before publication, and other
nonzero values indicate failure. SIGINT and SIGTERM request cancellation.
The check before the link is the cutoff. A later signal cannot revoke a
published result. A blocked system call can delay cancellation. No guarantee
is made about power loss, hostile path changes or forced termination.

Run the synthetic checks from the repository root with
`python3 examples/restore/test_restore.py /absolute/path/to/anosecurekit`.
