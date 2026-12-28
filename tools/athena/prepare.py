"""Resolve a QA Epic and read its PST snapshot without network calls."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import yaml

sys.path.append(str(Path(__file__).resolve().parents[1]))
from qe_core.validation import ISSUE_KEY, QE_EPIC_KEY
from release_repositories import repositories, without_branch


def git(repo, *args):
    result = subprocess.run(
        ['git', '-C', str(repo), *args], capture_output=True, timeout=30,
    )
    if result.returncode:
        raise ValueError(result.stderr.decode('utf-8', errors='replace').strip())
    return result.stdout


def resolve_item(repo, qa_epic):
    """Resolve the manifest before fetching any QA branch or PST."""
    if not QE_EPIC_KEY.fullmatch(qa_epic):
        raise ValueError('QA Epic non valida: usare QA-<numero>.')
    repo = Path(repo).resolve()
    releases = repo / 'releases'
    if not releases.is_dir():
        raise ValueError('Cartella releases assente.')
    matches = []
    for path in sorted(releases.rglob('*')):
        if path.suffix not in {'.yaml', '.yml'} or not path.is_file():
            continue
        try:
            document = yaml.safe_load(path.read_text(encoding='utf-8'))
        except yaml.YAMLError as exc:
            raise ValueError(f'Manifest YAML non valido: {path.relative_to(repo)}') from exc
        release = document.get('release') if isinstance(document, dict) else None
        if not isinstance(release, dict):
            continue
        items = release.get('work-items', [])
        if not isinstance(items, list):
            raise ValueError(f'work-items non valido: {path.relative_to(repo)}')
        for item in items:
            if isinstance(item, dict) and item.get('qa_epic') == qa_epic:
                matches.append((path, release, item))
    if not matches:
        raise ValueError(f'{qa_epic} non trovata nei manifest.')
    if len(matches) != 1:
        paths = ', '.join(str(path.relative_to(repo)) for path, _, _ in matches)
        raise ValueError(f'{qa_epic} ambigua: {len(matches)} occorrenze ({paths}).')
    return matches[0]


def prepare(repo, qa_epic):
    """Return context and PST text, pinned to the locally available remote ref."""
    repo = Path(repo).resolve()
    path, release, item = resolve_item(repo, qa_epic)
    if without_branch(item):
        raise ValueError(f'{qa_epic}: review non applicabile a una verifica senza branch e senza PST dedicato.')
    product = release.get('product')
    if product is None or product == '':
        product = path.parent.name.upper()
    if product not in {'SEND', 'INTEROP'}:
        raise ValueError('Prodotto mancante o non supportato: attesi SEND o INTEROP.')
    if path.parent.name != product.lower():
        raise ValueError('Prodotto del manifest incoerente con la cartella.')
    product_issue = item.get('id')
    if not isinstance(product_issue, str) or not ISSUE_KEY.fullmatch(product_issue):
        raise ValueError('Key Jira del work item di prodotto (id) mancante o non valida.')
    version = release.get('version')
    if not isinstance(version, str) or not version.strip():
        raise ValueError('Versione release mancante o non valida.')
    try:
        commit = git(repo, 'rev-parse', '--verify', 'refs/remotes/origin/pst-output^{commit}').decode().strip()
    except ValueError as exc:
        raise ValueError('Riferimento locale origin/pst-output assente; aggiornare i riferimenti Git.') from exc
    filename = f'pst_{qa_epic}.md'
    try:
        content = git(repo, 'show', f'{commit}:{filename}')
    except ValueError as exc:
        raise ValueError(f'PST {filename} non leggibile nel commit {commit}.') from exc
    text = content.decode('utf-8')
    if not text.strip():
        raise ValueError(f'PST {filename} vuoto.')
    metadata = {
        'qa_epic': qa_epic,
        'product_work_item': product_issue,
        **({'qa_repos': list(repositories(item))} if 'repos' in item else {'qa_repo': item.get('repo')}),
        'qa_branch': item.get('branch'),
        'product': product,
        'release': version,
        'release_status': release.get('status'),
        'manifest': str(path.relative_to(repo)),
        'manifest_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'pst_ref': 'origin/pst-output',
        'pst_commit': commit,
        'pst_path': filename,
        'pst_sha256': hashlib.sha256(content).hexdigest(),
    }
    return metadata, text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('qa_epic')
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--check-scope', action='store_true', help='Report whether a PST review applies')
    args = parser.parse_args()
    try:
        if args.check_scope:
            _, _, item = resolve_item(args.repo, args.qa_epic)
            print('applicable=false' if without_branch(item) else 'applicable=true')
            return 0
        metadata, _ = prepare(args.repo, args.qa_epic)
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f'Errore Athena: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(metadata, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
