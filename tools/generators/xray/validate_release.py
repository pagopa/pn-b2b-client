"""Validate manual Xray conversions and pin the source snapshot for synchronization."""

import argparse
import json
import os
from pathlib import Path
import re

from issues import publish
from release_collection import (CollectionError, ContentError, ScenarioCollector,
                                active_source_specs, collect_release, source_path)
from pst_generator.run_cache import phase
from pst_generator.pr_sources import branches_for_sources, pinned_commits, resolve_pr_revisions, revision_fingerprint


def write_summary(lines):
    message = "\n".join(["## Validazione Xray", "", *lines]) + "\n"
    print(message)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(message)


@phase("Validazione Xray")
def validate(repo: Path, source_repo: str = "", branch: str = "",
             sha: str = "", *, use_pr_sources: bool = False) -> int:
    repo = repo.resolve()
    sources = active_source_specs(repo)
    if any((source_repo, branch, sha)):
        if not all((source_repo, branch, sha)) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise CollectionError("Trigger requires repository, branch, and a 40-character commit SHA")
        checkout = source_path(repo, "" if source_repo == repo.name else source_repo, None)
        actual = ScenarioCollector(checkout, "").resolve(branch)
        if actual != sha:
            raise CollectionError(f"Source branch {source_repo}:{branch} moved: "
                                  f"triggered at {sha}, now at {actual}")
    commits = None
    if use_pr_sources:
        resolved = resolve_pr_revisions(repo, sources)
        sources = branches_for_sources(sources, resolved)
        commits = pinned_commits(resolved)
    report = os.getenv("PST_VALIDATION_FILE") if use_pr_sources else None
    issues = {}
    if report:
        pst = json.loads(Path(report).read_text(encoding="utf-8"))
        snapshot = revision_fingerprint(repo, resolved)
        if pst["snapshot"] != snapshot:
            raise ValueError("Source revisions changed since PST generation; retry")
        issues = {key: ("PST", reason) for key, reason in pst["issues"].items()}
        trace = pst.get("trace", {})
        for epic, findings in trace.items():
            if any(item["manual"] for item in findings):
                issues.setdefault(epic, ("Validazione Xray", "Verifica i tag @work-item degli scenari manuali"))
    failures = []
    tests = steps = with_tests = 0
    for epic in sources:
        if epic in issues:
            continue
        try:
            result = collect_release(repo, epic, source_specs=sources, commits=commits)
            manual = [test for group in result["test_sets"] for test in group["tests"]]
            tests += len(manual)
            steps += sum(len(test["steps"]) for test in manual)
            if manual:
                with_tests += 1
        except (CollectionError, ValueError) as exc:
            if report:
                if not isinstance(exc, ContentError):
                    raise
                issues[epic] = ("Validazione Xray", str(exc))
            else:
                failures.append(f"{epic}: {exc}")
    summary = [f"Epiche esaminate: {len(sources)} · Con test manuali: {with_tests} · "
               f"Test manuali: {tests} · Step: {steps} · Errori: {len(failures) + len(issues)}"]
    for failure in failures:
        summary.append("")
        summary.extend("    " + line for line in failure.splitlines())
    if report:
        summary.extend(publish(issues, sources.keys() - issues.keys(), snapshot, trace))
        write_summary(summary)
        return 0
    write_summary(summary)
    if use_pr_sources and not failures:
        if path := os.environ.get("GITHUB_OUTPUT"):
            with open(path, "a", encoding="utf-8") as stream:
                stream.write(f"validated_snapshot={revision_fingerprint(repo, resolved)}\n")
    return int(bool(failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--source-repo", default="")
    parser.add_argument("--branch", default="")
    parser.add_argument("--sha", default="")
    parser.add_argument("--resolve-pr-sources", action="store_true")
    args = parser.parse_args()
    try:
        return validate(args.repo, args.source_repo, args.branch, args.sha,
                        use_pr_sources=args.resolve_pr_sources)
    except (CollectionError, ValueError) as exc:
        write_summary(["Validazione interrotta", "", *("    " + line for line in str(exc).splitlines())])
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
