"""Small per-release publication records shared by Generate SDP and Daily Recap."""
from datetime import datetime
import json
import os
from pathlib import Path
import re
import sys
from zoneinfo import ZoneInfo

ROME = ZoneInfo('Europe/Rome')
REPO = 'pagopa/pn-b2b-client'
MANIFEST = re.compile(r'releases/(send|interop)/([A-Za-z0-9][A-Za-z0-9._-]*)\.yaml')
KEY = re.compile(r'[A-Z]+-[0-9]+')


class SourceError(ValueError):
    def __init__(self, message, source, key, status=None):
        super().__init__(message)
        self.source = source
        self.key = key
        self.status = status


def issue_link(key):
    return f'[{key}](https://pagopa.atlassian.net/browse/{key})'


def describe(record, run_id, sha):
    source, key, code = record.get('source'), record.get('key'), record.get('http')
    if source in ('Jira', 'PST') and isinstance(key, str) and KEY.fullmatch(key):
        http = f' (HTTP {code})' if type(code) is int and 100 <= code <= 599 else ''
        if source == 'Jira':
            problem = 'Issue assente o non visibile' if code == 404 else 'Lettura Jira fallita'
            reason = f'{problem}{http} · {issue_link(key)}. Verificare chiave e accesso Jira.'
        else:
            reason = f'Lettura PST fallita{http} per {issue_link(key)}. Verificare GitHub e pst-output.'
        reason += ' Pubblicazione interrotta prima della scrittura.'
    elif source == 'manifest':
        reason = 'Manifest non valido o illeggibile. Verificare il file prima di riprovare.'
    else:
        reason = 'Aggiornamento non confermato. Verificare i log e la pagina Confluence prima di riprovare.'
    links = (f'[Manifest](https://github.com/{REPO}/blob/{sha}/{record["file"]}) · '
             f'[Esecuzione](https://github.com/{REPO}/actions/runs/{run_id})')
    when = datetime.fromisoformat(record['time']).astimezone(ROME)
    return f'{reason}\nTentativo del {when:%d/%m/%Y alle %H:%M} (Roma) · {links}'


def record_result(path, error=None, release=None, *, invalid=False):
    target = os.getenv('SDP_REPORT')
    if not target:
        return
    match = MANIFEST.fullmatch(str(path))
    if not match:
        print('Diagnostica SDP: percorso manifest non riconosciuto.', file=sys.stderr)
        return
    record = dict(file=str(path), failed=error is not None, time=datetime.now(ROME).isoformat())
    if isinstance(error, SourceError):
        record.update(source=error.source, key=error.key, http=error.status)
        record['items'] = [item['id'] for item in release['work-items']
                           if error.key in (item['id'], item.get('qa_epic'))]
    elif invalid:
        record['source'] = 'manifest'
    try:
        with Path(target).open('a', encoding='utf-8') as stream:
            print(json.dumps(record), file=stream)
        if error is not None and os.getenv('GITHUB_STEP_SUMMARY'):
            detail = describe(record, os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA'])
            items = ', '.join(issue_link(k) for k in record.get('items', []) if KEY.fullmatch(k))
            with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a', encoding='utf-8') as summary:
                print(f'### 🔴 Generate SDP · {match[1].upper()} {match[2]}\n\n{detail}\n', file=summary)
                if items:
                    print(f'Work item · {items}\n', file=summary)
    except (OSError, KeyError):
        print('Diagnostica SDP: impossibile salvare il riepilogo.', file=sys.stderr)
