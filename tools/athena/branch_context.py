"""Read a pinned QA branch snapshot and its changes."""

import json
from pathlib import Path
import subprocess

from prepare import git


def collect_branch(repo, metadata):
    names = metadata.get('qa_repos')
    if names:
        return [_snapshot(repo, name, metadata.get('qa_branch'), 200000 // len(names))
                for name in names]
    return _snapshot(repo, metadata.get('qa_repo'), metadata.get('qa_branch'), 200000)


def _snapshot(repo, name, branch, budget):
    if name in (None, ''):
        name = 'pn-b2b-client'
    result = {'repository': name, 'branch': branch, 'status': 'unavailable'}
    if name not in {'qe_suit', 'pn-b2b-client'} or not branch:
        return {**result, 'reason': 'Repository o branch QA non specificati nel manifest.'}
    root = Path(repo).resolve()
    checkout = root if name == 'pn-b2b-client' else root / 'source-repos' / name
    if not checkout.exists() and name == 'qe_suit':
        checkout = root.parent / name
    try:
        git(checkout, 'check-ref-format', '--branch', branch)
        head = git(checkout, 'rev-parse', '--verify',
                   f'refs/remotes/origin/{branch}^{{commit}}').decode().strip()
        result['commit'] = head
        # A PR base is authoritative when available. Local runs can use develop.
        base_branch = 'develop'
        base_source = 'fallback'
        try:
            response = subprocess.run(
                ['gh', 'api', '--method', 'GET', f'repos/pagopa/{name}/pulls',
                 '-f', 'state=open', '-f', f'head=pagopa:{branch}', '-f', 'per_page=100'],
                capture_output=True, text=True, timeout=30, check=True,
            )
            prs = json.loads(response.stdout)
            if len(prs) == 1:
                base_branch = prs[0]['base']['ref']
                base_source = prs[0]['html_url']
        except (OSError, ValueError, KeyError, subprocess.SubprocessError):
            pass
        base = git(checkout, 'rev-parse', '--verify',
                   f'refs/remotes/origin/{base_branch}^{{commit}}').decode().strip()
        merge_base = git(checkout, 'merge-base', base, head).decode().strip()
        result.update(base_branch=base_branch, base_source=base_source,
                      base_commit=base, merge_base=merge_base)
        paths = git(checkout, 'diff', '--name-only', '-z', merge_base, head).decode().split('\0')
        files = []
        for path in filter(None, paths):
            patch = git(checkout, 'diff', '--no-ext-diff', '--no-textconv',
                        '--unified=5', merge_base, head, '--', path).decode('utf-8', errors='replace')
            entry = {'path': path}
            try:
                content = git(checkout, 'show', f'{head}:{path}').decode('utf-8')
            except (ValueError, UnicodeError):
                content = None
            text = patch + (content or '')
            if len(text) > budget:
                entry['omitted'] = 'File oltre il budget di contesto residuo.'
            else:
                entry.update(diff=patch, content=content)
                budget -= len(text)
            files.append(entry)
        result.update(status='available', files=files,
                      scope='File modificati rispetto al merge-base. I file invariati non sono inclusi.')
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        result['reason'] = str(exc)
    return result
