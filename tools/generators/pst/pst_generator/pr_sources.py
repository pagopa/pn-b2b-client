"""Resolve configured QA branches to their open PR or integrated source."""

import json
import os
import subprocess
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from .state import source_path


def pr_source(repo, name, branch, repo_paths=None):
    repository = name or repo.name
    token = os.environ["QE_SUIT_TOKEN" if name == "qe_suit" else "GITHUB_TOKEN"]
    params = urlencode({"state": "open", "base": "develop", "head": f"pagopa:{branch}"})
    req = Request(f"https://api.github.com/repos/pagopa/{repository}/pulls?{params}",
                  headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"})
    with urlopen(req, timeout=30) as response:
        pulls = json.load(response)
    matching = [pr for pr in pulls if (pr["head"].get("repo") or {}).get("full_name")
                == f"pagopa/{repository}" and pr["head"]["ref"] == branch]
    draft = bool(matching)
    selected = branch if draft else "develop"
    checkout = source_path(repo, name, repo_paths)
    ref = f"refs/remotes/origin/{selected}"
    commit = subprocess.check_output(
        ["git", "-C", str(checkout), "rev-parse", "--verify", f"{ref}^{{commit}}"], text=True
    ).strip()
    if draft and commit != matching[0]["head"]["sha"]:
        raise ValueError(f"{repository}/{branch}: PR head changed during checkout; retry")
    return selected, commit, draft


def resolve_pr_sources(repo, configured, repo_paths=None):
    resolved = {}
    for specs in configured.values():
        for name, branch in specs:
            if (name, branch) not in resolved:
                selected, _, _ = pr_source(repo, name, branch, repo_paths)
                resolved[name, branch] = (name, selected)
    return {epic: sorted({resolved[spec] for spec in specs})
            for epic, specs in configured.items()}
