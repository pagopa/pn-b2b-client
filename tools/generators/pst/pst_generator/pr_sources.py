"""Resolve configured QA branches to their open PR or integrated source."""

from hashlib import sha256
import json
import os
import subprocess
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from .collection import CollectionError, source_path


def github_request(repository, endpoint):
    token = os.environ["QE_SUIT_TOKEN" if repository == "qe_suit" else "GITHUB_TOKEN"]
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    return Request(f"https://api.github.com/{endpoint}", headers=headers)


def github_pages(repository, endpoint, **filters):
    page = 1
    while True:
        params = urlencode({**filters, "per_page": 100, "page": page})
        req = github_request(repository, f"repos/pagopa/{repository}/{endpoint}?{params}")
        with urlopen(req, timeout=30) as response:
            items = json.load(response)
            has_next = 'rel="next"' in response.headers.get("Link", "")
        yield from items
        if not has_next:
            return
        page += 1


def find_pull(repository, branch, state):
    latest = None
    for pr in github_pages(repository, "pulls", state=state, base="develop", head=f"pagopa:{branch}"):
        head = pr["head"]
        if (head.get("repo") or {}).get("full_name") != f"pagopa/{repository}" or head["ref"] != branch:
            continue
        if state == "open":
            return pr
        # GitHub returns UTC timestamps, but pages are not sorted by merge time.
        if pr.get("merged_at") and (latest is None or pr["merged_at"] > latest["merged_at"]):
            latest = pr
    return latest


def approved_reviewers(pull, profiles):
    if not pull:
        return []
    repository, number = pull
    decisions = {}
    try:
        for review in github_pages(repository, f"pulls/{number}/reviews"):
            login = (review.get("user") or {}).get("login")
            if login and review["state"] in {"APPROVED", "CHANGES_REQUESTED", "DISMISSED"}:
                decisions[login] = review["state"]
    except (OSError, ValueError) as exc:
        raise CollectionError(f"Cannot read reviews for {repository}#{number}: {exc}") from exc
    names = []
    for login, decision in decisions.items():
        if decision != "APPROVED":
            continue
        if login not in profiles:
            try:
                with urlopen(github_request(repository, f"users/{quote(login, safe='')}"), timeout=10) as response:
                    profiles[login] = (json.load(response).get("name") or "").strip() or login
            except (OSError, ValueError):
                profiles[login] = login
        names.append(profiles[login])
    return names


def pr_source(repo, name, branch, repo_paths=None, *, pulls=None):
    repository = name or repo.name
    match = find_pull(repository, branch, "open")
    if pulls is not None:
        source = match or find_pull(repository, branch, "closed")
        if source:
            pulls[name, branch] = repository, source["number"]
    return selected_revision(repo, name, branch, match["head"]["sha"] if match else None, repo_paths)


def selected_revision(repo, name, branch, pr_head, repo_paths=None):
    """Pin the remote revision selected by a verified PR lookup."""
    draft = pr_head is not None
    selected = branch if draft else "develop"
    checkout = source_path(repo, name, repo_paths)
    ref = f"refs/remotes/origin/{selected}"
    commit = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "--verify", f"{ref}^{{commit}}"], text=True
    ).strip()
    if draft and commit != pr_head:
        raise ValueError(f"{name or repo.name}/{branch}: PR head changed during checkout; retry")
    return selected, commit, draft


def resolve_pr_sources(repo, configured, repo_paths=None):
    resolved = resolve_pr_revisions(repo, configured, repo_paths)
    return branches_for_sources(configured, resolved)


def branches_for_sources(configured, resolved):
    return {epic: sorted({(name, resolved[name, branch][0]) for name, branch in specs})
            for epic, specs in configured.items()}


def resolve_pr_revisions(repo, configured, repo_paths=None, *, pulls=None):
    specs = sorted({spec for sources in configured.values() for spec in sources})
    return {spec: pr_source(repo, *spec, repo_paths, pulls=pulls) for spec in specs}


def pinned_commits(resolved):
    return {(name, selected): commit for (name, _), (selected, commit, _) in resolved.items()}


def revision_fingerprint(repo, resolved):
    head = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"], text=True).strip()
    # The merge-base of a secondary PR can change even when its head does not.
    develop = {}
    for name in sorted({name for name, _ in resolved}):
        checkout = source_path(repo, name, None)
        develop[name] = subprocess.check_output(
            ["git", "-C", str(checkout), "rev-parse", "--verify", "refs/remotes/origin/develop^{commit}"],
            text=True).strip()
    payload = json.dumps([head, develop, sorted(resolved.items())], separators=(",", ":"))
    return sha256(payload.encode()).hexdigest()
