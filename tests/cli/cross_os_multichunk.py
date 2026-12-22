# SPDX-License-Identifier: MPL-2.0
"""Exchange only synthetic ciphertexts. Keep plaintext and credentials in temporary storage."""
import argparse
import hashlib
from pathlib import Path
import platform
import subprocess
import tempfile

from cross_os_restore import FORMATS


ACTORS = ("CLI", "SDK")
PAYLOAD = bytes(range(256)) * 8192 + bytes(range(19))  # Two full chunks and a tail.
FILES = {f"{actor}-{fmt}.bin": (actor, fmt) for actor in ACTORS for fmt in FORMATS}


def invoke(args, actor, mode, fmt, source, target, aad):
    if actor == "SDK":
        command = [args.sdk, mode, fmt, source]
        if mode != "verify":
            command.append(target)
        command.append(aad)
    else:
        suffix, option, credential = FORMATS[fmt]
        secret = source.parent / "인증 자료"
        secret.write_bytes(credential)
        command = [args.cli, mode + "-file" + suffix, "--in", source]
        if mode != "verify":
            command.extend(["--out", target])
        command.extend([option, secret, "--aad-text", aad])
    return subprocess.run(command, capture_output=True, timeout=60)


def check_restore(args, directory, producer, consumer, fmt, aad, data, peer):
    directory.mkdir()
    sealed = directory / "봉인 자료"
    restored = directory / "복원 결과"
    label = f"{peer} {producer} -> {platform.system()} {consumer} {fmt}"
    sealed.touch()
    if consumer == "CLI":
        (directory / "인증 자료").touch()
    before = set(directory.iterdir())
    cases = (("tag", data[:-1] + bytes([data[-1] ^ 1])),
             ("truncated", data[:-1]), ("trailing", data + b"\0"))
    for case, malformed in cases:
        sealed.write_bytes(malformed)
        for mode in ("verify", "open"):
            result = invoke(args, consumer, mode, fmt, sealed, restored, aad)
            if consumer == "SDK":
                # Verify distinguishes invalid_packet (5) from other failures.
                invalid = 5 if mode == "verify" else 4
                rejected = result.returncode == (3 if case == "tag" else invalid) and not result.stderr
            else:
                message = b"File authentication failed" if case == "tag" else b"Invalid file sealing packet"
                rejected = result.returncode == 1 and result.stderr.strip() == message
            if (not rejected or result.stdout or set(directory.iterdir()) != before or
                    sealed.read_bytes() != malformed):
                raise RuntimeError(f"{label} {case} {mode} rejection or cleanup failed")

    sealed.write_bytes(data)
    result = invoke(args, consumer, "verify", fmt, sealed, None, aad)
    if (result.returncode or result.stdout or result.stderr or
            set(directory.iterdir()) != before or sealed.read_bytes() != data):
        raise RuntimeError(f"{label} verification or input preservation failed")
    print(f"PASS verify {label} tag/truncated/trailing rejected, valid input unchanged, no output")
    result = invoke(args, consumer, "open", fmt, sealed, restored, aad)
    if (result.returncode or result.stdout or sealed.read_bytes() != data or restored.read_bytes() != PAYLOAD or
            set(directory.iterdir()) != before | {restored}):
        raise RuntimeError(f"{label} retry or cleanup failed")
    if platform.system() == "Linux" and restored.stat().st_mode & 0o777 != 0o600:
        raise RuntimeError(f"{label} unexpected output permissions")
    print(f"PASS multichunk {label} tag/truncated/trailing rejected, exact retry "
          f"{len(PAYLOAD)} bytes SHA256 {hashlib.sha256(PAYLOAD).hexdigest()}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("seal", "open"))
    parser.add_argument("cli", type=Path)
    parser.add_argument("sdk", type=Path)
    parser.add_argument("bundle", type=Path)
    args = parser.parse_args()
    host = platform.system()
    peer = {"Windows": "Linux", "Linux": "Windows"}[host]
    sealing = args.mode == "seal"
    if sealing:
        args.bundle.mkdir()
    elif {p.name for p in args.bundle.iterdir()} != set(FILES):
        raise ValueError("Expected exactly four peer ciphertexts")
    with tempfile.TemporaryDirectory(prefix="ask29-") as tmp:
        root = Path(tmp)
        for name, (producer, fmt) in FILES.items():
            path = args.bundle / name
            aad = f"ASK29-multi-{host if sealing else peer}-{producer}-{fmt}"
            if sealing:
                source = root / "합성 원문"
                source.write_bytes(PAYLOAD)
                result = invoke(args, producer, "seal", fmt, source, path, aad)
                if result.returncode or result.stdout:
                    raise RuntimeError(f"{producer} {fmt} sealing failed")
            if (path.is_symlink() or not path.is_file() or
                    not len(PAYLOAD) < path.stat().st_size < len(PAYLOAD) + 1024):
                raise ValueError(f"Invalid ciphertext file {name}")
            data = path.read_bytes()
            if not data.startswith(fmt.encode("ascii")):
                raise ValueError(f"Unexpected format for {name}")
            if not sealing:
                for consumer in ACTORS:
                    check_restore(args, root / f"{name}-{consumer}", producer, consumer,
                                  fmt, aad, data, peer)


if __name__ == "__main__":
    main()
