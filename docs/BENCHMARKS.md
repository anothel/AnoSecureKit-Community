<!-- SPDX-License-Identifier: MPL-2.0 -->

# AnoSecureKit Benchmarks

AnoSecureKit benchmarks are local smoke measurements. They prove that the crypto
and file paths still build, run, and report repeatable line labels. They are not a performance guarantee.

Run them from a Release build:

```sh
cmake --build build --config Release --target benchmarks-check
```

Current measurements:

- `sha256_64k`: SHA-256 over a 64 KiB buffer.
- `aead_roundtrip_64k`: `SKT1` encrypt/decrypt round trip over a 64 KiB buffer.
- `file_roundtrip_2m`: `SKF1` seal/open round trip over a 2 MiB file.

Each line prints `iterations`, total `bytes`, elapsed `seconds`, and a `guard`
value that keeps benchmark work observable.

## Installed large files on Linux (opt-in)

Use Python 3.7+, procfs, a C++20 toolchain and a fresh Release install.
Run from the repository root with a private scratch filesystem. The default
matrix needs at least 3 GiB plus 64 MiB free and writes many GiB over time.

```sh
prefix="$PWD/build-large/install"
cmake -S . -B build-large -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
  -DANOSECUREKIT_BUILD_TESTS=OFF -DBUILD_TESTING=OFF -DCMAKE_INSTALL_LIBDIR=lib \
  -DCMAKE_INSTALL_PREFIX="$prefix"
cmake --build build-large --target install
cmake -S tests/interop -B build-exchange -DCMAKE_BUILD_TYPE=Release -DASK_PREFIX="$prefix"
cmake --build build-exchange
export LD_LIBRARY_PATH="$prefix/lib"
ldd "$prefix/bin/anosecurekit"
ldd build-exchange/exchange
# Check that both resolve libanosecurekit.so from the install above.
python3 benchmarks/installed_large_files.py --cli "$prefix/bin/anosecurekit" \
  --sdk build-exchange/exchange --work-dir "$PWD/build-large" > large.jsonl
```

For a quick check add `--size-mib 1 --runs 1`. Defaults are 100 and 1024 MiB,
three runs per size, both CLI and installed C++ consumer, SKF1 and SKP1.
Only use trusted executables and synthetic data. Each serial seal/verify/open
trial emits three JSON lines after checking silent success, directory contents,
output permissions, format magic, source and restored length and SHA-256.
Require exit zero and the full matrix (72 lines by default). Temporary directories
are cleaned on normal return and handled failures. Check scratch after interruption.

Group `mib_s` by size, actor, format and operation and report the median.
Elapsed time includes process launch, polling and exit, excludes data generation
and post-run checks. Cache state is uncontrolled. At roughly 2 ms intervals the
driver samples child VmHWM (KiB, null when unavailable) and the largest single
visible temporary file (logical and allocated bytes, excluding final paths).
Short events can be missed. Zero means no observed usage. These measurements
do not establish limits or guarantee performance. The default build and CI
do not run this matrix.
