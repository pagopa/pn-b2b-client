"""Persistent input and output fingerprints for generated PSTs."""

import hashlib
import json
from pathlib import Path

from .run_cache import sources as record_sources
from .collection import (CollectionError, ScenarioCollector, active_source_specs,
                         secondary_bases, source_path)


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def input_fingerprint(repo: Path, config: Path, epic: str, specs: list[tuple[str, str]],
                      overrides: dict[str, Path] | None,
                      missing: list[tuple[str, str]] | None = None, *,
                      commits: dict[tuple[str, str], str] | None = None, bases=None) -> str:
    # The generator reuses the bases for collection. Read-only callers such as
    # Recap must compare against the same bases, even when none were supplied.
    if bases is None:
        primary = active_source_specs(repo, primary_only=True).get(epic, specs)
        bases = secondary_bases(repo, specs, primary, overrides, commits)
    generator_dir = Path(__file__).resolve().parent
    tool_dir = generator_dir.parent
    code = {path.name: digest(path.read_bytes()) for path in sorted(generator_dir.glob('*.py'))}
    code['requirements.txt'] = digest((tool_dir / 'requirements.txt').read_bytes())
    sources = []
    for name, branch in specs:
        checkout = source_path(repo, name, overrides)
        if not checkout.is_dir():
            raise CollectionError(f"Repository '{name}' not found at {checkout}")
        collector = ScenarioCollector(checkout, '')
        revision = commits[name, branch] if commits is not None else collector.resolve(branch)
        record_sources(checkout, [revision])
        result = collector.git('ls-tree', '-r', '-z', revision)
        feature_blobs = sorted(record for record in result.stdout.split('\0')
                               if record and record.partition('\t')[2].endswith('.feature'))
        sources.append((name or repo.name, branch, revision, digest('\0'.join(feature_blobs).encode())))
    from .cli import work_item_ids_for_qa_epic, release_metadata_for_qa_epic
    value = {'schema': 2, 'epic': epic, 'sources': sources, 'bases': sorted(bases.items()),
             'work_items': work_item_ids_for_qa_epic(repo, epic),
             'releases': release_metadata_for_qa_epic(repo, epic),
             'config': digest(config.read_bytes()), 'generator': code, 'missing': missing or []}
    return digest(json.dumps(value, sort_keys=True).encode())


def document_fingerprint(repo: Path, config: Path, epic: str,
                         missing: list[tuple[str, str]] | None = None,
                         reviewers: list[str] | None = None) -> str:
    from .cli import work_item_ids_for_qa_epic, release_metadata_for_qa_epic
    value = (5, reviewers, digest(config.read_bytes()), work_item_ids_for_qa_epic(repo, epic),
             release_metadata_for_qa_epic(repo, epic), missing or [])
    return digest(json.dumps(value, sort_keys=True).encode())


def state_path(output: Path, epic: str) -> Path:
    return output / '.state' / f'{epic}.json'


def version_history(output: Path, epic: str) -> list[dict]:
    try:
        history = json.loads(state_path(output, epic).read_text(encoding='utf-8')).get('versions', [])
        return history if isinstance(history, list) else []
    except (OSError, ValueError, TypeError):
        return []


def is_current(output: Path, epic: str, fingerprint: str) -> bool:
    return matches_state(output, epic, 'input', fingerprint)


def matches_state(output: Path, epic: str, field: str, fingerprint: str) -> bool:
    path = state_path(output, epic)
    try:
        state = json.loads(path.read_text(encoding='utf-8'))
        expected = state['outputs']
        files = [f'pst_{epic}.md']
        return state.get(field) == fingerprint and all(
            digest((output / file).read_bytes()) == expected[file] for file in files)
    except (OSError, KeyError, TypeError, ValueError):
        return False


def save_state(output: Path, epic: str, fingerprint: str,
               scenarios: str | None = None, document: str | None = None,
               versions: list[dict] | None = None) -> None:
    files = [f'pst_{epic}.md']
    state = {'schema': 1, 'input': fingerprint,
             'outputs': {file: digest((output / file).read_bytes()) for file in files}}
    if scenarios is not None:
        state['scenarios'] = scenarios
    if document is not None:
        state['document'] = document
    if versions is not None:
        state['versions'] = versions
    path = state_path(output, epic)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state, indent=2, sort_keys=True) + '\n', encoding='utf-8')
