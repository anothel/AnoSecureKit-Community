# SPDX-License-Identifier: MPL-2.0
"""Exchange only small synthetic ciphertexts between native CI jobs."""
import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import tempfile


FORMATS = {
    "SKF1": ("", "--key-file", b"ab" * 32),
    "SKP1": ("-password", "--password-file", b"synthetic password"),
}


def payload(origin):
    return origin.encode("ascii") + b"\r\n" + bytes(range(256))


def exchange(cli, directory, origin, incoming=None):
    source = directory / "한글 원본.bin"
    expected = payload(origin)
    outgoing = {}
    for fmt, (suffix, option, credential) in FORMATS.items():
        secret = directory / f"인증 자료 {fmt}"
        secret.write_bytes(credential)
        sealed = directory / f"봉인 {fmt}"
        restored = directory / f"복원 {fmt}"
        aad = f"ASK29-{origin}-{fmt}"
        if incoming is None:
            source.write_bytes(expected)
            subprocess.run([cli, "seal-file" + suffix, "--in", source, "--out", sealed,
                            option, secret, "--aad-text", aad], check=True, timeout=60)
            outgoing[fmt] = base64.b64encode(sealed.read_bytes()).decode("ascii")
            continue

        sealed.write_bytes(base64.b64decode(incoming[fmt], validate=True))
        command = [cli, "open-file" + suffix, "--in", sealed, "--out", restored,
                   option, secret, "--aad-text"]
        before = set(directory.iterdir())
        reject = subprocess.run(command + [aad + "-wrong"], capture_output=True, timeout=60)
        if (reject.returncode == 0 or reject.stdout or
                reject.stderr.strip() != b"File authentication failed" or
                set(directory.iterdir()) != before):
            raise RuntimeError(f"{fmt} wrong-AAD rejection or cleanup failed")
        subprocess.run(command + [aad], check=True, timeout=60)
        if restored.read_bytes() != expected or set(directory.iterdir()) != before | {restored}:
            raise RuntimeError(f"{fmt} restoration or cleanup failed")
        print(f"PASS {origin} -> {platform.system()} {fmt} wrong-AAD rejection and "
              f"exact restore {len(expected)} bytes SHA256 {hashlib.sha256(expected).hexdigest()}")
    return outgoing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("seal", "open"))
    parser.add_argument("cli", type=Path)
    args = parser.parse_args()
    host = platform.system()
    peer = {"Windows": "Linux", "Linux": "Windows"}[host]
    with tempfile.TemporaryDirectory(prefix="ask29-") as tmp:
        directory = Path(tmp) / "교환 자료"
        directory.mkdir()
        if args.mode == "seal":
            bundle = exchange(args.cli.resolve(), directory, host)
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
                print("bundle=" + json.dumps(bundle, separators=(",", ":")), file=stream)
        else:
            bundle = json.loads(os.environ["PEER_BUNDLE"])
            if not isinstance(bundle, dict) or set(bundle) != set(FORMATS):
                raise ValueError("Expected both peer ciphertexts")
            exchange(args.cli.resolve(), directory, peer, bundle)


if __name__ == "__main__":
    main()
