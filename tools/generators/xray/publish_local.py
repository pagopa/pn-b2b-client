"""Create a clearly marked, disposable Xray Cloud fixture from one feature."""

import argparse
import getpass
import json
import os
import re
import ssl
from pathlib import Path
import sys
from urllib import error, request

import certifi

from preview import preview

BASE = 'https://xray.cloud.getxray.app/api/v2'


def post(path, payload, token=None):
    headers = {'Content-Type': 'application/json', 'Accept': 'application/json'}
    if token:
        headers['Authorization'] = 'Bearer ' + token
    req = request.Request(BASE + path, data=json.dumps(payload).encode(), headers=headers, method='POST')
    try:
        with request.urlopen(req, timeout=30, context=ssl.create_default_context(cafile=certifi.where())) as response:
            return json.load(response)
    except error.HTTPError as exc:
        raise ValueError(f'Xray HTTP {exc.code}; verifica credenziali, permessi e campi obbligatori.') from None
    except (OSError, ValueError):
        raise ValueError('Risposta o connessione Xray non valida; verifica eventuali oggetti creati prima di riprovare.') from None


def graphql(token, query, variables):
    result = post('/graphql', {'query': query, 'variables': variables}, token)
    if result.get('errors'):
        raise ValueError('Xray GraphQL ha rifiutato la richiesta: ' + '; '.join(str(e.get('message', 'errore')) for e in result['errors']))
    if not isinstance(result.get('data'), dict):
        raise ValueError('Risposta GraphQL senza dati; verifica gli oggetti creati prima di riprovare.')
    return result['data']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('feature', type=Path)
    parser.add_argument('--apply', action='store_true', help='Create real Jira issues')
    parser.add_argument('--product', choices=('INTEROP', 'SEND'), required=True)
    parser.add_argument('--existing-test-ids', nargs='+', help='Existing Xray numeric issue IDs to associate; skips test creation')
    parser.add_argument('--existing-test-keys', nargs='+', help='Existing QA issue keys to associate; skips test creation')
    args = parser.parse_args()
    document = preview(args.feature.read_text(encoding='utf-8'))
    groups = (document or {}).get('test_sets', [])
    if len(groups) != 1 or not groups[0]['tests']:
        raise ValueError('La prova richiede esattamente un gruppo QA Epic con almeno un Test manuale.')
    group = groups[0]
    prefix = '[PROVA XRAY LOCALE] '
    print(f"Test Set: {prefix}{group['summary']}")
    for test in group['tests']:
        print(f"Test: {prefix}{test['summary']} ({len(test['steps'])} step)")
    if not args.apply:
        print('Anteprima: nessun oggetto creato. Usare --apply per pubblicare.')
        return
    client_id = os.getenv('XRAY_CLIENT_ID')
    secret = os.getenv('XRAY_CLIENT_SECRET')
    if not client_id and not secret:
        credentials = getpass.getpass('Credenziali Xray (client_id:client_secret): ')
        client_id, separator, secret = credentials.partition(':')
        if not separator:
            raise ValueError('Formato credenziali richiesto: client_id:client_secret.')
    if not client_id or not secret:
        raise ValueError('Client ID e client secret sono obbligatori.')
    token = post('/authenticate', {'client_id': client_id, 'client_secret': secret})
    if not isinstance(token, str) or not token:
        raise ValueError('Autenticazione Xray non valida.')
    if args.existing_test_ids and args.existing_test_keys:
        raise ValueError('Specificare ID oppure chiavi, non entrambi.')
    ids = args.existing_test_ids or []
    if args.existing_test_keys:
        keys = args.existing_test_keys
        if len(set(keys)) != len(keys) or len(keys) > 100 or not all(re.fullmatch(r'QA-[1-9][0-9]*', key) for key in keys):
            raise ValueError('Chiavi Test QA non valide o duplicate.')
        query = '''query($jql: String!) { getTests(jql: $jql, limit: 100) { results { issueId jira(fields: ["key"]) } } }'''
        records = graphql(token, query, {'jql': 'key in (' + ','.join(keys) + ')'})['getTests']['results']
        found = {record['jira']['key']: record['issueId'] for record in records}
        if set(found) != set(keys):
            raise ValueError('Non tutti i Test richiesti sono visibili su Xray; nessun Test Set creato.')
        ids = [found[key] for key in keys]
    if ids and not all(value.isdecimal() for value in ids):
        raise ValueError('Gli ID dei Test devono essere ID numerici Jira, non chiavi QA.')
    test_query = '''mutation($jira: JSON!, $steps: [CreateStepInput]) { createTest(testType: {name: "Manual"}, steps: $steps, jira: $jira) { test { issueId jira(fields: ["key"]) } warnings } }'''
    set_query = '''mutation($jira: JSON!, $ids: [String]) { createTestSet(jira: $jira, testIssueIds: $ids) { testSet { issueId jira(fields: ["key"]) } warnings } }'''
    def jira(summary):
        return {'fields': {'project': {'key': 'QA'}, 'summary': prefix + summary, 'labels': ['xray-local-test'], 'customfield_10648': {'value': args.product}}}
    for test in ([] if ids else group['tests']):
        steps = [{'action': s['action'], 'data': '\n'.join(s['data']), 'result': s['expected_result']} for s in test['steps']]
        created = graphql(token, test_query, {'jira': jira(test['summary']), 'steps': steps})['createTest']
        issue = created['test']
        ids.append(issue['issueId'])
        print('Creato Test:', issue.get('jira', {}).get('key', issue['issueId']), flush=True)
        if created.get('warnings'):
            print('Avvisi:', created['warnings'])
    created = graphql(token, set_query, {'jira': jira(group['summary']), 'ids': ids})['createTestSet']
    issue = created['testSet']
    print('Creato Test Set:', issue.get('jira', {}).get('key', issue['issueId']), flush=True)
    if created.get('warnings'):
        print('Avvisi:', created['warnings'])


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, KeyError, TypeError) as exc:
        print(f'Errore: {exc}', file=sys.stderr)
        sys.exit(1)
