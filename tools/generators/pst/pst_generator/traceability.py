"""Check changed scenarios on open PRs without assigning them to a work item."""
from collections import Counter
import re

from .collection import (ContentError, active_source_specs, collector_for, develop_revision,
                         semantic_fingerprint, source_path)
from .run_cache import read_yaml, sources


def scenario_key(case):
    # A new Rule heading alone must not bring untouched legacy scenarios into scope.
    return semantic_fingerprint([case.semantic_content["scenario"], case.tags,
                                 case.semantic_content["backgrounds"]])


def changed_findings(collector, base, head):
    paths = collector.git("diff", "--name-only", "--no-renames", "-z", base, head,
                          "--", "*.feature").stdout.split("\0")
    paths = [path for path in paths if path]
    collector.load_blobs((rev, path) for rev in (base, head) for path in paths)
    # Compare as a multiset across changed files so a pure move is not a new test.
    inherited = Counter()
    for path in paths:
        try:
            inherited.update(scenario_key(case) for case in collector.snapshot(base, path))
        except ContentError:
            # The PR may be repairing a malformed file on develop.
            continue
    for path in paths:
        for case in collector.snapshot(head, path):
            key = scenario_key(case)
            if inherited[key]:
                inherited[key] -= 1
                continue
            tags = [t for t in case.tags if t.lower().startswith("@work-item")]
            if tags and all(re.fullmatch(r"@work-item:QA-[1-9][0-9]*", t) for t in tags):
                continue
            yield {"path": path, "scenario": case.semantic_content["scenario"]["name"],
                   "reason": "malformed" if tags else "missing", "manual": "@manual" in case.tags}


def check_branches(repo, config, resolved, paths, issues):
    pattern = read_yaml(config).get("input", {}).get("id_pattern", r"\[([^\]]+)\]")
    checked = {}
    diagnostics = {}
    for epic, primary in active_source_specs(repo, primary_only=True).items():
        for spec in primary:
            name, _ = spec
            branch, head, open_pr = resolved[spec]
            if not open_pr or branch == "develop":
                continue
            collector = collector_for(source_path(repo, name, paths), pattern)
            sources(collector.repo, [head])
            if spec not in checked:
                develop = develop_revision(collector.repo)
                base = collector.git("merge-base", develop, head).stdout.strip()
                try:
                    checked[spec] = list(changed_findings(collector, base, head))
                except ContentError as exc:
                    checked[spec] = exc
            findings = checked[spec]
            if isinstance(findings, ContentError):
                issues.setdefault(epic, str(findings))
                continue
            for finding in findings:
                diagnostics.setdefault(epic, []).append(
                    dict(finding, repository=name or repo.name, branch=branch))
    return diagnostics
