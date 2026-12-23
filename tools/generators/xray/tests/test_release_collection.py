import json
import os
from pathlib import Path
from unittest.mock import patch
import subprocess
from tempfile import TemporaryDirectory
import unittest

from release_collection import collect_release
from validate_release import main, validate
from preview import review_report
from pst_generator.collection import CollectionError


class ReleaseCollectionTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        self.repo = root / "pn-b2b-client"
        self.qe = root / "qe_suit"
        for repo in (self.repo, self.qe):
            repo.mkdir()
            self.git(repo, "init", "-b", "develop")
            self.git(repo, "config", "user.name", "Xray test")
            self.git(repo, "config", "user.email", "xray@example.invalid")
        config = self.repo / "tools/generators/pst/config.yaml"
        config.parent.mkdir(parents=True)
        config.write_text("input:\n  id_pattern: '\\[([^\\]]+)\\]'\n", encoding="utf-8")
        release = self.repo / "releases/product/1.yaml"
        release.parent.mkdir(parents=True)
        release.write_text("release:\n  status: in-progress\n  work-items:\n"
                           "    - qa_epic: QA-123\n      branch: feature/local\n"
                           "    - qa_epic: QA-123\n      repo: qe_suit\n"
                           "      branch: feature/remote\n", encoding="utf-8")
        self.commit(self.repo, "release")
        (self.qe / "README.md").write_text("source repository\n", encoding="utf-8")
        self.commit(self.qe, "initial")
        self.add_feature(self.repo, "feature/local", "local.feature", "LOCAL_1", "locale")
        self.add_feature(self.qe, "feature/remote", "remote.feature", "REMOTE_1", "remoto")

    def git(self, repo, *args):
        return subprocess.run(["git", "-C", str(repo), *args], check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, repo, message):
        self.git(repo, "add", ".")
        self.git(repo, "commit", "-m", message)

    def add_feature(self, repo, branch, path, scenario_id, text):
        self.git(repo, "checkout", "-b", branch)
        (repo / path).write_text(
            f"Feature: {text}\n  @manual @work-item:QA-123\n"
            f"  Scenario: [{scenario_id}] Verificare {text}\n"
            f"    Given un dato {text}\n    When eseguo {text}\n"
            f"    Then ottengo {text}\n", encoding="utf-8")
        self.commit(repo, f"add {text}")
        self.git(repo, "checkout", "develop")

    def test_manual_secondary_contribution_skips_only_unchanged_legacy_case(self):
        manifest = self.repo / "releases/product/1.yaml"
        manifest.write_text(manifest.read_text() +
                            "    - qa_epic: QA-456\n      branch: feature/other\n")
        path = self.repo / "shared.feature"
        legacy = ("Feature: Shared\n  @manual @work-item:QA-123\n"
                  "  Scenario: Legacy\n    Then ok\n")
        path.write_text(legacy)
        self.commit(self.repo, "legacy without ID")
        self.git(self.repo, "checkout", "feature/local")
        self.git(self.repo, "merge", "--no-edit", "develop")
        path.write_text(legacy.replace("Legacy", "[FIXED] Legacy"))
        self.commit(self.repo, "fix manual case")
        self.git(self.repo, "checkout", "-b", "feature/other", "develop")
        extra = "  @manual @work-item:QA-123\n  Scenario: [NEW] Additional\n    Then ok\n"
        path.write_text(legacy + extra)
        self.commit(self.repo, "new manual contribution")
        result = collect_release(self.repo)
        tests = result["test_sets"][0]["tests"]
        self.assertEqual([(test["scenario_id"], test["source"]["branch"]) for test in tests],
                         [("FIXED", "feature/local"), ("LOCAL_1", "feature/local"),
                          ("NEW", "feature/other"), ("REMOTE_1", "feature/remote")])
        self.assertEqual(result["test_sets"][1]["tests"], [])
        path.write_text(legacy + extra.replace("[NEW] ", ""))
        self.commit(self.repo, "invalid new manual case")
        with self.assertRaisesRegex(CollectionError, "ID in brackets: Additional"):
            collect_release(self.repo, "QA-123")

    def test_missing_manual_tag_is_reported_on_own_branch_only(self):
        manifest = self.repo / "releases/product/1.yaml"
        manifest.write_text(manifest.read_text() + "    - qa_epic: QA-456\n      branch: feature/other\n")
        self.git(self.repo, "checkout", "-b", "feature/other")
        (self.repo / "bad.feature").write_text("Feature: F\n @manual\n Scenario: [BAD] Missing\n  Then ok\n")
        self.commit(self.repo, "missing tag")
        with self.assertRaisesRegex(CollectionError, "needs @work-item"):
            collect_release(self.repo, "QA-456")
        group, = collect_release(self.repo, "QA-123")["test_sets"]
        self.assertEqual(len(group["tests"]), 2)
        self.assertEqual(group["unassigned"], ["[BAD] Missing"])

    def test_invalid_manual_syntax_on_shared_primary_branch(self):
        manifest = self.repo / "releases/product/1.yaml"
        manifest.write_text(manifest.read_text() + "    - qa_epic: QA-456\n      branch: feature/local\n")
        self.git(self.repo, "checkout", "feature/local")
        (self.repo / "bad.feature").write_text("Feature: F\n @manual @work-item:QA-456\n Given broken\n")
        self.commit(self.repo, "malformed manual file on shared branch")
        with self.assertRaisesRegex(CollectionError, "Invalid manual feature"):
            collect_release(self.repo, "QA-456")
        group, = collect_release(self.repo, "QA-123")["test_sets"]
        self.assertEqual(len(group["tests"]), 2)
        self.assertEqual(group["unassigned"], ["bad.feature"])

    def test_invalid_manual_syntax_on_another_branch_protects_deletions(self):
        manifest = self.repo / "releases/product/1.yaml"
        manifest.write_text(manifest.read_text() + "    - qa_epic: QA-456\n      branch: feature/other\n")
        self.git(self.repo, "checkout", "-b", "feature/other")
        (self.repo / "bad.feature").write_text("Feature: F\n @manual @work-item:QA-456\n Given broken\n")
        self.commit(self.repo, "invalid syntax")
        with self.assertRaisesRegex(CollectionError, "Invalid manual feature"):
            collect_release(self.repo, "QA-456")
        group, = collect_release(self.repo, "QA-123")["test_sets"]
        self.assertEqual(len(group["tests"]), 2)
        self.assertEqual(group["unassigned"], ["bad.feature"])

    def test_trace_findings_exclude_manual_only_and_preserve_pst_error(self):
        directory = self.repo.parent
        source = directory / "pst.json"
        outputs = directory / "outputs"
        row = dict(reason="missing", manual=False, repository="qe_suit", branch="feature/one",
                   path="login.feature", scenario="[A] login")
        trace = {"QA-1": [row], "QA-2": [dict(row, manual=True)], "QA-3": [row]}
        source.write_text(json.dumps({"snapshot": "same", "issues": {"QA-3": "duplicate"}, "trace": trace}))
        with (
            patch("issues.warn") as warning,
            patch.dict(os.environ, {"PST_VALIDATION_FILE": str(source), "PST_OUTPUT_DIR": str(directory),
                                    "GITHUB_RUN_ID": "42", "GITHUB_OUTPUT": str(outputs)}),
            patch("validate_release.active_source_specs", return_value=dict.fromkeys(trace, [])),
            patch("validate_release.resolve_pr_revisions", return_value={}),
            patch("validate_release.revision_fingerprint", return_value="same"),
            patch("validate_release.collect_release", return_value={"test_sets": []}),
        ):
            self.assertEqual(validate(self.repo, use_pr_sources=True), 0)
            report = json.loads((directory / 'generation-issues.json').read_text())
            self.assertIn("validated_epics=QA-1\n", outputs.read_text())
            self.assertTrue(any("QA-1 · @work-item mancante" in call.args[0]
                                for call in warning.call_args_list))
            self.assertEqual(report["QA-1"]["trace"], [row])
            self.assertEqual(report["QA-2"]["stage"], "Validazione Xray")
            self.assertEqual(report["QA-3"]["stage"], "PST")
            self.assertEqual(report["QA-3"]["trace"], [row])

    def test_cached_manual_collection_is_identical(self):
        from pst_generator.run_cache import phase
        from preview import Parser
        original = collect_release(self.repo)
        with phase("manual"), patch("preview.Parser", wraps=Parser) as parser:
            self.assertEqual(collect_release(self.repo), original)
            self.assertEqual(parser.call_count, 2)
            self.assertEqual(collect_release(self.repo), original)
            self.assertEqual(parser.call_count, 2)
        self.assertEqual(len(original["test_sets"][0]["tests"]), 2)

    def test_partial_validation_pins_only_valid_epics_and_clears_fixed_issues(self):
        from pst_generator.collection import ContentError
        directory = self.repo.parent
        source = directory / "pst.json"
        report = directory / "generation-issues.json"
        outputs = directory / "outputs"
        source.write_text(json.dumps({"snapshot": "same", "issues": {"QA-1": "duplicate"}}))
        good = {"test_sets": [{"tests": []}]}
        with (
            patch("issues.warn") as warning,
            patch.dict(os.environ, {"PST_VALIDATION_FILE": str(source), "PST_OUTPUT_DIR": str(directory),
                                    "GITHUB_RUN_ID": "42", "GITHUB_OUTPUT": str(outputs)}),
            patch("validate_release.active_source_specs", return_value={"QA-1": [], "QA-2": [], "QA-3": []}),
            patch("validate_release.resolve_pr_revisions", return_value={}),
            patch("validate_release.revision_fingerprint", return_value="same"),
            patch("validate_release.collect_release", side_effect=[ContentError("bad tag"), good]) as collect,
        ):
            self.assertEqual(validate(self.repo, use_pr_sources=True), 0)
            self.assertEqual(set(json.loads(report.read_text())), {"QA-1", "QA-2"})
            self.assertEqual(warning.call_count, 2)
            self.assertIn("validated_epics=QA-3\n", outputs.read_text())
            source.write_text(json.dumps({"snapshot": "same", "issues": {}}))
            collect.side_effect = CollectionError("git failed")
            with self.assertRaisesRegex(CollectionError, "git failed"):
                validate(self.repo, use_pr_sources=True)
            self.assertEqual(len(json.loads(report.read_text())), 2)
            collect.side_effect = [good] * 3
            self.assertEqual(validate(self.repo, use_pr_sources=True), 0)
            self.assertEqual(json.loads(report.read_text()), {})

    def test_tag_removal_preserves_scenario_identity(self):
        self.git(self.repo, "checkout", "feature/local")
        path = self.repo / "local.feature"
        path.write_text(path.read_text().replace("@manual ", ""))
        self.commit(self.repo, "automate local test")
        group, = collect_release(self.repo, "QA-123", {"qe_suit": self.qe})["test_sets"]
        self.assertEqual(group["non_manual_ids"], ["LOCAL_1"])
        self.assertEqual([test["scenario_id"] for test in group["tests"]], ["REMOTE_1"])

    def test_collects_one_epic_set_from_two_repositories(self):
        result = collect_release(self.repo, "QA-123", {"qe_suit": self.qe})
        self.assertEqual(len(result["test_sets"]), 1)
        test_set = result["test_sets"][0]
        self.assertEqual(test_set["labels"], ["QA-123"])
        self.assertEqual([test["scenario_id"] for test in test_set["tests"]],
                         ["LOCAL_1", "REMOTE_1"])
        self.assertEqual({test["source"]["repository"] for test in test_set["tests"]},
                         {"pn-b2b-client", "qe_suit"})
        self.assertEqual({test["source"]["path"] for test in test_set["tests"]},
                         {"local.feature", "remote.feature"})
        report, matches = review_report(result)
        self.assertTrue(matches)
        self.assertIn("Source: qe_suit · remote.feature ·", report)
        self.assertIn("**Expected Result**", report)

    def test_draft_is_per_scenario_in_one_feature(self):
        branch = "feature/local"
        self.git(self.repo, "checkout", branch)
        path = self.repo / "local.feature"
        path.write_text(path.read_text() + "  @manual @work-item:QA-123\n"
                        "  Scenario: [LOCAL_2] Other\n    Then unchanged\n")
        self.commit(self.repo, "two scenarios")
        self.git(self.repo, "branch", "-f", "develop", "HEAD")
        path.write_text(path.read_text().replace("ottengo locale", "ottengo diverso"))
        self.commit(self.repo, "one changed result")
        group, = collect_release(self.repo, "QA-123", source_specs={"QA-123": [("", branch)]},
                                 commits={("", branch): self.git(self.repo, "rev-parse", branch)})["test_sets"]
        self.assertEqual([(t["scenario_id"], t["draft"]) for t in group["tests"]],
                         [("LOCAL_1", True), ("LOCAL_2", False)])

    def test_collects_pinned_commit_even_after_branch_moves(self):
        branch = "feature/local"
        commit = self.git(self.repo, "rev-parse", branch)
        self.git(self.repo, "checkout", branch)
        feature = self.repo / "local.feature"
        feature.write_text(feature.read_text().replace("LOCAL_1", "LOCAL_2"), encoding="utf-8")
        self.commit(self.repo, "replace manual scenario")

        result = collect_release(self.repo, "QA-123", source_specs={"QA-123": [("", branch)]},
                                 commits={("", branch): commit})
        test, = result["test_sets"][0]["tests"]
        self.assertEqual(test["scenario_id"], "LOCAL_1")
        self.assertEqual(test["source"]["commit"], commit)
        self.assertEqual(test["source"]["branch"], branch)

    def test_retains_both_sources_for_an_identical_scenario(self):
        self.git(self.qe, "checkout", "feature/remote")
        content = self.git(self.repo, "show", "feature/local:local.feature")
        (self.qe / "duplicate.feature").write_text(content + "\n", encoding="utf-8")
        self.commit(self.qe, "duplicate the manual case")

        result = collect_release(self.repo, "QA-123", {"qe_suit": self.qe})
        tests = result["test_sets"][0]["tests"]
        self.assertEqual([test["scenario_id"] for test in tests], ["LOCAL_1", "REMOTE_1"])
        self.assertEqual({(source["repository"], source["branch"]) for source in tests[0]["sources"]},
                         {("pn-b2b-client", "feature/local"), ("qe_suit", "feature/remote")})

    def test_cross_repository_conflict_stops_complete_set(self):
        self.git(self.qe, "checkout", "feature/remote")
        self.add_feature_content_with_id("LOCAL_1")
        with self.assertRaisesRegex(CollectionError, "divergent scenario versions"):
            collect_release(self.repo, "QA-123", {"qe_suit": self.qe})

    def test_rejects_manual_without_id_before_pst_omits_it(self):
        self.git(self.qe, "checkout", "feature/remote")
        path = self.qe / "remote.feature"
        path.write_text(path.read_text(encoding="utf-8").replace("[REMOTE_1] ", ""),
                        encoding="utf-8")
        self.commit(self.qe, "remove manual ID")
        with self.assertRaisesRegex(CollectionError, "ID in brackets"):
            collect_release(self.repo, "QA-123", {"qe_suit": self.qe})

    def test_rejects_manual_without_work_item_before_pst_omits_it(self):
        self.git(self.qe, "checkout", "feature/remote")
        path = self.qe / "remote.feature"
        path.write_text(path.read_text(encoding="utf-8").replace(" @work-item:QA-123", ""),
                        encoding="utf-8")
        self.commit(self.qe, "remove manual Epic")
        with self.assertRaisesRegex(CollectionError, "needs @work-item"):
            collect_release(self.repo, "QA-123", {"qe_suit": self.qe})

    def test_validates_trigger_without_writing_markdown_and_rejects_stale_run(self):
        sha = self.git(self.qe, "rev-parse", "refs/heads/feature/remote")
        summary = self.repo.parent / "summary"
        before = set(self.repo.parent.rglob("*.md"))
        with patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}):
            self.assertEqual(validate(self.repo, "qe_suit", "feature/remote", sha), 0)
            self.assertIn("Test manuali: 2", summary.read_text())
            with self.assertRaisesRegex(CollectionError, "moved"):
                validate(self.repo, "qe_suit", "feature/remote", "0" * 40)
        self.assertEqual(set(self.repo.parent.rglob("*.md")), before)

    def test_pr_head_change_reports_failure_without_validated_snapshot(self):
        summary = self.repo.parent / "summary"
        output = self.repo.parent / "outputs"
        error = "pn-b2b-client/feature/local: PR head changed during checkout; retry"
        with (
            patch("sys.argv", ["validate_release.py", "--repo", str(self.repo), "--resolve-pr-sources"]),
            patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": str(output)}),
            patch("validate_release.resolve_pr_revisions", side_effect=ValueError(error)),
        ):
            self.assertEqual(main(), 1)
        report = summary.read_text(encoding="utf-8")
        self.assertIn("## Validazione Xray", report)
        self.assertIn("Validazione interrotta", report)
        self.assertIn(error, report)
        self.assertFalse(output.exists())

    def test_validated_snapshot_only_on_success_and_errors_in_summary(self):
        summary = self.repo.parent / "summary"
        output = self.repo.parent / "outputs"
        resolved = {(name, branch): (branch, self.git(repo, "rev-parse", branch), True)
                    for name, branch, repo in [("", "feature/local", self.repo),
                                               ("qe_suit", "feature/remote", self.qe)]}
        with (
            patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary), "GITHUB_OUTPUT": str(output)}),
            patch("validate_release.resolve_pr_revisions", return_value=resolved),
            patch("validate_release.revision_fingerprint", return_value="verified"),
        ):
            self.assertEqual(validate(self.repo, use_pr_sources=True), 0)
            self.assertEqual(output.read_text(), "validated_snapshot=verified\n")
            output.unlink()
            self.git(self.qe, "checkout", "feature/remote")
            self.add_feature_content_with_id("LOCAL_1")
            resolved["qe_suit", "feature/remote"] = ("feature/remote", self.git(self.qe, "rev-parse", "HEAD"), True)
            self.assertEqual(validate(self.repo, use_pr_sources=True), 1)
            self.assertFalse(output.exists())
            self.assertIn("QA-123:", summary.read_text())
            self.assertIn("divergent scenario versions", summary.read_text())

    def test_zero_manual_tests_produce_only_aggregate_counts(self):
        summary = self.repo.parent / "summary"
        with (
            patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": str(summary)}),
            patch("validate_release.collect_release", return_value={"test_sets": [{"tests": []}]}),
        ):
            self.assertEqual(validate(self.repo), 0)
        self.assertIn("Test manuali: 0", summary.read_text())
        self.assertNotIn("QA-123", summary.read_text())

    def add_feature_content_with_id(self, scenario_id):
        path = self.qe / "remote.feature"
        path.write_text(path.read_text(encoding="utf-8").replace("REMOTE_1", scenario_id),
                        encoding="utf-8")
        self.commit(self.qe, "conflicting ID")


if __name__ == "__main__":
    unittest.main()
