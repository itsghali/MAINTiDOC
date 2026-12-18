"""Reconcile the verified Phase 6 pilot mapping with GitHub Project #5."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import xml.etree.ElementTree as ET


ROOT = Path(__file__).resolve().parents[2]
CONFIG_PATH = Path(__file__).with_name("mapping.json")
ACTIVE_STATUSES = {"In Progress", "Testing", "Awaiting Validation", "Blocked"}
PROJECT_QUERY = """
query($project: ID!, $items: [ID!]!) {
  project: node(id: $project) {
    ... on ProjectV2 {
      id number closed url
      owner { ... on User { login } }
      statusField: field(name: "Status") {
        ... on ProjectV2SingleSelectField { id name options { id name } }
      }
    }
  }
  items: nodes(ids: $items) {
    ... on ProjectV2Item {
      id
      project { id }
      status: fieldValueByName(name: "Status") {
        ... on ProjectV2ItemFieldSingleSelectValue { name }
      }
      content {
        ... on Issue { number title repository { nameWithOwner } }
      }
    }
  }
}
"""


class SyncError(RuntimeError):
    """Raised when local evidence or the live Project does not match the mapping."""


def _read_json(path):
    with path.open(encoding="utf-8") as file:
        return json.load(file)


def _gh_json(*args, token=None):
    result = _gh_run(*args, token=token)
    return json.loads(result.stdout)


def _gh_run(*args, token=None):
    command_env = None
    if token:
        command_env = os.environ.copy()
        command_env["GH_TOKEN"] = token
    try:
        return subprocess.run(
            ["gh", *args],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=command_env,
        )
    except subprocess.CalledProcessError as error:
        detail = (error.stderr or error.stdout or str(error)).strip()
        raise SyncError(f"GitHub CLI failed with exit code {error.returncode}: {detail}") from error


def _regression_counts(path):
    if not path.is_file():
        return None
    root = ET.parse(path).getroot()
    suites = [root] if root.tag == "testsuite" else root.findall("testsuite")
    if not suites:
        raise SyncError("Reference-regression report has no top-level test suite.")
    return {
        key: sum(int(suite.attrib.get(key, "0")) for suite in suites)
        for key in ("tests", "failures", "errors", "skipped")
    }


def _load_sync_state(root, config, allow_snapshot_only):
    state = _read_json(root / config["state_path"])
    s1 = state.get("p6_s1", {})
    if s1.get("regression_change") != "CHG-0209":
        raise SyncError("Project sync state does not identify the P6-S1 regression snapshot CHG-0209.")
    approval_path = root / next(
        sprint["approval_path"] for sprint in config["sprints"] if sprint["sprint_id"] == "P6-S1"
    )
    review_path = root / next(
        sprint["review_path"] for sprint in config["sprints"] if sprint["sprint_id"] == "P6-S1"
    )
    regression_sprint = next(
        sprint for sprint in config["sprints"] if sprint["sprint_id"] == "P6-S1"
    )
    report_path = root / regression_sprint["regression_path"]
    paths = (approval_path, review_path, report_path)
    present = tuple(path.is_file() for path in paths)

    if not any(present) and allow_snapshot_only:
        return state, "Versioned CHG-0209 snapshot; raw local evidence is not published."
    if not all(present):
        raise SyncError("Local P6-S1 evidence is incomplete; refusing to use a partial snapshot.")

    approval = _read_json(approval_path)
    review = _read_json(review_path)
    approval_hash = hashlib.sha256(approval_path.read_bytes()).hexdigest()
    review_hash = hashlib.sha256(review_path.read_bytes()).hexdigest()
    report_hash = hashlib.sha256(report_path.read_bytes()).hexdigest()
    counts = _regression_counts(report_path)
    if (
        approval.get("sprint") != "P6-S1"
        or approval.get("change") != s1.get("approval_change")
        or approval_hash != s1.get("approval_sha256")
        or approval.get("human_acceptance") != s1.get("human_acceptance")
        or approval.get("sprint_closure") != s1.get("sprint_closure")
        or approval.get("progression_explicitly_authorized")
        != s1.get("progression_explicitly_authorized")
        or approval.get("next_sprint") != s1.get("next_sprint")
        or review.get("change") != s1.get("review_change")
        or approval.get("review") != regression_sprint["review_path"]
        or approval.get("review_sha256") != review_hash
        or review_hash != s1.get("review_sha256")
        or s1.get("regression_change") != "CHG-0209"
        or s1.get("regression_path") != regression_sprint["regression_path"]
        or report_hash != s1.get("regression_sha256")
        or report_hash != regression_sprint["regression_sha256"]
        or counts != s1.get("regression")
    ):
        raise SyncError("Local approval, review, or regression evidence differs from the versioned snapshot.")
    return state, "Local approval and regression evidence verified against SHA-256."


def _workflow_run_state(event, required_workflows, default_branch, current_sha):
    run = event.get("workflow_run") if event.get("name") == "workflow_run" else None
    if not run:
        return False, "No completed required CI run is attached to this event.", None

    url = run.get("html_url")
    if (
        run.get("head_branch") != default_branch
        or run.get("head_sha") != current_sha
        or run.get("event") not in {"push", "workflow_dispatch"}
        or (run.get("head_repository") or {}).get("full_name") != "itsghali/MAINTiDOC"
    ):
        return False, "CI run is stale or is not for the current default-branch revision.", url
    if run.get("name") not in required_workflows:
        return False, "No required CI workflow is configured for this run.", url
    if run.get("conclusion") != "success":
        return False, "Required CI did not succeed: " + str(run.get("conclusion")), url
    return True, "Required CI succeeded on the current default-branch revision.", url


def _verify_owner_transition(root, config, state, allow_snapshot_only):
    path = config.get("owner_transition_path")
    if not path:
        return False
    transition = state.get("owner_transition", {})
    if (transition.get("closed_sprint"), transition.get("opened_sprint")) != ("P6-S1", "P6-S2"):
        raise SyncError("The recorded owner transition does not match the Phase 6 sprints.")
    approval_path = root / path
    report_path = root / transition["regression_path"]
    if allow_snapshot_only and not approval_path.exists() and not report_path.exists():
        return True
    if not approval_path.is_file() or not report_path.is_file():
        raise SyncError("The local owner-transition evidence is incomplete.")
    approval = _read_json(approval_path)
    regression = approval.get("reference_regression", {})
    expected = next(sprint["expected_regression_tests"] for sprint in config["sprints"]
                    if sprint["sprint_id"] == transition["closed_sprint"])
    if (
        hashlib.sha256(approval_path.read_bytes()).hexdigest() != transition["approval_sha256"]
        or any(approval.get(key) != transition[key] for key in ("change", "closed_sprint", "opened_sprint"))
        or approval.get("sprint_closure") != "APPROVED"
        or approval.get("progression_explicitly_authorized") is not True
        or regression.get("path") != transition["regression_path"]
        or regression.get("sha256") != transition["regression_sha256"]
        or hashlib.sha256(report_path.read_bytes()).hexdigest() != regression["sha256"]
        or _regression_counts(report_path) != dict(tests=expected, failures=0, errors=0, skipped=0)
    ):
        raise SyncError("Owner-transition approval or regression does not match the versioned record.")
    return True


def _verify_s2_closure(root, config, state, allow_snapshot_only):
    path = config.get("p6_s2_closure_path")
    if not path:
        return False
    closure = state.get("p6_s2", {}).get("closure", {})
    evidence = closure.get("evidence_sha256", {})
    if closure.get("change") != "CHG-0230" or not evidence or not closure.get("approval_sha256"):
        raise SyncError("The P6-S2 closure projection is incomplete.")
    approval_path = root / path
    paths = (approval_path, *(root / path for path in evidence))
    if allow_snapshot_only and not any(path.exists() for path in paths):
        return True
    if not all(path.is_file() for path in paths):
        raise SyncError("The local P6-S2 closure evidence is incomplete.")
    approval = _read_json(approval_path)
    if (
        hashlib.sha256(approval_path.read_bytes()).hexdigest() != closure["approval_sha256"]
        or approval.get("change") != closure["change"]
        or approval.get("closed_sprint") != "P6-S2"
        or approval.get("sprint_closure") != "APPROVED_WITH_RECORDED_LIMITATIONS"
        or approval.get("evidence_sha256") != evidence
        or any(hashlib.sha256((root / path).read_bytes()).hexdigest() != digest for path, digest in evidence.items())
    ):
        raise SyncError("The local P6-S2 closure evidence differs from the versioned record.")
    return True


def _reference_ci_event(config, current_sha, token):
    workflow = config.get("reference_ci_workflow_file")
    if not workflow or not current_sha:
        return {}
    endpoint = (
        f"repos/{config['repository']}/actions/workflows/{workflow}/runs"
        f"?head_sha={current_sha}&branch={config['default_branch']}&status=completed&per_page=1"
    )
    runs = _gh_json("api", endpoint, token=token).get("workflow_runs", [])
    return {"name": "workflow_run", "workflow_run": runs[0]} if runs else {}


def _s1_status(sprint, state, config, event, current_sha, current_status):
    approval = state["p6_s1"]
    if (
        approval.get("regression_change") != "CHG-0209"
        or approval.get("regression_path") != sprint["regression_path"]
        or approval.get("regression_sha256") != sprint["regression_sha256"]
    ):
        raise SyncError("Versioned regression snapshot does not match the P6-S1 mapping.")
    ci_ok, ci_reason, run_url = _workflow_run_state(
        event,
        config["required_ci_workflows"],
        config["default_branch"],
        current_sha,
    )
    run_detail = f" CI run: {run_url}" if run_url else ""

    if current_status == "Done":
        return "Done", "Preserving the manually recorded Done status."

    closure = approval.get("sprint_closure")
    if closure not in {"PENDING_REFERENCE_REGRESSION", "PENDING_OWNER_VALIDATION"}:
        raise SyncError("P6-S1 closure state is not a recognized pending state.")
    if approval.get("human_acceptance") != "APPROVED_WITH_RECORDED_LIMITATIONS":
        ci_detail = f" {ci_reason}{run_detail}" if not ci_ok else ""
        return "Testing", "The recorded P6-S1 owner review is missing or not approved." + ci_detail

    if ci_ok and config.get("reference_ci_workflow_file"):
        return "Awaiting Validation", ci_reason + run_detail

    counts = approval["regression"]
    expected = sprint["expected_regression_tests"]
    if counts["tests"] != expected or any(
        counts[key] != 0 for key in ("failures", "errors", "skipped")
    ):
        detail = (
            f"Reference regression is not clean: {counts['tests']} tests, "
            f"{counts['failures']} failures, {counts['errors']} errors, "
            f"{counts['skipped']} skipped; expected {expected} tests. "
            f"Evidence: {approval['regression_path']} (SHA-256 {approval['regression_sha256']})."
        )
        return "Testing", detail + (f" {ci_reason}" if not ci_ok else "") + run_detail
    if not ci_ok:
        return "Testing", ci_reason + run_detail
    return "Awaiting Validation", ci_reason + run_detail


def derive_sprint_statuses(
    root, config, event, current_sha, live_statuses, allow_snapshot_only=False
):
    state, evidence_mode = _load_sync_state(root, config, allow_snapshot_only)
    transition = _verify_owner_transition(root, config, state, allow_snapshot_only)
    s2_closed = _verify_s2_closure(root, config, state, allow_snapshot_only)
    proposals = []
    for sprint in config["sprints"]:
        sprint_id = sprint["sprint_id"]
        current = live_statuses[sprint_id]
        closure_approved = (sprint_id == "P6-S1" and transition) or (sprint_id == "P6-S2" and s2_closed)
        if sprint_id == "P6-S1":
            if transition:
                proposed, reason = "Done", "Owner approved closure. The Project status is set manually."
            else:
                proposed, reason = _s1_status(sprint, state, config, event, current_sha, current)
        elif sprint_id == "P6-S2":
            state_s2 = state.get("p6_s2", {})
            if state_s2.get("predecessor") != "P6-S1":
                raise SyncError("P6-S2 predecessor approval record is missing or mismatched.")
            if s2_closed:
                proposed, reason = "Done", "Owner approved closure in CHG-0230. The Project status is set manually."
            elif current == "Done":
                proposed, reason = "Done", "Preserving the manually recorded Done status."
            elif transition:
                if live_statuses["P6-S1"] == "Done":
                    proposed, reason = "In Progress", "Owner approved closure and progression."
                else:
                    proposed, reason = "Blocked", "Waiting for the manual P6-S1 Project closure."
            elif (
                state["p6_s1"].get(sprint["progression_field"]) is True
                and state["p6_s1"].get("next_sprint") != "BLOCKED"
            ):
                proposed, reason = "In Progress", "Explicit owner authorization to progress is recorded."
            elif state["p6_s1"].get(sprint["progression_field"]) is True:
                raise SyncError("P6-S2 progression approval conflicts with the recorded Blocked state.")
            else:
                proposed, reason = "Blocked", "P6-S1 is not closed and progression is not authorized."
        else:
            raise SyncError(f"Unverified sprint is outside the pilot scope: {sprint_id}")

        if proposed != "Done" and proposed not in ACTIVE_STATUSES:
            raise SyncError(f"Unsafe proposed status for {sprint_id}: {proposed}")
        if evidence_mode.startswith("Versioned"):
            reason = evidence_mode + " " + reason
        proposals.append(
            {
                "sprint_id": sprint_id,
                "issue_number": sprint["issue_number"],
                "project_item_id": sprint["project_item_id"],
                "title": sprint["title"],
                "current": current,
                "proposed": proposed,
                "reason": reason,
                "closure_approved": closure_approved,
            }
        )
    return proposals


def validate_live_project(config, project, fields, items):
    if (
        project.get("number") != config["project_number"]
        or project.get("id") != config["project_id"]
        or project.get("closed") is True
        or project.get("owner", {}).get("login") != "itsghali"
    ):
        raise SyncError("Live Project identity does not match the verified Project #5 mapping.")

    status_field = next(
        (field for field in fields.get("fields", []) if field.get("id") == config["status_field_id"]),
        None,
    )
    if status_field is None or status_field.get("name") != "Status":
        raise SyncError("The mapped Status field is missing or has changed.")
    live_options = {option["name"]: option["id"] for option in status_field.get("options", [])}
    for name, option_id in config["status_options"].items():
        if live_options.get(name) != option_id:
            raise SyncError(f"Project status option changed: {name}.")

    indexed = {item.get("id"): item for item in items.get("items", [])}
    resolved = {}
    seen_issue_numbers = set()
    for sprint in config["sprints"]:
        item = indexed.get(sprint["project_item_id"])
        if item is None:
            raise SyncError(f"Project item mapping is missing for {sprint['sprint_id']}.")
        content = item.get("content", {})
        if (
            content.get("number") != sprint["issue_number"]
            or content.get("title") != sprint["title"]
            or content.get("repository") != config["repository"]
            or item.get("title") != sprint["title"]
        ):
            raise SyncError(f"Issue or Project item mismatch for {sprint['sprint_id']}.")
        if sprint["issue_number"] in seen_issue_numbers:
            raise SyncError(f"Duplicate issue mapping for {sprint['sprint_id']}.")
        seen_issue_numbers.add(sprint["issue_number"])
        status = item.get("status")
        if status not in config["status_options"]:
            raise SyncError(f"Unknown current Project status for {sprint['sprint_id']}: {status}.")
        resolved[sprint["sprint_id"]] = status
    return resolved


def read_live_project(config, token):
    item_args = [
        arg
        for sprint in config["sprints"]
        for arg in ("-f", f"items[]={sprint['project_item_id']}")
    ]
    result = _gh_json(
        "api", "graphql", "-f", f"query={PROJECT_QUERY}",
        "-f", f"project={config['project_id']}", *item_args, token=token,
    )
    data = result.get("data") or {}
    project = data.get("project") or {}
    if not project.get("id"):
        raise SyncError("The Project token cannot read the mapped Project.")
    items = []
    for item in data.get("items") or []:
        if not item or (item.get("project") or {}).get("id") != config["project_id"]:
            raise SyncError("A mapped item is unavailable or belongs to another Project.")
        content = item.get("content") or {}
        items.append({
            "id": item.get("id"),
            "title": content.get("title"),
            "status": (item.get("status") or {}).get("name"),
            "content": {
                "number": content.get("number"),
                "title": content.get("title"),
                "repository": (content.get("repository") or {}).get("nameWithOwner"),
            },
        })
    fields = {"fields": [project.get("statusField") or {}]}
    return project, validate_live_project(config, project, fields, {"items": items})


def validate_live_issues(config, token=None, approved_closed_sprints=()):
    for sprint in config["sprints"]:
        issue = _gh_json(
            "api",
            f"repos/{config['repository']}/issues/{sprint['issue_number']}",
            token=token,
        )
        allowed_states = {"open", "closed"} if sprint["sprint_id"] in approved_closed_sprints else {"open"}
        if (
            issue.get("number") != sprint["issue_number"]
            or issue.get("title") != sprint["title"]
            or issue.get("state") not in allowed_states
            or issue.get("html_url") != f"https://github.com/{config['repository']}/issues/{sprint['issue_number']}"
        ):
            raise SyncError(f"Linked issue mapping or state mismatch for {sprint['sprint_id']}.")


def _summary(proposals, project_url, mode):
    lines = [
        f"## MAINTiDOC Project sync — {mode}",
        "",
        f"Project: [{project_url}]({project_url})",
        "",
        "| Sprint | Issue | Item | Current | Proposed | Decision |",
        "|---|---:|---|---|---|---|",
    ]
    for row in proposals:
        reason = row["reason"].replace("|", "\\|").replace("\n", " ")
        lines.append(
            f"| {row['sprint_id']} | #{row['issue_number']} | "
            f"`{row['project_item_id']}` | {row['current']} | "
            f"{row['proposed']} | {reason} |"
        )
    pending = changes_to_apply(proposals)
    manual = [row["sprint_id"] for row in proposals if row["current"] != "Done" and row["proposed"] == "Done"]
    if manual:
        lines.extend(["", "Manual status updates to Done: " + ", ".join(manual) + "."])
    if mode == "write enabled" and not pending:
        lines.extend(["", "No automatic status changes to apply."])
    elif mode == "read-only preview" and not pending and not manual:
        lines.extend(["", "Preview no-op: no status changes are proposed."])
    if mode == "read-only preview":
        lines.extend(["", "No Project or issue writes were made."])
    lines.extend(["", "No issue is closed and no sprint is marked Done by this workflow."])
    return "\n".join(lines) + "\n"


def changes_to_apply(proposals):
    return [proposal for proposal in proposals if proposal["current"] != proposal["proposed"]
            and proposal["proposed"] != "Done"]


def _write_summary(text):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with Path(path).open("a", encoding="utf-8") as file:
            file.write(text)
    print(text, end="")


def reconcile(root=ROOT, config_path=CONFIG_PATH, environ=None):
    environ = os.environ if environ is None else environ
    write_enabled = environ.get("PROJECT_SYNC_WRITE", "").lower() == "true"
    if write_enabled and environ.get("PROJECT_SYNC_ENABLED", "").lower() != "true":
        raise SyncError("PROJECT_SYNC_WRITE cannot be enabled while sync is disabled.")
    if environ.get("PROJECT_SYNC_ENABLED", "").lower() != "true":
        _write_summary("MAINTiDOC Project sync is disabled; no Project data was read or written.\n")
        return
    config = _read_json(config_path)
    project_token = environ.get("GH_TOKEN")
    if environ.get("GITHUB_ACTIONS") == "true" and not project_token:
        raise SyncError("MaintiDocSync is not configured as the GH_TOKEN secret.")

    current_sha = environ.get("GITHUB_SHA", "")
    event = _reference_ci_event(config, current_sha, environ.get("GITHUB_TOKEN"))
    project, live_statuses = read_live_project(config, project_token)
    proposals = derive_sprint_statuses(
        root,
        config,
        event,
        current_sha,
        live_statuses,
        allow_snapshot_only=environ.get("PROJECT_SYNC_ALLOW_SNAPSHOT_ONLY", "").lower() == "true",
    )
    approved_closed_sprints = {
        row["sprint_id"] for row in proposals if row["closure_approved"]
    }
    validate_live_issues(config, token=environ.get("GITHUB_TOKEN"), approved_closed_sprints=approved_closed_sprints)
    mode = "write enabled" if write_enabled else "read-only preview"
    _write_summary(_summary(proposals, project["url"], mode))

    if not write_enabled:
        return

    changes = changes_to_apply(proposals)
    for proposal in changes:
        option_id = config["status_options"][proposal["proposed"]]
        _gh_run(
            "project",
            "item-edit",
            "--project-id",
            config["project_id"],
            "--id",
            proposal["project_item_id"],
            "--field-id",
            config["status_field_id"],
            "--single-select-option-id",
            option_id,
            token=project_token,
        )
    if not changes:
        return

    _, updated_statuses = read_live_project(config, project_token)
    for proposal in changes:
        if updated_statuses[proposal["sprint_id"]] != proposal["proposed"]:
            raise SyncError(f"GitHub did not persist the requested status for {proposal['sprint_id']}.")
    _write_summary(
        "Verified live updates: "
        + ", ".join(f"{row['sprint_id']} → {row['proposed']}" for row in changes)
        + ".\n"
    )


if __name__ == "__main__":
    try:
        reconcile()
    except (SyncError, subprocess.CalledProcessError, json.JSONDecodeError, ET.ParseError) as error:
        print(f"Project sync failed closed: {error}", file=sys.stderr)
        raise SystemExit(1) from error
