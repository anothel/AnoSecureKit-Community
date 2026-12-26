# SPDX-License-Identifier: MPL-2.0
"""Opt-in Linux regression for installed CLI and SDK pipelines.

Run python3 tests/cli/check_gzip_tar.py /path/to/anosecurekit /path/to/exchange
with tests/interop built against the same install. Requires trusted GNU gzip
and GNU tar on PATH and private scratch supporting hard links and O_TMPFILE.
Only extract the fixed synthetic archive. The test harness owns publication.
"""
import gzip
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from check_tar_receiver import PAYLOAD, archive


AAD = "pipeline"


def pipeline(command, source, env, work, missing):
    receiver = ["tar", "-x", "--ignore-zeros", "--keep-old-files", "--no-same-owner",
                "--no-same-permissions", "-f", "-", "payload"]
    if missing:
        receiver.append("absent")
    with source.open("rb") as packet, tempfile.TemporaryFile(dir=work) as diagnostics:
        with subprocess.Popen(command, env=env, stdin=packet, stdout=subprocess.PIPE,
                              stderr=diagnostics) as producer:
            try:
                with subprocess.Popen(["gzip", "-dc"], env=env, stdin=producer.stdout,
                                      stdout=subprocess.PIPE, stderr=diagnostics) as decoder:
                    producer.stdout.close()
                    try:
                        result = subprocess.run(receiver, cwd=work, env=env, stdin=decoder.stdout,
                                                stdout=subprocess.PIPE, stderr=diagnostics, timeout=30)
                        decoder.stdout.close()
                        decoder.wait(timeout=30)
                    finally:
                        if decoder.poll() is None:
                            decoder.kill()
                producer.wait(timeout=30)
            finally:
                if producer.poll() is None:
                    producer.kill()
        return (producer.returncode, decoder.returncode, result.returncode), (
            bool(result.stdout) or diagnostics.tell() != 0)


def deliver(command, source, env, root, missing, destination):
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        work = Path(tmp)
        status, warnings = pipeline(command, source, env, work, missing)
        member = work / "payload"
        if set(work.iterdir()) - {member}:
            raise RuntimeError("unexpected extraction")
        data = member.read_bytes() if member.exists() else None
        collision = False
        if status == (0, 0, 0) and not warnings:
            try:
                os.link(member, destination)
            except FileExistsError:
                collision = True
        return status, data, collision


class Pipeline(unittest.TestCase):
    def exercise(self, fmt):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = dict(PATH=os.environ["PATH"], LC_ALL="C", TMPDIR=tmp)
            for tool, marker in (("tar", b"GNU tar"), ("gzip", b"Free Software Foundation")):
                self.assertIsNotNone(shutil.which(tool))
                self.assertIn(marker, subprocess.check_output([tool, "--version"], env=env, timeout=10))

            raw, key, packet, broken, prior, final = [
                root / name for name in ("raw", "key", "packet", "broken", "prior", "final")]
            password = fmt == "SKP1"
            key.write_bytes(b"synthetic password" if password else b"ab" * 32)
            prior.write_bytes(b"existing")
            inode = prior.stat().st_ino
            compressed = gzip.compress(archive(), compresslevel=0)
            # Seal a complete tar with an incomplete gzip trailer. Only gzip fails.
            for target, content in ((packet, compressed), (broken, compressed[:-4])):
                raw.write_bytes(content)
                subprocess.run([SDK, "seal", fmt, raw, target, AAD], env=env, check=True, timeout=30)
            original = {p: p.read_bytes() for p in root.iterdir()}

            for mode in ("sdk", "stdin", "verified"):
                for case in ("wrong-aad", "gzip", "tar", "collision", "retry"):
                    with self.subTest(mode=mode, case=case):
                        source = broken if case == "gzip" else packet
                        aad = "wrong" if case == "wrong-aad" else AAD
                        if mode == "sdk":
                            command = [SDK, "open-stream", fmt, source, aad]
                        else:
                            command = [CLI, "open-file-password" if password else "open-file",
                                       "--in", "-", "--out", "-",
                                       "--password-file" if password else "--key-file", key,
                                       "--aad-text", aad]
                            if mode == "verified":
                                command.append("--verified-stdout")
                        destination = prior if case == "collision" else final
                        status, data, collision = deliver(command, source, env, root,
                                                          case == "tar", destination)
                        expected = {"wrong-aad": (3 if mode == "sdk" else 1, 1, 2),
                                    "gzip": (0, 1, 0), "tar": (0, 0, 2)}
                        self.assertEqual(status, expected.get(case, (0, 0, 0)))
                        self.assertEqual(data, None if case == "wrong-aad" else PAYLOAD)
                        self.assertEqual(collision, case == "collision")
                        if case == "retry":
                            self.assertEqual(final.read_bytes(), PAYLOAD)
                            final.unlink()
                        self.assertEqual(prior.stat().st_ino, inode)
                        self.assertEqual({p: p.read_bytes() for p in root.iterdir()}, original)

    def test_skf1(self):
        self.exercise("SKF1")

    def test_skp1(self):
        self.exercise("SKP1")


if __name__ == "__main__":
    if not sys.platform.startswith("linux") or len(sys.argv) != 3:
        sys.exit("usage on Linux: python3 check_gzip_tar.py CLI EXCHANGE")
    CLI, SDK = [str(Path(arg).resolve(strict=True)) for arg in sys.argv[1:]]
    unittest.main(argv=sys.argv[:1], verbosity=2)
