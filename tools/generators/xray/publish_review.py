"""Write one reviewable Xray conversion report per active QA Epic."""

import argparse
import os
from pathlib import Path
import re
import sys

from release_collection import (CollectionError, ScenarioCollector,
                                active_source_specs, collect_release, source_path)
from preview import review_report
from pst_generator.pr_sources import branches_for_sources, pinned_commits, resolve_pr_revisions, revision_fingerprint


def publish(repo: Path, output: Path, source_repo: str = "", branch: str = "",
            sha: str = "", *, use_pr_sources: bool = False) -> int:
    repo = repo.resolve()
    output.mkdir(parents=True, exist_ok=True)
    sources = active_source_specs(repo)
    trigger_error = None
    if any((source_repo, branch, sha)):
        if not all((source_repo, branch, sha)) or not re.fullmatch(r"[0-9a-f]{40}", sha):
            raise CollectionError("Trigger requires repository, branch, and a 40-character commit SHA")
        checkout = source_path(repo, "" if source_repo == repo.name else source_repo, None)
        actual = ScenarioCollector(checkout, "").resolve(branch)
        if actual != sha:
            trigger_error = (f"Source branch {source_repo}:{branch} moved: "
                             f"triggered at {sha}, now at {actual}")
    commits = None
    if use_pr_sources and not trigger_error:
        resolved = resolve_pr_revisions(repo, sources)
        sources = branches_for_sources(sources, resolved)
        commits = pinned_commits(resolved)
    trigger = (f"{source_repo}:{branch} at `{sha}`" if sha else "manual run from develop")
    failures = []
    summary = ["## Xray review", ""]
    for epic in sources:
        destination = output / f"xray_{epic}.md"
        try:
            if trigger_error:
                raise CollectionError(trigger_error)
            result = collect_release(repo, epic, source_specs=sources, commits=commits)
            report, _ = review_report(result)
            content = (f"# Xray review for {epic}\n\nTriggered by {trigger}.\n\n"
                       "The source commit of each Test is shown below. This is a preview; "
                       "no Jira item was created.\n\n" + report + "\n")
            repository = os.environ.get("GITHUB_REPOSITORY", "pagopa/pn-b2b-client")
            summary.append(f"- {epic}: [review](https://github.com/{repository}/blob/pst-output/xray_{epic}.md) "
                           f"({sum(len(group['tests']) for group in result['test_sets'])} manual Tests)")
        except (CollectionError, ValueError) as exc:
            failures.append(epic)
            content = (f"# Xray review for {epic}\n\nTriggered by {trigger}.\n\n"
                       f"Generation failed; no conversion is available for this run.\n\n```text\n{exc}\n```\n")
            summary.append(f"- {epic}: [review failed](https://github.com/{os.environ.get('GITHUB_REPOSITORY', 'pagopa/pn-b2b-client')}/blob/pst-output/xray_{epic}.md) — {exc}")
        if not destination.exists() or destination.read_text(encoding="utf-8") != content:
            destination.write_text(content, encoding="utf-8")
    message = "\n".join(summary) + "\n"
    print(message)
    if path := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(path, "a", encoding="utf-8") as stream:
            stream.write(message)
    if use_pr_sources and not trigger_error and not failures:
        if path := os.environ.get("GITHUB_OUTPUT"):
            with open(path, "a", encoding="utf-8") as stream:
                stream.write(f"validated_snapshot={revision_fingerprint(repo, resolved)}\n")
    return int(bool(failures))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--source-repo", default="")
    parser.add_argument("--branch", default="")
    parser.add_argument("--sha", default="")
    parser.add_argument("--resolve-pr-sources", action="store_true")
    args = parser.parse_args()
    try:
        return publish(args.repo, args.output_dir, args.source_repo, args.branch, args.sha,
                       use_pr_sources=args.resolve_pr_sources)
    except CollectionError as exc:
        print(exc, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
