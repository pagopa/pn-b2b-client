"""Synchronize Xray manual Tests from the active QE Epic sources."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

import yaml

from release_collection import collect_release, validate_qa_epic
from pst_generator.collection import active_source_specs, source_repo_name
from pst_generator.pr_sources import pr_source, resolve_pr_revisions, revision_fingerprint
from publish_local import graphql, post

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "epic"))
from epic_generator import JiraClient


OWNER_LABEL = "qe-xray-generator"
STEP_FIELDS = ("action", "data", "result")


def active_items(repo):
    items = {}
    for path in sorted((repo / "releases").rglob("*")):
        if path.suffix not in {".yaml", ".yml"}:
            continue
        release = (yaml.safe_load(path.read_text(encoding="utf-8")) or {}).get("release", {})
        if release.get("status") not in {"in-progress", "execution"}:
            continue
        for item in release.get("work-items", []):
            epic = item.get("qa_epic")
            if epic:
                validate_qa_epic(epic)
                items.setdefault(epic, []).append((path, release, item))
    return items


def search(jira, jql):
    issues = []
    body = {"jql": jql, "fields": ["summary", "labels", "customfield_10648"], "maxResults": 100}
    while True:
        page = jira.call("POST", "/rest/api/3/search/jql", body)
        issues.extend(page["issues"])
        if not page.get("nextPageToken"):
            return issues
        body["nextPageToken"] = page["nextPageToken"]


def fields(summary, labels, product):
    return {"project": {"key": "QA"}, "summary": summary, "labels": labels,
            "customfield_10648": {"value": product}}


def update_fields(jira, issue, summary, product):
    current = issue["fields"]
    changes = {}
    if current["summary"] != summary:
        changes["summary"] = summary
    if (current.get("customfield_10648") or {}).get("value") != product:
        changes["customfield_10648"] = {"value": product}
    if changes:
        jira.call("PUT", f"/rest/api/3/issue/{issue['key']}", {"fields": changes})


def sync_steps(xray, issue_id, desired):
    test = xray("""query($id: String!) {
      getTest(issueId: $id) { testType { name } steps { id action data result } }
    }""", {"id": issue_id})["getTest"]
    if not test or test["testType"]["name"] != "Manual":
        raise ValueError(f"Expected a Manual Test in Xray for issue ID {issue_id}")
    steps = test["steps"] or []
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


def synchronize(jira, xray, group, product, draft):
    epic = group["qa_epic"]
    labels = [epic, OWNER_LABEL]
    prefix = "[DRAFT] " if draft else ""
    base = f'project = QA AND labels = "{epic}"'
    sets = search(jira, f'{base} AND issuetype = "Test Set"')
    if len(sets) > 1:
        raise ValueError(f"{epic}: multiple Test Sets with the Epic label")
    existing = search(jira, f'{base} AND issuetype = Test AND labels = "{OWNER_LABEL}"')
    by_label = {}
    for issue in existing:
        for label in issue["fields"]["labels"]:
            if label.startswith("qe-xray-scenario-"):
                if label in by_label:
                    raise ValueError(f"{epic}: duplicate scenario label {label}")
                by_label[label] = issue

    test_set = sets[0] if sets else None
    if not test_set and not group["tests"]:
        return
    current = members(xray, test_set["id"]) if test_set else set()
    desired = set()
    for test in group["tests"]:
        identity = "qe-xray-scenario-" + sha256(test["scenario_id"].encode()).hexdigest()
        summary = prefix + test["summary"]
        steps = [{"action": step["action"], "data": "\n".join(step["data"]),
                  "result": step["expected_result"]} for step in test["steps"]]
        issue = by_label.get(identity)
        if issue:
            sync_steps(xray, issue["id"], steps)
            update_fields(jira, issue, summary, product)
            desired.add(issue["id"])
        else:
            created = xray("""mutation($jira: JSON!, $steps: [CreateStepInput]) {
              createTest(testType: {name: "Manual"}, steps: $steps, jira: $jira) {
                test { issueId } warnings
              }
            }""", {"jira": {"fields": fields(summary, labels + [identity], product)},
                    "steps": steps})["createTest"]
            if created["warnings"]:
                raise ValueError(created["warnings"])
            desired.add(created["test"]["issueId"])

    summary = prefix + group["summary"]
    if not test_set:
        created = xray("""mutation($jira: JSON!, $ids: [String]) {
          createTestSet(jira: $jira, testIssueIds: $ids) { testSet { issueId } warnings }
        }""", {"jira": {"fields": fields(summary, labels, product)},
                "ids": sorted(desired)})["createTestSet"]
        if created["warnings"]:
            raise ValueError(created["warnings"])
        return

    variables = {"id": test_set["id"]}
    if desired - current:
        result = xray("""mutation($id: String!, $ids: [String]!) {
          addTestsToTestSet(issueId: $id, testIssueIds: $ids) { addedTests warning }
        }""", {**variables, "ids": sorted(desired - current)})["addTestsToTestSet"]
        if result["warning"]:
            raise ValueError(result["warning"])
    obsolete = current.intersection(issue["id"] for issue in existing) - desired
    if obsolete:
        xray("""mutation($id: String!, $ids: [String]!) {
          removeTestsFromTestSet(issueId: $id, testIssueIds: $ids)
        }""", {**variables, "ids": sorted(obsolete)})
    update_fields(jira, test_set, summary, product)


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
    if not any(release["status"] == "in-progress"
               for matches in items.values() for _, release, _ in matches):
        print("No matching QE Epics in in-progress releases.")
        return 0
    configured_sources = active_source_specs(repo)
    resolved_sources = {}
    if args.validated_snapshot is not None:
        resolved_sources = resolve_pr_revisions(repo, configured_sources)
        if revision_fingerprint(repo, resolved_sources) != args.validated_snapshot:
            raise ValueError("Source revisions changed since the Xray preview; rerun Generate PST")
    jira = JiraClient(os.environ["JIRA_CLOUD_ID"], os.environ["JIRA_API_TOKEN"])
    token = post("/authenticate", {"client_id": os.environ["XRAY_CLIENT_ID"],
                                   "client_secret": os.environ["XRAY_CLIENT_SECRET"]})
    if not isinstance(token, str) or not token:
        raise ValueError("Invalid Xray authentication response")

    def xray(query, variables):
        return graphql(token, query, variables)

    failed = False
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
            own_specs = {
                (source_repo_name(item.get("repo")), item.get("branch") or f"feature/{epic}")
                for _, _, item in matches
            }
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
        except (ValueError, OSError, RuntimeError, KeyError, TypeError, subprocess.CalledProcessError) as exc:
            print(f"{epic}: {exc}", file=sys.stderr, flush=True)
            failed = True
    return int(failed)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ValueError, OSError, RuntimeError, KeyError) as exc:
        sys.exit(f"Xray synchronization failed: {exc}")
