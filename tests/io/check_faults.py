# SPDX-License-Identifier: MPL-2.0
"""Linux file I/O fault and descriptor checks in isolated test processes."""
import os
from pathlib import Path
import stat
import subprocess
import sys
import tempfile
import unittest

DRIVER, HOOKS = map(lambda p: str(Path(p).resolve()), sys.argv[1:3])
del sys.argv[1:3]
PUBLISHED_CLEANUP_ERROR = b"output file created but temporary file cleanup failed\n"


class FileIoFaults(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="ask-io-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.input = self.root / "input"
        self.input.write_bytes(b"private payload")
        self.password = self.root / "password"
        self.password.write_bytes(b"p")
        self.output = self.root / "output"
        self.marker = self.root / "marker"
        self.key = "00" * 32
        self.sealed = {}
        for suffix in ("", "-password"):
            target = self.root / ("sealed" + suffix)
            result = self.run_process(["seal" + suffix, self.input, target, "unused"])
            self.assertEqual(result.returncode, 0, result.stderr)
            self.sealed[suffix] = target

    def run_process(self, args, fault=None, stage=None, inheritance_report=None):
        env = dict(os.environ)
        if stage is not None:
            env["TMPDIR"] = str(stage)
        uses_stdin = "--in" in args and args[args.index("--in") + 1] == "-"
        if fault or inheritance_report is not None:
            env.update(LD_PRELOAD=HOOKS, ASK_IO_ROOT=str(self.root),
                       ASK_IO_MARKER=str(self.marker), ASK_IO_FAULT=fault or "",
                       ASK_IO_STDIN="1" if uses_stdin else "")
        if inheritance_report is not None:
            env["ASK_IO_INHERITANCE_REPORT"] = str(inheritance_report)
        data = None
        if uses_stdin:
            source = self.sealed["-password" if "--password-file" in args else ""] if str(args[1]).startswith("open") else self.input
            data = source.read_bytes()
        return subprocess.run([DRIVER, *map(str, args)], env=env, input=data,
                              capture_output=True, timeout=30)

    def routes(self):
        for suffix in ("", "-password"):
            for op in ("seal", "open"):
                source = self.input if op == "seal" else self.sealed[suffix]
                yield "library", [op + suffix, source, self.output, "unused"]
                credentials = (["--password-file", self.password] if suffix else
                               ["--key-hex", self.key])
                yield "library-cli", ["cli", op + "-file" + suffix, "--in", source,
                                      "--out", self.output, *credentials]
                yield "cli", ["cli", op + "-file" + suffix, "--in", "-",
                              "--out", self.output, *credentials]
        yield "cli", ["cli", "keygen", "--out", self.output]

    def clean(self):
        if self.output.exists():
            self.output.unlink()
        if self.marker.exists():
            self.marker.unlink()
        for path in self.root.glob("output.anosecurekit.*.tmp"):
            path.unlink()

    def test_failure_matrix(self):
        for kind, args in self.routes():
            faults = ["open", "fsync", "link", "unlink", "unlink-persistent", "race"]
            if kind != "cli":
                faults += ["fdopen", "input-open", "read", "flush", "fclose",
                           "fwrite", "fwrite-eintr", "read-eintr", "directory-open",
                           "directory-sync", "directory-close"]
            else:
                faults += ["write", "close", "short-write", "write-eintr"]
                if "keygen" not in args:
                    faults += ["read"]
            for fault in faults:
                with self.subTest(kind=kind, command=args[0:2], fault=fault):
                    self.clean()
                    result = self.run_process(args, fault)
                    self.assertTrue(self.marker.exists(), f"hook not reached: {result.stderr!r}")
                    success = fault in ("short-write", "write-eintr", "read-eintr")
                    expected = 0 if success else (5 if kind == "library" and fault == "race" else 1)
                    self.assertEqual(result.returncode, expected, result.stderr)
                    self.assertEqual(result.stdout, b"")
                    if not success:
                        if fault not in ("unlink", "unlink-persistent"):
                            self.assertNotEqual(result.stderr, PUBLISHED_CLEANUP_ERROR)
                        self.assertIn(result.stderr, {
                            b"File open failed\n", b"File read failed\n",
                            b"File write failed\n", b"File rename failed\n",
                            b"Directory open failed\n", b"Directory sync failed\n",
                            b"Temporary file removal failed\n",
                            b"Output file already exists\n",
                            b"failed to write output file\n", PUBLISHED_CLEANUP_ERROR,
                            b"failed to open output file\n",
                            b"failed to open input file\n",
                            b"failed to read input file\n",
                        })
                        self.assertNotIn(str(self.root).encode(), result.stderr)
                        self.assertNotIn(b"private payload", result.stderr)
                        self.assertNotIn(b"descriptor leak", result.stderr)
                    committed = success or fault in ("unlink", "unlink-persistent", "directory-open", "directory-sync", "directory-close", "race")
                    self.assertEqual(self.output.exists(), committed)
                    if fault == "race":
                        self.assertEqual(self.output.read_bytes(), b"sentinel")
                    temps = list(self.root.glob("output.anosecurekit.*.tmp"))
                    self.assertEqual(len(temps), 1 if fault == "unlink-persistent" else 0)
                    if committed and fault != "race":
                        if "keygen" in args:
                            self.assertEqual(len(bytes.fromhex(self.output.read_text().strip())), 32)
                        elif str(args[0]).startswith("open") or (kind != "library" and str(args[1]).startswith("open")):
                            self.assertEqual(self.output.read_bytes(), self.input.read_bytes())
                        else:
                            verified = self.root / "verified"
                            if verified.exists():
                                verified.unlink()
                            suffix = "-password" if "password" in str(args) else ""
                            check = self.run_process(["open" + suffix, self.output, verified, "unused"])
                            self.assertEqual(check.returncode, 0, check.stderr)
                            self.assertEqual(verified.read_bytes(), self.input.read_bytes())

                    if fault == "link" and kind == "cli":
                        self.assertEqual(result.stderr, b"failed to write output file\n")
                    elif fault in ("unlink", "unlink-persistent"):
                        message = (PUBLISHED_CLEANUP_ERROR if kind == "cli"
                                   else b"Temporary file removal failed\n")
                        self.assertEqual(result.stderr, message)
                        self.check_published_retry(kind, args, temps)
                    elif fault in ("directory-open", "directory-sync", "directory-close"):
                        message = (b"Directory open failed\n" if fault == "directory-open"
                                   else b"Directory sync failed\n")
                        self.assertEqual(result.stderr, message)
                        self.check_published_retry(kind, args, temps)

    def check_published_retry(self, kind, args, temps):
        before = self.output.stat()
        self.assertTrue(stat.S_ISREG(self.output.lstat().st_mode))
        self.assertEqual(before.st_nlink, 1 + len(temps))
        for temp in temps:
            self.assertTrue(os.path.samestat(before, temp.lstat()))
        self.assertEqual(stat.S_IMODE(before.st_mode), 0o600)
        published = self.output.read_bytes()
        with tempfile.TemporaryDirectory(dir=self.root) as directory:
            fresh = Path(directory) / "fresh"
            restored = Path(directory) / "restored"
            collision = self.run_process(args)
            self.assertEqual((collision.returncode, collision.stdout, collision.stderr),
                             (5 if kind == "library" else 1, b"", b"Output file already exists\n"))
            self.assertEqual(list(self.root.glob("output.anosecurekit.*.tmp")), temps)

            retry = self.run_process([fresh if arg == self.output else arg for arg in args])
            self.assertEqual((retry.returncode, retry.stdout, retry.stderr), (0, b"", b""))
            command = args[0] if kind == "library" else args[1]
            if command.startswith("seal"):
                # Sealing is randomized. Compare recovered plaintext, not packets.
                mode = "open-password" if command.endswith("-password") else "open"
                check = self.run_process([mode, fresh, restored, "unused"])
                self.assertEqual((check.returncode, check.stdout, check.stderr), (0, b"", b""))
                self.assertEqual(restored.read_bytes(), self.input.read_bytes())
            elif command == "keygen":
                self.assertEqual(len(bytes.fromhex(fresh.read_text().strip())), 32)
            else:
                self.assertEqual(fresh.read_bytes(), published)
            self.assertEqual(set(Path(directory).iterdir()),
                             {fresh, restored} if command.startswith("seal") else {fresh})
        self.assertEqual(list(self.root.glob("output.anosecurekit.*.tmp")), temps)
        for temp in temps:
            self.assertTrue(os.path.samestat(before, temp.lstat()))
        self.assertTrue(os.path.samestat(before, self.output.lstat()))
        self.assertEqual(self.output.read_bytes(), published)

    def test_general_input_failure_after_block(self):
        self.input.write_bytes(bytes(range(256)) * 512)
        args = ["cli", "encrypt", "--in", self.input, "--key-hex", self.key, "--out", self.output]
        for existing in (False, True):
            with self.subTest(existing=existing):
                self.clean()
                if existing:
                    self.output.write_bytes(b"sentinel")
                    before = self.output.stat()
                result = self.run_process(args, "read-after-block")
                self.assertTrue(self.marker.exists(), result.stderr)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1, b"", b"failed to read input file\n"))
                self.assertEqual(list(self.root.glob("output.anosecurekit.*.tmp")), [])
                if existing:
                    self.assertTrue(os.path.samestat(before, self.output.lstat()))
                    self.assertEqual(self.output.read_bytes(), b"sentinel")
                else:
                    self.assertFalse(os.path.lexists(self.output))

    def test_verified_stdout_staging_faults(self):
        payload = self.input.read_bytes()
        expectations = {
            "stage-open": (1, b"", b"failed to create verified stdout staging file\n"),
            "write": (1, b"", b"File write failed\n"),
            "fsync": (1, b"", b"failed to prepare verified stdout staging file\n"),
            "close": (1, payload, b"failed to close verified stdout staging file\n"),
            "short-write": (0, payload, b""),
            "write-eintr": (0, payload, b""),
            "stage-inspect": (0, payload, b""),
            "stdout-partial": (1, payload[:3], b"failed to write stdout\n"),
        }
        stage = self.root / "stage"
        stage.mkdir()
        for suffix, packet in self.sealed.items():
            credentials = (["--password-file", self.password] if suffix else
                           ["--key-hex", self.key])
            for fault, expected in expectations.items():
                with self.subTest(suffix=suffix, fault=fault):
                    self.clean()
                    args = ["cli", "open-file" + suffix, "--in", packet,
                            "--out", "-", "--verified-stdout", *credentials]
                    # The inspect hook checks effective permissions under a permissive umask.
                    prior_umask = os.umask(0)
                    try:
                        result = self.run_process(args, fault, stage=stage)
                    finally:
                        os.umask(prior_umask)
                    self.assertTrue(self.marker.exists(), result.stderr)
                    self.assertEqual((result.returncode, result.stdout, result.stderr), expected)
                    self.assertEqual(list(stage.iterdir()), [])

    def test_existing_destination_preserved(self):
        for kind, args in self.routes():
            with self.subTest(kind=kind, command=args[0:2]):
                self.clean()
                self.output.write_bytes(b"sentinel")
                result = self.run_process(args, "open")
                self.assertEqual(result.returncode, 5 if kind == "library" else 1, result.stderr)
                self.assertFalse(self.marker.exists())
                self.assertEqual(self.output.read_bytes(), b"sentinel")
                self.assertEqual(list(self.root.glob("output.anosecurekit.*.tmp")), [])

    def test_sdk_output_noninheritance(self):
        report = self.root / "inheritance"
        args = ["seal", self.input, self.output, "unused"]
        cases = (
            (None, 0, b"OD", b"", True),
            (None, 0o200, b"OD", b"", True),
            ("fsync", 0, b"O", b"File write failed\n", False),
            ("directory-sync", 0, b"OD", b"Directory sync failed\n", True),
        )
        for fault, mask, observed, diagnostic, committed in cases:
            with self.subTest(fault=fault, umask=oct(mask)):
                self.clean()
                report.write_bytes(b"")
                prior_umask = os.umask(mask)
                try:
                    result = self.run_process(args, fault, inheritance_report=report)
                finally:
                    os.umask(prior_umask)
                self.assertEqual((result.returncode, result.stdout, result.stderr),
                                 (1 if fault else 0, b"", diagnostic))
                self.assertEqual(self.marker.exists(), fault is not None)
                self.assertEqual(self.output.exists(), committed)
                self.assertEqual(list(self.root.glob("output.anosecurekit.*.tmp")), [])
                if committed:
                    self.assertEqual(stat.S_IMODE(self.output.stat().st_mode), 0o600 & ~mask)
                self.assertEqual(report.read_bytes(), observed)


if __name__ == "__main__":
    unittest.main()
