# SPDX-License-Identifier: MPL-2.0
"""Opt-in Linux measurements with synthetic data and installed binaries."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

MIB = 1024 * 1024
AAD = "ASK45"


def digest(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(MIB), b""):
            result.update(block)
    return result.hexdigest()


def measure(command, root, output, size):
    expected = set(root.iterdir())
    if output:
        if output.exists():
            raise RuntimeError("output already exists")
        expected.add(output)
    logical = allocated = samples = 0
    rss = None
    with tempfile.TemporaryFile(dir=root) as log:
        start = time.monotonic()
        with subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log) as proc:
            status = Path("/proc") / str(proc.pid) / "status"
            try:
                while proc.poll() is None:
                    if time.monotonic() - start > 600:
                        raise TimeoutError("operation exceeded ten minutes")
                    for line in status.read_bytes().splitlines():
                        if line.startswith(b"VmHWM:"):
                            rss = max(rss or 0, int(line.split()[1]))
                    for path in set(root.iterdir()) - expected:
                        try:
                            info = path.lstat()
                        except FileNotFoundError:
                            continue
                        logical = max(logical, info.st_size)
                        allocated = max(allocated, info.st_blocks * 512)
                    samples += 1
                    time.sleep(0.002)
            finally:
                if proc.poll() is None:
                    proc.kill()
        elapsed = time.monotonic() - start
        if proc.returncode or log.tell() or set(root.iterdir()) != expected:
            raise RuntimeError("unexpected exit, diagnostics or output files")
    if output and (output.is_symlink() or not output.is_file()
                   or output.stat().st_mode & 0o777 != 0o600):
        raise RuntimeError("expected a private regular file")
    return dict(seconds=elapsed, mib_s=size / elapsed, sampled_rss_kib=rss,
                temp_logical_bytes=logical, temp_allocated_bytes=allocated, samples=samples)


def trial(root, actor, binary, fmt, size, original):
    source, sealed, restored, credential = (root / name for name in
                                            ("source", "sealed", "restored", "credential"))
    password = fmt == "SKP1"
    credential.write_bytes(b"synthetic password" if password else b"ab" * 32)
    rows = []
    for operation, src, dst in (("seal", source, sealed), ("verify", sealed, None),
                                ("open", sealed, restored)):
        if actor == "cli":
            command = [binary, operation + ("-file-password" if password else "-file"),
                       "--in", src]
            if dst:
                command.extend(["--out", dst])
            command.extend(["--password-file" if password else "--key-file", credential,
                            "--aad-text", AAD])
        else:
            command = [binary, operation, fmt, src] + ([dst] if dst else []) + [AAD]
        rows.append(dict(operation=operation, **measure(command, root, dst, size)))
        if operation == "seal":
            with sealed.open("rb") as stream:
                if stream.read(4) != fmt.encode():
                    raise RuntimeError("unexpected format")
    for path in (source, restored):
        if path.stat().st_size != size * MIB or digest(path) != original:
            raise RuntimeError("round trip mismatch")
    for path in (credential, sealed, restored):
        path.unlink()
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cli", required=True, type=Path)
    parser.add_argument("--sdk", required=True, type=Path, help="tests/interop exchange")
    parser.add_argument("--work-dir", type=Path)
    parser.add_argument("--size-mib", type=int, choices=(1, 100, 1024), nargs="+",
                        default=[100, 1024])
    parser.add_argument("--runs", type=int, default=3)
    args = parser.parse_args()
    if not sys.platform.startswith("linux") or args.runs < 1:
        parser.error("requires Linux and a positive run count")
    actors = (("cli", args.cli.resolve(strict=True)), ("sdk", args.sdk.resolve(strict=True)))
    for size in args.size_mib:
        with tempfile.TemporaryDirectory(dir=args.work_dir) as directory:
            root = Path(directory).resolve()
            if shutil.disk_usage(root).free < (3 * size + 64) * MIB:
                raise RuntimeError("insufficient scratch space")
            source = root / "source"
            with source.open("xb") as stream:
                for index in range(size):
                    stream.write(index.to_bytes(4, "little") + bytes(range(256)) * 4095
                                 + bytes(range(252)))
            original = digest(source)
            for run in range(1, args.runs + 1):
                for actor, binary in actors:
                    for fmt in ("SKF1", "SKP1"):
                        rows = trial(root, actor, binary, fmt, size, original)
                        for row in rows:
                            print(json.dumps(dict(actor=actor, format=fmt, size_mib=size,
                                                  run=run, sha256=original, **row)), flush=True)


if __name__ == "__main__":
    main()
