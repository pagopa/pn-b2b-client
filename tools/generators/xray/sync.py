"""Synchronize Xray manual Tests from the active QE Epic sources."""

import argparse
import json
import re
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

from release_collection import collect_release, validate_qa_epic
from pst_generator.run_cache import phase
from pst_generator.collection import active_source_specs, read_release_manifest, source_repo_name, source_path
from pst_generator.pr_sources import find_pull, pr_source, resolve_pr_revisions, revision_fingerprint
from publish_local import graphql, post
from snapshot_store import SNAPSHOT, check_capacity, load_snapshot, save_snapshot

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "epic"))
from epic_generator import JiraClient
from release_repositories import repositories, without_branch


# Jira QA project status IDs shared by Test and Test Set.
JIRA_TODO_STATUS_ID = "11742"
JIRA_REJECTED_STATUS_ID = "11842"
OWNER_LABEL = "qe-xray-generator"
STEP_FIELDS = ("action", "data", "result")


def integrated_at(repo, name, branch, revision):
    """Require the PR merge to be present in the pinned develop snapshot."""
    pull = find_pull(name or "pn-b2b-client", branch, "closed")
    sha = (pull or {}).get("merge_commit_sha")
    if not sha:
        return False
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError(f"Invalid merge commit for {branch}")
    result = subprocess.run(["git", "-C", str(source_path(repo, name, None)),
                             "merge-base", "--is-ancestor", sha, revision])
    if result.returncode not in (0, 1):
        raise ValueError(f"Cannot verify merge of {branch} at {revision}; refresh checkout and retry")
    return result.returncode == 0


def active_items(repo):
    items = {}
    for path in sorted((repo / "releases").rglob("*")):
        if path.suffix not in {".yaml", ".yml"}:
            continue
        release = read_release_manifest(path)
        if release.get("status") not in {"in-progress", "execution"}:
            continue
        for item in release.get("work-items", []):
            epic = item.get("qa_epic")
            if epic:
                validate_qa_epic(epic)
                items.setdefault(epic, []).append((path, release, item))
    return items


def search(jira, jql, *, properties=()):
    issues = []
    body = {"jql": jql, "fields": ["summary", "labels", "status", "issuelinks", "customfield_10648"], "maxResults": 100}
    if properties:
        body["properties"] = list(properties)
    while True:
        page = jira.call("POST", "/rest/api/3/search/jql", body)
        issues.extend(page["issues"])
        if not page.get("nextPageToken"):
            return issues
        body["nextPageToken"] = page["nextPageToken"]


def fields(summary, labels, product):
    return {"project": {"key": "QA"}, "summary": summary, "labels": labels,
            "customfield_10648": {"value": product}}


def field_changes(issue, summary, product):
    current = issue["fields"]
    changes = {}
    if current["summary"] != summary:
        changes["summary"] = summary
    if (current.get("customfield_10648") or {}).get("value") != product:
        changes["customfield_10648"] = {"value": product}
    return changes


def update_fields(jira, issue, summary, product):
    changes = field_changes(issue, summary, product)
    if changes:
        jira.call("PUT", f"/rest/api/3/issue/{issue['key']}", {"fields": changes})


def read_steps(xray, issue_id):
    test = xray("""query($id: String!) {
      getTest(issueId: $id) { testType { name } steps { id action data result } }
    }""", {"id": issue_id})["getTest"]
    if not test or test["testType"]["name"] != "Manual":
        raise ValueError(f"Expected a Manual Test in Xray for issue ID {issue_id}")
    return test["steps"] or []


def sync_steps(xray, issue_id, steps, desired):
    for old, new in zip(steps, desired):
        if any((old[field] or "") != new[field] for field in STEP_FIELDS):
            result = xray("""mutation($id: String!, $step: UpdateStepInput!) {
              updateTestStep(stepId: $id, step: $step) { warnings }
            }""", {"id": old["id"], "step": new})["updateTestStep"]
            if result["warnings"]:
                raise ValueError(result["warnings"])
    for step in desired[len(steps):]:
        xray("""mutation($id: String!, $step: CreateStepInput!) {
          addTestStep(issueId: $id, step: $step) { id }
        }""", {"id": issue_id, "step": step})
    for step in reversed(steps[len(desired):]):
        xray("mutation($id: String!) { removeTestStep(stepId: $id) }", {"id": step["id"]})


def members(xray, issue_id):
    ids = set()
    start = 0
    while True:
        page = xray("""query($id: String!, $start: Int!) {
          getTestSet(issueId: $id) {
            tests(limit: 100, start: $start) { total results { issueId } }
          }
        }""", {"id": issue_id, "start": start})["getTestSet"]["tests"]
        ids.update(test["issueId"] for test in page["results"])
        start += len(page["results"])
        if start >= page["total"]:
            return ids
        if not page["results"]:
            raise ValueError(f"Incomplete membership for Test Set {issue_id}")


def scenario_label(scenario_id):
    return "qe-xray-scenario-" + sha256(scenario_id.encode()).hexdigest()


def live_status(jira, issue):
    response = jira.call("GET", f"/rest/api/3/issue/{issue['key']}?fields=status")
    status = (response.get("fields") or {}).get("status")
    return status if isinstance(status, dict) else {}


def is_todo(status):
    return str(status.get("id")) == JIRA_TODO_STATUS_ID


def report_block(epic, test_set, issue, scenario, operation, status):
    set_key = test_set["key"] if test_set else "new"
    key = issue["key"] if issue else ("new" if operation == "CREATE" else "-")
    message = (f"XRAY BLOCKED | Epic {epic} | Test Set {set_key} | Test {key} | "
               f"Scenario {scenario} | {operation} | Jira: {status} | Required: To Do ({JIRA_TODO_STATUS_ID})")
    message = " ".join(message.split()).replace("`", "'")
    print(message, flush=True)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as out:
            out.write(f"- `{message}`\n")


def reject_deleted_test(jira, issue):
    key = issue["key"]
    path = f"/rest/api/3/issue/{key}/transitions"
    transitions = jira.call("GET", path)["transitions"]
    targets = [t for t in transitions if str((t.get("to") or {}).get("id")) == JIRA_REJECTED_STATUS_ID]
    if len(targets) != 1:
        raise ValueError(f"{key}: expected one Jira transition to Rejected, found {len(targets)}")
    jira.call("POST", path, {"transition": {"id": targets[0]["id"]}})
    print(f"{key}: scenario removed, Test transitioned to Rejected", flush=True)


def source_digest(test, product):
    payload = [test["scenario_id"], test["summary"], test["steps"], product, test.get("draft", False)]
    return sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()[:32]


def ensure_epic_link(jira, epic, issue_id, links):
    for link in links:
        if link["type"]["name"].casefold() == "relates" and any(
            link.get(side, {}).get("key") == epic for side in ("inwardIssue", "outwardIssue")
        ):
            return
    jira.call("POST", "/rest/api/3/issueLink", {
        "type": {"name": "Relates"},
        "inwardIssue": {"id": issue_id},
        "outwardIssue": {"key": epic},
    })


class SyncBlocked(ValueError):
    """Known Jira workflow constraint, distinct from a failed API call."""


def synchronize(jira, xray, group, product, draft):
    epic = group["qa_epic"]
    labels = [epic, OWNER_LABEL]
    prefix = "[DRAFT] " if draft else ""
    base = f'project = QA AND labels = "{epic}"'
    sets = search(jira, f'{base} AND issuetype = "Test Set"', properties=[SNAPSHOT])
    if len(sets) > 1:
        raise ValueError(f"{epic}: multiple Test Sets with the Epic label")
    test_set = sets[0] if sets else None
    if not test_set and not group["tests"]:
        return
    existing = search(jira, f'{base} AND issuetype = Test AND labels = "{OWNER_LABEL}"')
    check_capacity()
    previous, previous_slot = load_snapshot(jira, test_set)
    snapshot = {}
    by_label = {}
    for issue in existing:
        identities = [label for label in issue["fields"]["labels"] if label.startswith("qe-xray-scenario-")]
        if len(identities) != 1:
            raise ValueError(f"{issue['key']}: expected one scenario label")
        label = identities[0]
        if label in by_label:
            raise ValueError(f"{epic}: duplicate scenario label {label}")
        by_label[label] = issue

    current = members(xray, test_set["id"]) if test_set else set()
    if group.get("unassigned"):
        wanted = {scenario_label(test["scenario_id"]) for test in group["tests"]}
        if any(issue["id"] in current and label not in wanted for label, issue in by_label.items()):
            raise SyncBlocked("Rimozione sospesa. Verifica gli scenari manuali non attribuibili sui branch secondari")
    # Traceability is independent of content changes, fingerprints and workflow status.
    if test_set:
        ensure_epic_link(jira, epic, test_set["id"], test_set["fields"]["issuelinks"])
    desired = set()
    blocked = []
    lookup_failed = False

    def raise_blocked():
        detail = ", ".join(dict.fromkeys(blocked))
        error = ValueError if lookup_failed else SyncBlocked
        raise error(f"{epic}: {len(blocked)} Xray operation(s) blocked. {detail}. Required: To Do")


    def allowed(issue, scenario, operation):
        nonlocal lookup_failed
        # The set owns the synchronization snapshot, so a locked set also
        # prevents changes that could not be recorded safely.
        for card in (test_set, issue):
            if card is None:
                continue
            try:
                status = live_status(jira, card)
            except (RuntimeError, OSError, ValueError) as exc:
                lookup_failed = True
                status = {"name": f"UNKNOWN (status lookup failed: {type(exc).__name__})"}
            if not is_todo(status):
                target = "Test Set" if card is test_set else "Test"
                detail = f"{target} {status.get('name') or 'UNKNOWN'} (ID: {status.get('id') or 'UNKNOWN'})"
                report_block(epic, test_set, issue, scenario, operation, detail)
                lookup_failed |= not bool(status.get("id"))
                blocked.append(f"{card.get('key', '-')} {detail}")
                return False
        return True

    def preserve(issue_id):
        if issue_id in previous:
            snapshot[issue_id] = previous[issue_id]

    for test in group["tests"]:
        identity = scenario_label(test["scenario_id"])
        test_draft = test.get("draft", False)
        summary = ("[DRAFT] " if test_draft else "") + test["summary"]
        digest = source_digest(test, product)
        steps = [{"action": step["action"], "data": "\n".join(step["data"]),
                  "result": step["expected_result"]} for step in test["steps"]]
        issue = by_label.get(identity)
        if issue:
            issue_id = issue["id"]
            ensure_epic_link(jira, epic, issue_id, issue["fields"]["issuelinks"])
            member = issue_id in current
            was_draft = issue["fields"]["summary"].startswith("[DRAFT] ")
            unchanged = previous.get(issue_id) == digest and was_draft == test_draft
            inherited = issue_id not in previous and draft and not test_draft and not was_draft
            if member and (unchanged or inherited):
                desired.add(issue_id)
                snapshot[issue_id] = digest
                continue
            old_steps = read_steps(xray, issue_id)
            same_steps = [{k: step[k] or "" for k in STEP_FIELDS} for step in old_steps] == steps
            changes = field_changes(issue, summary, product)
            if not member or not same_steps or changes:
                # Complete all status checks before changing steps or fields.
                operations = ["UPDATE" if member else "ATTACH"]
                if changes and not same_steps:
                    operations.append("UPDATE FIELDS")
                if not all(allowed(issue, test["scenario_id"], op) for op in operations):
                    if member:
                        desired.add(issue_id)
                    preserve(issue_id)
                    continue
                sync_steps(xray, issue_id, old_steps, steps)
                update_fields(jira, issue, summary, product)
            snapshot[issue_id] = digest
            desired.add(issue_id)
        else:
            if not allowed(None, test["scenario_id"], "CREATE"):
                continue
            created = xray("""mutation($jira: JSON!, $steps: [CreateStepInput]) {
              createTest(testType: {name: "Manual"}, steps: $steps, jira: $jira) {
                test { issueId } warnings
              }
            }""", {"jira": {"fields": fields(summary, labels + [identity], product)},
                    "steps": steps})["createTest"]
            if created["warnings"]:
                raise ValueError(created["warnings"])
            issue_id = created["test"]["issueId"]
            ensure_epic_link(jira, epic, issue_id, [])
            desired.add(issue_id)
            snapshot[issue_id] = digest

    summary = prefix + group["summary"]
    if not test_set:
        if not desired:
            raise_blocked()
        created = xray("""mutation($jira: JSON!, $ids: [String]) {
          createTestSet(jira: $jira, testIssueIds: $ids) { testSet { issueId } warnings }
        }""", {"jira": {"fields": fields(summary, labels, product)},
                "ids": sorted(desired)})["createTestSet"]
        if created["warnings"]:
            raise ValueError(created["warnings"])
        set_id = created["testSet"]["issueId"]
        ensure_epic_link(jira, epic, set_id, [])
        test_set = {"id": set_id, "key": set_id}
        if allowed(None, "-", "SAVE SNAPSHOT"):
            save_snapshot(jira, set_id, previous, snapshot, previous_slot)
        if blocked:
            raise_blocked()
        return

    variables = {"id": test_set["id"]}
    if desired - current and allowed(None, "-", "ADD MEMBERS"):
        result = xray("""mutation($id: String!, $ids: [String]!) {
          addTestsToTestSet(issueId: $id, testIssueIds: $ids) { addedTests warning }
        }""", {**variables, "ids": sorted(desired - current)})["addTestsToTestSet"]
        if result["warning"]:
            raise ValueError(result["warning"])
    obsolete = current.intersection(issue["id"] for issue in existing) - desired
    if obsolete:
        # Only detach after a successful transition or a permitted tag removal.
        retained = {scenario_label(sid) for sid in group["non_manual_ids"]}
        for label, issue in by_label.items():
            issue_id = issue["id"]
            if issue_id not in obsolete:
                continue
            match = re.search(r"\[([^\]]+)\]", issue["fields"].get("summary", "").removeprefix("[DRAFT] "))
            scenario = match.group(1) if match else label
            operation = "DETACH" if label in retained else "REJECT AND DETACH"
            if not allowed(issue, scenario, operation):
                obsolete.remove(issue_id)
                preserve(issue_id)
                continue
            if label not in retained:
                reject_deleted_test(jira, issue)
        if obsolete and allowed(None, "-", "REMOVE MEMBERS"):
            xray("""mutation($id: String!, $ids: [String]!) {
              removeTestsFromTestSet(issueId: $id, testIssueIds: $ids)
            }""", {**variables, "ids": sorted(obsolete)})
    if field_changes(test_set, summary, product) and allowed(None, "-", "UPDATE SET"):
        update_fields(jira, test_set, summary, product)
    if snapshot != previous and allowed(None, "-", "SAVE SNAPSHOT"):
        save_snapshot(jira, test_set["id"], previous, snapshot, previous_slot)
    if blocked:
        raise_blocked()


@phase("Sincronizzazione Xray")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--qa-epic")
    parser.add_argument("--validated-snapshot")
    args = parser.parse_args()
    repo = args.repo.resolve()
    items = active_items(repo)
    if args.qa_epic:
        validate_qa_epic(args.qa_epic)
        if args.qa_epic not in items:
            raise ValueError(f"No active release contains {args.qa_epic}")
        items = {args.qa_epic: items[args.qa_epic]}
    for epic, matches in list(items.items()):
        selected = [match for match in matches if not without_branch(match[2])]
        if selected:
            items[epic] = selected
        else:
            print(f"{epic}: no repository configured, skipping Xray synchronization.")
            del items[epic]
    if not any(release["status"] == "in-progress"
               for matches in items.values() for _, release, _ in matches):
        print("No matching QE Epics in in-progress releases.")
        return 0
    configured_sources = active_source_specs(repo)
    resolved_sources = {}
    if args.validated_snapshot is not None:
        resolved_sources = resolve_pr_revisions(repo, configured_sources)
        if revision_fingerprint(repo, resolved_sources) != args.validated_snapshot:
            raise ValueError("Source revisions changed since Xray validation; rerun Generate PST")
        allowed = set(os.environ.get("VALIDATED_EPICS", "").split(","))
        if not allowed or not allowed <= configured_sources.keys() or not allowed <= items.keys():
            raise ValueError("Invalid or missing list of validated Epics")
        items = {epic: items[epic] for epic in sorted(allowed)}
    jira = JiraClient(os.environ["JIRA_CLOUD_ID"], os.environ["JIRA_API_TOKEN"])
    token = post("/authenticate", {"client_id": os.environ["XRAY_CLIENT_ID"],
                                   "client_secret": os.environ["XRAY_CLIENT_SECRET"]})
    if not isinstance(token, str) or not token:
        raise ValueError("Invalid Xray authentication response")

    def xray(query, variables):
        return graphql(token, query, variables)

    failed = False
    blocked_epics = {}
    for epic, matches in items.items():
        try:
            if len({path for path, _, _ in matches}) != 1:
                raise ValueError("Epic occurs in multiple active release manifests")
            manifest, release, _ = matches[0]
            if release["status"] == "execution":
                print(f"{epic}: frozen during execution", flush=True)
                continue
            product = release.get("product", manifest.parent.name.upper())
            if product not in {"SEND", "INTEROP"}:
                raise ValueError(f"Unsupported product {product!r}")
            own_specs = set()
            required_merges = set()
            for _, _, item in matches:
                for name in repositories(item, legacy_default=True):
                    spec = (source_repo_name(name), item.get("branch") or f"feature/{epic}")
                    own_specs.add(spec)
                    if "repos" in item:
                        required_merges.add(spec)
            versions = {}
            draft_sources = set()
            draft = False
            for spec in configured_sources[epic]:
                name, branch = spec
                if spec not in resolved_sources:
                    resolved_sources[spec] = pr_source(repo, name, branch)
                selected, commit, is_draft = resolved_sources[spec]
                versions[name, selected] = commit
                if is_draft:
                    draft_sources.add((name, selected))
                    draft |= spec in own_specs
            # A fallback to develop alone does not prove a PR was merged.
            if required_merges and not draft:
                draft = any(not integrated_at(repo, name, branch, versions[name, "develop"])
                            for name, branch in sorted(required_merges))
            specs = list(versions)
            document = collect_release(repo, epic, source_specs={epic: specs}, commits=versions)
            group = document["test_sets"][0]
            for test in group["tests"]:
                for source in test["sources"]:
                    name = "" if source["repository"] == repo.name else source["repository"]
                    source_spec = (name, source["branch"])
                    if versions.get(source_spec) != source["commit"]:
                        raise ValueError("Collected scenarios differ from the selected source commits")
                    draft |= source_spec in draft_sources
            synchronize(jira, xray, group, product, draft)
            sources = ", ".join(f"{name or repo.name}:{branch}@{commit}" for (name, branch), commit in versions.items())
            print(f"{epic}: synchronized {sources}", flush=True)
        except SyncBlocked as exc:
            if args.validated_snapshot is None:
                raise
            from issues import warn
            blocked_epics[epic] = str(exc)[:500]
            warn(f"{epic} · Xray · {exc}")
        except (ValueError, OSError, RuntimeError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
            print(f"{epic}: {exc}", file=sys.stderr, flush=True)
            failed = True
    if not failed and args.validated_snapshot is not None:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"blocked={json.dumps(blocked_epics)}\n")
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        sys.exit(f"Xray synchronization failed: {exc}")
