"""Read QA Epic statuses without modifying Jira."""
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import sys
from uuid import UUID

import requests


sys.path.append(str(Path(__file__).resolve().parents[1]))
from qe_core.validation import ISSUE_KEY, QE_EPIC_KEY


def read_statuses(keys):
    keys = sorted({key for key in keys if isinstance(key, str) and QE_EPIC_KEY.fullmatch(key)})
    return read_issue_statuses(keys)


def read_issue_statuses(keys):
    """Also accept product issues for the contribution report."""
    keys = sorted({key for key in keys if isinstance(key, str) and ISSUE_KEY.fullmatch(key)})
    cloud = os.getenv('JIRA_CLOUD_ID', '').strip()
    token = os.getenv('JIRA_API_TOKEN', '').strip()
    try:
        cloud = str(UUID(cloud))
    except ValueError:
        return dict.fromkeys(keys)
    if not token:
        return dict.fromkeys(keys)

    def read(key):
        try:
            response = requests.get(
                f'https://api.atlassian.com/ex/jira/{cloud}/rest/api/3/issue/{key}',
                params={'fields': 'status'},
                headers={'Authorization': f'Bearer {token}', 'Accept': 'application/json'},
                timeout=15, allow_redirects=False)
            if response.status_code != 200:
                return key, None
            status = response.json()['fields']['status']
            name = status['name']
            if not isinstance(name, str) or not name.strip():
                return key, None
            category = status.get('statusCategory') or {}
            return key, {'name': name.strip(), 'category': category.get('key')}
        except (requests.RequestException, ValueError, KeyError, TypeError, AttributeError):
            return key, None

    with ThreadPoolExecutor(max_workers=4) as executor:
        return dict(executor.map(read, keys))
