"""Read-only Jira enrichment and verified PST discovery for SDP publishing."""
from contextlib import closing
from http.client import HTTPException
import copy
import json
import os
from pathlib import Path
import sys
from urllib import error, request

from check_confluence import NoRedirect

sys.path.append(str(Path(__file__).resolve().parents[2]))
from integrations.jira import JiraClient, ReadError
from release_repositories import without_branch
from sdp_diagnostics import SourceError

PST_REPO = 'pagopa/pn-b2b-client'


def read_json(url, token, missing_ok=False):
    headers = {'Accept': 'application/json'}
    if token:
        headers['Authorization'] = f'Bearer {token}'
    try:
        with request.build_opener(NoRedirect()).open(request.Request(url, headers=headers), timeout=30) as response:
            return json.load(response)
    except error.HTTPError as exc:
        if missing_ok and exc.code == 404:
            return None
        hint = {
            404: 'Issue non trovata o non visibile. Verificare chiave e permessi.',
            401: 'Verificare le credenziali.',
            403: 'Verificare i permessi.',
        }.get(exc.code, '')
        failure = ReadError(f'HTTP {exc.code}. {hint}'.rstrip())
        failure.status = exc.code
        raise failure from None
    except (OSError, ValueError, HTTPException):
        raise ReadError('connessione o risposta non valida.') from None


def enrich(release, read=read_json):
    result = copy.deepcopy(release)
    items = result['work-items']
    products = {i['id'] for i in items if not (i.get('title') or '').strip()}
    epics = {i['qa_epic'] for i in items if i.get('qa_epic')}
    keys = products | epics
    issues = {}
    if keys:
        with closing(JiraClient.from_env(read=read)) as jira:
            for key in sorted(keys):
                try:
                    issues[key] = jira.get_issue(key, include_status=True)
                except ReadError as exc:
                    roles = []
                    if key in products:
                        roles.append('work item di prodotto')
                    if key in epics:
                        roles.append('QE Epic')
                    raise SourceError(f"Jira · {' / '.join(roles)} {key} · {exc}",
                                      'Jira', key, getattr(exc, 'status', None)) from None
    pst = {}
    for item in items:
        if not (item.get('title') or '').strip():
            title = issues[item['id']].summary
            if not title:
                raise SourceError(f'Summary Jira assente per {item["id"]}.', 'Jira', item['id'])
            item['title'] = title
        epic = item.get('qa_epic')
        if not epic:
            continue
        issue = issues[epic]
        if not issue.status:
            raise SourceError(f'Stato Jira assente per {epic}.', 'Jira', epic)
        item['_qa_status'] = issue.status
        item['_qa_category'] = issue.category
        if without_branch(item):
            continue
        if epic not in pst:
            try:
                data = read(f'https://api.github.com/repos/{PST_REPO}/contents/pst_{epic}.md?ref=pst-output', os.getenv('GITHUB_TOKEN', ''), missing_ok=True)
            except ReadError as exc:
                raise SourceError(f'GitHub · PST {epic} · {exc}', 'PST', epic, getattr(exc, 'status', None)) from None
            pst[epic] = bool(isinstance(data, dict) and data.get('type') == 'file')
        if pst[epic]:
            item['_pst_url'] = f'https://github.com/{PST_REPO}/blob/pst-output/pst_{epic}.md'
    result['_jira_synced'] = True
    return result
