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


def exchange(cli, sdk, directory, origin, producer, consumer=None, incoming=None):
    directory.mkdir()
    actor = consumer or producer
    source = directory / "한글 원본.bin"
    expected = payload(origin)
    outgoing = {}
    for fmt, (suffix, option, credential) in FORMATS.items():
        secret = directory / f"인증 자료 {fmt}"
        secret.write_bytes(credential)
        sealed = directory / f"봉인 {fmt}"
        restored = directory / f"복원 {fmt}"
        aad = f"ASK29-{origin}-{producer}-{fmt}"
        if incoming is None:
            source.write_bytes(expected)
            command = ([sdk, "seal", fmt, source, sealed] if actor == "SDK" else
                       [cli, "seal-file" + suffix, "--in", source, "--out", sealed,
                        option, secret, "--aad-text"])
            subprocess.run(command + [aad], check=True, timeout=60)
            outgoing[fmt] = base64.b64encode(sealed.read_bytes()).decode("ascii")
            continue

        sealed.write_bytes(base64.b64decode(incoming[fmt], validate=True))
        command = ([sdk, "open", fmt, sealed, restored] if actor == "SDK" else
                   [cli, "open-file" + suffix, "--in", sealed, "--out", restored,
                    option, secret, "--aad-text"])
        before = set(directory.iterdir())
        reject = subprocess.run(command + [aad + "-wrong"], capture_output=True, timeout=60)
        rejected = (reject.returncode == 3 and not reject.stderr if actor == "SDK" else
                    reject.returncode != 0 and reject.stderr.strip() == b"File authentication failed")
        if (not rejected or reject.stdout or
                set(directory.iterdir()) != before):
            raise RuntimeError(f"{fmt} wrong-AAD rejection or cleanup failed")
        subprocess.run(command + [aad], check=True, timeout=60)
        if restored.read_bytes() != expected or set(directory.iterdir()) != before | {restored}:
            raise RuntimeError(f"{fmt} restoration or cleanup failed")
        print(f"PASS {origin} {producer} -> {platform.system()} {consumer} {fmt} wrong-AAD rejection and "
              f"exact restore {len(expected)} bytes SHA256 {hashlib.sha256(expected).hexdigest()}")
    return outgoing


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("seal", "open"))
    parser.add_argument("cli", type=Path)
    parser.add_argument("sdk", type=Path)
    args = parser.parse_args()
    cli, sdk = args.cli.resolve(strict=True), args.sdk.resolve(strict=True)
    actors = ("CLI", "SDK")
    host = platform.system()
    peer = {"Windows": "Linux", "Linux": "Windows"}[host]
    with tempfile.TemporaryDirectory(prefix="ask29-") as tmp:
        directory = Path(tmp) / "교환 자료"
        directory.mkdir()
        if args.mode == "seal":
            bundle = {actor: exchange(cli, sdk, directory / actor, host, actor)
                      for actor in actors}
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as stream:
                print("bundle=" + json.dumps(bundle, separators=(",", ":")), file=stream)
        else:
            bundle = json.loads(os.environ["PEER_BUNDLE"])
            if not isinstance(bundle, dict) or set(bundle) != set(actors):
                raise ValueError("Expected both peer producers")
            for producer, files in bundle.items():
                if not isinstance(files, dict) or set(files) != set(FORMATS):
                    raise ValueError("Expected both peer ciphertexts")
                for consumer in actors:
                    exchange(cli, sdk, directory / f"{producer}-{consumer}",
                             peer, producer, consumer, files)


if __name__ == "__main__":
    main()
