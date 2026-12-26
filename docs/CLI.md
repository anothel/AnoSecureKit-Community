<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit CLI

On Linux and Windows, AnoSecureKit provides a small `anosecurekit` utility executable.

## Checked `--help` Output

The following block is checked by `cli-docs-check` against the exact output of
`anosecurekit --help` from the built CLI.

```text
Usage:
  anosecurekit version
  anosecurekit --version
  anosecurekit token <byte-size>
  anosecurekit sha256 --text <text>
  anosecurekit sha256 --file <path>
  anosecurekit hmac-sha256 --key-hex <hex> --text <text>
  anosecurekit hmac-sha256 --key-hex <hex> --file <path>
  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-hex <hex> --out-size <byte-size>
  anosecurekit hkdf-sha256 --key-hex <hex> --salt-hex <hex> --info-text <text> --out-size <byte-size>
  anosecurekit hex-encode --text <text>
  anosecurekit hex-decode --text <hex>
  anosecurekit base64url-encode --text <text>
  anosecurekit base64url-decode --text <base64url>
  anosecurekit keygen --out <path>
  anosecurekit wrap-key (--key-hex <64-hex>|--key-file <path>) (--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]
  anosecurekit unwrap-key (--packet-hex <hex>|--packet-file <path>) (--wrapping-key-hex <64-hex>|--wrapping-key-file <path>) [--out <path>]
  anosecurekit encrypt (--text <text>|--in <path>) (--key-hex <64-hex>|--key-file <path>) [--aad-text <text>|--aad-hex <hex>] [--out <path>]
  anosecurekit decrypt (--packet-hex <hex>|--packet-file <path>) (--key-hex <64-hex>|--key-file <path>) [--aad-text <text>|--aad-hex <hex>] [--out <path>]
  anosecurekit seal-file --in <path|-> --out <path|-> --key-hex <64-hex> [--aad-text <text>|--aad-hex <hex>]
  anosecurekit open-file --in <path|-> --out <path|-> --key-hex <64-hex> [--aad-text <text>|--aad-hex <hex>] [--verified-stdout]
  anosecurekit seal-file --in <path|-> --out <path|-> --key-file <path> [--aad-text <text>|--aad-hex <hex>]
  anosecurekit open-file --in <path|-> --out <path|-> --key-file <path> [--aad-text <text>|--aad-hex <hex>] [--verified-stdout]
  anosecurekit verify-file --in <path|-> --key-hex <64-hex> [--aad-text <text>|--aad-hex <hex>]
  anosecurekit verify-file --in <path|-> --key-file <path> [--aad-text <text>|--aad-hex <hex>]
  anosecurekit seal-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt [--confirm-password]) [--aad-text <text>|--aad-hex <hex>]
  anosecurekit open-file-password --in <path|-> --out <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) [--aad-text <text>|--aad-hex <hex>] [--verified-stdout]
  anosecurekit verify-file-password --in <path|-> (--password-file <path>|--password-fd <n>|--password-prompt) [--aad-text <text>|--aad-hex <hex>]
  anosecurekit help [command]
  anosecurekit help file-output
```

## Commands

```sh
anosecurekit --version
anosecurekit version
anosecurekit token 32
anosecurekit sha256 --text abc
anosecurekit sha256 --file path/to/file.bin
anosecurekit hmac-sha256 --key-hex 4a656665 --text "what do ya want for nothing?"
anosecurekit hmac-sha256 --key-hex 4a656665 --file path/to/file.bin
anosecurekit hkdf-sha256 --key-hex 0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b0b --salt-hex 000102030405060708090a0b0c --info-hex f0f1f2f3f4f5f6f7f8f9 --out-size 42
anosecurekit hkdf-sha256 --key-hex 4a656665 --salt-hex 73616c74 --info-text context --out-size 32
anosecurekit hex-encode --text abc
anosecurekit hex-decode --text 616263
anosecurekit base64url-encode --text abc
anosecurekit base64url-decode --text YWJj
anosecurekit keygen --out key.hex
anosecurekit encrypt --text hello --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
anosecurekit decrypt --packet-hex 534b543101000000000000000000000000a6c22c512240180b643bb7b6d19ae91d51db387693b2f165220613f98728de --key-hex 0000000000000000000000000000000000000000000000000000000000000000 --aad-text record:v1
```

The inline hex values in these examples are synthetic. The inline key-wrap
examples show the argument forms. The `...` stands for the rest of the packet.

```sh
anosecurekit wrap-key --key-hex 101112131415161718191a1b1c1d1e1f202122232425262728292a2b2c2d2e2f --wrapping-key-hex 404142434445464748494a4b4c4d4e4f505152535455565758595a5b5c5d5e5f
anosecurekit unwrap-key --packet-hex 534b543101... --wrapping-key-hex 404142434445464748494a4b4c4d4e4f505152535455565758595a5b5c5d5e5f
```

Use only synthetic data and credentials for these file examples.
Run them as one sequence in a private directory. Supply synthetic
`plain.bin`, `data-key.hex`, `wrapping-key.hex`, and a nonempty synthetic
`password.bin`. Run the preceding `keygen` command in that directory first
to create `key.hex`. Keep key files, the password file, the plaintext input, and the
output directory private. For each write, use a fresh destination distinct
from the input and all previous results.

```sh
anosecurekit encrypt --in plain.bin --out encrypted.skt --key-file key.hex --aad-text record:v1
anosecurekit decrypt --packet-file encrypted.skt --out restored-skt.bin --key-file key.hex --aad-text record:v1
anosecurekit wrap-key --key-file data-key.hex --wrapping-key-file wrapping-key.hex --out data-key.skt
anosecurekit unwrap-key --packet-file data-key.skt --wrapping-key-file wrapping-key.hex --out recovered-data-key.hex
anosecurekit help seal-file
anosecurekit seal-file --in plain.bin --out sealed-inline.skf --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
anosecurekit verify-file --in sealed-inline.skf --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
anosecurekit open-file --in sealed-inline.skf --out restored-inline.bin --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f
anosecurekit seal-file --in plain.bin --out sealed.skf --key-file key.hex
anosecurekit verify-file --in sealed.skf --key-file key.hex
anosecurekit open-file --in sealed.skf --out restored-skf.bin --key-file key.hex
anosecurekit help verify-file
anosecurekit seal-file --in plain.bin --out sealed-aad.skf --key-file key.hex --aad-text record:v1
anosecurekit verify-file --in sealed-aad.skf --key-file key.hex --aad-text record:v1
anosecurekit open-file --in sealed-aad.skf --out restored-skf-aad.bin --key-file key.hex --aad-text record:v1
anosecurekit seal-file --in plain.bin --out sealed-aad-hex.skf --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f --aad-hex 7265636f72643a7631
anosecurekit verify-file --in sealed-aad-hex.skf --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f --aad-hex 7265636f72643a7631
anosecurekit open-file --in sealed-aad-hex.skf --out restored-aad-hex.bin --key-hex 000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f --aad-hex 7265636f72643a7631
anosecurekit help seal-file-password
anosecurekit seal-file-password --in plain.bin --out sealed.skp --password-file password.bin
anosecurekit verify-file-password --in sealed.skp --password-file password.bin
anosecurekit open-file-password --in sealed.skp --out restored-skp.bin --password-file password.bin
anosecurekit help verify-file-password
anosecurekit seal-file-password --in plain.bin --out sealed-aad.skp --password-file password.bin --aad-text record:v1
anosecurekit verify-file-password --in sealed-aad.skp --password-file password.bin --aad-text record:v1
anosecurekit open-file-password --in sealed-aad.skp --out restored-skp-aad.bin --password-file password.bin --aad-text record:v1
```

## Choosing a restore destination

Run `anosecurekit help file-output` to compare output options for
`open-file` and `open-file-password` without reading a key or opening a file.
On Linux and Windows, prefer a new file in a private directory. If you
pipe plaintext to another program, keep the result private until both
programs succeed. Discard it if either program fails or is cancelled.

On Linux, `--out - --verified-stdout` delays output until the entire file
has been authenticated. Delivery can still fail. See [Behavior](#behavior)
for temporary storage requirements and Windows limitations.

## Common File Recipes

Run this separate sequence in a fresh private directory with synthetic
`plain.bin` and `password.bin`. Put the exact nonempty password bytes in
`password.bin`. The CLI reads them without trimming or environment lookup.
Keep the input, credentials, and output directory private. Use the same exact
AAD bytes when sealing, verifying, and opening a given file.

```sh
anosecurekit keygen --out recipe-key.hex
anosecurekit seal-file --in plain.bin --out recipe-sealed.skf --key-file recipe-key.hex
anosecurekit verify-file --in recipe-sealed.skf --key-file recipe-key.hex
anosecurekit open-file --in recipe-sealed.skf --out recipe-restored-skf.bin --key-file recipe-key.hex

anosecurekit seal-file --in plain.bin --out recipe-sealed-aad.skf --key-file recipe-key.hex --aad-text record:v1
anosecurekit verify-file --in recipe-sealed-aad.skf --key-file recipe-key.hex --aad-text record:v1
anosecurekit open-file --in recipe-sealed-aad.skf --out recipe-restored-aad.bin --key-file recipe-key.hex --aad-text record:v1

anosecurekit seal-file-password --in plain.bin --out recipe-sealed.skp --password-file password.bin
anosecurekit verify-file-password --in recipe-sealed.skp --password-file password.bin
anosecurekit open-file-password --in recipe-sealed.skp --out recipe-restored-skp.bin --password-file password.bin
```

In a POSIX shell, continue with stdin input and fresh CLI-managed output paths.

```sh
anosecurekit seal-file --in - --out recipe-sealed-stdin.skf --key-file recipe-key.hex < plain.bin
anosecurekit open-file --in - --out recipe-restored-stdin.bin --key-file recipe-key.hex < recipe-sealed-stdin.skf
```

## Behavior

The packet CLI commands use the `SKT1` packet format, and the file commands use
the `SKF1` or `SKP1` file formats. `seal-file`, `open-file`, and `verify-file`
use `SKF1` with a caller-provided 32-byte key. `seal-file-password`,
`open-file-password`, and `verify-file-password` use `SKP1` with scrypt-derived
keys from the selected password source. `--key-hex` must be a strict 64-character hex
string for a 32-byte key. `keygen` writes a fresh key as 64 lowercase hex
characters plus a trailing newline and refuses to overwrite an existing output
file. `--key-file` reads the same text format, trimming leading and trailing
ASCII whitespace before strict validation. `--password-file` reads raw bytes
exactly, without trimming or normalization; empty password files are rejected.

Run the CLI with your own file permissions. Choose input, key, and password
files you are authorized to use, and write to a directory you control. Check
who will receive stdout, including the other end of a pipe. If a script runs
with additional privileges, do not pass it paths supplied by another user
without first authorizing each operation for that user.

Every CLI command that writes to a file creates a random temporary file with an
operating-system exclusive open, writes and flushes that file, and commits it to
the requested path only after the command succeeds. On POSIX systems the CLI
requests mode `0600` for new files, so those permissions are the maximum and
a restrictive umask can reduce them. Existing destinations keep their
permissions and are never overwritten. On Windows, protect files and directories with restrictive ACLs.
The shell or caller controls stdout destinations and their permissions. Shell
redirection can create or truncate a file before the CLI starts, even with
`--verified-stdout`.
If removing the temporary hard link fails after commit, the command reports an
error even though the final file already exists. Persistent cleanup failure may
also leave the private temporary file. Check output state before retrying; CLI
output helpers sync the file but do not sync the parent directory.

`encrypt` accepts either `--text` or `--in` plus exactly one key source. Without
`--out`, it writes the resulting `SKT1` packet as lowercase hex. With `--out`,
it writes the binary packet and refuses to overwrite an existing file. `decrypt`
accepts either `--packet-hex` or `--packet-file` plus exactly one key source.
Without `--out`, it writes the recovered plaintext bytes to stdout plus one
trailing newline. With `--out`, it writes the raw plaintext bytes to a file and
refuses to overwrite an existing file.

Packet and file commands can also take optional AAD with either `--aad-text` or
`--aad-hex`; the same AAD bytes must be provided to `decrypt`, `open-file`,
`verify-file`, `open-file-password`, or `verify-file-password`, and AAD is
authenticated but not stored in the packet or file. `--aad-text` uses the
argument bytes directly. `--aad-hex` strictly decodes hex to bytes. If AAD is
lost or changed, decryption/opening/verification fails with the same generic
authentication failure used for wrong keys, wrong passwords, modified nonces,
modified ciphertext, or modified tags.

Packet and file command options may be supplied in any order, but each command
must provide exactly one input source and one key source or password source.
`seal-file`, `open-file`, `seal-file-password`, and `open-file-password` also
require exactly one output destination. `verify-file` and `verify-file-password`
take no output option, authenticate the whole file, discard recovered plaintext,
write nothing to stdout on success, and report success or failure through the
process exit code: 0 on success, 1 on failure. Verification authenticates only
the bytes supplied to that invocation. A later open must authenticate the input
it actually reads, which may have changed.

For `seal-file`, `open-file`, `seal-file-password`, and
`open-file-password`, `--in -` reads from stdin and `--out -` writes raw binary
output to stdout. For verification commands, `--in -` reads the sealed file from
stdin. At most one AAD option may be provided. The CLI supports explicit password prompts as described below; it does not expose
password text arguments or environment-variable key loading.

Use `--verified-stdout` only with `open-file --out -` or
`open-file-password --out -`. Supply it once to withhold stdout until complete-file
authentication and structural validation succeed. This works with a sealed
file path or `--in -`. Without the flag, an open command may emit individually
authenticated chunks before discovering a failure later in the file. Stage
streamed plaintext privately and treat it as provisional until the whole input
has authenticated and the producer and consumer have both completed successfully.
Discard staged output on failure or cancellation.

For a pipeline such as restore → gzip → tar, check each process separately.
A decompressor can emit a complete archive and then report an error. A
successful extraction alone cannot authorize publication. Before starting,
confirm that the requester may use the selected input and key together and
that each receiver may see the plaintext. Keep extraction private until all
stages succeed, then publish without replacing an existing destination.
These checks also apply with `--verified-stdout`. Only extract archives
from trusted sources using an appropriate isolation policy.

Verified stdout requires Linux and a filesystem with `O_TMPFILE` support
in `TMPDIR` (default `/tmp`), with space for the restored plaintext. The CLI
uses an anonymous, private staging file and fails closed if it cannot create
one. Windows rejects the option. Delivery to stdout can still fail
partway. The command reports a write error and any bytes already delivered
remain with the caller. Check the destination before retrying. The caller is
responsible for publishing staged output after success. Releasing temporary
storage does not guarantee physical erasure.

`hmac-sha256` accepts an arbitrary strict hex key and either text or file input.
`hkdf-sha256` accepts strict hex key material and salt, accepts `info` as either
strict hex or argument bytes, and writes the derived bytes as lowercase hex.
`wrap-key` wraps one 32-byte key with another 32-byte wrapping key. Key inputs
may come from strict hex arguments or key files in the same format produced by
`keygen`. Without `--out`, `wrap-key` writes the resulting `SKT1` packet as
lowercase hex. With `--out`, it writes the binary `SKT1` packet and refuses to
overwrite an existing file. `unwrap-key` accepts a wrapped key packet from
strict hex or a binary packet file. Without `--out`, it writes the recovered
32-byte key as lowercase hex. With `--out`, it writes a `keygen`-compatible key
file and refuses to overwrite an existing file. The key wrapping CLI slice does
not expose AAD.

Successful text-output CLI commands write the result plus one trailing newline
to stdout. File commands with `--out -` write raw binary bytes without adding a
newline. Usage, parse, file, or decoding failures return exit code 1 and write a
short message to stderr. Text arguments are treated as raw bytes in
the active process encoding. On Windows, the CLI reads file paths directly
from the wide command line, including key and password file paths. This
does not change the encoding of text or AAD values. Only a literal ASCII
`-` selects a standard stream for options that support it.
Decode commands use the same strict validation as the C++ APIs.

For automation, treat stdout from file commands as binary, check the process
exit code before trusting output, and read diagnostics from stderr. Use
`verify-file` or `verify-file-password` when a backup or deployment pipeline
needs authentication verification without creating a plaintext output file.
Choose a fresh destination for each CLI-managed file output, including retries.
Keep the original input and previous results. Wrong keys, wrong passwords,
changed AAD, modified nonces, modified ciphertext, and modified tags all fail
with the same generic authentication failure. Malformed packet or file structure
may fail separately with invalid packet or file diagnostics.

Running `anosecurekit`, `anosecurekit help`, or `anosecurekit --help` prints the top-level
usage text. `anosecurekit --version` and `anosecurekit version` print the package
version compiled from the CMake project version. `anosecurekit help <command>`
prints command-specific usage for the supported commands. Known commands with
the wrong shape print that command's usage to stderr. Packet and file command
conflicts report the specific duplicate, conflicting input or packet source,
conflicting key source, conflicting AAD source, or unsupported option.
The CLI omits unrecognized option text from diagnostics because it may contain
sensitive data. Command-line arguments may still appear in shell history or
process listings.

## Password input sources

For all three password commands, supply exactly one of `--password-file <path>`,
`--password-fd <n>`, or `--password-prompt`. No source takes precedence: duplicates
and combinations fail before reading any password. Missing sources fail without
prompting. Options are validated before acquiring secrets. All empty inputs fail
with exit code 1. Errors never print password contents; stdout remains reserved
for command output.

`--password-prompt` explicitly reads stdin only when it is a terminal (a Windows
console on Windows), with echo disabled. It rejects redirected stdin and `--in -`;
it never falls back to a file, pipe, environment variable or controlling terminal.
The prompt is on stderr. Enter finishes the password without including CR/LF;
backspace/delete removes the preceding byte. Ctrl-C, Ctrl-D and Ctrl-Z cancel
with exit code 1 before creating output. The limit is 4096 bytes; overflow fails.
Terminal modes are restored on completion, empty input, cancellation and caught
errors. External signals/forced process termination or console loss may prevent
restoration; terminal recovery is then the caller's responsibility. Input uses
terminal bytes (the console input code page on Windows); it does not normalize
Unicode. Use files/descriptors for exact binary passwords or non-ASCII portability.
The default is still one entry, including for sealing.

To catch typing mistakes when sealing a file, use:

```text
anosecurekit seal-file-password --in plain.bin --out sealed.skp --password-prompt --confirm-password
```

Wait for `Password: `, enter the password, then wait for `Confirm password: `
before typing it again. Echo stays disabled across both entries. The CLI
discards queued input between prompts and on exit from confirmation mode.
Do not paste two lines at once. Input arriving after a discard may still
reach the next prompt. Each entry must be nonempty and at most 4096 bytes.
The CLI compares the resulting bytes exactly, including spaces.

Use this flag once, only for sealing. These input profiles are eligible:

- Linux: a blocking devpts pseudo-terminal in canonical mode with the N_TTY
  line discipline. Input uses the bytes supplied by the terminal.
- Windows: a native console with line, echo and processed input enabled,
  virtual terminal input disabled, and input code page 437, 949, 1252 or
  65001 (UTF-8). Confirmation reads Unicode input and encodes it strictly
  in that code page. An unrepresentable character fails the operation.
  Backspace in this mode removes one complete Unicode code point.

For example, Korean text can produce different password bytes in CP949 and
UTF-8. Keep the same encoding when opening the file. For exact non-ASCII
recovery, use a protected password file with the original encoded bytes
without an extra newline. The legacy single prompt is unchanged.

Other terminal profiles, password files or descriptors as confirmation
sources, redirected stdin and `--in -` are rejected before prompting.
Confirmation never falls back to a single entry.
A mismatch, cancellation, or confirmation error stops sealing before the CLI
creates output or writes ciphertext to stdout. Shell redirection can create
or truncate a file before the CLI starts.

`--password-fd <n>` is POSIX-only; Windows rejects it explicitly because CRT
file descriptor inheritance is not a portable automation interface there. Use
`--password-file` on Windows. On POSIX the nonnegative decimal descriptor is
borrowed, consumed from its current offset to EOF, never closed or reconfigured.
Raw bytes, including NUL, CR/LF and spaces, are retained exactly, like a password
file. Terminal descriptors are rejected to prevent accidental echo. Descriptor 0
is supported unless `--in -` also needs stdin. The caller must not alias the same
underlying stream through another descriptor and must close pipe writers to
provide EOF; an open pipe may wait indefinitely. Nonblocking read errors fail.

```sh
# Explicit no-echo terminal input:
anosecurekit seal-file-password --in plain.bin --out plain.skp --password-prompt
# POSIX shell: only the descriptor number appears in argv:
anosecurekit verify-file-password --in plain.skp --password-fd 3 3< password.bin
```

Existing `--password-file`, `--key-file`, and `--key-hex` semantics remain intact.
A password file named `-` is still a literal path, not stdin. Prefer key files
over `--key-hex` when process listings or shell history can expose arguments.
No new secret-bearing argv or environment option is added. Descriptor input for
keys is deferred: their existing validated text files remain portable. None of
these interfaces provides secure storage or guaranteed erasure: process memory,
allocator copies, dumps, swap, terminal logging and a compromised host remain
outside these guarantees.
