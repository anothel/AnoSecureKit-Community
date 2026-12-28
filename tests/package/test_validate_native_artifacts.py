# SPDX-License-Identifier: MPL-2.0
"""Focused tests for the native binary replacement artifact gate."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import posixpath
import stat
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


REPO = Path(__file__).resolve().parents[2]
SCRIPT = REPO / ".github/scripts/validate_native_artifacts.py"
SPEC = importlib.util.spec_from_file_location("validate_native_artifacts", SCRIPT)
validator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(validator)

CANDIDATE = "1" * 40
BINARY = b"frozen consumer bytes"
UNIX = "consumer/anosecurekit_consumer"
WINDOWS = "consumer/anosecurekit_consumer.exe"
RELEASE = "consumer/Release/anosecurekit_consumer.exe"


class ArtifactTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve() / "binary-replacement"
        self.evidence_path = self.root / "evidence.json"
        self.evidence = {
            "baseline": "0cb8bda7b6d96a11bd83228321707f83d62daa4c",
            "candidate": CANDIDATE,
            "platform": "free-form platform label",
            "baseline_run": "PASS",
            "replacement_run": "PASS",
            "missing_library_control": "failed as required",
            "consumer_sha256": hashlib.sha256(BINARY).hexdigest(),
            "baseline_library_sha256": "a" * 64,
            "replacement_library_sha256": "b" * 64,
        }
        self.write_binary(UNIX)
        self.write_evidence()

    def write_binary(self, relative):
        path = self.root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(BINARY)

    def write_evidence(self, **changes):
        self.evidence_path.write_text(
            json.dumps(dict(self.evidence, **changes)), encoding="utf-8"
        )

    def validate(self, runner_os="Linux"):
        return validator.validate_artifacts(self.root, runner_os, CANDIDATE)

    def test_transfer_requires_exact_inventory(self):
        validator.verify_copy(self.root, "Linux", CANDIDATE)
        (self.root / "extra").write_bytes(b"unexpected")
        with self.assertRaises(validator.ValidationError):
            validator.verify_copy(self.root, "Linux", CANDIDATE)
        (self.root / "extra").unlink()
        self.write_binary(UNIX + ".extra")
        with self.assertRaises(validator.ValidationError):
            validator.verify_copy(self.root, "Linux", CANDIDATE)

    def test_transfer_revalidates_identity_and_binaries(self):
        (self.root / UNIX).unlink()
        self.write_binary(RELEASE)
        validator.verify_copy(self.root, "Windows", CANDIDATE)
        with self.assertRaises(validator.ValidationError):
            validator.verify_copy(self.root, "Linux", CANDIDATE)
        with self.assertRaises(validator.ValidationError):
            validator.verify_copy(self.root, "Windows", "f" * 40)
        (self.root / RELEASE).write_bytes(b"changed")
        with self.assertRaises(validator.ValidationError):
            validator.verify_copy(self.root, "Windows", CANDIDATE)

    def test_transfer_requires_both_profiles_on_this_attempt(self):
        copies = self.root.parent / "native-copies"
        copies.mkdir()
        with patch.dict(os.environ, GITHUB_RUN_ID="80", GITHUB_RUN_ATTEMPT="2",
                        GITHUB_SHA=CANDIDATE):
            self.root.rename(copies / "binary-replacement-ubuntu-latest-2")
            with self.assertRaises(validator.ValidationError):
                validator.verify_copies(copies, CANDIDATE)
            self.root = copies / "binary-replacement-windows-latest-1"
            self.evidence_path = self.root / "evidence.json"
            self.write_binary(RELEASE)
            self.write_evidence()
            with self.assertRaises(validator.ValidationError):
                validator.verify_copies(copies, CANDIDATE)
            self.root.rename(copies / "binary-replacement-windows-latest-2")
            validator.verify_copies(copies, CANDIDATE)
            with self.assertRaises(validator.ValidationError):
                validator.verify_copies(copies, "0" * 40)
            (copies / "extra").mkdir()
            with self.assertRaises(validator.ValidationError):
                validator.verify_copies(copies, CANDIDATE)

    def test_valid_linux(self):
        self.assertEqual(self.validate("Linux"), UNIX)

    def test_unsupported_runner(self):
        with self.assertRaisesRegex(validator.ValidationError, "unsupported runner OS"):
            self.validate("macOS")

    def test_valid_windows_root_and_release(self):
        (self.root / UNIX).unlink()
        for path in (WINDOWS, RELEASE):
            with self.subTest(path=path):
                self.write_binary(path)
                self.assertEqual(self.validate("Windows"), path)
                (self.root / path).unlink()

    def test_missing_and_empty_files(self):
        for path, contents in ((self.evidence_path, self.evidence_path.read_bytes()),
                               (self.root / UNIX, BINARY)):
            for state in ("missing", "empty"):
                with self.subTest(path=path.name, state=state):
                    if state == "missing":
                        path.unlink()
                    else:
                        path.write_bytes(b"")
                    with self.assertRaises((FileNotFoundError, validator.ValidationError)):
                        self.validate()
                    path.write_bytes(contents)

    def test_nonregular_required_files(self):
        for path in (self.evidence_path, self.root / UNIX):
            with self.subTest(path=path.name):
                contents = path.read_bytes()
                path.unlink()
                path.mkdir()
                with self.assertRaises(validator.ValidationError):
                    self.validate()
                path.rmdir()
                path.write_bytes(contents)

    def test_invalid_json(self):
        for data in (b"{", b"[]", b'{"nonstandard": NaN}', b'{"invalid": "\xff"}', b"{}{}"):
            with self.subTest(data=data):
                self.evidence_path.write_bytes(data)
                with self.assertRaises(validator.ValidationError):
                    self.validate()

    def test_oversized_json(self):
        data = json.dumps(self.evidence).encode("utf-8")
        self.evidence_path.write_bytes(data.ljust(validator.MAX_EVIDENCE_BYTES + 1))
        with self.assertRaisesRegex(validator.ValidationError, "size limit"):
            self.validate()

    def test_duplicate_json_keys(self):
        base = json.dumps(self.evidence)
        for extra in (
            '"baseline_run":"PASS"',
            '"nested":{"duplicate":1,"duplicate":2}',
        ):
            with self.subTest(extra=extra):
                self.evidence_path.write_text(f"{base[:-1]},{extra}}}", encoding="utf-8")
                with self.assertRaisesRegex(validator.ValidationError, "duplicate key"):
                    self.validate()

    def test_wrong_baseline_or_checkout_sha(self):
        for field in ("baseline", "candidate"):
            with self.subTest(field=field):
                self.write_evidence(**{field: "f" * 40})
                with self.assertRaisesRegex(validator.ValidationError, field):
                    self.validate()

    def test_incorrect_consumer_hash(self):
        self.write_evidence(consumer_sha256="0" * 64)
        with self.assertRaisesRegex(validator.ValidationError, "SHA-256 mismatch"):
            self.validate()

    def test_invalid_field_types(self):
        for field in self.evidence:
            with self.subTest(field=field):
                self.write_evidence(**{field: ["invalid"]})
                with self.assertRaisesRegex(validator.ValidationError, field):
                    self.validate()

    def test_invalid_hash_fields(self):
        for field in ("consumer_sha256", "baseline_library_sha256", "replacement_library_sha256"):
            for value in ("f" * 63, "g" * 64):
                with self.subTest(field=field, value=value):
                    self.write_evidence(**{field: value})
                    with self.assertRaisesRegex(validator.ValidationError, field):
                        self.validate()

    def test_failed_baseline_or_replacement(self):
        for field in ("baseline_run", "replacement_run"):
            with self.subTest(field=field):
                self.write_evidence(**{field: "FAIL"})
                with self.assertRaisesRegex(validator.ValidationError, field):
                    self.validate()

    def test_incorrect_missing_library_control(self):
        self.write_evidence(missing_library_control="PASS")
        with self.assertRaisesRegex(validator.ValidationError, "missing_library_control"):
            self.validate()

    def test_identical_library_hashes(self):
        self.write_evidence(replacement_library_sha256="A" * 64)
        with self.assertRaisesRegex(validator.ValidationError, "hashes are identical"):
            self.validate()

    def test_ambiguous_windows_executables(self):
        (self.root / UNIX).unlink()
        self.write_binary(WINDOWS)
        self.write_binary(RELEASE)
        with self.assertRaisesRegex(validator.ValidationError, "multiple"):
            self.validate("Windows")

    def test_nested_match_of_windows_glob(self):
        (self.root / UNIX).unlink()
        self.write_binary(RELEASE)
        self.write_binary("consumer/target/nested/anosecurekit_consumer.exe")
        with self.assertRaisesRegex(validator.ValidationError, "unexpected"):
            self.validate("Windows")

    def test_wrong_platform_paths(self):
        with self.assertRaisesRegex(validator.ValidationError, "unexpected"):
            self.validate("Windows")
        self.write_binary(WINDOWS)
        with self.assertRaisesRegex(validator.ValidationError, "unexpected"):
            self.validate("Linux")

    def make_symlink(self, path, target, directory=False):
        try:
            path.symlink_to(target, target_is_directory=directory)
        except OSError as exc:
            if os.name == "nt" and exc.winerror == 1314:
                self.skipTest("creating Windows symbolic links requires privilege")
            raise

    def test_symbolic_links_in_required_files(self):
        for path in (self.evidence_path, self.root / UNIX):
            with self.subTest(path=path.name):
                target = path.with_suffix(".original")
                path.rename(target)
                self.make_symlink(path, target)
                with self.assertRaisesRegex(validator.ValidationError, "symbolic links"):
                    self.validate()
                path.unlink()
                target.rename(path)

    def test_symbolic_link_ancestor(self):
        alias = self.root.with_name("alias")
        self.make_symlink(alias, self.root.parent, directory=True)
        with self.assertRaisesRegex(validator.ValidationError, "symbolic links"):
            validator.validate_artifacts(alias / self.root.name, "Linux", CANDIDATE)

    def test_reparse_attribute_on_regular_file_and_directory(self):
        for mode in (stat.S_IFREG, stat.S_IFDIR):
            with self.subTest(mode=mode):
                info = SimpleNamespace(
                    st_mode=mode, st_file_attributes=stat.FILE_ATTRIBUTE_REPARSE_POINT
                )
                with self.assertRaisesRegex(validator.ValidationError, "reparse"):
                    validator.reject_link(info)

    @unittest.skipUnless(os.name == "nt", "requires a Windows junction")
    def test_windows_junction_ancestor(self):
        consumer = self.root / "consumer"
        target = self.root / "actual"
        consumer.rename(target)
        subprocess.run(
            ["cmd.exe", "/d", "/c", "mklink", "/J", str(consumer), str(target)],
            check=True, capture_output=True,
        )
        self.addCleanup(consumer.rmdir)
        with self.assertRaisesRegex(validator.ValidationError, "reparse points"):
            self.validate("Windows")

    def test_inaccessible_consumer_tree(self):
        with patch.object(validator.os, "scandir", side_effect=PermissionError):
            with self.assertRaises(PermissionError):
                self.validate()

    def test_traversal_limits(self):
        self.write_binary("consumer/nested/deeper/other")
        for limit in ("MAX_CONSUMER_ENTRIES", "MAX_CONSUMER_DEPTH"):
            with self.subTest(limit=limit), patch.object(validator, limit, 1):
                with self.assertRaisesRegex(validator.ValidationError, "limit"):
                    self.validate()

    def test_executable_read_limit(self):
        with patch.object(validator, "MAX_EXECUTABLE_BYTES", len(BINARY) - 1):
            with self.assertRaisesRegex(validator.ValidationError, "size limit"):
                self.validate()

    def test_cli_uses_checkout_and_outputs_only_after_validation(self):
        checkout_sha = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO, text=True
        ).strip()
        output = self.root.parent / "step-output"
        environment = dict(
            os.environ, RUNNER_OS="Linux", RUNNER_TEMP=str(self.root.parent),
            GITHUB_OUTPUT=str(output), GITHUB_SHA=CANDIDATE,
        )
        command = [sys.executable, str(SCRIPT)]
        failed = subprocess.run(command, cwd=REPO, env=environment, capture_output=True, text=True)
        self.assertEqual(failed.returncode, 1)
        self.assertIn("invalid evidence field: candidate", failed.stderr)
        self.assertFalse(output.exists())

        self.write_evidence(candidate=checkout_sha)
        passed = subprocess.run(command, cwd=REPO, env=environment, capture_output=True, text=True)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertIn(checkout_sha, passed.stdout)
        self.assertEqual(output.read_text(encoding="utf-8"), f"executable={UNIX}\n")


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        workflow = (REPO / ".github/workflows/platform-compatibility.yml").read_text(
            encoding="utf-8"
        )
        self.workflow = workflow
        producer, separator, gates = workflow.partition(
            "      - name: Validate mandatory binary and evidence\n"
        )
        self.assertTrue(separator)
        self.assertIn("os: [ubuntu-latest, windows-latest]", producer)
        self.assertIn("Frozen binary replacement (Linux)", producer)
        self.assertIn("Frozen binary replacement (Windows)", producer)
        self.validation, separator, uploads = gates.partition(
            "      - name: Retain immutable binary and evidence\n"
        )
        self.assertTrue(separator)
        self.success, separator, self.cleanup = uploads.partition(
            "      - name: Remove producer workspace\n"
        )
        self.assertTrue(separator)

    def test_success_requires_producer_and_validator(self):
        for step in (self.validation, self.success):
            self.assertNotIn("continue-on-error:", step)
        self.assertNotIn("        if:", self.validation)
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", self.success)
        self.assertIn("retention-days: 1", self.success)
        self.assertIn(".github/scripts/validate_native_artifacts.py", self.validation)
        self.assertIn("if-no-files-found: error", self.success)
        self.assertEqual(self.workflow.count("uses: actions/upload-artifact@v7"), 1)

    def test_success_archive_paths(self):
        prefix = "${{ runner.temp }}/binary-replacement/"
        paths = self.success.split("          path: |\n")[1].splitlines()
        self.assertEqual(paths, [
            f"            {prefix}evidence.json",
            f"            {prefix}${{{{ steps.validate-native-artifacts.outputs.executable }}}}",
        ])
        name = "name: binary-replacement-${{ matrix.os }}-${{ github.run_attempt }}"
        self.assertIn(name, self.success)

        # upload-artifact uses the least common ancestor as its archive root.
        evidence_path = posixpath.join("/runner/temp/binary-replacement", "evidence.json")
        for relative in (UNIX, WINDOWS, RELEASE):
            with self.subTest(executable=relative):
                executable_path = posixpath.join(posixpath.dirname(evidence_path), relative)
                archive_root = posixpath.commonpath([evidence_path, executable_path])
                self.assertEqual(
                    [posixpath.relpath(path, archive_root)
                     for path in (evidence_path, executable_path)],
                    ["evidence.json", relative],
                )

    def test_main_transfer_and_cleanup(self):
        producer, downstream = self.cleanup.split("  verify-native:\n")
        verify, cleanup = downstream.split("  cleanup-native:\n")
        self.assertIn("if: always()", producer)
        self.assertIn("Remove-Item -LiteralPath", producer)
        self.assertIn("needs: binary-replacement", verify)
        self.assertIn("if: github.event_name == 'push' && github.ref == 'refs/heads/main'", verify)
        self.assertIn("digest-mismatch: error", verify)
        self.assertIn("validate_native_artifacts.py --verify-copies", verify)
        self.assertIn("if: always()", verify)
        self.assertIn("needs: [binary-replacement, verify-native]", cleanup)
        self.assertIn("if: always() && github.event_name == 'push' && github.ref == 'refs/heads/main'", cleanup)
        self.assertIn("permissions: {}", cleanup)
        self.assertIn("geekyeggo/delete-artifact@176a747ab7e287e3ff4787bf8a148716375ca118", cleanup)
        self.assertIn("useGlob: 'false'", cleanup)
        self.assertIn("failOnError: 'true'", cleanup)
        self.assertNotIn("continue-on-error:", self.workflow)
        for os_name in ("ubuntu-latest", "windows-latest"):
            self.assertIn("binary-replacement-" + os_name + "-${{ github.run_attempt }}", cleanup)

    def test_local_reports_are_cleaned_even_on_failure(self):
        for workflow, path in (("coverage", "build-coverage"), ("fuzz", "fuzz-artifacts")):
            text = (REPO / ".github/workflows" / (workflow + ".yml")).read_text(encoding="utf-8")
            if workflow == "coverage":
                self.assertIn("validate_coverage_report.py build-coverage/coverage", text)
                self.assertNotIn("upload-artifact", text)
            else:
                self.assertIn("if: failure()", text)
            self.assertIn("if: always()", text)
            self.assertIn("rm -rf -- " + path, text)


if __name__ == "__main__":
    unittest.main()
