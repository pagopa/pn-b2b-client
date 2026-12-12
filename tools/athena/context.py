"""Assemble the inputs for an Athena review."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from urllib.error import URLError
from urllib.request import Request

from prepare import prepare
from branch_context import collect_branch
from confluence_context import collect_pages
from http_client import open_authenticated


def jira_fields(cloud_id, token, issue, fields):
    url = f'https://api.atlassian.com/ex/jira/{cloud_id}/rest/api/3/issue/{issue}?fields={fields}'
    request = Request(url, headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'})
    try:
        with open_authenticated(request, timeout=30) as response:
            data = json.load(response)
        if isinstance(data, dict) and isinstance(data.get('fields'), dict):
            return data['fields']
    except (URLError, TimeoutError, ValueError) as exc:
        raise ValueError(f'Lettura Jira fallita per {issue}: {exc}') from exc
    raise ValueError(f'Risposta Jira non valida per {issue}.')


def read_input(path, label):
    data = path.read_bytes()
    content = data.decode('utf-8')
    if not content.strip():
        raise ValueError(f'{label} vuoto: {path}')
    return {'file': path.name, 'sha256': hashlib.sha256(data).hexdigest(), 'content': content}


def build_context(repo, qa_epic, model_dir, cloud_id, token):
    metadata, pst = prepare(repo, qa_epic)
    product = metadata['product']
    prompt = read_input(Path(__file__).with_name('review-prompt.md'), 'Prompt di review')
    model_path = model_dir / f'{product.lower()}-model.md'
    model = read_input(model_path, 'Layer semantico') if model_path.exists() else None
    if not re.fullmatch(r'[A-Za-z0-9-]+', cloud_id) or not token.strip():
        raise ValueError('Configurare JIRA_CLOUD_ID e JIRA_API_TOKEN.')
    product_field = 'customfield_10648'
    jira_product = jira_fields(cloud_id, token, qa_epic, product_field).get(product_field)
    if not isinstance(jira_product, dict) or jira_product.get('value') != product:
        raise ValueError(f'Product su Jira assente o incoerente con il manifest per {qa_epic}.')
    issue = metadata['product_work_item']
    fields = jira_fields(cloud_id, token, issue, 'summary,description,updated')
    return {
        'metadata': metadata,
        'prompt': prompt,
        'pst': pst,
        'semantic_layer': model,
        'qa_branch_context': collect_branch(repo, metadata),
        'confluence_pages': collect_pages(fields.get('description'), cloud_id,
                                          os.getenv('CONFLUENCE_API_TOKEN', '')),
        'product_work_item': {
            'key': issue,
            'summary': fields.get('summary'),
            'description': fields.get('description'),
            'updated': fields.get('updated'),
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('qa_epic')
    parser.add_argument('--repo', type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument('--model-dir', type=Path, default=Path(__file__).with_name('models'))
    args = parser.parse_args()
    try:
        context = build_context(args.repo, args.qa_epic, args.model_dir,
                                os.getenv('JIRA_CLOUD_ID', ''), os.getenv('JIRA_API_TOKEN', ''))
    except (ValueError, OSError, subprocess.TimeoutExpired) as exc:
        print(f'Errore Athena: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(context, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
