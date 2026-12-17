# SPDX-License-Identifier: MPL-2.0
"""Focused synthetic tests for the offline native artifact metadata utility."""

from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[2] / ".github/scripts/reconcile_native_artifacts.py"
SPEC = importlib.util.spec_from_file_location("reconcile_native_artifacts", SCRIPT)
reconciler = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reconciler)

RUN_ID = 47566926505
REPOSITORY_ID = 710002
REPOSITORY_NAME = "synthetic-owner/synthetic-repo"
CANDIDATE = "1" * 40
VERIFIED_AT = "2026-12-06T12:00:00Z"
EXPIRY = "2026-12-14T12:00:00Z"
NAMES = (
    "binary-replacement-ubuntu-latest",
    "binary-replacement-windows-latest",
)
SYNTHETIC_URL = "https://private.example.invalid/evidence?token=synthetic-secret"


class ReconciliationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.run_path = self.root / "run.json"
        self.listing_path = self.root / "artifacts.json"
        self.run = {
            "id": RUN_ID, "run_attempt": 1, "head_sha": CANDIDATE,
            "status": "completed", "conclusion": "success",
            "repository": {"id": REPOSITORY_ID, "full_name": REPOSITORY_NAME},
            "head_repository": {"id": REPOSITORY_ID, "full_name": REPOSITORY_NAME},
            "artifacts_url": SYNTHETIC_URL,
        }
        self.artifacts = [
            {
                "id": 810000 + index,
                "name": name,
                "size_in_bytes": 512 + index,
                "digest": "sha256:" + "aB" * 32,
                "expired": False,
                "expires_at": EXPIRY,
                "archive_download_url": SYNTHETIC_URL,
                "workflow_run": {
                    "id": RUN_ID,
                    "repository_id": REPOSITORY_ID,
                    "head_repository_id": REPOSITORY_ID,
                    "head_sha": CANDIDATE,
                },
            }
            for index, name in enumerate(NAMES)
        ]
        self.listing = {"pages": [self.page(1, None, self.artifacts)]}
        self.options = {
            "--repository-id": str(REPOSITORY_ID), "--repository-name": REPOSITORY_NAME,
            "--run-id": str(RUN_ID), "--candidate-sha": CANDIDATE, "--run-attempt": "1",
            "--verified-at": VERIFIED_AT, "--workflow-run-json": str(self.run_path),
            "--artifact-list-json": str(self.listing_path),
        }
        self.write_fixtures()

    def page(self, number, next_page, artifacts):
        return {
            "page": number, "next_page": next_page,
            "body": {"total_count": len(self.artifacts), "artifacts": artifacts},
        }

    def write_fixtures(self):
        self.run_path.write_text(json.dumps(self.run), encoding="utf-8")
        self.listing_path.write_text(json.dumps(self.listing), encoding="utf-8")

    def arguments(self):
        return [part for option in self.options.items() for part in option]

    def reconcile(self):
        output = io.StringIO()
        with redirect_stdout(output):
            code = reconciler.main(self.arguments())
        return code, json.loads(output.getvalue())

    def assert_rejected(self, reason):
        code, report = self.reconcile()
        self.assertEqual(code, 1)
        self.assertEqual(report, {
            "schema_version": 1, "scope": "supplied_metadata_only",
            "status": "FAIL", "reason": reason, "artifacts": [], "warnings": [],
        })

    def test_valid_complete_inventory(self):
        self.assertEqual(self.reconcile(), (0, {
            "schema_version": 1, "scope": "supplied_metadata_only",
            "status": "PASS", "reason": None, "warnings": [],
            "artifacts": [{"name": name, "expires_at": EXPIRY} for name in NAMES],
        }))

    def test_complete_multiple_pages_have_stable_output_order(self):
        expected = self.reconcile()
        self.listing["pages"] = [
            self.page(1, 2, self.artifacts[1:]),
            self.page(2, None, self.artifacts[:1]),
        ]
        self.write_fixtures()
        self.assertEqual(self.reconcile(), expected)

    def test_optional_repository_name(self):
        self.options.pop("--repository-name")
        self.assertEqual(self.reconcile()[0], 0)
        for field in ("repository", "head_repository"):
            del self.run[field]["full_name"]
        self.write_fixtures()
        self.assertEqual(self.reconcile()[0], 0)
        self.options["--repository-name"] = REPOSITORY_NAME
        self.assert_rejected("repository_name_mismatch")

    def test_warning_at_and_below_seven_days(self):
        self.artifacts[0]["expires_at"] = "2026-12-13T12:00:00.000001Z"
        for expiry in ("2026-12-13T12:00:00+00:00", "2026-12-06T12:00:00.000001Z"):
            with self.subTest(expiry=expiry):
                self.artifacts[1]["expires_at"] = expiry
                self.write_fixtures()
                code, report = self.reconcile()
                self.assertEqual(code, 0)
                self.assertEqual(report["artifacts"][1]["expires_at"], expiry.replace("+00:00", "Z"))
                self.assertEqual(report["warnings"], [
                    {"name": NAMES[1], "code": "expires_within_seven_days"}
                ])

    def test_missing_artifact_even_with_matching_total(self):
        for artifact in self.artifacts:
            with self.subTest(remaining=artifact["name"]):
                self.listing["pages"] = [self.page(1, None, [artifact])]
                self.listing["pages"][0]["body"]["total_count"] = 1
                self.write_fixtures()
                self.assert_rejected("missing_artifact")

    def test_duplicate_artifact_name(self):
        self.artifacts[1]["name"] = NAMES[0]
        self.write_fixtures()
        self.assert_rejected("duplicate_artifact_name")

    def test_duplicate_artifact_id(self):
        self.artifacts[1]["id"] = self.artifacts[0]["id"]
        self.write_fixtures()
        self.assert_rejected("duplicate_artifact_id")

    def test_unexpected_additional_artifact(self):
        self.artifacts.append(dict(self.artifacts[0], name=SYNTHETIC_URL))
        self.listing["pages"][0]["body"]["total_count"] = len(self.artifacts)
        self.write_fixtures()
        self.assert_rejected("unexpected_artifact")

    def test_invalid_artifact_ids_and_sizes(self):
        for field, reason in (("id", "invalid_artifact_id"), ("size_in_bytes", "invalid_artifact_size")):
            original = self.artifacts[0][field]
            for value in (True, False, 0, -1, 1.0, "1", None):
                with self.subTest(field=field, value=value):
                    self.artifacts[0][field] = value
                    self.write_fixtures()
                    self.assert_rejected(reason)
            self.artifacts[0][field] = original

    def test_invalid_digest(self):
        for value in (None, [], "a" * 64, "sha256:" + "a" * 63,
                      "sha256:" + "g" * 64, "sha256:" + "a" * 64 + "\n"):
            with self.subTest(value=value):
                self.artifacts[0]["digest"] = value
                self.write_fixtures()
                self.assert_rejected("invalid_artifact_digest")

    def test_wrong_run_id_or_revision(self):
        for field, value in (("id", RUN_ID + 1), ("id", True), ("id", str(RUN_ID)),
                             ("head_sha", "2" * 40), ("head_sha", None)):
            with self.subTest(field=field, value=value):
                original = self.run[field]
                self.run[field] = value
                self.write_fixtures()
                self.assert_rejected("workflow_run_mismatch")
                self.run[field] = original

    def test_wrong_repository_object_or_id(self):
        for field in ("repository", "head_repository"):
            original = self.run[field]
            for value in (None, [], {"id": REPOSITORY_ID + 1}, {"id": True}):
                with self.subTest(field=field, value=value):
                    self.run[field] = value
                    self.write_fixtures()
                    self.assert_rejected("repository_mismatch")
            self.run[field] = original

    def test_inconsistent_repository_name(self):
        cases = (("repository", SYNTHETIC_URL), ("head_repository", "other/project"))
        for field, name in cases:
            with self.subTest(field=field):
                self.run[field]["full_name"] = name
                self.write_fixtures()
                self.assert_rejected("repository_name_mismatch")
                self.run[field]["full_name"] = REPOSITORY_NAME
        self.options["--repository-name"] = "other/project"
        self.write_fixtures()
        self.assert_rejected("repository_name_mismatch")

    def test_wrong_artifact_associations(self):
        original = self.artifacts[0]["workflow_run"]
        for field, values in (
            ("id", (RUN_ID + 1, True)),
            ("repository_id", (REPOSITORY_ID + 1, True)),
            ("head_repository_id", (REPOSITORY_ID + 1, True)),
            ("head_sha", ("2" * 40, None)),
            ("run_attempt", (2, True)),
        ):
            for value in values:
                with self.subTest(field=field, value=value):
                    self.artifacts[0]["workflow_run"] = dict(original, **{field: value})
                    self.write_fixtures()
                    self.assert_rejected("artifact_run_mismatch")
        del self.artifacts[0]["workflow_run"]
        self.write_fixtures()
        self.assert_rejected("artifact_run_mismatch")

    def test_run_must_be_completed_successfully(self):
        for field, value in (("status", "in_progress"), ("conclusion", "failure"), ("conclusion", None)):
            with self.subTest(field=field, value=value):
                original = self.run[field]
                self.run[field] = value
                self.write_fixtures()
                self.assert_rejected("workflow_run_not_successful")
                self.run[field] = original

    def test_attempt_must_match_and_later_attempt_is_unknown(self):
        for attempt in (True, "1", 0, 2, None):
            with self.subTest(attempt=attempt):
                self.run["run_attempt"] = attempt
                self.write_fixtures()
                self.assert_rejected("workflow_attempt_mismatch")
        self.run["run_attempt"] = 2
        self.options["--run-attempt"] = "2"
        self.write_fixtures()
        self.assertEqual(self.reconcile(), (2, {
            "schema_version": 1, "scope": "supplied_metadata_only",
            "status": "UNKNOWN", "reason": "ambiguous_artifact_attempt",
            "artifacts": [], "warnings": [],
        }))

    def test_expired_flag_is_a_strict_boolean(self):
        for value, reason in ((True, "expired_artifact"), (0, "invalid_expired_flag"),
                              ("false", "invalid_expired_flag"), (None, "invalid_expired_flag")):
            with self.subTest(value=value):
                self.artifacts[0]["expired"] = value
                self.write_fixtures()
                self.assert_rejected(reason)
        del self.artifacts[0]["expired"]
        self.write_fixtures()
        self.assert_rejected("invalid_expired_flag")

    def test_expiration_must_be_strictly_later_than_verification(self):
        for expires in (VERIFIED_AT, "2026-12-06T11:59:59.999999Z"):
            with self.subTest(expires=expires):
                self.artifacts[0]["expires_at"] = expires
                self.write_fixtures()
                self.assert_rejected("expired_artifact")

    def test_valid_utc_clock_boundaries(self):
        for clock in ("00:00:00Z", "23:59:59.999999+00:00"):
            with self.subTest(clock=clock):
                self.options["--verified-at"] = "2026-12-06T" + clock
                expiry = "2026-12-15T" + clock
                self.artifacts[0]["expires_at"] = expiry
                self.write_fixtures()
                code, report = self.reconcile()
                self.assertEqual(code, 0)
                self.assertEqual(report["artifacts"][0]["expires_at"], expiry.replace("+00:00", "Z"))

    def test_invalid_or_missing_expiry_timestamp(self):
        for timestamp in (None, True, "2026-02-30T12:00:00Z", "2026-12-15T12:00:00",
                          "2026-12-15T12:00:00+01:00", "2026-12-15T12:00:00-00:00",
                          "2026-12-15", "2026-12-15T24:00:00Z", "2026-12-15T24:00:00.000000+00:00",
                          "2026-12-15T23:60:00Z", "2026-12-15T23:59:60Z",
                          "2026-12-15T23:59:59.1234567Z"):
            with self.subTest(timestamp=timestamp):
                self.artifacts[0]["expires_at"] = timestamp
                self.write_fixtures()
                self.assert_rejected("invalid_expiry_timestamp")
        del self.artifacts[0]["expires_at"]
        self.write_fixtures()
        self.assert_rejected("invalid_expiry_timestamp")

    def test_invalid_or_missing_verification_timestamp(self):
        for timestamp in ("", "now", "2026-12-06T12:00:00", "2026-12-06T12:00:00+00:01",
                          "2026-13-06T12:00:00Z", "2026-12-06T24:00:00Z",
                          "2026-12-06T24:00:00.000000+00:00", "2026-12-06T23:60:00Z",
                          "2026-12-06T23:59:60Z", "2026-12-06T23:59:59.1234567Z"):
            with self.subTest(timestamp=timestamp):
                self.options["--verified-at"] = timestamp
                self.assert_rejected("invalid_verification_timestamp")
        del self.options["--verified-at"]
        self.assert_rejected("invalid_arguments")

    def test_incomplete_or_unproven_pagination(self):
        first_page = self.page(1, None, self.artifacts)
        without_next = {key: value for key, value in first_page.items() if key != "next_page"}
        cases = (
            first_page["body"], {"pages": []}, {"pages": None},
            {"pages": [without_next]}, {"pages": [dict(first_page, next_page=2)]},
            {"pages": [dict(first_page, next_page=False)]},
            {"pages": [dict(first_page, page=2)]}, {"pages": [dict(first_page, page=True)]},
            {"pages": [first_page, self.page(2, None, self.artifacts[1:])]},
            {"pages": [self.page(1, 3, self.artifacts[:1]), self.page(3, None, self.artifacts[1:])]},
            {"pages": [self.page(1, 2, []), self.page(2, None, self.artifacts)]},
        )
        for listing in cases:
            with self.subTest(listing=listing):
                self.listing = listing
                self.write_fixtures()
                self.assert_rejected("incomplete_pagination")

    def test_total_count_must_match_inventory_and_other_pages(self):
        body = self.listing["pages"][0]["body"]
        for count in (1, 3, 2.0, "2", True, -1, None):
            with self.subTest(count=count):
                body["total_count"] = count
                self.write_fixtures()
                self.assert_rejected("artifact_count_mismatch")
        self.listing["pages"] = [
            self.page(1, 2, self.artifacts[:1]), self.page(2, None, self.artifacts[1:]),
        ]
        self.listing["pages"][1]["body"]["total_count"] = 1
        self.write_fixtures()
        self.assert_rejected("artifact_count_mismatch")

    def test_invalid_json_and_duplicate_keys_in_both_files(self):
        for path in (self.run_path, self.listing_path):
            for data, reason in (
                (b"", "invalid_json"), (b"{", "invalid_json"), (b"{}{}", "invalid_json"),
                (b'{"value":"\xff"}', "invalid_json"), (b'{"value":NaN}', "invalid_json"),
                (b'{"x":1,"x":2}', "duplicate_json_key"),
                (b'{"nested":[{"x":1,"\\u0078":2}]}', "duplicate_json_key"),
            ):
                with self.subTest(path=path.name, data=data):
                    path.write_bytes(data)
                    self.assert_rejected(reason)
            self.write_fixtures()

    def test_invalid_json_shapes(self):
        self.run_path.write_text("[]", encoding="utf-8")
        self.assert_rejected("invalid_workflow_run")
        body = self.listing["pages"][0]["body"]
        body["artifacts"] = {}
        self.write_fixtures()
        self.assert_rejected("invalid_artifact_listing")
        body["artifacts"] = [None] * len(NAMES)
        self.write_fixtures()
        self.assert_rejected("invalid_artifact")

    def test_missing_and_inaccessible_inputs(self):
        for path in (self.run_path, self.listing_path):
            with self.subTest(path=path.name):
                path.unlink()
                self.assert_rejected("evidence_inaccessible")
                path.mkdir()
                self.assert_rejected("evidence_inaccessible")
                path.rmdir()
                self.write_fixtures()
        with patch.object(reconciler, "open", side_effect=PermissionError(SYNTHETIC_URL), create=True):
            self.assert_rejected("evidence_inaccessible")

    def test_bounded_evidence_reads(self):
        for path in (self.run_path, self.listing_path):
            with self.subTest(path=path.name):
                data = path.read_bytes()
                path.write_bytes(data.ljust(reconciler.MAX_JSON_BYTES))
                self.assertEqual(self.reconcile()[0], 0)
                with path.open("ab") as stream:
                    stream.write(b" ")
                self.assert_rejected("evidence_too_large")
                self.write_fixtures()

    def cli(self, *extra):
        return subprocess.run(
            [sys.executable, str(SCRIPT), *self.arguments(), *extra],
            capture_output=True, text=True, timeout=10,
        )

    def test_cli_exit_codes_stability_and_sanitization(self):
        self.artifacts[0]["expires_at"] = "2026-12-13T12:00:00Z"
        self.write_fixtures()
        accepted = self.cli()
        self.assertEqual(accepted.returncode, 0)
        self.assertEqual(accepted.stdout, self.cli().stdout)
        self.assertEqual(json.loads(accepted.stdout), {
            "schema_version": 1, "scope": "supplied_metadata_only",
            "status": "PASS", "reason": None,
            "artifacts": [
                {"name": NAMES[0], "expires_at": "2026-12-13T12:00:00Z"},
                {"name": NAMES[1], "expires_at": EXPIRY},
            ],
            "warnings": [{"name": NAMES[0], "code": "expires_within_seven_days"}],
        })
        self.run["run_attempt"] = 2
        self.options["--run-attempt"] = "2"
        self.write_fixtures()
        unknown = self.cli()
        self.assertEqual(unknown.returncode, 2)
        self.assertEqual(json.loads(unknown.stdout)["status"], "UNKNOWN")
        self.assertEqual(json.loads(unknown.stdout)["artifacts"], [])
        rejected = self.cli(SYNTHETIC_URL)
        self.assertEqual(rejected.returncode, 1)
        self.assertEqual(json.loads(rejected.stdout)["reason"], "invalid_arguments")
        for result in (accepted, unknown, rejected):
            self.assertEqual(result.stderr, "")
            self.assertNotIn("synthetic-secret", result.stdout)
            self.assertNotIn("https://", result.stdout)
        help_result = self.cli("--help")
        self.assertEqual(help_result.returncode, 2)
        self.assertIn("--workflow-run-json", help_result.stdout)

    def test_cli_requires_explicit_arguments(self):
        for option in tuple(self.options):
            if option == "--repository-name":
                continue
            with self.subTest(option=option):
                original = self.options.pop(option)
                self.assert_rejected("invalid_arguments")
                self.options[option] = original
        for option, value, reason in (
            ("--repository-id", "true", "invalid_arguments"),
            ("--run-id", "0", "invalid_arguments"),
            ("--run-attempt", "-1", "invalid_arguments"),
            ("--candidate-sha", "a" * 39, "invalid_candidate_sha"),
            ("--repository-name", SYNTHETIC_URL, "invalid_repository_name"),
        ):
            with self.subTest(option=option):
                original = self.options[option]
                self.options[option] = value
                self.assert_rejected(reason)
                self.options[option] = original


if __name__ == "__main__":
    unittest.main()
