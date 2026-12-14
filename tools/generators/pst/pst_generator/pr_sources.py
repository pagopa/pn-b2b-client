"""Resolve configured QA branches to their open PR or integrated source."""

from hashlib import sha256
import json
import os
import subprocess
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .state import source_path


def pr_source(repo, name, branch, repo_paths=None):
    repository = name or repo.name
    token = os.environ["QE_SUIT_TOKEN" if name == "qe_suit" else "GITHUB_TOKEN"]
    filters = {"state": "open", "base": "develop", "head": f"pagopa:{branch}", "per_page": 100}
    headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"}
    page = 1
    match = None
    while True:
        params = urlencode({**filters, "page": page})
        req = Request(f"https://api.github.com/repos/pagopa/{repository}/pulls?{params}", headers=headers)
        with urlopen(req, timeout=30) as response:
            pulls = json.load(response)
            has_next = 'rel="next"' in response.headers.get("Link", "")
        match = next((pr for pr in pulls if (pr["head"].get("repo") or {}).get("full_name")
                      == f"pagopa/{repository}" and pr["head"]["ref"] == branch), None)
        if match or not has_next:
            break
        page += 1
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


def resolve_pr_revisions(repo, configured, repo_paths=None):
    specs = sorted({spec for sources in configured.values() for spec in sources})
    return {spec: pr_source(repo, *spec, repo_paths) for spec in specs}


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
