import argparse
from datetime import date
import json
import os
import subprocess
import sys
from urllib.parse import quote
from pathlib import Path

from .run_cache import phase, read_yaml

from .core import parse_test_cases
from .traceability import check_branches
from .collection import (ScenarioCollector, CollectionError, ContentError, active_source_specs,
                         collect_from_sources, read_release_manifest, secondary_bases, validate_qa_epic)
from release_repositories import without_branch
from .markdown import render_document
from .pr_sources import (approved_reviewers, branches_for_sources, pinned_commits,
                        resolve_pr_revisions, revision_fingerprint)
from .jira import issue_metadata
from .state import digest, document_fingerprint, input_fingerprint, is_current, matches_state, save_state, source_path, version_history


def generate_pst(repo: Path, qa_epic: str, branch: str | list[str], config_path: Path,
                 collector: ScenarioCollector | None = None,
                 output_dir: Path | None = None, cases: list | None = None,
                 jira_base_url: str = '', jira_statuses: dict[str, str] | None = None,
                 versions: list[dict] | None = None,
                 missing_sources: list[tuple[str, str]] | None = None,
                 reviewers: list[str] | None = None) -> int:
    validate_qa_epic(qa_epic)
    config = read_yaml(config_path)
    input_config = config.get("input", {})
    pattern = input_config.get("id_pattern", r"\[([^\]]+)\]")
    output_config = config.get("output", {})
    if cases is None:
        collector = collector or ScenarioCollector(repo, pattern)
        cases = collector.with_last_change_authors(
            collector.collect(qa_epic, [branch] if isinstance(branch, str) else branch))
    if not cases:
        raise CollectionError(f"No scenarios tagged @work-item:{qa_epic} were found in the configured sources")
    document = render_document(
        cases,
        config.get("business_terms", {}),
        config.get("value_terms", {}),
        config.get("status_terms", {}),
        output_config.get("include_technical_codes", False),
        output_config.get("layout", "cards"),
        output_config.get("technical_details", "none"),
        qa_epic=qa_epic, reviewers=reviewers,
        releases=release_metadata_for_qa_epic(repo, qa_epic),
        work_item_ids=work_item_ids_for_qa_epic(repo, qa_epic),
        excluded_fields=output_config.get("exclude_fields", []),
        field_value_phrases=config.get("field_value_phrases", {}),
        step_phrases=config.get("step_phrases", []),
        jira_base_url=jira_base_url, jira_statuses=jira_statuses, versions=versions,
    )
    if missing_sources:
        document += '\n<details>\n<summary>Warning: fonti mancanti</summary>\n\n'
        document += 'La raccolta potrebbe essere incompleta: i seguenti branch non sono disponibili.\n\n'
        for name, branch in missing_sources:
            document += f'- `{name or "pn-b2b-client"}` / `{branch}`\n'
        document += '\n</details>\n'
    source_count = sum(len(case.sources) for case in cases)
    document += f"\n<details>\n<summary>Fonti ({source_count})</summary>\n\n"
    for case in cases:
        for source in case.sources:
            repository = source.get('repo') or repo.resolve().name
            github_repo = "qe_suit" if repository == "qe_suit" else "pn-b2b-client"
            url = f"https://github.com/pagopa/{github_repo}/blob/{source['commit']}/{quote(source['path'])}"
            label = source['path'].replace('`', '&#96;').replace('\n', ' ')
            document += (f"- `{case.test_id}` · `{source.get('repo', repo.resolve().name)}` / "
                         f"`{source['branch']}` · `{source['commit']}` · [`{label}`]({url})\n")
    document += "\n</details>\n"
    output = (output_dir if output_dir is not None else repo / "pst") / f"pst_{qa_epic}.md"
    output.parent.mkdir(parents=True, exist_ok=True)
    if not output.exists() or output.read_text(encoding="utf-8") != document:
        output.write_text(document, encoding="utf-8")
    print(f"Generated {output} with {len(cases)} scenario(s)")
    return len(cases)


def release_metadata_for_qa_epic(repo: Path, qa_epic: str) -> list[dict]:
    releases = []
    for path in sorted(repo.glob('releases/**/*.yaml')) + sorted(repo.glob('releases/**/*.yml')):
        release = read_release_manifest(path)
        if release.get('status') == 'in-progress' and any(
                item.get('qa_epic') == qa_epic and not without_branch(item) for item in release.get('work-items', [])):
            releases.append({'version': release.get('version') or path.stem,
                             'product': release.get('product') or path.parent.name.upper(),
                             'status': release['status'],
                             'resources': sorted({resource['name'].strip()
                                for item in release.get('work-items', []) if item.get('qa_epic') == qa_epic and not without_branch(item)
                                for resource in item.get('resources') or []
                                if isinstance(resource, dict) and isinstance(resource.get('name'), str)
                                and resource['name'].strip()}),
                             'fix_version': release.get('fix_version')})
    return releases


def work_item_ids_for_qa_epic(repo: Path, qa_epic: str) -> list[str]:
    ids = []
    for path in sorted(repo.glob("releases/**/*.yaml")) + sorted(repo.glob("releases/**/*.yml")):
        release = read_release_manifest(path)
        if release.get("status") != "in-progress":
            continue
        ids.extend(item["id"] for item in release.get("work-items", []) if item.get("qa_epic") == qa_epic and item.get("id") and not without_branch(item))
    return sorted(set(ids))


def discover_active_releases(repo: Path, ref: str | None) -> int:
    if ref:
        current = subprocess.run(["git", "-C", str(repo), "branch", "--show-current"],
                                 check=True, capture_output=True, text=True).stdout.strip()
        if current != ref:
            raise CollectionError(f"Repository is on '{current}', expected '{ref}'")
    sources = active_source_specs(repo)
    failed = False
    for epic, specs in sources.items():
        print(f"{epic}: {', '.join(f'{name or repo.name}:{branch}' for name, branch in specs)}")
        try:
            for case in collect_from_sources(repo, epic, specs, r"\[([^\]]+)\]"):
                print(f"  - {case.test_id}")
        except CollectionError as exc:
            print(str(exc), file=sys.stderr)
            failed = True
    return int(failed)


def generate_active(repo: Path, config: Path,
                    output_dir: Path | None = None,
                    repo_paths: dict[str, Path] | None = None,
                    use_state: bool = False,
                    selected_sources: dict[str, list[tuple[str, str]]] | None = None,
                    missing_branch_is_error: bool = False, *,
                    commits: dict[tuple[str, str], str] | None = None,
                    pulls: dict | None = None, issues=None) -> int:
    """Generate independent PSTs, preserving the existing output on conflicts."""
    settings = read_yaml(config)
    collector = ScenarioCollector(repo, settings.get("input", {}).get("id_pattern", r"\[([^\]]+)\]"))
    results = []
    failed = False
    destination = output_dir if output_dir is not None else repo / 'pst'
    for legacy_html in destination.glob('pst_*.html'):
        legacy_html.unlink()
    profiles = {}
    primaries = active_source_specs(repo, primary_only=True)
    for epic, specs in (selected_sources if selected_sources is not None else active_source_specs(repo)).items():
        if issues is not None and epic in issues:
            results.append(f"- {epic}: PST non aggiornato.")
            continue
        try:
            available, missing = [], []
            for name, branch in specs:
                checkout = source_path(repo, name, repo_paths)
                if not checkout.is_dir():
                    raise CollectionError(f"Repository '{name}' not found at {checkout}")
                try:
                    if commits is None:
                        ScenarioCollector(checkout, '').resolve(branch)
                    available.append((name, branch))
                except CollectionError as exc:
                    if 'not found (local or origin)' not in str(exc):
                        raise
                    missing.append((name, branch))
            if not available:
                if missing_branch_is_error:
                    failed = True
                existing = (destination / f'pst_{epic}.md').is_file()
                outcome = 'PST esistente conservato' if existing else 'PST non generato'
                results.append(f"- {epic}: {outcome}, branch mancante: " +
                               ', '.join(f'{name or "pn-b2b-client"}/{branch}' for name, branch in missing))
                continue
            warning = ('; warning: branch mancanti: ' + ', '.join(
                f'{name or "pn-b2b-client"}/{branch}' for name, branch in missing)) if missing else ''
            primary = primaries.get(epic, specs)
            if selected_sources and commits is None and len(specs) == 1:
                primary = specs  # explicit single-branch CLI override
            bases = secondary_bases(repo, available, primary, repo_paths, commits)
            fingerprint = input_fingerprint(repo, config, epic, available, repo_paths, missing,
                                            commits=commits, bases=bases)
            reviewers = None
            if pulls is not None:
                reviewers = sorted({person for spec in primary
                                    for person in approved_reviewers(pulls.get(spec), profiles)})
            document = document_fingerprint(repo, config, epic, missing, reviewers)
            if (use_state and is_current(destination, epic, fingerprint)
                    and matches_state(destination, epic, 'document', document)):
                results.append(f"- {epic}: invariato{warning}")
                continue
            cases = collect_from_sources(repo, epic, available, collector.pattern, repo_paths, commits=commits, bases=bases)
            if not cases and missing:
                existing = (destination / f'pst_{epic}.md').is_file()
                outcome = 'PST esistente conservato' if existing else 'PST non generato'
                results.append(f'- {epic}: {outcome}, nessuno scenario nelle fonti disponibili{warning}')
                continue
            if (not cases and commits is not None and not missing_branch_is_error
                    and not (destination / f'pst_{epic}.md').is_file()):
                results.append(f'- {epic}: PST non ancora disponibile, nessuno scenario associato alla Epic')
                continue
            scenarios = digest(json.dumps(
                [(case.test_id, case.semantic_content, case.contributors, case.last_change_authors,
                  *([case.rule_occurrence] if case.rule_occurrence else []),
                  [(s.get('repo'), s['branch'], s['path']) for s in case.sources]) for case in cases],
                sort_keys=True, ensure_ascii=False).encode('utf-8'))
            if (use_state and
                    matches_state(destination, epic, 'scenarios', scenarios) and
                    matches_state(destination, epic, 'document', document)):
                save_state(destination, epic, fingerprint, scenarios, document,
                           version_history(destination, epic))
                results.append(f"- {epic}: invariato (scenari invariati){warning}")
                continue
            versions = version_history(destination, epic)
            description = 'Prima generazione' if not versions else 'Aggiornamento del PST'
            versions.append({'version': len(versions) + 1, 'date': date.today().strftime('%d/%m/%Y'),
                             'description': description})
            jira_base_url, jira_statuses, jira_warning = issue_metadata(
                [epic, *work_item_ids_for_qa_epic(repo, epic)])
            count = generate_pst(repo, epic, [], config, collector, output_dir, cases,
                                 jira_base_url, jira_statuses, versions, missing, reviewers)
            save_state(destination, epic, fingerprint, scenarios, document, versions)
            results.append(f"- {epic}: generato ({count} scenari)" +
                           (f"; {jira_warning}" if jira_warning else "") + warning)
        except CollectionError as exc:
            if "not found (local or origin)" in str(exc):
                if missing_branch_is_error:
                    failed = True
                existing = (destination / f"pst_{epic}.md").is_file()
                outcome = "PST esistente conservato" if existing else "PST non generato"
                results.append(f"- {epic}: {outcome}, branch mancante: {exc}")
                continue
            if issues is not None and isinstance(exc, ContentError):
                issues[epic] = str(exc)
                results.append(f"- {epic}: PST non aggiornato.")
                continue
            failed = True
            results.append(f"- {epic}: ERRORE\n\n```text\n{exc}\n```\n")
            print(str(exc), file=sys.stderr)
    summary = "## Generazione PST\n\n" + ("\n".join(results) or "Nessuna QA Epic con PST previsto nelle release in corso.") + "\n"
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as stream:
            stream.write(summary)
    return int(failed)


@phase("PST")
def main() -> int:
    if len(sys.argv) > 1 and sys.argv[1] == "generate-all":
        parser = argparse.ArgumentParser(description="Generate PSTs for all active releases")
        parser.add_argument("generate-all")
        parser.add_argument("--repo", type=Path, required=True)
        parser.add_argument("--output-dir", type=Path, help="Output directory (default: <repo>/pst)")
        parser.add_argument("--config", type=Path, default=Path("config.yaml"))
        parser.add_argument("--use-state", action="store_true", help="Reuse intact PSTs with matching inputs")
        parser.add_argument("--resolve-pr-sources", action="store_true")
        parser.add_argument("--source-repo", action="append", default=[], metavar="NAME=PATH",
                            help="Override the local path of a named source repository")
        args = parser.parse_args()
        paths = {}
        for override in args.source_repo:
            name, separator, path = override.partition('=')
            if not separator or not name or not path:
                parser.error("--source-repo requires NAME=PATH")
            paths[name] = Path(path)
        sources = commits = pulls = None
        if args.resolve_pr_sources:
            configured = active_source_specs(args.repo)
            pulls = {}
            resolved = resolve_pr_revisions(args.repo, configured, paths, pulls=pulls)
            sources = branches_for_sources(configured, resolved)
            commits = pinned_commits(resolved)
        report = os.getenv("PST_VALIDATION_FILE") if args.resolve_pr_sources else None
        issues = {} if report else None
        if report:
            trace = check_branches(args.repo, args.config, resolved, paths, issues)
        result = generate_active(args.repo, args.config, args.output_dir, paths, args.use_state,
                                 selected_sources=sources, commits=commits, pulls=pulls, issues=issues)
        if report and not result:
            if issues or trace:
                print("Dettagli nello step Report Scenario Quality Issues:", ", ".join(sorted(issues.keys() | trace.keys())))
            Path(report).write_text(json.dumps({"snapshot": revision_fingerprint(args.repo, resolved),
                                               "issues": issues, "trace": trace}), encoding="utf-8")
        return result

    if len(sys.argv) > 1 and sys.argv[1] == "discover":
        parser = argparse.ArgumentParser(description="Inspect active releases and QA Epics")
        parser.add_argument("discover")
        parser.add_argument("--repo", type=Path, required=True)
        parser.add_argument("--ref", default=None)
        args = parser.parse_args()
        return discover_active_releases(args.repo, args.ref)

    if len(sys.argv) > 1 and sys.argv[1] == "generate":
        parser = argparse.ArgumentParser(description="Generate a PST for a QA Epic")
        parser.add_argument("generate")
        parser.add_argument("--repo", type=Path, required=True)
        parser.add_argument("--output-dir", type=Path, help="Output directory (default: <repo>/pst)")
        parser.add_argument("--qa-epic", required=True)
        parser.add_argument("--branch", help="Optional branch override for local debugging")
        parser.add_argument("--source-repo", action="append", default=[], metavar="NAME=PATH",
                            help="Override the local path of a named source repository")
        parser.add_argument("--config", type=Path, default=Path("config.yaml"))
        args = parser.parse_args()
        skipped = set()
        configured = active_source_specs(args.repo, skipped=skipped)
        if args.qa_epic in skipped and args.qa_epic not in configured:
            print(f'{args.qa_epic}: attività senza branch, PST non previsto.')
            return 0
        specs = [('', args.branch)] if args.branch else configured.get(args.qa_epic, [])
        if not specs:
            raise CollectionError(f"No active QA Epic '{args.qa_epic}' was found")
        paths = {}
        for override in args.source_repo:
            name, separator, path = override.partition('=')
            if not separator or not name or not path:
                parser.error("--source-repo requires NAME=PATH")
            paths[name] = Path(path)
        print(f"Fonti configurate per {args.qa_epic}: {specs}")
        return generate_active(args.repo, args.config, args.output_dir, paths,
                               selected_sources={args.qa_epic: specs}, missing_branch_is_error=True)

    parser = argparse.ArgumentParser(description="Generate a PST Markdown document from a Gherkin scenario")
    parser.add_argument("feature", type=Path)
    parser.add_argument("-c", "--config", type=Path, default=Path("config.yaml"))
    parser.add_argument("-o", "--output", type=Path, default=Path("pst.md"))
    args = parser.parse_args()

    config = read_yaml(args.config)
    pattern = config.get("input", {}).get("id_pattern", r"\[([^\]]+)\]")
    business_terms = config.get("business_terms", {})
    value_terms = config.get("value_terms", {})
    status_terms = config.get("status_terms", {})
    output_config = config.get("output", {})
    include_technical_codes = output_config.get("include_technical_codes", False)
    layout = output_config.get("layout", "cards")
    technical_details = output_config.get("technical_details", "none")
    tests = parse_test_cases(args.feature.read_text(encoding="utf-8"), pattern)
    args.output.write_text(
        render_document(
            tests,
            business_terms,
            value_terms,
            status_terms,
            include_technical_codes,
            layout,
            technical_details,
            excluded_fields=output_config.get("exclude_fields", []),
            field_value_phrases=config.get("field_value_phrases", {}),
            step_phrases=config.get("step_phrases", []),
        ),
        encoding="utf-8",
    )
    print(f"Generated {args.output} for {len(tests)} test case(s)")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except CollectionError as exc:
        print(str(exc), file=sys.stderr)
        raise SystemExit(1)
