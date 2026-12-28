"""Collect a release's branch snapshots and resolve scenario versions by ancestry."""
from collections import Counter
from dataclasses import replace
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys

import yaml

from .run_cache import cached, count, sources

sys.path.append(str(Path(__file__).resolve().parents[3]))
from qe_core.manifest import ManifestLoader
from release_repositories import repositories

from gherkin.errors import CompositeParserException

from .core import parse_test_cases


class CollectionError(RuntimeError):
    pass


class ContentError(CollectionError):
    """Invalid scenario input, isolated from Git and infrastructure failures."""


EPIC_ID = re.compile(r'QA-[0-9]+')


def referenced_epics(content):
    """Recover explicit work-item references when the Gherkin AST is unavailable."""
    return {key for key in re.findall(r'@work-item:([^\s]+)', content) if EPIC_ID.fullmatch(key)}


def validate_qa_epic(epic: str) -> None:
    if not isinstance(epic, str) or not EPIC_ID.fullmatch(epic):
        raise CollectionError(f"Invalid QA Epic {epic!r}; expected QA-<number>")


def source_repo_name(name: str | None) -> str:
    """Normalize the two supported release repositories."""
    if name in (None, '', 'pn-b2b-client'):
        return ''
    if name == 'qe_suit':
        return name
    raise CollectionError(f"Unsupported source repository {name!r}; expected pn-b2b-client or qe_suit")


def source_path(repo: Path, name: str, overrides: dict[str, Path] | None) -> Path:
    name = source_repo_name(name)
    if not name:
        return repo
    embedded = repo / 'source-repos' / name
    return (overrides or {}).get(name, embedded if embedded.is_dir() else repo.parent / name)


@cached
def read_release_manifest(path: Path) -> dict:
    """Cache release data separately from ordinary YAML configuration."""
    count('yaml')
    try:
        document = yaml.load(path.read_text(encoding="utf-8"), Loader=ManifestLoader) or {}
    except (ValueError, yaml.YAMLError) as exc:
        raise CollectionError(f"{path}: {exc}") from exc
    return document.get("release", {})


def active_source_specs(repo: Path, *, primary_only: bool = False,
                        skipped: set[str] | None = None) -> dict[str, list[tuple[str, str]]]:
    """Return (repository, branch) sources; empty repository means this repo."""
    sources: dict[str, set[tuple[str, str]]] = {}
    for path in sorted((repo / 'releases').rglob('*')):
        if path.suffix not in {'.yaml', '.yml'}:
            continue
        release = read_release_manifest(path)
        if release.get('status') != 'in-progress':
            continue
        own: dict[str, set[tuple[str, str]]] = {}
        defaults: dict[str, set[tuple[str, str]]] = {}
        for item in release.get('work-items', []):
            epic = item.get('qa_epic')
            if epic:
                validate_qa_epic(epic)
                try:
                    names = repositories(item, legacy_default=True)
                except ValueError as exc:
                    raise CollectionError(f'{path}: {epic}: {exc}') from exc
                if not names:
                    if skipped is not None:
                        skipped.add(epic)
                    continue
                own.setdefault(epic, set())
                for repository in names:
                    name = source_repo_name(repository)
                    defaults.setdefault(epic, set()).add((name, f'feature/{epic}'))
                    if item.get('branch'):
                        own[epic].add((name, item['branch']))
        pool = {source for epic, explicit in own.items()
                for source in (explicit or defaults[epic])}
        for epic in own:
            primary = own[epic] or defaults[epic]
            sources.setdefault(epic, set()).update(primary if primary_only else pool)
    return {epic: sorted(specs) for epic, specs in sorted(sources.items())}


@cached
def develop_revision(repo):
    return collector_for(repo, '').git(
        'rev-parse', '--verify', 'refs/remotes/origin/develop^{commit}').stdout.strip()


def secondary_bases(repo: Path, specs: list[tuple[str, str]], primary: list[tuple[str, str]],
                    repo_paths: dict[str, Path] | None = None,
                    commits: dict[tuple[str, str], str] | None = None) -> dict[tuple[str, str], str]:
    """Only secondary sources need a comparison base. PR resolution can collapse
    multiple configured branches onto the same integrated develop snapshot.
    """
    selected = set(specs)
    if commits is not None:
        primary = {(name, branch) if (name, branch) in selected else (name, 'develop')
                   for name, branch in primary}
    bases = {}
    for name, branch in sorted(selected.difference(primary)):
        collector = collector_for(source_path(repo, name, repo_paths), '')
        if commits is None:
            head = collector.resolve(branch)
            develop = collector.resolve('develop')
        else:
            head = commits[name, branch]
            develop = commits.get((name, 'develop')) or develop_revision(collector.repo)
        bases[name, branch] = collector.git('merge-base', develop, head).stdout.strip()
    return bases


def collect_from_sources(repo: Path, epic: str, specs: list[tuple[str, str]],
                         pattern: str, repo_paths: dict[str, Path] | None = None, *,
                         commits: dict[tuple[str, str], str] | None = None, bases=None) -> list:
    validate_qa_epic(epic)
    if bases is None:
        primary = active_source_specs(repo, primary_only=True).get(epic, specs)
        bases = secondary_bases(repo, specs, primary, repo_paths, commits)
    grouped: dict[str, list[str]] = {}
    for name, branch in specs:
        grouped.setdefault(source_repo_name(name), []).append(branch)
    selected = {}
    for name, branches in grouped.items():
        source_repo = source_path(repo, name, repo_paths)
        if not source_repo.is_dir():
            raise CollectionError(f"Repository '{name}' not found at {source_repo}")
        collector = collector_for(source_repo, pattern)
        if commits is not None:
            collector.refs.update({branch: commits[name, branch] for branch in branches})
        branch_bases = {branch: base for (repository, branch), base in bases.items() if repository == name}
        cases = collector.with_last_change_authors(collector.collect(epic, branches, branch_bases))
        for case in cases:
            for source in case.sources:
                source['repo'] = name or repo.resolve().name
            previous = selected.get(case.test_id)
            if previous is None:
                selected[case.test_id] = case
            elif collector.fingerprint(previous) == collector.fingerprint(case):
                selected[case.test_id] = replace(previous,
                    sources=previous.sources + case.sources,
                    contributors=sorted(set(previous.contributors + case.contributors)),
                    last_change_authors=sorted(set(previous.last_change_authors + case.last_change_authors)))
            else:
                raise ContentError(f"{epic} · {case.test_id}: divergent scenario versions across repositories "
                                      f"{previous.sources[0]['repo']} and {name or repo.name}")
    return [selected[key] for key in sorted(selected)]


def semantic_fingerprint(content):
    data = json.dumps(content, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(data.encode('utf-8')).hexdigest()


@cached
def collector_for(repo, pattern):
    return ScenarioCollector(repo, pattern)


@cached(hits="git_hits")
def git_read(repo, args, allowed):
    return run_git(repo, args, allowed)


def run_git(repo, args, allowed, input=None, binary=False):
    count('git')
    result = subprocess.run(['git', '-C', str(repo), *args], input=input,
                            capture_output=True, text=not binary)
    if result.returncode not in allowed:
        message = result.stderr.decode('utf-8', errors='replace') if binary else result.stderr
        raise CollectionError(message.strip() or f"git {' '.join(args)} failed")
    return result


class ScenarioCollector:
    def __init__(self, repo: Path, pattern: str):
        self.repo, self.pattern = repo, pattern
        self.origins = {}
        self.parents = {}
        self.commit_authors = {}
        self.ancestry = {}
        self.refs = {}
        self.indexes = {}
        self.index_errors = {}
        self.blob_ids = {}
        self.blob_contents = {}
        self.parsed_blobs = {}
        self.blob_versions = {}
        self.fingerprints = {}
        self.graph_heads = set()
        self.history_paths = {}
        self.checked_history = False

    def git(self, *args, allowed=(0,), input=None, binary=False):
        # Only immutable reads on selected revisions. Batch reads already use blob_ids.
        if input is None and not binary and args[0] in {'merge-base', 'diff', 'grep', 'show', 'ls-tree'}:
            return git_read(self.repo, args, allowed)
        return run_git(self.repo, args, allowed, input, binary)

    def resolve(self, branch):
        if branch not in self.refs:
            for ref in (f'refs/heads/{branch}', f'refs/remotes/origin/{branch}'):
                result = self.git('rev-parse', '--verify', f'{ref}^{{commit}}', allowed=(0, 128))
                if result.returncode == 0:
                    self.refs[branch] = result.stdout.strip()
                    break
            else:
                raise CollectionError(f"Branch '{branch}' not found (local or origin)")
        return self.refs[branch]

    def fingerprint(self, case):
        # Replaced cases share the semantic node retained in parsed_blobs.
        key = id(case.semantic_content)
        if key not in self.fingerprints:
            self.fingerprints[key] = semantic_fingerprint(case.semantic_content)
        return self.fingerprints[key]

    def load_blobs(self, requests):
        """Resolve commit:path objects and read unique contents in bounded batches."""
        missing = list(dict.fromkeys(key for key in requests if key not in self.blob_ids))
        for start in range(0, len(missing), 4096):
            batch = missing[start:start + 4096]
            expressions = [f'{commit}:{path}' for commit, path in batch]
            if any('\n' in expression for expression in expressions):
                raise CollectionError('Feature paths containing newlines are unsupported')
            result = self.git('cat-file', '--batch-check', input='\n'.join(expressions) + '\n')
            lines = result.stdout.splitlines()
            if len(lines) != len(batch):
                raise CollectionError('Incomplete Git object response')
            for key, expression, line in zip(batch, expressions, lines):
                if line == f'{expression} missing':
                    self.blob_ids[key] = None
                else:
                    fields = line.split()
                    if len(fields) != 3 or fields[1] != 'blob':
                        raise CollectionError(f'Expected a feature blob: {expression}')
                    self.blob_ids[key] = fields[0]
        objects = sorted({self.blob_ids[key] for key in missing
                          if self.blob_ids[key] and self.blob_ids[key] not in self.blob_contents})
        for start in range(0, len(objects), 128):
            batch = objects[start:start + 128]
            data = self.git('cat-file', '--batch', binary=True,
                            input=('\n'.join(batch) + '\n').encode()).stdout
            offset = 0
            for oid in batch:
                end = data.index(b'\n', offset)
                header = data[offset:end].decode().split()
                if len(header) != 3 or header[:2] != [oid, 'blob']:
                    raise CollectionError(f'Invalid Git blob response: {oid}')
                size = int(header[2])
                offset = end + 1
                self.blob_contents[oid] = data[offset:offset + size]
                offset += size + 1

    def snapshot(self, commit, path):
        self.load_blobs([(commit, path)])
        oid = self.blob_ids[commit, path]
        if oid is None:
            return []
        if oid not in self.parsed_blobs:
            try:
                count('parsed')
                cases = parse_test_cases(self.blob_contents[oid].decode('utf-8'), self.pattern, defer_ids=True)
                self.parsed_blobs[oid] = cases
                versions = {}
                for case in cases:
                    versions.setdefault(case.test_id, set()).add(self.fingerprint(case))
                self.blob_versions[oid] = versions
            except (ValueError, CompositeParserException) as exc:
                raise ContentError(f"Cannot parse {commit}:{path}: {exc}") from exc
        return self.parsed_blobs[oid]

    def changed_paths(self, commit, base, paths):
        """Avoid parsing or transferring unchanged secondary files."""
        if not base:
            return paths
        changed = self.git('diff', '--name-only', '--no-renames', '-z', base, commit,
                           '--', '*.feature').stdout
        names = set(changed.split('\0'))
        return [path for path in paths if path in names]

    def inherited(self, base, path):
        # A multiset preserves additional identical copies introduced by a branch.
        return Counter(self.fingerprint(case) for case in self.snapshot(base, path)) if base else Counter()

    def index(self, commit, base=None):
        key = commit, base
        if key in self.indexes:
            count('index_hits')
        if key not in self.indexes:
            files = self.git('grep', '-l', '-z', '-F', '-e', '@work-item:', commit,
                             '--', '*.feature', allowed=(0, 1)).stdout
            paths = [entry.split(':', 1)[1] for entry in files.split('\0') if entry]
            paths = self.changed_paths(commit, base, paths)
            self.load_blobs((revision, path) for revision in (commit, base) if revision for path in paths)
            index, errors = {}, {}
            for path in paths:
                try:
                    inherited = self.inherited(base, path)
                    cases = self.snapshot(commit, path)
                except ContentError as exc:
                    # A malformed file affects only the QA Epics it references.
                    content = self.blob_contents[self.blob_ids[commit, path]].decode('utf-8', errors='replace')
                    for epic in referenced_epics(content):
                        errors.setdefault(epic, []).append(str(exc))
                    continue
                for case in cases:
                    fingerprint = self.fingerprint(case)
                    if inherited[fingerprint]:
                        inherited[fingerprint] -= 1
                        continue
                    for tag in set(case.tags):
                        if tag.startswith('@work-item:'):
                            epic = tag[len('@work-item:'):]
                            if not case.test_id:
                                errors.setdefault(epic, []).append(
                                    f"Cannot parse {commit}:{path}: Scenario title must contain a test ID: {case.title}")
                            else:
                                index.setdefault(epic, []).append((case, path))
            self.indexes[key], self.index_errors[key] = index, errors
        return self.indexes[key]

    def load_graph(self, commit):
        """Read original parents in bulk; preserve every merge edge."""
        heads = set(self.refs.values()) | {commit}
        missing = heads - self.parents.keys()
        if missing:
            revisions = sorted(missing) + [f'^{head}' for head in sorted(self.graph_heads)]
            output = self.git('log', '--no-patch', '--no-show-signature',
                              '--format=%H %P%x00%an', '--stdin',
                              input='\n'.join(revisions) + '\n').stdout
            for line in output.splitlines():
                history, author = line.split('\0', 1)
                revision, *parents = history.split()
                self.parents[revision] = parents
                self.commit_authors[revision] = author
            self.graph_heads.update(heads)

    def load_history(self, commit, path):
        self.load_graph(commit)
        seen = self.history_paths.setdefault(path, set())
        pending, revisions = [commit], []
        while pending:
            revision = pending.pop()
            if revision in seen:
                continue
            seen.add(revision)
            revisions.append(revision)
            pending.extend(self.parents[revision])
        self.load_blobs((revision, path) for revision in revisions)

    def introducing_commits(self, commit, path, case):
        """Walk cached versions; unchanged copies and merges retain their origin."""
        self.load_history(commit, path)
        fingerprint = self.fingerprint(case)
        def key(revision):
            return revision, path, case.test_id, fingerprint
        def matches(parent):
            self.snapshot(parent, path)
            oid = self.blob_ids[parent, path]
            return fingerprint in self.blob_versions.get(oid, {}).get(case.test_id, ())
        pending = [(commit, None)]
        while pending:
            revision, matching = pending.pop()
            if key(revision) in self.origins:
                continue
            if matching is not None:
                self.origins[key(revision)] = set().union(*(self.origins[key(p)] for p in matching))
                continue
            matching = [parent for parent in self.parents[revision] if matches(parent)]
            if not matching:
                self.origins[key(revision)] = {revision}
            else:
                pending.append((revision, matching))
                pending.extend((parent, None) for parent in matching)
        return self.origins[key(commit)]

    def ancestor(self, older, newer):
        if (older, newer) not in self.ancestry:
            pending, seen = [newer], set()
            while pending:
                revision = pending.pop()
                if revision == older:
                    self.ancestry[older, newer] = True
                    break
                if revision not in seen:
                    seen.add(revision)
                    pending.extend(self.parents[revision])
            else:
                self.ancestry[older, newer] = False
        return self.ancestry[older, newer]

    def scenario_history(self, origins, path, test_id):
        """Follow earlier versions of this ID, stopping at creation or re-creation."""
        pending = list(origins)
        seen = set()
        while pending:
            revision = pending.pop()
            if revision in seen:
                continue
            seen.add(revision)
            yield self.commit_authors[revision]
            for parent in self.parents[revision]:
                for previous in self.snapshot(parent, path):
                    if previous.test_id == test_id:
                        pending.extend(self.introducing_commits(parent, path, previous))

    def with_last_change_authors(self, cases):
        """Attribute the selected version, reusing the graph and blob caches."""
        enriched = []
        for case in cases:
            origins = set()
            contributors = set()
            for source in case.sources:
                path = source['path']
                latest = self.introducing_commits(source['commit'], path, case)
                origins.update(latest)
                contributors.update(self.scenario_history(latest, path, case.test_id))
            authors = sorted({self.commit_authors[commit] for commit in origins})
            enriched.append(replace(case, last_change_authors=authors, contributors=sorted(contributors)))
        return enriched

    def collect(self, epic, branches, bases=None):
        if not self.checked_history:
            if self.git('rev-parse', '--is-shallow-repository').stdout.strip() == 'true':
                raise CollectionError('Complete Git history is required; fetch with fetch-depth: 0')
            self.checked_history = True
        candidates = {}
        for branch in sorted(set(branches)):
            commit = self.resolve(branch)
            sources(self.repo, [commit])
            base = (bases or {}).get(branch)
            if commit == base:
                continue
            index = self.index(commit, base)
            if epic in self.index_errors[commit, base]:
                raise ContentError('\n'.join(self.index_errors[commit, base][epic]))
            for case, path in index.get(epic, []):
                candidates.setdefault(case.test_id, []).append((case, branch, commit, path))
        selected, conflicts = [], []
        for test_id, copies in sorted(candidates.items()):
            versions = {}
            branch_versions = {}
            for item in copies:
                fingerprint = self.fingerprint(item[0])
                versions.setdefault(fingerprint, []).append(item)
                branch_versions.setdefault(item[1], set()).add(fingerprint)
            winner = None
            if len(versions) == 1:
                winner = next(iter(versions.values()))
            elif all(len(values) == 1 for values in branch_versions.values()):
                roots = {fingerprint: set().union(*(self.introducing_commits(commit, path, case)
                                                   for case, _, commit, path in items))
                         for fingerprint, items in versions.items()}
                winners = [fingerprint for fingerprint, newer in roots.items()
                           if all(other == fingerprint or all(
                               any(old != new and self.ancestor(old, new) for new in newer)
                               for old in older) for other, older in roots.items())]
                if len(winners) == 1:
                    winner = versions[winners[0]]
            if winner is None:
                details = '\n'.join(f'  - {branch} · {commit} · {path}' for _, branch, commit, path in copies)
                conflicts.append(f'{epic} · {test_id}: divergent scenario versions\n{details}')
            else:
                selected.append(replace(winner[0][0], sources=[
                    {'branch': branch, 'commit': commit, 'path': path}
                    for _, branch, commit, path in winner]))
        if conflicts:
            raise ContentError('\n\n'.join(conflicts))
        return selected
