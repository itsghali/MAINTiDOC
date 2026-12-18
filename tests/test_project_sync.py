import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pytest

from scripts.project_sync.reconcile import (
    SyncError,
    _reference_ci_event,
    changes_to_apply,
    derive_sprint_statuses,
    validate_live_issues,
    validate_live_project,
)


ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = ROOT / "scripts/project_sync/mapping.json"


def write_fixture_state(root, approval, report):
    review_path = root / "data/phase6/s1/review.json"
    review_bytes = (ROOT / "data/phase6/s1/review.json").read_bytes()
    review_path.parent.mkdir(parents=True, exist_ok=True)
    review_path.write_bytes(review_bytes)
    approval_path = root / "data/phase6/s1/human-approval.json"
    approval_bytes = json.dumps(approval).encode("utf-8")
    approval_path.write_bytes(approval_bytes)
    report_path = root / "data/phase6/s1/regression-reference-20261127.xml"
    report_path.write_bytes(report)

    state = json.loads(
        (ROOT / "scripts/project_sync/state.json").read_text(encoding="utf-8")
    )
    state["p6_s1"].update(
        {
            "approval_sha256": hashlib.sha256(approval_bytes).hexdigest(),
            "human_acceptance": approval["human_acceptance"],
            "sprint_closure": approval["sprint_closure"],
            "progression_explicitly_authorized": approval["progression_explicitly_authorized"],
            "next_sprint": approval["next_sprint"],
            "review_sha256": hashlib.sha256(review_bytes).hexdigest(),
            "regression_sha256": hashlib.sha256(report).hexdigest(),
            "regression": {"tests": 611, "failures": 0, "errors": 0, "skipped": 0},
        }
    )
    state_path = root / "scripts/project_sync/state.json"
    state_path.parent.mkdir(parents=True, exist_ok=True)
    state_path.write_text(json.dumps(state), encoding="utf-8")


@pytest.mark.requires_local_assets(kind="phase6_s1")
class ProjectSyncTests(unittest.TestCase):
    def setUp(self):
        self.config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        self.closure_config = self.config.copy()
        self.config.pop("p6_s2_closure_path", None)
        self.transition_config = self.config.copy()
        self.config.pop("owner_transition_path", None)
        self.event = {}
        self.current_sha = "current-main-sha"
        self.live_statuses = {"P6-S1": "Awaiting Validation", "P6-S2": "Blocked"}

    def test_failed_reference_regression_stays_testing(self):
        proposals = derive_sprint_statuses(
            ROOT, self.config, self.event, self.current_sha, self.live_statuses
        )
        self.assertEqual(proposals[0]["proposed"], "Testing")
        self.assertIn("1 failures", proposals[0]["reason"])

    def test_stale_successful_ci_cannot_advance_sprint(self):
        event = {
            "name": "workflow_run",
            "workflow_run": {
                "name": "MAINTiDOC Regression",
                "head_branch": "main",
                "head_sha": "older-main-sha",
                "event": "push",
                "head_repository": {"full_name": "itsghali/MAINTiDOC"},
                "conclusion": "success",
                "html_url": "https://github.com/itsghali/MAINTiDOC/actions/runs/10",
            },
        }
        proposals = derive_sprint_statuses(
            ROOT, self.config, event, self.current_sha, self.live_statuses
        )
        self.assertEqual(proposals[0]["proposed"], "Testing")
        self.assertIn("stale", proposals[0]["reason"])

    def test_required_ci_failure_reports_run_url_and_stays_testing(self):
        config = dict(self.config, required_ci_workflows=["MAINTiDOC Regression"])
        event = {
            "name": "workflow_run",
            "workflow_run": {
                "name": "MAINTiDOC Regression",
                "head_branch": "main",
                "head_sha": self.current_sha,
                "event": "push",
                "head_repository": {"full_name": "itsghali/MAINTiDOC"},
                "conclusion": "failure",
                "html_url": "https://github.com/itsghali/MAINTiDOC/actions/runs/11",
            },
        }
        proposals = derive_sprint_statuses(
            ROOT, config, event, self.current_sha, self.live_statuses
        )
        self.assertEqual(proposals[0]["proposed"], "Testing")
        self.assertIn("actions/runs/11", proposals[0]["reason"])

    def test_reference_ci_supersedes_historical_failure_for_same_revision(self):
        run = {
            "name": "MAINTiDOC Reference Regression",
            "head_branch": "main",
            "head_sha": self.current_sha,
            "event": "push",
            "head_repository": {"full_name": "itsghali/MAINTiDOC"},
            "conclusion": "success",
            "html_url": "https://github.com/itsghali/MAINTiDOC/actions/runs/14",
        }
        with patch("scripts.project_sync.reconcile._gh_json", return_value={"workflow_runs": [run]}) as gh:
            event = _reference_ci_event(self.config, self.current_sha, "repo-read-token")
        gh.assert_called_once_with(
            "api",
            "repos/itsghali/MAINTiDOC/actions/workflows/reference-regression.yml/runs"
            f"?head_sha={self.current_sha}&branch=main&status=completed&per_page=1",
            token="repo-read-token",
        )
        proposals = derive_sprint_statuses(
            ROOT, self.config, event, self.current_sha, self.live_statuses
        )
        self.assertEqual(proposals[0]["proposed"], "Awaiting Validation")
        self.assertIn(run["html_url"], proposals[0]["reason"])
        self.assertEqual(proposals[1]["proposed"], "Blocked")

    def test_unapproved_progression_keeps_p6_s2_blocked(self):
        self.config["required_ci_workflows"] = ["MAINTiDOC Regression"]
        self.event = {
            "name": "workflow_run",
            "workflow_run": {
                "name": "MAINTiDOC Regression",
                "head_branch": "main",
                "head_sha": self.current_sha,
                "event": "push",
                "head_repository": {"full_name": "itsghali/MAINTiDOC"},
                "conclusion": "success",
                "html_url": "https://github.com/itsghali/MAINTiDOC/actions/runs/13",
            },
        }
        proposals = derive_sprint_statuses(
            ROOT, self.config, self.event, self.current_sha, self.live_statuses
        )
        self.assertEqual(proposals[1]["proposed"], "Blocked")

    def test_matching_board_status_is_a_no_op(self):
        self.assertEqual(changes_to_apply([{"current": "Blocked", "proposed": "Blocked"}]), [])

    def test_approved_transition_preserves_manual_closure_and_opens_s2(self):
        statuses = {"P6-S1": "Done", "P6-S2": "Blocked"}
        proposals = derive_sprint_statuses(ROOT, self.transition_config, {}, self.current_sha, statuses)
        self.assertTrue(proposals[0]["closure_approved"])
        self.assertEqual(proposals[0]["proposed"], "Done")
        self.assertEqual([row["sprint_id"] for row in changes_to_apply(proposals)], ["P6-S2"])
        self.assertEqual(proposals[1]["proposed"], "In Progress")

    def test_approved_transition_still_leaves_project_closure_manual(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state_path = root / self.config["state_path"]
            state_path.parent.mkdir(parents=True, exist_ok=True)
            state_path.write_bytes((ROOT / self.config["state_path"]).read_bytes())
            proposals = derive_sprint_statuses(
                root, self.transition_config, {}, self.current_sha,
                {"P6-S1": "Testing", "P6-S2": "Blocked"}, allow_snapshot_only=True,
            )
        self.assertEqual(changes_to_apply(proposals), [])

    def test_s2_closure_proposes_manual_done_even_if_board_is_stale(self):
        proposals = derive_sprint_statuses(
            ROOT, self.closure_config, {}, self.current_sha, self.live_statuses
        )
        self.assertEqual([row["proposed"] for row in proposals], ["Done", "Done"])
        self.assertTrue(all(row["closure_approved"] for row in proposals))
        self.assertEqual(changes_to_apply(proposals), [])

    def test_hosted_snapshot_accepts_s2_closure_without_raw_evidence(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state_path = root / self.closure_config["state_path"]
            state_path.parent.mkdir(parents=True)
            state_path.write_bytes((ROOT / self.closure_config["state_path"]).read_bytes())
            proposals = derive_sprint_statuses(
                root, self.closure_config, {}, self.current_sha, self.live_statuses,
                allow_snapshot_only=True,
            )
            self.assertEqual(proposals[1]["proposed"], "Done")
            self.assertTrue(proposals[1]["closure_approved"])
            approval_path = root / self.closure_config["p6_s2_closure_path"]
            approval_path.parent.mkdir(parents=True)
            approval_path.write_bytes((ROOT / self.closure_config["p6_s2_closure_path"]).read_bytes())
            with self.assertRaisesRegex(SyncError, "P6-S2 closure evidence is incomplete"):
                derive_sprint_statuses(
                    root, self.closure_config, {}, self.current_sha, self.live_statuses,
                    allow_snapshot_only=True,
                )

    def test_mismatched_s2_approval_hash_is_rejected(self):
        state = json.loads((ROOT / self.closure_config["state_path"]).read_text(encoding="utf-8"))
        state["p6_s2"]["closure"]["approval_sha256"] = "0" * 64
        with patch("scripts.project_sync.reconcile._load_sync_state", return_value=(state, "Local")):
            with self.assertRaisesRegex(SyncError, "P6-S2 closure evidence differs"):
                derive_sprint_statuses(ROOT, self.closure_config, {}, self.current_sha, self.live_statuses)

    def test_live_issue_closure_requires_matching_approval_scope(self):
        issues = [
            {"number": sprint["issue_number"], "title": sprint["title"],
             "state": "closed" if sprint["sprint_id"] == "P6-S1" else "open",
             "html_url": f"https://github.com/itsghali/MAINTiDOC/issues/{sprint['issue_number']}"}
            for sprint in self.config["sprints"]
        ]
        with patch("scripts.project_sync.reconcile._gh_json", side_effect=issues):
            with self.assertRaisesRegex(SyncError, "state mismatch"):
                validate_live_issues(self.config)
        with patch("scripts.project_sync.reconcile._gh_json", side_effect=issues):
            validate_live_issues(self.config, approved_closed_sprints={"P6-S1"})

    def test_missing_project_item_mapping_fails_closed(self):
        project = {
            "number": 5,
            "id": self.config["project_id"],
            "closed": False,
            "owner": {"login": "itsghali"},
        }
        fields = {
            "fields": [
                {
                    "id": self.config["status_field_id"],
                    "name": "Status",
                    "options": [
                        {"name": name, "id": option_id}
                        for name, option_id in self.config["status_options"].items()
                    ],
                }
            ]
        }
        with self.assertRaisesRegex(SyncError, "Project item mapping is missing"):
            validate_live_project(self.config, project, fields, {"items": []})

    def test_actions_snapshot_mode_is_explicit_when_raw_evidence_is_unpublished(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            state_path = root / self.config["state_path"]
            state_path.parent.mkdir(parents=True)
            state_path.write_bytes(
                (ROOT / self.config["state_path"]).read_bytes()
            )
            proposals = derive_sprint_statuses(
                root,
                self.config,
                self.event,
                self.current_sha,
                self.live_statuses,
                allow_snapshot_only=True,
            )
        self.assertEqual(proposals[0]["proposed"], "Testing")
        self.assertIn("Versioned CHG-0209 snapshot", proposals[0]["reason"])

    def test_owner_review_does_not_make_sprint_done_automatically(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            approval = json.loads(
                (ROOT / "data/phase6/s1/human-approval.json").read_text(encoding="utf-8")
            )
            approval["sprint_closure"] = "PENDING_OWNER_VALIDATION"
            report = b'<testsuite tests="611" failures="0" errors="0" skipped="0"/>'
            write_fixture_state(root, approval, report)
            config = json.loads(json.dumps(self.config))
            config["required_ci_workflows"] = ["MAINTiDOC Regression"]
            config["sprints"][0]["regression_sha256"] = hashlib.sha256(report).hexdigest()
            event = {
                "name": "workflow_run",
                "workflow_run": {
                    "name": "MAINTiDOC Regression",
                    "head_branch": "main",
                    "head_sha": self.current_sha,
                    "event": "push",
                    "head_repository": {"full_name": "itsghali/MAINTiDOC"},
                    "conclusion": "success",
                    "html_url": "https://github.com/itsghali/MAINTiDOC/actions/runs/12",
                },
            }
            proposals = derive_sprint_statuses(
                root, config, event, self.current_sha, self.live_statuses
            )
        self.assertEqual(proposals[0]["proposed"], "Awaiting Validation")
        self.assertNotEqual(proposals[0]["proposed"], "Done")

    def test_manually_recorded_done_status_is_preserved(self):
        statuses = dict(self.live_statuses, **{"P6-S1": "Done"})
        proposals = derive_sprint_statuses(
            ROOT, self.config, self.event, self.current_sha, statuses
        )
        self.assertEqual(proposals[0]["proposed"], "Done")
        self.assertEqual(changes_to_apply(proposals), [])

    def test_missing_owner_acceptance_cannot_advance_to_validation(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            approval = json.loads(
                (ROOT / "data/phase6/s1/human-approval.json").read_text(encoding="utf-8")
            )
            approval["human_acceptance"] = "PENDING"
            report = b'<testsuite tests="611" failures="0" errors="0" skipped="0"/>'
            write_fixture_state(root, approval, report)
            config = json.loads(json.dumps(self.config))
            config["sprints"][0]["regression_sha256"] = hashlib.sha256(report).hexdigest()
            proposals = derive_sprint_statuses(
                root, config, self.event, self.current_sha, self.live_statuses
            )
        self.assertEqual(proposals[0]["proposed"], "Testing")


if __name__ == "__main__":
    unittest.main()
