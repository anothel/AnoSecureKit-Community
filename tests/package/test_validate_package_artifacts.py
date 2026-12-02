# SPDX-License-Identifier: MPL-2.0
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
VALIDATOR = ROOT / ".github/scripts/validate_package_artifacts.py"
WORKFLOW = ROOT / ".github/workflows/anosecurekit-ci.yml"
CHECKER = ROOT / "tests/package/check_release_workflow.cmake"
BINARY = "anosecurekit-7.12.3-Linux-aarch64"
SOURCE = "anosecurekit-7.12.3-source"
ARCHIVES = tuple(
    stem + suffix for stem in (BINARY, SOURCE) for suffix in (".zip", ".tar.gz")
)


class ArtifactValidation(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.build = Path(temporary.name) / "build"
        self.artifacts = self.build / "package-check/artifacts"
        self.artifacts.mkdir(parents=True)
        self.binary_config = self.build / "CPackConfig.cmake"
        self.source_config = self.build / "CPackSourceConfig.cmake"
        self.write_config(self.binary_config, BINARY, SOURCE)
        self.write_config(self.source_config, SOURCE, SOURCE)
        for name in ARCHIVES:
            (self.artifacts / name).write_bytes(b"synthetic archive")

    @staticmethod
    def write_config(path, package, source):
        path.write_text(
            f'set(CPACK_PACKAGE_FILE_NAME "{package}")\n'
            f'set(CPACK_SOURCE_PACKAGE_FILE_NAME "{source}")\n',
            encoding="utf-8",
        )

    def validate(self, status, diagnostic):
        result = subprocess.run(
            [sys.executable, str(VALIDATOR), str(self.build)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        self.assertIn(diagnostic, result.stdout + result.stderr)

    def test_complete_set(self):
        self.validate(0, "Validated four")

    def test_complete_set_with_generated_footer_and_excluded_files(self):
        for config in (self.binary_config, self.source_config):
            content = config.read_text(encoding="utf-8")
            properties = (self.build / "CPackProperties.cmake").as_posix()
            content = (
                "# Generated fixture\n\n"
                'set(CPACK_SOURCE_IGNORE_FILES "/\\\\.git/;/artifacts/")\n'
                + content
                + f'\nif(NOT CPACK_PROPERTIES_FILE)\n'
                f'  set(CPACK_PROPERTIES_FILE "{properties}")\n'
                'endif()\n\nif(EXISTS ${CPACK_PROPERTIES_FILE})\n'
                '  include(${CPACK_PROPERTIES_FILE})\nendif()\n'
            )
            config.write_bytes(content.replace("\n", "\r\n").encode("utf-8"))
        scratch = self.artifacts / "_CPack_Packages"
        scratch.mkdir()
        (scratch / "intermediate.zip").touch()
        (self.artifacts / ".ignored.zip").touch()
        (self.artifacts / "manifest.txt").touch()
        self.validate(0, "Validated four")

    def test_each_archive_missing(self):
        for name in ARCHIVES:
            with self.subTest(name=name):
                path = self.artifacts / name
                path.unlink()
                self.validate(1, "Missing required package archives")
                path.write_bytes(b"synthetic archive")

    def test_all_archives_missing(self):
        for name in ARCHIVES:
            (self.artifacts / name).unlink()
        self.validate(1, "Missing required package archives")

    def test_each_archive_empty(self):
        for name in ARCHIVES:
            with self.subTest(name=name):
                path = self.artifacts / name
                path.write_bytes(b"")
                self.validate(1, "Empty package archive")
                path.write_bytes(b"synthetic archive")

    def test_extra_stale_or_unrelated_archive(self):
        for name in ("anosecurekit-7.12.2-source.zip", "unrelated.tar.gz"):
            with self.subTest(name=name):
                extra = self.artifacts / name
                extra.write_bytes(b"extra")
                self.validate(1, "Unexpected package archive")
                extra.unlink()

    def test_wrong_version_or_architecture(self):
        path = self.artifacts / ARCHIVES[0]
        for stem in (BINARY.replace("7.12.3", "7.12.2"), BINARY.replace("aarch64", "x86_64")):
            with self.subTest(stem=stem):
                wrong = path.rename(self.artifacts / (stem + ".zip"))
                self.validate(1, "Unexpected package archive")
                wrong.rename(path)

    def test_case_ambiguous_archive(self):
        extra = self.artifacts / ARCHIVES[0].upper()
        if extra.exists():
            self.skipTest("filesystem cannot create a second case variant")
        extra.write_bytes(b"extra")
        self.validate(1, "Unexpected package archive")

    def test_archives_with_same_file_identity(self):
        path = self.artifacts / ARCHIVES[0]
        duplicate = self.artifacts / ARCHIVES[1]
        duplicate.unlink()
        os.link(path, duplicate)
        self.validate(1, "Duplicate package archive file")

    def test_archive_symlink(self):
        path = self.artifacts / ARCHIVES[0]
        real = path.rename(self.build / "otherwise-valid.zip")
        try:
            path.symlink_to(real)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"file symlinks unavailable: {error}")
        self.validate(1, "Nonregular package archive")
        real.unlink()
        self.validate(1, "Nonregular package archive")

    def test_archive_named_directory(self):
        for name in (ARCHIVES[0], "extra.zip"):
            with self.subTest(name=name):
                path = self.artifacts / name
                if path.exists():
                    path.unlink()
                path.mkdir()
                (path / "child").touch()
                self.validate(1, "package archive")
                shutil.rmtree(path)
                (self.artifacts / ARCHIVES[0]).write_bytes(b"synthetic archive")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "FIFO creation is unavailable")
    def test_archive_named_fifo(self):
        path = self.artifacts / ARCHIVES[0]
        path.unlink()
        os.mkfifo(path)
        self.validate(1, "Nonregular package archive")

    @unittest.skipUnless(os.name == "nt", "requires a native Windows junction")
    def test_archive_named_windows_junction(self):
        path = self.artifacts / ARCHIVES[0]
        path.unlink()
        target = self.build / "junction-target"
        target.mkdir()
        result = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(path), str(target)],
            capture_output=True,
            text=True,
            check=False,
        )
        if result.returncode:
            self.skipTest(f"junction creation unavailable: {result.stderr.strip()}")
        self.addCleanup(os.rmdir, path)
        self.validate(1, "Nonregular package archive")

    def test_symlinked_artifact_directory(self):
        real = self.artifacts.rename(self.build / "real-artifacts")
        try:
            self.artifacts.symlink_to(real, target_is_directory=True)
        except (NotImplementedError, OSError) as error:
            self.skipTest(f"directory symlinks unavailable: {error}")
        self.validate(1, "Nonregular package directory")

    def test_each_config_missing(self):
        for path in (self.binary_config, self.source_config):
            with self.subTest(path=path.name):
                content = path.read_bytes()
                path.unlink()
                self.validate(1, path.name)
                path.write_bytes(content)

    def test_malformed_or_missing_literal(self):
        for literal in (
            "",
            'set(CPACK_PACKAGE_FILE_NAME "${PACKAGE}")',
            f"set(CPACK_PACKAGE_FILE_NAME {BINARY})",
            f'set(CPACK_PACKAGE_FILE_NAME "{BINARY}" "extra")',
            'set(CPACK_PACKAGE_FILE_NAME "../escape")',
            'set(CPACK_PACKAGE_FILE_NAME ".hidden")',
            'set(CPACK_PACKAGE_FILE_NAME "bad\\name")',
            'set(CPACK_PACKAGE_FILE_NAME "bad;list")',
            f'set(CPACK_PACKAGE_FILE_NAME "{BINARY}"',
            'set(CPACK_PACKAGE_FILE_NAME "' + "a" * 256 + '")',
        ):
            with self.subTest(literal=literal):
                self.binary_config.write_text(
                    f'{literal}\nset(CPACK_SOURCE_PACKAGE_FILE_NAME "{SOURCE}")\n',
                    encoding="utf-8",
                )
                self.validate(1, "CPackConfig.cmake")

    def test_ambiguous_literal(self):
        content = self.binary_config.read_text(encoding="utf-8")
        for extra in (
            f'set(CPACK_PACKAGE_FILE_NAME "{BINARY}")\n',
            f'SET(CPACK_PACKAGE_FILE_NAME "{BINARY}")\n',
            f'set(\n  CPACK_PACKAGE_FILE_NAME "{BINARY}"\n)\n',
            f'if(FALSE)\nset(CPACK_PACKAGE_FILE_NAME "{BINARY}")\nendif()\n',
            f'#[[\nset(CPACK_PACKAGE_FILE_NAME "{BINARY}")\n]]\n',
        ):
            with self.subTest(extra=extra):
                self.binary_config.write_text(content + extra, encoding="utf-8")
                self.validate(1, "CPackConfig.cmake")

    def test_conflicting_source_config(self):
        self.write_config(self.source_config, SOURCE + "-other", SOURCE)
        self.validate(1, "Inconsistent source package identity")
        self.write_config(self.source_config, SOURCE + "-other", SOURCE + "-other")
        self.validate(1, "Inconsistent source package identity")

    def test_binary_and_source_stems_must_be_distinct(self):
        for binary in (SOURCE, SOURCE.upper()):
            with self.subTest(binary=binary):
                self.write_config(self.binary_config, binary, SOURCE)
                self.validate(1, "Binary and source package identities collide")

    def test_config_read_is_bounded(self):
        with self.binary_config.open("ab") as config:
            config.write(b"#" * (256 * 1024))
        self.validate(1, "CPackConfig.cmake")

    def test_config_overrides_are_rejected(self):
        properties = self.build / "CPackProperties.cmake"
        properties.write_text('set(CPACK_PACKAGE_FILE_NAME "override")\n', encoding="utf-8")
        self.validate(1, "CPackProperties.cmake")


class WorkflowValidation(unittest.TestCase):
    validator_step = re.compile(
        r"      - name: Validate package artifacts\n(?:        [^\n]*\n)+\n"
    )
    upload_step = re.compile(
        r"      - name: Upload package artifacts\n(?:        [^\n]*\n)+"
    )

    @classmethod
    def setUpClass(cls):
        cls.cmake = os.environ.get("CMAKE_COMMAND") or shutil.which("cmake")
        if not cls.cmake:
            raise unittest.SkipTest("CMake executable unavailable")
        cls.workflow = WORKFLOW.read_text(encoding="utf-8")

    def check_fixture(self, workflow, status):
        with tempfile.TemporaryDirectory() as temporary:
            fixture = Path(temporary) / WORKFLOW.name
            fixture.write_text(workflow, encoding="utf-8")
            result = subprocess.run(
                [self.cmake, f"-DANOSECUREKIT_WORKFLOW_FILE={fixture}", "-P", str(CHECKER)],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        if status:
            self.assertIn("Mandatory package", result.stderr)

    def test_existing_workflow_passes(self):
        self.check_fixture(self.workflow, 0)

    def test_workflow_rejects_missing_validators(self):
        self.check_fixture(self.validator_step.sub("", self.workflow), 1)

    def test_each_upload_rejects_missing_or_reordered_validator(self):
        validators = list(self.validator_step.finditer(self.workflow))
        uploads = list(self.upload_step.finditer(self.workflow))
        self.assertEqual(len(validators), 5)
        self.assertEqual(len(uploads), 5)
        for validator, upload in zip(validators, uploads):
            with self.subTest(upload=upload.group(), mutation="removed"):
                self.check_fixture(
                    self.workflow[:validator.start()] + self.workflow[validator.end():], 1
                )
            with self.subTest(upload=upload.group(), mutation="reordered"):
                self.check_fixture(
                    self.workflow[:validator.start()]
                    + upload.group() + "\n" + validator.group()
                    + self.workflow[upload.end():],
                    1,
                )

    def test_each_upload_rejects_missing_error_setting(self):
        uploads = list(self.upload_step.finditer(self.workflow))
        self.assertEqual(len(uploads), 5)
        for upload in uploads:
            with self.subTest(upload=upload.group()):
                self.check_fixture(
                    self.workflow[:upload.start()]
                    + upload.group().replace("          if-no-files-found: error\n", "")
                    + self.workflow[upload.end():],
                    1,
                )

    def test_validation_must_use_the_package_build_directory(self):
        validators = list(self.validator_step.finditer(self.workflow))
        self.assertEqual(len(validators), 5)
        for validator in validators:
            with self.subTest(offset=validator.start()):
                self.check_fixture(
                    self.workflow[:validator.start()]
                    + validator.group().replace(".py build\n", ".py wrong-build\n")
                    + self.workflow[validator.end():],
                    1,
                )

    def test_matrix_rejects_missing_or_added_profiles(self):
        profile = "          - os: ubuntu-latest\n            compiler: gcc\n            build_type: Debug\n"
        self.assertEqual(self.workflow.count(profile), 1)
        self.check_fixture(self.workflow.replace(profile, ""), 1)
        self.check_fixture(self.workflow.replace(profile, profile + profile), 1)


if __name__ == "__main__":
    unittest.main()
