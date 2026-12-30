"""Read today's SDP publication outcomes once per recap, without accessing Confluence."""
from datetime import datetime
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from urllib.parse import urlencode

from sdp_diagnostics import KEY, MANIFEST, REPO, ROME, describe, issue_link


def latest_failures(run):
    today = datetime.now(ROME).date()
    midnight = datetime.combine(today, datetime.min.time(), ROME)
    query = urlencode({'branch': 'develop', 'created': '>=' + midnight.isoformat(), 'per_page': 100})
    latest = {}
    try:
        endpoint = f'repos/{REPO}/actions/workflows/sdp-generator.yml/runs?{query}'
        pages = json.loads(run('gh', 'api', '--paginate', '--slurp', endpoint))
        if not isinstance(pages, list) or not pages:
            raise ValueError('Paginazione delle run non valida')
        jobs = []
        for page in pages:
            if not isinstance(page, dict) or not isinstance(page.get('workflow_runs'), list):
                raise ValueError('Elenco run non valido')
            jobs.extend(page['workflow_runs'])
    except (OSError, KeyError, TypeError, ValueError, subprocess.TimeoutExpired):
        print('Diagnostica SDP non disponibile. Consultare le esecuzioni GitHub.', file=sys.stderr)
        return {}
    for job in jobs:
        try:
            if job['status'] != 'completed' or job['conclusion'] not in ('failure', 'success'):
                continue
            rid, attempt, sha = job['id'], job['run_attempt'], job['head_sha']
            if type(rid) is not int or type(attempt) is not int or not re.fullmatch('[0-9a-f]{40}', sha):
                raise ValueError('Run non valida')
            with TemporaryDirectory() as folder:
                try:
                    run('gh', 'run', 'download', str(rid), '--repo', REPO, '--dir', folder,
                        '--name', f'sdp-results-{rid}-{attempt}')
                except ValueError as exc:
                    # Previews do not publish artifacts.
                    if 'no artifacts' in str(exc).lower() or 'no valid artifacts' in str(exc).lower():
                        continue
                    raise
                data = (Path(folder) / 'sdp-results.jsonl').read_text(encoding='utf-8')
            for line in data.splitlines():
                record = json.loads(line)
                path = record['file']
                if not MANIFEST.fullmatch(path) or type(record['failed']) is not bool:
                    raise ValueError('Esito non valido')
                stamp = datetime.fromisoformat(record['time'])
                if stamp.tzinfo is None or stamp.astimezone(ROME).date() != today:
                    continue
                if path not in latest or stamp > latest[path][0]:
                    latest[path] = (stamp, record, rid, sha)
        except (OSError, KeyError, TypeError, ValueError, subprocess.TimeoutExpired, OverflowError):
            print('Diagnostica SDP incompleta. Verificare gli artefatti GitHub.', file=sys.stderr)
    return {path: (record, describe(record, rid, sha))
            for path, (_, record, rid, sha) in latest.items() if record['failed']}


def alert(outcome, release):
    record, detail = outcome
    lines = ['**🔴 Generate SDP — aggiornamento fallito**', detail]
    items = release.get('work-items')
    key = record.get('key')
    if key and isinstance(items, list):
        for item in items:
            if not isinstance(item, dict) or key not in (item.get('id'), item.get('qa_epic')):
                continue
            if not isinstance(item.get('id'), str) or not KEY.fullmatch(item['id']):
                continue
            resources = item.get('resources')
            names = []
            for person in resources if isinstance(resources, list) else []:
                if isinstance(person, dict) and isinstance(person.get('name'), str):
                    names.append(re.sub(r"[^\w .’'-]", ' ', person['name']))
            owner = ', '.join(names)[:160]
            lines.append('Work item · ' + issue_link(item['id']) + (' · ' + owner if owner else ''))
    return '\n'.join(lines)
