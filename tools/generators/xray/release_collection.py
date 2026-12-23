"""Collect manual Xray previews from the same release sources as the PST."""

from pathlib import Path
import sys

from gherkin.errors import CompositeParserException

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pst"))
from pst_generator.collection import (CollectionError, ContentError, ScenarioCollector, collector_for,
                                      active_source_specs, collect_from_sources,
                                      referenced_epics, secondary_bases, semantic_fingerprint, validate_qa_epic)
from pst_generator.run_cache import cached, read_yaml
from pst_generator.core import scenario_content
from pst_generator.state import source_path

from preview import manual_steps, parse_document, preview


parsed_document = cached(parse_document)


def matches_integrated(test, scenario):
    if scenario["name"] != test["summary"]:
        return False
    try:
        return manual_steps(scenario) == test["steps"]
    except ValueError:
        # A PR can be fixing an unconvertible definition on develop.
        return False


def manual_preview(collector, content, epic, base, path, unassigned=None):
    remaining = collector.inherited(base, path)

    def inherited(feature, scenario):
        fingerprint = semantic_fingerprint(scenario_content(feature, scenario))
        if not remaining[fingerprint]:
            return False
        remaining[fingerprint] -= 1
        return True

    return preview(content, document=parsed_document(content), target_epic=epic, inherited=inherited if remaining else None, unassigned=unassigned)


def collect_release(repo: Path, qa_epic: str | None = None,
                    repo_paths: dict[str, Path] | None = None, *,
                    source_specs: dict[str, list[tuple[str, str]]] | None = None,
                    commits: dict[tuple[str, str], str] | None = None) -> dict:
    """Return one complete Test Set preview per active QA Epic."""
    repo = repo.resolve()
    specs_by_epic = active_source_specs(repo) if source_specs is None else source_specs
    if qa_epic is not None:
        validate_qa_epic(qa_epic)
        if qa_epic not in specs_by_epic:
            raise CollectionError(f"No active QA Epic {qa_epic!r} was found")
        specs_by_epic = {qa_epic: specs_by_epic[qa_epic]}

    config = read_yaml(repo / "tools/generators/pst/config.yaml")
    pattern = config.get("input", {}).get("id_pattern", r"\[([^\]]+)\]")
    collectors = {}
    parsed_files = {}
    test_sets = []
    primaries = active_source_specs(repo, primary_only=True)
    for epic, specs in specs_by_epic.items():
        unassigned = []
        bases = secondary_bases(repo, specs, primaries.get(epic, specs), repo_paths, commits)
        # Validate manual cases at every source head before the PST index can
        # omit a case without an ID, work-item tag, or supported location.
        for name, branch in specs:
            source_repo = source_path(repo, name, repo_paths)
            collector = collectors[source_repo] = collector_for(source_repo, pattern)
            commit = commits[name, branch] if commits is not None else collector.resolve(branch)
            base = bases.get((name, branch))
            if base == commit:
                continue
            found = collector.git("grep", "-l", "-z", "-F", "@manual", commit,
                                  "--", "*.feature", allowed=(0, 1)).stdout
            paths = []
            for entry in found.split("\0"):
                if not entry:
                    continue
                # With a tree argument, Git prefixes each pathname with that tree.
                tree, separator, path = entry.partition(":")
                if not separator or tree != commit or not path:
                    raise CollectionError(f"Unexpected git grep pathname for {commit}: {entry!r}")
                paths.append(path)
            for path in collector.changed_paths(commit, base, paths):
                key = (epic, source_repo, commit, base, path)
                if key not in parsed_files:
                    content = collector.git("show", f"{commit}:{path}").stdout
                    try:
                        parsed_files[key] = manual_preview(
                            collector, content, epic, base, path,
                            unassigned if base and branch != "develop" else None)
                    except (ValueError, CompositeParserException) as exc:
                        # A broken file on another PR must not suppress all other
                        # Epics. Keep the deletion guard even if no tag can be read.
                        if isinstance(exc, CompositeParserException):
                            owners = referenced_epics(content)
                            secondary = base and branch != "develop"
                            if epic not in owners and (owners or secondary):
                                unassigned.append(path)
                                continue
                        raise ContentError(f"Invalid manual feature {name or repo.name} "
                                              f"{branch}:{path}: {exc}") from exc
        cases = collect_from_sources(repo, epic, specs, pattern, repo_paths, commits=commits, bases=bases)
        tests = []
        non_manual_ids = []
        # Compare individual scenarios, even when several share one changed file.
        integrated = {}
        if commits is not None:
            for name in {name for name, branch in specs if branch != "develop"}:
                collector = collectors[source_path(repo, name, repo_paths)]
                revision = commits.get((name, "develop")) or collector.resolve("develop")
                for previous, _ in collector.index(revision).get(epic, []):
                    scenario = previous.semantic_content["scenario"]
                    if "@manual" in {tag["name"] for tag in scenario.get("tags", [])}:
                        integrated.setdefault((name, previous.test_id), []).append(scenario)
        for case in cases:
            if "@manual" not in {tag["name"] for tag in case.semantic_content["scenario"].get("tags", [])}:
                non_manual_ids.append(case.test_id)
                continue
            source = case.sources[0]
            name = "" if source["repo"] == repo.name else source["repo"]
            source_repo = source_path(repo, name, repo_paths)
            base = bases.get((name, source["branch"]))
            key = (epic, source_repo, source["commit"], base, source["path"])
            document = parsed_files[key]
            selected = [test for group in (document or {}).get("test_sets", [])
                        if group["qa_epic"] == epic
                        for test in group["tests"] if test["scenario_id"] == case.test_id]
            if len(selected) != 1:
                raise ContentError(f"Expected one manual scenario {epic} · {case.test_id} "
                                      f"in {source['commit']}:{source['path']}; found {len(selected)}")
            test = dict(selected[0])
            test["sources"] = [
                {"repository": entry["repo"], "branch": entry["branch"],
                 "path": entry["path"], "commit": entry["commit"]}
                for entry in case.sources
            ]
            test["source"] = test["sources"][0]
            if commits is not None:
                test["draft"] = True
                for entry in test["sources"]:
                    repo_name = "" if entry["repository"] == repo.name else entry["repository"]
                    prior = integrated.get((repo_name, case.test_id), [])
                    if entry["branch"] == "develop" or any(
                        matches_integrated(test, old)
                        for old in prior
                    ):
                        test["draft"] = False
                        break
            tests.append(test)
        test_sets.append({**({"unassigned": unassigned} if unassigned else {}),
                          "type": "Test Set", "qa_epic": epic,
                          "summary": f"Test manuali {epic}", "labels": [epic],
                          "non_manual_ids": non_manual_ids,
                          "tests": sorted(tests, key=lambda test: test["scenario_id"])})
    return {"test_sets": test_sets}
